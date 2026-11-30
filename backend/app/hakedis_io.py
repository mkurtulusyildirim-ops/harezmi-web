"""Hakediş/keşif Excel içe aktarma ve şablon üretimi.

Masaüstü ``ui/mekanik_oda/hakedis/excel_io.py`` akışının web karşılığı.
Hem web şablonunu (Kalemler sayfası) hem masaüstü dışa aktarımını
(Is_Kalemleri / Proje / Endeksler sayfaları) okuyabilir.
"""
from __future__ import annotations

import io
import math
import re
from typing import Any

KALEM_KOLONLARI = ["poz", "aciklama", "birim", "miktar", "birim_fiyat_tl", "onceki_miktar", "bu_donem_miktar"]
ENDEKS_KOLONLARI = ["Tarih", "Temel", "İşçilik", "Çimento", "Demir", "Akaryakıt", "Kereste", "Diğer", "Ekipman"]
ENDEKS_ADLARI = ["İşçilik", "Çimento", "Demir", "Akaryakıt", "Kereste", "Diğer", "Ekipman"]


def _normal(s: Any) -> str:
    text = str(s or "").strip().casefold()
    for a, b in (("ı", "i"), ("İ", "i"), ("ş", "s"), ("ğ", "g"), ("ü", "u"), ("ö", "o"), ("ç", "c"), ("â", "a")):
        text = text.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _sayi(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value) if math.isfinite(float(value)) else default
    text = str(value).strip().replace(" ", "")
    if not text:
        return default
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    text = re.sub(r"[^0-9eE+.\-]", "", text)
    try:
        sonuc = float(text)
    except ValueError:
        return default
    return sonuc if math.isfinite(sonuc) else default


def _oran(value: Any) -> float:
    """0.20 → 20; 20 → 20."""
    number = _sayi(value, 0.0)
    return round(number * 100, 6) if 0 < number <= 1 else number


def _kolon_bulma(kolonlar: list[str], adaylar: list[str]) -> str | None:
    normal = {_normal(k): k for k in kolonlar}
    for aday in adaylar:
        if _normal(aday) in normal:
            return normal[_normal(aday)]
    return None


def _sheet_bul(sheets: dict[str, Any], adaylar: list[str]) -> tuple[str, Any] | tuple[None, None]:
    normal = {_normal(k): (k, v) for k, v in sheets.items()}
    for aday in adaylar:
        if _normal(aday) in normal:
            return normal[_normal(aday)]
    return None, None


