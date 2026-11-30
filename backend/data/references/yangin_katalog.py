# data/references/yangin_katalog.py
"""
Yangın tesisatı sistemleri katalog verileri.

10 alt-modül için SADECE VERİ içerir:
  1) Hidrant seçimi (NFPA 24 / TS 9812)
  2) Sprinkler tipi ve yerleşimi (NFPA 13 / TS 9812)
  3) Yangın algılama ve ihbar (NFPA 72 / EN 54)
  4) Yangın boru çapı / hidrolik (NFPA 13)
  5) Yangın damperi (NFPA 80 / EN 1366-2)
  6) Yangın dolabı seçimi (NFPA 14 / TS 9812)
  7) Hidrolik entegre (NFPA 13/14/20)
  8) Yangın pompası (NFPA 20)
  9) Gazlı söndürme (NFPA 2001 / ISO 14520)
  10) Yangın su deposu (NFPA 22 / TS EN 12845)

Kural: Sınıf/hesap YOK. Sadece sabit veri + saf yardımcı fonksiyonlar.

Standartlar:
  * NFPA 13 (Sprinkler)
  * NFPA 14 (Yangın dolabı)
  * NFPA 20 (Yangın pompası)
  * NFPA 22 (Su deposu)
  * NFPA 24 (Hidrant)
  * NFPA 72 (Algılama)
  * NFPA 80 (Damper)
  * NFPA 2001 (Gazlı söndürme)
  * TS 9812 (Yangın tesisatı)
  * TS EN 12845 (Sprinkler - Türk)
  * TS EN 671 (Hidrant - Türk)
  * EN 54 (Algılama - Avrupa)
  * EN 1366-2 (Damper - Avrupa)
  * ISO 14520 (Gazlı - Uluslararası)
  * TEMA (Isı değiştirici)
  * HI 9.6.1 (Pompa NPSH)

Düzenleme notu (01.10.2026):
  * İlk sürüm — damıtma sonrası temiz yapı
  * 8 UI'nin sabit verileri tek katalogda birleştirildi
  * DN_LISTESI_YANGIN tek liste (15 DN, tüm UI'lerin üst kümesi)
  * TEHLIKE_SINIFLARI ikiye ayrıldı (SPRINKLER + DEPO)
  * K-faktörü zengin format (deger + tavsiye_basinc)
"""

from __future__ import annotations
from typing import Dict, List, Tuple, Any


# =====================================================================
#  0) ORTAK ALTYAPI (tüm modüller kullanır)
# =====================================================================

# DN iç çapları (mm) — Schedule 40 çelik
DN_LISTESI_YANGIN: Dict[str, float] = {
    "DN15": 15.8,  "DN20": 21.0,  "DN25": 26.6,  "DN32": 35.1,
    "DN40": 40.9,  "DN50": 52.5,  "DN65": 67.9,  "DN80": 80.9,
    "DN100": 102.3, "DN125": 128.0, "DN150": 154.0, "DN200": 204.0,
    "DN250": 254.0, "DN300": 304.0,
}

# Hazen-Williams C katsayıları (NFPA 13)
C_KATSAYILARI_HAZEN: Dict[str, int] = {
    "Çelik (Siyah)":     120,
    "Çelik (Galvanizli)": 100,
    "Bakır":             140,
    "Paslanmaz Çelik":   130,
    "PVC / CPVC":        150,
    "Dökme Demir":       100,
}

# Boru pürüzlülüğü (mm) — Darcy-Weisbach için (gerekirse)
PURUZLULUK_YANGIN: Dict[str, float] = {
    "Çelik (Siyah)":     0.045,
    "Çelik (Galvanizli)": 0.15,
    "Bakır":             0.0015,
    "Paslanmaz Çelik":   0.045,
    "PVC / CPVC":        0.0015,
    "Dökme Demir":       0.25,
}

# Hız limitleri (m/s) — NFPA 13
HIZ_LIMITLERI_YANGIN: Dict[str, float] = {
    "Sprinkler Hattı": 6.0,
    "Kolektör Hattı":  8.0,
    "Ana Kollektör":  10.0,
}

# Suyun fiziksel özellikleri (20°C)
SU_RHO_YANGIN: float = 998.2   # kg/m³
SU_NU_YANGIN:  float = 1.002e-6  # m²/s

