"""Dosya uzantısı ve içerik imzası (MIME/magic) doğrulaması.

Yalnızca dosya adına güvenmek, uzantısı değiştirilmiş veya bozuk bir dosyanın
pahalı OCR/IFC işleyicilerine ulaşmasına yol açar. Bu modül küçük bir imza
kontrolü yapar; nihai ayrıştırma yine ilgili kütüphanede gerçekleşir.
"""
from __future__ import annotations

import json
from pathlib import Path

ZIP_MAGIC = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
TEXT_KINDS = {"csv", "json", "txt", "md"}
IMAGE_KINDS = {"png", "jpg", "jpeg", "webp", "tif", "tiff"}
# Hâlâ tarayıcı tarafından kullanılan görsel biçimler; SVG bilinçli olarak yoktur.
IMAGE_MAGIC = {
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "webp": (b"RIFF",),
    "tif": (b"II*\x00", b"MM\x00*"),
    "tiff": (b"II*\x00", b"MM\x00*"),
}


class UploadRejected(ValueError):
    """Yüklenen dosya uzantısı veya içerik imzasıyla eşleşmiyor."""


def _suffix(filename: str) -> str:
    return Path((filename or "").replace("\\", "/")).suffix.lower().lstrip(".")


def _text(content: bytes, label: str) -> str:
    if b"\x00" in content:
        raise UploadRejected(f"{label}: metin dosyasında NUL baytı bulundu.")
    for encoding in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UploadRejected(f"{label}: metin kodlaması okunamadı.")


def validate(filename: str, content: bytes, allowed: set[str], label: str = "Dosya") -> str:
    """Dosyayı doğrular ve normalize edilmiş uzantıyı döndürür.

    ``allowed`` küçük harfli uzantı kümesidir. Hata durumunda
    :class:`UploadRejected` yükseltilir; çağıran bunu HTTP 422'ye çevirmelidir.
    """
    suffix = _suffix(filename)
    if suffix not in allowed:
        raise UploadRejected(f"{label}: desteklenmeyen dosya türü (.{suffix or 'yok'}).")
    if not content:
        raise UploadRejected(f"{label}: dosya boş.")
    if suffix == "pdf":
        if b"%PDF-" not in content[:1024]:
            raise UploadRejected(f"{label}: geçerli bir PDF imzası bulunamadı.")
    elif suffix in {"xlsx", "xlsm", "pptx", "docx"}:
        if not content.startswith(ZIP_MAGIC):
            raise UploadRejected(f"{label}: geçerli bir Office/ZIP imzası bulunamadı.")
    elif suffix in IMAGE_KINDS:
        magic = IMAGE_MAGIC.get(suffix, ())
        if not any(content.startswith(item) for item in magic):
            raise UploadRejected(f"{label}: görsel içerik imzası uzantıyla eşleşmiyor.")
        if suffix == "webp" and content[8:12] != b"WEBP":
            raise UploadRejected(f"{label}: geçerli bir WEBP imzası bulunamadı.")
    elif suffix == "wav":
        if content[:4] != b"RIFF" or content[8:12] != b"WAVE":
            raise UploadRejected(f"{label}: geçerli bir PCM WAV imzası bulunamadı.")
    elif suffix == "ifc":
        if b"ISO-10303-21" not in content[:2048]:
            raise UploadRejected(f"{label}: geçerli bir IFC STEP imzası bulunamadı.")
    elif suffix == "dxf":
        text = _text(content[:512 * 1024], label).upper()
        if "SECTION" not in text or ("ENTITIES" not in text and "HEADER" not in text):
            raise UploadRejected(f"{label}: DXF SECTION/ENTITIES yapısı bulunamadı.")
    elif suffix == "dwg":
        if not content.startswith(b"AC10"):
            raise UploadRejected(f"{label}: geçerli bir DWG imzası bulunamadı.")
    elif suffix == "json":
        text = _text(content, label)
        try:
            json.loads(text)
        except json.JSONDecodeError as exc:
            raise UploadRejected(f"{label}: geçerli JSON değil ({exc.msg}).") from exc
    elif suffix in TEXT_KINDS:
        _text(content, label)
    return suffix
