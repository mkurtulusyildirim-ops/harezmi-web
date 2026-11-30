# data/references/havuz_katalog.py
"""
Havuz sistemleri referans kataloğu.

Kapsam:
    1)  Havuz Tipleri
    2)  Havuz Şekil Formülleri
    3)  Su Kalite Limitleri
    4)  Su Değişim Oranları
    5)  Sirkülasyon Süreleri
    6)  Filtrasyon Hızları
    7)  Isı Kayıp Katsayıları
    8)  Rüzgar & Güneş Etkisi
    9)  Nem Alma Kriterleri
    10) Kimyasal Dozaj Oranları
    11) Pompa Karakteristikleri
    12) Boru Çapı Listeleri
    13) Yerel Kayıp Katsayıları
    14) Aydınlatma Kriterleri
    15) Buhar/Kondens Entegrasyonu
    16) Standart Referansları

Kaynaklar:
    * DIN 19643-1/2/3 (Alman - Havuz suyu kalitesi)
    * TS EN 13451-1/2/3 (Türk - Havuz ekipmanları)
    * VDI 2089 (Alman - Havuz teknolojisi)
    * TS EN 60598-2-18 (Aydınlatma)
    * TS EN 15288-1/2 (Yüzme havuzu tasarımı)
    * ASHRAE Handbook (Buharlaşma, HVAC)
    * WHO Guidelines (Su kalitesi)
    * FINA Facilities Rules (Yarışma havuzu)

Kural: Sadece VERİ. Hesap YOK.
"""

from __future__ import annotations

# =====================================================================
#  1. HAVUZ TİPLERİ
# =====================================================================
HAVUZ_TIPLERI: dict[str, dict] = {
    "yuzme_olimpik": {
        "ad": "Yüzme Havuzu - Olimpik",
        "uzunluk_m": 50.0,
        "genislik_m": 25.0,
        "derinlik_sig_m": 1.4,
        "derinlik_derin_m": 2.0,
        "su_hacmi_m3": 2500.0,
        "su_yuzey_alani_m2": 1250.0,
        "kullanim": "Yarışma, antrenman",
        "sirkulasyon_saat": 4.0,
        "su_sicakligi_c": 26.0,
        "standart": "FINA Facilities Rules 2023 / TS EN 13451-1",
    },
    "yuzme_yarim_olimpik": {
        "ad": "Yüzme Havuzu - Yarı Olimpik",
        "uzunluk_m": 25.0,
        "genislik_m": 12.5,
        "derinlik_sig_m": 1.2,
        "derinlik_derin_m": 1.8,
        "su_hacmi_m3": 562.5,
        "su_yuzey_alani_m2": 312.5,
        "kullanim": "Antrenman, yarı yarışma",
        "sirkulasyon_saat": 4.0,
        "su_sicakligi_c": 26.0,
        "standart": "FINA / TS EN 13451-1",
    },
    "yuzme_ozel": {
        "ad": "Yüzme Havuzu - Özel",
        "uzunluk_m": 10.0,
        "genislik_m": 5.0,
        "derinlik_sig_m": 1.2,
        "derinlik_derin_m": 1.5,
        "su_hacmi_m3": 67.5,
        "su_yuzey_alani_m2": 50.0,
        "kullanim": "Özel kullanım, villa",
        "sirkulasyon_saat": 6.0,
        "su_sicakligi_c": 28.0,
        "standart": "DIN 19643-1",
    },
    "yuzme_cocuk": {
        "ad": "Yüzme Havuzu - Çocuk",
        "uzunluk_m": 6.0,
        "genislik_m": 4.0,
        "derinlik_sig_m": 0.3,
        "derinlik_derin_m": 0.6,
        "su_hacmi_m3": 10.8,
        "su_yuzey_alani_m2": 24.0,
        "kullanim": "Çocuk havuzu",
        "sirkulasyon_saat": 1.0,
        "su_sicakligi_c": 30.0,
        "standart": "DIN 19643-1 / TS EN 15288-2",
    },
    "sus_dekoratif": {
        "ad": "Süs Havuzu - Dekoratif",
        "uzunluk_m": 5.0,
        "genislik_m": 3.0,
        "derinlik_sig_m": 0.3,
        "derinlik_derin_m": 0.5,
        "su_hacmi_m3": 6.0,
        "su_yuzey_alani_m2": 15.0,
        "kullanim": "Dekoratif, peyzaj",
        "sirkulasyon_saat": 12.0,
        "su_sicakligi_c": 20.0,
        "standart": "TS EN 13451-1",
    },
    "sus_fiskiyeli": {
        "ad": "Süs Havuzu - Fıskiyeli",
        "uzunluk_m": 4.0,
        "genislik_m": 4.0,
        "derinlik_sig_m": 0.4,
        "derinlik_derin_m": 0.6,
        "su_hacmi_m3": 8.0,
        "su_yuzey_alani_m2": 16.0,
        "kullanim": "Dekoratif, fıskiyeli",
        "sirkulasyon_saat": 8.0,
        "su_sicakligi_c": 20.0,
        "standart": "TS EN 13451-1",
    },
    "spa_jakuzi": {
        "ad": "Spa / Jakuzi",
        "uzunluk_m": 2.2,
        "genislik_m": 2.2,
        "derinlik_sig_m": 0.9,
        "derinlik_derin_m": 0.9,
        "su_hacmi_m3": 4.4,
        "su_yuzey_alani_m2": 4.84,
        "kullanim": "Dinlenme, hidromasaj",
        "sirkulasyon_saat": 0.5,
        "su_sicakligi_c": 38.0,
        "standart": "DIN 19643-2 / WHO Guidelines",
    },
    "terapotik": {
        "ad": "Terapötik Havuz",
        "uzunluk_m": 8.0,
        "genislik_m": 4.0,
        "derinlik_sig_m": 0.9,
        "derinlik_derin_m": 1.4,
        "su_hacmi_m3": 36.8,
        "su_yuzey_alani_m2": 32.0,
        "kullanim": "Fizik tedavi, rehabilitasyon",
        "sirkulasyon_saat": 2.0,
        "su_sicakligi_c": 34.0,
        "standart": "DIN 19643-1",
    },
    "buhar_odasi": {
        "ad": "Buhar Odası",
        "su_hacmi_m3": 0.0,  # Hacim mimariye göre
        "su_sicakligi_c": 45.0,
        "sirkulasyon_saat": 0.0,
        "kullanim": "Buhar banyosu",
        "standart": "DIN 19643-1",
    },
    "sauna": {
        "ad": "Sauna",
        "su_hacmi_m3": 0.0,
        "su_sicakligi_c": 90.0,
        "sirkulasyon_saat": 0.0,
        "kullanim": "Kuru sıcak banyo",
        "standart": "DIN 19643-1",
    },
}


