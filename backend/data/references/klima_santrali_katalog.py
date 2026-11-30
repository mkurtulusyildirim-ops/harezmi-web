# data/references/klima_santrali_katalog.py
"""
Klima Santrali (AHU) referans kataloğu.

İçerik:
  * HU CRE_TIPLERI           — Her hücre tipi için varsayılan özellikler
  * CEVRIM_HU CRE_HARITALARI — 9 çevrim tipi için önerilen hücre dizileri
  * FILTRE_SINIFLARI         — G1..F9 (EN 779 / ISO 16890)
  * FAN_TIPLERI              — Plug / radyal / aksiyal
  * NEMLENDIRICI_TIPLERI     — Sulu / buharlı / ultrasonic
  * ISITICI_TIPLERI          — Sulu / elektrikli / buharlı
  * SOGUTUCU_TIPLERI         — DX / chilled water
  * ISI_GERI_KAZANIM_TIPLERI — Plakalı / döner / ısı borusu
  * SUSTURUCU_TIPLERI        — Uzunluk bazlı
  * BASINC_KAYBI_DEGERLERI   — Hücre tipine göre tipik basınç kaybı (Pa)

Kaynak:
  * Systemair, Daikin, Vortice katalogları
  * ASHRAE Handbook 2020 (HVAC Systems and Equipment)
  * EN 13053 (AHU performans)
  * EN 779 / ISO 16890 (filtre sınıfları)

Bu dosya veri tutar, hesap YAPMAZ.
Hesaplar: core/engines/klima_santrali_motoru.py
"""

from typing import Dict, List, Any


# =====================================================================
#  FİLTRE SINIFLARI (EN 779 / ISO 16890)
# =====================================================================
# basinc_kaybi_pa: temiz filtre başlangıç kaybı
# basinc_kaybi_kirli_pa: kirli filtre son kaybı (fan seçiminde kullanılır)
# verim: % olarak (0-100)
FILTRE_SINIFLARI: Dict[str, Dict[str, Any]] = {
    "G3":  {"basinc_kaybi_pa": 50,  "basinc_kaybi_kirli_pa": 150, "verim": 30,  "grup": "Kaba"},
    "G4":  {"basinc_kaybi_pa": 60,  "basinc_kaybi_kirli_pa": 180, "verim": 40,  "grup": "Kaba"},
    "M5":  {"basinc_kaybi_pa": 80,  "basinc_kaybi_kirli_pa": 250, "verim": 60,  "grup": "Orta"},
    "M6":  {"basinc_kaybi_pa": 100, "basinc_kaybi_kirli_pa": 300, "verim": 70,  "grup": "Orta"},
    "F7":  {"basinc_kaybi_pa": 120, "basinc_kaybi_kirli_pa": 400, "verim": 85,  "grup": "İnce"},
    "F8":  {"basinc_kaybi_pa": 150, "basinc_kaybi_kirli_pa": 450, "verim": 90,  "grup": "İnce"},
    "F9":  {"basinc_kaybi_pa": 180, "basinc_kaybi_kirli_pa": 500, "verim": 95,  "grup": "İnce"},
    "H10": {"basinc_kaybi_pa": 220, "basinc_kaybi_kirli_pa": 600, "verim": 98,  "grup": "HEPA"},
    "H11": {"basinc_kaybi_pa": 250, "basinc_kaybi_kirli_pa": 650, "verim": 99,  "grup": "HEPA"},
    "H12": {"basinc_kaybi_pa": 280, "basinc_kaybi_kirli_pa": 700, "verim": 99.5, "grup": "HEPA"},
}


# =====================================================================
#  FAN TİPLERİ
# =====================================================================
# verim: toplam verim (motor + fan), 0-1 arası
# tip_basinc_egrisi: hangi ESP aralığında verimli
FAN_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Plug Fan": {
        "verim": 0.72,
        "ses_db": 75,
        "min_esp_pa": 200,
        "max_esp_pa": 1500,
        "aciklama": "Yüksek verim, orta-yüksek ESP",
    },
    "Radyal Fan": {
        "verim": 0.65,
        "ses_db": 80,
        "min_esp_pa": 300,
        "max_esp_pa": 2500,
        "aciklama": "Yüksek ESP, yüksek ses",
    },
    "Aksiyal Fan": {
        "verim": 0.55,
        "ses_db": 70,
        "min_esp_pa": 50,
        "max_esp_pa": 400,
        "aciklama": "Düşük ESP, düşük ses",
    },
    "Santrifüj Fan": {
        "verim": 0.68,
        "ses_db": 78,
        "min_esp_pa": 400,
        "max_esp_pa": 3000,
        "aciklama": "Endüstriyel, yüksek ESP",
    },
}


