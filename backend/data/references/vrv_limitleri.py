# data/references/vrv_limitleri.py
"""
VRV/VRF boru ve sistem limitleri — üretici referansı.

Daikin VRV IV için tipik değerler. Mitsubishi/Toshiba için küçük farklar olabilir.
"""

from typing import Dict


# =====================================================================
#  BORU UZUNLUK LİMİTLERİ
# =====================================================================
BORU_LIMITLERI: Dict[str, Dict] = {
    "Daikin": {
        "max_esdeger_uzunluk_m": 165,           # toplam eşdeğer
        "max_gercek_uzunluk_m": 130,            # toplam gerçek
        "max_ilk_refnet_m": 130,                # dış üniteden ilk refnete
        "max_ic_uzaklik_m": 40,                 # ilk refnet → en uzak iç ünite
        "max_esdeger_ic_uzaklik_m": 90,
        "max_kot_farki_dis_ic_m": 50,           # dış → iç ünite max yükseklik farkı
        "max_kot_farki_ic_ic_m": 15,            # iç üniteler arası max fark
        "min_boru_uzunluk_m": 3,                # çok kısa hat problemi
    },
    "Mitsubishi": {
        "max_esdeger_uzunluk_m": 175,
        "max_gercek_uzunluk_m": 145,
        "max_ilk_refnet_m": 130,
        "max_ic_uzaklik_m": 40,
        "max_esdeger_ic_uzaklik_m": 90,
        "max_kot_farki_dis_ic_m": 50,
        "max_kot_farki_ic_ic_m": 15,
        "min_boru_uzunluk_m": 3,
    },
    "Toshiba": {
        "max_esdeger_uzunluk_m": 165,
        "max_gercek_uzunluk_m": 130,
        "max_ilk_refnet_m": 120,
        "max_ic_uzaklik_m": 40,
        "max_esdeger_ic_uzaklik_m": 85,
        "max_kot_farki_dis_ic_m": 50,
        "max_kot_farki_ic_ic_m": 15,
        "min_boru_uzunluk_m": 3,
    },
}


# =====================================================================
#  YAĞ DÖNÜŞÜ (OIL RETURN) LİMİTLERİ
# =====================================================================
# Dikey yükselen gaz hattında her X m'de bir oil trap gerekir
OIL_TRAP_ARALIK_M: Dict[str, float] = {
    "Daikin": 10.0,
    "Mitsubishi": 10.0,
    "Toshiba": 10.0,
}

# Yatay hatta eğim (%)
YATAY_HAT_EGIM_YUZDE: float = 1.0  # %1 → ters yön (akış yönüne karşı)


# =====================================================================
#  BORU ÇAPI TABLOLARI (mm)
# =====================================================================
# Dış ünite kapasitesine göre ana sıvı hattı
ANA_SIVI_CAP_DIS_KAPASITE: Dict[float, float] = {
    # (kW üst sınır): mm
    12.5: 9.52,
    20.0: 9.52,
    30.0: 12.70,
    40.0: 12.70,
    50.0: 15.88,
    70.0: 15.88,
    100.0: 19.05,
    999.0: 22.20,
}

# Ana gaz hattı (dış ünite)
ANA_GAZ_CAP_DIS_KAPASITE: Dict[float, float] = {
    12.5: 15.88,
    20.0: 19.05,
    30.0: 22.20,
    40.0: 25.40,
    50.0: 28.58,
    70.0: 28.58,
    100.0: 34.93,
    999.0: 41.28,
}

# Branş boruları (iç ünite kapasitesine göre)
BRANS_SIVI_CAP_IC_KAPASITE: Dict[float, float] = {
    3.0: 6.35,
    6.0: 6.35,
    10.0: 9.52,
    16.0: 9.52,
    999.0: 12.70,
}

BRANS_GAZ_CAP_IC_KAPASITE: Dict[float, float] = {
    3.0: 12.70,
    6.0: 12.70,
    10.0: 15.88,
    16.0: 19.05,
    999.0: 22.20,
}


# =====================================================================
#  KAPASİTE DÜZELTME FAKTÖRLERİ
# =====================================================================
# Sıcaklık düzeltmesi (iç ünite ısıtma)
def kapasite_duzeltme_sicaklik(dis_sicaklik_c: float, sezon: str = "kis") -> float:
    """
    Dış hava sıcaklığına göre kapasite çarpanı.
    Nominal: yaz 35°C, kış 7°C.
    """
    if sezon == "kis":
        # Isıtma: 7°C nominal → 1.0
        # -5°C → 0.75, -15°C → 0.55
        if dis_sicaklik_c >= 7:
            return 1.0
        if dis_sicaklik_c >= -5:
            return 1.0 - (7 - dis_sicaklik_c) * 0.0185  # -5°C'de 0.78
        if dis_sicaklik_c >= -15:
            return 0.78 - (-5 - dis_sicaklik_c) * 0.023  # -15°C'de 0.55
        return 0.55
    else:
        # Soğutma: 35°C nominal → 1.0
        if dis_sicaklik_c <= 35:
            return 1.0
        if dis_sicaklik_c <= 43:
            return 1.0 - (dis_sicaklik_c - 35) * 0.015  # 43°C'de 0.88
        return 0.88


# Boru uzunluk düzeltmesi (eşdeğer uzunluk → kapasite kaybı)
def kapasite_duzeltme_boru(esdeger_uzunluk_m: float) -> float:
    """
    5 m nominal → 1.0
    100 m → 0.88
    """
    if esdeger_uzunluk_m <= 5:
        return 1.0
    if esdeger_uzunluk_m >= 100:
        return 0.88
    return 1.0 - (esdeger_uzunluk_m - 5) / 95 * 0.12


# Kot farkı düzeltmesi
def kapasite_duzeltme_kot_farki(kot_farki_m: float, sezon: str = "kis") -> float:
    """
    Dış ünite iç üniteden yüksekse (kış) veya alçaksa (yaz) düzeltme.
    """
    if abs(kot_farki_m) <= 5:
        return 1.0
    if sezon == "kis":
        # Dış ünite üstteyse (pozitif) ısıtmada kayıp
        if kot_farki_m > 0:
            return max(0.85, 1.0 - (kot_farki_m - 5) * 0.005)
        return 1.0
    else:
        # Yaz: iç üniteler yukarıda → sıvı kolonu → basınç kaybı
        if kot_farki_m < 0:
            return max(0.88, 1.0 - (abs(kot_farki_m) - 5) * 0.004)
        return 1.0


# =====================================================================
#  ENERJİ SİMÜLASYONU İÇİN VARSAYILANLAR
# =====================================================================
YILLIK_CALISMA_SAATI: Dict[str, int] = {
    "ofis": 2600,
    "konut": 1800,
    "otel": 4500,
    "avm": 4000,
    "hastane": 6000,
    "restoran": 3200,
    "okul": 1600,
}

# Kısmi yük faktörü (yıllık ortalama % tam yükün kaçı)
KISMI_YUK_FAKTORU: Dict[str, float] = {
    "ofis": 0.55,
    "konut": 0.45,
    "otel": 0.50,
    "avm": 0.60,
    "hastane": 0.65,
    "restoran": 0.55,
    "okul": 0.50,
}

# Elektrik birim fiyatı (TL/kWh) — 2025 referans
ELEKTRIK_BIRIM_FIYAT_TL_KWH: float = 4.5