# =====================================================================
#  2. HAVUZ ŞEKİL FORMÜLLERİ
# =====================================================================
HAVUZ_SEKILLERI: dict[str, dict] = {
    "dikdortgen": {
        "ad": "Dikdörtgen",
        "hacim_formulu": "U * G * D_ort",
        "alan_formulu": "U * G",
        "cevre_formulu": "2 * (U + G)",
        "aciklama": "En yaygın havuz şekli",
    },
    "kare": {
        "ad": "Kare",
        "hacim_formulu": "K * K * D_ort",
        "alan_formulu": "K * K",
        "cevre_formulu": "4 * K",
        "aciklama": "K = kenar uzunluğu",
    },
    "oval": {
        "ad": "Oval (Elips)",
        "hacim_formulu": "pi * (U/2) * (G/2) * D_ort",
        "alan_formulu": "pi * (U/2) * (G/2)",
        "cevre_formulu": "pi * (U + G) / 2  (yaklaşık)",
        "aciklama": "U = büyük eksen, G = küçük eksen",
    },
    "daire": {
        "ad": "Daire",
        "hacim_formulu": "pi * r^2 * D_ort",
        "alan_formulu": "pi * r^2",
        "cevre_formulu": "2 * pi * r",
        "aciklama": "r = yarıçap",
    },
    "L_sekil": {
        "ad": "L Şekil",
        "hacim_formulu": "V1 + V2  (iki dikdörtgen)",
        "alan_formulu": "A1 + A2",
        "cevre_formulu": "Karmaşık - kullanıcı tanımlar",
        "aciklama": "İki dikdörtgenin birleşimi",
    },
    "serbest_form": {
        "ad": "Serbest Form",
        "hacim_formulu": "Kullanıcı tanımlar",
        "alan_formulu": "Kullanıcı tanımlar",
        "cevre_formulu": "Kullanıcı tanımlar",
        "aciklama": "Karmaşık şekiller için manuel giriş",
    },
}


