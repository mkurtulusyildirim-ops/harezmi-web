# data/references/peyzaj_katalog.py
"""
Peyzaj Hidroforu Hesap Modulu - Referans Veri Katalogu

Standartlar:
- TS EN 12484-1/2/3 (Otomatik sulama sistemleri)
- ASABE/ICC 802-2014 (Sprinkler performans)
- ICC GG127-14 (Sulama tasarim kodu)
- DIN 1988 (Hidrofor basinc ayarlari)
- FAO-56 (Evapotranspirasyon)
- Kurakcil Peyzaj Uygulamalari (2025)
"""

# ============================================================
# 1. BITKI KATSAYILARI (FAO-56 + TS EN 12484)
# ============================================================
BITKI_KATSAYILARI = {
    "cim":        {"ad": "Cim / Cayir",     "kc_min": 0.30, "kc_mid": 0.70, "kc_max": 0.85, "kok_derinligi_m": 0.15, "kritik_inf_mm_sa": 15.0},
    "cali":       {"ad": "Cali / Calilik",  "kc_min": 0.20, "kc_mid": 0.40, "kc_max": 0.55, "kok_derinligi_m": 0.45, "kritik_inf_mm_sa": 25.0},
    "yer_ortucu": {"ad": "Yer Ortucu",      "kc_min": 0.20, "kc_mid": 0.45, "kc_max": 0.60, "kok_derinligi_m": 0.25, "kritik_inf_mm_sa": 20.0},
    "agac":       {"ad": "Agac",            "kc_min": 0.30, "kc_mid": 0.60, "kc_max": 0.80, "kok_derinligi_m": 0.80, "kritik_inf_mm_sa": 20.0},
    "mevsimlik":  {"ad": "Mevsimlik Cicek", "kc_min": 0.30, "kc_mid": 0.75, "kc_max": 0.95, "kok_derinligi_m": 0.20, "kritik_inf_mm_sa": 18.0},
    "kurakci":    {"ad": "Kurakcil Bitki (Xeriscape)",  "kc_min": 0.10, "kc_mid": 0.20, "kc_max": 0.30, "kok_derinligi_m": 0.50, "kritik_inf_mm_sa": 30.0},
}

# ============================================================
# 2. ET0 TABLOSU - TURKIYE (TSMS/DMI tipik)
# ============================================================
ET0_TURKIYE = {
    "Akdeniz":       [1.0, 1.3, 2.0, 3.0, 4.2, 5.2, 5.8, 5.2, 4.0, 2.7, 1.6, 1.0],
    "Ege":           [0.8, 1.1, 1.8, 2.8, 4.0, 5.0, 5.6, 5.0, 3.8, 2.5, 1.4, 0.9],
    "Marmara":       [0.6, 0.9, 1.5, 2.4, 3.5, 4.4, 5.0, 4.5, 3.3, 2.1, 1.1, 0.7],
    "Ic_Anadolu":    [0.5, 0.8, 1.5, 2.6, 3.8, 4.8, 5.5, 5.0, 3.6, 2.2, 1.1, 0.6],
    "Karadeniz":     [0.5, 0.7, 1.2, 2.0, 2.8, 3.4, 3.8, 3.5, 2.6, 1.7, 0.9, 0.6],
    "Dogu_Anadolu":  [0.4, 0.7, 1.4, 2.4, 3.4, 4.2, 4.8, 4.4, 3.2, 2.0, 1.0, 0.5],
    "Guneydogu":     [1.0, 1.4, 2.2, 3.4, 4.6, 5.6, 6.2, 5.6, 4.3, 2.9, 1.7, 1.1],
}

PIK_AY_INDEKS = 7

