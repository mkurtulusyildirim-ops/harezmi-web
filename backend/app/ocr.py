"""Taranmış PDF ve görsel dosyaları için isteğe bağlı OCR.

Metin katmanı bulunmayan PDF'ler PyMuPDF ile rasterleştirilir ve RapidOCR
(ONNX Runtime) ile okunur. OCR bağımlılıkları eksikse uygulama çalışmaya
devam eder; çağıran taraf ``available()`` ile durumu kontrol edebilir.
"""

from __future__ import annotations

import io
import threading
from typing import Any

_LOCK = threading.Lock()
_ENGINE = None
_ENGINE_ERROR = ""


def available() -> bool:
    """OCR motorunun kullanılabilir olup olmadığını döndürür."""
    try:
        import numpy  # noqa: F401
        import pymupdf  # noqa: F401
        from rapidocr_onnxruntime import RapidOCR  # noqa: F401
        return True
    except Exception:
        return False


def status() -> dict[str, Any]:
    return {
        "available": available(),
        "engine": "PyMuPDF + RapidOCR (ONNX Runtime)",
        "error": _ENGINE_ERROR,
        "note": "OCR yalnızca metin katmanı zayıf olan PDF/görsellerde devreye girer; sonuçlar mühendislik doğrulaması yerine geçmez.",
    }


def _engine_instance():
    global _ENGINE, _ENGINE_ERROR
    if _ENGINE is not None:
        return _ENGINE
    if not available():
        raise RuntimeError("OCR paketleri kurulu değil (pymupdf, rapidocr-onnxruntime).")
    with _LOCK:
        if _ENGINE is None:
            try:
                from rapidocr_onnxruntime import RapidOCR
                _ENGINE = RapidOCR()
            except Exception as exc:  # pragma: no cover - donanım/model hatası
                _ENGINE_ERROR = str(exc)[:500]
                raise RuntimeError(f"OCR motoru başlatılamadı: {_ENGINE_ERROR}") from exc
    return _ENGINE


def _page_image(page) -> Any:
    """PyMuPDF sayfasını RGB numpy dizisine çevirir."""
    import numpy as np
    import pymupdf

    pixmap = page.get_pixmap(dpi=180, colorspace=pymupdf.csRGB, alpha=False)
    return np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width, 3)


def _ocr_image(image: Any) -> tuple[str, float]:
    engine = _engine_instance()
    result, _elapsed = engine(image)
    if not result:
        return "", 0.0
    lines = []
    scores = []
    for item in result:
        if len(item) >= 3:
            text, score = str(item[1] or "").strip(), float(item[2] or 0)
            if text:
                lines.append(text)
                scores.append(score)
    return "\n".join(lines), (sum(scores) / len(scores) if scores else 0.0)


def extract_pdf_text(content: bytes, max_pages: int = 60, ocr_pages: int = 12,
                     sparse_chars: int = 40) -> dict[str, Any]:
    """PDF metnini çıkarır; metin katmanı zayıfsa sayfaları OCR ile okur.

    Dönen ``text`` alanı pypdf metni ile OCR metninin birleşimidir. OCR
    uygulanan sayfa numaraları ve ortalama güven skoru ayrıca raporlanır.
    """
    import pymupdf

    doc = pymupdf.open(stream=content, filetype="pdf")
    if doc.needs_pass:
        raise ValueError("Şifreli PDF dosyası OCR ile okunamaz.")
    texts: list[str] = []
    ocr_indices: list[int] = []
    ocr_scores: list[float] = []
    errors: list[str] = []
    total = min(len(doc), max_pages)
    for index in range(total):
        page = doc[index]
        try:
            page_text = page.get_text("text") or ""
        except Exception:
            page_text = ""
        if len(page_text.strip()) < sparse_chars and len(ocr_indices) < ocr_pages:
            try:
                image = _page_image(page)
                ocr_text, score = _ocr_image(image)
                if ocr_text.strip():
                    ocr_indices.append(index + 1)
                    ocr_scores.append(score)
                    page_text = (page_text + "\n" + ocr_text).strip()
            except Exception as exc:
                errors.append(f"Sayfa {index + 1}: {exc}")
        texts.append(page_text)
    doc.close()
    return {
        "text": "\n".join(texts).strip(),
        "pages": total,
        "ocr_pages": ocr_indices,
        "ocr_applied": bool(ocr_indices),
        "ocr_page_limit": ocr_pages,
        "ocr_score": round(sum(ocr_scores) / len(ocr_scores), 4) if ocr_scores else None,
        "errors": errors[:10],
        "engine": "PyMuPDF + RapidOCR",
    }


def extract_image_text(content: bytes) -> dict[str, Any]:
    """PNG/JPG görselden OCR metni çıkarır."""
    import numpy as np
    from PIL import Image

    image = Image.open(io.BytesIO(content)).convert("RGB")
    array = np.asarray(image)
    text, score = _ocr_image(array)
    return {"text": text, "ocr_score": round(score, 4), "engine": "RapidOCR", "width": image.width, "height": image.height}