# =====================================================================
#  3. SU KALİTE LİMİTLERİ (DIN 19643-1)
# =====================================================================
SU_KALITE_LIMITLERI: dict[str, dict] = {
    "ph": {
        "min": 6.5, "max": 7.6, "ideal": 7.2,
        "birim": "-", "standart": "DIN 19643-1",
        "aciklama": "Asidite/bazlık dengesi",
    },
    "serbest_klor_mg_l": {
        "min": 0.3, "max": 1.2, "ideal": 0.7,
        "birim": "mg/L", "standart": "DIN 19643-1",
        "aciklama": "Dezenfeksiyon için serbest klor",
    },
    "bagli_klor_mg_l": {
        "max": 0.2,
        "birim": "mg/L", "standart": "DIN 19643-1",
        "aciklama": "Kloramin (istenmeyen)",
    },
    "toplam_klor_mg_l": {
        "max": 1.4,
        "birim": "mg/L", "standart": "DIN 19643-1",
    },
    "bulaniklik_ntu": {
        "max": 0.5,
        "birim": "NTU", "standart": "DIN 19643-1",
        "aciklama": "Bulanıklık",
    },
    "koliform_cfu_100ml": {
        "max": 0,
        "birim": "CFU/100mL", "standart": "WHO Guidelines",
    },
    "e_coli_cfu_100ml": {
        "max": 0,
        "birim": "CFU/100mL", "standart": "WHO Guidelines",
    },
    "pseudomonas_cfu_100ml": {
        "max": 0,
        "birim": "CFU/100mL", "standart": "WHO Guidelines",
    },
    "legionella_cfu_100ml": {
        "max": 0,
        "birim": "CFU/100mL", "standart": "WHO Guidelines",
    },
    "toplam_sertlik_fh": {
        "min": 7, "max": 20, "ideal": 12,
        "birim": "°fH", "standart": "DIN 19643-1",
    },
    "kalsiyum_sertlik_mmol_l": {
        "min": 1.0, "max": 2.0,
        "birim": "mmol/L", "standart": "DIN 19643-1",
    },
    "sulfat_mg_l": {
        "max": 240,
        "birim": "mg/L", "standart": "DIN 19643-1",
    },
    "klorur_mg_l": {
        "max": 250,
        "birim": "mg/L", "standart": "DIN 19643-1",
    },
    "nitrat_mg_l": {
        "max": 20,
        "birim": "mg/L", "standart": "DIN 19643-1",
    },
    "tds_mg_l": {
        "max": 1000,
        "birim": "mg/L", "standart": "DIN 19643-1",
        "aciklama": "Toplam çözünmüş katı",
    },
}


# =====================================================================
#  4. SU DEĞİŞİM ORANLARI (DIN 19643-1)
# =====================================================================
SU_DEGISIM_ORANLARI: dict[str, dict] = {
    "yuzme_kamuya_acik": {
        "ad": "Yüzme Havuzu - Kamuya Açık",
        "kisi_basi_l_saat": 30.0,
        "gunluk_yuzde": 10.0,
        "standart": "DIN 19643-1",
    },
    "yuzme_otel": {
        "ad": "Yüzme Havuzu - Otel",
        "kisi_basi_l_saat": 30.0,
        "gunluk_yuzde": 5.0,
        "standart": "DIN 19643-1",
    },
    "yuzme_ozel": {
        "ad": "Yüzme Havuzu - Özel",
        "gunluk_yuzde": 3.0,
        "standart": "DIN 19643-1",
    },
    "cocuk_havuzu": {
        "ad": "Çocuk Havuzu",
        "kisi_basi_l_saat": 20.0,
        "gunluk_yuzde": 15.0,
        "standart": "DIN 19643-1",
    },
    "spa_jakuzi": {
        "ad": "Spa / Jakuzi",
        "kisi_basi_l_saat": 100.0,
        "gunluk_yuzde": 50.0,
        "standart": "DIN 19643-2",
    },
    "terapotik": {
        "ad": "Terapötik Havuz",
        "kisi_basi_l_saat": 40.0,
        "gunluk_yuzde": 10.0,
        "standart": "DIN 19643-1",
    },
    "sus_havuzu": {
        "ad": "Süs Havuzu",
        "gunluk_yuzde": 2.0,
        "standart": "TS EN 13451-1",
    },
}


