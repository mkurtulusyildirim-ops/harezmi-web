# data/references/sihhi_katalog.py
"""
Sıhhi tesisat sistemleri katalog verileri.

9 modül için SADECE VERİ içerir:
  1) Temiz su boru çapı
  2) Sıcak su sirkülasyon
  3) Bahçe sulama hidroforu
  4) Gri su geri kazanım
  5) Yağmur iniş boruları
  6) Yağmur suyu hasadı
  7) Hidrofor (kullanma suyu)
  8) Pis su tesisatı
  9) Su deposu

Kural: Sınıf/hesap YOK. Sadece sabit veri + saf yardımcı fonksiyonlar.

Düzenleme notu (27.09.2026):
  * Bölümler modül sırasına göre yeniden düzenlendi (1, 2, 2b, 3, 3b, ...)
  * Duplike tanımlar (AYLIK_ORANLAR_HASAT, AY_GUN_SAYILARI, HASAT_DEPO_STANDART)
    temizlendi — tek tanım kaldı
  * Yardımcı fonksiyonlar dosya sonuna taşındı
  * yağmur_siddeti -> yagmur_siddeti (ASCII)
"""

from __future__ import annotations
from typing import Dict, Any, List


# =====================================================================
#  1) TEMİZ SU BORU ÇAPI
# =====================================================================
# TS EN 806 / DIN 1988 uyumlu

# Armatür debileri (L/s)
ARMATUR_DEBI_TEMIZ: Dict[str, float] = {
    "Lavabo Bataryası":        0.10,
    "WC Rezervuarı":           0.10,
    "Duş Bataryası":           0.15,
    "Küvet Bataryası":         0.20,
    "Mutfak Bataryası":        0.12,
    "Bulaşık Makinesi":        0.15,
    "Çamaşır Makinesi":        0.20,
    "Pisuar":                  0.10,
    "Bahçe Sulama":            0.15,
    "Endüstriyel Musluk":      0.30,
}

# Boru malzemesi pürüzlülük (mm)
PURUZLULUK_TEMIZ: Dict[str, float] = {
    "Çelik (S235)":        0.045,
    "Bakır":               0.0015,
    "PEX":                 0.007,
    "PP-R":                0.007,
    "Galvanizli Çelik":    0.15,
}

# Yapı tipine göre maksimum akış hızı (m/s)
HIZ_LIMITLERI_TEMIZ: Dict[str, float] = {
    "Konut":          1.5,
    "Ticari":         2.0,
    "Endüstriyel":    2.5,
}

# DN iç çapları (mm) — sıhhi tesisat
DN_LISTESI_SIHHI: Dict[str, float] = {
    "DN15": 13.6,  "DN20": 20.4,  "DN25": 27.2,  "DN32": 35.9,
    "DN40": 41.2,  "DN50": 52.5,  "DN65": 67.9,  "DN80": 80.9,
    "DN100": 102.3, "DN125": 128.0, "DN150": 154.0, "DN200": 204.0,
    "DN250": 254.0, "DN300": 304.0,
}

# Fittings eşdeğer uzunluk katsayıları (K yöntemi)
FITTINGS_K_TEMIZ: Dict[str, float] = {
    "Dirsek 90°":       0.8,
    "Dirsek 45°":       0.4,
    "T-Bağlantı":       1.2,
    "Vana":             0.4,
    "Redüksiyon":       0.5,
    "Çek Valf":         1.5,
    "Küresel Vana":     0.5,
}


# =====================================================================
#  2) SICAK SU SİRKÜLASYON
# =====================================================================
# DIN 1988-300 / DVGW W 551 uyumlu

# Boru malzemesi ısı iletkenlik (W/mK)
BORU_MALZEMELERI_SICAK: Dict[str, float] = {
    "Çelik":  45.0,
    "Bakır":  380.0,
    "PEX":    0.35,
    "PP-R":   0.22,
}

# Yalıtım malzemeleri (λ, W/mK)
YALITIM_MALZEMELERI_SICAK: Dict[str, float] = {
    "Cam Yünü":            0.040,
    "Taş Yünü":            0.042,
    "PUR Köpük":           0.025,
    "Elastomerik Köpük":   0.038,
}

