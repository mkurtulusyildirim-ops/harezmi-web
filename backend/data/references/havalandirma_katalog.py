# data/references/havalandirma_katalog.py
"""
Havalandirma Katalogu - Merkezi Sabit Veri Deposu.

Kapsam:
    Kanal hiz limitleri, surtunme sabitleri, fitting zeta degerleri,
    menfez hiz limitleri, fan verim egrileri, basincLandirma parametreleri,
    otopark CO/NOx seyreltme, duman kontrol debileri, sac kalinliklari
    (SMACNA), yalitim kalinliklari, filtre siniflari, psikrometri sabitleri.

Referanslar:
    - ASHRAE Handbook Fundamentals (2017) Ch.21 Duct Design
    - ASHRAE 62.1-2019 (Ventilation for Acceptable Indoor Air Quality)
    - ASHRAE 170-2017 (Ventilation of Health Care Facilities)
    - SMACNA HVAC Duct Construction Standards (3rd Ed.)
    - DW/144 (UK Sheet Metal Ductwork)
    - TS 7363 (Havalandirma tesisati - Turkiye)
    - TS EN 12101-6 (Basinclandirma sistemleri)
    - TS EN 14303 (Yalitim malzemeleri)
    - EN 779 / ISO 16890 (Filtre siniflari)
    - Idelchik (Handbook of Hydraulic Resistance)

Mimari:
    Bu dosya SADECE VERI icerir. Hesap yapmaz. UI import etmez.
    Mevcut kataloglari bozmaz, onlari import eder:
        - core.models.smacna  (sac kalinligi tablosu)
        - data.references.havalandirma_veritabani  (mahal debisi)
        - data.references.menfez_katalog  (firma urunleri)
        - data.references.ashrae_veritabani  (ASHRAE 62.1)

Kullanim:
    from data.references.havalandirma_katalog import (
        KANAL_HIZ_LIMITLERI,
        SURTUNME_SABITLERI,
        FITTING_ZETA,
        MENFEZ_HIZ_LIMITLERI,
        FAN_VERIM_EGRISI,
        BASINCLANDIRMA,
        OTOPARK_CO_NOX,
        DUMAN_KONTROL,
        YALITIM_KALINLIKLARI,
        FILTRE_SINIFLARI,
        PSIKROMETRI,
        ozet,
    )
"""

from __future__ import annotations

from typing import Dict, List, Tuple, Any

# =====================================================================
#  MEVCUT KATALOGLARI IMPORT (bozmadan kullan)
# =====================================================================
try:
    from core.models.smacna import (
        sac_kalinligi,
        basinc_sinifi_bul,
        BASINC_SINIFLARI,
    )
    _SMACNA_AVAILABLE = True
except ImportError:
    sac_kalinligi = None
    basinc_sinifi_bul = None
    BASINC_SINIFLARI = [250, 500, 750, 1000, 1500, 2000]
    _SMACNA_AVAILABLE = False

try:
    from data.references.havalandirma_veritabani import MAHAL_HAVALANDIRMA
    _MAHAL_AVAILABLE = True
except ImportError:
    MAHAL_HAVALANDIRMA = {}
    _MAHAL_AVAILABLE = False

try:
    from data.references.menfez_katalog import (
        MENFEZ_KATALOG,
        firmalar as menfez_firmalari,
    )
    _MENFEZ_AVAILABLE = True
except ImportError:
    MENFEZ_KATALOG = {}
    menfez_firmalari = lambda: []
    _MENFEZ_AVAILABLE = False

try:
    from data.references.ashrae_veritabani import ASHRAE_62_1
    _ASHRAE_AVAILABLE = True
except ImportError:
    ASHRAE_62_1 = {}
    _ASHRAE_AVAILABLE = False


# =====================================================================
#  BOLUM 1 - KANAL HIZ LIMITLERI (m/s)
# =====================================================================
# Kaynak: ASHRAE Fundamentals Ch.21, TS 7363, DW/144
# Not: Konfor sistemlerinde ses onemli -> daha dusuk hiz
#      Endustriyel sistemlerde maliyet onemli -> daha yuksek hiz
# =====================================================================
KANAL_HIZ_LIMITLERI: Dict[str, Dict[str, float]] = {
    # Konfor sistemleri (sessizlik oncelikli)
    "konfor": {
        "ana_kanal":       6.0,   # ana hat
        "kol_kanal":       5.0,   # kol
        "menfez_oncesi":   3.5,   # menfez baglantisi
        "emme_ana":        5.0,   # egzoz ana
        "emme_kol":        4.0,   # egzoz kol
        "mutfak_egzoz":   10.0,   # davlumbaz
    },
    # Endustriyel (yuksek debi, ses tolere edilir)
    "endustriyel": {
        "ana_kanal":      10.0,
        "kol_kanal":       8.0,
        "menfez_oncesi":   6.0,
        "emme_ana":       10.0,
        "emme_kol":        8.0,
        "mutfak_egzoz":   12.0,
    },
    # Yuksek hizli sistemler (HVAC - dar kesit)
    "yuksek_hizli": {
        "ana_kanal":      15.0,
        "kol_kanal":      12.0,
        "menfez_oncesi":   8.0,
        "emme_ana":       12.0,
        "emme_kol":       10.0,
        "mutfak_egzoz":   15.0,
    },
    # Mahal tipi bazli (NR limitleri ile uyumlu)
    "mahal_bazli": {
        "hastane":        4.0,
        "ofis":           5.0,
        "konut":          4.5,
        "okul":           5.0,
        "avm":            6.5,
        "restoran":       7.0,
        "sinema":         4.0,
        "laboratuvar":    8.0,
        "otopark":       10.0,
        "fabrika":        9.0,
    },
}


# =====================================================================
#  BOLUM 2 - SURTUNME SABITLERI
# =====================================================================
# Kaynak: ASHRAE Fundamentals Ch.21, Idelchik
# =====================================================================