# =====================================================================
#  5. SİRKÜLASYON SÜRELERİ (DIN 19643-1)
# =====================================================================
SIRKULASYON_SURELERI: dict[str, dict] = {
    "yuzme_kamuya_acik": {
        "ad": "Yüzme Havuzu - Kamuya Açık",
        "saat": 4.0,
        "standart": "DIN 19643-1",
    },
    "yuzme_ozel": {
        "ad": "Yüzme Havuzu - Özel",
        "saat": 6.0,
        "standart": "DIN 19643-1",
    },
    "cocuk_havuzu": {
        "ad": "Çocuk Havuzu",
        "saat": 1.0,
        "standart": "DIN 19643-1",
    },
    "spa_jakuzi": {
        "ad": "Spa / Jakuzi",
        "saat": 0.5,
        "standart": "DIN 19643-2",
    },
    "terapotik": {
        "ad": "Terapötik Havuz",
        "saat": 2.0,
        "standart": "DIN 19643-1",
    },
    "sus_havuzu": {
        "ad": "Süs Havuzu",
        "saat": 12.0,
        "standart": "TS EN 13451-1",
    },
    "yarisma_havuzu": {
        "ad": "Yarışma Havuzu",
        "saat": 4.0,
        "standart": "FINA",
    },
}


# =====================================================================
#  6. FİLTRASYON HIZLARI (DIN 19643-2)
# =====================================================================
FILTRASYON_HIZLARI: dict[str, dict] = {
    "kum_filtresi": {
        "ad": "Kum Filtresi",
        "min_m_h": 20.0, "max_m_h": 30.0,
        "tipik_m_h": 25.0,
        "tanecik_mm": "0.4 - 0.8",
        "standart": "DIN 19643-2",
    },
    "kuvars_filtresi": {
        "ad": "Kuvars Filtresi",
        "min_m_h": 20.0, "max_m_h": 30.0,
        "tipik_m_h": 25.0,
        "tanecik_mm": "0.6 - 1.2",
        "standart": "DIN 19643-2",
    },
    "kartus_filtre": {
        "ad": "Kartuş Filtre",
        "min_m_h": 5.0, "max_m_h": 10.0,
        "tipik_m_h": 8.0,
        "tanecik_um": "10 - 25",
        "standart": "DIN 19643-2",
    },
    "de_filtre": {
        "ad": "DE (Diatomaceous Earth) Filtre",
        "min_m_h": 2.0, "max_m_h": 5.0,
        "tipik_m_h": 3.5,
        "tanecik_um": "1 - 5",
        "standart": "DIN 19643-2",
    },
    "cam_filtre": {
        "ad": "Cam Filtre",
        "min_m_h": 15.0, "max_m_h": 25.0,
        "tipik_m_h": 20.0,
        "standart": "TS EN 13451-2",
    },
}


# =====================================================================
#  7. ISI KAYIP KATSAYILARI (VDI 2089)
# =====================================================================
ISI_KAYIP_KATSAYILARI: dict[str, dict] = {
    "buharlasma": {
        "ad": "Buharlaşma Kaybı",
        "kapali_havuz_w_m2_k": 15.0,
        "acik_havuz_w_m2_k": 40.0,
        "ortu_ile_w_m2_k": 5.0,
        "standart": "VDI 2089 / ASHRAE",
    },
    "iletim_duvar": {
        "ad": "İletim - Duvar",
        "tipik_u_w_m2_k": 0.5,
        "min_u_w_m2_k": 0.3,
        "max_u_w_m2_k": 1.0,
        "standart": "VDI 2089",
    },
    "iletim_taban": {
        "ad": "İletim - Taban",
        "tipik_u_w_m2_k": 0.3,
        "min_u_w_m2_k": 0.2,
        "max_u_w_m2_k": 0.6,
        "standart": "VDI 2089",
    },
    "konveksiyon_ic": {
        "ad": "Konveksiyon - İç Mekan",
        "h_w_m2_k": 3.0,
        "standart": "VDI 2089",
    },
    "konveksiyon_dis": {
        "ad": "Konveksiyon - Dış Mekan",
        "h_w_m2_k": 10.0,
        "standart": "VDI 2089",
    },
    "radyasyon": {
        "ad": "Radyasyon Kaybı",
        "emisivite": 0.95,
        "standart": "VDI 2089 / ASHRAE",
    },
    "tasarim_isi_kaybi": {
        "ad": "Toplam Tasarım Isı Kaybı",
        "kapali_havuz_w_m2": 100.0,
        "acik_havuz_w_m2": 250.0,
        "ortulu_w_m2": 50.0,
        "standart": "VDI 2089",
    },
}