# ============================================================
# 3. SPRINKLER KATALOGU (Temsili - Rain Bird/Hunter/Toro tipik)
# ============================================================
SPRINKLER_KATALOGU = {
    "Rotor-RB5004":     {"ad": "Rain Bird 5004 Rotor",       "tip": "rotor", "q_l_saat": 750, "p_calisma_bar": 3.0, "p_min_bar": 2.5, "p_max_bar": 4.5, "atis_yaricap_m": 12.5, "nozzle_mm": 3.0, "kd_katsayi": 250, "x_us": 0.5, "sektor": "tam_veya_yarim"},
    "Rotor-Hunter-PGP": {"ad": "Hunter PGP Ultra",           "tip": "rotor", "q_l_saat": 680, "p_calisma_bar": 3.0, "p_min_bar": 2.5, "p_max_bar": 4.5, "atis_yaricap_m": 11.0, "nozzle_mm": 3.0, "kd_katsayi": 227, "x_us": 0.5, "sektor": "tam_veya_yarim"},
    "Rotor-Toro-T5":    {"ad": "Toro T5 Rotor",              "tip": "rotor", "q_l_saat": 820, "p_calisma_bar": 3.5, "p_min_bar": 2.8, "p_max_bar": 4.5, "atis_yaricap_m": 13.5, "nozzle_mm": 3.5, "kd_katsayi": 250, "x_us": 0.5, "sektor": "tam_veya_yarim"},
    "Sprey-RB-1800":    {"ad": "Rain Bird 1800 Sprey",       "tip": "sprey", "q_l_saat": 320, "p_calisma_bar": 2.0, "p_min_bar": 1.5, "p_max_bar": 3.0, "atis_yaricap_m": 4.5,  "nozzle_mm": 2.0, "kd_katsayi": 160, "x_us": 0.5, "sektor": "sabit_90_180_360"},
    "Sprey-Hunter-PS":  {"ad": "Hunter PS Ultra",            "tip": "sprey", "q_l_saat": 280, "p_calisma_bar": 2.0, "p_min_bar": 1.5, "p_max_bar": 3.0, "atis_yaricap_m": 4.0,  "nozzle_mm": 1.8, "kd_katsayi": 140, "x_us": 0.5, "sektor": "sabit_90_180_360"},
    "Damla-PC-2L":      {"ad": "Damla PC Emiter 2 l/saat",   "tip": "damla", "q_l_saat": 2.0, "p_calisma_bar": 1.5, "p_min_bar": 1.0, "p_max_bar": 2.8, "atis_yaricap_m": 0.0,  "nozzle_mm": 0.0, "kd_katsayi": 2.0, "x_us": 0.0, "sektor": "nokta"},
    "Damla-PC-4L":      {"ad": "Damla PC Emiter 4 l/saat",   "tip": "damla", "q_l_saat": 4.0, "p_calisma_bar": 1.5, "p_min_bar": 1.0, "p_max_bar": 2.8, "atis_yaricap_m": 0.0,  "nozzle_mm": 0.0, "kd_katsayi": 4.0, "x_us": 0.0, "sektor": "nokta"},
    "Mikro-Yag-40L":    {"ad": "Mikro Yagmurlama 40 l/saat", "tip": "mikro", "q_l_saat": 40,  "p_calisma_bar": 2.0, "p_min_bar": 1.5, "p_max_bar": 2.8, "atis_yaricap_m": 2.5,  "nozzle_mm": 1.2, "kd_katsayi": 20, "x_us": 0.5, "sektor": "tam"},
    "Mikro-Yag-70L":    {"ad": "Mikro Yagmurlama 70 l/saat", "tip": "mikro", "q_l_saat": 70,  "p_calisma_bar": 2.0, "p_min_bar": 1.5, "p_max_bar": 2.8, "atis_yaricap_m": 3.0,  "nozzle_mm": 1.5, "kd_katsayi": 35, "x_us": 0.5, "sektor": "tam"},
}

# ============================================================
# 4. YERLESIM DUZENLERI
# ============================================================
YERLESIM_DUZENLERI = {
    "kare":       {"ad": "Kare Duzen",         "katsayi": 1.00},
    "ucgen":      {"ad": "Ucgen (Triangular)", "katsayi": 1.16},
    "dikdortgen": {"ad": "Dikdortgen",         "katsayi": 0.90},
}

# ============================================================
# 5. TOPRAK INFILTRASYON HIZLARI (mm/saat)
# ============================================================
TOPRAK_INFILTRASYON = {
    "kum":       {"ad": "Kum",        "min": 25.0, "max": 50.0},
    "kumlu_tin": {"ad": "Kumlu Tin",  "min": 15.0, "max": 25.0},
    "tin":       {"ad": "Tin",        "min": 8.0,  "max": 15.0},
    "killi_tin": {"ad": "Killi Tin",  "min": 4.0,  "max": 8.0},
    "kil":       {"ad": "Kil",        "min": 1.0,  "max": 4.0},
}

# ============================================================
# 6. STANDART LIMITLER
# ============================================================
LIMITLER = {
    "hiz_ana_hat_min": 1.0,
    "hiz_ana_hat_max": 1.5,
    "hiz_bransman_min": 1.5,
    "hiz_bransman_max": 2.0,
    "damla_max_basinc_bar": 2.8,
    "statik_ust_sinir_bar": 5.0,
    "hidrofor_on_off_fark_bar": 1.5,
    "zon_basinc_sapma_max": 0.20,
    "debi_emniyet_pay": 1.10,
    "basinc_emniyet_pay": 1.15,
    "geri_akis_cekvalf_zorunlu": True,
    "filtre_kayip_bar": 0.30,
    "egim_kritik_yuzde": 25.0,
    "egim_dusuk_yogunluk_mm_sa": 12.7,
    "kot_farki_zon_ayrim_m": 6.0,
    "damla_regulator_zorunlu": True,
    "damla_regulator_max_bar": 2.8,
    "min_kalan_basinc_bar": 0.5,
}