# Fiziksel sabitler
G:          float = 9.81        # m/s²
BAR_TO_MSS: float = 10.197      # 1 bar = 10.197 mSS
MSS_TO_BAR: float = 0.0981      # 1 mSS = 0.0981 bar


# =====================================================================
#  1) HİDRANT SEÇİMİ (NFPA 24 / TS 9812)
# =====================================================================

HIDRANT_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Standart Hidrant (DN80)": {
        "debi_ls": 5.0,
        "basinc_bar": 3.0,
        "baglanti_tipi": "Storz DN80",
        "kullanim": "Dış mekan, yangın araçları",
        "hortum_capi": "DN80",
    },
    "Yüksek Debi Hidrant (DN100)": {
        "debi_ls": 10.0,
        "basinc_bar": 4.0,
        "baglanti_tipi": "Storz DN100",
        "kullanim": "Endüstriyel, büyük yangınlar",
        "hortum_capi": "DN100",
    },
    "Dahili Hidrant (DN65)": {
        "debi_ls": 3.0,
        "basinc_bar": 2.5,
        "baglanti_tipi": "Storz DN65",
        "kullanim": "İç mekan, yüksek katlı binalar",
        "hortum_capi": "DN65",
    },
    "Harici Hidrant (DN80)": {
        "debi_ls": 5.0,
        "basinc_bar": 3.5,
        "baglanti_tipi": "Storz DN80",
        "kullanim": "Harici yangın söndürme",
        "hortum_capi": "DN80",
    },
}

# Eş zaman kullanım faktörü (NFPA 24)
HIDRANT_ESZAMAN_MIN: float = 0.4
HIDRANT_ESZAMAN_MAX: float = 1.0
HIDRANT_ESZAMAN_VARSAYILAN: float = 0.6


# =====================================================================
#  2) SPRINKLER TİPİ VE YERLEŞİMİ (NFPA 13 / TS 9812)
# =====================================================================

# Tehlike sınıfları (NFPA 13) — sprinkler odaklı
TEHLIKE_SINIFLARI_SPRINKLER: Dict[str, Dict[str, Any]] = {
    "Hafif Tehlike (Light Hazard)": {
        "max_alan_m2": 20.9,
        "max_aralik_m": 4.6,
        "min_basinc_bar": 0.5,
        "tavsiye_alan_m2": 18.6,
        "sprinkler_tipleri": [
            "Standart (Sıcaklık 68°C)",
            "Hızlı Tepkili (K-80)",
        ],
    },
    "Orta Tehlike - Grup 1 (Ordinary 1)": {
        "max_alan_m2": 18.6,
        "max_aralik_m": 4.6,
        "min_basinc_bar": 0.7,
        "tavsiye_alan_m2": 15.0,
        "sprinkler_tipleri": [
            "Standart (Sıcaklık 68°C)",
            "Hızlı Tepkili (K-80)",
            "Kapsama Alanlı (K-115)",
        ],
    },
    "Orta Tehlike - Grup 2 (Ordinary 2)": {
        "max_alan_m2": 18.6,
        "max_aralik_m": 4.6,
        "min_basinc_bar": 1.0,
        "tavsiye_alan_m2": 12.0,
        "sprinkler_tipleri": [
            "Standart (Sıcaklık 68°C)",
            "Hızlı Tepkili (K-80)",
            "Kapsama Alanlı (K-115)",
        ],
    },
    "Yüksek Tehlike - Grup 1 (Extra 1)": {
        "max_alan_m2": 12.0,
        "max_aralik_m": 3.7,
        "min_basinc_bar": 1.5,
        "tavsiye_alan_m2": 9.3,
        "sprinkler_tipleri": [
            "Standart (Sıcaklık 68°C)",
            "Hızlı Tepkili (K-115)",
            "Endüstriyel (K-160)",
        ],
    },
    "Yüksek Tehlike - Grup 2 (Extra 2)": {
        "max_alan_m2": 9.3,
        "max_aralik_m": 3.7,
        "min_basinc_bar": 2.0,
        "tavsiye_alan_m2": 7.4,
        "sprinkler_tipleri": [
            "Hızlı Tepkili (K-115)",
            "Endüstriyel (K-160)",
            "Yüksek Debili (K-200)",
        ],
    },
}