# =====================================================================
#  8. RÜZGAR & GÜNEŞ ETKİSİ (VDI 2089 + ASHRAE)
# =====================================================================
RUZGAR_GUNES_ETKISI: dict[str, dict] = {
    "ruzgar_hizi_kategorileri": {
        "ad": "Rüzgar Hızı Kategorileri",
        "sakin_ms": 0.0,
        "hafif_ms": 2.0,
        "orta_ms": 5.0,
        "kuvvetli_ms": 10.0,
        "firtina_ms": 20.0,
        "standart": "VDI 2089",
    },
    "ruzgar_kayip_katsayisi": {
        "ad": "Rüzgar Kayıp Katsayısı",
        "0_2_ms": 1.0,
        "2_5_ms": 1.2,
        "5_10_ms": 1.5,
        "10_20_ms": 2.0,
        ">20_ms": 2.5,
        "standart": "VDI 2089",
    },
    "gunes_kazanc_katsayisi": {
        "ad": "Güneş Kazanç Katsayısı",
        "kuzey_w_m2": 50.0,
        "guney_w_m2": 250.0,
        "dogu_bati_w_m2": 150.0,
        "standart": "ASHRAE",
    },
    "ortam_sicakliklari": {
        "ad": "Tasarım Ortam Sıcaklıkları",
        "yaz_dis_c": 35.0,
        "yaz_ic_c": 26.0,
        "kis_dis_c": -5.0,
        "kis_ic_c": 24.0,
        "standart": "TS 825 / VDI 2089",
    },
    "bagil_nem": {
        "ad": "Bağıl Nem",
        "yaz_dis_yuzde": 60.0,
        "yaz_ic_yuzde": 55.0,
        "kis_dis_yuzde": 80.0,
        "kis_ic_yuzde": 50.0,
        "standart": "VDI 2089",
    },
}


# =====================================================================
#  9. NEM ALMA KRİTERLERİ (VDI 2089)
# =====================================================================
NEM_ALMA_KRITERLERI: dict[str, dict] = {
    "kapali_havuz_nem": {
        "ad": "Kapalı Havuz Bağıl Nem",
        "min_yuzde": 40.0,
        "max_yuzde": 65.0,
        "ideal_yuzde": 55.0,
        "standart": "VDI 2089",
    },
    "kapali_havuz_sicaklik": {
        "ad": "Kapalı Havuz Hava Sıcaklığı",
        "su_uzeri_c": 2.0,  # Su sıcaklığının 2°C üzerinde
        "standart": "VDI 2089",
    },
    "buharlasma_kutlesi": {
        "ad": "Buharlaşma Kütlesi (kg/h)",
        "kapali_havuz_katsayi": 0.0025,  # kg/(m²·h·kPa)
        "acik_havuz_katsayi": 0.005,
        "standart": "VDI 2089",
    },
    "nem_alma_kapasitesi": {
        "ad": "Nem Alma Kapasitesi",
        "tipik_w_m2": 30.0,
        "min_w_m2": 20.0,
        "max_w_m2": 50.0,
        "standart": "VDI 2089",
    },
    "havalandirma_debi": {
        "ad": "Havalandırma Debisi",
        "kapali_havuz_m3_h_m2": 3.0,
        "min_m3_h_m2": 2.0,
        "max_m3_h_m2": 5.0,
        "standart": "VDI 2089 / DIN 19643",
    },
}


# =====================================================================
#  10. KİMYASAL DOZAJ ORANLARI (DIN 19643-3)
# =====================================================================
KIMYASAL_DOZAJ_ORANLARI: dict[str, dict] = {
    "klor_sivi": {
        "ad": "Sıvı Klor (NaOCl %12)",
        "doz_mg_l": 1.0,
        "yogunluk_kg_l": 1.2,
        "aktif_yuzde": 12.0,
        "standart": "DIN 19643-3",
    },
    "klor_gaz": {
        "ad": "Klor Gazı (Cl2)",
        "doz_mg_l": 1.0,
        "yogunluk_kg_m3": 3.2,
        "aktif_yuzde": 100.0,
        "standart": "DIN 19643-3",
    },
    "klor_tablet": {
        "ad": "Klor Tablet (TCCA)",
        "doz_mg_l": 1.0,
        "aktif_yuzde": 90.0,
        "standart": "DIN 19643-3",
    },
    "ph_dusurucu": {
        "ad": "pH Düşürücü (HCl / NaHSO4)",
        "doz_mg_l": 0.5,
        "standart": "DIN 19643-3",
    },
    "ph_yukseltici": {
        "ad": "pH Yükseltici (Na2CO3)",
        "doz_mg_l": 0.3,
        "standart": "DIN 19643-3",
    },
    "algen_olusturucu": {
        "ad": "Yosun Önleyici (Algen)",
        "doz_mg_l": 0.05,
        "standart": "DIN 19643-3",
    },
    "flokulant": {
        "ad": "Flokülant (Al2(SO4)3)",
        "doz_mg_l": 0.1,
        "standart": "DIN 19643-3",
    },
    "ozon": {
        "ad": "Ozon (O3)",
        "doz_mg_l": 0.5,
        "standart": "DIN 19643-3",
    },
    "uv_doz": {
        "ad": "UV Dezenfeksiyon",
        "doz_mj_cm2": 40.0,
        "standart": "DIN 19643-3",
    },
    "hidrojen_peroksit": {
        "ad": "Hidrojen Peroksit (H2O2)",
        "doz_mg_l": 20.0,
        "standart": "DIN 19643-3",
    },
}