# Malzeme puruzluluk degerleri (m) - epsilon
MALZEME_PURUZLULUK: Dict[str, float] = {
    "galvaniz":       0.00009,   # cinko kapli celik
    "aluminyum":      0.000045,
    "paslanmaz":      0.000045,
    "plastik":        0.000010,  # PVC
    "pvc":            0.000010,
    "fleks":          0.0015,    # esnek kanal
    "beton":          0.0010,    # beton kanal
    "tugla":          0.0030,    # tugla kanal
}

# Standart hava ozellikleri (20 C, 1 atm)
HAVA_OZELLIKLERI: Dict[str, float] = {
    "rho_20c":        1.204,     # kg/m3  (20 C)
    "rho_0c":         1.293,     # kg/m3  (0 C)
    "rho_40c":        1.127,     # kg/m3  (40 C)
    "nu_20c":         1.506e-5,  # m2/s   (kinematik viskozite)
    "mu_20c":         1.825e-5,  # Pa.s   (dinamik viskozite)
    "cp_20c":         1005.0,    # J/kg.K (ozgul isi)
    "pr_20c":         0.71,      # Prandtl sayisi
}

# Esdeger cap katsayilari
ESDEGER_CAP: Dict[str, float] = {
    # Dikdortgen icin hidrolik cap: Dh = 2*a*b/(a+b)
    "hidrolik_katsayi": 2.0,
    # Esdeger cap (ses/kayip): De = 1.30 * (a*b)^0.625 / (a+b)^0.25
    "esdeger_katsayi": 1.30,
    "esdeger_us_ab": 0.625,
    "esdeger_us_toplam": 0.25,
    # Oval kanal esdeger capi icin
    "oval_duzeltme": 1.05,
}

# Darcy-Weisbach surtunme katsayisi (f) sinirlari
DARCY_SINIRLARI: Dict[str, float] = {
    "laminer_ust":   2300.0,     # Re < 2300 -> laminer
    "turbulans_alt": 4000.0,     # Re >= 4000 -> turbulans
    "f_min":         0.008,      # min f (asiri puruzsuz)
    "f_max":         0.10,       # max f (asiri puruzlu)
    "f_fallback":    0.02,       # hesap yapilamazsa
}


# =====================================================================
#  BOLUM 3 - FITTING ZETA DEGERLERI
# =====================================================================
# Kaynak: SMACNA, Idelchik
# Zeta = basinc kayip katsayisi (boyutsuz)
# dP = zeta * rho * v^2 / 2
# =====================================================================
FITTING_ZETA: Dict[str, Dict[str, Any]] = {
    # DIRSEKLER (90 derece)
    "dirsek_90": {
        "r_D_0_5":    1.50,   # r/D = 0.5 (keskin)
        "r_D_1_0":    0.70,   # r/D = 1.0 (standart)
        "r_D_1_5":    0.40,   # r/D = 1.5 (yumusak)
        "r_D_2_0":    0.30,   # r/D = 2.0
        "r_D_3_0":    0.22,   # cok yumusak
        "kanatli_1":  0.45,   # tek kanat
        "kanatli_2":  0.28,   # cift kanat
        "kanatli_3":  0.20,   # uc kanat
    },
    # DIRSEKLER (45 derece)
    "dirsek_45": {
        "r_D_0_5":    0.60,
        "r_D_1_0":    0.30,
        "r_D_1_5":    0.20,
        "r_D_2_0":    0.15,
    },
    # DIRSEKLER (30 derece)
    "dirsek_30": {
        "r_D_1_0":    0.20,
        "r_D_1_5":    0.13,
        "r_D_2_0":    0.10,
    },
    # REDUKSIYONLAR (daralan)
    "reduksiyon_daralan": {
        "aci_10":     0.05,
        "aci_20":     0.08,
        "aci_30":     0.13,
        "aci_45":     0.20,
        "aci_60":     0.32,
        "aci_90":     0.50,
        "ani":        0.60,   # aniden daralan
    },
    # REDUKSIYONLAR (genisleyen)
    "reduksiyon_genisleyen": {
        "aci_10":     0.10,
        "aci_20":     0.18,
        "aci_30":     0.28,
        "aci_45":     0.45,
        "aci_60":     0.60,
        "aci_90":     0.80,
        "ani":        0.90,
    },
    # T BAGLANTILARI
    "t_baglanti": {
        "duz_akim":       0.10,   # duz gecis
        "yan_akim_90":    1.30,   # 90 derece yan
        "yan_akim_45":    0.60,   # 45 derece yan
        "ayrilma":        0.90,   # ayrilma
        "birlesme":       1.20,   # birlesme
    },
    # GECISLER (yuvarlak <-> dikdortgen)
    "gecis_yuvarlak_dikdortgen": {
        "aci_15":     0.10,
        "aci_30":     0.25,
        "aci_45":     0.50,
        "aci_60":     0.80,
        "ani":        1.10,
    },
    # DAMPERLER
    "damper": {
        "kelebek_acik":       0.20,
        "kelebek_45":         2.50,
        "kelebek_30":         8.00,
        "paralel_acik":       0.15,
        "paralel_45":         1.20,
        "yangin_damper_acik": 0.30,
        "yangin_damper_45":   3.00,
    },
    # IZGARALAR / MENFEZLER
    "izgara": {
        "duz_kanatli":     1.20,
        "egik_kanatli":    1.50,
        "petek":           2.00,
        "tel_kafes":       1.80,
    },
    # FLEKS BAGLANTI
    "fleks": {
        "kisa_300mm":      0.80,
        "orta_600mm":      1.50,
        "uzun_1000mm":     2.50,
    },
    # FILTRE
    "filtre": {
        "g4_kaba":         0.30,
        "f7_orta":         0.80,
        "f9_ince":         1.20,
        "h13_hepa":        2.50,
        "karbon":          1.50,
    },
    # SUSTURUCU (silencer)
    "susturucu": {
        "kisa_600mm":      0.60,
        "orta_1200mm":     1.20,
        "uzun_2400mm":     2.20,
    },
    # CIHAZLAR (ic kayiplar - uretici verir, tipik)
    "cihaz": {
        "isi_geri_kazanim": 1.20,
        "isitma_bataryasi": 0.30,
        "sogutma_bataryasi": 0.50,
        "nemlendirici":     0.60,
        "fan_ic":           0.00,   # fan kendi basincini uretir
    },
}


