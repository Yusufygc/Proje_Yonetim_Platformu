"""Whisper çıktılarındaki halüsinasyon, tekrar döngüsü ve dolgu seslerini temizler."""
from __future__ import annotations

import math
import re
from typing import Any

from core.text_normalization import turkish_lower

_INLINE_NOISE_RE = re.compile(r"\[[^\]]*\]|\([^)]*\)|♪[^♪]*♪")
_SUBTITLE_CREDIT_RE = re.compile(r"^(?:altyazı|çeviri)\s*[:\-]", re.IGNORECASE | re.UNICODE)
_FILLER_RE = re.compile(
    r"(?<![\w-])(?:"
    r"[eE]{2,}|ı{2,}|Iı+|[öÖ]{2,}|[aA]{3,}|[uU]{3,}|[üÜ]{3,}|[iİ]{3,}"
    r"|[mM]{2,}|[hH]+[mM]+|[ıI][hH]+[mM]*|[eE]+[hH]+|[uU]+[hH]+|[öÖ]+[hH]+"
    r")(?![\w-])",
    re.UNICODE,
)
_TRAILING_PUNCT_RE = re.compile(r"[\s.,!?;:…\"'”’“‘-]+$")
_LEADING_PUNCT_RE = re.compile(r"^[\s.,!?;:…\"'”’“‘-]+")

_ALWAYS_HALLUCINATIONS = frozenset({
    "altyazı m.k",
    "altyazı m.k.",
    "türkçe altyazı",
    "altyazı düzenleme",
    "izlediğiniz için teşekkürler",
    "izlediğiniz için teşekkür ederim",
    "dinlediğiniz için teşekkürler",
    "dinlediğiniz için teşekkür ederim",
    "abone olmayı unutmayın",
    "kanalıma abone olmayı unutmayın",
    "kanala abone olmayı unutmayın",
    "beğenmeyi ve abone olmayı unutmayın",
    "lütfen abone olun",
    "beğenmeyi unutmayın",
    "sonraki videoda görüşmek üzere",
    "bir sonraki videoda görüşmek üzere",
    "yeni videolarda görüşmek üzere",
    "müzik",
    "alkış",
    "gülme",
    "sessizlik",
    "öksürük",
    "nefes",
})

_LOW_CONFIDENCE_HALLUCINATIONS = frozenset({
    "teşekkürler",
    "teşekkür ederim",
    "görüşmek üzere",
    "hoşça kalın",
    "iyi günler",
})

_MIN_SEGMENT_PROBABILITY = 0.28
_LOW_CONFIDENCE_PROB = 0.65
_LOW_ENERGY_RMS = 0.008
_MAX_CHARS_PER_SECOND = 38
_MIN_LOOP_CHAR_COUNT = 90
_MIN_UNIQUE_WORD_RATIO = 0.45
_MAX_REPEAT_PHRASE_WORDS = 6
_MIN_REPEAT_COUNT = 3


def _normalize_phrase(text: str) -> str:
    """Kıyaslama için baş/son noktalama ve boşlukları temizleyip Türkçe küçük harfe çevirir."""
    cleaned = _LEADING_PUNCT_RE.sub("", _TRAILING_PUNCT_RE.sub("", text.strip()))
    return turkish_lower(re.sub(r"\s+", " ", cleaned))


def _token_key(token: str) -> str:
    """Tekrar karşılaştırmasında noktalama işaretlerinden arındırılmış küçük harf anahtarı."""
    return _normalize_phrase(token)


def _is_hallucination(text: str, prob: float, rms: float) -> bool:
    """Kesin veya düşük güvenli/enerjili bilinen Whisper halüsinasyonu mu kontrol eder."""
    norm = _normalize_phrase(text)
    if not norm or _SUBTITLE_CREDIT_RE.match(norm):
        return True
    if norm in _ALWAYS_HALLUCINATIONS:
        return True
    low_trust = rms < _LOW_ENERGY_RMS or (math.isfinite(prob) and prob < _LOW_CONFIDENCE_PROB)
    return low_trust and norm in _LOW_CONFIDENCE_HALLUCINATIONS