# =====================================================================
#  11. POMPA KARAKTERİSTİKLERİ (TS EN 13451-3)
# =====================================================================
POMPA_KARAKTERISTIKLERI: dict[str, dict] = {
    "sirkulasyon_pompasi": {
        "ad": "Sirkülasyon Pompası",
        "debi_aralik_m3_h": (10.0, 500.0),
        "basinc_aralik_bar": (0.5, 2.5),
        "verim_min_yuzde": 65.0,
        "verim_tipik_yuzde": 75.0,
        "standart": "TS EN 13451-3",
    },
    "ters_yikama_pompasi": {
        "ad": "Ters Yıkama Pompası",
        "debi_katsayisi": 1.5,  # Sirkülasyon debisinin 1.5 katı
        "basinc_bar": 1.5,
        "standart": "TS EN 13451-3",
    },
    "dozaj_pompasi": {
        "ad": "Dozaj Pompası",
        "debi_aralik_l_h": (0.5, 20.0),
        "basinc_aralik_bar": (2.0, 10.0),
        "standart": "TS EN 13451-3",
    },
    "isitma_pompasi": {
        "ad": "Isıtma Devresi Pompası",
        "debi_aralik_m3_h": (5.0, 200.0),
        "basinc_aralik_bar": (0.5, 2.0),
        "standart": "TS EN 13451-3",
    },
    "npsh_kriteri": {
        "ad": "NPSH (Net Positive Suction Head)",
        "min_npsh_m": 2.0,
        "tipik_npsh_m": 3.5,
        "standart": "HI 9.6.1",
    },
}


# =====================================================================
#  12. BORU ÇAPI LİSTELERİ (TS EN 13451-3)
# =====================================================================
BORU_CAPLARI: dict[str, dict] = {
    "emme_hatti_dn": {
        "ad": "Emme Hattı Çapları",
        "caplar_mm": [50, 63, 75, 90, 110, 125, 160, 200, 250, 315],
        "maks_hiz_ms": 1.0,
        "standart": "TS EN 13451-3",
    },
    "basma_hatti_dn": {
        "ad": "Basma Hattı Çapları",
        "caplar_mm": [40, 50, 63, 75, 90, 110, 125, 160, 200, 250],
        "maks_hiz_ms": 2.0,
        "standart": "TS EN 13451-3",
    },
    "donus_hatti_dn": {
        "ad": "Dönüş Hattı Çapları",
        "caplar_mm": [32, 40, 50, 63, 75, 90, 110],
        "maks_hiz_ms": 1.5,
        "standart": "TS EN 13451-3",
    },
    "tasma_kanali_dn": {
        "ad": "Taşma Kanalı",
        "caplar_mm": [100, 125, 160, 200, 250],
        "maks_hiz_ms": 0.5,
        "standart": "TS EN 13451-1",
    },
    "malzeme_tipleri": {
        "ad": "Boru Malzemeleri",
        "secenekler": ["PVC-U", "PVC-C", "PE100", "PP", "Paslanmaz Çelik"],
        "standart": "TS EN 13451-3",
    },
}