# K-faktörleri (NFPA 13)
K_FAKTORLERI: Dict[str, Dict[str, float]] = {
    "K-80":  {"deger": 80,  "tavsiye_basinc": 0.5},
    "K-115": {"deger": 115, "tavsiye_basinc": 0.7},
    "K-160": {"deger": 160, "tavsiye_basinc": 1.0},
    "K-200": {"deger": 200, "tavsiye_basinc": 1.2},
    "K-240": {"deger": 240, "tavsiye_basinc": 1.5},
}

# Sprinkler tipine göre maksimum tavan yüksekliği (m) — NFPA 13
YUKSEKLIK_LIMITLERI: Dict[str, float] = {
    "Standart (Sıcaklık 68°C)": 8.0,
    "Hızlı Tepkili (K-80)":     9.0,
    "Hızlı Tepkili (K-115)":    9.0,
    "Kapsama Alanlı (K-115)":   8.5,
    "Endüstriyel (K-160)":      10.0,
    "Yüksek Debili (K-200)":    12.0,
}

# Sprinkler tipi listesi (tüm tipler)
SPRINKLER_TIPLERI: List[str] = list(YUKSEKLIK_LIMITLERI.keys())


# =====================================================================
#  3) YANGIN ALGILAMA VE İHBAR (NFPA 72 / EN 54)
# =====================================================================

# Dedektör tipleri — maksimum kaplama alanı ve aralık
DEDEKTOR_TIPLERI: Dict[str, Dict[str, float]] = {
    "Nokta Tip Duman Dedektörü (Optik)":       {"max_alan": 60, "max_aralik": 7.5},
    "Nokta Tip Duman Dedektörü (İyonizasyon)": {"max_alan": 50, "max_aralik": 7.0},
    "Isı Dedektörü (Sabit 68°C)":              {"max_alan": 40, "max_aralik": 5.3},
    "Isı Dedektörü (Diferansiyel)":            {"max_alan": 50, "max_aralik": 6.0},
    "Alev Dedektörü (Kızılötesi)":             {"max_alan": 100, "max_aralik": 10.0},
    "Kombine Dedektör (Duman+Isı)":            {"max_alan": 50, "max_aralik": 6.5},
}

# Manuel ihbar butonu tipleri
BUTON_TIPLERI: List[str] = ["Cam Kırma", "Basmalı", "Acil Buton"]

# Sesli/ışıklı siren tipleri
SIREN_TIPLERI: List[str] = ["Dış Siren (115 dB)", "İç Siren (95 dB)", "Kombine (Işıklı+Sesli)"]

# Kontrol paneli mimari tipleri
PANEL_TIPLERI: List[str] = ["Adreslenebilir (Loop)", "Konvansiyonel", "Kablosuz"]

# Loop başına maksimum cihaz sayısı (EN 54)
LOOP_MAX_CIHAZ: int = 100

# Akü standby besleme süresi (saat) — EN 54
AKU_STANDBY_MIN_SAAT: float = 24.0
AKU_STANDBY_VARSAYILAN_SAAT: float = 24.0

# Her kata minimum buton ve siren sayısı
BUTON_MIN_PER_KAT: int = 2
SIREN_MIN_PER_KAT: int = 1


# =====================================================================
#  4) YANGIN BORU ÇAPI / HİDROLİK (NFPA 13)
# =====================================================================

# Sistem tipleri — sürtünme ceza faktörü (NFPA 13)
BORU_SISTEM_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Islak Borulu Sprinkler Sistemi":          {"ceza_faktoru": 1.00},
    "Kuru Borulu Sprinkler Sistemi":           {"ceza_faktoru": 1.20},
    "Baskın (Deluge) Sprinkler Sistemi":       {"ceza_faktoru": 1.00},
    "Ön Tepkili (Pre-Action) Tek Kilitlemeli": {"ceza_faktoru": 1.15},
    "Ön Tepkili (Pre-Action) Çift Kilitlemeli": {"ceza_faktoru": 1.25},
    "Köpüklü (Foam-Water) Sprinkler Sistemi":  {"ceza_faktoru": 1.15},
    "Antifrizli / Glikollu Esnek Boru Hattı":  {"ceza_faktoru": 1.30},
}

