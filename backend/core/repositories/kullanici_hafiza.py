# services/kullanici_hafiza.py
import json
import os
import hashlib

class KullaniciHafiza:
    def __init__(self, dosya_adi="kullanici.json"):
        self.dosya_yolu = os.path.join(os.path.dirname(__file__), "..", "data", dosya_adi)

    def _hash(self, sifre):
        return hashlib.sha256(sifre.encode()).hexdigest()

    def _kullanicilari_yukle(self):
        if os.path.exists(self.dosya_yolu):
            with open(self.dosya_yolu, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _kullanicilari_kaydet(self, veri):
        # Verinin bulunduğu klasörü kontrol et
        klasor = os.path.dirname(self.dosya_yolu)
        if not os.path.exists(klasor):
            os.makedirs(klasor)
        with open(self.dosya_yolu, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=4)

    def ilk_kurulum(self):
        """Varsayılan admin hesabını oluşturur (admin / 1234)."""
        kullanicilar = self._kullanicilari_yukle()
        if "admin" not in kullanicilar:
            kullanicilar["admin"] = {
                "sifre_hash": self._hash("1234"),
                "rol": "Admin",
                "firma": "Jarvis Mühendislik",
                "hesap_yapan": "Ad Soyad",
                "proje_ismi": "OPTİMAL A BLOK"
            }
            self._kullanicilari_kaydet(kullanicilar)

    def dogrula(self, kullanici_adi, sifre):
        kullanicilar = self._kullanicilari_yukle()
        if kullanici_adi in kullanicilar:
            return kullanicilar[kullanici_adi]["sifre_hash"] == self._hash(sifre)
        return False

    def yeni_kullanici_kaydet(self, kullanici_adi, sifre, rol="Kullanıcı"):
        kullanicilar = self._kullanicilari_yukle()
        if kullanici_adi in kullanicilar:
            return False, "Bu kullanıcı adı zaten mevcut."
        kullanicilar[kullanici_adi] = {
            "sifre_hash": self._hash(sifre),
            "rol": rol,
            "firma": "",
            "hesap_yapan": "",
            "proje_ismi": ""
        }
        self._kullanicilari_kaydet(kullanicilar)
        return True, "Kullanıcı başarıyla oluşturuldu."

    def kullanici_verisini_getir(self, kullanici_adi):
        kullanicilar = self._kullanicilari_yukle()
        return kullanicilar.get(kullanici_adi, {})

    def kullanici_listesi(self):
        """Kayıtlı tüm kullanıcıları anahtarlarıyla birlikte liste olarak döner."""
        kullanicilar = self._kullanicilari_yukle()
        liste = []
        for kadi, veri in kullanicilar.items():
            # main.py'deki beklentiye uyması için 'kullanici_adi' anahtarını ekliyoruz
            kullanici_kopya = veri.copy()
            kullanici_kopya["kullanici_adi"] = kadi
            liste.append(kullanici_kopya)
        return liste