# =====================================================================
#  NEMLENDİRİCİ TİPLERİ
# =====================================================================
NEMLENDIRICI_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Sulu (Yıkayıcı)": {
        "verim": 0.85,
        "basinc_kaybi_pa": 80,
        "su_tuketim_kg_h_per_kgh": 1.2,   # 1 kg/h nem için ~1.2 kg/h su
        "aciklama": "Adyabatik, soğutma etkisi var",
    },
    "Buharlı (Elektrodlu)": {
        "verim": 0.95,
        "basinc_kaybi_pa": 30,
        "enerji_kwh_per_kgh": 0.75,       # 1 kg/h nem için ~0.75 kWh
        "aciklama": "İzotermal, enerji tüketir",
    },
    "Buharlı (Gazlı)": {
        "verim": 0.95,
        "basinc_kaybi_pa": 30,
        "enerji_kwh_per_kgh": 0.65,
        "aciklama": "İzotermal, gazlı",
    },
    "Ultrasonik": {
        "verim": 0.90,
        "basinc_kaybi_pa": 20,
        "enerji_kwh_per_kgh": 0.10,
        "aciklama": "Soğuk buhar, düşük enerji",
    },
}


# =====================================================================
#  ISITICI TİPLERİ
# =====================================================================
ISITICI_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Sulu (LPHW)": {
        "verim": 0.95,
        "basinc_kaybi_pa": 40,
        "su_giris_c": 80,
        "su_cikis_c": 60,
        "aciklama": "Düşük sıcaklık su (LPHW), yaygın",
    },
    "Buharlı": {
        "verim": 0.98,
        "basinc_kaybi_pa": 30,
        "aciklama": "Yüksek sıcaklık, hızlı ısıtma",
    },
    "Elektrikli": {
        "verim": 0.99,
        "basinc_kaybi_pa": 15,
        "aciklama": "Küçük sistemler, yüksek işletme maliyeti",
    },
    "Gazlı (Radyan)": {
        "verim": 0.90,
        "basinc_kaybi_pa": 25,
        "aciklama": "Doğalgazlı, endüstriyel",
    },
}


# =====================================================================
#  SOĞUTUCU TİPLERİ
# =====================================================================
SOGUTUCU_TIPLERI: Dict[str, Dict[str, Any]] = {
    "DX (Direkt Genleşmeli)": {
        "verim": 0.95,
        "basinc_kaybi_pa": 100,
        "buharlasma_c": 5,
        "aciklama": "Soğutucu akışkan direkt, VRV/VRF entegre",
    },
    "Sulu (Chilled Water)": {
        "verim": 0.92,
        "basinc_kaybi_pa": 80,
        "su_giris_c": 7,
        "su_cikis_c": 12,
        "aciklama": "Chiller'dan soğuk su, yaygın",
    },
    "Buharlı (Absorbsiyon)": {
        "verim": 0.85,
        "basinc_kaybi_pa": 90,
        "aciklama": "Absorbsiyonlu chiller ile",
    },
}


# =====================================================================
#  ISI GERİ KAZANIM TİPLERİ
# =====================================================================
ISI_GERI_KAZANIM_TIPLERI: Dict[str, Dict[str, Any]] = {
    "Plakalı (Cross Flow)": {
        "verim_sensible": 0.60,
        "verim_latent": 0.00,
        "basinc_kaybi_pa": 100,
        "aciklama": "Duyulur ısı geri kazanım, donma riski",
    },
    "Plakalı (Sıcak Boru)": {
        "verim_sensible": 0.65,
        "verim_latent": 0.00,
        "basinc_kaybi_pa": 120,
        "aciklama": "Isı borusu ile, donma dirençli",
    },
    "Döner (Termal Tekerlek)": {
        "verim_sensible": 0.75,
        "verim_latent": 0.50,
        "basinc_kaybi_pa": 150,
        "aciklama": "Duyulur + gizli, higroskopik",
    },
    "Membran (Enthalpi)": {
        "verim_sensible": 0.70,
        "verim_latent": 0.60,
        "basinc_kaybi_pa": 110,
        "aciklama": "Nem geçirgen membran, hijyenik",
    },
    "Run-Around Coil": {
        "verim_sensible": 0.50,
        "verim_latent": 0.00,
        "basinc_kaybi_pa": 60,
        "aciklama": "Sıvı döngülü, uzak mesafe",
    },
}