# =====================================================================
#  BOLUM 4 - MENFEZ HIZ LIMITLERI VE NR LIMITLERI
# =====================================================================
# Kaynak: ASHRAE, ISO 1996
# =====================================================================

# Menfez cikis hizlari (m/s)
MENFEZ_HIZ_LIMITLERI: Dict[str, Dict[str, float]] = {
    # Ufleme menfezleri
    "ufleme": {
        "tavan_diffuzor":      2.5,   # tavan difuzoru
        "duvar_izgarasi":      2.0,   # duvar izgarasi
        "zemin_izgarasi":      2.0,
        "lineer":              1.5,
        "anemostat":           3.0,
        "nozzle":              6.0,
        "yuksek_hizli":       10.0,
    },
    # Emme menfezleri
    "emme": {
        "tavan_izgarasi":      2.0,
        "duvar_izgarasi":      2.5,
        "zemin_izgarasi":      2.0,
        "davlumbaz":           5.0,
        "kanal_agzi":          3.0,
    },
    # Menfez boyut limitleri (mm)
    "boyut": {
        "min_kenar":         100.0,
        "max_kenar_yuvarlak": 630.0,
        "max_kenar_dikdortgen": 1200.0,
        "standart_adim":      50.0,   # 50 mm adimlarla
    },
}

# Mahal tipi NR limitleri (ASHRAE, ISO 1996)
NR_LIMITLERI: Dict[str, Dict[str, int]] = {
    "hastane_hasta_odasi":   {"ideal": 30, "kabul": 35, "max": 40},
    "hastane_ameliyat":      {"ideal": 25, "kabul": 30, "max": 35},
    "hastane_koridor":       {"ideal": 35, "kabul": 40, "max": 45},
    "ofis_ozel":             {"ideal": 30, "kabul": 35, "max": 40},
    "ofis_acik":             {"ideal": 35, "kabul": 40, "max": 45},
    "konut_yatak":           {"ideal": 25, "kabul": 30, "max": 35},
    "konut_salon":           {"ideal": 30, "kabul": 35, "max": 40},
    "okul_sinif":            {"ideal": 35, "kabul": 40, "max": 45},
    "okul_kutuphane":        {"ideal": 30, "kabul": 35, "max": 40},
    "avm_magaza":            {"ideal": 40, "kabul": 45, "max": 50},
    "restoran":              {"ideal": 40, "kabul": 45, "max": 50},
    "sinema":                {"ideal": 30, "kabul": 35, "max": 40},
    "tiyatro":               {"ideal": 30, "kabul": 35, "max": 40},
    "laboratuvar":           {"ideal": 40, "kabul": 45, "max": 50},
    "otopark":               {"ideal": 50, "kabul": 55, "max": 60},
    "fabrika":               {"ideal": 55, "kabul": 60, "max": 65},
    "spor_salonu":           {"ideal": 45, "kabul": 50, "max": 55},
    "otel_odasi":            {"ideal": 30, "kabul": 35, "max": 40},
    "otel_lobi":             {"ideal": 40, "kabul": 45, "max": 50},
}

# Menfez atis mesafesi (throw) - tipik degerler (m)
MENFEZ_ATIS_MESAFESI: Dict[str, Tuple[float, float]] = {
    # (min, max) - debi ve boyuta gore
    "tavan_diffuzor":       (1.5, 6.0),
    "duvar_izgarasi":       (2.0, 8.0),
    "lineer":               (1.0, 4.0),
    "anemostat":            (1.5, 5.0),
    "nozzle":               (5.0, 25.0),
}


# =====================================================================
#  BOLUM 5 - FAN VERIM EGRILERI VE SECIM PARAMETRELERI
# =====================================================================
# Kaynak: Firma kataloglari (Systemair, Vent-Axia, Greenheck, EBM-Papst)
# Not: Gercek secim icin uretici egrisi gerekir. Bu degerler on-secim icindir.
# =====================================================================

