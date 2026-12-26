"""Whisper GGML model dosyası için güvenli ve atomik indirici."""
from __future__ import annotations

import logging
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core.exceptions.speech_exceptions import (
    SpeechDownloadCancelledError,
    SpeechModelNotFoundError,
)

logger = logging.getLogger(__name__)

CHUNK_BYTES = 64 * 1024
MIN_MODEL_BYTES = 10 * 1024 * 1024
ALLOWED_HOSTS = frozenset({"huggingface.co", "hf.co"})
REQUEST_TIMEOUT_SEC = 30

Opener = Callable[..., Any]


def validate_model_url(url: str) -> None:
    """Model indirme adresinin HTTPS ve izinli Hugging Face host'unda olduğunu doğrular."""
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    is_allowed_host = host in ALLOWED_HOSTS or any(
        host.endswith(f".{allowed}") for allowed in ALLOWED_HOSTS
    )
    if parsed.scheme != "https" or not is_allowed_host:
        raise SpeechModelNotFoundError(
            f"Geçersiz model indirme adresi: {url}"
        )


def _open_stream(url: str, opener: Opener | None) -> Any:
    """Model indirme isteğini zaman aşımı ve açıklayıcı başlıkla açar."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "ProjeTakipPlatformu/whisper"},
    )
    if opener is not None:
        return opener(request, timeout=REQUEST_TIMEOUT_SEC)
    return urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SEC)  # noqa: S310


def _read_content_length(response: Any) -> int:
    """HTTP yanıt başlığından toplam bayt sayısını güvenli biçimde okur."""
    raw = response.headers.get("Content-Length") if getattr(response, "headers", None) else None
    if not raw:
        return 0
    try:
        value = int(raw)
    except ValueError:
        return 0
    return value if value > 0 else 0


def _stream_to_partial(
    response: Any,
    partial: Path,
    progress_cb: Callable[[int], None] | None,
    cancel_event: threading.Event | None,
) -> int:
    """Yanıt gövdesini parça parça `.part` dosyasına yazar ve iptal bayrağını izler."""
    total = _read_content_length(response)
    received = 0
    last_percent = -1
    with partial.open("wb") as handle:
        while True:
            if cancel_event is not None and cancel_event.is_set():
                raise SpeechDownloadCancelledError()
            chunk = response.read(CHUNK_BYTES)
            if not chunk:
                break
            handle.write(chunk)
            received += len(chunk)
            if progress_cb is not None and total > 0:
                percent = min(100, (received * 100) // total)
                if percent != last_percent:
                    last_percent = percent
                    progress_cb(percent)
    return received


def download_whisper_model(
    url: str,
    target_path: Path,
    progress_cb: Callable[[int], None] | None = None,
    cancel_event: threading.Event | None = None,
    opener: Opener | None = None,
    min_bytes: int = MIN_MODEL_BYTES,
) -> Path:
    """Model dosyasını `.part` olarak indirir, boyut kontrolünden sonra hedefe atomik taşır."""
    validate_model_url(url)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    partial = target_path.with_suffix(f"{target_path.suffix}.part")
    logger.info("Downloading Whisper model: %s -> %s", url, target_path)
    try:
        with _open_stream(url, opener) as response:
            received = _stream_to_partial(response, partial, progress_cb, cancel_event)
    except SpeechDownloadCancelledError:
        partial.unlink(missing_ok=True)
        logger.info("Whisper model download cancelled")
        raise
    except (urllib.error.URLError, OSError) as exc:
        partial.unlink(missing_ok=True)
        raise SpeechModelNotFoundError(
            f"Ses modeli indirilemedi: {exc}"
        ) from exc

    if received < min_bytes:
        partial.unlink(missing_ok=True)
        raise SpeechModelNotFoundError(
            f"İndirilen ses modeli beklenenden küçük ({received} bayt); dosya silindi."
        )
    partial.replace(target_path)
    logger.info("Whisper model downloaded (%d bytes)", received)
    return target_path
