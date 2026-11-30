"""PDF raporu ve DXF çizimi çıkarımı, standart denetimi ve projeye aktarım.

Masaüstü ``ui/pdf_denetimi.py`` ve ``ui/dxf_denetimi.py`` akışlarının web
karşılığıdır. PDF tarafında pypdf metni üzerinden U değeri/mahal tabloları,
DXF tarafında ezdxf üzerinden katman/geometri/etiket verisi çıkarılır.
Sonuçlar projeye aktarılmadan önce kullanıcıya denetim tablosu olarak sunulur.
"""

from __future__ import annotations

import html
import io
import math
import re
from collections import Counter
from typing import Any, Iterable

DISCIPLINES = {
    "havalandirma": {
        "ad": "Havalandırma",
        "symbol_layers": ["MENFEZ", "FITTING"],
        "line_layer": "KANAL",
        "symbol_word": "menfez",
        "pdf_key": "menfez_sayisi",
        "description": "Kanal hatları + menfez/fitting sembolleri",
    },
    "isitma": {
        "ad": "Isıtma",
        "symbol_layers": ["RADYATOR", "RADYATÖR", "RADYATORLER"],
        "line_layer": "BORU",
        "symbol_word": "radyat",
        "pdf_key": "radyator_sayisi",
        "description": "Boru hatları + radyatör sembolleri",
    },
    "sihhi": {
        "ad": "Sıhhi Tesisat",
        "symbol_layers": ["ARMATUR", "ARMATÜR", "SU_CIHAZI"],
        "line_layer": "BORU",
        "symbol_word": "armat",
        "pdf_key": "armatur_sayisi",
        "description": "Su/atık su boru hatları + armatür sembolleri",
    },
    "yangin": {
        "ad": "Yangın",
        "symbol_layers": ["SPRINKLER", "HIDRANT", "YANGIN_DOLABI"],
        "line_layer": "BORU",
        "symbol_word": "sprinkler",
        "pdf_key": "sprinkler_sayisi",
        "description": "Yangın boru hatları + sprinkler/hidrant sembolleri",
    },
}

_RELIABLE_CLOSED = ("LWPOLYLINE", "POLYLINE", "CIRCLE")
_UNRELIABLE = ("3DFACE", "SOLID", "HATCH", "SPLINE", "MESH", "REGION")

_ROOM_WORDS = (
    "mahal", "oda", "sınıf", "sinif", "ofis", "koridor", "banyo", "mutfak",
    "salon", "yatak", "ameliyat", "poliklinik", "laboratuvar", "depo",
    "lobi", "restoran", "mağaza", "magaza", "üretim", "uretim", "teknik",
    "otopark", "sığınak", "siginak", "toplantı", "toplanti", "kütüphane",
    "kutuphane", "yemekhane", "spor", "soyunma", "fitness", "avm", "daire",
)

_COMMON_WORDS = {
    "u", "k", "ts", "ashrae", "din", "en", "iso", "w", "m2", "m²", "kw",
    "toplam", "mahal", "duvar", "cati", "çatı", "taban", "pencere", "kapi",
    "kapı", "yatay", "dusey", "düşey", "mm", "cm", "m", "adet",
}


