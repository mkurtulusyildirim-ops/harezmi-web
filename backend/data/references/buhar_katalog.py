# data/references/buhar_katalog.py
"""
Buhar sistemleri katalog verileri.

Bu modül SADECE VERİ içerir — sınıf, fonksiyon, hesap YOK.
Motor (core/engines/buhar_motoru.py) ve UI (ui/.../buhar_sistemleri/*)
buradan import eder.

Kapsam:
  * Kazan: yakıtlar, kazan tipleri, yakıt fiyat tahmini
  * Boru: malzemeler, fittings eşdeğer, DN listesi, kondenstop tipleri
  * Yalıtım: malzemeler, DN dış çaplar, standart kalınlıklar
  * Ekipman: ekipman tipleri ve U aralıkları
  * Kondens: tank standartları, pompa tipleri
"""

from __future__ import annotations
from typing import Dict, Any, List


# =====================================================================
#  1) KAZAN — YAKITLAR
# =====================================================================
# Birim: birim yakıt, alt ısıl değer kJ/birim, emisyon kg CO2/birim yakıt
YAKITLAR: Dict[str, Dict[str, Any]] = {
    "Doğalgaz":               {"birim": "m³",  "alt_isil": 34500, "emisyon_co2": 2.0},
    "LPG (Propan)":           {"birim": "kg",  "alt_isil": 46300, "emisyon_co2": 3.0},
    "Fuel-Oil (Light)":       {"birim": "kg",  "alt_isil": 42600, "emisyon_co2": 3.2},
    "Fuel-Oil (Heavy)":       {"birim": "kg",  "alt_isil": 40800, "emisyon_co2": 3.5},
    "Kömür (Linyit)":         {"birim": "kg",  "alt_isil": 22000, "emisyon_co2": 3.8},
    "Kömür (Taş)":            {"birim": "kg",  "alt_isil": 29000, "emisyon_co2": 3.6},
    "Biyokütle (Odun)":       {"birim": "kg",  "alt_isil": 15000, "emisyon_co2": 0.5},
    "Biyokütle (Pellets)":    {"birim": "kg",  "alt_isil": 18000, "emisyon_co2": 0.6},
    "Elektrik (Endüstriyel)": {"birim": "kWh", "alt_isil": 3600,  "emisyon_co2": 0.5},
}

# Yakıt birim fiyatları (TL/birim) — rapor tahmini için
YAKIT_FIYAT_TAHMINI: Dict[str, float] = {
    "Doğalgaz":               1.5,
    "LPG (Propan)":           4.5,
    "Fuel-Oil (Light)":       3.0,
    "Fuel-Oil (Heavy)":       2.5,
    "Kömür (Linyit)":         0.8,
    "Kömür (Taş)":            1.2,
    "Biyokütle (Odun)":       0.5,
    "Biyokütle (Pellets)":    0.7,
    "Elektrik (Endüstriyel)": 2.0,
}


# =====================================================================
#  2) KAZAN — TİPLERİ VE VERİM ARALIKLARI
# =====================================================================
KAZAN_TIPLERI: Dict[str, Dict[str, float]] = {
    "Duman Borulu (Fire-tube)":          {"verim_min": 82.0, "verim_max": 90.0},
    "Su Borulu (Water-tube)":            {"verim_min": 85.0, "verim_max": 93.0},
    "Elektrikli":                        {"verim_min": 98.0, "verim_max": 99.0},
    "Atık Isı Geri Kazanımlı":           {"verim_min": 75.0, "verim_max": 85.0},
    "Sıvı Yakıtlı (Fuel-oil)":           {"verim_min": 80.0, "verim_max": 88.0},
    "Katı Yakıtlı (Kömür/Biyokütle)":    {"verim_min": 75.0, "verim_max": 85.0},
}


# Kazan standart limitleri (EN 12953)
KAZAN_VERIM_LIMIT_YUZDE: float = 82.0     # EN 12953 minimum
KAZAN_YUZEY_YUKU_LIMIT: float = 250.0     # kW/m² (brüt ısıl yüzey yükü üst sınırı)
KAZAN_REFERANS_YUZEY_YUKU: float = 180.0  # kW/m² (tasarım referansı)
BLOF_ORAN_MIN_YUZDE: float = 3.0          # EN 12953
BLOF_ORAN_MAX_YUZDE: float = 7.0