def _is_suspect_loop(text: str, duration_s: float) -> bool:
    """Konuşma süresine göre aşırı uzun ve düşük kelime çeşitlilikli tekrar döngüsünü yakalar."""
    if duration_s <= 0.0:
        return False
    limit = max(_MIN_LOOP_CHAR_COUNT, int(duration_s * _MAX_CHARS_PER_SECOND))
    if len(text) <= limit:
        return False
    words = re.findall(r"\w+", turkish_lower(text))
    if not words:
        return True
    return (len(set(words)) / len(words)) < _MIN_UNIQUE_WORD_RATIO


def _collapse_ngram(tokens: list[str], n: int) -> list[str]:
    """Ardışık 3+ kez tekrar eden `n` kelimelik öbekleri tek kopyaya indirger (ikileme korunur)."""
    keys = [_token_key(tok) for tok in tokens]
    out: list[str] = []
    idx = 0
    total = len(tokens)
    while idx < total:
        pattern = keys[idx : idx + n]
        if len(pattern) < n or not all(pattern):
            out.append(tokens[idx])
            idx += 1
            continue
        repeats = 1
        while keys[idx + repeats * n : idx + (repeats + 1) * n] == pattern:
            repeats += 1
        if repeats >= _MIN_REPEAT_COUNT:
            out.extend(tokens[idx : idx + n])
            idx += repeats * n
        else:
            out.append(tokens[idx])
            idx += 1
    return out


def collapse_repetitions(text: str) -> str:
    """Türkçe ikilemeleri (2 tekrar) koruyarak 3+ ardışık kelime ve öbek tekrarlarını daraltır."""
    tokens = text.split()
    if len(tokens) < _MIN_REPEAT_COUNT:
        return text.strip()
    tokens = _collapse_ngram(tokens, 1)
    for phrase_len in range(2, _MAX_REPEAT_PHRASE_WORDS + 1):
        if len(tokens) < phrase_len * _MIN_REPEAT_COUNT:
            break
        tokens = _collapse_ngram(tokens, phrase_len)
    return " ".join(tokens).strip()


def strip_turkish_fillers(text: str) -> str:
    """Bağımsız duraksama dolgularını (eee, ııı, hmm vb.) ve kalan sahipsiz noktalamayı siler."""
    cleaned = _FILLER_RE.sub("", text)
    cleaned = re.sub(r"\s*,\s*(?=,)", "", cleaned)
    cleaned = re.sub(r"\s+([,.;:!?…])", r"\1", cleaned)
    cleaned = re.sub(r"^\s*[,.;:…\s]+", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    if not cleaned or not re.search(r"\w", cleaned):
        return ""
    return cleaned


def _clean_single_segment(segment: Any, rms: float, duration_s: float) -> str:
    """Tek bir Whisper segmentini olasılık, halüsinasyon ve tekrar kurallarından geçirir."""
    raw_text = str(getattr(segment, "text", "")).strip()
    prob = float(getattr(segment, "probability", math.nan))
    if math.isfinite(prob) and prob < _MIN_SEGMENT_PROBABILITY:
        return ""
    text = _INLINE_NOISE_RE.sub(" ", raw_text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    if not text or _is_hallucination(text, prob, rms):
        return ""
    if _is_suspect_loop(text, duration_s):
        return ""
    text = strip_turkish_fillers(text)
    text = collapse_repetitions(text)
    if not text or _is_hallucination(text, prob, rms):
        return ""
    return text


def clean_segments(segments: list[Any], rms: float, duration_s: float = 0.0) -> str:
    """Segment listesini temizler, ardışık yinelenen segmentleri tekilleştirir ve birleştirir."""
    parts: list[str] = []
    last_norm = ""
    for segment in segments:
        cleaned = _clean_single_segment(segment, rms, duration_s)
        if not cleaned:
            continue
        norm = _normalize_phrase(cleaned)
        if not norm or norm == last_norm:
            continue
        parts.append(cleaned)
        last_norm = norm
    return collapse_repetitions(" ".join(parts).strip())