# Fan tipi bazli verim degerleri
FAN_VERIM_EGRISI: Dict[str, Dict[str, float]] = {
    # Santrifuj fanlar (yuksek basinc)
    "santrifuj_radyal": {
        "verim_min":   0.55,
        "verim_ort":   0.65,
        "verim_max":   0.75,
        "basinc_max":  2500.0,   # Pa
        "debi_max":    50000.0,  # m3/h
        "ses_seviyesi": 75.0,    # dB(A)
    },
    "santrifuj_geri_egik": {
        "verim_min":   0.60,
        "verim_ort":   0.72,
        "verim_max":   0.82,
        "basinc_max":  3000.0,
        "debi_max":    80000.0,
        "ses_seviyesi": 72.0,
    },
    "santrifuj_ileri_egik": {
        "verim_min":   0.50,
        "verim_ort":   0.60,
        "verim_max":   0.68,
        "basinc_max":  1500.0,
        "debi_max":    30000.0,
        "ses_seviyesi": 78.0,
    },
    # Aksiyel fanlar (dusuk basinc, yuksek debi)
    "aksiyel": {
        "verim_min":   0.40,
        "verim_ort":   0.55,
        "verim_max":   0.70,
        "basinc_max":  500.0,
        "debi_max":    100000.0,
        "ses_seviyesi": 80.0,
    },
    # Plug fan (kanalsiz, serbest)
    "plug": {
        "verim_min":   0.55,
        "verim_ort":   0.68,
        "verim_max":   0.78,
        "basinc_max":  2000.0,
        "debi_max":    60000.0,
        "ses_seviyesi": 74.0,
    },
    # EC fan (elektronik komutasyonlu, yuksek verim)
    "ec_radyal": {
        "verim_min":   0.65,
        "verim_ort":   0.75,
        "verim_max":   0.85,
        "basinc_max":  2000.0,
        "debi_max":    20000.0,
        "ses_seviyesi": 70.0,
    },
    "ec_aksiyel": {
        "verim_min":   0.55,
        "verim_ort":   0.68,
        "verim_max":   0.78,
        "basinc_max":  400.0,
        "debi_max":    15000.0,
        "ses_seviyesi": 72.0,
    },
    # Cati fanlari (egzoz)
    "cati_radyal": {
        "verim_min":   0.50,
        "verim_ort":   0.62,
        "verim_max":   0.72,
        "basinc_max":  1200.0,
        "debi_max":    40000.0,
        "ses_seviyesi": 76.0,
    },
    "cati_aksiyel": {
        "verim_min":   0.40,
        "verim_ort":   0.52,
        "verim_max":   0.62,
        "basinc_max":  400.0,
        "debi_max":    60000.0,
        "ses_seviyesi": 78.0,
    },
    # Jet fan (otopark)
    "jet_fan": {
        "verim_min":   0.55,
        "verim_ort":   0.65,
        "verim_max":   0.75,
        "basinc_max":  800.0,
        "debi_max":    8000.0,
        "ses_seviyesi": 70.0,
    },
    # Duman tahliye fani (yuksek sicaklik)
    "duman_tahliye": {
        "verim_min":   0.45,
        "verim_ort":   0.58,
        "verim_max":   0.68,
        "basinc_max":  1500.0,
        "debi_max":    50000.0,
        "ses_seviyesi": 80.0,
    },
}

# Fan guvenlik katsayilari
FAN_GUVENLIK: Dict[str, float] = {
    "debi_emniyet":   1.10,   # %10 fazla debi
    "basinc_emniyet": 1.15,   # %15 fazla basinc
    "guc_emniyet":    1.20,   # %20 fazla guc
    "motor_emniyet":  1.25,   # motor secim emniyeti
}

# Motor guc serisi (kW)
MOTOR_GUC_SERISI: List[float] = [
    0.09, 0.12, 0.18, 0.25, 0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3.0, 4.0, 5.5,
    7.5, 11.0, 15.0, 18.5, 22.0, 30.0, 37.0, 45.0, 55.0, 75.0, 90.0, 110.0,
    132.0, 160.0, 200.0, 250.0, 315.0,
]

# Fan ses seviyesi (dB(A)) - LwA
FAN_SES_SEVIYELERI: Dict[str, Dict[str, float]] = {
    # Tip: {debi_araligi: LwA dB}
    "kucuk":   {"debi_max":  5000.0, "LwA": 65.0},
    "orta":    {"debi_max": 20000.0, "LwA": 75.0},
    "buyuk":   {"debi_max": 50000.0, "LwA": 85.0},
    "cok_buyuk": {"debi_max": 150000.0, "LwA": 95.0},
}


# =====================================================================
#  BOLUM 6 - BASINCLANDIRMA (EN 12101-6)
# =====================================================================
# Kaynak: TS EN 12101-6 (Basinclandirma sistemleri)
# Amac: Yangin aninda kacis yollarini dumandan korumak
# =====================================================================

# Basinclandirma hedef degerleri
BASINCLANDIRMA_HEDEF: Dict[str, float] = {
    # Basinc farklari (Pa)
    "kapi_kapali_min":      50.0,   # kapi kapali minimum
    "kapi_kapali_max":      60.0,   # kapi kapali maksimum (fazlasi kapiyi acmaz)
    "kapi_acik_min":        10.0,   # kapi acik minimum
    "kapi_acik_max":        25.0,   # kapi acik maksimum
    # Kapi kuvvet limitleri
    "kapi_kuvvet_max_N":   110.0,   # maksimum acma kuvveti
    "kapi_kuvvet_ideal_N":  70.0,   # ideal acma kuvveti
}

# Merdiven kovasi basincLandirma
MERDIVEN_BASINCLANDIRMA: Dict[str, Any] = {
    # Kapi sizinti alanlari (m2)
    "kapi_sizinti_alan": {
        "tek_kapi":       0.020,   # standart tek kapi
        "cift_kapi":      0.040,
        "yangin_kapisi":  0.015,   # sizdirmaz yangin kapisi
    },
    # Basinc seviyeleri (Pa)
    "basinc_kapi_kapali":  50.0,
    "basinc_kapi_acik":    10.0,
    # Basamak basi basinc artisi (Pa/kat)
    "kat_basinc_artis":    2.0,
    # Maksimum kapi kuvveti (N)
    "kapi_kuvvet_max":    110.0,
    # Hava debisi formul katsayisi
    "sizinti_katsayisi":   0.83,   # Cd (deSarj katsayisi)
    # Hava yogunlugu (kg/m3, 20 C)
    "rho_hava":            1.204,
}

# Asansor kuyusu basincLandirma
ASANSOR_BASINCLANDIRMA: Dict[str, Any] = {
    # Asansor kapisi sizinti
    "kapi_sizinti_alan":   0.030,   # m2 (asansor kapisi)
    # Basinc hedefi
    "basinc_hedef_pa":     50.0,
    "basinc_max_pa":       60.0,
    # Debi hesabi
    "hava_degisim_sayisi": 10.0,   # 1/saat minimum
    # Asansor kuyusu kesiti tipik (m2)
    "kuyu_kesiti_min":     2.0,
    "kuyu_kesiti_max":     8.0,
}

