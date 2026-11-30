# core/engines/bom_motoru.py
"""
BOM (Bill of Materials) üretim motoru.

KanalSistemi → BOMListesi

Metraj mantığı
--------------
* Kanal    : çevre × uzunluk → m² sac alanı. Kalınlık SMACNA'ya göre
             en büyük kenardan belirlenir. (Kesit tipi, kalınlık) bazında gruplanır.
* Fitting  : (tip) bazında adet toplamı.
* Menfez   : (tip, ölçü) bazında adet toplamı.
* Fleks    : (çap) bazında metre toplamı.
* Cihaz    : (tip) bazında adet.

CSV/Excel export
----------------
- CSV : utf-8-sig + noktalı virgül (Türkçe Excel uyumlu)
- Excel: openpyxl varsa kullanılır, yoksa CSV'ye düşer
"""

from __future__ import annotations

import csv
import logging
import math
from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict, List, Tuple, Optional

from core.models.havalandirma import KanalSistemi, KesitTipi
from core.models.bom import BOMKalemi, BOMListesi

logger = logging.getLogger(__name__)


# =====================================================================
#  SMACNA KALINLIK SINIFI (basitleştirilmiş)
# =====================================================================
def _kalinlik_sinifi(en_mm: float, boy_mm: float, basinc_pa: int = 500) -> str:
    """
    SMACNA tablosuna göre sac kalınlığı (mm).
    Basınç sınıfı KanalSistemi'nden gelir (varsayılan 500 Pa).
    """
    from core.models.smacna import sac_kalinligi
    max_kenar = max(en_mm, boy_mm, 0)
    return sac_kalinligi(max_kenar, basinc_pa)

# =====================================================================
#  MOTOR
# =====================================================================
class BOMMotoru:
    """KanalSistemi'nden BOM üretir."""

    def hesapla(self, sistem: KanalSistemi) -> BOMListesi:
        kalemler: List[BOMKalemi] = []

        kalemler.extend(self._kanal_metraji(sistem))
        kalemler.extend(self._fitting_metraji(sistem))
        kalemler.extend(self._menfez_metraji(sistem))
        kalemler.extend(self._fleks_metraji(sistem))
        kalemler.extend(self._cihaz_metraji(sistem))

        return BOMListesi(
            kalemler=kalemler,
            proje_adi=sistem.proje_adi,
            malzeme=sistem.malzeme,
            tarih=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )

    # =================================================================
    #  1) KANAL
    # =================================================================
    def _kanal_metraji(self, sistem: KanalSistemi) -> List[BOMKalemi]:
        """Kanal sac alanı — (sekme, malzeme, kalınlık) bazlı gruplama."""
        gruplar: Dict[Tuple[str, str, str], dict] = {}

        for seg in sistem.segmentler:
            if seg.uzunluk_m <= 0:
                continue

            if seg.kesit_tipi == KesitTipi.YUVARLAK:
                cap_m = (seg.cap_mm or 0) / 1000.0
                if cap_m <= 0:
                    continue
                cevre_m = math.pi * cap_m
                kalinlik = _kalinlik_sinifi(seg.cap_mm or 0, seg.cap_mm or 0,sistem.basinc_sinifi_pa)
                                             
                olcu_metni = f"Ø{seg.cap_mm:.0f}"
                tip_adi = "Yuvarlak"
            else:
                en_m = (seg.en_mm or 0) / 1000.0
                boy_m = (seg.boy_mm or 0) / 1000.0
                if en_m <= 0 or boy_m <= 0:
                    continue
                cevre_m = 2 * (en_m + boy_m)
                kalinlik = _kalinlik_sinifi(seg.en_mm or 0, seg.boy_mm or 0,sistem.basinc_sinifi_pa)
                                             
                olcu_metni = f"{seg.en_mm:.0f}×{seg.boy_mm:.0f}"
                tip_adi = "Dikdörtgen"

            alan_m2 = cevre_m * seg.uzunluk_m
            key = (tip_adi, sistem.malzeme, kalinlik)

            if key not in gruplar:
                gruplar[key] = {"alan": 0.0, "olculer": Counter()}
            gruplar[key]["alan"] += alan_m2
            gruplar[key]["olculer"][olcu_metni] += 1

        # Kalemlere çevir
        kalemler = []
        for (tip, malzeme, kalinlik), veri in sorted(gruplar.items()):
            olcu_ozet = ", ".join(
                f"{olcu}×{adet}" for olcu, adet in veri["olculer"].most_common(3)
            )
            if len(veri["olculer"]) > 3:
                olcu_ozet += f", +{len(veri['olculer']) - 3} diğer"
            aciklama = f"{malzeme} {tip} Kanal ({kalinlik}mm) — {olcu_ozet}"
            kalemler.append(BOMKalemi(
                kategori="Kanal",
                aciklama=aciklama,
                birim="m²",
                miktar=veri["alan"],
            ))
        return kalemler

    # =================================================================
    #  2) FITTING
    # =================================================================
    def _fitting_metraji(self, sistem: KanalSistemi) -> List[BOMKalemi]:
        sayac: Counter = Counter()
        for seg in sistem.segmentler:
            for f in seg.fittings:
                sayac[f.tip] += f.adet

        return [
            BOMKalemi(
                kategori="Fitting",
                aciklama=tip,
                birim="adet",
                miktar=adet,
            )
            for tip, adet in sorted(sayac.items())
        ]

    # =================================================================
    #  3) MENFEZ
    # =================================================================
    def _menfez_metraji(self, sistem: KanalSistemi) -> List[BOMKalemi]:
        """(tip, ölçü) bazlı menfez adedi."""
        sayac: Dict[Tuple[str, str], int] = defaultdict(int)
        for seg in sistem.segmentler:
            m = seg.menfez
            if not m:
                continue
            key = (m.tip, m.olcu_metni)
            sayac[key] += m.adet

        return [
            BOMKalemi(
                kategori="Menfez",
                aciklama=f"{tip} {olcu} mm",
                birim="adet",
                miktar=adet,
            )
            for (tip, olcu), adet in sorted(sayac.items())
        ]

    # =================================================================
    #  4) FLEKS KANAL
    # =================================================================
    def _fleks_metraji(self, sistem: KanalSistemi) -> List[BOMKalemi]:
        """Çap bazlı fleks metre toplamı."""
        sayac: Dict[Tuple[str, float], float] = defaultdict(float)
        for seg in sistem.segmentler:
            m = seg.menfez
            if not m or not m.fleks:
                continue
            f = m.fleks
            key = (f.tip, f.cap_mm)
            sayac[key] += f.uzunluk_m * m.adet

        return [
            BOMKalemi(
                kategori="Fleks",
                aciklama=f"{tip} Ø{cap:.0f} mm",
                birim="m",
                miktar=metre,
            )
            for (tip, cap), metre in sorted(sayac.items())
        ]

    # =================================================================
    #  5) CİHAZ
    # =================================================================
    def _cihaz_metraji(self, sistem: KanalSistemi) -> List[BOMKalemi]:
        sayac: Counter = Counter()
        for c in sistem.cihazlar:
            sayac[c.tip] += c.adet

        return [
            BOMKalemi(
                kategori="Cihaz",
                aciklama=tip,
                birim="adet",
                miktar=adet,
            )
            for tip, adet in sorted(sayac.items())
        ]