def _kalem_satirlari(df) -> list[dict]:
    kolonlar = list(df.columns)
    esleme = {
        "poz": _kolon_bulma(kolonlar, ["poz", "poz_no", "id", "kod", "kalem_no"]),
        "aciklama": _kolon_bulma(kolonlar, ["aciklama", "iş kalemi", "is_kalemi", "kalem", "tanim", "yol"]),
        "birim": _kolon_bulma(kolonlar, ["birim", "olcu_birimi"]),
        "miktar": _kolon_bulma(kolonlar, ["miktar", "sozlesme_miktari", "kesif_miktari"]),
        "birim_fiyat_tl": _kolon_bulma(kolonlar, ["birim_fiyat_tl", "birim_fiyat", "birim fiyat", "fiyat"]),
        "onceki_miktar": _kolon_bulma(kolonlar, ["onceki_miktar", "onceki miktar"]),
        "bu_donem_miktar": _kolon_bulma(kolonlar, ["bu_donem_miktar", "bu dönem miktar", "gerceklesme", "bu_donem"]),
        "grup_yolu": _kolon_bulma(kolonlar, ["grup_yolu", "grup yolu", "yol", "grup"]),
        "ust_poz": _kolon_bulma(kolonlar, ["ust_poz", "üst poz", "ust id", "üst id", "parent_poz"]),
        "grup_pursantaj": _kolon_bulma(kolonlar, ["grup_pursantaj", "grup pursantaj"]),
        "alt_pursantaj": _kolon_bulma(kolonlar, ["alt_pursantaj", "alt pursantaj"]),
    }
    if not esleme["aciklama"]:
        return []
    # Masaüstü ağaç dışa aktarımı miktar yerine pursantaj taşır.
    if _kolon_bulma(kolonlar, ["Grup Pursantaj"]) and not _kolon_bulma(kolonlar, ["miktar", "sozlesme_miktari", "kesif_miktari"]):
        return []
    sonuc = []
    for _, row in df.iterrows():
        aciklama = str(row.get(esleme["aciklama"], "") or "").strip()
        if not aciklama or aciklama.casefold() in ("nan", "none"):
            continue
        poz = str(row.get(esleme["poz"], "") or "").strip() if esleme["poz"] else str(len(sonuc) + 1)
        miktar = _sayi(row.get(esleme["miktar"])) if esleme["miktar"] else 0.0
        onceki = _sayi(row.get(esleme["onceki_miktar"])) if esleme["onceki_miktar"] else 0.0
        bu_donem = _sayi(row.get(esleme["bu_donem_miktar"])) if esleme["bu_donem_miktar"] else 0.0
        if onceki + bu_donem > miktar and miktar > 0:
            onceki = min(onceki, miktar)
            bu_donem = max(0.0, min(bu_donem, miktar - onceki))
        sonuc.append({
            "poz": poz or str(len(sonuc) + 1),
            "aciklama": aciklama,
            "birim": str(row.get(esleme["birim"], "") or "").strip() if esleme["birim"] else "adet",
            "miktar": miktar,
            "birim_fiyat_tl": _sayi(row.get(esleme["birim_fiyat_tl"])) if esleme["birim_fiyat_tl"] else 0.0,
            "onceki_miktar": onceki,
            "bu_donem_miktar": bu_donem,
            "grup_yolu": str(row.get(esleme["grup_yolu"], "") or "").strip() if esleme["grup_yolu"] else "",
            "ust_poz": str(row.get(esleme["ust_poz"], "") or "").strip() if esleme["ust_poz"] else "",
            "grup_pursantaj": _sayi(row.get(esleme["grup_pursantaj"])) if esleme["grup_pursantaj"] else 0.0,
            "alt_pursantaj": _sayi(row.get(esleme["alt_pursantaj"])) if esleme["alt_pursantaj"] else 0.0,
        })
    return sonuc


def _masaustu_is_kalemleri(df) -> list[dict]:
    """Masaüstü dışa aktarımındaki ağaç yapısını düz keşif kalemlerine çevirir."""
    kolonlar = list(df.columns)
    id_k = _kolon_bulma(kolonlar, ["ID", "Id"])
    ust_k = _kolon_bulma(kolonlar, ["Üst ID", "Ust ID"])
    ac_k = _kolon_bulma(kolonlar, ["Açıklama", "Aciklama"])
    yol_k = _kolon_bulma(kolonlar, ["Yol"])
    grup_k = _kolon_bulma(kolonlar, ["Grup Pursantaj"])
    alt_k = _kolon_bulma(kolonlar, ["Alt Pursantaj", "Alt_Pursantaj"])
    if not (ac_k and grup_k):
        return []
    satirlar = []
    for _, row in df.iterrows():
        aciklama = str(row.get(ac_k, "") or "").strip()
        if not aciklama or aciklama.casefold() in ("nan", "none"):
            continue
        satirlar.append({
            "id": str(row.get(id_k, "") or "").strip() if id_k else "",
            "ust": str(row.get(ust_k, "") or "").strip() if ust_k else "",
            "aciklama": aciklama,
            "yol": str(row.get(yol_k, "") or "").strip() if yol_k else aciklama,
            "grup": _sayi(row.get(grup_k)),
            "alt": _sayi(row.get(alt_k)) if alt_k else 0.0,
        })
    kimlikler = {s["id"] for s in satirlar if s["id"]}
    ebeveynler = {s["ust"] for s in satirlar if s["ust"] in kimlikler}
    yapraklar = [s for s in satirlar if s["id"] not in ebeveynler]
    if not yapraklar:
        yapraklar = satirlar
    by_id = {s["id"]: s for s in satirlar if s["id"]}

    def grup_yolu(s: dict) -> list[str]:
        path: list[str] = []
        seen: set[str] = set()
        parent = s.get("ust", "")
        while parent and parent in by_id and parent not in seen:
            seen.add(parent)
            parent_row = by_id[parent]
            path.append(parent_row.get("aciklama") or parent_row.get("yol") or parent)
            parent = parent_row.get("ust", "")
        return list(reversed(path))

    kalemler = []
    for i, s in enumerate(yapraklar, 1):
        miktar = s["alt"] if s["alt"] > 0 else s["grup"]
        if miktar <= 0:
            continue
        path = grup_yolu(s)
        kalemler.append({
            "poz": s["id"] or str(i),
            "aciklama": s["yol"] or s["aciklama"],
            "kalem_adi": s["aciklama"],
            "birim": "adet",
            "miktar": round(miktar, 4),
            "birim_fiyat_tl": 0.0,
            "onceki_miktar": 0.0,
            "bu_donem_miktar": 0.0,
            "grup_yolu": path,
            "grup_pursantaj": round(s["grup"], 6),
            "alt_pursantaj": round(s["alt"], 6),
            "ust_poz": s["ust"],
            "kaynak": "masaustu-pursantaj",
        })
    return kalemler