# Siginak basincLandirma (TS EN 12101-6)
SIGINAK_BASINCLANDIRMA: Dict[str, Any] = {
    # Siginak tipi
    "siginak_tipi": {
        "tip_1":  {"kisi_max": 50,   "debi_kisi": 3.0},   # kucuk
        "tip_2":  {"kisi_max": 150,  "debi_kisi": 3.0},   # orta
        "tip_3":  {"kisi_max": 300,  "debi_kisi": 2.5},   # buyuk
        "tip_4":  {"kisi_max": 600,  "debi_kisi": 2.0},   # cok buyuk
    },
    # Taze hava debisi (m3/h/kisi)
    "taze_hava_min_kisi":  3.0,
    "taze_hava_max_kisi":  5.0,
    # Hava degisim sayisi (1/saat)
    "hava_degisim_min":    6.0,
    "hava_degisim_max":   12.0,
    # Filtre sinifi
    "filtre_sinifi":       "F7",
    # Basinc
    "basinc_hedef_pa":     30.0,
}

# BasincLandirma icin ortam kosullari
BASINCLANDIRMA_ORTAM: Dict[str, float] = {
    "sicaklik_C":          20.0,
    "rho_hava":            1.204,   # kg/m3
    "yercekimi":           9.81,    # m/s2
    "atmosfer_basinci":    101325.0,  # Pa
}


# =====================================================================
#  BOLUM 7 - OTOPARK CO / NOx SEYRELTME
# =====================================================================
# Kaynak: ASHRAE 62.1, NFPA 88A
# =====================================================================

OTOPARK_CO_NOX: Dict[str, Any] = {
    # Zararli gaz limitleri
    "co_limit_ppm": {
        "kisa_sure":       100.0,   # 15 dakika (peak)
        "orta_sure":        50.0,   # 1 saat
        "uzun_sure":        35.0,   # 8 saat (OSHA)
        "hedef":            25.0,   # tasarim hedefi
    },
    "nox_limit_ppm": {
        "kisa_sure":         5.0,
        "orta_sure":         3.0,
        "hedef":             2.0,
    },
    # Arac emisyon degerleri
    "arac_emission": {
        "benzinli_idle_co_g_s":  0.5,    # g/s
        "dizel_idle_co_g_s":     0.3,
        "benzinli_idle_nox_g_s": 0.05,
        "dizel_idle_nox_g_s":    0.15,
        "ortalama_co_g_s":       0.40,   # karisik
        "ortalama_nox_g_s":      0.10,
    },
    # Hareket yogunlugu (arac/saat)
    "hareket_yogunlugu": {
        "dusuk":    10.0,   # konut
        "orta":     30.0,   # ofis
        "yuksek":   60.0,   # AVM
        "cok_yuksek": 100.0, # havalimani
    },
    # Hava degisim sayisi (1/saat) - minimum
    "hava_degisim": {
        "kapali_otopark_min":  6.0,
        "kapali_otopark_max": 12.0,
        "jet_fanli_min":       4.0,
        "jet_fanli_max":       8.0,
        "dogal_min":           3.0,
    },
    # Jet fan parametreleri
    "jet_fan": {
        "itki_min_N":        300.0,
        "itki_max_N":        500.0,
        "debi_min_m3h":     2000.0,
        "debi_max_m3h":     8000.0,
        "ses_max_dBA":        70.0,
        "yerlesim_aralik_m":  25.0,   # fandan fana mesafe
    },
    # CO sensor yerlesimi
    "co_sensor": {
        "yukseklik_min_m":     1.5,
        "yukseklik_max_m":     2.0,
        "aralik_max_m":       25.0,
        "set_point_ppm":      30.0,
        "alarm_ppm":          50.0,
    },
    # Otopark siniflandirmasi
    "otopark_tipi": {
        "konut":        {"yogunluk": "dusuk",     "degisim": 6.0},
        "ofis":         {"yogunluk": "orta",      "degisim": 8.0},
        "avm":          {"yogunluk": "yuksek",    "degisim": 10.0},
        "hastane":      {"yogunluk": "orta",      "degisim": 8.0},
        "havalimani":   {"yogunluk": "cok_yuksek","degisim": 12.0},
    },
}


# =====================================================================
#  BOLUM 8 - DUMAN KONTROL SISTEMLERI (TS EN 12101)
# =====================================================================
# Kaynak: TS EN 12101-1/-2/-3/-6
# =====================================================================

DUMAN_KONTROL: Dict[str, Any] = {
    # Kat duman tahliye
    "kat_duman_tahliye": {
        "hava_degisim_min":     10.0,   # 1/saat
        "hava_degisim_max":     15.0,
        "kat_yukseklik_max_m":   4.0,
        "debi_katsayisi_m3h_m2": 30.0,   # m3/h.m2 tabanli
    },
    # Koridor duman tahliye
    "koridor_duman_tahliye": {
        "hava_degisim_min":      8.0,
        "hava_degisim_max":     12.0,
        "hava_hizi_max_ms":      1.0,   # kapi agzi hiz
        "debi_min_m3h":       3000.0,
    },
    # Atriyum (duman rezervuari)
    "atriyum": {
        "duman_rezervuar_hacim_m3":  500.0,   # min
        "hava_degisim_min":            4.0,
        "duman_perde_yukseklik_m":     0.5,   # min
        "rezervuar_yukseklik_m":       1.0,   # min
        "tahliye_kapasitesi_m3h":  20000.0,   # min
    },
    # Merdiven kovasi (basincLandirma ile birlikte)
    "merdiven_kovasi": {
        "basinc_min_pa":      50.0,
        "basinc_max_pa":      60.0,
        "hava_degisim_min":    6.0,
        "hava_degisim_max":   10.0,
    },
    # Yangin pompa dairesi / trafo
    "ozel_mahal": {
        "yangin_pompa":   {"hava_degisim": 12.0, "basinc_min_pa": 30.0},
        "trafo":          {"hava_degisim": 15.0, "basinc_min_pa": 25.0},
        "jenerator":      {"hava_degisim": 15.0, "basinc_min_pa": 25.0},
        "siginak":        {"hava_degisim": 10.0, "basinc_min_pa": 30.0},
    },
    # Duman kontrol fanlari
    "duman_fani": {
        "sicaklik_min_C":     200.0,   # 2 saat dayanim
        "sicaklik_max_C":     400.0,   # 1 saat dayanim
        "sicaklik_ozel_C":    600.0,   # ozel
        "verim_min":            0.50,
        "verim_max":            0.68,
        "basinc_emniyet":       1.20,
        "debi_emniyet":         1.10,
    },
    # Duman kontrol damperleri
    "duman_damper": {
        "sicaklik_min_C":     250.0,   # 2 saat
        "sicaklik_max_C":     400.0,
        "sizinti_max_m3h_m":    5.0,   # birim uzunluk
        "zeta_acik":            0.30,
        "zeta_kapali":         99.00,
    },
    # Duman sensor / algilama
    "duman_sensor": {
        "yukseklik_max_m":     12.0,
        "aralik_max_m":         7.5,
        "alarm_suresi_sn":      30.0,
    },
}