# Su özellikleri
SU_CP_SICAK: float = 4.187             # kJ/kg·K
SU_RHO_SICAK: float = 985.0            # kg/m³ @ 60°C
DVGW_DELTA_T_LIMIT: float = 5.0        # K — DVGW W 551
SICAK_SU_SICAKLIK: float = 60.0        # °C
SICAK_SU_DONUS_SICAKLIK: float = 55.0  # °C

# DN iç çapları (mm) — sıcak su (küçük çaplar)
DN_LISTESI_SICAK: Dict[str, float] = {
    "DN15": 15.8, "DN20": 21.0, "DN25": 26.6, "DN32": 35.1,
    "DN40": 40.9, "DN50": 52.5, "DN65": 67.9, "DN80": 80.9,
    "DN100": 102.3,
}

# Standart yalıtım kalınlıkları (mm)
SICAK_SU_YALITIM_KALINLIKLARI: List[int] = [10, 15, 20, 25, 30, 40, 50, 60]

# Sirkülasyon debisi ΔT (K)
SICAK_SU_DELTA_T: float = 5.0

# MTCV vana direnci — varsayılan (mSS)
MTCV_VARSAYILAN_DIRENC: float = 1.2

# Yalıtımsız boru hesabı için minimum yalıtım kalınlığı
YALITIMSIZ_BORU_H_DIS: float = 10.0    # W/m²K


# =====================================================================
#  3) BAHÇE SULAMA HİDROFORU
# =====================================================================
# TS ISO 1252 / ASAE uyumlu

# Bitki tipine göre su ihtiyacı (mm/gün)
BITKI_SU_IHTIYACI: Dict[str, float] = {
    "Çim (Soğuk İklim)":    4.0,
    "Çim (Sıcak İklim)":    6.0,
    "Çalı / Süs Bitkisi":   3.0,
    "Ağaç / Fidan":         2.0,
    "Sebze / Meyve":        5.0,
    "Çiçek Tarhı":          3.5,
}

# Sulama yöntemine göre verim
SULAMA_VERIMLILIK: Dict[str, float] = {
    "Yağmurlama (Sprinkler)":  0.75,
    "Damlama Sulama":          0.90,
    "Mikro Yağmurlama":        0.85,
}

# Sprinkler kataloğu
SPRINKLER_VERITABANI: Dict[str, Dict[str, float]] = {
    "Rainbird 1800 (Küçük)":     {"debi": 0.8, "basinc": 2.0, "yaricap": 6},
    "Rainbird 3500 (Orta)":      {"debi": 1.5, "basinc": 2.5, "yaricap": 10},
    "Hunter PGP (Büyük)":        {"debi": 2.5, "basinc": 3.0, "yaricap": 15},
    "Hunter I-20 (Endüstriyel)": {"debi": 4.0, "basinc": 3.5, "yaricap": 20},
    "Küçük Alan Sprinkleri":     {"debi": 0.5, "basinc": 1.5, "yaricap": 4},
}

# Damlatıcı kataloğu
DAMLATICI_VERITABANI: Dict[str, Dict[str, float]] = {
    "2 l/h Damlatıcı": {"debi_lh": 2.0, "basinc": 1.0, "aralik": 30},
    "4 l/h Damlatıcı": {"debi_lh": 4.0, "basinc": 1.0, "aralik": 40},
    "8 l/h Damlatıcı": {"debi_lh": 8.0, "basinc": 1.5, "aralik": 50},
}

# Emniyet ve verimler
BAHCE_SULAMA_VERIM: float = 0.60
BAHCE_ESZAMAN_SPRINKLER: float = 0.85
BAHCE_ESZAMAN_DAMLATICI: float = 0.90

# Boru malzemesi pürüzlülük (mm)
PURUZLULUK_BAHCE: Dict[str, float] = {
    "PVC":              0.0015,
    "PE":               0.007,
    "Galvanizli Çelik": 0.15,
    "Bakır":            0.0015,
}