def _num(value: Any) -> float | None:
    """Türkçe/İngilizce ondalık ayırıcılı metni güvenli sayıya çevirir."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    text = str(value).strip().replace(" ", "")
    if not text:
        return None
    # Kodlar (DD2, CP1) sayı gibi ayrıştırılmamalıdır.
    if re.search(r"[A-Za-zÇĞİŞÜçğıöşü]", text):
        return None
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    text = re.sub(r"[^0-9eE+\-.]", "", text)
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _norm(text: str) -> str:
    text = str(text or "").casefold().replace("ı", "i").replace("İ", "i")
    for a, b in (("ş", "s"), ("ğ", "g"), ("ü", "u"), ("ö", "o"), ("ç", "c"), ("â", "a")):
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def _component_type(kod: str, description: str = "") -> str:
    text = _norm(kod + " " + description)
    if any(k in text for k in ("pencere", "cam", "cp", "çp", "ip", "ik", "dk", "kapı", "kapi", "saydam")):
        return "pencere"
    if any(k in text for k in ("cati", "çatı", "tav", "ct", "çt", "roof")):
        return "cati"
    if any(k in text for k in ("döseme", "döşeme", "doseme", "taban", "zemin", "do", "dö")):
        return "taban"
    if "iç duvar" in text or "ic duvar" in text:
        return "ic_duvar"
    return "duvar"


def _display_type(tip: str) -> str:
    return {
        "pencere": "Pencere / saydam",
        "cati": "Çatı",
        "taban": "Döşeme / taban",
        "ic_duvar": "İç duvar",
        "duvar": "Dış duvar",
    }.get(tip, tip)


def _valid_component_code(code: str) -> bool:
    code = str(code or "").strip(" .,:;-")
    if len(code) < 2 or len(code) > 14:
        return False
    if _norm(code) in _COMMON_WORDS:
        return False
    if not re.search(r"[A-Za-zÇĞİŞÜçğıöşü]", code):
        return False
    # Kısa kodlarda en az bir rakam veya ayırt edici büyük harf dizisi beklenir.
    return bool(re.search(r"\d", code)) or code.isupper() or len(code) >= 3


def _component_from_line(line: str) -> dict[str, Any] | None:
    """Tek satırdan kod + U değeri çıkarır; belirsiz satırları atlar."""
    line = re.sub(r"\s+", " ", str(line or "")).strip()
    if not line or len(line) < 5:
        return None
    candidates: list[float] = []
    # U=0.45, U : 0,45 veya K= biçimleri önceliklidir.
    for match in re.finditer(r"(?:U|K)\s*[=:]\s*(\d+(?:[.,]\d+)?)", line, re.IGNORECASE):
        number = _num(match.group(1))
        if number is not None and 0.05 <= number <= 8:
            candidates.append(number)
    # Kodun hemen ardından gelen ondalıklı sayılar.
    for match in re.finditer(r"(?<![\d.,])(\d+[.,]\d{2,4})(?![\d.,])", line):
        number = _num(match.group(1))
        if number is not None and 0.05 <= number <= 8:
            candidates.append(number)
    if not candidates:
        return None
    code_match = re.search(r"\b([A-ZÇĞİŞÜ][A-Z0-9ÇĞİŞÜ_.\-]{1,13})\b", line)
    if not code_match:
        return None
    code = code_match.group(1).strip(" .,:;-")
    if not _valid_component_code(code):
        return None
    # U değeri genellikle satırın sonunda veya 'U=' sonrasındadır.
    u_value = candidates[-1]
    description = line[code_match.end():].strip(" -:|")
    description = re.sub(r"(?:U|K)\s*[=:]?\s*[\d.,]+.*$", "", description, flags=re.IGNORECASE).strip(" -:|")
    if len(description) > 120:
        description = description[:120]
    return {
        "kod": code,
        "u": round(u_value, 5),
        "tip": _component_type(code, description),
        "aciklama": description or _display_type(_component_type(code, description)),
    }


def extract_components(text: str) -> list[dict[str, Any]]:
    """PDF metninden yapı bileşeni/U değeri satırlarını çıkarır."""
    found: dict[str, dict[str, Any]] = {}
    for raw in str(text or "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            continue
        low = _norm(line)
        if not any(word in low for word in ("u", "k", "duvar", "pencere", "cati", "taban", "döseme", "doseme", "yalıtım", "yalitim")):
            # Yalnızca kod + sayı satırları da olabilir; tamamen eleme yapma.
            if not re.match(r"^[A-ZÇĞİŞÜ]{2,}", line):
                continue
        component = _component_from_line(line)
        if not component:
            continue
        old = found.get(component["kod"])
        if old is None or component["u"] > 0 and (old["u"] <= 0 or len(component["aciklama"]) > len(old["aciklama"])):
            found[component["kod"]] = component
    return sorted(found.values(), key=lambda item: item["kod"])


def _room_header(line: str) -> tuple[str, float | None] | None:
    """'Mahal: Salon 30 m²' veya 'Salon 30,5 m2' satırını ayrıştırır."""
    line = re.sub(r"\s+", " ", str(line or "")).strip()
    if not line:
        return None
    low = _norm(line)
    if not any(word in low for word in _ROOM_WORDS):
        return None
    match = re.search(
        r"(?P<ad>(?:[A-ZÇĞİŞÜ][\wÇĞİŞÜçğıöşü .\-/]{1,80}?))\s*[:\-]?\s*"
        r"(?:alan|area)?\s*[=:]?\s*(?P<alan>\d+(?:[.,]\d+)?)\s*m(?:2|²)",
        line,
        re.IGNORECASE,
    )
    if not match:
        # Başlıkta alan yoksa yalnızca "Mahal: Salon" satırını kabul et.
        only = re.search(r"(?:mahal|oda|room)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if only:
            return only.group(1).strip()[:120], None
        return None
    name = re.sub(r"^(?:mahal|oda|room)\s*[:\-]\s*", "", match.group("ad").strip(), flags=re.IGNORECASE)
    name = name.strip(" -:|")
    if not name or _norm(name) in _COMMON_WORDS:
        return None
    return name[:120], _num(match.group("alan"))


def extract_rooms(text: str) -> list[dict[str, Any]]:
    """PDF metninden mahal ve mahal elemanı satırlarını çıkarır."""
    lines = [re.sub(r"\s+", " ", line).strip() for line in str(text or "").splitlines()]
    rooms: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in lines:
        header = _room_header(line)
        if header:
            name, area = header
            current = {"ad": name, "alan_m2": area or 0.0, "yukseklik_m": 3.0, "kat": "PDF", "elemanlar": []}
            rooms.append(current)
            continue
        if current is None:
            continue
        # Mahal altındaki eleman satırı: kod yön l h alan adet net_alan u dt
        parts = line.split()
        if len(parts) < 6:
            continue
        code = parts[0].strip(" .,:;")
        if not _valid_component_code(code):
            continue
        direction_index = next((i for i, part in enumerate(parts[1:6], 1) if part.upper() in {"D", "B", "G", "K", "KD", "KB", "GD", "GB", "-"}), None)
        direction = parts[direction_index].upper() if direction_index is not None else "-"
        if direction_index is not None and len(parts) >= direction_index + 7:
            # Masaüstü sırası: kod yön l h brüt_alan adet net_alan U ΔT
            length = _num(parts[direction_index + 1]) or 0.0
            height_element = _num(parts[direction_index + 2]) or 0.0
            gross = _num(parts[direction_index + 3]) or 0.0
            count = int(_num(parts[direction_index + 4]) or 1)
            area = _num(parts[direction_index + 5]) or gross
            u_value = _num(parts[direction_index + 6])
        else:
            numbers = [_num(part) for part in parts]
            numbers = [number for number in numbers if number is not None]
            if len(numbers) < 3:
                continue
            u_values = [number for number in numbers if 0.05 <= number <= 8]
            if not u_values:
                continue
            u_value = u_values[-1]
            areas = [number for number in numbers if 0.5 <= number <= 100000]
            area = areas[-2] if len(areas) >= 2 and areas[-2] != u_value else (areas[-1] if areas else 0)
            count = next((int(number) for number in numbers if float(number).is_integer() and 1 <= number <= 1000), 1)
            length = height_element = 0.0
        if u_value is None or not 0.05 <= u_value <= 8:
            continue
        current["elemanlar"].append({
            "ad": code,
            "kod": code,
            "tip": _display_type(_component_type(code, line)),
            "yon": direction,
            "alan_m2": round(float(area or 0), 3),
            "u_w_m2k": round(u_value, 4),
            "adet": max(1, count),
            "uzunluk_m": round(float(length or 0), 3),
            "eleman_yukseklik_m": round(float(height_element or 0), 3),
        })
    # Aynı mahal başlığı birden çok sayfada tekrar ederse birleştir.
    merged: dict[str, dict[str, Any]] = {}
    for room in rooms:
        key = _norm(room["ad"])
        if key in merged:
            merged[key]["elemanlar"].extend(room["elemanlar"])
            merged[key]["alan_m2"] = merged[key]["alan_m2"] or room["alan_m2"]
        else:
            merged[key] = room
    return list(merged.values())



def _standard_limits(city: str) -> dict[str, Any]:
    from data.references import u_referans

    bolge = int(u_referans.bolge_getir(city or "İSTANBUL") or 2)
    ts825 = u_referans.TS825_LIMITLER.get(bolge, {})
    ashrae = u_referans.ASHRAE_90_1_LIMITS.get(bolge, (0.7, 0.35, 2.8, 0.4))
    return {
        "sehir": city or "İSTANBUL",
        "bolge": bolge,
        "td": u_referans.td_getir(city or "İSTANBUL"),
        "duvar": min(float(ts825.get("duvar", ashrae[0])), float(ashrae[0])),
        "cati": min(float(ts825.get("cati", ashrae[2])), float(ashrae[2])),
        "taban": min(float(ts825.get("taban", ashrae[3])), float(ashrae[3])),
        "pencere": float(ashrae[1]),
        "kaynak": "TS 825 + ASHRAE 90.1",
    }


def check_components(components: Iterable[dict[str, Any]], city: str = "İSTANBUL") -> list[dict[str, Any]]:
    limits = _standard_limits(city)
    rows: list[dict[str, Any]] = []
    for component in components:
        tip = component.get("tip") or _component_type(component.get("kod", ""), component.get("aciklama", ""))
        if tip == "ic_duvar":
            rows.append({**component, "limit": None, "durum": "iç duvar · TS 825 dış zarf limiti uygulanmaz", "limit_tipi": "ic_duvar"})
            continue
        limit = limits.get(tip)
        if limit is None:
            rows.append({**component, "limit": None, "durum": "sınıflandırılamadı", "limit_tipi": tip})
            continue
        u_value = float(component.get("u") or 0)
        rows.append({
            **component,
            "limit": limit,
            "limit_tipi": tip,
            "fark": round(u_value - limit, 5),
            "durum": "uygun" if u_value <= limit + 1e-9 else "limit üstü",
        })
    return rows


def inspect_pdf(content: bytes, filename: str = "", city: str = "İSTANBUL") -> dict[str, Any]:
    """PDF raporunu okur, U bileşenlerini/mahalleri ve standart denetimini döndürür."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    if reader.is_encrypted:
        raise ValueError("Şifreli PDF dosyası denetlenemez.")
    pages = []
    texts = []
    for index, page in enumerate(reader.pages[:100]):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        texts.append(text)
        pages.append({
            "sayfa": index + 1,
            "genislik_pt": float(page.mediabox.width),
            "yukseklik_pt": float(page.mediabox.height),
            "metin_uzunlugu": len(text),
        })
    full_text = "\n".join(texts)
    # Metin katmanı çok zayıfsa taranmış PDF kabul edip OCR ile okunur.
    ocr_meta: dict[str, Any] | None = None
    if len(re.sub(r"\s+", "", full_text)) < 80:
        try:
            from . import ocr

            if ocr.available():
                ocr_result = ocr.extract_pdf_text(content, max_pages=min(60, len(reader.pages)))
                if ocr_result["text"]:
                    full_text = (full_text + "\n" + ocr_result["text"]).strip()
                ocr_meta = ocr_result
            else:
                ocr_meta = {"ocr_applied": False, "errors": ["OCR paketleri kurulu değil."]}
        except Exception as exc:
            ocr_meta = {"ocr_applied": False, "errors": [str(exc)[:300]]}
    components = extract_components(full_text)
    rooms = extract_rooms(full_text)
    sembol_sayilari = {
        "menfez_sayisi": len(re.findall(r"(?im)^\s*\d+\s+[^\n]*menfez", full_text)),
        "radyator_sayisi": len(re.findall(r"(?im)^\s*\d+\s+[^\n]*radyat", full_text)),
        "armatur_sayisi": len(re.findall(r"(?im)^\s*\d+\s+[^\n]*armat", full_text)),
        "sprinkler_sayisi": len(re.findall(r"(?im)^\s*\d+\s+[^\n]*sprinkler", full_text)),
    }
    checks = check_components(components, city)
    warnings = [
        f"{row['kod']}: U={row['u']:.3f} > limit {row['limit']:.2f} ({_display_type(row['limit_tipi'])})"
        for row in checks if row.get("durum") == "limit üstü"
    ]
    if not components and not rooms:
        if ocr_meta and ocr_meta.get("ocr_applied"):
            warnings.append("OCR uygulandı ancak denetlenebilir U bileşeni veya mahal çıkarılamadı; görüntü kalitesini ve dil/ondalık ayarını kontrol edin.")
        else:
            warnings.append("PDF içinden denetlenebilir U bileşeni veya mahal çıkarılamadı; taranmış PDF için OCR gerekebilir.")
    discipline = "u_degeri" if components and not rooms else "mahal_isi_kaybi" if rooms else "bilinmiyor"
    return {
        "tur": "pdf",
        "dosya": filename,
        "sayfa_sayisi": len(reader.pages),
        "sayfalar": pages,
        "metin_onizleme": full_text[:12000],
        "metin_uzunlugu": len(full_text),
        "disiplin": discipline,
        "bilesenler": checks,
        "mahaller": rooms,
        "limitler": _standard_limits(city),
        "uyarilar": warnings,
        "kontrol_ozeti": {
            "bilesen": len(components),
            "uygun": sum(1 for row in checks if row.get("durum") == "uygun"),
            "limit_ustu": sum(1 for row in checks if row.get("durum") == "limit üstü"),
            "mahal": len(rooms),
        },
        "sembol_sayilari": sembol_sayilari,
        "ocr": ocr_meta or {"ocr_applied": False, "ocr_pages": [], "ocr_score": None, "errors": []},
        "notlar": "Çıkarım metin/tablo katmanına, metin yoksa isteğe bağlı OCR'ya dayanır. OCR değerleri özellikle ondalık ayırıcı ve sembol karışmaları açısından aktarım öncesi doğrulanmalıdır.",
    }



