# services/proje_yoneticisi.py
import json
import os
from config import Config

class ProjeYoneticisi:
    def __init__(self):
        self.proje_dizini = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "projeler"
        )
        os.makedirs(self.proje_dizini, exist_ok=True)

    def proje_listesi(self):
        return [f.replace('.json', '') for f in os.listdir(self.proje_dizini) if f.endswith('.json')]

    def _bos_veri(self):
        return {"mahaller": {}, "bilesenler": {}, "saydamlar": {}, "detaylar": {}, "proje_tanimi": {}}

    def proje_yukle(self, proje_adi):
        dosya = os.path.join(self.proje_dizini, f"{proje_adi}.json")
        if not os.path.exists(dosya):
            bos = self._bos_veri()
            with open(dosya, 'w', encoding='utf-8') as f:
                json.dump(bos, f, ensure_ascii=False, indent=2)
            return bos
        try:
            with open(dosya, 'r', encoding='utf-8') as f:
                icerik = f.read().strip()
                if not icerik:
                    raise ValueError("Boş dosya")
                veri = json.loads(icerik)
                
                # Format Esnekliği (Aşırı Kritik Entegrasyon):
                # 'bilesenler' veya 'yapi_bilesenleri' hangisi varsa onu bilesenler'e aktar
                if "bilesenler" not in veri and "yapi_bilesenleri" in veri:
                    veri["bilesenler"] = veri["yapi_bilesenleri"]
                if "detaylar" not in veri and "yapi_detaylari" in veri:
                    veri["detaylar"] = veri["yapi_detaylari"]
                if "proje_tanimi" not in veri and "proje_kunyesi" in veri:
                    veri["proje_tanimi"] = veri["proje_kunyesi"]

                return veri
        except (json.JSONDecodeError, ValueError):
            bos = self._bos_veri()
            with open(dosya, 'w', encoding='utf-8') as f:
                json.dump(bos, f, ensure_ascii=False, indent=2)
            return bos

    def proje_kaydet(self, proje_adi, veri):
        dosya = os.path.join(self.proje_dizini, f"{proje_adi}.json")
        with open(dosya, 'w', encoding='utf-8') as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

    def yeni_proje(self, proje_adi):
        dosya = os.path.join(self.proje_dizini, f"{proje_adi}.json")
        if os.path.exists(dosya):
            return False
        bos = self._bos_veri()
        with open(dosya, 'w', encoding='utf-8') as f:
            json.dump(bos, f, ensure_ascii=False, indent=2)
        return True

    def proje_sil(self, proje_adi):
        dosya = os.path.join(self.proje_dizini, f"{proje_adi}.json")
        if os.path.exists(dosya):
            os.remove(dosya)
            return True
        return False