# =====================================================================
#  BOLUM 9 - SAC KALINLIKLARI (SMACNA)
# =====================================================================
# Kaynak: SMACNA HVAC Duct Construction Standards (3rd Ed.)
# Not: Ana veri core/models/smacna.py icinde. Burada sadece
#      yalitim ve takviye bilgileri var. sac_kalinligi() fonksiyonu
#      smacna.py'den import edildi (yukarida).
# =====================================================================

# Kanal sac malzemesi
SAC_MALZEME: Dict[str, Dict[str, float]] = {
    "galvaniz":     {"yogunluk_kg_m3": 7850.0, "kaplama_um": 20.0},
    "paslanmaz":    {"yogunluk_kg_m3": 7900.0, "kaplama_um":  0.0},
    "aluminyum":    {"yogunluk_kg_m3": 2700.0, "kaplama_um":  0.0},
    "siyah_sac":    {"yogunluk_kg_m3": 7850.0, "kaplama_um":  0.0},
}

# T-rails / takviye bilgileri
TAKVIYE_BILGISI: Dict[str, Dict[str, Any]] = {
    # Kanal kenari -> takviye tipi
    "kenar_500":     {"tip": "yok",              "aralik_mm": 0},
    "kenar_750":     {"tip": "T-rail",           "aralik_mm": 1200},
    "kenar_1000":    {"tip": "T-rail",           "aralik_mm": 1000},
    "kenar_1250":    {"tip": "T-rail + kose",    "aralik_mm": 900},
    "kenar_1500":    {"tip": "T-rail + kose",    "aralik_mm": 800},
    "kenar_2000":    {"tip": "T-rail + kose + capraz", "aralik_mm": 600},
}

# Flans / birlestirme bilgileri
FLANS_BILGISI: Dict[str, Dict[str, float]] = {
    "sipral_flans":    {"adim_mm": 3000.0, "sac_mm": 1.0},
    "TDF_flans":       {"adim_mm": 3000.0, "sac_mm": 1.2},
    "slip_on_flans":   {"adim_mm": 2400.0, "sac_mm": 0.8},
    "kose_flans":      {"adim_mm": 3000.0, "sac_mm": 1.0},
}

# Kanal agirlik hesabi icin (kg/m)
KANAL_AGIRLIK_FORMUL: Dict[str, float] = {
    "galvaniz_yogunluk":  7850.0,   # kg/m3
    "cevre_katsayi":      2.0,      # cevre = 2*(a+b)
    "metre_1000":      1000.0,      # mm -> m
}


# =====================================================================
#  BOLUM 10 - YALITIM KALINLIKLARI (TS EN 14303)
# =====================================================================
# Kaynak: TS EN 14303 (Yalitim malzemeleri), ASHRAE 90.1
# =====================================================================

YALITIM_KALINLIKLARI: Dict[str, Dict[str, Any]] = {
    # ISI YALITIMI (kullanim sicakligina gore)
    "isi_yalitim": {
        "soguk_0_10C":     {"malzeme": "elastomerik", "kalinlik_mm": 19.0},
        "soguk_10_20C":    {"malzeme": "elastomerik", "kalinlik_mm": 25.0},
        "soguk_20_30C":    {"malzeme": "elastomerik", "kalinlik_mm": 32.0},
        "orta_30_60C":     {"malzeme": "cam_yunu",    "kalinlik_mm": 40.0},
        "sicak_60_120C":   {"malzeme": "tas_yunu",    "kalinlik_mm": 50.0},
        "sicak_120_200C":  {"malzeme": "tas_yunu",    "kalinlik_mm": 80.0},
        "sicak_200_400C":  {"malzeme": "seramik_yunu","kalinlik_mm": 100.0},
    },
    # SES YALITIMI (kanal sesi)
    "ses_yalitim": {
        "konfor":          {"malzeme": "tas_yunu",    "kalinlik_mm": 25.0, "yogunluk_kg_m3": 40.0},
        "orta":            {"malzeme": "tas_yunu",    "kalinlik_mm": 50.0, "yogunluk_kg_m3": 60.0},
        "endustriyel":     {"malzeme": "tas_yunu",    "kalinlik_mm": 80.0, "yogunluk_kg_m3": 80.0},
        "akustik_kanal":   {"malzeme": "cam_yunu",    "kalinlik_mm": 25.0, "yogunluk_kg_m3": 24.0},
    },
    # YANGIN YALITIMI
    "yangin_yalitim": {
        "yangin_kapisi":   {"malzeme": "tas_yunu",    "kalinlik_mm": 50.0, "yangin_dayanim_dk": 60},
        "yangin_kanali":   {"malzeme": "seramik_yun", "kalinlik_mm": 80.0, "yangin_dayanim_dk": 120},
    },
    # Yalitim malzemesi yogunluklari (kg/m3)
    "malzeme_yogunluk": {
        "elastomerik":     60.0,
        "cam_yunu":        24.0,
        "tas_yunu":        40.0,
        "seramik_yunu":    96.0,
        "poliuretan":      40.0,
        "xps":             35.0,
        "eps":             20.0,
    },
    # Yalitim isi iletkenlik (W/m.K)
    "isi_iletkenlik": {
        "elastomerik":     0.040,
        "cam_yunu":        0.040,
        "tas_yunu":        0.040,
        "seramik_yunu":    0.060,
        "poliuretan":      0.025,
        "xps":             0.030,
        "eps":             0.038,
    },
}


