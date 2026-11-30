# core/engines/hakedis_motoru.py
"""
Hakediş motoru: BOM → fiyatlı hakediş tablosu.

Adımlar:
  1) Her BOM kalemine birim fiyat ata (katalogdan)
  2) Ara toplam
  3) Kâr marjı ekle
  4) İskonto uygula
  5) KDV ekle
  6) Genel toplam
"""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import Optional

from core.models.bom import BOMKalemi, BOMListesi
from data.references.birim_fiyatlar import (
    KANAL_FIYAT_M2, FITTING_FIYAT, MENFEZ_FIYAT,
    FLEKS_FIYAT_M, CIHAZ_FIYAT,
)

logger = logging.getLogger(__name__)


# =====================================================================
#  HAKEDİŞ AYARLARI
# =====================================================================
@dataclass
class HakedisAyarlari:
    kar_marji_yuzde: float = 15.0       # kâr
    iskonto_yuzde: float = 0.0          # iskonto
    kdv_yuzde: float = 20.0             # KDV


@dataclass
class HakedisSonucu:
    kalemler: list = field(default_factory=list)   # fiyatlı BOM kalemleri
    ara_toplam: float = 0.0
    kar_marji: float = 0.0
    iskonto: float = 0.0
    kdv: float = 0.0
    genel_toplam: float = 0.0
    kar_marji_yuzde: float = 0.0
    iskonto_yuzde: float = 0.0
    kdv_yuzde: float = 0.0
    proje_adi: str = ""
    malzeme: str = ""
    tarih: str = ""


# =====================================================================
#  FİYAT EŞLEŞTİRME
# =====================================================================
def _kanal_fiyati(aciklama: str) -> float:
    """Kanal açıklamasından kalınlık çıkarıp fiyat döner."""
    # "... (0.6mm) ..." formatından kalınlık çıkar
    import re
    m = re.search(r'\((\d\.\d)mm\)', aciklama)
    if m:
        kal = m.group(1)
        if kal in KANAL_FIYAT_M2:
            return KANAL_FIYAT_M2[kal]
    return KANAL_FIYAT_M2.get("0.6", 560.0)  # varsayılan


def _fitting_fiyati(aciklama: str) -> float:
    """Fitting tipini birebir veya kısmi eşleştir."""
    if aciklama in FITTING_FIYAT:
        return FITTING_FIYAT[aciklama]
    for k, v in FITTING_FIYAT.items():
        if k in aciklama or aciklama in k:
            return v
    return 800.0  # varsayılan


def _menfez_fiyati(aciklama: str) -> float:
    for k, v in MENFEZ_FIYAT.items():
        if k in aciklama:
            return v
    return 650.0


def _fleks_fiyati(aciklama: str) -> float:
    for k, v in FLEKS_FIYAT_M.items():
        if k in aciklama:
            return v
    return 120.0


def _cihaz_fiyati(aciklama: str) -> float:
    if aciklama in CIHAZ_FIYAT:
        return CIHAZ_FIYAT[aciklama]
    for k, v in CIHAZ_FIYAT.items():
        if k in aciklama:
            return v
    return 1000.0


def fiyat_ata(kalem: BOMKalemi) -> float:
    """Kategoriye göre birim fiyat döner."""
    kat = kalem.kategori
    if kat == "Kanal":
        return _kanal_fiyati(kalem.aciklama)
    if kat == "Fitting":
        return _fitting_fiyati(kalem.aciklama)
    if kat == "Menfez":
        return _menfez_fiyati(kalem.aciklama)
    if kat == "Fleks":
        return _fleks_fiyati(kalem.aciklama)
    if kat == "Cihaz":
        return _cihaz_fiyati(kalem.aciklama)
    return 0.0