# =====================================================================
#  3) BORU — MALZEMELERİ VE PÜRÜZLÜLÜK
# =====================================================================
# Pürüzlülük (roughness) değerleri: m cinsinden
BORU_MALZEMELERI: Dict[str, float] = {
    "Çelik (S235)":            0.045,
    "Paslanmaz Çelik (304)":   0.015,
    "Paslanmaz Çelik (316)":   0.015,
    "Bakır":                   0.0015,
    "Krom-Molibden (P11)":     0.03,
}


# =====================================================================
#  4) BORU — FITTINGS EŞDEĞER UZUNLUK FAKTÖRLERİ
# =====================================================================
# Eşdeğer uzunluk / iç çap oranı (L_eq / D)
FITTINGS_ESDEGER: Dict[str, float] = {
    "Dirsek 90° (R=1D)":           0.8,
    "Dirsek 90° (R=1.5D)":         0.5,
    "Dirsek 45°":                  0.4,
    "T-Bağlantı (geçiş)":          0.3,
    "T-Bağlantı (dal)":            1.2,
    "Redüksiyon (büyük→küçük)":    0.5,
    "Redüksiyon (küçük→büyük)":    0.7,
    "Küresel Vana (tam açık)":     0.5,
    "Sürgülü Vana":                0.2,
    "Kelebek Vana":                0.3,
    "Çek Valf (küresel)":          2.5,
    "Çek Valf (kaldırma)":         1.5,
    "Kondenstop (termostatik)":    2.0,
    "Kondenstop (mekanik)":        3.0,
    "Buhar Separator":             1.5,
    "Filtre (Y-tipi)":             1.0,
    "Emniyet Ventili":             1.5,
    "Orifis Plakası":              2.0,
}


# =====================================================================
#  5) BORU — DN LİSTESİ (İÇ ÇAPLAR, mm)
# =====================================================================
DN_LISTESI: Dict[str, float] = {
    "DN15": 15.8,  "DN20": 21.0,  "DN25": 26.6,  "DN32": 35.1,
    "DN40": 40.9,  "DN50": 52.5,  "DN65": 67.9,  "DN80": 80.9,
    "DN100": 102.3, "DN125": 128.0, "DN150": 154.0, "DN200": 204.0,
    "DN250": 254.0, "DN300": 304.0,
}


# =====================================================================
#  6) BORU — KONDENSTOP TİPLERİ VE KAPASİTE ARALIKLARI (kg/h)
# =====================================================================
KONDENSTOP_TIPLERI: Dict[str, Dict[str, float]] = {
    "Termostatik (Düşük Kapasite)":   {"min": 0,   "max": 200},
    "Termostatik (Orta Kapasite)":    {"min": 100, "max": 800},
    "Mekanik (Float & Thermostatic)": {"min": 200, "max": 2000},
    "Mekanik (Denge pistonlu)":       {"min": 100, "max": 1000},
    "Mekanik (Ters emme)":            {"min": 50,  "max": 600},
}


# Buhar özgül hacmi yaklaşık değerleri (m³/kg) — basınca göre
# Kaynak: Spirax Sarco Steam Tables (yaklaşık)
BUHAR_OZGUL_HACIM_DOYMUS: Dict[float, float] = {
    1.0:  1.694,   # ~1 bar
    5.0:  0.375,   # ~5 bar
    10.0: 0.194,   # ~10 bar
    15.0: 0.132,   # ~15 bar
    20.0: 0.100,   # ~20 bar ve üzeri
}
BUHAR_OZGUL_HACIM_KIZGIN: Dict[float, float] = {
    10.0: 0.232,
    20.0: 0.170,
}


