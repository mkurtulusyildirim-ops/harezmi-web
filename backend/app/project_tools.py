"""Proje künyesi presetleri, mahal şablonları ve toplu hesap.

Masaüstü ``ui/proje_tanimi.py`` içindeki bina tipi–mahal eşleştirmesi ile
proje künyesindeki mekanik/enerji seçeneklerini web'e taşır. Toplu hesap,
projedeki tüm mahalleri kayıtlı girdileriyle tek istekte çalıştırır.
"""

from __future__ import annotations

import io
from typing import Any

BINA_MAHAL_MAP = {
    "Okul": ["Sınıf", "Öğretmen Odası", "Laboratuvar", "Kütüphane", "Yemekhane", "Spor Salonu", "Koridor", "Teknik Merkez"],
    "Hastane": ["Yatak Odası", "Ameliyathane", "Poliklinik", "Radyoloji", "Laboratuvar", "Eczane", "Depo", "Teknik Merkez"],
    "Otel": ["Misafir Odası", "Lobi", "Restoran", "Toplantı Salonu", "Spa", "Çamaşırhane", "Teknik Merkez"],
    "Konut": ["Daire", "Banyo", "Mutfak", "Balkon", "Otopark", "Sığınak"],
    "Yüksek Bina": ["Ofis", "Konferans Salonu", "Koridor", "Kafe", "WC", "Teknik Kat"],
    "Ofis": ["Özel Ofis", "Toplantı Odası", "Koridor", "WC", "Kafe", "Arşiv"],
    "AVM": ["Mağaza", "Food Court", "Sinema", "WC", "Teknik Oda", "Depo"],
    "Spor Tesisi": ["Soyunma Odası", "Fitness", "Yüzme Havuzu", "Salon", "Banyo", "Teknik Oda"],
    "Endüstriyel": ["Üretim", "Depo", "Boya", "Soyunma", "Ofis", "Kazan Dairesi"],
}

MEKANIK_SECENEKLER = {
    "isitma_sistemi": ["Radyatör", "Yerden Isıtma", "Havalı Isıtma", "Merkezi Isı Pompası"],
    "sogutma_sistemi": ["VRF", "Chiller", "Split Klima", "Merkezi Klima Santrali"],
    "sicak_su": ["Boyler", "Sub-Station", "Elektrikli", "Güneş Kollektör Destekli"],
    "teknik_kat": ["Bodrum Kat", "Zemin Kat", "1. Kat", "Çatı Katı"],
}

ENERJI_SECENEKLER = {
    "ekb_hedef_sinif": ["A Sınıfı", "B Sınıfı", "C Sınıfı"],
    "ges": ["Yok", "Çatı Tipi Fotovoltaik (PV)", "Cephe Entegre GES", "Hibrit Sistem"],
    "su_kazanimi": ["Yok", "Yağmur Suyu Hasadı", "Gri Su Kazanımı", "Yağmur + Gri Su Kombine"],
    "atik_yonetimi": ["Standart Evsel Atık", "Çoklu Ayrıştırma", "Akıllı Atık Ünitesi"],
}

_ROOM_AREA = {
    "sınıf": 48, "öğretmen": 24, "laboratuvar": 60, "kütüphane": 80, "yemekhane": 150,
    "spor": 300, "koridor": 40, "teknik": 25, "yatak": 24, "ameliyat": 45,
    "poliklinik": 20, "radyoloji": 35, "eczane": 15, "depo": 30, "misafir": 22,
    "lobi": 120, "restoran": 150, "toplantı": 40, "spa": 80, "çamaşır": 30,
    "daire": 100, "banyo": 6, "mutfak": 12, "balkon": 8, "otopark": 1200, "sığınak": 60,
    "ofis": 25, "konferans": 120, "kafe": 80, "wc": 6, "arşiv": 20, "mağaza": 100,
    "food": 200, "sinema": 150, "soyunma": 25, "fitness": 150, "yüzme": 250,
    "salon": 120, "üretim": 500, "boya": 100, "kazan": 40,
}

