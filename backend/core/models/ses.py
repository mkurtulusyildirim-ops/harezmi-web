# core/models/ses.py
"""
Ses (akustik) hesap modelleri — ASHRAE Handbook Ch.48 (2015).

NR (Noise Rating) ve NC (Noise Criteria) eğrileri için yaklaşık bant değerleri.
"""

from typing import Dict, List

# Oda tipi → NR limit (dB) — TS 7363 / ASHRAE
NR_LIMITLERI: Dict[str, int] = {
    "hastane":     35,
    "sinema":      30,
    "kütüphane":   35,
    "konut":       30,
    "ofis":        40,
    "okul":        35,
    "laboratuvar": 45,
    "restoran":    45,
    "avm":         45,
    "mağaza":      45,
}

# Kanal yüzeyine bağlı Lw referans (dB) — ampirik tablo
# v (m/s) → her metre için ses gücü katkısı
KANAL_SES_KATSAYILARI = {
    "Dikdörtgen": {
        # (debisi referans, hız sınırı) → Lw/m
        "v_1_3": 22.0,
        "v_3_5": 28.0,
        "v_5_8": 34.0,
        "v_8_plus": 40.0,
    },
    "Yuvarlak": {
        "v_1_3": 18.0,
        "v_3_5": 24.0,
        "v_5_8": 30.0,
        "v_8_plus": 36.0,
    },
}

# Fitting ses gücü (dB @ referans hız) — ampirik
FITTING_SES = {
    "Dirsek 90° (R/D=1)":   15.0,
    "Dirsek 90° (R/D=1.5)": 12.0,
    "Dirsek 90° (R/D=0.5)": 22.0,
    "Dirsek 45° (R/D=1)":    8.0,
    "T-Bağlantı (geçiş)":   18.0,
    "T-Bağlantı (dal)":     25.0,
    "Redüksiyon (D1/D2=2)": 14.0,
    "Damper (açık)":        10.0,
    "Yangın Damperi":       12.0,
    "Susturucu":            -8.0,   # negatif → ses azaltır (attenuation)
    "Dönüş (U-dönüş)":      20.0,
}