# core/engines/katalog_import.py
"""
Excel/CSV'den menfez kataloğu yükleyici.

Kabul edilen format (ilk satır başlık):
    firma, tip, kod, en, boy, cap, net_alan, zeta, nr, q_min, q_max

  * firma    : "AFS", "Systemair", ...
  * tip      : UI'daki MENFEZ_TIPLERI anahtarlarından biri
  * kod      : ürün kodu (string)
  * en/boy   : mm (dikdörtgen için dolu)
  * cap      : mm (yuvarlak için dolu)
  * net_alan : m² (efektif geçiş alanı)
  * zeta     : kayıp katsayısı
  * nr       : dB (opsiyonel)
  * q_min/max: m³/h (opsiyonel, öneri aralığı)

Desteklenen dosya tipleri:
  * .xlsx  → openpyxl gerekir
  * .csv   → noktalı virgül veya virgül (otomatik algılar)
"""

from __future__ import annotations
import csv
import logging
import os
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)


# =====================================================================
#  BEKLENEN KOLONLAR
# =====================================================================
KOLONLAR = ["firma", "tip", "kod", "en", "boy", "cap",
            "net_alan", "zeta", "nr", "q_min", "q_max"]

ZORUNLU = ["firma", "tip", "kod"]


# =====================================================================
#  ANA FONKSİYON
# =====================================================================
def excel_oku(dosya_yolu: str) -> Tuple[List[Dict], List[str]]:
    """
    Excel/CSV dosyasını okur.

    Returns
    -------
    (urunler, hatalar)
        urunler : normalize edilmiş ürün sözlükleri listesi
        hatalar : satır bazlı hata mesajları
    """
    uzanti = os.path.splitext(dosya_yolu)[1].lower()
    if uzanti in (".xlsx", ".xlsm"):
        return _excel_oku(dosya_yolu)
    elif uzanti == ".csv":
        return _csv_oku(dosya_yolu)
    else:
        return [], [f"Desteklenmeyen dosya tipi: {uzanti}"]


def _excel_oku(dosya_yolu: str) -> Tuple[List[Dict], List[str]]:
    try:
        import openpyxl
    except ImportError:
        return [], ["openpyxl kurulu değil. Kurulum: pip install openpyxl"]

    try:
        wb = openpyxl.load_workbook(dosya_yolu, data_only=True)
        ws = wb.active
        satirlar = list(ws.iter_rows(values_only=True))
    except Exception as e:
        return [], [f"Excel okunamadı: {e}"]

    if not satirlar:
        return [], ["Excel boş"]

    baslik = [str(c).strip().lower() if c is not None else ""
              for c in satirlar[0]]
    return _satirlari_isle(baslik, satirlar[1:])


def _csv_oku(dosya_yolu: str) -> Tuple[List[Dict], List[str]]:
    try:
        # utf-8-sig (BOM) dene, yoksa latin-1
        with open(dosya_yolu, "r", encoding="utf-8-sig", newline="") as f:
            icerik = f.read()
    except Exception:
        try:
            with open(dosya_yolu, "r", encoding="latin-1", newline="") as f:
                icerik = f.read()
        except Exception as e:
            return [], [f"CSV okunamadı: {e}"]

    # Ayırıcı algıla
    ilk_satir = icerik.split("\n")[0] if icerik else ""
    ayirici = ";" if ilk_satir.count(";") > ilk_satir.count(",") else ","

    reader = csv.reader(icerik.splitlines(), delimiter=ayirici)
    tum_satirlar = list(reader)
    if not tum_satirlar:
        return [], ["CSV boş"]

    baslik = [str(c).strip().lower() for c in tum_satirlar[0]]
    return _satirlari_isle(baslik, tum_satirlar[1:])


def _satirlari_isle(baslik: List[str], veri_satirlari) -> Tuple[List[Dict], List[str]]:
    """Başlık + veri → normalize ürün listesi."""
    # Başlık kontrolü
    eksik = [k for k in ZORUNLU if k not in baslik]
    if eksik:
        return [], [f"Zorunlu kolon eksik: {', '.join(eksik)}"]

    # Kolon index'leri
    idx = {k: baslik.index(k) for k in KOLONLAR if k in baslik}

    urunler = []
    hatalar = []

    for i, row in enumerate(veri_satirlari, start=2):
        # Boş satır atla
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue

        def _al(kolon: str):
            j = idx.get(kolon)
            if j is None or j >= len(row):
                return None
            v = row[j]
            if v is None:
                return None
            s = str(v).strip()
            return s if s else None

        def _sayi(kolon: str, default=None):
            v = _al(kolon)
            if v is None:
                return default
            try:
                return float(str(v).replace(",", "."))
            except (ValueError, TypeError):
                return default

        firma = _al("firma")
        tip = _al("tip")
        kod = _al("kod")

        if not firma or not tip or not kod:
            hatalar.append(f"Satır {i}: firma/tip/kod boş, atlandı")
            continue

        urun = {
            "kod": kod,
            "net_alan": _sayi("net_alan"),
            "zeta": _sayi("zeta", 1.2),
            "nr": _sayi("nr"),
            "q_min": _sayi("q_min"),
            "q_max": _sayi("q_max"),
        }
        en = _sayi("en")
        boy = _sayi("boy")
        cap = _sayi("cap")
        if en is not None:
            urun["en"] = int(en)
        if boy is not None:
            urun["boy"] = int(boy)
        if cap is not None:
            urun["cap"] = int(cap)

        # Dikdörtgen veya yuvarlak en az biri olmalı
        if "cap" not in urun and ("en" not in urun or "boy" not in urun):
            hatalar.append(f"Satır {i}: ölçü eksik (en/boy veya cap)")
            continue

        # net_alan zorunlu mu? Hesap için gerekli
        if urun["net_alan"] is None or urun["net_alan"] <= 0:
            # Brüt × 0.75 fallback
            if "cap" in urun:
                import math
                A = math.pi * (urun["cap"] / 1000.0) ** 2 / 4
            else:
                A = (urun["en"] / 1000.0) * (urun["boy"] / 1000.0)
            urun["net_alan"] = round(A * 0.75, 5)
            hatalar.append(f"Satır {i}: net_alan yok → otomatik {urun['net_alan']}")

        urunler.append({
            "firma": firma,
            "tip": tip,
            "urun": urun,
        })

    return urunler, hatalar