# ============================================================
# 7. BORU MALZEME PURUZLULUK (mm)
# ============================================================
BORU_PURUZLULUK_MM = {
    "PE100":    0.007,
    "PVC-U":    0.0015,
    "PPRC":     0.007,
    "Galvaniz": 0.15,
    "Bakir":    0.0015,
}

# Ic caplar (mm)
BORU_IC_CAPLARI_PEYZAJ = {
    "PE100": {16:13.6, 20:17.6, 25:21.8, 32:28.0, 40:35.2, 50:44.0, 63:55.4, 75:66.0, 90:79.2, 110:96.8},
    "PVC-U": {16:14.0, 20:18.0, 25:22.0, 32:28.6, 40:36.2, 50:45.2, 63:57.0, 75:68.0, 90:81.4, 110:99.4},
    "PPRC":  {20:16.0, 25:20.4, 32:26.0, 40:32.6, 50:40.8, 63:51.4, 75:61.4, 90:73.6, 110:90.0},
}

# ============================================================
# 8. FITTING ZETA DEGERLERI
# ============================================================
FITTING_ZETA = {
    "dirsek_90":          0.90,
    "dirsek_45":          0.40,
    "te_ayrilma":         1.50,
    "te_birlesme":        1.00,
    "kure_vana":          0.10,
    "kelebek_vana":       0.60,
    "cek_valf":           2.50,
    "solenoid_vana":      4.00,
    "filtre_disk":        2.50,
    "filtre_kum":         5.00,
    "su_sayaci":          7.00,
    "basinc_regulatoru":  2.00,
    "manifold_giris":     1.50,
    "manifold_cikis":     1.00,
}

# ============================================================
# 9. STANDART REFERANSLARI
# ============================================================
STANDARTLAR = {
    "ts_en_12484_1": "TS EN 12484-1 - Otomatik Sulama Sistemleri Tasarim",
    "ts_en_12484_2": "TS EN 12484-2 - Boru ve Fittings",
    "ts_en_12484_3": "TS EN 12484-3 - Kontrolcu ve Vana",
    "asabe_icc_802": "ASABE/ICC 802 - Sprinkler Performans",
    "icc_gg127":     "ICC GG127-14 - Sulama Tasarim Kodu",
    "din_1988":      "DIN 1988 - Hidrofor Basinc Ayarlari",
    "fao_56":        "FAO-56 - Evapotranspirasyon",
    "kurakcil_2025": "Kurakcil Peyzaj Uygulamalari (2025)",
}

RAPOR_BASLIK = "PEYZAJ HIDROFOR HESAP RAPORU"
RAPOR_ALTBASLIK = "TS EN 12484 / ASABE ICC 802 / DIN 1988 Uyumlu"

# ============================================================
# 10. YARDIMCI FONKSIYONLAR
# ============================================================
def sprinkler_debisi(sprinkler_kod, basinc_bar):
    """Sprinkler debisi (l/saat). q = Kd * P^x"""
    sp = SPRINKLER_KATALOGU.get(sprinkler_kod)
    if not sp:
        return 0.0
    return sp["kd_katsayi"] * (basinc_bar ** sp["x_us"])

def et0_degeri(bolge, ay=None):
    """Bolge + ay icin ET0 (mm/gun)."""
    if ay is None:
        ay = PIK_AY_INDEKS
    tablo = ET0_TURKIYE.get(bolge)
    if not tablo or not (1 <= ay <= 12):
        return 5.0
    return tablo[ay - 1]

def kc_degeri(bitki, donem="mid"):
    """Bitki + donem icin Kc."""
    b = BITKI_KATSAYILARI.get(bitki)
    if not b:
        return 0.70
    return b.get("kc_" + donem, b["kc_mid"])

def yogunluk_katsayisi(duzen):
    """Yerlesim duzenine gore katsayi."""
    d = YERLESIM_DUZENLERI.get(duzen)
    return d["katsayi"] if d else 1.0

def toprak_infiltrasyon(toprak):
    """Toprak tipine gore (min, max) infiltrasyon mm/saat."""
    t = TOPRAK_INFILTRASYON.get(toprak)
    if not t:
        return (8.0, 15.0)
    return (t["min"], t["max"])

def boru_ic_cap(malzeme, dn):
    """Ic cap (mm). Bulunamazsa DN tahmini."""
    tablo = BORU_IC_CAPLARI_PEYZAJ.get(malzeme, {})
    return tablo.get(dn, dn * 0.9)

def fitting_zeta(kod):
    """Fitting zeta degeri."""
    return FITTING_ZETA.get(kod, 0.0)