# =====================================================================
#  MOTOR
# =====================================================================
class HakedisMotoru:
    """BOM → fiyatlı hakediş."""

    def hesapla(self, bom: BOMListesi,
                ayarlar: Optional[HakedisAyarlari] = None) -> HakedisSonucu:
        if ayarlar is None:
            ayarlar = HakedisAyarlari()

        fiyatli_kalemler = []
        ara_toplam = 0.0

        for k in bom.kalemler:
            birim = fiyat_ata(k)
            toplam = k.miktar * birim
            ara_toplam += toplam
            yeni = BOMKalemi(
                kategori=k.kategori,
                aciklama=k.aciklama,
                birim=k.birim,
                miktar=k.miktar,
                birim_fiyat=birim,
                toplam=toplam,
            )
            fiyatli_kalemler.append(yeni)

        # Kâr marjı
        kar = ara_toplam * ayarlar.kar_marji_yuzde / 100.0

        # İskonto (kâr dahil tutar üzerinden)
        isk = (ara_toplam + kar) * ayarlar.iskonto_yuzde / 100.0

        # KDV öncesi tutar
        kdv_oncesi = ara_toplam + kar - isk
        kdv = kdv_oncesi * ayarlar.kdv_yuzde / 100.0
        genel = kdv_oncesi + kdv

        return HakedisSonucu(
            kalemler=fiyatli_kalemler,
            ara_toplam=ara_toplam,
            kar_marji=kar,
            iskonto=isk,
            kdv=kdv,
            genel_toplam=genel,
            kar_marji_yuzde=ayarlar.kar_marji_yuzde,
            iskonto_yuzde=ayarlar.iskonto_yuzde,
            kdv_yuzde=ayarlar.kdv_yuzde,
            proje_adi=bom.proje_adi,
            malzeme=bom.malzeme,
            tarih=bom.tarih,
        )