_ROOM_PEOPLE = {
    "sınıf": 30, "öğretmen": 5, "laboratuvar": 20, "kütüphane": 20, "yemekhane": 100,
    "spor": 30, "yatak": 2, "ameliyat": 6, "poliklinik": 3, "ofis": 4, "toplantı": 10,
    "daire": 4, "banyo": 2, "mutfak": 2, "mağaza": 10, "restoran": 60, "lobi": 30,
    "üretim": 20, "depo": 3,
}


def _match(table: dict[str, Any], name: str, default: Any) -> Any:
    key = str(name or "").casefold()
    for token, value in table.items():
        if token in key:
            return value
    return default


def city_info(city: str) -> dict[str, Any]:
    from data.references import u_referans

    name = (city or "İSTANBUL").strip().upper()
    return {
        "sehir": name,
        "dis_sicaklik_td": u_referans.td_getir(name),
        "yaz_kt": u_referans.yaz_kt_getir(name),
        "yaz_yt": u_referans.yaz_yt_getir(name),
        "ruzgar": u_referans.ruzgar_getir(name),
        "bolge": u_referans.bolge_getir(name),
    }


def defaults() -> dict[str, Any]:
    from data.references import u_referans

    cities = sorted(u_referans.sehirleri_getir())
    return {
        "sehirler": cities,
        "sehir_bilgileri": {city: city_info(city) for city in cities},
        "bina_tipleri": list(BINA_MAHAL_MAP),
        "mahal_sablonlari": BINA_MAHAL_MAP,
        "mekanik_secenekler": MEKANIK_SECENEKLER,
        "enerji_secenekler": ENERJI_SECENEKLER,
        "varsayilan_sehir": "İSTANBUL",
        "varsayilan_sehir_bilgisi": city_info("İSTANBUL"),
        "bilesen_tipleri": list(getattr(u_referans, "BILESEN_TIPLERI", [])),
    }


def room_from_template(name: str, index: int = 0, kat: str = "Zemin", height: float = 3.0) -> dict[str, Any]:
    area = float(_match(_ROOM_AREA, name, 30))
    people = int(_match(_ROOM_PEOPLE, name, 2))
    return {
        "ad": f"{name} {index}" if index else name,
        "alan_m2": area,
        "yukseklik_m": height,
        "kat": kat,
        "kisi_sayisi": people,
        "sablon": name,
    }


def build_rooms(building_type: str, counts: dict[str, int] | None = None, height: float = 3.0, kat: str = "Zemin") -> list[dict[str, Any]]:
    names = BINA_MAHAL_MAP.get(building_type) or BINA_MAHAL_MAP["Konut"]
    counts = counts or {}
    rooms: list[dict[str, Any]] = []
    for name in names:
        try:
            count = max(0, min(500, int(counts.get(name, 1))))
        except (TypeError, ValueError):
            count = 1
        for index in range(1, count + 1):
            rooms.append(room_from_template(name, index if count > 1 else 0, kat, height))
    return rooms


