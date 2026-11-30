# core/models/smacna.py
"""
SMACNA HVAC Duct Construction Standards — sac kalınlık tablosu.

Referans: SMACNA 3rd Edition (2005) Tablo 1-4
Basınç sınıfı (Pa) ve kanal kenar ölçüsünden sac kalınlığı (mm).
"""

from __future__ import annotations
from typing import List, Dict, Tuple


# Basınç sınıfları (Pa)
BASINC_SINIFLARI = [250, 500, 750, 1000, 1500, 2000]

# SMACNA Tablo 1-4 — basitleştirilmiş
# Yapı: {basınç: [(max_kenar_mm, kalınlık_mm), ...]}
_SMACNA_TABLO: Dict[int, List[Tuple[float, str]]] = {
    250: [
        (250, "0.5"), (500, "0.5"), (750, "0.6"), (1000, "0.6"),
        (1500, "0.8"), (2250, "1.0"), (float('inf'), "1.2"),
    ],
    500: [
        (250, "0.6"), (500, "0.6"), (750, "0.8"), (1000, "0.8"),
        (1500, "1.0"), (2250, "1.2"), (float('inf'), "1.6"),
    ],
    750: [
        (250, "0.6"), (500, "0.8"), (750, "0.8"), (1000, "1.0"),
        (1500, "1.2"), (2250, "1.6"), (float('inf'), "2.0"),
    ],
    1000: [
        (250, "0.8"), (500, "0.8"), (750, "1.0"), (1000, "1.2"),
        (1500, "1.6"), (2250, "2.0"), (float('inf'), "2.0"),
    ],
    1500: [
        (250, "0.8"), (500, "1.0"), (750, "1.2"), (1000, "1.6"),
        (1500, "2.0"), (2250, "2.0"), (float('inf'), "2.0"),
    ],
    2000: [
        (250, "1.0"), (500, "1.2"), (750, "1.6"), (1000, "2.0"),
        (1500, "2.0"), (2250, "2.0"), (float('inf'), "2.0"),
    ],
}


def sac_kalinligi(kenar_mm: float, basinc_pa: int = 500) -> str:
    """
    SMACNA'ya göre sac kalınlığı (mm).

    Parametreler
    ------------
    kenar_mm  : kanalın büyük kenar ölçüsü (mm)
    basinc_pa : basınç sınıfı (Pa, standart değerlerden biri)

    Returns: sac kalınlığı string olarak ("0.8" gibi)
    """
    # Basınç sınıfı en yakın standarda yuvarla
    if basinc_pa not in _SMACNA_TABLO:
        en_yakin = min(_SMACNA_TABLO.keys(), key=lambda x: abs(x - basinc_pa))
        basinc_pa = en_yakin

    tablo = _SMACNA_TABLO[basinc_pa]
    for max_kenar, kalinlik in tablo:
        if kenar_mm <= max_kenar:
            return kalinlik
    return "2.0"  # güvenlik


def basinc_sinifi_etiketi(basinc_pa: int) -> str:
    """İnsan okunabilir etiket."""
    return f"{basinc_pa} Pa"


def basinc_sinifi_bul(sistem_basinc_pa: float) -> int:
    """
    Sistem toplam basıncına göre önerilen basınç sınıfı.
    Bir üst standarda yuvarlanır.
    """
    for s in BASINC_SINIFLARI:
        if sistem_basinc_pa <= s:
            return s
    return BASINC_SINIFLARI[-1]