# =====================================================================
#  7) YALITIM — MALZEMELERİ (λ, W/mK)
# =====================================================================
YALITIM_MALZEMELERI: Dict[str, float] = {
    "Cam Yünü (Camwool)":              0.040,
    "Taş Yünü (Stonewool)":            0.042,
    "Poliüretan Sert Köpük (PUR)":     0.025,
    "Polistiren Sert Köpük (EPS)":     0.035,
    "Kalsiyum Silikat":                0.055,
    "Perlit (Toz)":                    0.060,
    "Vakum Yalıtım Paneli (VIP)":      0.008,
    "Elastomerik Köpük (Armaflex)":    0.038,
}


# =====================================================================
#  8) YALITIM — DN DIŞ ÇAPLAR (mm)
# =====================================================================
DN_DIS_CAP: Dict[str, float] = {
    "DN15": 21.3,  "DN20": 26.9,  "DN25": 33.7,  "DN32": 42.4,
    "DN40": 48.3,  "DN50": 60.3,  "DN65": 76.1,  "DN80": 88.9,
    "DN100": 114.3, "DN125": 139.7, "DN150": 168.3, "DN200": 219.1,
    "DN250": 273.0, "DN300": 323.9,
}


# Standart yalıtım kalınlıkları (mm) — TS EN ISO 12241 / DIN 4140
STANDART_KALINLIKLAR: List[int] = [
    20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300
]

# Yalıtım yüzey sıcaklığı üst sınırı (°C) — İş güvenliği
YALITIM_YUZEY_SICAKLIK_LIMIT: float = 50.0

# Yalıtım dış yüzey yayma katsayısı (alüminyum kaplama)
YALITIM_YAYMA_KATSAYISI: float = 0.90

# Stefan-Boltzmann sabiti (W/m²K⁴)
STEFAN_BOLTZMANN: float = 5.670374e-8


# =====================================================================
#  9) EKİPMAN — TİPLERİ VE U ARALIKLARI (W/m²K)
# =====================================================================
EKIPMAN_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Plakalı Eşanjör (Buhar-Su)": {
        "U_aralik": (2000, 5000),
        "kullanım": "Buhar ile su ısıtma"
    },
    "Borulu Eşanjör (Buhar-Su)": {
        "U_aralik": (500, 1500),
        "kullanım": "Buhar ile su ısıtma (düşük U)"
    },
    "Buhar Enjektörü": {
        "U_aralik": (0, 0),
        "kullanım": "Buhar ile su karıştırma"
    },
    "Buhar Karıştırıcı": {
        "U_aralik": (0, 0),
        "kullanım": "Buhar ile hava karıştırma"
    },
    "Buharlı Isıtıcı (Havalandırma)": {
        "U_aralik": (20, 60),
        "kullanım": "Buhar ile hava ısıtma"
    },
    "Proses Ekipmanı (Reaktör)": {
        "U_aralik": (100, 300),
        "kullanım": "Buhar ile proses ısıtma"
    },
}

# Eşanjör ısıl denge toleransı (%)
EKIPMAN_ISIL_DENGE_TOLERANS_YUZDE: float = 10.0

# TEMA kirlilik direnci varsayılanı (m²K/W)
TEMA_KIRLILIK_DIRENCI: float = 0.00017

# LMTD düzeltme katsayısı aralığı
LMTD_DUZELTME_MIN: float = 0.85
LMTD_DUZELTME_MAX: float = 0.95


# =====================================================================
#  10) KONDENS — TANK STANDARTLARI (Litre)
# =====================================================================
TANK_STANDART_LITRE: List[int] = [
    100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 7500, 10000
]


# =====================================================================
#  11) KONDENS — POMPA TİPLERİ
# =====================================================================
POMPA_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Santrifüj (Yüksek Debili)":       {"basinc_aralik": (2, 8),  "verim": 65},
    "Vorteks (Küçük Debili)":          {"basinc_aralik": (3, 10), "verim": 60},
    "Pistonlu (Yüksek Basınçlı)":      {"basinc_aralik": (5, 25), "verim": 75},
    "Dalgıç (Kondens tankı içi)":      {"basinc_aralik": (2, 6),  "verim": 55},
}

