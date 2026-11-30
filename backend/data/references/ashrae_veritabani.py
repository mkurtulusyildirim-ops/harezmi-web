# ashrae_veritabani.py
"""
ASHRAE standartlarına dayalı veri tabanı.

Bu modül, sekme3_isi_kazanci (ASHRAE RTS yöntemi) tarafından kullanılan
cam tipleri, doğrama, gölgeleme, insan aktivitesi, cihazlar, aydınlatma,
kullanım profilleri, güneş verileri ve ASHRAE 62.1 taze hava ihtiyaçlarını
içeren sabit veri yapılarını sağlar.
"""

from typing import Dict, List, Union, Any

#: Cam tipleri ve özellikleri (U değeri W/m²K, SHGC)
CAM_TIPLERI: Dict[str, Dict[str, float]] = {
    "Tek Cam (6mm Şeffaf)": {"u": 5.7, "shgc": 0.82},
    "Isıcam Klasik (Standart Çift Cam)": {"u": 2.7, "shgc": 0.76},
    "Isıcam Sinerji (Low-E Isı Kontrol)": {"u": 1.3, "shgc": 0.58},
    "Isıcam Konfor (Solar Low-E Isı+Güneş)": {"u": 1.3, "shgc": 0.42},
    "Isıcam 3K Konfor (Üçlü Cam)": {"u": 0.9, "shgc": 0.40},
    "Isıcam K Serisi (Gümüş / Aynalı)": {"u": 2.5, "shgc": 0.28},
    "Isıcam Akustik Lamine (Gürültü Kontrol)": {"u": 1.4, "shgc": 0.52},
}

#: Doğrama tipleri için çarpan katsayıları (U değeri çarpanı)
DOGRAMA_TIPLERI: Dict[str, float] = {
    "PVC Çerçeve (Standart)": 1.00,
    "Alüminyum (Isı Yalıtımlı)": 1.10,
    "Alüminyum (Isı Yalıtımsız)": 1.35,
    "Ahşap Çerçeve": 0.95,
}

#: İç gölgeleme elemanları için SHGC çarpanları
IC_GOLGE: Dict[str, float] = {
    "Yok (Çıplak Cam)": 1.00,
    "Açık Renk Stor Perde": 0.50,
    "Koyu Renk Stor Perde": 0.75,
    "Alüminyum Jaluzi": 0.55,
}

#: Dış gölgeleme elemanları için SHGC çarpanları
DIS_GOLGE: Dict[str, float] = {
    "Yok": 1.00,
    "Dış Panjur / Kepenk": 0.30,
    "Mimari Saçak / Kanopi": 0.65,
    "Doğal Gölge (Ağaç/Bina)": 0.80,
}

#: İnsan aktivitelerine göre duyulur ve gizli ısı kazançları (W/kişi) ve radyan oranı
INSAN_AKTIVITE: Dict[str, Dict[str, float]] = {
    "Ofis / Masa Başı": {"sensible": 70, "latent": 45, "radiant": 0.58},
    "AVM / Mağaza": {"sensible": 80, "latent": 70, "radiant": 0.52},
    "Restoran / Kafe": {"sensible": 85, "latent": 85, "radiant": 0.50},
    "Konut / Otel": {"sensible": 60, "latent": 40, "radiant": 0.60},
    "Spor Salonu": {"sensible": 150, "latent": 175, "radiant": 0.45},
    "Okul / Sınıf": {"sensible": 75, "latent": 55, "radiant": 0.55},
}

#: Cihaz kategorileri ve yaklaşık güç tüketimleri (W)
CIHAZ_KATEGORI: Dict[str, float] = {
    "Masaüstü PC + Monitör": 150,
    "İş İstasyonu (CAD)": 350,
    "Laptop / İnce İstemci": 60,
    "Fotokopi / Yazıcı": 550,
    "TV / Ekran": 200,
    "Sunucu (1U)": 400,
    "Ev Tipi Buzdolabı": 120,
}

#: Aydınlatma tipleri ve radyan ısı oranları
AYDINLATMA_TIPLERI: Dict[str, float] = {
    "LED Armatür (Modern)": 0.40,
    "Floresan (Gömme)": 0.70,
    "Halojen / Akkor": 0.85,
    "Endüstriyel Yüksek Tavan": 0.50,
}

#: Kullanım profilleri (24 saatlik saatlik çarpanlar)
KULLANIM_PROFILI: Dict[str, List[float]] = {
    "Ofis (08-18)": [0,0,0,0,0,0,0,0.2,0.8,1.0,1.0,1.0,0.5,0.9,1.0,1.0,1.0,0.6,0.1,0,0,0,0,0],
    "7/24 Kesintisiz": [1.0] * 24,
    "AVM (10-22)": [0,0,0,0,0,0,0,0,0,0.2,0.5,0.7,0.8,0.8,0.8,0.9,1.0,1.0,1.0,1.0,0.9,0.6,0.1,0],
    "Konut (Akşam Yoğun)": [1.0,1.0,1.0,1.0,1.0,1.0,1.0,0.5,0.2,0.2,0.2,0.2,0.3,0.3,0.3,0.4,0.6,0.8,1.0,1.0,1.0,1.0,1.0,1.0],
    "Okul (09-16)": [0,0,0,0,0,0,0,0.1,0.9,1.0,1.0,1.0,0.8,1.0,1.0,0.6,0.1,0,0,0,0,0,0,0],
}