# DN iç çapları (mm) — bahçe sulama
DN_LISTESI_BAHCE: Dict[str, float] = {
    "DN20": 20.4, "DN25": 27.2, "DN32": 35.9, "DN40": 41.2,
    "DN50": 52.5, "DN65": 67.9, "DN80": 80.9, "DN100": 102.3,
}

# Pompa tipi önerisi — debi eşikleri
BAHCE_POMPA_ESIKLERI: Dict[str, Dict[str, Any]] = {
    "kucuk":       {"max_debi": 2.0,    "aciklama": "Küçük bahçe pompası (monofaze, 0.5-1 HP)"},
    "orta":        {"max_debi": 5.0,    "aciklama": "Orta ölçekli bahçe pompası (monofaze/trifaze, 1-3 HP)"},
    "buyuk":       {"max_debi": 10.0,   "aciklama": "Büyük bahçe hidroforu (trifaze, 3-7.5 HP)"},
    "endustriyel": {"max_debi": 9999.0, "aciklama": "Endüstriyel tip hidrofor (trifaze, 7.5-15 HP)"},
}

# Yerel kayıp katsayıları
BAHCE_K_DIRSEK_90: float = 0.40
BAHCE_K_VANA: float = 0.15

# Su özellikleri
BAHCE_SU_RHO: float = 1000.0   # kg/m³
BAHCE_SU_NU: float = 1e-6      # m²/s


# =====================================================================
#  4) GRİ SU GERİ KAZANIM
# =====================================================================
# EN 16941-2 / ISO 20760 uyumlu

# Yapı tipine göre kişi başı gri su üretimi (L/kişi/gün)
KISI_GRISU: Dict[str, float] = {
    "Konut (düşük)":    40.0,
    "Konut (standart)": 70.0,
    "Konut (yüksek)":   90.0,
    "Otel (misafir)":   120.0,
    "Ofis (çalışan)":   30.0,
    "Okul (öğrenci)":   10.0,
    "Alışveriş Merkezi": 15.0,
    "Endüstriyel":      50.0,
}

# Armatüre göre gri su katkısı (L/gün)
ARMATUR_GRISU: Dict[str, float] = {
    "Duş":               60.0,
    "Küvet":             80.0,
    "Lavabo":            15.0,
    "Mutfak bataryası":  25.0,
    "Çamaşır makinesi":  50.0,
    "Bulaşık makinesi":  20.0,
}

# Kullanım amacına göre filtre/dezenfeksiyon
KULLANIM_ALANLARI_GRISU: Dict[str, Dict[str, Any]] = {
    "Sulama": {"kalite": "Orta", "filtrasyon": "Kum filtre",
               "dezenfeksiyon": "UV", "v_yuk": 7.0},
    "Tuvalet rezervuarı": {"kalite": "Orta", "filtrasyon": "Kum filtre + karbon",
                           "dezenfeksiyon": "Klor / UV", "v_yuk": 6.0},
    "Çamaşır (ön yıkama)": {"kalite": "Yüksek", "filtrasyon": "Membran (UF)",
                            "dezenfeksiyon": "UV + Klor", "v_yuk": 5.0},
    "Soğutma kulesi (tamamlama)": {"kalite": "Yüksek", "filtrasyon": "Membran + Ters Osmoz",
                                   "dezenfeksiyon": "Klor + UV", "v_yuk": 4.0},
    "Yangın rezervi": {"kalite": "Orta", "filtrasyon": "Kum filtre",
                       "dezenfeksiyon": "Klor", "v_yuk": 8.0},
}

# Standart depo hacimleri (m³)
GRISU_DEPO_STANDART: List[float] = [
    0.5, 1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0, 50.0
]

# Arz-talep denge eşzaman faktörleri
GRISU_ESZAMAN_FAKTORLERI: Dict[str, float] = {
    "Tuvalet rezervuarı": 0.30,
    "Sulama":             0.60,
    "Soğutma kulesi":     0.50,
    "Çamaşır":            0.40,
    "Yangın rezervi":     0.40,
}

# Pompa parametreleri
GRISU_STATIK_YUKSEKLIK_MSS: float = 15.0
GRISU_BORU_KAYIP_MSS: float = 5.0

# Sulama talebi (L/m²/gün)
GRISU_SULAMA_TALEP_L_M2: float = 3.0