def _discipline(discipline: str | None) -> dict[str, Any]:
    return DISCIPLINES.get(str(discipline or "havalandirma"), DISCIPLINES["havalandirma"])


def _layer_types(layer_data: dict[str, dict[str, int]], layer: str) -> dict[str, int]:
    return layer_data.get(layer, {})


def _closed_count(types: dict[str, int]) -> int:
    return sum(types.get(t, 0) for t in _RELIABLE_CLOSED)


def _unreliable_count(types: dict[str, int]) -> int:
    return sum(types.get(t, 0) for t in _UNRELIABLE)


def check_dxf(data: dict[str, Any], discipline: str = "havalandirma", report: dict[str, Any] | None = None) -> dict[str, Any]:
    config = _discipline(discipline)
    warnings: list[str] = []
    notes: list[str] = []
    layer_geometry = {str(key).upper(): value for key, value in (data.get("katman_geometri", {}) or {}).items()}
    texts = data.get("metinler", [])
    for layer in config["symbol_layers"]:
        types = _layer_types(layer_geometry, str(layer).upper())
        total = types.get("toplam", 0)
        reliable = _closed_count(types)
        unreliable = _unreliable_count(types)
        text_count = sum(1 for text in texts if str(text.get("katman", "")).upper() == str(layer).upper())
        if total == 0:
            warnings.append(f"[{layer}] Katman boş; beklenen {config['ad']} sembolü çizilmemiş.")
            continue
        if reliable == 0 and unreliable > 0:
            notes.append(f"[{layer}] {unreliable} adet güvenilmez 3B/taralı nesne var; sembol sayımı geometriden doğrulanamıyor.")
            if text_count:
                notes.append(f"[{layer}] {text_count} metin etiketi var.")
            continue
        if reliable > 0 and text_count and reliable != text_count:
            warnings.append(f"[{layer}] {reliable} kapalı şekil ile {text_count} metin etiketi sayısı uyuşmuyor.")
        elif reliable > 0 and text_count == 0:
            notes.append(f"[{layer}] {reliable} kapalı şekil var, metin etiketi yok.")
    line_layer = config["line_layer"]
    line_types = _layer_types(layer_geometry, str(line_layer).upper())
    if line_types.get("toplam", 0) == 0:
        warnings.append(f"[{line_layer}] Hat katmanı boş veya yok; {config['ad']} çizimi eksik olabilir.")
    word = config["symbol_word"].lower()
    for text in texts:
        layer = str(text.get("katman", "")).upper()
        content = str(text.get("icerik", "")).lower()
        if word in content and layer == line_layer.upper():
            warnings.append(f"[{line_layer}] '{config['symbol_word']}' etiketi hat katmanında; sembol yanlış katmana taşınmış olabilir.")
    if report and report.get("durum") == "basarili":
        count = int(report.get(config["pdf_key"], 0) or 0)
        correct_layers = {str(x).upper() for x in config["symbol_layers"]}
        in_layer = sum(1 for text in texts if str(text.get("katman", "")).upper() in correct_layers and word in str(text.get("icerik", "")).lower())
        other_layer = sum(1 for text in texts if str(text.get("katman", "")).upper() not in correct_layers and word in str(text.get("icerik", "")).lower())
        total = in_layer + other_layer
        if count and total:
            if count != total:
                warnings.append(f"Rapor {count} {config['symbol_word']} diyor, çizim {total} gösteriyor; sayı uyumsuz.")
            elif other_layer:
                warnings.append(f"Sayı tutuyor ({count}) ancak {other_layer} sembol yanlış katmanda.")
            else:
                notes.append(f"Rapor ve çizim sembol sayısı uyumlu ({count}).")
    existing = {str(layer.get("ad", "")).upper() for layer in data.get("katmanlar", [])}
    expected = {str(x).upper() for x in config["symbol_layers"]} | {line_layer.upper()}
    if line_layer.upper() not in existing:
        warnings.append(f"'{line_layer}' katmanı hiç yok.")
    return {
        "disiplin": discipline,
        "disiplin_adi": config["ad"],
        "aciklama": config["description"],
        "uyarilar": warnings,
        "bilgi_notlari": notes,
        "ozet": {
            "metin_sayisi": len(texts),
            "katman_sayisi": len(data.get("katmanlar", [])),
            "varlik_sayisi": sum(data.get("entity_sayilari", {}).values()),
            "beklenen_katmanlar": sorted(expected),
        },
    }