# =====================================================================
#  ŞABLON OLUŞTUR
# =====================================================================
def sablon_excel_olustur(dosya_yolu: str) -> bool:
    """Kullanıcı için örnek Excel şablonu oluşturur."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        return False

    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Katalog"

        # Başlık
        basliklar = ["firma", "tip", "kod", "en", "boy", "cap",
                     "net_alan", "zeta", "nr", "q_min", "q_max"]
        for col, b in enumerate(basliklar, start=1):
            c = ws.cell(row=1, column=col, value=b)
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1E40AF")
            c.alignment = Alignment(horizontal="center")

        # Örnek satırlar
        ornek = [
            ["AFS", "Tek Sıra Kanatlı Menfez", "MTS-300x200", 300, 200, None, 0.036, 1.2, 26, 180, 500],
            ["AFS", "Anemostat (Dairesel)", "AND-200", None, None, 200, 0.0173, 0.8, 25, 120, 340],
            ["Systemair", "Lineer Menfez", "LIN-1000-100", 1000, 100, None, 0.0800, 1.5, 29, 340, 970],
        ]
        for r, satir in enumerate(ornek, start=2):
            for col, deger in enumerate(satir, start=1):
                ws.cell(row=r, column=col, value=deger)

        # Sütun genişlikleri
        genislikler = [12, 28, 20, 8, 8, 8, 12, 8, 8, 10, 10]
        for i, w in enumerate(genislikler, start=1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        # Bilgi sayfası
        ws2 = wb.create_sheet("Bilgi")
        bilgiler = [
            ["MENFEZ KATALOĞU — EXCEL IMPORT ŞABLONU"],
            [""],
            ["Kolon Açıklamaları:"],
            ["firma", "Firma adı (AFS, Systemair, ...)"],
            ["tip", "Menfez tipi (uygulamadaki tip adıyla aynı olmalı)"],
            ["kod", "Ürün kodu (string)"],
            ["en, boy", "Dikdörtgen ölçüsü (mm) — yuvarlak için boş bırakın"],
            ["cap", "Yuvarlak çap (mm) — dikdörtgen için boş bırakın"],
            ["net_alan", "Efektif geçiş alanı (m²) — boşsa brüt × 0.75 alınır"],
            ["zeta", "Basınç kayıp katsayısı (boşsa 1.2)"],
            ["nr", "Ses seviyesi (dB, opsiyonel)"],
            ["q_min, q_max", "Önerilen debi aralığı (m³/h, opsiyonel)"],
            [""],
            ["Kullanılabilir Menfez Tipleri:"],
        ]
        for tip in [
            "Tek Sıra Kanatlı Menfez", "Çift Sıra Kanatlı Menfez",
            "Anemostat (Dairesel)", "Lineer Menfez", "Döner Menfez (Swirl)",
            "Dikdörtgen Menfez", "Yarık Menfez (Slot)",
        ]:
            bilgiler.append(["", tip])
        for r, satir in enumerate(bilgiler, start=1):
            for col, deger in enumerate(satir, start=1):
                ws2.cell(row=r, column=col, value=deger)

        ws2.column_dimensions["A"].width = 20
        ws2.column_dimensions["B"].width = 45

        wb.save(dosya_yolu)
        return True
    except Exception as e:
        logger.error(f"Şablon oluşturma hatası: {e}", exc_info=True)
        return False


# =====================================================================
#  KATALOĞA MERGE
# =====================================================================
def kataloga_ekle(urunler: List[Dict],
                   hedef_dict: Dict) -> Tuple[int, int]:
    """
    Okunan ürünleri hedef katalog sözlüğüne ekler.

    Parametreler
    ------------
    urunler     : excel_oku()'dan gelen liste
    hedef_dict  : MENFEZ_KATALOG benzeri sözlük (in-place değişir)

    Returns
    -------
    (eklenen, guncellenen)
    """
    eklenen = 0
    guncellenen = 0

    for item in urunler:
        firma = item["firma"]
        tip = item["tip"]
        urun = item["urun"]

        if firma not in hedef_dict:
            hedef_dict[firma] = {}
        if tip not in hedef_dict[firma]:
            hedef_dict[firma][tip] = []

        # Aynı kod var mı?
        mevcut = None
        for u in hedef_dict[firma][tip]:
            if u["kod"] == urun["kod"]:
                mevcut = u
                break

        if mevcut:
            mevcut.update(urun)
            guncellenen += 1
        else:
            hedef_dict[firma][tip].append(urun)
            eklenen += 1

    return eklenen, guncellenen


def firmalari_getir(hedef_dict: Dict) -> List[str]:
    """Katalogdaki firma isimleri."""
    return sorted(hedef_dict.keys())