# =====================================================================
#  13. YEREL KAYIP KATSAYILARI
# =====================================================================
YEREL_KAYIP_KATSAYILARI: dict[str, float] = {
    "90_dirsek": 0.9,
    "45_dirsek": 0.4,
    "30_dirsek": 0.2,
    "tee_akis_ayni_yon": 0.3,
    "tee_akis_zit_yon": 1.5,
    "tee_yan_dal": 1.0,
    "ani_genisleme": 0.5,
    "ani_daralma": 0.5,
    "kademeli_genisleme": 0.2,
    "kademeli_daralma": 0.2,
    "vana_kure": 0.05,
    "vana_kelebek": 0.3,
    "vana_geri": 2.0,
    "vana_surme": 0.2,
    "filtre_temiz": 1.0,
    "filtre_kirli": 3.0,
    "su_sayaci": 3.0,
    "giris_cikis": 0.5,
    "havuz_giris": 0.5,
    "havuz_cikis": 1.0,
    "skimmer": 0.5,
    "izgara": 0.3,
}


# =====================================================================
#  14. AYDINLATMA KRİTERLERİ (TS EN 60598-2-18)
# =====================================================================
AYDINLATMA_KRITERLERI: dict[str, dict] = {
    "yuzme_yarisma": {
        "ad": "Yüzme Havuzu - Yarışma",
        "lux": 600.0,
        "ip": "IP68",
        "renk_sicakligi_k": 5000,
        "cri": 90,
        "standart": "TS EN 12193",
    },
    "yuzme_eglence": {
        "ad": "Yüzme Havuzu - Eğlence",
        "lux": 300.0,
        "ip": "IP68",
        "renk_sicakligi_k": 4000,
        "cri": 80,
        "standart": "TS EN 12193",
    },
    "yuzme_ozel": {
        "ad": "Yüzme Havuzu - Özel",
        "lux": 200.0,
        "ip": "IP68",
        "renk_sicakligi_k": 3000,
        "cri": 80,
        "standart": "TS EN 60598-2-18",
    },
    "sus_havuzu": {
        "ad": "Süs Havuzu",
        "lux": 200.0,
        "ip": "IP68",
        "renk_sicakligi_k": 3000,
        "cri": 80,
        "standart": "TS EN 60598-2-18",
    },
    "spa_jakuzi": {
        "ad": "Spa / Jakuzi",
        "lux": 150.0,
        "ip": "IP68",
        "renk_sicakligi_k": 2700,
        "cri": 80,
        "standart": "TS EN 60598-2-18",
    },
    "havuz_kenari": {
        "ad": "Havuz Kenarı Aydınlatma",
        "lux": 100.0,
        "ip": "IP65",
        "standart": "TS EN 12193",
    },
    "acil_aydinlatma": {
        "ad": "Acil Aydınlatma",
        "lux": 5.0,
        "sure_dk": 60,
        "ip": "IP65",
        "standart": "TS EN 1838",
    },
}


# =====================================================================
#  15. BUHAR/KONDENS ENTEGRASYONU
# =====================================================================
BUHAR_KONDENS_ENTEGRASYONU: dict[str, dict] = {
    "isitma_yontemi": {
        "ad": "Havuz Isıtma Yöntemleri",
        "secenekler": [
            "Isı Pompası",
            "Doğalgaz Kazanı (Eşanjör)",
            "Buhar Eşanjörü",
            "Güneş Enerjisi",
            "Elektrikli Isıtıcı",
        ],
        "standart": "TS EN 13451-3",
    },
    "buhar_esanjoru": {
        "ad": "Buhar Eşanjörü",
        "buhar_basinc_bar": (1.0, 6.0),
        "su_cikis_sicaklik_c": 40.0,
        "verim_yuzde": 95.0,
        "standart": "TEMA",
    },
    "kondens_hatti": {
        "ad": "Kondens Hattı",
        "kondens_sicaklik_c": 90.0,
        "boru_malzeme": "Paslanmaz Çelik",
        "standart": "ASME B31.1",
    },
    "isi_degistirici_u": {
        "ad": "Isı Değiştirici U Değerleri",
        "plakali_w_m2k": (3000, 6000),
        "borulu_w_m2k": (500, 1500),
        "standart": "TEMA",
    },
    "sicaklik_kontrol": {
        "ad": "Sıcaklık Kontrol",
        "termostat_aralik_c": 0.5,
        "guvenlik_termostat_c": 45.0,
        "standart": "TS EN 13451-3",
    },
}