# =====================================================================
#  SUSTURUCU TİPLERİ
# =====================================================================
SUSTURUCU_TIPLERI: Dict[str, Dict[str, Any]] = {
    "900 mm":  {"basinc_kaybi_pa": 30, "azaltma_db": 15},
    "1200 mm": {"basinc_kaybi_pa": 40, "azaltma_db": 20},
    "1500 mm": {"basinc_kaybi_pa": 50, "azaltma_db": 25},
    "1800 mm": {"basinc_kaybi_pa": 60, "azaltma_db": 30},
}


# =====================================================================
#  HÜCRE TİPLERİ — varsayılan özellikler
# =====================================================================
# Her tip için:
#   * varsayilan_ozellikler: katalogdan yüklenir, kullanıcı düzenleyebilir
#   * basinc_kaybi_pa: tipik değer (kullanıcı override edebilir)
#   * hesap_formulu: motorda hangi hesap uygulanacak (bilgi amaçlı)
HUCRE_TIPLERI: Dict[str, Dict[str, Any]] = {
    "filtre": {
        "etiket": "Filtre",
        "varsayilan_ozellikler": {
            "filtre_sinifi": "F7",
            "basinc_kaybi_pa": 120,
        },
        "hesap_formulu": "basinc_kaybi_pa (sabit)",
    },
    "on_isitici": {
        "etiket": "Ön Isıtıcı",
        "varsayilan_ozellikler": {
            "tip": "Sulu (LPHW)",
            "verim": 0.95,
            "basinc_kaybi_pa": 40,
        },
        "hesap_formulu": "Q = m * cp * (T2 - T_giris)",
    },
    "isitici": {
        "etiket": "Isıtıcı",
        "varsayilan_ozellikler": {
            "tip": "Sulu (LPHW)",
            "verim": 0.95,
            "basinc_kaybi_pa": 40,
        },
        "hesap_formulu": "Q = m * cp * (T2 - T1)",
    },
    "sogutucu": {
        "etiket": "Soğutucu",
        "varsayilan_ozellikler": {
            "tip": "Sulu (Chilled Water)",
            "verim": 0.92,
            "basinc_kaybi_pa": 80,
            "bpf": 0.10,
        },
        "hesap_formulu": "Q = m * (h1 - h2)",
    },
    "nemlendirici": {
        "etiket": "Nemlendirici",
        "varsayilan_ozellikler": {
            "tip": "Sulu (Yıkayıcı)",
            "verim": 0.85,
            "basinc_kaybi_pa": 80,
        },
        "hesap_formulu": "m_su = m_hava * (x2 - x1)",
    },
    "son_isitici": {
        "etiket": "Son Isıtıcı",
        "varsayilan_ozellikler": {
            "tip": "Sulu (LPHW)",
            "verim": 0.95,
            "basinc_kaybi_pa": 40,
        },
        "hesap_formulu": "Q = m * cp * (T5 - T3)",
    },
    "fan": {
        "etiket": "Fan",
        "varsayilan_ozellikler": {
            "tip": "Plug Fan",
            "verim": 0.72,
            "basinc_kaybi_pa": 0,
            "esp_pa": 400,
        },
        "hesap_formulu": "P = V * ESP / (3600 * verim)",
    },
    "isi_geri_kazanim": {
        "etiket": "Isı Geri Kazanım",
        "varsayilan_ozellikler": {
            "tip": "Plakalı (Cross Flow)",
            "verim_sensible": 0.60,
            "verim_latent": 0.00,
            "basinc_kaybi_pa": 100,
        },
        "hesap_formulu": "Q = m * cp * verim * (T_egzoz - T_taze)",
    },
    "susturucu": {
        "etiket": "Susturucu",
        "varsayilan_ozellikler": {
            "uzunluk": "1200 mm",
            "basinc_kaybi_pa": 40,
        },
        "hesap_formulu": "basinc_kaybi_pa (sabit)",
    },
    "karisim_kutusu": {
        "etiket": "Karışım Kutusu",
        "varsayilan_ozellikler": {
            "taze_orani": 0.50,
            "basinc_kaybi_pa": 20,
        },
        "hesap_formulu": "T_karisim = r * T_taze + (1-r) * T_donus",
    },
    "dren_tepesi": {
        "etiket": "Dren Tepesi",
        "varsayilan_ozellikler": {
            "basinc_kaybi_pa": 10,
        },
        "hesap_formulu": "basinc_kaybi_pa (sabit)",
    },
    "isi_pompasi": {
        "etiket": "Isı Pompası",
        "varsayilan_ozellikler": {
            "cop": 3.5,
            "basinc_kaybi_pa": 90,
        },
        "hesap_formulu": "Q = Q_kondenser, P_elektrik = Q / COP",
    },
    "elektrikli_isitici": {
        "etiket": "Elektrikli Isıtıcı",
        "varsayilan_ozellikler": {
            "verim": 0.99,
            "basinc_kaybi_pa": 15,
        },
        "hesap_formulu": "Q = P_elektrik * verim",
    },
    "ultraviolet": {
        "etiket": "UV Lamba",
        "varsayilan_ozellikler": {
            "guc_w": 60,
            "basinc_kaybi_pa": 5,
        },
        "hesap_formulu": "P = guc_w",
    },
    "diger": {
        "etiket": "Diğer",
        "varsayilan_ozellikler": {
            "basinc_kaybi_pa": 0,
        },
        "hesap_formulu": "-",
    },
}


