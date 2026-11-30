import os
import logging
from datetime import datetime

class SystemAudit:
    """
    HVAC / Mühendislik otomasyon projesi için sistem denetim ve loglama sınıfı.
    Çalışma zamanı kontrollerini, hata raporlamalarını ve sistem sağlığını denetler.
    """
    def __init__(self, log_dosyasi="hvac.log"):
        self.log_dosyasi = log_dosyasi
        logging.basicConfig(
            filename=self.log_dosyasi,
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s"
        )

    def log_kaydet(self, seviye: str, mesaj: str):
        """
        Sistem olaylarını log dosyasına kaydeder.
        """
        zamanli_mesaj = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mesaj}"
        seviye_str = seviye.upper()
        if seviye_str == "INFO":
            logging.info(zamanli_mesaj)
        elif seviye_str == "WARNING":
            logging.warning(zamanli_mesaj)
        elif seviye_str == "ERROR":
            logging.error(zamanli_mesaj)

    def sistem_durumunu_denetle(self) -> dict:
        """
        Kritik dizinlerin ve veri dosyalarının varlığını denetler.
        """
        durumlar = {
            "veritabani": os.path.exists("veritabani.db"),
            "kullanici_veri": os.path.exists("data/kullanici.json"),
            "hafiza_dosyasi": os.path.exists("asistan_bellek.json")
        }
        
        eksik_bilesenler = [k for k, var_mi in durumlar.items() if not var_mi]
        
        if eksik_bilesenler:
            self.log_kaydet("WARNING", f"Eksik bileşenler tespit edildi: {eksik_bilesenler}")
            return {"status": "Uyarı", "eksikler": eksik_bilesenler}
        
        self.log_kaydet("INFO", "Sistem denetimi başarılı: Tüm kritik dosyalar yerinde.")
        return {"status": "Başarılı", "eksikler": []}