# =====================================================================
#  16. STANDART REFERANSLARI
# =====================================================================
STANDART_REFERANSLARI: dict[str, str] = {
    "din_19643_1": "DIN 19643-1:2012-11 — Aufbereitung von Schwimm- und Badebeckenwasser",
    "din_19643_2": "DIN 19643-2:2012-11 — Verfahrenskombinationen",
    "din_19643_3": "DIN 19643-3:2012-11 — Anforderungen an Verfahrenskombinationen",
    "din_19643_4": "DIN 19643-4:2012-11 — Besondere Verfahren",
    "ts_en_13451_1": "TS EN 13451-1:2019 — Swimming pool equipment - Part 1: General safety",
    "ts_en_13451_2": "TS EN 13451-2:2015 — Ladders, steps, handrails",
    "ts_en_13451_3": "TS EN 13451-3:2022 — Water/air inlet and outlet fittings",
    "ts_en_15288_1": "TS EN 15288-1:2018 — Safety requirements for design",
    "ts_en_15288_2": "TS EN 15288-2:2018 — Safety requirements for operation",
    "ts_en_60598_2_18": "TS EN 60598-2-18:2016 — Luminaires for swimming pools",
    "ts_en_12193": "TS EN 12193:2018 — Sports lighting",
    "vdi_2089": "VDI 2089:2006 — Technische Gebäudeausrüstung von Schwimmbädern",
    "ashrae_handbook": "ASHRAE Handbook — HVAC Applications (Sports facilities)",
    "who_guidelines": "WHO Guidelines for Safe Recreational Water Environments (2006)",
    "fina_rules": "FINA Facilities Rules 2023",
    "ts_825": "TS 825:2013 — Binalarda Isı Yalıtım Kuralları",
    "ts_en_1838": "TS EN 1838:2013 — Emergency lighting",
    "tema": "TEMA Standards — Tubular Exchanger Manufacturers Association",
    "asme_b31_1": "ASME B31.1 — Power Piping",
    "hi_9_6_1": "HI 9.6.1 — Rotodynamic Pumps for NPSH Margin",
}


# =====================================================================
#  DOĞRULAMA (sadece import sırasında)
# =====================================================================
def _dogrula() -> None:
    """Katalog tutarlılık kontrolü (import sırasında çalışır)."""
    assert len(HAVUZ_TIPLERI) >= 10, "En az 10 havuz tipi olmalı"
    assert len(SU_KALITE_LIMITLERI) >= 10, "En az 10 su kalite limiti olmalı"
    assert len(FILTRASYON_HIZLARI) >= 4, "En az 4 filtre tipi olmalı"
    assert len(KIMYASAL_DOZAJ_ORANLARI) >= 8, "En az 8 kimyasal olmalı"
    assert len(STANDART_REFERANSLARI) >= 15, "En az 15 standart olmalı"


if __name__ == "__main__":
    # Katalog test
    print("=" * 70)
    print("HAVUZ KATALOĞU — ÖZET")
    print("=" * 70)
    print(f"Havuz Tipleri            : {len(HAVUZ_TIPLERI)}")
    print(f"Havuz Şekilleri          : {len(HAVUZ_SEKILLERI)}")
    print(f"Su Kalite Limitleri      : {len(SU_KALITE_LIMITLERI)}")
    print(f"Su Değişim Oranları      : {len(SU_DEGISIM_ORANLARI)}")
    print(f"Sirkülasyon Süreleri     : {len(SIRKULASYON_SURELERI)}")
    print(f"Filtrasyon Hızları       : {len(FILTRASYON_HIZLARI)}")
    print(f"Isı Kayıp Katsayıları    : {len(ISI_KAYIP_KATSAYILARI)}")
    print(f"Rüzgar & Güneş           : {len(RUZGAR_GUNES_ETKISI)}")
    print(f"Nem Alma Kriterleri      : {len(NEM_ALMA_KRITERLERI)}")
    print(f"Kimyasal Dozaj           : {len(KIMYASAL_DOZAJ_ORANLARI)}")
    print(f"Pompa Karakteristikleri  : {len(POMPA_KARAKTERISTIKLERI)}")
    print(f"Boru Çapı Listeleri      : {len(BORU_CAPLARI)}")
    print(f"Yerel Kayıp Katsayıları  : {len(YEREL_KAYIP_KATSAYILARI)}")
    print(f"Aydınlatma Kriterleri    : {len(AYDINLATMA_KRITERLERI)}")
    print(f"Buhar/Kondens            : {len(BUHAR_KONDENS_ENTEGRASYONU)}")
    print(f"Standart Referansları    : {len(STANDART_REFERANSLARI)}")
    print("=" * 70)
    _dogrula()
    print("✅ Tüm doğrulamalar geçti")