# Fittings eşdeğer uzunlukları (m) — NFPA 13
FITTINGS_ESDEGER_YANGIN: Dict[str, float] = {
    "Dirsek 90° (Standart)":     1.2,
    "Dirsek 90° (Uzun Yarıçap)": 0.8,
    "Dirsek 45°":                0.6,
    "T-Bağlantı (Geçiş)":        0.6,
    "T-Bağlantı (Dal)":          1.5,
    "Redüksiyon (Büyük→Küçük)":  0.5,
    "Redüksiyon (Küçük→Büyük)":  1.0,
    "Küresel Vana (Tam Açık)":   1.0,
    "Sürgülü Vana":              0.3,
    "Kelebek Vana":              0.4,
    "Çek Valf (Kaldırma)":       3.0,
    "Çek Valf (Küresel)":        5.0,
    "Y-tipi Filtre":             2.0,
    "Orifis Plakası":            3.0,
}

# Sistem ceza faktörü (kısayol)
SISTEM_CEZA_FAKTORU: Dict[str, float] = {
    ad: veri["ceza_faktoru"] for ad, veri in BORU_SISTEM_TIPLERI.items()
}

# Sprinkler başına düşen ortalama alan (yoğunluk hesabı için)
SPRINKLER_ORTALAMA_ALAN_M2: float = 15.0


# =====================================================================
#  5) YANGIN DAMPERİ (NFPA 80 / EN 1366-2)
# =====================================================================

DAMPER_TIPLERI: List[str] = [
    "Mekanik Kapanan (Termal)",
    "Elektrikli (Motorlu)",
    "Piroteknik (Sigortalı)",
]

# Yangın dayanım sınıfları (EI — Bütünlük + Yalıtım, dakika)
DAYANIM_SINIFLARI: List[str] = ["EI 60", "EI 90", "EI 120", "EI 180"]

# Sıcaklık aktivasyon eşikleri
SICAKLIK_SINIFLARI: List[str] = ["70°C", "120°C", "250°C", "400°C"]

# Montaj lokasyonları
MONTAJ_LOKASYONLARI: List[str] = [
    "Duvardan Geçiş",
    "Kanal Döşeme Geçişi",
    "Dikey Kanal",
]

# Standart modüler damper boyutları (mm)
DAMPER_STANDART_GENISLIK_MM: List[int] = [
    200, 250, 300, 350, 400, 450, 500, 600, 700, 800, 900, 1000,
]
DAMPER_STANDART_YUKSEKLIK_MM: List[int] = [
    150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800,
]

# Kanal imalat malzemeleri
DAMPER_KANAL_MALZEMELERI: List[str] = [
    "Galvanizli Çelik",
    "Paslanmaz Çelik",
    "Alüminyum",
]


# =====================================================================
#  6) YANGIN DOLABI SEÇİMİ (NFPA 14 / TS 9812)
# =====================================================================

DOLAP_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Standart Yangın Dolabı (Camlı)": {
        "kullanim": "İç mekan, duvar tipi",
        "hortum_uzunlugu": 30,
        "hortum_capi": "DN25",
        "nozul_tipi": "Çok Amaçlı (Spiral)",
        "yangin_sondurucu": "Kuru Kimyevi 6 kg",
    },
    "Tamburlu Yangın Dolabı": {
        "kullanim": "Açık alan, büyük hacimler",
        "hortum_uzunlugu": 50,
        "hortum_capi": "DN33",
        "nozul_tipi": "Köpük / Su",
        "yangin_sondurucu": "Köpük 10 kg",
    },
    "Mobilya Tipi Yangın Dolabı": {
        "kullanim": "Ofis, otel, dekoratif",
        "hortum_uzunlugu": 20,
        "hortum_capi": "DN20",
        "nozul_tipi": "Küçük Amaçlı",
        "yangin_sondurucu": "Kuru Kimyevi 4 kg",
    },
    "Harici Yangın Dolabı (Camlı)": {
        "kullanim": "Dış mekan, duvar tipi",
        "hortum_uzunlugu": 40,
        "hortum_capi": "DN25",
        "nozul_tipi": "Endüstriyel",
        "yangin_sondurucu": "Kuru Kimyevi 8 kg",
    },
}

