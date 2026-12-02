"""Hesap çekirdeği masaüstü GUI'sinden bağımsız olmalı.

``backend/app/calculations`` altındaki tüm modüller saf Python olmalıdır: Qt
(PySide/PyQt) veya tkinter gibi masaüstü GUI kütüphaneleri import edilemez.
Bu test hem kaynak düzeyinde (AST) hem de çalışma zamanında (sys.modules)
bu bağımsızlığı doğrular; web sürümü böylece masaüstü kurulumu olmadan
çalışabilir.
"""
import ast
import importlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

HESAP_DIZINI = ROOT / "backend" / "app" / "calculations"
YASAK_ON_EKLER = ("pyside", "shiboken", "pyqt", "tkinter")
YENI_MOTORLAR = ("konfor", "aydinlatma", "kanal_agi", "dinamik_enerji")


def _modul_dosyalari():
    return sorted(HESAP_DIZINI.rglob("*.py"))


def _yasak_mi(ad: str) -> bool:
    return ad.split(".")[0].lower().startswith(YASAK_ON_EKLER)


class HesaplamaDizini(unittest.TestCase):
    def test_dosyalar_bulunuyor(self):
        dosyalar = _modul_dosyalari()
        self.assertGreater(len(dosyalar), 10, "Hesap dizini beklenenden küçük")
        adlar = {yol.stem for yol in dosyalar}
        for modul in YENI_MOTORLAR:
            self.assertIn(modul, adlar, f"{modul}.py hesap dizininde yok")

    def test_qt_importu_yasak(self):
        """AST taraması: hiçbir hesap modülü GUI kütüphanesi import etmemeli."""
        ihlaller = []
        for yol in _modul_dosyalari():
            agac = ast.parse(yol.read_text(encoding="utf-8"), filename=str(yol))
            for dugum in ast.walk(agac):
                if isinstance(dugum, ast.Import):
                    adlar = [takma.name for takma in dugum.names]
                elif isinstance(dugum, ast.ImportFrom):
                    adlar = [dugum.module or ""]
                else:
                    continue
                for ad in adlar:
                    if ad and _yasak_mi(ad):
                        ihlaller.append(f"{yol.name}:{dugum.lineno} -> {ad}")
        self.assertEqual(ihlaller, [], "Hesap modülünde GUI importu: " + ", ".join(ihlaller))

    def test_qt_metni_gecmiyor(self):
        """Kaynakta Qt sınıf/anahtar adı kalmamalı (kopyala-yapıştır artığı)."""
        artiklar = []
        for yol in _modul_dosyalari():
            metin = yol.read_text(encoding="utf-8")
            for desen in ("PySide", "PyQt", "QWidget", "QApplication"):
                if desen in metin:
                    artiklar.append(f"{yol.name}: {desen}")
        self.assertEqual(artiklar, [], "Qt artığı bulundu: " + ", ".join(artiklar))

    def test_motorlar_qt_yuklemeden_import_edilir(self):
        """Çalışma zamanı kanıtı: modüller import edildiğinde sys.modules'ta Qt yok."""
        for modul in YENI_MOTORLAR:
            with self.subTest(modul=modul):
                importlib.import_module(f"backend.app.calculations.{modul}")
        yuklenen = [ad for ad in sys.modules if ad.split(".")[0].lower().startswith(YASAK_ON_EKLER)]
        self.assertEqual(yuklenen, [], "Qt modülleri yüklendi: " + ", ".join(sorted(yuklenen)))

    def test_motorlar_saf_hesap_doner(self):
        """Motorlar G/Ç (dosya/ağ) yapmadan sonuç sözlüğü döndürmeli."""
        konfor = importlib.import_module("backend.app.calculations.konfor")
        aydinlatma = importlib.import_module("backend.app.calculations.aydinlatma")
        kanal = importlib.import_module("backend.app.calculations.kanal_agi")
        enerji = importlib.import_module("backend.app.calculations.dinamik_enerji")
        for sonuc in (konfor.pmv_ppd_hesapla(), aydinlatma.lumen_yontemi(),
                      kanal.paralel_dal_dengeleme(), enerji.saatlik_enerji()):
            self.assertIsInstance(sonuc, dict)
            self.assertTrue(sonuc.get("notlar"), "Hesap notları boş")


if __name__ == "__main__":
    unittest.main(verbosity=2)
