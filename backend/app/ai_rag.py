"""Proje içi anahtar kelime araması ve dosya metni çıkarımı.

Tam vektör veritabanı yerine, proje kayıtlarını (hesaplar, mahaller, künye,
U kütüphanesi, hakediş) Türkçe karakter duyarlı token'lara ayırıp ağırlıklı
anahtar kelime puanıyla arar. Harici model veya embedding servisi gerekmez;
asistanın proje bağlamını daha isabetli toplamasına yarar.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from typing import Any

try:
    import numpy as np
except ImportError:  # pragma: no cover - numpy web ortamında kurulu
    np = None

_VECTOR_DIM = 384
_VECTOR_CACHE: dict[str, Any] = {}

_STOP = {
    "ve", "veya", "ile", "bir", "bu", "şu", "için", "icin", "olan", "olarak", "daha",
    "ne", "nasıl", "nasil", "neden", "mi", "mı", "mu", "mü", "the", "and", "or", "of",
    "in", "to", "is", "are", "what", "how", "proje", "hesap",
}

_MAP = str.maketrans({"ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
                      "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c", "â": "a"})


def tokens(text: Any) -> list[str]:
    norm = str(text or "").translate(_MAP).casefold()
    return [token for token in re.findall(r"[a-z0-9_]{2,}", norm) if token not in _STOP]


def _vector(text: Any) -> Any:
    """Hafif, bağımlılıksız hash vektörü (kelime + karakter üçlüleri)."""
    if np is None:
        return None
    raw = str(text or "")
    key = hashlib.sha1(raw.encode("utf-8")).hexdigest()
    cached = _VECTOR_CACHE.get(key)
    if cached is not None:
        return cached
    vector = np.zeros(_VECTOR_DIM, dtype=np.float32)
    for token in tokens(raw):
        grams = [token]
        if len(token) > 3:
            grams.extend(token[index:index + 3] for index in range(len(token) - 2))
        for gram in grams:
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest()
            vector[int.from_bytes(digest, "big") % _VECTOR_DIM] += 1.0
    norm = float(np.linalg.norm(vector))
    if norm:
        vector /= norm
    if len(_VECTOR_CACHE) > 2000:
        _VECTOR_CACHE.clear()
    _VECTOR_CACHE[key] = vector
    return vector


def _cosine(left: Any, right: Any) -> float:
    if left is None or right is None:
        return 0.0
    return float(np.dot(left, right))


def _flat(value: Any, limit: int = 6000) -> str:
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, default=str)[:limit]
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False, default=str)[:limit]
    return str(value or "")[:limit]


def _snippet(text: str, query_tokens: list[str], size: int = 260) -> str:
    low = text.casefold()
    position = min((low.find(token) for token in query_tokens if low.find(token) >= 0), default=0)
    start = max(0, position - size // 3)
    return ("…" if start else "") + text[start:start + size].replace("\n", " ") + ("…" if start + size < len(text) else "")


def search(project: dict[str, Any], results: list[dict[str, Any]], query: str, limit: int = 8) -> dict[str, Any]:
    query_tokens = tokens(query)
    if not query_tokens:
        return {"query": query, "sonuclar": [], "baglam": ""}
    documents: list[dict[str, Any]] = []
    data = project.get("data", {}) or {}
    kunye = data.get("kunye", {}) or {}
    documents.append({
        "tur": "künye", "baslik": f"Proje künyesi · {project.get('name')}",
        "metin": _flat(kunye), "ref": project.get("id"),
    })
    for room in data.get("mahaller", []) or []:
        documents.append({
            "tur": "mahal", "baslik": f"Mahal · {room.get('ad')}",
            "metin": _flat(room), "ref": room.get("ad"),
        })
    for code, component in ((data.get("u_kutuphane", {}) or {}).get("bilesenler", {}) or {}).items():
        documents.append({
            "tur": "U bileşeni", "baslik": f"U bileşeni · {code}",
            "metin": _flat(component), "ref": code,
        })
    for result in results:
        documents.append({
            "tur": "hesap", "baslik": f"{result.get('label')} · {result.get('module')}",
            "metin": _flat({"girdi": result.get("input"), "sonuc": result.get("result")}) + " " + str(result.get("created", "")),
            "ref": result.get("id"), "module": result.get("module"),
        })
    for period in data.get("hakedis_gerceklesme", []) or []:
        documents.append({
            "tur": "hakediş", "baslik": f"Hakediş #{period.get('hakedis_no')} · {period.get('tarih')}",
            "metin": _flat(period), "ref": period.get("id"),
        })
    query_vector = _vector(query)
    scored = []
    for document in documents:
        doc_tokens = tokens(document["baslik"] + " " + document["metin"])
        if not doc_tokens:
            continue
        counts: dict[str, int] = {}
        for token in doc_tokens:
            counts[token] = counts.get(token, 0) + 1
        keyword_score = sum(min(counts.get(token, 0), 5) for token in query_tokens)
        title_tokens = set(tokens(document["baslik"]))
        keyword_score += sum(3 for token in query_tokens if token in title_tokens)
        semantic_score = _cosine(query_vector, _vector(document["baslik"] + " " + document["metin"]))
        if not keyword_score and semantic_score < 0.12:
            continue
        score = keyword_score + 8.0 * semantic_score
        if score:
            scored.append((score, keyword_score, semantic_score, document))
    scored.sort(key=lambda item: (-item[0], item[3]["tur"]))
    found = []
    for score, keyword_score, semantic_score, document in scored[:limit]:
        found.append({
            "tur": document["tur"], "baslik": document["baslik"], "ref": document.get("ref"),
            "skor": round(score, 3), "anahtar_skor": keyword_score,
            "vektor_skor": round(semantic_score, 3),
            "ozet": _snippet(document["metin"], query_tokens),
        })
    context = "\n".join(f"[{item['tur']}] {item['baslik']}: {item['ozet']}" for item in found)
    return {
        "query": query, "sonuclar": found, "baglam": context[:10000],
        "yontem": "hibrit_anahtar_kelime_vektor" if np is not None else "anahtar_kelime",
    }


def analyze_file(content: bytes, filename: str = "") -> dict[str, Any]:
    """PDF/Excel/CSV/JSON/metin dosyasından asistanın kullanacağı metni çıkarır."""
    suffix = (filename or "").lower().rsplit(".", 1)[-1]
    text = ""
    pages = None
    sheets: dict[str, Any] = {}
    ocr_meta: dict[str, Any] | None = None
    if suffix == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        pages = len(reader.pages)
        text = "\n".join((page.extract_text() or "") for page in reader.pages[:100])
        if len(re.sub(r"\s+", "", text)) < 80:
            try:
                from . import ocr

                if ocr.available():
                    ocr_result = ocr.extract_pdf_text(content, max_pages=min(100, pages))
                    text = (text + "\n" + ocr_result["text"]).strip()
                    ocr_meta = ocr_result
                else:
                    ocr_meta = {"ocr_applied": False, "errors": ["OCR paketleri kurulu değil."]}
            except Exception as exc:
                ocr_meta = {"ocr_applied": False, "errors": [str(exc)[:300]]}
    elif suffix in ("png", "jpg", "jpeg", "webp", "tif", "tiff"):
        from . import ocr

        image_result = ocr.extract_image_text(content)
        text = image_result.get("text", "")
        ocr_meta = {**image_result, "ocr_applied": bool(text)}
    elif suffix in ("xlsx", "xlsm"):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), data_only=True, read_only=True)
        for ws in wb.worksheets[:12]:
            rows = []
            for index, row in enumerate(ws.iter_rows(values_only=True)):
                if index >= 200:
                    break
                rows.append([str(value) if value is not None else "" for value in row[:30]])
            sheets[ws.title] = rows
            text += f"\n## {ws.title}\n" + "\n".join("\t".join(row) for row in rows[:200])
    elif suffix == "csv":
        text = content.decode("utf-8-sig", errors="replace")[:200000]
    elif suffix == "json":
        parsed = json.loads(content.decode("utf-8-sig", errors="replace"))
        text = json.dumps(parsed, ensure_ascii=False, indent=2)[:200000]
    else:
        text = content.decode("utf-8-sig", errors="replace")[:200000]
    text = text.strip()
    if not text:
        raise ValueError("Dosyadan okunabilir metin çıkarılamadı. Taranmış PDF için OCR gerekir.")
    return {
        "dosya": filename, "uzanti": suffix, "sayfa_sayisi": pages,
        "sayfalar": sheets, "metin": text[:60000], "metin_uzunlugu": len(text),
        "ozet": text[:1200], "ocr": ocr_meta,
        "notlar": "Dosya metni asistana bağlam olarak verilir; OCR/çıkarım sonuçlarının mühendislik doğrulaması ayrıca yapılmalıdır.",
    }

