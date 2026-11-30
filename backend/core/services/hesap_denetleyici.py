# services/hesap_denetleyici.py
from typing import List, Dict, Any
from data.references import u_referans
from core.models.legacy_uyum.rapor_verisi import KanalVeri

class HesapDenetleyici:
    def __init__(self):
        # ASHRAE veya TS 2164 standart limitleri (u_referans dosyanızdan çeker)
        self.max_kanal_hizi = 8.0 # m/s, ana hatlar için

    def denetle(self, veri_listesi: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Veri listesini tarar ve hataları işaretler."""
        hatali_sonuclar = []
        
        for item in veri_listesi:
            # 1. Kanal Hızı Kontrolü
            hiz = item.get("hiz", 0)
            if hiz > self.max_kanal_hizi:
                item["hata_mesaji"] = f"⚠️ UYARI: Kanal hızı {hiz} m/s, limit olan {self.max_kanal_hizi} m/s'yi aşıyor!"
                hatali_sonuclar.append(item)
            
            # 2. Isı Kaybı Kontrolü (Mahal ile ilgili kontroller eklenebilir)
            # ...
            
        return hatali_sonuclar