#: Güneş ışınımı verileri (W/m²) – saatlik değerler (0-23)
#: Yönler: K (Kuzey), KD, D, GD, G, GB, B, KB, Yatay, Toprak
SOLAR_DATA: Dict[str, List[float]] = {
    "K":     [0,0,0,0,0,20,40,50,60,70,80,85,85,80,70,60,50,40,20,0,0,0,0,0],
    "KD":    [0,0,0,0,0,120,280,380,420,380,280,150,80,60,60,50,40,30,10,0,0,0,0,0],
    "D":     [0,0,0,0,0,150,400,600,700,650,500,300,100,50,50,40,40,30,10,0,0,0,0,0],
    "GD":    [0,0,0,0,0,80,220,420,580,680,700,650,500,320,150,60,50,40,15,0,0,0,0,0],
    "G":     [0,0,0,0,0,30,80,180,320,450,550,600,600,550,450,320,180,80,30,0,0,0,0,0],
    "GB":    [0,0,0,0,0,15,40,50,60,150,320,500,650,700,680,580,420,220,80,0,0,0,0,0],
    "B":     [0,0,0,0,0,30,40,40,50,50,100,300,500,650,700,600,400,150,20,0,0,0,0,0],
    "KB":    [0,0,0,0,0,10,30,40,50,60,60,80,150,280,380,420,380,120,20,0,0,0,0,0],
    "Yatay": [0,0,0,0,0,100,300,500,700,850,950,1000,1000,950,850,700,500,300,100,0,0,0,0,0],
    "Toprak": [0] * 24,
}

#: ASHRAE 62.1-2019 Tablo 6-1 taze hava ihtiyaçları
#: Rp_cfm: kişi başına (cfm/kişi), Ra_cfm_ft2: alan başına (cfm/ft²)
ASHRAE_62_1: Dict[str, Union[Dict[str, float], None]] = {
    "Ofis (Genel Açık Ofis)": {"Rp_cfm": 5, "Ra_cfm_ft2": 0.06},
    "Ofis (Özel / Yönetici)": {"Rp_cfm": 5, "Ra_cfm_ft2": 0.06},
    "Konferans / Toplantı Salonu": {"Rp_cfm": 5, "Ra_cfm_ft2": 0.06},
    "Sınıf / Eğitim Alanı": {"Rp_cfm": 10, "Ra_cfm_ft2": 0.12},
    "AVM / Mağaza (Satış Alanı)": {"Rp_cfm": 7.5, "Ra_cfm_ft2": 0.06},
    "Restoran / Yemek Salonu": {"Rp_cfm": 7.5, "Ra_cfm_ft2": 0.18},
    "Spor Salonu / Fitness": {"Rp_cfm": 20, "Ra_cfm_ft2": 0.06},
    "Hastane Hasta Odası": {"Rp_cfm": 15, "Ra_cfm_ft2": 0.06},
    "Otel / Motel Odası": {"Rp_cfm": 5, "Ra_cfm_ft2": 0.06},
    "Kütüphane (Okuma Salonu)": {"Rp_cfm": 5, "Ra_cfm_ft2": 0.12},
    "Sinema / Tiyatro Salonu": {"Rp_cfm": 5, "Ra_cfm_ft2": 0.06},
    "Manuel Giriş": None,
}

#: Radyant zaman serisi (RTS) yöntemi için 24 saatlik katsayılar
#: CTS: Isı depolama katsayıları (Conduction Time Series)
CTS: List[float] = [0.05, 0.10, 0.15, 0.20, 0.15, 0.10, 0.05, 0.04, 0.03, 0.03,
                    0.02, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.00, 0.00,
                    0.00, 0.00, 0.00, 0.00]

#: Radyant zaman katsayıları (Radiant Time Series)
RTS: List[float] = [0.30, 0.20, 0.15, 0.10, 0.08, 0.05, 0.03, 0.02, 0.02, 0.01,
                    0.01, 0.01, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00,
                    0.00, 0.00, 0.00, 0.00]

#: Varsayılan günlük sıcaklık genliği (°C) – ASHRAE RTS yöntemi için
DEFAULT_DAILY_RANGE: float = 10.0

#: Gelecekteki ASHRAE verileri için yer tutucu (şu an boş)
ASHRAE_VERILERI: Dict[str, Any] = {}