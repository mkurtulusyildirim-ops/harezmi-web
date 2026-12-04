# -*- coding: utf-8 -*-
"""Harezmi MEP Mekanik · Elektrik · Tesisat Programı - Merkezi Yapılandırma"""

from pathlib import Path

PROGRAM_ADI = "Harezmi MEP Mekanik · Elektrik · Tesisat Programı"
PROGRAM_KISA_ADI = "HarezmiMEP"
PROGRAM_SURUM = "2.0.0"
# Ic tanimlayici: paket/dosya adlarinda kullanilir, marka degisiminden etkilenmez.
PROGRAM_KOD_ADI = "harezmi-mek"
PROGRAM_ACIKLAMA = "Mekanik tesisat mühendisliği için hesaplama, raporlama, standart kontrolü ve yapay zeka destekli bütünleşik platform"
PROGRAM_ILHAM = "El-Harezmi (Al-Khwarizmi) - Algoritma ve cebirin kurucusu"


class Config:
    """Merkezi yapılandırma sınıfı."""
    SCRIPT_DIR = Path(__file__).parent.resolve()
    PROJE_KOK = SCRIPT_DIR
    APP_DIR = SCRIPT_DIR / "app"
    CORE_DIR = SCRIPT_DIR / "core"
    UI_DIR = SCRIPT_DIR / "ui"
    DATA_DIR = SCRIPT_DIR / "data"
    UTILS_DIR = SCRIPT_DIR / "utils"
    LOGS_DIR = SCRIPT_DIR / "logs"
    REFERENCES_DIR = DATA_DIR / "references"
    STANDARDS_DIR = DATA_DIR / "standards"
    TEMPLATES_DIR = DATA_DIR / "templates"
    VECTORDB_DIR = DATA_DIR / "vectordb"
    PROJE_DIZINI = SCRIPT_DIR / "projeler"
    BILESEN_HAFIZASI_YOLU = DATA_DIR / "bilesen_hafizasi.json"
    MAHAL_HAFIZASI_YOLU = DATA_DIR / "mahal_hafizasi.json"
    AI_GECMIS_YOLU = DATA_DIR / "ai_gecmis.json"
    ASISTAN_BELLEK_YOLU = DATA_DIR / "asistan_bellek.json"
    ISI_KAZANCI_KAYIT_YOLU = DATA_DIR / "isi_kazanci_kayit.json"
    KANAL_YOLU = DATA_DIR / "kanal.json"
    KULLANICI_YOLU = DATA_DIR / "kullanici.json"
    SOHBET_MESAJLARI_YOLU = DATA_DIR / "sohbet_mesajlari.json"
    EXCEL_YOLU = SCRIPT_DIR / "muhendislik_verileri_TSE825_malzemeler.xlsx"
    EXCEL_SEHIR_YOLU = SCRIPT_DIR / "muhendislik_verileri_sehir_dis_dizayn.xlsx"
    DB_PATH = SCRIPT_DIR / "veritabani.db"
    DIL = "tr"
    SEHIR = "İSTANBUL"
    DIS_SICAKLIK = -3.0
    OLLAMA_URL = "http://localhost:11434/api/generate"
    OLLAMA_MODEL = "mistral"
    AI_AKTIF = True
    SES_AKTIF = True
    SES_DILI = "tr-TR"
    SES_HIZI = 150
    UPDATE_URL = "https://buildmepai.com/version.json"

    STANDART_YUZEYLER = {
        "1- Dış Duvar, Pencere, Kapı (Rsi: 0.13, Rse: 0.04)": {"rsi": 0.13, "rse": 0.04},
        "2- Isıtılmayan Hacme Komşu Duvar (Rsi: 0.13, Rse: 0.13)": {"rsi": 0.13, "rse": 0.13},
        "3- Dış Hava ile Temas Eden Çatı/Tavan (Rsi: 0.10, Rse: 0.04)": {"rsi": 0.10, "rse": 0.04},
        "4- Isıtılmayan Hacme Komşu Tavan (Rsi: 0.10, Rse: 0.10)": {"rsi": 0.10, "rse": 0.10},
        "5- İç Hava ile Temas Eden İç Duvar (Rsi: 0.13, Rse: 0.13)": {"rsi": 0.13, "rse": 0.13},
        "6- İç Hava ile Temas Eden Döşeme (Rsi: 0.17, Rse: 0.17)": {"rsi": 0.17, "rse": 0.17},
        "7- Isıtılmayan Hacme Komşu Döşeme (Rsi: 0.17, Rse: 0.17)": {"rsi": 0.17, "rse": 0.17},
        "8- Toprak Altı Dış Duvar (Rsi: 0.13, Rse: 0.00)": {"rsi": 0.13, "rse": 0.00},
        "9- Toprağa Oturan Taban/Döşeme (Rsi: 0.17, Rse: 0.00)": {"rsi": 0.17, "rse": 0.00},
        "10- Dış Hava ile Temas Eden Döşeme/Konsol (Rsi: 0.17, Rse: 0.04)": {"rsi": 0.17, "rse": 0.04},
    }

    ISLETME_REHBERI = {
        "1 (Sürekli İşletme): Konut, Hastane vb.": "1",
        "2 (10 Saat Kesintili İşletme): Okul, Büro, İşyeri vb.": "2",
        "3 (14 Saat Kesintili İşletme): Cami, Spor Salonu vb.": "3",
    }

    YON_ZAMLARI = {"K": 5, "KD": 5, "KB": 5, "D": 0, "B": 0, "G": -5, "GD": -2, "GB": -2, "-": 0}
    KAT_ZAMLARI = {"yuksek": 12, "orta": 7, "dusuk": 5}

    @classmethod
    def klasorleri_olustur(cls):
        for klasor in [
            cls.LOGS_DIR, cls.PROJE_DIZINI, cls.DATA_DIR,
            cls.REFERENCES_DIR, cls.STANDARDS_DIR,
            cls.TEMPLATES_DIR, cls.VECTORDB_DIR,
        ]:
            klasor.mkdir(parents=True, exist_ok=True)


class ThermalConstants:
    CP_AIR = 1200
    SECONDS_PER_HOUR = 3600
    DEFAULT_U_WINDOW = 2.40
    HEIGHT_REFERENCE = 4.0


Config.klasorleri_olustur()
# ======================================================================
# GERİYE DÖNÜK UYUMLULUK (Legacy modüller için)
# ======================================================================
# Eski kodlar bu isimleri kullanıyor, bizim yeni config'de farklı isimler var.
# Alias'lar ile her iki isim de çalışır.

# Hafıza dosyası (legacy: HAFIZA_DOSYASI, yeni: BILESEN_HAFIZASI_YOLU)
Config.HAFIZA_DOSYASI = Config.BILESEN_HAFIZASI_YOLU

# Sürüm (legacy: VERSION, yeni: PROGRAM_SURUM)
Config.VERSION = PROGRAM_SURUM

# Kanal dosyası (legacy bazen KANAL_DOSYASI diyor)
Config.KANAL_DOSYASI = Config.KANAL_YOLU

# Sohbet mesajları (legacy bazen SOHBET_YOLU diyor)
Config.SOHBET_YOLU = Config.SOHBET_MESAJLARI_YOLU

# Veri dizini (legacy bazen VERI_DIZINI diyor)
Config.VERI_DIZINI = Config.DATA_DIR
