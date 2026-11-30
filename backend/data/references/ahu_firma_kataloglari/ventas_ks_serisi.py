# data/references/ahu_firma_kataloglari/ventas_ks_serisi.py
"""
Ventas Klima Santrali — KS Serisi (KS 0.505 - KS 1.94).

Katalog: Ventas Hijyenik ve Konfor Klima Santrali PDF.

Her model için 5 farklı hava hızında (1.5, 2.0, 2.5, 3.0, 3.5 m/s)
hava debisi verilmiştir.

Kesit ölçüleri (mm):
  H : Yükseklik
  B : Genişlik
  L : Uzunluk (toplam hücre uzunluğu)
"""

from typing import Dict, Any, List, Optional


# (H, B, L) — mm cinsinden
# (1.5, 2.0, 2.5, 3.0, 3.5) m/s için debiler — m³/h
VENTAS_KS_SERISI: Dict[str, Dict[str, Any]] = {
    # --- KS 0.505 ---
    "KS 0.505": {
        "H": 535, "B": 535, "L": 325,
        "debi_1_5": 1300, "debi_2_0": 1625, "debi_2_5": 1950,
        "debi_3_0": 2275, "debi_3_5": 2600,
    },
    "KS 0.505X": {
        "H": 535, "B": 700, "L": 345,
        "debi_1_5": 1345, "debi_2_0": 1793, "debi_2_5": 2241,
        "debi_3_0": 2689, "debi_3_5": 3137,
    },
    "KS 0.515": {
        "H": 535, "B": 865, "L": 500,
        "debi_1_5": 1714, "debi_2_0": 2286, "debi_2_5": 2857,
        "debi_3_0": 3429, "debi_3_5": 4000,
    },
    # --- KS 1.00 - 1.98 ---
    "KS 1.00": {
        "H": 700, "B": 700, "L": 700,
        "debi_1_5": 1879, "debi_2_0": 2506, "debi_2_5": 3132,
        "debi_3_0": 3758, "debi_3_5": 4385,
    },
    "KS 1.10": {
        "H": 700, "B": 865, "L": 700,
        "debi_1_5": 2396, "debi_2_0": 3195, "debi_2_5": 3993,
        "debi_3_0": 4792, "debi_3_5": 5591,
    },
    "KS 1.20": {
        "H": 700, "B": 1030, "L": 700,
        "debi_1_5": 2913, "debi_2_0": 3884, "debi_2_5": 4855,
        "debi_3_0": 5826, "debi_3_5": 6796,
    },
    "KS 1.30": {
        "H": 700, "B": 1195, "L": 700,
        "debi_1_5": 3430, "debi_2_0": 4573, "debi_2_5": 5716,
        "debi_3_0": 6859, "debi_3_5": 8002,
    },
    "KS 1.40": {
        "H": 700, "B": 1360, "L": 700,
        "debi_1_5": 3946, "debi_2_0": 5262, "debi_2_5": 6577,
        "debi_3_0": 7893, "debi_3_5": 9208,
    },
    "KS 1.50": {
        "H": 865, "B": 700, "L": 700,
        "debi_1_5": 2414, "debi_2_0": 3218, "debi_2_5": 4023,
        "debi_3_0": 4828, "debi_3_5": 5632,
    },
    "KS 1.60": {
        "H": 865, "B": 865, "L": 700,
        "debi_1_5": 3078, "debi_2_0": 4103, "debi_2_5": 5129,
        "debi_3_0": 6155, "debi_3_5": 7181,
    },
    "KS 1.70": {
        "H": 865, "B": 1030, "L": 700,
        "debi_1_5": 3741, "debi_2_0": 4989, "debi_2_5": 6236,
        "debi_3_0": 7483, "debi_3_5": 8730,
    },
    "KS 1.80": {
        "H": 865, "B": 1195, "L": 700,
        "debi_1_5": 4405, "debi_2_0": 5874, "debi_2_5": 7342,
        "debi_3_0": 8810, "debi_3_5": 10279,
    },
    "KS 1.90": {
        "H": 865, "B": 1360, "L": 700,
        "debi_1_5": 5069, "debi_2_0": 6759, "debi_2_5": 8448,
        "debi_3_0": 10138, "debi_3_5": 11828,
    },
    # --- 1000 mm (H) serisi ---
    "KS 1.100": {
        "H": 1030, "B": 700, "L": 700,
        "debi_1_5": 2948, "debi_2_0": 3931, "debi_2_5": 4914,
        "debi_3_0": 5897, "debi_3_5": 6880,
    },
    "KS 1.110": {
        "H": 1030, "B": 865, "L": 700,
        "debi_1_5": 3661, "debi_2_0": 4881, "debi_2_5": 6102,
        "debi_3_0": 7322, "debi_3_5": 8542,
    },
    "KS 1.130": {
        "H": 1030, "B": 1030, "L": 700,
        "debi_1_5": 4570, "debi_2_0": 6093, "debi_2_5": 7617,
        "debi_3_0": 9140, "debi_3_5": 10663,
    },
    "KS 1.150": {
        "H": 1030, "B": 1360, "L": 700,
        "debi_1_5": 6192, "debi_2_0": 8256, "debi_2_5": 10319,
        "debi_3_0": 12383, "debi_3_5": 14447,
    },
    # --- 1195 mm serisi ---
    "KS 1.200": {
        "H": 1195, "B": 1030, "L": 700,
        "debi_1_5": 5399, "debi_2_0": 7198, "debi_2_5": 8998,
        "debi_3_0": 10797, "debi_3_5": 12597,
    },
    "KS 1.250": {
        "H": 1195, "B": 1855, "L": 700,
        "debi_1_5": 10188, "debi_2_0": 13584, "debi_2_5": 16980,
        "debi_3_0": 20376, "debi_3_5": 23771,
    },
    # --- 1360 mm serisi ---
    "KS 1.300": {
        "H": 1360, "B": 1360, "L": 700,
        "debi_1_5": 8437, "debi_2_0": 11249, "debi_2_5": 14062,
        "debi_3_0": 16874, "debi_3_5": 19686,
    },
    "KS 1.400": {
        "H": 1360, "B": 2020, "L": 700,
        "debi_1_5": 12856, "debi_2_0": 17142, "debi_2_5": 21427,
        "debi_3_0": 25713, "debi_3_5": 29998,
    },
    # --- 1525 mm serisi ---
    "KS 1.400X": {
        "H": 1525, "B": 1855, "L": 700,
        "debi_1_5": 13315, "debi_2_0": 17754, "debi_2_5": 22192,
        "debi_3_0": 26630, "debi_3_5": 31069,
    },
    "KS 1.500": {
        "H": 1855, "B": 1525, "L": 700,
        "debi_1_5": 13351, "debi_2_0": 17801, "debi_2_5": 22251,
        "debi_3_0": 26702, "debi_3_5": 31152,
    },
}


