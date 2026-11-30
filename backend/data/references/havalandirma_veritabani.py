# havalandirma_veritabani.py
"""
Havalandırma debisi veritabanı.
Kaynaklar: ASHRAE 62.1-2019, ASHRAE 170-2017, Türkiye BEP Yönetmeliği, Yangın Yönetmeliği.

Bu modül, HVAC projelerinde mahal bazında taze hava, egzoz ve yangın debisi ihtiyaçlarını
tanımlayan sabit veri yapılarını içerir. PySide6 veya diğer Qt uygulamalarıyla doğrudan
kullanılabilir.
"""

from typing import Dict, List, Union

#: Türkiye'de yaygın olarak kullanılan yapı türleri listesi
YAPI_TURLERI: List[str] = [
    "Hastane / Sağlık Tesisi",
    "Okul / Eğitim Tesisi",
    "Otel / Konaklama",
    "AVM / Alışveriş Merkezi",
    "Ofis / Büro",
    "Konut / Rezidans",
    "Yüksek Bina (Kat > 10)",
    "Fabrika / Endüstriyel",
    "Spor Salonu / Fitness",
    "Sinema / Tiyatro / Kültür",
    "Laboratuvar",
    "Otopark (Kapalı)",
]

#: Her bir mahal tipi için havalandırma parametreleri.
#: Anahtar: mahal adı (str), değer: aşağıdaki anahtarları içeren sözlük:
#:   - taze_hava_m3h_kisi: kişi başına taze hava debisi (m³/h/kişi)
#:   - taze_hava_m3h_m2: metrekare başına taze hava debisi (m³/h/m²)
#:   - egzoz_m3h_m2: metrekare başına egzoz havası debisi (m³/h/m²)
#:   - yangin_degisim: saatlik yangın havalandırma değişim sayısı (defa/h)
MAHAL_HAVALANDIRMA: Dict[str, Dict[str, Union[float, int]]] = {
    # ========== HASTANE ==========
    "Hasta Odası (Hastane)": {"taze_hava_m3h_kisi": 51, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Yoğun Bakım": {"taze_hava_m3h_kisi": 85, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Ameliyathane": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 36, "egzoz_m3h_m2": 0, "yangin_degisim": 12},
    "Acil Servis": {"taze_hava_m3h_kisi": 51, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Radyoloji / MR": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 7.2, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Laboratuvar (Hastane)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 10.8, "egzoz_m3h_m2": 10.8, "yangin_degisim": 10},
    "Eczane (Hazırlama Odası)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 10.8, "egzoz_m3h_m2": 10.8, "yangin_degisim": 8},
    "Hasta Tuvaleti / Banyo": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 90, "yangin_degisim": 6},
    "Koridor (Hastane)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 1.8, "egzoz_m3h_m2": 0, "yangin_degisim": 8},

    # ========== OKUL ==========
    "Sınıf / Derslik": {"taze_hava_m3h_kisi": 34, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Laboratuvar (Okul)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 10.8, "egzoz_m3h_m2": 10.8, "yangin_degisim": 10},
    "Kütüphane / Okuma Salonu": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Konferans / Toplantı Salonu": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Spor Salonu (Okul)": {"taze_hava_m3h_kisi": 68, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Yemekhane / Kantin": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Öğrenci Tuvaleti": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 72, "yangin_degisim": 6},

    # ========== OTEL ==========
    "Otel Odası": {"taze_hava_m3h_kisi": 54, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Otel Lobisi / Resepsiyon": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Restoran (Otel)": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Bar / Kafe (Otel)": {"taze_hava_m3h_kisi": 34, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Toplantı Odası": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Mutfak (Ticari)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 108, "yangin_degisim": 12},
    "Çamaşırhane": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 10.8, "egzoz_m3h_m2": 10.8, "yangin_degisim": 10},
    "Otopark (Kapalı)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 21.6, "yangin_degisim": 12},

    # ========== AVM ==========
    "Mağaza / Satış Alanı": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Süpermarket": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Food Court / Yemek Alanı": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 10},
    "AVM Koridoru": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 1.8, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Tuvalet (AVM)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 90, "yangin_degisim": 6},
    "Sinema Salonu": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},

    # ========== OFİS ==========
    "Açık Ofis": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Özel Ofis / Yönetici": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Toplantı Odası (Ofis)": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Koridor (Ofis)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 1.8, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Ofis Mutfağı / Kafeterya": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},

    # ========== KONUT ==========
    "Salon / Oturma Odası": {"taze_hava_m3h_kisi": 9, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 4},
    "Yatak Odası": {"taze_hava_m3h_kisi": 9, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 4},
    "Mutfak (Konut)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 36, "yangin_degisim": 6},
    "Banyo (Konut)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 54, "yangin_degisim": 6},
    "WC": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 54, "yangin_degisim": 6},

    # ========== YÜKSEK BİNA ==========
    "Merdiven Kovası / Basınçlandırma": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 15},
    "Asansör Kuyusu": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 12},

    # ========== FABRİKA ==========
    "Üretim Atölyesi (Hafif İmalat)": {"taze_hava_m3h_kisi": 34, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Üretim Atölyesi (Ağır İmalat)": {"taze_hava_m3h_kisi": 51, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 10},
    "Depo / Antrepo": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 3.6, "egzoz_m3h_m2": 0, "yangin_degisim": 6},
    "Kimyasal Depolama": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 14.4, "yangin_degisim": 12},
    "Boya Kabini": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 36, "yangin_degisim": 15},
    "Fabrika Mutfağı / Yemekhane": {"taze_hava_m3h_kisi": 26, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 10},

    # ========== SPOR SALONU ==========
    "Fitness / Kardiyo Alanı": {"taze_hava_m3h_kisi": 68, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Soyunma Odası / Duş": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 72, "yangin_degisim": 8},
    "Yüzme Havuzu (Kapalı)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 14.4, "egzoz_m3h_m2": 14.4, "yangin_degisim": 10},

    # ========== SİNEMA / TİYATRO ==========
    "Salon (Seyirci Alanı)": {"taze_hava_m3h_kisi": 17, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Sahne / Kulis": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 7.2, "egzoz_m3h_m2": 0, "yangin_degisim": 8},
    "Projeksiyon Odası": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 10.8, "egzoz_m3h_m2": 0, "yangin_degisim": 10},

    # ========== LABORATUVAR ==========
    "Kimyasal Laboratuvar": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 14.4, "egzoz_m3h_m2": 14.4, "yangin_degisim": 12},
    "Biyolojik Laboratuvar": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 10.8, "egzoz_m3h_m2": 10.8, "yangin_degisim": 10},
    "Temiz Oda (ISO 7)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 36, "egzoz_m3h_m2": 36, "yangin_degisim": 15},

    # ========== OTOPARK ==========
    "Kapalı Otopark (CO Algılamalı)": {"taze_hava_m3h_kisi": 0, "taze_hava_m3h_m2": 0, "egzoz_m3h_m2": 21.6, "yangin_degisim": 12},
}