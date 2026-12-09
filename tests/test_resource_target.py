"""Kaynak adresi sınıflandırması: kod çalıştıran dosyalar ve garip şemalar açılmamalı."""
from __future__ import annotations

from pathlib import Path

import pytest

from core.resource_target import TargetKind, classify_target


@pytest.mark.parametrize("url", ["https://example.com/a?b=1", "http://localhost:8080", " https://example.com "])
def test_classify_target_when_http_url_should_be_web(url: str) -> None:
    assert classify_target(url) is TargetKind.WEB_URL


@pytest.mark.parametrize(
    "target",
    [
        "",
        "   ",
        "javascript:alert(1)",
        "file:///C:/Windows/System32/calc.exe",
        "ms-msdt:/id",
        "https://",
        "ftp://x.org/a",
        "relative/path.txt",
        "\x00",
        "https:///nohost",
    ],
)
def test_classify_target_when_unsafe_or_malformed_should_be_rejected(target: str) -> None:
    assert classify_target(target) is TargetKind.REJECTED


def test_classify_target_when_existing_document_should_be_local_path(tmp_path: Path) -> None:
    doc = tmp_path / "rapor.pdf"
    doc.write_bytes(b"%PDF")
    assert classify_target(str(doc)) is TargetKind.LOCAL_PATH
    assert classify_target(str(tmp_path)) is TargetKind.LOCAL_PATH


@pytest.mark.parametrize("name", ["kur.exe", "betik.BAT", "x.ps1", "kisayol.lnk", "a.js"])
def test_classify_target_when_executable_file_should_be_rejected(tmp_path: Path, name: str) -> None:
    file = tmp_path / name
    file.write_bytes(b"x")
    assert classify_target(str(file)) is TargetKind.REJECTED


def test_classify_target_when_path_missing_should_be_rejected(tmp_path: Path) -> None:
    assert classify_target(str(tmp_path / "yok.pdf")) is TargetKind.REJECTED