def _aci_color(color: int) -> str:
    palette = {
        1: "#ef4444", 2: "#f59e0b", 3: "#22c55e", 4: "#06b6d4", 5: "#3b82f6",
        6: "#a855f7", 7: "#e2e8f0", 8: "#94a3b8", 9: "#cbd5e1", 250: "#0f172a",
    }
    return palette.get(int(color or 7), "#e2e8f0")


def _entity_points(entity) -> list[tuple[float, float]]:
    kind = entity.dxftype()
    try:
        if kind == "LINE":
            return [(float(entity.dxf.start.x), float(entity.dxf.start.y)), (float(entity.dxf.end.x), float(entity.dxf.end.y))]
        if kind == "LWPOLYLINE":
            return [(float(x), float(y)) for x, y, *_ in entity.get_points()]
        if kind == "POLYLINE":
            return [(float(vertex.dxf.location.x), float(vertex.dxf.location.y)) for vertex in entity.vertices]
        if kind == "CIRCLE":
            center = entity.dxf.center
            radius = float(entity.dxf.radius)
            return [(float(center.x) - radius, float(center.y) - radius), (float(center.x) + radius, float(center.y) + radius)]
        if kind == "ARC":
            center = entity.dxf.center
            radius = float(entity.dxf.radius)
            start = math.radians(float(entity.dxf.start_angle))
            end = math.radians(float(entity.dxf.end_angle))
            if end < start:
                end += 2 * math.pi
            return [(float(center.x) + radius * math.cos(start), float(center.y) + radius * math.sin(start)),
                    (float(center.x) + radius * math.cos(end), float(center.y) + radius * math.sin(end))]
        if kind in ("TEXT", "MTEXT"):
            point = entity.dxf.insert
            return [(float(point.x), float(point.y))]
        if kind == "INSERT":
            point = entity.dxf.insert
            return [(float(point.x), float(point.y))]
        if kind == "SPLINE":
            points = list(entity.flattening(0.25))
            return [(float(point.x), float(point.y)) for point in points] or []
    except Exception:
        return []
    return []


