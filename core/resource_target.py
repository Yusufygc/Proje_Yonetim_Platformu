"""Kaynak kayıtlarındaki adresin (URL veya yerel yol) güvenle açılıp açılamayacağını belirler.

Kaynaklar kullanıcı verisidir (içe aktarılmış/paylaşılmış veritabanından da gelebilir); bu yüzden
adres işletim sistemine verilmeden önce sınıflandırılır: yalnızca http(s) adresleri ve çalıştırılabilir
olmayan yerel dosya/klasörler açılır.
"""
from __future__ import annotations

import enum
from pathlib import Path
from urllib.parse import urlsplit

# Çift tıklamayla kod çalıştıran türler; "kaynak aç" bir program başlatma yolu olmamalı.
_EXECUTABLE_SUFFIXES = frozenset({
    ".exe", ".com", ".scr", ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
    ".msi", ".msp", ".hta", ".cpl", ".lnk", ".url", ".reg", ".jar", ".pif", ".gadget", ".appx", ".msix",
})


class TargetKind(enum.Enum):
    WEB_URL = "web_url"
    LOCAL_PATH = "local_path"
    REJECTED = "rejected"


def classify_target(target: str) -> TargetKind:
    """Adresi web adresi, açılabilir yerel yol veya reddedilen olarak sınıflandırır."""
    cleaned = target.strip()
    if not cleaned or "\x00" in cleaned:
        return TargetKind.REJECTED
    if _looks_like_url(cleaned):
        return TargetKind.WEB_URL if _is_web_url(cleaned) else TargetKind.REJECTED
    return TargetKind.LOCAL_PATH if _is_openable_path(cleaned) else TargetKind.REJECTED


def _looks_like_url(value: str) -> bool:
    # "C:\dosya" tek harfli şema gibi görünür; yol sayılır. Gerçek şemalar en az iki karakterdir.
    scheme = urlsplit(value).scheme
    return len(scheme) > 1


def _is_web_url(value: str) -> bool:
    parts = urlsplit(value)
    return parts.scheme in ("http", "https") and bool(parts.netloc) and parts.hostname is not None


def _is_openable_path(value: str) -> bool:
    path = Path(value)
    if not path.is_absolute() or not path.exists():
        return False
    return path.is_dir() or path.suffix.lower() not in _EXECUTABLE_SUFFIXES