# Varsayılanlar
GRISU_VARSAYILAN_VERIM: float = 0.85
GRISU_VARSAYILAN_POMPA_VERIM: float = 0.60
GRISU_VARSAYILAN_TMP_MSS: float = 20.0

# Yıllık gün sayısı
YILLIK_GUN_SAYISI: int = 365


# =====================================================================
#  5) YAĞMUR İNİŞ BORULARI
# =====================================================================
# TS 2327 / TS EN 12056-3 uyumlu

# Yağmur şiddeti (L/s·m²)
YAGMUR_SIDDETI: Dict[str, float] = {
    "5 Yıllık (Normal)":    0.030,
    "10 Yıllık":            0.040,
    "15 Yıllık":            0.045,
    "25 Yıllık (Tavsiye)":  0.050,
    "50 Yıllık":            0.060,
    "100 Yıllık (Kritik)":  0.075,
}

# Çatı akış katsayıları
CATI_AKIS_KATSAYISI: Dict[str, float] = {
    "Düz Çatı (Membran)":       0.85,
    "Eğimli Çatı (Kiremit)":    0.95,
    "Eğimli Çatı (Metal)":      0.90,
    "Yeşil Çatı (Hafif)":       0.50,
    "Yeşil Çatı (Yoğun)":       0.35,
}

# Boru malzemesi pürüzlülük (mm)
PURUZLULUK_YAGMUR: Dict[str, float] = {
    "PVC (Plastik)":        0.0015,
    "Dökme Demir":          0.25,
    "Çelik (Galvanizli)":   0.15,
    "Bakır":                0.0015,
    "Alüminyum":            0.0015,
}

# Sistem tipine göre tasarım hızı (m/s)
SIFON_DIZAYN_HIZ: Dict[str, float] = {
    "Sifonsuz (Geleneksel)": 1.2,
    "Sifonlu":               2.5,
}

# Sistem tipine göre maksimum hız (m/s)
SIFON_MAKS_HIZ: Dict[str, float] = {
    "Sifonsuz (Geleneksel)": 1.5,
    "Sifonlu":               3.0,
}

# Sistem tipine göre tasarım hızı ve limit (tek sözlük)
SISTEM_TIPLERI_YAGMUR: Dict[str, Dict[str, float]] = {
    "Sifonsuz (Geleneksel)": {"tasarim_hiz": 1.2, "max_hiz": 1.5},
    "Sifonlu":               {"tasarim_hiz": 2.5, "max_hiz": 3.0},
}

# DN iç çapları (mm) — yağmur iniş
DN_LISTESI_YAGMUR: Dict[str, float] = {
    "DN50":  50.8,
    "DN70":  68.9,
    "DN80":  80.9,
    "DN100": 102.3,
    "DN125": 128.0,
    "DN150": 154.0,
    "DN200": 204.0,
    "DN250": 254.0,
}

# Hat başına maksimum çatı alanı (m²)
HAT_BASI_MAKS_ALAN: Dict[str, float] = {
    "Sifonsuz (Geleneksel)": 150.0,
    "Sifonlu":               250.0,
}

# Suyun kinematik viskozitesi (m²/s) — 10°C
YAGMUR_SU_NU: float = 1.31e-6

# Yağmur suyu yoğunluğu (kg/m³) — 10°C
YAGMUR_SU_RHO: float = 999.7


# =====================================================================
#  6) YAĞMUR SUYU HASADI
# =====================================================================
# DIN 1986-100 uyumlu

# Aylık yağış dağılım oranları (Türkiye ortalaması, MGM)
AYLIK_ORANLAR_HASAT: Dict[str, float] = {
    "Ocak": 0.11, "Şubat": 0.09, "Mart": 0.08, "Nisan": 0.07,
    "Mayıs": 0.06, "Haziran": 0.04, "Temmuz": 0.03, "Ağustos": 0.04,
    "Eylül": 0.06, "Ekim": 0.09, "Kasım": 0.12, "Aralık": 0.21,
}