def dxf_svg(doc, max_entities: int = 6000) -> str:
    """Model uzayını bağımlılık gerektirmeyen SVG önizlemeye çevirir."""
    entities = []
    min_x = min_y = math.inf
    max_x = max_y = -math.inf
    for entity in doc.modelspace():
        if len(entities) >= max_entities:
            break
        points = _entity_points(entity)
        if not points:
            continue
        for x, y in points:
            if not (math.isfinite(x) and math.isfinite(y)):
                continue
            min_x, min_y = min(min_x, x), min(min_y, y)
            max_x, max_y = max(max_x, x), max(max_y, y)
        entities.append((entity, points))
    if not entities or not math.isfinite(min_x):
        return ""
    width = max(max_x - min_x, 1.0)
    height = max(max_y - min_y, 1.0)
    pad = max(width, height) * 0.03
    view_x, view_y = min_x - pad, min_y - pad
    view_w, view_h = width + 2 * pad, height + 2 * pad
    stroke = max(view_w, view_h) / 900
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_x:.3f} {view_y:.3f} {view_w:.3f} {view_h:.3f}" '
        f'preserveAspectRatio="xMidYMid meet" role="img" aria-label="DXF çizim önizlemesi">',
        f'<rect x="{view_x:.3f}" y="{view_y:.3f}" width="{view_w:.3f}" height="{view_h:.3f}" fill="#0f172a"/>',
    ]
    for entity, points in entities:
        kind = entity.dxftype()
        try:
            color = _aci_color(getattr(entity.dxf, "color", 7))
        except Exception:
            color = "#e2e8f0"
        if kind == "LINE" and len(points) >= 2:
            parts.append(f'<line x1="{points[0][0]:.3f}" y1="{points[0][1]:.3f}" x2="{points[1][0]:.3f}" y2="{points[1][1]:.3f}" stroke="{color}" stroke-width="{stroke:.3f}"/>')
        elif kind in ("LWPOLYLINE", "POLYLINE") and points:
            path = " ".join(f"{'M' if i == 0 else 'L'} {x:.3f} {y:.3f}" for i, (x, y) in enumerate(points))
            if getattr(entity, "closed", False):
                path += " Z"
            parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{stroke:.3f}"/>')
        elif kind == "CIRCLE" and len(points) >= 2:
            center_x = (points[0][0] + points[1][0]) / 2
            center_y = (points[0][1] + points[1][1]) / 2
            radius = (points[1][0] - points[0][0]) / 2
            parts.append(f'<circle cx="{center_x:.3f}" cy="{center_y:.3f}" r="{radius:.3f}" fill="none" stroke="{color}" stroke-width="{stroke:.3f}"/>')
        elif kind == "ARC" and len(points) >= 2:
            parts.append(f'<path d="M {points[0][0]:.3f} {points[0][1]:.3f} L {points[1][0]:.3f} {points[1][1]:.3f}" stroke="{color}" stroke-width="{stroke:.3f}"/>')
        elif kind in ("TEXT", "MTEXT") and points:
            content = getattr(entity.dxf, "text", None) or getattr(entity, "text", "")
            content = re.sub(r"\\[A-Za-z][^;]*;", "", str(content or ""))
            size = max(view_w, view_h) / 90
            parts.append(f'<text x="{points[0][0]:.3f}" y="{points[0][1]:.3f}" fill="{color}" font-size="{size:.3f}" font-family="Segoe UI, sans-serif">{html.escape(content[:80])}</text>')
        elif kind == "INSERT" and points:
            radius = max(view_w, view_h) / 250
            parts.append(f'<circle cx="{points[0][0]:.3f}" cy="{points[0][1]:.3f}" r="{radius:.3f}" fill="{color}"/>')
    parts.append("</svg>")
    return "".join(parts)