# Dolap debi limitleri (NFPA 14) — l/s
DOLAP_DEBI_MIN_LS: float = 0.5
DOLAP_DEBI_MAX_LS: float = 1.5
DOLAP_DEBI_VARSAYILAN_LS: float = 1.0

# Dolap çıkış basıncı varsayılan (bar)
DOLAP_CIKIS_BASINC_BAR: float = 4.0


# =====================================================================
#  7) HİDROLİK ENTEGRE (NFPA 13/14/20)
# =====================================================================

# Tehlike sınıfları — hidrolik odaklı (kısa format)
TEHLIKE_SINIFLARI_HIDROLIK: Dict[str, Dict[str, float]] = {
    "Hafif Tehlike":        {"sprinkler_aralik_m": 4.6, "max_alan_m2": 20.9, "min_basinc_bar": 0.5},
    "Orta Tehlike Grup 1":  {"sprinkler_aralik_m": 4.6, "max_alan_m2": 18.6, "min_basinc_bar": 0.7},
    "Orta Tehlike Grup 2":  {"sprinkler_aralik_m": 4.6, "max_alan_m2": 18.6, "min_basinc_bar": 1.0},
    "Yüksek Tehlike Grup 1": {"sprinkler_aralik_m": 3.7, "max_alan_m2": 12.0, "min_basinc_bar": 1.5},
    "Yüksek Tehlike Grup 2": {"sprinkler_aralik_m": 3.7, "max_alan_m2": 9.3, "min_basinc_bar": 2.0},
}

# Sismik kompansatör eşdeğer uzunlukları (m) — DN'e göre
KOMPENSATOR_ESDEGER_DN: Dict[str, float] = {
    "DN50":  3.5,
    "DN65":  4.8,
    "DN80":  6.2,
    "DN100": 8.5,
    "DN125": 11.0,
    "DN150": 14.5,
    "DN200": 20.0,
}

# Boru birim ağırlıkları (kg/m) — sismik hesap için
BORU_BIRIM_AGIRLIK_DN: Dict[str, float] = {
    "DN50":  6.5,
    "DN65":  9.8,
    "DN80":  13.2,
    "DN100": 20.1,
    "DN125": 28.5,
    "DN150": 38.2,
    "DN200": 60.5,
}

# Sismik yük katsayısı (TBDY / NFPA 13)
SISMIK_CP: float = 0.5

# Su deposu varsayılan süre (dakika)
DEPO_SURESI_DK: float = 60.0

# Jokey pompa limitleri (NFPA 20)
JOKEY_DEBI_MAX_M3H: float = 3.5
JOKEY_BASINC_ILAVE_BAR: float = 0.7

# Sprinkler yoğunluk hesabı için varsayılan basınç
SPRINKLER_VARSAYILAN_BASINC_BAR: float = 1.0


# =====================================================================
#  8) YANGIN POMPASI SEÇİMİ (NFPA 20)
# =====================================================================

POMPA_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Yatay Santrifüj (End-suction)": {
        "avantaj": "Yaygın kullanım, uygun maliyet",
        "kapasite_araligi": (10, 2000),
        "basinc_araligi": (2, 20),
    },
    "Dikey Santrifüj (Inline)": {
        "avantaj": "Az yer kaplar, sessiz çalışır",
        "kapasite_araligi": (5, 500),
        "basinc_araligi": (2, 16),
    },
    "Dalgıç (Submersible)": {
        "avantaj": "Depo içi kullanım, sessiz",
        "kapasite_araligi": (5, 100),
        "basinc_araligi": (1, 10),
    },
    "Yatay Çok Kademeli (Split-case)": {
        "avantaj": "Büyük debiler, yüksek basınç",
        "kapasite_araligi": (50, 4000),
        "basinc_araligi": (4, 25),
    },
    "Dikey Turbin (Vertical Turbine)": {
        "avantaj": "Yeraltı veya derin çekim",
        "kapasite_araligi": (20, 800),
        "basinc_araligi": (3, 20),
    },
}

# Pompa verimleri (%) — tip bazlı
POMPA_VERIM_ARALIK: Dict[str, Tuple[float, float]] = {
    "Yatay Santrifüj (End-suction)":     (60, 85),
    "Dikey Santrifüj (Inline)":          (55, 80),
    "Dalgıç (Submersible)":              (50, 75),
    "Yatay Çok Kademeli (Split-case)":   (65, 88),
    "Dikey Turbin (Vertical Turbine)":   (55, 82),
}