# Ay gün sayıları (ortalama)
AY_GUN_SAYILARI: List[int] = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# Çatı katsayıları (hasat)
CATI_KATSAYISI_HASAT: Dict[str, float] = {
    "Düz Çatı (Membran)":       0.85,
    "Eğimli Çatı (Kiremit)":    0.95,
    "Yeşil Çatı (Hafif)":       0.50,
    "Yeşil Çatı (Yoğun)":       0.35,
}

# Hasat deposu standart hacimleri (m³)
HASAT_DEPO_STANDART: List[float] = [
    1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 500
]

# Yıllık yağış varsayılanları (mm/yıl) — bölgesel
YILLIK_YAGIS_VARSAYILAN: Dict[str, float] = {
    "İstanbul":  800.0,
    "Ankara":    400.0,
    "İzmir":     700.0,
    "Antalya":   1000.0,
    "Trabzon":   850.0,
    "Erzurum":   450.0,
}


# =====================================================================
#  7) HİDROFOR (KULLANMA SUYU)
# =====================================================================
# TS 1252 / DIN 1988-5 uyumlu

# Kullanım tipine göre kişi başı günlük su ihtiyacı (L/kişi/gün)
KISI_SU_IHTIYACI: Dict[str, float] = {
    "Konut":           150.0,
    "Ticari (Ofis)":   100.0,
    "Endüstriyel":     80.0,
}

# Kullanım tipine göre kişi başı (hidrofor) — aynı değerler
HIDROFOR_KISI_IHTIYACI: Dict[str, float] = {
    "Konut":             150.0,
    "Ticari (Ofis)":     100.0,
    "Endüstriyel":       80.0,
}

# Armatür debileri (L/s) — Ticari/Endüstriyel
HIDROFOR_WC_DEBI_LS: float = 0.10
HIDROFOR_DUS_DEBI_LS: float = 0.15
HIDROFOR_MUSLUK_DEBI_LS: float = 0.20

# Üretim hattı ek yük (L/gün)
HIDROFOR_HAT_EK_YUK_L: float = 500.0

# Kritik kat lans basıncı (mSS) — TS EN 806
HIDROFOR_LANS_BASINC: float = 15.0
HIDROFOR_LANS_BASINC_MSS: float = 15.0

# DIN 1988-5 membranlı tank parametreleri
HIDROFOR_SALT_SAYISI: float = 25.0
HIDROFOR_BASINC_BANDI: float = 1.5
HIDROFOR_BASINC_BANDI_BAR: float = 1.5

# Tank standart hacimleri (Litre)
TANK_STANDART_HIDROFOR: List[int] = [300, 500, 750, 1000, 1500, 2000, 3000, 5000]
HIDROFOR_TANK_STANDART_L: List[int] = [300, 500, 750, 1000, 1500, 2000, 3000, 5000]

# DN iç çapları (mm) — hidrofor
DN_LISTESI_HIDROFOR: Dict[str, float] = {
    "DN20": 20.4, "DN25": 27.2, "DN32": 35.9, "DN40": 41.2,
    "DN50": 52.5, "DN65": 67.9, "DN80": 80.9, "DN100": 102.3,
}

# Boru malzemesi pürüzlülük (mm)
HIDROFOR_BORU_PURUZLULUK: Dict[str, float] = {
    "Galvanizli Çelik (ε = 0.15 mm)": 0.15,
    "PPRC / Plastik (ε = 0.007 mm)":  0.007,
}

# Suyun kinematik viskozitesi (m²/s) — 20°C
HIDROFOR_SU_NU: float = 1e-6


# =====================================================================
#  8) PİS SU TESİSATI
# =====================================================================
# TS EN 12056-2 uyumlu

# Armatür debi yükleri (L/s)
ARMATUR_DEBI_PIS: Dict[str, float] = {
    "Lavabo":               0.3,
    "WC (6L rezervuar)":    1.0,
    "WC (3L rezervuar)":    0.5,
    "Bide":                 0.2,
    "Duş":                  0.5,
    "Küvet":                0.8,
    "Mutfak Evyesi":        0.6,
    "Çamaşır Makinesi":     0.8,
    "Bulaşık Makinesi":     0.5,
    "Pisuar":               0.1,
    "Endüstriyel Musluk":   1.0,
}