# Hava hızı seçenekleri
HAVA_HIZLARI = [
    (1.5, "debi_1_5"),
    (2.0, "debi_2_0"),
    (2.5, "debi_2_5"),
    (3.0, "debi_3_0"),
    (3.5, "debi_3_5"),
]


def modeller() -> List[str]:
    """Tüm model isimleri."""
    return list(VENTAS_KS_SERISI.keys())


def model_bilgisi(model: str) -> Dict[str, Any]:
    """Model bilgisi."""
    return dict(VENTAS_KS_SERISI.get(model, {}))


def debi_hesapla(model: str, hava_hizi_ms: float = 2.0) -> Optional[float]:
    """
    Model + hava hızına göre debiyi döner (m³/h).
    Desteklenmeyen hız için interpolasyon yapar.
    """
    m = VENTAS_KS_SERISI.get(model)
    if not m:
        return None

    # Tam eşleşme
    for hiz, anahtar in HAVA_HIZLARI:
        if abs(hiz - hava_hizi_ms) < 0.01:
            return m.get(anahtar)

    # İnterpolasyon
    hizlar = [h for h, _ in HAVA_HIZLARI]
    if hava_hizi_ms <= hizlar[0]:
        return m.get("debi_1_5")
    if hava_hizi_ms >= hizlar[-1]:
        return m.get("debi_3_5")

    for i in range(len(HAVA_HIZLARI) - 1):
        h1, a1 = HAVA_HIZLARI[i]
        h2, a2 = HAVA_HIZLARI[i + 1]
        if h1 <= hava_hizi_ms <= h2:
            d1 = m.get(a1, 0)
            d2 = m.get(a2, 0)
            oran = (hava_hizi_ms - h1) / (h2 - h1)
            return d1 + oran * (d2 - d1)
    return None


def en_uygun_model(debi_m3h: float,
                    hava_hizi_ms: float = 2.0,
                    tolerans: float = 0.10) -> Dict[str, Any]:
    """
    Verilen debi ve hava hızı için en uygun modeli bulur.

    Args:
        debi_m3h: Hedef debi (m³/h)
        hava_hizi_ms: Hedef hava hızı (m/s)
        tolerans: Kabul edilebilir sapma (0.10 = %10)

    Returns:
        {"model": ..., "H": ..., "B": ..., "L": ...,
         "debi_gercek": ..., "hava_hizi_gercek": ..., "sapma": ...}
        veya None
    """
    en_iyi = None
    en_kucuk_sapma = float('inf')

    for model, bilgi in VENTAS_KS_SERISI.items():
        debi_model = debi_hesapla(model, hava_hizi_ms)
        if debi_model is None or debi_model <= 0:
            continue
        sapma = abs(debi_model - debi_m3h) / debi_m3h
        if sapma < en_kucuk_sapma:
            en_kucuk_sapma = sapma
            en_iyi = {
                "model": model,
                "H": bilgi["H"],
                "B": bilgi["B"],
                "L": bilgi["L"],
                "debi_gercek": debi_model,
                "hava_hizi_gercek": hava_hizi_ms,
                "sapma": sapma,
            }

    if en_iyi and en_iyi["sapma"] <= tolerans:
        return en_iyi
    return en_iyi  # tolerans dışı olsa da en iyiyi dön