def inspect_dxf(content: bytes, filename: str = "", discipline: str = "havalandirma", report: dict[str, Any] | None = None) -> dict[str, Any]:
    """DXF dosyasını onarım modunda okur; katman, nesne, metin ve denetim verir."""
    if content[:6].upper() in (b"AC1012", b"AC1014", b"AC1015", b"AC1018", b"AC1021", b"AC1024", b"AC1027", b"AC1032"):
        raise ValueError("DWG dosyası doğrudan okunamaz; DXF'e dönüştürüp yükleyin (ODA File Converter).")
    import ezdxf
    from ezdxf import recover

    try:
        doc, auditor = recover.read(io.BytesIO(content))
    except Exception:
        text = content.decode("utf-8-sig", errors="replace")
        doc = ezdxf.read(io.StringIO(text))
        auditor = doc.audit()
    model = doc.modelspace()
    counts = Counter(entity.dxftype() for entity in model)
    layer_geometry: dict[str, dict[str, int]] = {}
    texts: list[dict[str, Any]] = []
    inserts: list[dict[str, Any]] = []
    for index, entity in enumerate(model):
        kind = entity.dxftype()
        layer = str(getattr(entity.dxf, "layer", "0"))
        bucket = layer_geometry.setdefault(layer, {"toplam": 0})
        bucket[kind] = bucket.get(kind, 0) + 1
        bucket["toplam"] += 1
        if kind == "TEXT":
            texts.append({"icerik": str(entity.dxf.text), "katman": layer, "konum": [float(entity.dxf.insert.x), float(entity.dxf.insert.y)]})
        elif kind == "MTEXT":
            texts.append({"icerik": str(entity.text), "katman": layer, "konum": [float(entity.dxf.insert.x), float(entity.dxf.insert.y)]})
        elif kind == "INSERT":
            inserts.append({"blok_adi": str(entity.dxf.name), "katman": layer, "konum": [float(entity.dxf.insert.x), float(entity.dxf.insert.y)]})
        if index >= 50000:
            break
    data = {
        "katmanlar": [
            {"ad": layer.dxf.name, "renk": int(layer.dxf.color), "acik": layer.is_on(), "kilitli": layer.is_locked()}
            for layer in doc.layers
        ],
        "varliklar": dict(counts),
        "entity_sayilari": dict(counts),
        "katman_geometri": layer_geometry,
        "metinler": texts[:2000],
        "insert_noktalari": inserts[:2000],
        "hatalar": [str(error) for error in auditor.errors],
        "duzeltmeler": [str(fix) for fix in auditor.fixes],
    }
    check = check_dxf(data, discipline, report)
    try:
        preview = dxf_svg(doc)
    except Exception:
        preview = ""
    return {
        "tur": "dxf",
        "dosya": filename,
        **data,
        "denetim": check,
        "uyarilar": check["uyarilar"],
        "bilgi_notlari": check["bilgi_notlari"],
        "denetim_ozeti": check["ozet"],
        "rapor_sayilari": report or {},
        "onizleme_svg": preview,
        "notlar": "DXF katman/nesne/etiket ve disiplin çapraz denetimidir; hidrolik veya yangın uygunluk onayı değildir.",
    }