# Atmosfer basıncı yükü (mSS)
ATMOSFER_BASINC_MSS: float = 10.33

# Kondens yoğunlukları sıcaklığa göre (kg/m³)
KONDENS_YOGUNLUK: Dict[str, float] = {
    "sicak_90": 965.0,
    "sicak_80": 971.0,
    "soguk":    983.0,
}


# =====================================================================
#  12) BUHAR KAZANI — IAPWS/DOYMUŞ BUHAR YAKLAŞIKLARI
# =====================================================================
# Doyma sıcaklığı formülü katsayıları (yaklaşık, 1-20 bar arası)
DOYMA_SICAKLIK_FORMUL: Dict[str, float] = {
    "sabit": 99.6,
    "katsayi_1": 11.2,
    "katsayi_2": -0.25,
    "katsayi_3": 0.003,
}

# Su özgül ısısı (kJ/kg·K)
SU_CP: float = 4.186

# Buhar gizli ısısı varsayılanı (kJ/kg)
BUHAR_GIZLI_ISI_VARSAYILAN: float = 2250.0

# Besleme suyu referans entalpisi (kJ/kg)
BESLEME_SUYU_REF_ENTALPI: float = 419.0

# Flaş buhar gizli ısısı (kJ/kg, 100°C'de)
FLAS_BUHA_GIZLI_ISI: float = 2257.0


# =====================================================================
#  13) VİZE KONTROL LİMİTLERİ (Standart uyum)
# =====================================================================
VIZE_LIMITLERI: Dict[str, Dict[str, Any]] = {
    "kazan_verim": {
        "limit": 82.0,
        "karsilastirma": ">=",
        "aciklama": "EN 12953 minimum kazan verimi",
        "birim": "%",
    },
    "kazan_yuzey_yuku": {
        "limit": 250.0,
        "karsilastirma": "<=",
        "aciklama": "Brüt ısıl yüzey yükü üst sınırı",
        "birim": "kW/m²",
    },
    "yalitim_yuzey_sicaklik": {
        "limit": 50.0,
        "karsilastirma": "<=",
        "aciklama": "İş güvenliği yüzey sıcaklığı üst sınırı",
        "birim": "°C",
    },
    "boru_akis_hizi": {
        "limit": 25.0,
        "karsilastirma": "<=",
        "aciklama": "ASME B31.1 maksimum buhar akış hızı",
        "birim": "m/s",
    },
    "ekipman_isil_denge": {
        "limit": 10.0,
        "karsilastirma": "<=",
        "aciklama": "Eşanjör ısıl denge toleransı",
        "birim": "%",
    },
    "npsh_kavitasyon": {
        "limit": 0.0,
        "karsilastirma": ">",
        "aciklama": "NPSH_av > NPSH_req",
        "birim": "mSS",
    },
}


# =====================================================================
#  YARDIMCI FONKSİYONLAR (saf veri — motor değil)
# =====================================================================
def yakit_listesi() -> List[str]:
    """Mevcut yakıtların listesi."""
    return list(YAKITLAR.keys())


def kazan_tipi_listesi() -> List[str]:
    """Mevcut kazan tiplerinin listesi."""
    return list(KAZAN_TIPLERI.keys())


def dn_listesi() -> List[str]:
    """DN çapları listesi."""
    return list(DN_LISTESI.keys())


def yalitim_malzemeleri_listesi() -> List[str]:
    """Yalıtım malzemeleri listesi."""
    return list(YALITIM_MALZEMELERI.keys())


def ekipman_tipi_listesi() -> List[str]:
    """Ekipman tipi listesi."""
    return list(EKIPMAN_TIPLERI.keys())


def pompa_tipi_listesi() -> List[str]:
    """Pompa tipi listesi."""
    return list(POMPA_TIPLERI.keys())


def fittings_listesi() -> List[str]:
    """Fittings tipleri listesi."""
    return list(FITTINGS_ESDEGER.keys())


def kondenstop_tipi_listesi() -> List[str]:
    """Kondenstop tipi listesi."""
    return list(KONDENSTOP_TIPLERI.keys())