# Motor mekanik verim
MOTOR_VERIM: float = 0.92

# Churn basıncı faktörü (kapalı vana, NFPA 20)
CHURN_FAKTOR: float = 1.20

# %150 performans debisinde minimum basınç faktörü (NFPA 20)
PERFORMANS_150_FAKTOR: float = 0.65

# Akışmetre test hattı çapı eşikleri (m³/h) → DN
TEST_HATTI_CAP_ESIK: Dict[str, str] = {
    "45":  "DN80 (3\")",
    "115": "DN100 (4\")",
    "225": "DN150 (6\")",
    "9999": "DN200 (8\")",
}

# Pompa sistemi tipleri (kullanıcı girişi)
POMPA_SISTEM_TIPLERI: List[str] = ["Sprinkler", "Hidrant", "Sprinkler + Hidrant"]

# Yedek pompa konfigürasyonları
YEDEK_POMPA_TIPLERI: List[str] = [
    "Evet (1 Asıl + 1 Yedek)",
    "Hayır",
]


# =====================================================================
#  9) GAZLI SÖNDÜRME (NFPA 2001 / ISO 14520)
# =====================================================================

GAZ_TIPLERI: Dict[str, Dict[str, Any]] = {
    "FM200 (HFC-227ea)": {
        "tasarim_yogunluk": 0.35,
        "min_yogunluk": 0.30,
        "max_yogunluk": 0.40,
        "gaz_katsayisi": 0.00085,
        "tup_basinci": 25,
    },
    "Inergen (IG-541)": {
        "tasarim_yogunluk": 0.40,
        "min_yogunluk": 0.35,
        "max_yogunluk": 0.50,
        "gaz_katsayisi": 0.00070,
        "tup_basinci": 200,
    },
    "Novec 1230 (FK-5-1-12)": {
        "tasarim_yogunluk": 0.35,
        "min_yogunluk": 0.28,
        "max_yogunluk": 0.40,
        "gaz_katsayisi": 0.00090,
        "tup_basinci": 25,
    },
    "CO2 (Karbondioksit)": {
        "tasarim_yogunluk": 0.50,
        "min_yogunluk": 0.45,
        "max_yogunluk": 0.60,
        "gaz_katsayisi": 0.00050,
        "tup_basinci": 60,
    },
}

NOZUL_TIPLERI: List[str] = ["Dairesel", "Lineer", "Sektörel"]

# Standart silindir (tüp) kapasitesi
TUP_STANDART_KAPASITE_KG: float = 50.0

# Varsayılan sızıntı faktörü
SIZINTI_FAKTORU_VARSAYILAN: float = 0.1


# =====================================================================
#  10) YANGIN SU DEPOSU (NFPA 22 / TS EN 12845)
# =====================================================================

# Tehlike sınıfları — depo odaklı (süre + debi ilaveleri)
DEPO_TEHLIKE_SINIFLARI: Dict[str, Dict[str, float]] = {
    "Hafif Tehlike (Light Hazard)":        {"sure_dk": 30.0, "dolap_debi_ls": 0.5, "hidrant_debi_ls": 2.5},
    "Orta Tehlike - Grup 1 (Ordinary 1)":  {"sure_dk": 60.0, "dolap_debi_ls": 1.0, "hidrant_debi_ls": 5.0},
    "Orta Tehlike - Grup 2 (Ordinary 2)":  {"sure_dk": 60.0, "dolap_debi_ls": 1.0, "hidrant_debi_ls": 5.0},
    "Yüksek Tehlike - Grup 1 (Extra 1)":   {"sure_dk": 90.0, "dolap_debi_ls": 2.0, "hidrant_debi_ls": 10.0},
    "Yüksek Tehlike - Grup 2 (Extra 2)":   {"sure_dk": 120.0, "dolap_debi_ls": 2.0, "hidrant_debi_ls": 15.0},
}

# Depo malzemeleri
DEPO_MALZEMELERI: List[str] = [
    "Modüler (Panel)",
    "Betonarme",
    "Plastik (Polietilen)",
    "Çelik",
]

# Standart modüler depo hacimleri (m³)
DEPO_STANDART_HACIM_M3: List[float] = [
    1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0, 50.0,
    75.0, 100.0, 150.0, 200.0,
]

