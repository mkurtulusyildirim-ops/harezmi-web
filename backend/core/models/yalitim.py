# core/models/yalitim.py
"""
Kanal yalıtım malzemeleri ve ısı iletim katsayıları.

Kaynak: TS 825, ASHRAE Handbook Fundamentals Ch.23
"""

from typing import Dict, List


# Isı iletkenlik katsayıları (W/m·K)
YALITIM_MALZEMELERI: Dict[str, float] = {
    "Cam Yünü (Taşyünü)":  0.040,
    "Elastomerik Kauçuk":  0.038,
    "Cam Köpüğü":          0.045,
    "XPS (Ekstrude)":      0.034,
    "PIR (Poliüretan)":    0.025,
    "Mineral Yün":         0.040,
    "Cam Yünü Şilte":      0.042,
    "Taş Yünü":            0.038,
}


# Standart yalıtım kalınlıkları (mm)
STANDART_KALINLIKLAR: List[int] = [
    0, 13, 19, 25, 32, 40, 50, 60, 80, 100, 120
]


# Isı taşınım katsayıları (W/m²·K)
H_DIS: float = 8.5    # dış yüzey (durgun hava + ışıma)
H_IC: float = 12.0    # iç yüzey (kanal içi)


# Yoğuşma kontrolü — çiy noktası hesabı (Magnus formülü)
def ciy_noktasi(ortam_sicakligi_c: float, ortam_nem_orani: float = 0.60) -> float:
    """
    Çiy noktası sıcaklığı (°C).

    Parametreler
    ------------
    ortam_sicakligi_c : ortam sıcaklığı (°C)
    ortam_nem_orani   : bağıl nem (0-1)
    """
    import math
    a, b = 17.27, 237.7
    nem = max(min(ortam_nem_orani, 0.99), 0.01)
    gamma = (a * ortam_sicakligi_c) / (b + ortam_sicakligi_c) + math.log(nem)
    return (b * gamma) / (a - gamma)