"""Yayın hesabı yardımcısı (`deploy/kullanici_ekle.py`) sözleşmesi.

Bu testler yayın günü en pahalı hatayı yakalar: bcrypt özetindeki `$`
karakterlerinin Compose tarafından yenmesi. Betik kaçışı kendisi uygulamalı,
boş yuvaya yazmalı, hesabı silerken satırı yoruma çevirmeli ve düz metin
parolayı dosyaya asla yazmamalı.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from deploy import kullanici_ekle as K

OZET = "$2a$14$abcdefghijklmnopqrstuvABCDEFGHIJ0123456789xyzXYZ"
KACISLI = OZET.replace("$", "$$")
BASLANGIC = [
    "# Basic auth hesapları",
    "MEK_ADMIN_USERS=admin",
    f"HAREZMI_BASIC_AUTH=admin {KACISLI}",
    "HAREZMI_BASIC_AUTH_2=",
]


class HesapYardimcisiTestleri(unittest.TestCase):
    def setUp(self):
        self._dizin = tempfile.TemporaryDirectory()
        self.env = Path(self._dizin.name) / ".env.production"
        self.env.write_text("\n".join(BASLANGIC) + "\n", encoding="utf-8")
        yama = mock.patch.object(K, "bcrypt_ozeti", return_value=OZET)
        self.ozet = yama.start()
        self.addCleanup(yama.stop)
        self.addCleanup(self._dizin.cleanup)

    # --- okuma -----------------------------------------------------------
    def test_hesaplar_yalnizca_etkin_satirlari_verir(self):
        kayitlar = K.hesaplar(self.env.read_text(encoding="utf-8").splitlines())
        self.assertEqual(kayitlar, [("HAREZMI_BASIC_AUTH", "admin")])

    def test_yorumlanan_yuva_bos_sayilir(self):
        self.env.write_text(
            "HAREZMI_BASIC_AUTH=\n# HAREZMI_BASIC_AUTH_2=eski $$2a$$14$$x\n",
            encoding="utf-8",
        )
        self.assertEqual(K.hesaplar(self.env.read_text(encoding="utf-8").splitlines()), [])

    # --- ekleme ----------------------------------------------------------
    def test_ekleme_bos_yuvaya_yazar_ve_dolari_kacirir(self):
        yuva, parola = K.hesap_ekle(self.env, "test1", None, None)

        self.assertEqual(yuva, "HAREZMI_BASIC_AUTH_2")
        self.assertEqual(len(parola), 20)
        metin = self.env.read_text(encoding="utf-8")
        self.assertIn(f"HAREZMI_BASIC_AUTH_2=test1 {KACISLI}", metin)
        # Konteynere giden değer tek $'lı olmalı: dosyada ikiye katlanmış durur.
        satir = [s for s in metin.splitlines() if s.startswith("HAREZMI_BASIC_AUTH_2=")][0]
        self.assertEqual(satir.split(" ", 1)[1], KACISLI)
        self.assertEqual(satir.count("$$"), OZET.count("$"))
        # Düz metin parola dosyaya yazılmamalı.
        self.assertNotIn(parola, metin)
        # Yönetici hesabı bozulmamalı.
        self.assertIn(f"HAREZMI_BASIC_AUTH=admin {KACISLI}", metin)

    def test_verilen_parola_kullanilir(self):
        _, parola = K.hesap_ekle(self.env, "test1", "Cok-Guclu-Parola-1", None)
        self.assertEqual(parola, "Cok-Guclu-Parola-1")
        self.assertEqual(self.ozet.call_args.args[0], "Cok-Guclu-Parola-1")

    def test_ayni_kullanici_ikinci_kez_eklenmez(self):
        K.hesap_ekle(self.env, "test1", None, None)
        with self.assertRaises(K.HesapHatasi) as baglam:
            K.hesap_ekle(self.env, "test1", None, None)
        self.assertIn("zaten var", str(baglam.exception))

    def test_gecersiz_kullanici_adlari_reddedilir(self):
        for ad in ("Ali", "a", "ali veli", "ali@ornek", "", "x" * 33):
            with self.subTest(ad=ad), self.assertRaises(K.HesapHatasi):
                K.hesap_ekle(self.env, ad, None, None)

    def test_yuvalar_dolunca_ekleme_durur(self):
        for sira in range(1, len(K.YUVA_ADLARI)):
            K.hesap_ekle(self.env, f"test{sira}", None, None)
        kayitlar = K.hesaplar(self.env.read_text(encoding="utf-8").splitlines())
        self.assertEqual(len(kayitlar), len(K.YUVA_ADLARI))
        with self.assertRaises(K.HesapHatasi) as baglam:
            K.hesap_ekle(self.env, "testfazla", None, None)
        self.assertIn("Boş yuva kalmadı", str(baglam.exception))

    def test_env_dosyasi_yoksa_yonlendirir(self):
        with self.assertRaises(K.HesapHatasi) as baglam:
            K.hesap_ekle(Path(self._dizin.name) / "yok.env", "test1", None, None)
        self.assertIn(".env.production.example", str(baglam.exception))

    # --- silme -----------------------------------------------------------
    def test_silme_satiri_yoruma_cevirir_ve_yuvayi_bosaltir(self):
        yuva, _ = K.hesap_ekle(self.env, "test1", None, None)
        self.assertEqual(K.hesap_sil(self.env, "test1"), yuva)

        satirlar = self.env.read_text(encoding="utf-8").splitlines()
        self.assertIn(f"# {yuva}=", satirlar)
        self.assertEqual([ad for _, ad in K.hesaplar(satirlar)], ["admin"])
        # Boşalan yuva yeniden kullanılabilir.
        self.assertEqual(K.hesap_ekle(self.env, "test2", None, None)[0], yuva)

    def test_olmayan_hesabi_silmek_hata_verir(self):
        with self.assertRaises(K.HesapHatasi):
            K.hesap_sil(self.env, "yokboyle")

    # --- yazma hijyeni ---------------------------------------------------
    def test_dosya_sonunda_tek_satir_sonu_kalir(self):
        K.hesap_ekle(self.env, "test1", None, None)
        veri = self.env.read_bytes()
        self.assertTrue(veri.endswith(b"\n"))
        self.assertNotIn(b"\r", veri)
        self.assertFalse(veri.endswith(b"\n\n"))

    def test_gecici_dosya_birakmaz(self):
        K.hesap_ekle(self.env, "test1", None, None)
        artanlar = [
            p.name
            for p in Path(self._dizin.name).iterdir()
            if p.name.startswith(".env.") and p.name.endswith(".tmp")
        ]
        self.assertEqual(artanlar, [])


class GercekOzetTestleri(unittest.TestCase):
    """Hash üretimi gerçekten bcrypt biçiminde mi (modül/ikili varsa)?"""

    def test_bcrypt_ozeti_bicimi(self):
        try:
            ozet = K.bcrypt_ozeti("deneme-parolasi")
        except K.HesapHatasi as hata:
            self.skipTest(f"bcrypt üretilemedi: {hata}")
        self.assertTrue(ozet.startswith("$2a$") or ozet.startswith("$2b$"), ozet)
        self.assertEqual(len(ozet), 60)
        self.assertTrue(ozet.isascii())
        self.assertNotIn("\n", ozet)


if __name__ == "__main__":
    unittest.main()