# =====================================================================
#  ÇEVRİM → HÜCRE HARİTALARI
# =====================================================================
# Her çevrim tipi için önerilen hücre dizisi (kullanıcı değiştirebilir).
# Sıra önemlidir — hava akış yönüne göre.
CEVRIM_HUCRE_HARITALARI: Dict[str, List[Dict[str, Any]]] = {
    # --- %100 Taze Havalı Isıtma - Sulu Nemlendirme ---
    "100_taze_isitma_sulu_nem": [
        {"tip": "filtre",      "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "on_isitici",  "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "nemlendirici","ozellikler": {"tip": "Sulu (Yıkayıcı)"}},
        {"tip": "son_isitici", "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "fan",         "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- %100 Taze Havalı Isıtma (nemlendirme yok) ---
    "100_taze_isitma": [
        {"tip": "filtre",     "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "isitici",    "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "fan",        "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- %100 Taze Havalı Isıtma - Buharlı Nemlendirme ---
    "100_taze_isitma_buharli_nem": [
        {"tip": "filtre",       "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "on_isitici",   "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "nemlendirici", "ozellikler": {"tip": "Buharlı (Elektrodlu)"}},
        {"tip": "fan",          "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- Karışım Havalı Isıtma ---
    "karisim_isitma": [
        {"tip": "karisim_kutusu", "ozellikler": {"taze_orani": 0.50}},
        {"tip": "filtre",         "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "isitici",        "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "fan",            "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- Karışım Havalı Isıtma - Sulu Nemlendirme ---
    "karisim_isitma_sulu_nem": [
        {"tip": "karisim_kutusu", "ozellikler": {"taze_orani": 0.50}},
        {"tip": "filtre",         "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "on_isitici",     "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "nemlendirici",   "ozellikler": {"tip": "Sulu (Yıkayıcı)"}},
        {"tip": "son_isitici",    "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "fan",            "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- Karışım Havalı Isıtma - Buharlı Nemlendirme ---
    "karisim_isitma_buharli_nem": [
        {"tip": "karisim_kutusu", "ozellikler": {"taze_orani": 0.50}},
        {"tip": "filtre",         "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "on_isitici",     "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "nemlendirici",   "ozellikler": {"tip": "Buharlı (Elektrodlu)"}},
        {"tip": "fan",            "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- %100 Taze Havalı Soğutma ---
    "100_taze_sogutma": [
        {"tip": "filtre",   "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "sogutucu", "ozellikler": {"tip": "Sulu (Chilled Water)"}},
        {"tip": "fan",      "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- Karışım Havalı Soğutma ---
    "karisim_sogutma": [
        {"tip": "karisim_kutusu", "ozellikler": {"taze_orani": 0.50}},
        {"tip": "filtre",         "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "sogutucu",       "ozellikler": {"tip": "Sulu (Chilled Water)"}},
        {"tip": "fan",            "ozellikler": {"tip": "Plug Fan"}},
    ],
    # --- Primer Havalı Soğutma (ön soğutma + karışım) ---
    "primer_sogutma": [
        {"tip": "filtre",         "ozellikler": {"filtre_sinifi": "F7"}},
        {"tip": "sogutucu",       "ozellikler": {"tip": "Sulu (Chilled Water)"}},
        {"tip": "karisim_kutusu", "ozellikler": {"taze_orani": 0.30}},
        {"tip": "son_isitici",    "ozellikler": {"tip": "Sulu (LPHW)"}},
        {"tip": "fan",            "ozellikler": {"tip": "Plug Fan"}},
    ],
}


# =====================================================================
#  BASINÇ KAYBI VERİLERİ (özet tablo)
# =====================================================================
# Hücre tipine göre tipik basınç kaybı (Pa) — kullanıcı override edebilir.
BASINC_KAYBI_DEGERLERI: Dict[str, float] = {
    "filtre":         120,   # F7 sınıfı
    "on_isitici":     40,
    "isitici":        40,
    "sogutucu":       80,
    "nemlendirici":   80,
    "son_isitici":    40,
    "isi_geri_kazanim": 100,
    "susturucu":      40,
    "karisim_kutusu": 20,
    "dren_tepesi":    10,
    "isi_pompasi":    90,
    "elektrikli_isitici": 15,
    "ultraviolet":    5,
    "diger":          0,
}


# =====================================================================
#  ÇEVRİM TİPİ ↔ HÜCRE TİPİ DOĞRULAMA
# =====================================================================
# Hangi çevrim tipinde hangi hücre tipleri zorunlu / yasak
CEVRIM_KURALLARI: Dict[str, Dict[str, List[str]]] = {
    "100_taze_isitma_sulu_nem": {
        "zorunlu": ["filtre", "on_isitici", "nemlendirici", "son_isitici", "fan"],
        "yasak":   ["sogutucu", "karisim_kutusu"],
    },
    "100_taze_isitma": {
        "zorunlu": ["filtre", "isitici", "fan"],
        "yasak":   ["sogutucu", "nemlendirici", "karisim_kutusu"],
    },
    "100_taze_isitma_buharli_nem": {
        "zorunlu": ["filtre", "on_isitici", "nemlendirici", "fan"],
        "yasak":   ["sogutucu", "karisim_kutusu"],
    },
    "karisim_isitma": {
        "zorunlu": ["karisim_kutusu", "filtre", "isitici", "fan"],
        "yasak":   ["sogutucu"],
    },
    "karisim_isitma_sulu_nem": {
        "zorunlu": ["karisim_kutusu", "filtre", "on_isitici", "nemlendirici", "son_isitici", "fan"],
        "yasak":   ["sogutucu"],
    },
    "karisim_isitma_buharli_nem": {
        "zorunlu": ["karisim_kutusu", "filtre", "on_isitici", "nemlendirici", "fan"],
        "yasak":   ["sogutucu"],
    },
    "100_taze_sogutma": {
        "zorunlu": ["filtre", "sogutucu", "fan"],
        "yasak":   ["isitici", "nemlendirici", "karisim_kutusu"],
    },
    "karisim_sogutma": {
        "zorunlu": ["karisim_kutusu", "filtre", "sogutucu", "fan"],
        "yasak":   ["isitici", "nemlendirici"],
    },
    "primer_sogutma": {
        "zorunlu": ["filtre", "sogutucu", "karisim_kutusu", "fan"],
        "yasak":   [],
    },
}


# =====================================================================
#  VARSAYILAN DEĞERLER (UI başlangıç)
# =====================================================================
VARSAYILAN_DEGERLER: Dict[str, Any] = {
    "rakim_m": 0.0,
    "dis_kis_kt": -3.0,
    "dis_yaz_kt": 33.0,
    "dis_yaz_yt": 24.0,
    "mahal_yaz_kt": 26.0,
    "mahal_kis_kt": 22.0,
    "mahal_yaz_rh": 50.0,
    "mahal_kis_rh": 50.0,
    "bpf": 0.10,
    "taze_hava_orani": 0.50,
    "hedef_kis_ufleme_c": 35.0,
    "q_isitma_w": 25000.0,
    "q_duyulur_w": 30000.0,
    "q_gizli_w": 5000.0,
    "fan_stratejisi": "CAV",
}


# =====================================================================
#  YARDIMCI FONKSİYONLAR
# =====================================================================
def hucre_varsayilanlari(tip: str) -> Dict[str, Any]:
    """Bir hücre tipinin varsayılan özelliklerini döner."""
    return dict(HUCRE_TIPLERI.get(tip, {}).get("varsayilan_ozellikler", {}))


def cevrim_hucreleri(cevrim_tipi: str) -> List[Dict[str, Any]]:
    """Bir çevrim tipinin önerilen hücre dizisini döner (kopya)."""
    return [dict(h) for h in CEVRIM_HUCRE_HARITALARI.get(cevrim_tipi, [])]


def filtre_basinc_kaybi(filtre_sinifi: str, kirli: bool = False) -> float:
    """Filtre sınıfına göre basınç kaybı (Pa)."""
    d = FILTRE_SINIFLARI.get(filtre_sinifi, {})
    if kirli:
        return d.get("basinc_kaybi_kirli_pa", 200)
    return d.get("basinc_kaybi_pa", 100)


def fan_verimi(fan_tipi: str) -> float:
    """Fan tipine göre toplam verim (0-1)."""
    return FAN_TIPLERI.get(fan_tipi, {}).get("verim", 0.70)


def cevrim_etiketleri() -> Dict[str, str]:
    """UI combobox'ı için {etiket: enum_degeri} döner."""
    from core.models.klima_santrali import CevrimTipi
    return {ct.etiket: ct.value for ct in CevrimTipi}


# =====================================================================
#  DOĞRULAMA (import sırasında çalışır — geliştirici için)
# =====================================================================
def _katalog_dogrula() -> None:
    """Katalog tutarlılık kontrolü (geliştirme aşamasında)."""
    from core.models.klima_santrali import CevrimTipi

    # 1. Her çevrim tipi için harita var mı?
    for ct in CevrimTipi:
        if ct.value not in CEVRIM_HUCRE_HARITALARI:
            raise ValueError(f"Eksik çevrim haritası: {ct.value}")

    # 2. Her haritadaki hücre tipleri geçerli mi?
    gecerli_tipler = set(HUCRE_TIPLERI.keys())
    for cevrim, hucreler in CEVRIM_HUCRE_HARITALARI.items():
        for h in hucreler:
            if h["tip"] not in gecerli_tipler:
                raise ValueError(f"Geçersiz hücre tipi: {h['tip']} (çevrim: {cevrim})")

    # 3. Filtre sınıfları basınç kaybı tanımlı mı?
    for sinif in FILTRE_SINIFLARI:
        if "basinc_kaybi_pa" not in FILTRE_SINIFLARI[sinif]:
            raise ValueError(f"Filtre sınıfı eksik basınç kaybı: {sinif}")


# =====================================================================
#  HÜCRE UZUNLUKLARI (mm) — şema + 3D + yer planlaması için
# =====================================================================
# Tipik AHU hücre uzunlukları (katalog ortalaması).
# Kullanıcı override edebilir: Hucre.ozellikler["uzunluk_mm"]
HUCRE_UZUNLUK_MM: Dict[str, int] = {
    "filtre":             300,
    "on_isitici":         400,
    "isitici":            400,
    "sogutucu":           500,
    "nemlendirici":       600,
    "son_isitici":        400,
    "fan":                800,
    "isi_geri_kazanim":   700,
    "susturucu":          1200,
    "karisim_kutusu":     500,
    "dren_tepesi":        150,
    "isi_pompasi":        600,
    "elektrikli_isitici": 300,
    "ultraviolet":        200,
    "diger":              300,
}


def hucre_uzunlugu_mm(tip: str) -> int:
    """Bir hücre tipinin tipik uzunluğu (mm)."""
    return HUCRE_UZUNLUK_MM.get(tip, 300)


def toplam_uzunluk_mm(hucreler: list) -> int:
    """Hücre listesinin toplam uzunluğu (mm)."""
    toplam = 0
    for h in hucreler:
        # Önce özelliklerde override var mı?
        override = h.ozellik("uzunluk_mm", None)
        if override:
            toplam += int(override)
        else:
            toplam += hucre_uzunlugu_mm(h.tip.value)
    return toplam


# Geliştirme sırasında doğrulama çalışsın (üretimde kapatılabilir)
# _katalog_dogrula()