def _endeksler(df) -> list[dict]:
    kolonlar = list(df.columns)
    if len(df) == 0:
        return []
    ilk = df.iloc[0]
    son = df.iloc[-1]
    sonuc = []
    for ad in ENDEKS_ADLARI:
        kolon = _kolon_bulma(kolonlar, [ad])
        if not kolon:
            continue
        baz = _sayi(ilk.get(kolon))
        guncel = _sayi(son.get(kolon))
        if baz <= 0 and guncel <= 0:
            continue
        sonuc.append({
            "ad": ad,
            "baz": baz or guncel,
            "guncel": guncel or baz,
            "planlanan": baz or guncel,
            "katsayi": 0.15,
        })
    return sonuc


def ice_aktar(icerik: bytes, dosya_adi: str) -> dict:
    """Excel/CSV dosyasını web keşif girdilerine dönüştürür."""
    import pandas as pd

    uzanti = (dosya_adi or "").lower().rsplit(".", 1)[-1]
    uyarilar: list[str] = []
    try:
        if uzanti == "csv":
            metin = icerik.decode("utf-8-sig", errors="replace")
            ilk_satir = metin.splitlines()[0] if metin.splitlines() else ""
            ayirici = ";" if ilk_satir.count(";") > ilk_satir.count(",") else ","
            df = pd.read_csv(io.StringIO(metin), sep=ayirici)
            sheets = {"Kalemler": df}
        elif uzanti in ("xlsx", "xlsm"):
            sheets = pd.read_excel(io.BytesIO(icerik), sheet_name=None)
        else:
            raise ValueError("Yalnızca .xlsx, .xlsm veya .csv hakediş dosyası yükleyin.")
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"Dosya okunamadı: {e}") from e

    ad, kalem_df = _sheet_bul(sheets, ["Kalemler", "Keşif", "Kesif", "Metraj"])
    if not ad:
        ad, kalem_df = _sheet_bul(sheets, ["Is_Kalemleri", "İş Kalemleri", "WorkItems"])
    kalemler = _kalem_satirlari(kalem_df) if kalem_df is not None else []
    if not kalemler and kalem_df is not None:
        kalemler = _masaustu_is_kalemleri(kalem_df)
        if kalemler:
            uyarilar.append("Masaüstü iş kalemleri ağacı düz listeye çevrildi; birim fiyatları ve dönem miktarlarını kontrol edin.")
    if not kalemler:
        raise ValueError("Dosyada 'Açıklama' ve 'Miktar' kolonları bulunan bir kalem sayfası yok.")

    sonuc: dict[str, Any] = {"kalemler": kalemler, "uyarilar": uyarilar, "sayfalar": list(sheets)}
    ad, endeks_df = _sheet_bul(sheets, ["Endeksler", "Endeks", "Fiyat Farkı"])
    if endeks_df is not None:
        endeksler = _endeksler(endeks_df)
        if endeksler:
            sonuc["endeksler"] = endeksler
            uyarilar.append("Endeks katsayıları 0,15 varsayılanıyla geldi; TÜİK sözleşme katsayılarını doğrulayın.")
    ad, proje_df = _sheet_bul(sheets, ["Proje", "Künye", "Kunye"])
    if proje_df is not None and len(proje_df):
        satir = proje_df.iloc[0]
        for hedef, adaylar, oran in [
            ("sozlesme_bedeli_tl", ["Sözleşme Bedeli", "Sozlesme Bedeli"], False),
            ("kdv_yuzde", ["KDV"], True),
            ("tevkifat_yuzde", ["Tevkifat"], True),
            ("stopaj_yuzde", ["Stopaj"], True),
            ("teminat_yuzde", ["Geçici Kabul", "Gecici Kabul"], True),
            ("avans_kesinti_yuzde", ["Avans"], True),
        ]:
            kolon = _kolon_bulma(list(proje_df.columns), adaylar)
            if not kolon:
                continue
            deger = _oran(satir.get(kolon)) if oran else _sayi(satir.get(kolon))
            if deger > 0:
                sonuc[hedef] = deger
        if any(k in sonuc for k in ("kdv_yuzde", "tevkifat_yuzde", "sozlesme_bedeli_tl")):
            uyarilar.append("Proje künyesi (sözleşme bedeli, KDV, kesintiler) dosyadan alındı.")
    ad, donem_df = _sheet_bul(sheets, ["Donemler", "Dönemler", "Hakediş Dönemleri"])
    if donem_df is not None:
        kayitlar = donem_df.fillna("").to_dict(orient="records")
        sonuc["donemler"] = [
            {str(k): (v.item() if hasattr(v, "item") else v) for k, v in satir.items()}
            for satir in kayitlar[:500]
        ]
    return sonuc