# =====================================================================
#  EXPORT — CSV
# =====================================================================
def csv_export(bom: BOMListesi, dosya_yolu: str,
                delimiter: str = ";") -> bool:
    """
    BOM'u CSV olarak kaydeder.

    - utf-8-sig (BOM) → Türkçe Excel doğru okur
    - delimiter=';'  → Türkçe Excel varsayılan ayırıcı
    """
    try:
        with open(dosya_yolu, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=delimiter)

            # Başlık bloğu
            w.writerow([f"Proje: {bom.proje_adi}"])
            w.writerow([f"Malzeme: {bom.malzeme}"])
            w.writerow([f"Tarih: {bom.tarih}"])
            w.writerow([])

            # Tablo başlığı
            w.writerow(BOMKalemi.header_row())

            # Kalemler
            for k in bom.kalemler:
                w.writerow(k.to_row())

            # Toplam
            w.writerow([])
            w.writerow(["", "", "", "", "TOPLAM", round(bom.toplam_tutar(), 2)])

            # Kategori ara toplamları
            w.writerow([])
            w.writerow(["Kategori Ara Toplamları:"])
            for kat in ["Kanal", "Fitting", "Menfez", "Fleks", "Cihaz"]:
                tut = bom.kategori_toplam(kat)
                if tut > 0:
                    w.writerow([kat, "", "", "", "", round(tut, 2)])

        return True
    except Exception as e:
        logger.error(f"CSV export hatası: {e}", exc_info=True)
        return False


# =====================================================================
#  EXPORT — EXCEL (openpyxl varsa)
# =====================================================================
def excel_export(bom: BOMListesi, dosya_yolu: str) -> bool:
    """openpyxl varsa Excel olarak kaydeder."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        logger.info("openpyxl yok, Excel export atlanıyor")
        return False

    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "BOM"

        # Başlık stilleri
        baslik_font = Font(bold=True, size=13, color="1E3A8A")
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="1E40AF")
        toplam_font = Font(bold=True, color="FFFFFF")
        toplam_fill = PatternFill("solid", fgColor="16A34A")
        kenar = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )

        # Proje bilgileri
        ws["A1"] = f"BOM / Metraj — {bom.proje_adi}"
        ws["A1"].font = baslik_font
        ws.merge_cells("A1:F1")

        ws["A2"] = f"Malzeme: {bom.malzeme}"
        ws["A3"] = f"Tarih: {bom.tarih}"

        # Tablo başlığı (satır 5)
        basliklar = BOMKalemi.header_row()
        for col, b in enumerate(basliklar, start=1):
            c = ws.cell(row=5, column=col, value=b)
            c.font = header_font
            c.fill = header_fill
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = kenar

        # Kalemler
        satir = 6
        for k in bom.kalemler:
            for col, val in enumerate(k.to_row(), start=1):
                c = ws.cell(row=satir, column=col, value=val)
                c.border = kenar
                if col == 4:   # miktar
                    c.number_format = "#,##0.000"
                if col in (5, 6):  # fiyat, toplam
                    c.number_format = "#,##0.00"
            satir += 1

        # Toplam
        satir += 1
        ws.cell(row=satir, column=5, value="TOPLAM").font = toplam_font
        ws.cell(row=satir, column=5).fill = toplam_fill
        t = ws.cell(row=satir, column=6, value=round(bom.toplam_tutar(), 2))
        t.font = toplam_font
        t.fill = toplam_fill
        t.number_format = "#,##0.00"

        # Sütun genişlikleri
        genislikler = [12, 55, 8, 12, 15, 15]
        for i, w in enumerate(genislikler, start=1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        # Ücretsiz formül satırı (kullanıcı birim fiyat girsin diye)
        ws.cell(row=satir + 2, column=1,
                value="Not: Birim fiyatları doldurup Toplam sütununa =D*E formülü uygulayın.")

        wb.save(dosya_yolu)
        return True
    except Exception as e:
        logger.error(f"Excel export hatası: {e}", exc_info=True)
        return False


# =====================================================================
#  KISAYOL
# =====================================================================
def hesapla(sistem: KanalSistemi) -> BOMListesi:
    return BOMMotoru().hesapla(sistem)