# Depo emniyet faktörü (hava boşluğu + dip payı)
DEPO_EMNIYET_YUZDE: float = 10.0

# Varsayılan depo yüksekliği (m)
DEPO_VARSAYILAN_YUKSEKLIK_M: float = 2.5


# =====================================================================
#  11) STANDART REFERANSLARI
# =====================================================================

STANDART_REFERANSLARI: Dict[str, str] = {
    # NFPA standartları (ABD — yaygın kabul)
    "nfpa_13":  "NFPA 13:2022 — Standard for the Installation of Sprinkler Systems",
    "nfpa_14":  "NFPA 14:2019 — Standard for the Installation of Standpipe and Hose Systems",
    "nfpa_20":  "NFPA 20:2022 — Standard for the Installation of Stationary Pumps for Fire Protection",
    "nfpa_22":  "NFPA 22:2018 — Standard for Water Tanks for Private Fire Protection",
    "nfpa_24":  "NFPA 24:2019 — Standard for the Installation of Private Fire Service Mains",
    "nfpa_72":  "NFPA 72:2022 — National Fire Alarm and Signaling Code",
    "nfpa_80":  "NFPA 80:2022 — Standard for Fire Doors and Other Opening Protectives",
    "nfpa_2001": "NFPA 2001:2022 — Standard on Clean Agent Fire Extinguishing Systems",

    # Türk standartları
    "ts_9812":  "TS 9812:2018 — Yangın tesisatı genel kurallar",
    "ts_en_12845": "TS EN 12845:2020 — Otomatik sprinkler sistemleri",
    "ts_en_671": "TS EN 671-1/2/3:2012 — Yangın hortum makaraları",

    # Avrupa standartları
    "en_54":      "EN 54 Serisi:2019 — Fire detection and fire alarm systems",
    "en_1366_2":  "EN 1366-2:2015 — Fire resistance tests for service installations - Fire dampers",
    "en_12056_3": "EN 12056-3:2000 — Gravity drainage systems inside buildings",

    # Uluslararası
    "iso_14520": "ISO 14520:2015 — Gaseous media fire-extinguishing systems",
    "iso_20760": "ISO 20760:2018 — Water reuse in urban areas",

    # Mühendislik
    "tema":     "TEMA Standards — Tubular Exchanger Manufacturers Association (2019)",
    "hi_9_6_1": "HI 9.6.1:2017 — Rotodynamic Pumps for NPSH Margin",
    "asme_b31_1": "ASME B31.1:2020 — Power Piping",

    # Türkiye Yönetmelik
    "binalar_yangin": "Binaların Yangından Korunması Hakkında Yönetmelik (2021)",
    "ek_8a":   "Emlak Konut Ek-8/A — Yangın Su Deposu Özel Şartnamesi",
}


# =====================================================================
#  12) YARDIMCI FONKSİYONLAR (saf veri — motor değil)
# =====================================================================

def dn_listesi() -> List[str]:
    """Yangın modülü DN listesi."""
    return list(DN_LISTESI_YANGIN.keys())


def k_faktoru(k_str: str) -> float:
    """K-faktörü değeri (K-değeri)."""
    return K_FAKTORLERI.get(k_str, {}).get("deger", 80.0)


def k_tavsiye_basinc(k_str: str) -> float:
    """K-faktörü tavsiye basıncı (bar)."""
    return K_FAKTORLERI.get(k_str, {}).get("tavsiye_basinc", 0.5)


def tehlike_bilgi(tehlike: str) -> Dict[str, Any]:
    """Tehlike sınıfı bilgisi (sprinkler odaklı)."""
    return TEHLIKE_SINIFLARI_SPRINKLER.get(
        tehlike, TEHLIKE_SINIFLARI_SPRINKLER["Orta Tehlike - Grup 1 (Ordinary 1)"]
    )


def depo_tehlike_bilgi(tehlike: str) -> Dict[str, float]:
    """Depo tehlike sınıfı bilgisi (süre + debi)."""
    return DEPO_TEHLIKE_SINIFLARI.get(
        tehlike, DEPO_TEHLIKE_SINIFLARI["Orta Tehlike - Grup 1 (Ordinary 1)"]
    )