# =====================================================================
#  EXCEL EXPORT
# =====================================================================
def excel_export(hs: HakedisSonucu, dosya_yolu: str) -> bool:
    """Hakediş tablosunu Excel olarak kaydeder."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        return False

    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Hakediş"

        baslik_font = Font(bold=True, size=14, color="FFFFFF")
        baslik_fill = PatternFill("solid", fgColor="1E40AF")
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="334155")
        kategori_font = Font(bold=True, color="1E3A8A")
        kategori_fill = PatternFill("solid", fgColor="DBEAFE")
        toplam_font = Font(bold=True, size=12, color="FFFFFF")
        toplam_fill = PatternFill("solid", fgColor="16A34A")
        kenar = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )
        orta = Alignment(horizontal="center", vertical="center")
        sag = Alignment(horizontal="right", vertical="center")

        # Başlık bloğu
        ws["A1"] = f"HAKEDİŞ TABLOSU — {hs.proje_adi}"
        ws["A1"].font = baslik_font
        ws["A1"].fill = baslik_fill
        ws.merge_cells("A1:F1")
        ws["A1"].alignment = orta

        ws["A2"] = f"Malzeme: {hs.malzeme}"
        ws["A3"] = f"Tarih: {hs.tarih}"

        # Tablo başlığı (satır 5)
        basliklar = ["Kategori", "Açıklama", "Birim",
                     "Miktar", "Birim Fiyat (TL)", "Toplam (TL)"]
        for col, b in enumerate(basliklar, start=1):
            c = ws.cell(row=5, column=col, value=b)
            c.font = header_font
            c.fill = header_fill
            c.alignment = orta
            c.border = kenar

        # Kalemler — kategoriye göre gruplu
        satir = 6
        kategoriler = ["Kanal", "Fitting", "Menfez", "Fleks", "Cihaz"]
        for kat in kategoriler:
            kat_kalemler = [k for k in hs.kalemler if k.kategori == kat]
            if not kat_kalemler:
                continue

            # Kategori başlığı
            ws.cell(row=satir, column=1, value=kat).font = kategori_font
            for col in range(1, 7):
                c = ws.cell(row=satir, column=col)
                c.fill = kategori_fill
                c.border = kenar
            ws.merge_cells(start_row=satir, start_column=1,
                           end_row=satir, end_column=6)
            satir += 1

            # Kategori kalemleri
            for k in kat_kalemler:
                row = k.to_row()
                for col, val in enumerate(row, start=1):
                    c = ws.cell(row=satir, column=col, value=val)
                    c.border = kenar
                    if col == 4:
                        c.number_format = "#,##0.000"
                        c.alignment = sag
                    if col in (5, 6):
                        c.number_format = "#,##0.00"
                        c.alignment = sag
                satir += 1

            # Kategori ara toplam
            ara = sum(k.toplam for k in kat_kalemler)
            ws.cell(row=satir, column=5, value=f"{kat} Ara Toplam").font = Font(bold=True)
            ws.cell(row=satir, column=5).alignment = sag
            t = ws.cell(row=satir, column=6, value=round(ara, 2))
            t.font = Font(bold=True)
            t.number_format = "#,##0.00"
            t.alignment = sag
            satir += 2

        # Genel toplamlar
        satir += 1
        toplamlar = [
            ("Ara Toplam", hs.ara_toplam, "F8FAFC"),
            (f"Kâr Marjı (%{hs.kar_marji_yuzde:.0f})", hs.kar_marji, "FEF3C7"),
            (f"İskonto (%{hs.iskonto_yuzde:.0f})", -hs.iskonto, "FEE2E2"),
            (f"KDV (%{hs.kdv_yuzde:.0f})", hs.kdv, "E0E7FF"),
        ]
        for etiket, tutar, renk in toplamlar:
            ws.cell(row=satir, column=5, value=etiket).font = Font(bold=True)
            ws.cell(row=satir, column=5).alignment = sag
            ws.cell(row=satir, column=5).fill = PatternFill("solid", fgColor=renk)
            c = ws.cell(row=satir, column=6, value=round(tutar, 2))
            c.font = Font(bold=True)
            c.number_format = "#,##0.00"
            c.alignment = sag
            c.fill = PatternFill("solid", fgColor=renk)
            satir += 1

        # Genel Toplam (büyük yeşil satır)
        satir += 1
        ws.cell(row=satir, column=5, value="GENEL TOPLAM").font = toplam_font
        ws.cell(row=satir, column=5).fill = toplam_fill
        ws.cell(row=satir, column=5).alignment = sag
        c = ws.cell(row=satir, column=6, value=round(hs.genel_toplam, 2))
        c.font = toplam_font
        c.fill = toplam_fill
        c.number_format = "#,##0.00"
        c.alignment = sag

        # Sütun genişlikleri
        for i, w in enumerate([12, 55, 8, 12, 18, 18], start=1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        wb.save(dosya_yolu)
        return True
    except Exception as e:
        logger.error(f"Hakediş Excel export hatası: {e}", exc_info=True)
        return False


# =====================================================================
#  CSV EXPORT (yedek)
# =====================================================================
def csv_export(hs: HakedisSonucu, dosya_yolu: str) -> bool:
    import csv
    try:
        with open(dosya_yolu, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow([f"HAKEDİŞ — {hs.proje_adi}"])
            w.writerow([f"Malzeme: {hs.malzeme}"])
            w.writerow([f"Tarih: {hs.tarih}"])
            w.writerow([])
            w.writerow(["Kategori", "Açıklama", "Birim",
                        "Miktar", "Birim Fiyat", "Toplam"])
            for k in hs.kalemler:
                w.writerow(k.to_row())
            w.writerow([])
            w.writerow(["", "", "", "", "Ara Toplam", round(hs.ara_toplam, 2)])
            w.writerow(["", "", "", "", f"Kâr (%{hs.kar_marji_yuzde:.0f})",
                        round(hs.kar_marji, 2)])
            w.writerow(["", "", "", "", f"İskonto (%{hs.iskonto_yuzde:.0f})",
                        -round(hs.iskonto, 2)])
            w.writerow(["", "", "", "", f"KDV (%{hs.kdv_yuzde:.0f})",
                        round(hs.kdv, 2)])
            w.writerow(["", "", "", "", "GENEL TOPLAM", round(hs.genel_toplam, 2)])
        return True
    except Exception as e:
        logger.error(f"Hakediş CSV hatası: {e}", exc_info=True)
        return False