# Manning pürüzlülük katsayıları (n)
MANNING_N: Dict[str, float] = {
    "PVC":         0.009,
    "Dökme Demir": 0.013,
    "Çelik":       0.012,
    "Bakır":       0.010,
}

# Pis su DN iç çapları (mm)
DN_LISTESI_PIS: Dict[int, float] = {
    50:  50.8,
    75:  72.9,
    100: 102.3,
    125: 128.0,
    150: 154.0,
    200: 204.0,
    250: 254.0,
}

# Havalandırma tipine göre h/d üst limiti
MAX_HD_ORANI: Dict[str, float] = {
    "Havalandırmasız":  0.50,
    "Havalandırmalı":   0.70,
}

# Minimum süpürme hızı ve maksimum hız
MIN_SUPURME_HIZI: float = 0.50   # m/s
MAX_PIS_SU_HIZI: float = 3.0     # m/s

# Yerel kayıp katsayıları (K yöntemi)
PIS_K_DIRSEK: float = 0.5
PIS_K_TBAG: float = 0.5
PIS_K_REDUKSIYON: float = 0.3

# Minimum eğim (bina içi)
PIS_MIN_EGIM_YUZDE: float = 0.5

# Theta iterasyon parametreleri
PIS_THETA_MAX_ITER: int = 50
PIS_THETA_TOLERANS: float = 1e-5

# Manning 1.587 katsayısı (tam dolu akış için)
MANNING_KATSAYI: float = 1.587


# =====================================================================
#  9) SU DEPOSU
# =====================================================================

# Depo tipleri
DEPO_TIPLERI: List[str] = [
    "Ham Su Deposu",
    "Kullanım Suyu Deposu",
    "Yağmur Hasat Deposu",
    "Yangın Suyu Deposu",
]

# Depo malzemeleri
DEPO_MALZEMELERI: List[str] = [
    "Modüler (Panel)",
    "Betonarme",
    "Plastik (Polietilen)",
    "Çelik",
]

# Depolama günü aralıkları (tip bazlı öneri)
DEPO_GUN_ONERI: Dict[str, int] = {
    "Ham Su Deposu":        1,
    "Kullanım Suyu Deposu": 2,
    "Yağmur Hasat Deposu":  7,
    "Yangın Suyu Deposu":   2,
}

# Depo standart hacim önerileri (m³)
DEPO_STANDART_HACIM_M3: List[float] = [
    1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0, 50.0, 75.0, 100.0
]

# Geometri L/W oranı (standart modüler panel)
DEPO_LW_ORANI: float = 1.33

# Ağız kotları (tabandan cm) — varsayılan öneriler
DEPO_KOT_BESLEME_CM: float = 30.0
DEPO_KOT_BOSALTMA_CM: float = 10.0
DEPO_KOT_TASMA_CM: float = 235.0
DEPO_KOT_EMIS_CM: float = 50.0
DEPO_KOT_SEVIYE_CM: float = 220.0


# =====================================================================
#  YARDIMCI FONKSİYONLAR (saf veri — motor değil)
# =====================================================================
def armatur_listesi_temiz() -> List[str]:
    """Temiz su armatür listesi."""
    return list(ARMATUR_DEBI_TEMIZ.keys())


def dn_listesi_sihhi() -> List[str]:
    """Sıhhi DN listesi."""
    return list(DN_LISTESI_SIHHI.keys())


def hiz_limiti(yapi_tipi: str) -> float:
    """Yapı tipine göre hız limiti."""
    return HIZ_LIMITLERI_TEMIZ.get(yapi_tipi, 1.5)


def manning_katsayisi(malzeme: str) -> float:
    """Malzemeye göre Manning katsayısı."""
    return MANNING_N.get(malzeme, 0.009)


def yagmur_siddeti(frekans: str) -> float:
    """Yağmur şiddeti (L/s·m²)."""
    return YAGMUR_SIDDETI.get(frekans, 0.050)


def cati_akis_katsayisi(cati_tipi: str) -> float:
    """Çatı akış katsayısı."""
    return CATI_AKIS_KATSAYISI.get(cati_tipi, 0.90)