def normalize_rooms(rooms: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for room in rooms or []:
        if not isinstance(room, dict):
            continue
        name = str(room.get("ad", "")).strip()
        if not name:
            continue
        try:
            area = float(room.get("alan_m2", 30) or 0)
        except (TypeError, ValueError):
            area = 0.0
        try:
            height = float(room.get("yukseklik_m", 3) or 3)
        except (TypeError, ValueError):
            height = 3.0
        try:
            people = int(room.get("kisi_sayisi", 2) or 2)
        except (TypeError, ValueError):
            people = 2
        cleaned = dict(room)
        cleaned.update(ad=name, alan_m2=max(0.0, area), yukseklik_m=max(0.1, height), kisi_sayisi=max(0, people))
        result.append(cleaned)
    return result


def fill_room_input(room: dict[str, Any], city: str, module: str) -> dict[str, Any] | None:
    key = "isi_kaybi_girdisi" if module == "isi-kaybi" else "isi_kazanci_girdisi"
    inputs = room.get(key)
    if not isinstance(inputs, dict) or not inputs:
        return None
    payload = dict(inputs)
    payload.setdefault("mahal_adi", room.get("ad", "Mahal"))
    payload.setdefault("mahal_alan_m2", room.get("alan_m2", 30))
    payload.setdefault("yukseklik_m", room.get("yukseklik_m", 3))
    payload.setdefault("kisi_sayisi", room.get("kisi_sayisi", 2))
    if module == "isi-kaybi" and not payload.get("dis_sicaklik_c"):
        payload["dis_sicaklik_c"] = city_info(city)["dis_sicaklik_td"]
    return payload


def room_summary(project: dict[str, Any], results: list[dict[str, Any]]) -> dict[str, Any]:
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for result in results:
        if result.get("module") not in ("isi-kaybi", "isi-kazanci"):
            continue
        name = str((result.get("input") or {}).get("mahal_adi", "")).strip()
        if not name:
            continue
        latest.setdefault((result["module"], name), result)
    rows = []
    total_heat = total_cool = 0.0
    for room in project.get("data", {}).get("mahaller", []) or []:
        name = str(room.get("ad", "")).strip()
        heat = latest.get(("isi-kaybi", name))
        cool = latest.get(("isi-kazanci", name))
        heat_w = float((heat or {}).get("result", {}).get("toplam_w", 0) or 0)
        cool_w = float((cool or {}).get("result", {}).get("pik_w", 0) or 0)
        total_heat += heat_w
        total_cool += cool_w
        rows.append({
            "ad": name,
            "alan_m2": room.get("alan_m2", 0),
            "kat": room.get("kat", ""),
            "isi_kaybi_w": heat_w,
            "isi_kazanci_w": cool_w,
            "isi_kaybi_id": (heat or {}).get("id"),
            "isi_kazanci_id": (cool or {}).get("id"),
            "durum": "tamam" if heat and cool else "eksik" if not heat and not cool else "kısmi",
        })
    return {"mahaller": rows, "toplam_isi_kaybi_w": round(total_heat, 3), "toplam_isi_kazanci_w": round(total_cool, 3)}


def batch_calculate(project: dict[str, Any], module: str, room_names: list[str] | None = None,
                    overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Projedeki mahalleri kayıtlı girdileriyle toplu hesaplar ve sonuçları kaydeder."""
    from . import registry as R, storage as S, catalog_manager as CM

    if module not in ("isi-kaybi", "isi-kazanci"):
        raise ValueError("Toplu hesap yalnızca ısı kaybı ve ısı kazancı için desteklenir.")
    R.load()
    kunye = project.get("data", {}).get("kunye", {}) or {}
    city = kunye.get("sehir") or "İSTANBUL"
    selected = {str(name).strip().casefold() for name in (room_names or []) if str(name).strip()}
    rows = []
    saved = []
    for room in project.get("data", {}).get("mahaller", []) or []:
        name = str(room.get("ad", "")).strip()
        if selected and name.casefold() not in selected:
            continue
        payload = fill_room_input(room, city, module)
        if payload is None:
            rows.append({"mahal": name, "durum": "atlandı", "hata": f"Kayıtlı {module} girdisi yok."})
            continue
        if overrides:
            payload.update({k: v for k, v in overrides.items() if v is not None})
        # U kütüphanesi köprüsü: mahal elemanı kayıtlı bileşen kodunu taşıyorsa U'yu tazele.
        lib = S.library(project["id"])
        for element in payload.get("elemanlar", []) or []:
            code = element.get("bilesen_kodu") or element.get("kod")
            component = (lib.get("bilesenler") or {}).get(code)
            if component is not None:
                u_value = component.get("u_val", component.get("u", component.get("U"))) if isinstance(component, dict) else component
                try:
                    element["u_w_m2k"] = float(u_value)
                except (TypeError, ValueError):
                    pass
        try:
            allowed = set(R.ITEMS[module]["model"].model_fields)
            payload = {key: value for key, value in payload.items() if key in allowed}
            clean = R.clean_input(R.ITEMS[module]["model"].model_validate(payload))
            with CM.motora_uygula(project):
                result = R.calculate(module, clean)
            rid = S.save_result(project["id"], module, R.ITEMS[module]["label"], clean, result,consume_quota=False)
            summary = {k: result.get(k) for k in ("toplam_w", "pik_w", "pik_kw", "toplam_kw") if k in result}
            rows.append({"mahal": name, "durum": "hesaplandı", "id": rid, "sonuc": summary})
            saved.append((room, summary, rid))
        except Exception as exc:
            rows.append({"mahal": name, "durum": "hata", "hata": str(exc)[:300]})
    # Mahal özetlerini tek revizyonda yaz.
    if saved:
        def mutate(data):
            by_name = {str(room.get("ad", "")).strip().casefold(): room for room in data.get("mahaller", []) or []}
            for room, summary, rid in saved:
                target = by_name.get(str(room.get("ad", "")).strip().casefold())
                if target is not None:
                    target["son_" + module] = summary
                    target["son_" + module + "_id"] = rid
        for attempt in range(2):
            current = S.get_project(project["id"])
            mutate(current["data"])
            try:
                S.update_project(current["id"], current["name"], current["data"], current["revision"])
                break
            except Exception:
                if attempt:
                    raise
    ok = sum(1 for row in rows if row["durum"] == "hesaplandı")
    return {
        "module": module,
        "toplam": len(rows),
        "hesaplanan": ok,
        "atlanan": sum(1 for row in rows if row["durum"] == "atlandı"),
        "hatali": sum(1 for row in rows if row["durum"] == "hata"),
        "satirlar": rows,
    }



def rooms_xlsx(project: dict[str, Any], results: list[dict[str, Any]] | None = None) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Mahaller"
    headers = ["Mahal", "Alan m²", "Yükseklik m", "Kat", "Kişi", "Isı Kaybı W", "Isı Kazancı W", "Durum"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1E40AF")
        cell.alignment = Alignment(horizontal="center")
    summary = room_summary(project, results or [])
    by_name = {row["ad"]: row for row in summary["mahaller"]}
    for row_no, room in enumerate(project.get("data", {}).get("mahaller", []) or [], 2):
        info = by_name.get(str(room.get("ad", "")), {})
        values = [room.get("ad"), room.get("alan_m2"), room.get("yukseklik_m"), room.get("kat"), room.get("kisi_sayisi"),
                  info.get("isi_kaybi_w", 0), info.get("isi_kazanci_w", 0), info.get("durum", "")]
        for col, value in enumerate(values, 1):
            ws.cell(row=row_no, column=col, value=value)
    for index, width in enumerate([28, 12, 12, 14, 8, 16, 18, 12], 1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.freeze_panes = "A2"
    ozet = wb.create_sheet("Ozet")
    ozet.append(["Toplam mahal", len(project.get("data", {}).get("mahaller", []) or [])])
    ozet.append(["Toplam ısı kaybı (W)", summary["toplam_isi_kaybi_w"]])
    ozet.append(["Toplam ısı kazancı (W)", summary["toplam_isi_kazanci_w"]])
    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()


def import_rooms(project: dict[str, Any], content: bytes, filename: str = "") -> dict[str, Any]:
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(content), data_only=True)
    ws = wb["Mahaller"] if "Mahaller" in wb.sheetnames else wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Excel dosyasında mahal satırı bulunamadı.")
    header = [str(x or "").strip().casefold() for x in rows[0]]
    def col(*names):
        for name in names:
            for index, value in enumerate(header):
                if name.casefold() in value:
                    return index
        return None
    ad_col = col("mahal", "ad")
    if ad_col is None:
        raise ValueError("Excel'de 'Mahal' veya 'Ad' sütunu bulunamadı.")
    area_col = col("alan", "m²", "m2")
    height_col = col("yükseklik", "yukseklik")
    kat_col = col("kat")
    people_col = col("kişi", "kisi")
    rooms = []
    for row in rows[1:]:
        name = str(row[ad_col] if ad_col < len(row) else "" or "").strip()
        if not name:
            continue
        def value(index, default):
            try:
                return row[index] if index is not None and index < len(row) and row[index] not in (None, "") else default
            except Exception:
                return default
        rooms.append({
            "ad": name, "alan_m2": value(area_col, 30), "yukseklik_m": value(height_col, 3),
            "kat": value(kat_col, "Zemin"), "kisi_sayisi": value(people_col, 2),
        })
    if not rooms:
        raise ValueError("Geçerli mahal satırı bulunamadı.")
    return {"mahaller": normalize_rooms(rooms), "okunan": len(rooms), "dosya": filename}