# =====================================================================
#  BOLUM 11 - FILTRE SINIFLARI (EN 779 / ISO 16890)
# =====================================================================
# Kaynak: EN 779, ISO 16890, ASHRAE 52.2
# =====================================================================

FILTRE_SINIFLARI: Dict[str, Dict[str, Any]] = {
    # Kaba filtreler (G sinifi)
    "G1": {"aciklama": "Kaba toz",      "verim_%": 50.0,  "dp_pa": 25.0,  "kullanim": "on_filtre"},
    "G2": {"aciklama": "Kaba toz",      "verim_%": 65.0,  "dp_pa": 30.0,  "kullanim": "on_filtre"},
    "G3": {"aciklama": "Kaba toz",      "verim_%": 80.0,  "dp_pa": 35.0,  "kullanim": "on_filtre"},
    "G4": {"aciklama": "Kaba toz",      "verim_%": 90.0,  "dp_pa": 40.0,  "kullanim": "on_filtre"},
    # Orta filtreler (M / F sinifi)
    "M5": {"aciklama": "Orta toz",      "verim_%": 40.0,  "dp_pa": 80.0,  "kullanim": "ana_filtre"},
    "M6": {"aciklama": "Orta toz",      "verim_%": 60.0,  "dp_pa": 90.0,  "kullanim": "ana_filtre"},
    "F7": {"aciklama": "Ince toz",      "verim_%": 80.0,  "dp_pa": 120.0, "kullanim": "ana_filtre"},
    "F8": {"aciklama": "Ince toz",      "verim_%": 90.0,  "dp_pa": 140.0, "kullanim": "ana_filtre"},
    "F9": {"aciklama": "Ince toz",      "verim_%": 95.0,  "dp_pa": 160.0, "kullanim": "son_filtre"},
    # Yuksek verimli filtreler (H / HEPA)
    "H10": {"aciklama": "Yuksek verim",  "verim_%": 85.0,  "dp_pa": 200.0, "kullanim": "hepa"},
    "H11": {"aciklama": "Yuksek verim",  "verim_%": 95.0,  "dp_pa": 220.0, "kullanim": "hepa"},
    "H12": {"aciklama": "Yuksek verim",  "verim_%": 99.5,  "dp_pa": 250.0, "kullanim": "hepa"},
    "H13": {"aciklama": "HEPA",          "verim_%": 99.95, "dp_pa": 300.0, "kullanim": "hepa"},
    "H14": {"aciklama": "HEPA",          "verim_%": 99.995,"dp_pa": 350.0, "kullanim": "hepa"},
    "U15": {"aciklama": "ULPA",          "verim_%": 99.9995,"dp_pa": 400.0,"kullanim": "ulpa"},
    "U16": {"aciklama": "ULPA",          "verim_%": 99.99995,"dp_pa": 450.0,"kullanim": "ulpa"},
    "U17": {"aciklama": "ULPA",          "verim_%": 99.999995,"dp_pa": 500.0,"kullanim": "ulpa"},
}

# Mahal tipi -> filtre onerisi
MAHAL_FILTRE_ONERI: Dict[str, List[str]] = {
    "ofis":             ["G4", "F7"],
    "konut":            ["G4", "F7"],
    "okul":             ["G4", "F7"],
    "avm":              ["G4", "F7"],
    "restoran":         ["G4", "F7"],
    "hastane_hasta":    ["G4", "F7", "F9"],
    "hastane_ameliyat": ["G4", "F7", "H13"],
    "hastane_yogun":    ["G4", "F7", "H13"],
    "laboratuvar":      ["G4", "F7", "F9"],
    "temiz_oda":        ["G4", "F7", "H13"],
    "temiz_oda_iso5":   ["G4", "F7", "H14"],
    "endustriyel":      ["G4", "F7"],
    "otopark":          ["G4"],
}


# =====================================================================
#  BOLUM 12 - PSIKROMETRI SABITLERI
# =====================================================================
# Kaynak: ASHRAE Fundamentals Ch.1 (Psychrometrics)
# =====================================================================

PSIKROMETRI: Dict[str, float] = {
    # Standart atmosfer
    "P_atm_deniz":         101325.0,   # Pa
    "P_atm_ankara":         90000.0,   # Pa (yaklasik)
    "P_atm_istanbul":      101325.0,
    # Sicaklik donusumleri
    "K_offset":             273.15,
    # Su buhari
    "R_su":                 461.5,     # J/kg.K
    "R_hava":               287.05,    # J/kg.K
    "cp_hava":             1005.0,     # J/kg.K
    "cp_su_buhari":        1860.0,     # J/kg.K
    "h_fg_0C":          2501000.0,     # J/kg (0 C'de buharlasma isisi)
    # Standart hava yogunlugu
    "rho_20C_deniz":          1.204,   # kg/m3
    "rho_20C_1000m":          1.083,
    # Konfor araliklari
    "konfor_T_min_C":          20.0,
    "konfor_T_max_C":          26.0,
    "konfor_RH_min":           30.0,
    "konfor_RH_max":           60.0,
    # Saglik limitleri
    "min_RH_saglik":           30.0,
    "max_RH_saglik":           70.0,
}


# =====================================================================
#  YARDIMCI FONKSIYONLAR
# =====================================================================