def sablon() -> bytes:
    """Web içe aktarma şablonunu üretir."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Kalemler"
    for col, baslik in enumerate(KALEM_KOLONLARI, 1):
        c = ws.cell(row=1, column=col, value=baslik)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E40AF")
        c.alignment = Alignment(horizontal="center")
    ornek = [
        ["1.1", "Kanal imalatı", "m", 120, 850, 40, 20],
        ["1.2", "Menfez montajı", "adet", 24, 1200, 8, 4],
        ["2.1", "Boru izolasyonu", "m", 300, 190, 100, 50],
    ]
    for r, satir in enumerate(ornek, 2):
        for c, deger in enumerate(satir, 1):
            ws.cell(row=r, column=c, value=deger)
    for i, genislik in enumerate([10, 34, 10, 12, 14, 14, 16], 1):
        ws.column_dimensions[get_column_letter(i)].width = genislik

    es = wb.create_sheet("Endeksler")
    for col, baslik in enumerate(ENDEKS_KOLONLARI, 1):
        c = es.cell(row=1, column=col, value=baslik)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E40AF")
    es.append(["2026-01", "X", 100, 100, 100, 100, 100, 100, 100])
    es.append(["2026-06", "", 120, 115, 130, 125, 118, 110, 112])

    pr = wb.create_sheet("Proje")
    for col, (baslik, deger) in enumerate([
        ("İşin Adı", "Örnek Mekanik İş"), ("Sözleşme Bedeli", 5000000),
        ("KDV", 20), ("Tevkifat", 0), ("Stopaj", 0), ("Geçici Kabul", 0), ("Avans", 0),
    ], 1):
        pr.cell(row=1, column=col, value=baslik).font = Font(bold=True)
        pr.cell(row=2, column=col, value=deger)

    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()