def import_pdf_payload(project: dict, payload: dict[str, Any]) -> dict[str, Any]:
    """PDF denetiminden seçilen bileşen ve mahalleri proje verisine yazar."""
    data = project["data"]
    kunye = data.get("kunye", {}) or {}
    city = payload.get("sehir") or kunye.get("sehir") or "İSTANBUL"
    lib = data.setdefault("u_kutuphane", {"bilesenler": {}, "saydamlar": {}})
    components = payload.get("bilesenler") or []
    rooms = payload.get("mahaller") or []
    added_components = 0
    added_rooms = 0
    updated_rooms = 0
    for component in components:
        code = str(component.get("kod", "")).strip()
        u_value = _num(component.get("u"))
        if not code or u_value is None or not 0.01 <= u_value <= 20:
            continue
        old = lib.setdefault("bilesenler", {}).get(code)
        lib["bilesenler"][code] = {
            "proje_adi": project.get("name", ""),
            "sehir": city,
            "bilesen_tipi": _display_type(component.get("tip", "duvar")),
            "kod": code,
            "katmanlar": (old or {}).get("katmanlar", []) if isinstance(old, dict) else [],
            "u_val": round(u_value, 5),
            "kaynak": "PDF denetimi",
        }
        added_components += 1
    mahaller = data.setdefault("mahaller", [])
    by_name = {str(room.get("ad", "")).strip().casefold(): room for room in mahaller}
    for room in rooms:
        name = str(room.get("ad", "")).strip()
        if not name:
            continue
        area = _num(room.get("alan_m2")) or 0.0
        height = _num(room.get("yukseklik_m")) or 3.0
        elements = []
        for element in room.get("elemanlar") or []:
            code = str(element.get("kod") or element.get("ad") or "").strip()
            u_value = _num(element.get("u_w_m2k", element.get("u")))
            if not code or u_value is None:
                continue
            elements.append({
                "ad": code, "kod": code, "tip": element.get("tip") or _display_type(_component_type(code)),
                "yon": element.get("yon", "-"), "alan_m2": _num(element.get("alan_m2")) or 0.0,
                "u_w_m2k": u_value, "adet": int(_num(element.get("adet")) or 1),
                "uzunluk_m": _num(element.get("uzunluk_m")) or 0.0,
                "eleman_yukseklik_m": _num(element.get("eleman_yukseklik_m")) or 0.0,
            })
        key = name.casefold()
        target = by_name.get(key)
        if target is None:
            target = {"ad": name, "alan_m2": area, "yukseklik_m": height, "kat": room.get("kat", "PDF"), "kisi_sayisi": 2}
            mahaller.append(target)
            by_name[key] = target
            added_rooms += 1
        else:
            target["alan_m2"] = area or target.get("alan_m2", 0)
            target["yukseklik_m"] = height or target.get("yukseklik_m", 3)
            updated_rooms += 1
        target["isi_kaybi_girdisi"] = {
            "mahal_adi": name,
            "ic_sicaklik_c": 20,
            "dis_sicaklik_c": _standard_limits(city)["td"],
            "mahal_alan_m2": target.get("alan_m2", area),
            "yukseklik_m": target.get("yukseklik_m", height),
            "elemanlar": elements,
        }
        target["kaynak"] = "PDF denetimi"
    return {
        "bilesen_eklenen": added_components,
        "mahal_eklenen": added_rooms,
        "mahal_guncellenen": updated_rooms,
        "sehir": city,
        "u_kutuphane": lib,
        "mahaller": mahaller,
    }