def kanal_hiz_limiti(sistem_tipi: str = "konfor",
                     kanal_tipi: str = "ana_kanal") -> float:
    """
    Kanal hiz limiti (m/s).

    sistem_tipi : 'konfor', 'endustriyel', 'yuksek_hizli'
    kanal_tipi  : 'ana_kanal', 'kol_kanal', 'menfez_oncesi', ...
    """
    grup = KANAL_HIZ_LIMITLERI.get(sistem_tipi, KANAL_HIZ_LIMITLERI["konfor"])
    return float(grup.get(kanal_tipi, 6.0))


def malzeme_epsilon(malzeme: str) -> float:
    """Malzeme adindan puruzluluk (m). Kismi eslesme."""
    ad = (malzeme or "").lower()
    # Turkce -> ASCII
    tr = str.maketrans(
        "iissccgguuoo" * 0 +  # yer tutucu (asagidaki uzun string)
        "ıİşŞçÇğĞüÜöÖ",
        "iissccgguuoo",
    )
    ad = ad.translate(tr)
    for anahtar, val in MALZEME_PURUZLULUK.items():
        if anahtar in ad:
            return float(val)
    return 0.00009   # varsayilan galvaniz


def fitting_zeta(tip: str, alt_tip: str = "") -> float:
    """
    Fitting zeta degeri (boyutsuz).

    tip      : 'dirsek_90', 'reduksiyon_daralan', 't_baglanti', ...
    alt_tip  : 'r_D_1_0', 'aci_30', 'yan_akim_90', ...
    """
    grup = FITTING_ZETA.get(tip)
    if not grup:
        return 1.0
    if alt_tip and alt_tip in grup:
        return float(grup[alt_tip])
    # Yoksa ilk sayisal degeri don
    for v in grup.values():
        if isinstance(v, (int, float)):
            return float(v)
    return 1.0


def nr_limiti(mahal_tipi: str) -> Dict[str, int]:
    """Mahal tipi NR limitleri."""
    ad = (mahal_tipi or "").lower()
    for anahtar, limits in NR_LIMITLERI.items():
        if anahtar in ad or ad in anahtar:
            return limits
    return {"ideal": 35, "kabul": 40, "max": 45}


def fan_verimi(fan_tipi: str) -> float:
    """Fan tipinin ortalama verimi."""
    grup = FAN_VERIM_EGRISI.get(fan_tipi)
    if not grup:
        return 0.65
    return float(grup.get("verim_ort", 0.65))


def motor_gucu_sec(gerekli_kw: float, emniyet: float = 1.25) -> float:
    """Motor guc serisinden uygun olani doner."""
    hedef = gerekli_kw * emniyet
    for guc in MOTOR_GUC_SERISI:
        if guc >= hedef:
            return guc
    return MOTOR_GUC_SERISI[-1]


def filtre_oner(mahal_tipi: str) -> List[str]:
    """Mahal tipine gore filtre onerisi."""
    ad = (mahal_tipi or "").lower()
    for anahtar, liste in MAHAL_FILTRE_ONERI.items():
        if anahtar in ad:
            return list(liste)
    return ["G4", "F7"]


def ozet() -> str:
    """Katalog ozeti - modul testi icin."""
    satirlar = [
        "=" * 60,
        "HAVALANDIRMA KATALOGU - OZET",
        "=" * 60,
        f"Kanal hiz gruplari     : {len(KANAL_HIZ_LIMITLERI)}",
        f"Malzeme puruzluluk     : {len(MALZEME_PURUZLULUK)}",
        f"Fitting zeta gruplari  : {len(FITTING_ZETA)}",
        f"Menfez hiz gruplari    : {len(MENFEZ_HIZ_LIMITLERI)}",
        f"NR limit mahal sayisi  : {len(NR_LIMITLERI)}",
        f"Fan tipi sayisi        : {len(FAN_VERIM_EGRISI)}",
        f"Motor guc serisi       : {len(MOTOR_GUC_SERISI)} adet",
        f"BasincLandirma alt grup: {len(MERDIVEN_BASINCLANDIRMA) + len(ASANSOR_BASINCLANDIRMA) + len(SIGINAK_BASINCLANDIRMA)}",
        f"Otopark CO/NOx         : {len(OTOPARK_CO_NOX)} grup",
        f"Duman kontrol          : {len(DUMAN_KONTROL)} grup",
        f"Yalitim malzeme        : {len(YALITIM_KALINLIKLARI['malzeme_yogunluk'])}",
        f"Filtre sinifi          : {len(FILTRE_SINIFLARI)}",
        f"Psikrometri sabit      : {len(PSIKROMETRI)}",
        "-" * 60,
        f"SMACNA modulu          : {'YUKLU' if _SMACNA_AVAILABLE else 'YOK'}",
        f"Mahal veritabani       : {'YUKLU' if _MAHAL_AVAILABLE else 'YOK'} ({len(MAHAL_HAVALANDIRMA)} mahal)",
        f"Menfez katalogu        : {'YUKLU' if _MENFEZ_AVAILABLE else 'YOK'}",
        f"ASHRAE 62.1            : {'YUKLU' if _ASHRAE_AVAILABLE else 'YOK'}",
        "=" * 60,
    ]
    return "\n".join(satirlar)


# =====================================================================
#  TEST
# =====================================================================
if __name__ == "__main__":
    print(ozet())
    print()
    print("Kanal hiz limiti (konfor/ana):  ", kanal_hiz_limiti("konfor", "ana_kanal"), "m/s")
    print("Malzeme epsilon (galvaniz):     ", malzeme_epsilon("Galvaniz"), "m")
    print("Fitting zeta (dirsek 90/r_D_1): ", fitting_zeta("dirsek_90", "r_D_1_0"))
    print("NR limiti (ofis_acik):          ", nr_limiti("ofis_acik"))
    print("Fan verimi (santrifuj_radyal):  ", fan_verimi("santrifuj_radyal"))
    print("Motor gucu (5 kW gerekli):      ", motor_gucu_sec(5.0), "kW")
    print("Filtre onerisi (hastane):       ", filtre_oner("hastane_ameliyat"))