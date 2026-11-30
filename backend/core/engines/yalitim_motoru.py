# core/engines/yalitim_motoru.py
"""
Kanal yalıtımı — ısı kaybı/kazancı ve yüzey sıcaklığı hesabı.

Formüller:
  q = U × A × ΔT   [W]
  U = 1 / (1/h_i + e/λ + 1/h_e)   [W/m²·K]
  Yüzey sıcaklığı T_y = T_oda - q/(h_e × A)
  Yoğuşma kontrolü: T_y > T_çiy_noktası
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.models.havalandirma import KanalSistemi, KesitTipi
from core.models.yalitim import YALITIM_MALZEMELERI, H_DIS, H_IC


@dataclass
class YalitimSonucu:
    toplam_yuzey_alani_m2: float = 0.0
    toplam_yalitim_alani_m2: float = 0.0     # yalıtımlı segmanlar
    toplam_isi_w: float = 0.0                # toplam ısı kaybı/kazancı
    ortam_sicakligi_c: float = 20.0
    kanal_sicakligi_c: float = 14.0
    detay: list = None

    def __post_init__(self):
        if self.detay is None:
            self.detay = []


class YalitimMotoru:
    """Kanal yalıtımı hesap motoru."""

    def hesapla(self, sistem: KanalSistemi,
                ortam_sicakligi_c: float = 20.0,
                kanal_sicakligi_c: float = 14.0) -> YalitimSonucu:
        """
        Parametreler
        ------------
        ortam_sicakligi_c : kanal dışı ortam sıcaklığı (°C)
        kanal_sicakligi_c : kanal içi hava sıcaklığı (°C)
        """
        sonuc = YalitimSonucu(
            ortam_sicakligi_c=ortam_sicakligi_c,
            kanal_sicakligi_c=kanal_sicakligi_c,
        )
        delta_t = abs(ortam_sicakligi_c - kanal_sicakligi_c)

        for seg in sistem.segmentler:
            # Yüzey alanı (m²)
            A_yuzey = self._yuzey_alani(seg)
            sonuc.toplam_yuzey_alani_m2 += A_yuzey

            # Yalıtım kalınlığı
            yal_kalinlik_mm = getattr(seg, 'yalitim_kalinlik_mm', 0) or 0
            yal_tip = getattr(seg, 'yalitim_tipi', '') or ''

            if yal_kalinlik_mm <= 0 or not yal_tip:
                # Yalıtımsız
                sonuc.detay.append({
                    "seg_no": seg.no,
                    "yuzey_m2": A_yuzey,
                    "kalinlik_mm": 0,
                    "yalitim_m2": 0.0,
                    "U_wm2k": 0.0,
                    "q_w": 0.0,
                })
                continue

            # Isı iletim katsayısı U (W/m²·K)
            lam = YALITIM_MALZEMELERI.get(yal_tip, 0.040)
            e_m = yal_kalinlik_mm / 1000.0
            R_toplam = (1.0 / H_IC) + (e_m / lam) + (1.0 / H_DIS)
            U = 1.0 / R_toplam

            # Isı kaybı/kazancı (W)
            q = U * A_yuzey * delta_t

            sonuc.detay.append({
                "seg_no": seg.no,
                "yuzey_m2": A_yuzey,
                "kalinlik_mm": yal_kalinlik_mm,
                "yalitim_m2": A_yuzey,
                "U_wm2k": U,
                "q_w": q,
            })

            sonuc.toplam_yalitim_alani_m2 += A_yuzey
            sonuc.toplam_isi_w += q

        return sonuc

    @staticmethod
    def _yuzey_alani(seg) -> float:
        """Segment yüzey alanı (m²) = çevre × uzunluk."""
        if seg.uzunluk_m <= 0:
            return 0.0
        if seg.kesit_tipi == KesitTipi.YUVARLAK:
            cap_m = (seg.cap_mm or 0) / 1000.0
            cevre = math.pi * cap_m if cap_m > 0 else 0
        else:
            en_m = (seg.en_mm or 0) / 1000.0
            boy_m = (seg.boy_mm or 0) / 1000.0
            cevre = 2 * (en_m + boy_m) if en_m > 0 and boy_m > 0 else 0
        return cevre * seg.uzunluk_m

    @staticmethod
    def yogusma_kontrolu(yuzey_sicakligi_c: float,
                          ortam_nem_orani: float = 0.60,
                          ortam_sicakligi_c: float = 20.0) -> str:
        """
        Yoğuşma riski kontrolü (basitleştirilmiş).
        Returns: "yok" / "düşük" / "yüksek"
        """
        # Basitleştirilmiş çiy noktası (Magnus formülü)
        a, b = 17.27, 237.7
        gamma = (a * ortam_sicakligi_c) / (b + ortam_sicakligi_c) \
                + math.log(max(ortam_nem_orani, 0.01))
        t_ciy = (b * gamma) / (a - gamma)

        if yuzey_sicakligi_c <= t_ciy - 2:
            return "yok"
        if yuzey_sicakligi_c <= t_ciy:
            return "düşük"
        return "yüksek"


def hesapla(sistem: KanalSistemi,
            ortam_sicakligi_c: float = 20.0,
            kanal_sicakligi_c: float = 14.0) -> YalitimSonucu:
    return YalitimMotoru().hesapla(sistem, ortam_sicakligi_c, kanal_sicakligi_c)