def hazen_c(malzeme: str) -> int:
    """Malzemeye göre Hazen-Williams C katsayısı."""
    return C_KATSAYILARI_HAZEN.get(malzeme, 120)


def damper_standart_olcu(W_mm: float, H_mm: float) -> Tuple[int, int]:
    """Verilen ölçüye en yakın standart damper ölçüsünü döndürür."""
    W_sec = min([s for s in DAMPER_STANDART_GENISLIK_MM if s >= W_mm],
                default=DAMPER_STANDART_GENISLIK_MM[-1])
    H_sec = min([s for s in DAMPER_STANDART_YUKSEKLIK_MM if s >= H_mm],
                default=DAMPER_STANDART_YUKSEKLIK_MM[-1])
    return (W_sec, H_sec)


def depo_standart_hacim(hedef_m3: float) -> float:
    """Verilen hacme en yakın standart depo hacmini döndürür."""
    for v in DEPO_STANDART_HACIM_M3:
        if v >= hedef_m3:
            return v
    return DEPO_STANDART_HACIM_M3[-1]


# =====================================================================
#  DOĞRULAMA (sadece import sırasında)
# =====================================================================

def _dogrula() -> None:
    """Katalog tutarlılık kontrolü (import sırasında çalışır)."""
    assert len(DN_LISTESI_YANGIN) >= 10, "En az 10 DN olmalı"
    assert len(C_KATSAYILARI_HAZEN) >= 5, "En az 5 malzeme C katsayısı olmalı"
    assert len(HIDRANT_TIPLERI) >= 4, "En az 4 hidrant tipi olmalı"
    assert len(TEHLIKE_SINIFLARI_SPRINKLER) >= 5, "En az 5 tehlike sınıfı olmalı"
    assert len(K_FAKTORLERI) >= 5, "En az 5 K-faktörü olmalı"
    assert len(DEDEKTOR_TIPLERI) >= 5, "En az 5 dedektör tipi olmalı"
    assert len(BORU_SISTEM_TIPLERI) >= 5, "En az 5 sistem tipi olmalı"
    assert len(FITTINGS_ESDEGER_YANGIN) >= 10, "En az 10 fitting olmalı"
    assert len(POMPA_TIPLERI) >= 4, "En az 4 pompa tipi olmalı"
    assert len(GAZ_TIPLERI) >= 4, "En az 4 gaz tipi olmalı"
    assert len(DEPO_TEHLIKE_SINIFLARI) >= 5, "En az 5 depo tehlike sınıfı olmalı"
    assert len(STANDART_REFERANSLARI) >= 15, "En az 15 standart olmalı"


if __name__ == "__main__":
    print("=" * 70)
    print("YANGIN KATALOĞU — ÖZET")
    print("=" * 70)
    print(f"DN Listesi                : {len(DN_LISTESI_YANGIN)}")
    print(f"C Katsayıları             : {len(C_KATSAYILARI_HAZEN)}")
    print(f"Hidrant Tipleri           : {len(HIDRANT_TIPLERI)}")
    print(f"Tehlike Sınıfları (Sprk)  : {len(TEHLIKE_SINIFLARI_SPRINKLER)}")
    print(f"K-Faktörleri              : {len(K_FAKTORLERI)}")
    print(f"Dedektör Tipleri          : {len(DEDEKTOR_TIPLERI)}")
    print(f"Boru Sistem Tipleri       : {len(BORU_SISTEM_TIPLERI)}")
    print(f"Fittings (Yangın)         : {len(FITTINGS_ESDEGER_YANGIN)}")
    print(f"Damper Tipleri            : {len(DAMPER_TIPLERI)}")
    print(f"Dolap Tipleri             : {len(DOLAP_TIPLERI)}")
    print(f"Tehlike Sınıfları (Hid)   : {len(TEHLIKE_SINIFLARI_HIDROLIK)}")
    print(f"Pompa Tipleri             : {len(POMPA_TIPLERI)}")
    print(f"Gaz Tipleri               : {len(GAZ_TIPLERI)}")
    print(f"Depo Tehlike Sınıfları    : {len(DEPO_TEHLIKE_SINIFLARI)}")
    print(f"Standart Referansları     : {len(STANDART_REFERANSLARI)}")
    print("=" * 70)
    _dogrula()
    print("✅ Tüm doğrulamalar geçti")