"""Kullanıcıya görünen metinlerde Türkçe karakter kaybı (ASCII'ye düşme) regresyon kontrolü.

`"Gorev basligi bos olamaz."` gibi metinler toast olarak gösterilir veya aktivite günlüğüne
kalıcı yazılır; bu yüzden hata mesajı ve günlük metni yazılan her katman taranır.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = ("controllers", "services", "domain", "core", "presentation", "app")

# Doğru yazımı ç/ğ/ı/ö/ş/ü içeren sözcüklerin ASCII'ye düşmüş halleri.
_DEGRADED_WORDS = re.compile(
    r"\b(bos|basligi|gorev\w*|olustu\w*|olusturul\w*|guncell\w*|gecersiz|asamaz|ogesi|"
    r"bulunamadi|yalnizca|icin|tasindi|tasinamaz|degistirildi|baglanabilir|basarisiz|"
    r"donusturul\w*|siralan\w*)\b",
    # re.ASCII olmadan IGNORECASE, noktasız "ı" harfini "i" ile eşleştirir ve doğru yazımları da yakalar.
    re.IGNORECASE | re.ASCII,
)


def _docstring_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        first = node.body[0] if node.body else None
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            ids.add(id(first.value))
    return ids


def _degraded_literals(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    skipped = _docstring_ids(tree)
    return [
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skipped
        and _DEGRADED_WORDS.search(node.value)
    ]


def test_user_facing_texts_when_scanned_should_not_lose_turkish_characters() -> None:
    findings: list[str] = []
    for directory in SCAN_DIRS:
        for path in sorted((PROJECT_ROOT / directory).rglob("*.py")):
            rel = path.relative_to(PROJECT_ROOT).as_posix()
            findings.extend(f"  {rel}:{line}: {text!r}" for line, text in _degraded_literals(path))
    assert not findings, "Türkçe karakteri kaybolmuş metinler bulundu:\n" + "\n".join(findings)
