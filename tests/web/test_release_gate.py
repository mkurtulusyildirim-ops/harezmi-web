"""Yayın kapısı: uygunluk kaydı belgesi, standart sınıflandırması ve motor doğrulamaları.

Bu test üç şeyi birden denetler:
1. `UYGUNLIK_KAYDI.md` kaynakla (standart kataloğu + modül belgeleri) birebir aynı;
   yani belge elle değiştirilmiş veya kaynak değişip belge yenilenmemiş olamaz.
2. Belgelenen her hesap motorunun kaynak dosyası ve doğrulama testi gerçekten var;
   motorun ilgili standartları katalogda sınıflandırılmış ve boşta değil.
3. Hiçbir modül belgesi katalogda bulunmayan (belirsiz) standart iddia etmiyor.
"""
import importlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app import module_docs as D, module_docs_data as DD, registry as R
from backend.app import reporting_bridge as RB
from backend.app.main import app as web_app
from backend.core import standart_katalogu as K
from backend.core import uygunluk_kaydi as UK
from backend.core.reporting.uzman_rapor_motoru import UzmanRaporMotoru
from core.reporting.pdf_registry import pdf_uret, pdf_uretici_listesi
from fastapi.testclient import TestClient

BELGE = ROOT / UK.KAYIT_ADI
# Çift kodlanmış (mojibake) metin işaretleri: kutu çizim karakterleri ve Ã/Ô/¤.
BOZUK_ISARETLER = "\u251c\u2514\u2500\u2502\u253c\u2534\u00c3\u00d4\u00a4\u256c"


def _bolum(metin, numara):
    """`## <numara>.` başlığı ile bir sonraki `## ` başlığı arasındaki satırları verir."""
    satirlar = metin.splitlines()
    bas = None
    for i, satir in enumerate(satirlar):
        if satir.startswith(f"## {numara}."):
            bas = i + 1
            break
    if bas is None:
        raise AssertionError(f"Uygunluk kaydında '## {numara}.' bölümü yok")
    son = len(satirlar)
    for i in range(bas, len(satirlar)):
        if satirlar[i].startswith("## "):
            son = i
            break
    return satirlar[bas:son]


def _tablo_satirlari(satirlar):
    """Bölümdeki markdown tablo gövdesini hücre listelerine çevirir."""
    hucreler = []
    for satir in satirlar:
        if not satir.startswith("|") or set(satir) <= set("|- "):
            continue
        parcalar = [p.strip() for p in satir.strip().strip("|").split("|")]
        hucreler.append(parcalar)
    return hucreler[1:]  # başlık satırını at


class BelgeKaynagiTestleri(unittest.TestCase):
    def setUp(self):
        self.assertTrue(BELGE.exists(), f"{UK.KAYIT_ADI} yok; `python backend/core/uygunluk_kaydi.py` çalıştırın")
        self.metin = BELGE.read_text(encoding="utf-8")

    def test_belge_kaynakla_ayni(self):
        """Belge, üreticinin çıktısıyla birebir aynı olmalı (elle düzenleme yasak)."""
        self.assertEqual(
            self.metin, UK.metin_uret(),
            "UYGUNLIK_KAYDI.md kaynakla uyuşmuyor; `python backend/core/uygunluk_kaydi.py` ile yenileyin",
        )

    def test_uretim_deterministik(self):
        self.assertEqual(UK.metin_uret(), UK.metin_uret())

    def test_standart_tablosu_katalogla_ayni(self):
        """Bölüm 2 tablosu, standart kataloğunun tamamını aynı sırayla içermeli."""
        satirlar = _tablo_satirlari(_bolum(self.metin, 2))
        belge = [(s[0], s[1], s[2], s[3]) for s in satirlar]
        katalog = [(k["kod"], k["baski"], k["durum_etiket"], k["kapsam"]) for k in K.katalog()]
        self.assertEqual(belge, katalog)
        self.assertEqual(len({k["kod"] for k in K.katalog()}), len(K.katalog()),
                         "Katalogda aynı görünen kod birden fazla kez var (çift kodlama artığı)")

    def test_kapsam_disi_yetenekler_listelenmis(self):
        satirlar = _tablo_satirlari(_bolum(self.metin, 5))
        basliklar = {s[0] for s in satirlar}
        for kalem in K.kapsam_disi_listesi():
            with self.subTest(baslik=kalem["baslik"]):
                self.assertIn(kalem["baslik"], basliklar)

    def test_yayin_komutu_belgede(self):
        self.assertIn('python -m unittest discover -s tests\\web -p "test_*.py"', self.metin)
        self.assertIn("python -m unittest tests.web.test_release_gate -v", self.metin)

    def test_mojibake_yok(self):
        for ad, metin in (("UYGUNLIK_KAYDI.md", self.metin),
                          ("standart_katalogu", str(K.katalog())),
                          ("module_docs_data", str(DD.AILELER) + str(DD.ARACLAR) + str(DD.MODUL_EK))):
            with self.subTest(kaynak=ad):
                kalan = sorted({c for c in metin if c in BOZUK_ISARETLER})
                self.assertEqual(kalan, [], f"{ad} içinde bozuk kodlama işareti var: {kalan}")



class MotorUygunlukTestleri(unittest.TestCase):
    """Belgelenen motorların kodu, testi ve standart dayanağı gerçekten var mı?"""

    @classmethod
    def setUpClass(cls):
        R.load()
        cls.katalog = {k["kod"]: k for k in K.katalog()}
        cls.metin = BELGE.read_text(encoding="utf-8")

    def test_kaynak_dosyalari_var(self):
        for motor in UK.MOTORLAR:
            with self.subTest(motor=motor["motor"]):
                self.assertTrue((ROOT / motor["dosya"]).is_file(), f'{motor["dosya"]} yok')

    def test_dogrulama_testleri_var_ve_calisir(self):
        for motor in UK.MOTORLAR:
            with self.subTest(motor=motor["motor"]):
                modul_yolu, sinif_adi = motor["test"].rsplit(".", 1)
                modul = importlib.import_module(modul_yolu)
                sinif = getattr(modul, sinif_adi)
                self.assertTrue(issubclass(sinif, unittest.TestCase))
                adet = sum(1 for _ in unittest.defaultTestLoader.loadTestsFromTestCase(sinif))
                self.assertGreater(adet, 0)

    def test_modul_ve_sekme_baglantisi(self):
        for motor in UK.MOTORLAR:
            with self.subTest(motor=motor["motor"]):
                hedef = motor["modul"]
                if hedef.startswith("sekme "):
                    self.assertIn(int(hedef.split()[1]), R.TABS)
                    continue
                self.assertIn(hedef, R.ITEMS, f"{hedef} kayıtlı modül değil")
                belge = D.belge(R.ITEMS[hedef]["tab"], hedef)
                self.assertTrue(belge["yontem"])
                self.assertTrue(belge["formuller"])
                self.assertTrue(belge["standartlar"])

    def test_motor_standartlari_siniflandirilmis(self):
        for motor in UK.MOTORLAR:
            durumlar = []
            for kod in motor["standartlar"]:
                with self.subTest(motor=motor["motor"], kod=kod):
                    self.assertIn(kod, self.katalog, f"{kod} katalogda yok")
                durumlar.append(self.katalog[kod]["durum"])
            with self.subTest(motor=motor["motor"]):
                self.assertNotIn("kapsam_disi", durumlar)
                self.assertNotIn("belirsiz", durumlar)
                self.assertTrue({"uygulanir", "kismi"} & set(durumlar),
                                "motorun hiçbir standardı kodda uygulanmıyor")

    def test_motor_tablosu_belgede(self):
        satirlar = _tablo_satirlari(_bolum(self.metin, 4))
        motorlar = {s[0] for s in satirlar}
        for motor in UK.MOTORLAR:
            with self.subTest(motor=motor["motor"]):
                self.assertIn(motor["motor"], motorlar)

    def test_her_sekme_belgeye_girmis(self):
        satirlar = _tablo_satirlari(_bolum(self.metin, 3))
        belge_sekmeleri = {int(s[0]): s for s in satirlar}
        self.assertEqual(sorted(belge_sekmeleri), sorted(R.TABS))
        for tab in R.TABS:
            with self.subTest(tab=tab):
                satir = belge_sekmeleri[tab]
                self.assertEqual(satir[1], R.TABS[tab])
                self.assertGreater(int(satir[3]), 0, f"{tab}: formül yok")
                self.assertGreater(int(satir[4]), 0, f"{tab}: standart yok")
                self.assertNotIn("belirsiz", satir[5])


class StandartSiniflandirmaTestleri(unittest.TestCase):
    """Modül belgeleri katalogda olmayan standart iddia edemez (belirsiz yasak)."""

    def test_belirsiz_standart_yok(self):
        R.load()
        self.assertEqual(D.dogrula(), [])
        for bilgi in D.ozet():
            belge = D.belge(bilgi["tab"])
            with self.subTest(sekme=bilgi["tab"]):
                self.assertEqual(belge["standart_ozeti"].get("belirsiz", 0), 0)
            for anahtar in bilgi["moduller"]:
                modul_belgesi = D.belge(bilgi["tab"], anahtar)
                with self.subTest(sekme=bilgi["tab"], modul=anahtar):
                    self.assertEqual(modul_belgesi["standart_ozeti"].get("belirsiz", 0), 0)

    def test_katalog_kodlari_benzersiz(self):
        """Çift kodlanmış (mojibake) kopya kayıtlar katalogda yer alamaz."""
        kodlar = [k["kod"] for k in K.katalog()]
        self.assertEqual(len(kodlar), len(set(kodlar)))
        for kod in kodlar:
            with self.subTest(kod=kod):
                self.assertEqual(K.standart_bilgi(kod)["kod"], kod)


class KapsamUcuVeRaporKunyesiTestleri(unittest.TestCase):
    """Kapsam ucu ve rapor künyesi, uygunluk kaydıyla aynı katalogdan beslenir."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(web_app)
        cls.kayitlar = K.katalog()

    def test_kapsam_ucu_katalogla_ayni(self):
        yanit = self.client.get("/api/web/kapsam")
        self.assertEqual(yanit.status_code, 200)
        govde = yanit.json()
        self.assertEqual(govde["motor"], K.MOTOR_SURUMU)
        self.assertEqual(govde["sozlesme"], K.SOZLESME_SURUMU)
        self.assertEqual(govde["belge_turu"], K.BELGE_TURU_UYARISI)
        self.assertEqual(govde["standartlar"], self.kayitlar)
        self.assertEqual(govde["kapsam_disi"], K.kapsam_disi_listesi())
        self.assertEqual(sum(govde["ozet"].values()), len(self.kayitlar))
        self.assertEqual(govde["ozet"].get("belirsiz", 0), 0)

    def test_rapor_kunyesi_katalogu_tasir(self):
        ozet = UzmanRaporMotoru._standart_ozeti()
        self.assertNotEqual(ozet, "Belirtilmedi")
        beklenen = [f'{k["kod"]} ({k["baski"]})' for k in self.kayitlar
                    if k["durum"] == "uygulanir" and k["baski"]]
        self.assertEqual(ozet.split("; "), beklenen)
        for kod in K.kapsam_disi_listesi():
            with self.subTest(kapsam_disi=kod["baslik"]):
                self.assertNotIn(kod["baslik"], ozet)

    def test_kunye_satirlari_kapsam_disi_standardi_yazmaz(self):
        satirlar = dict(K.kunye_satirlari(("TS 825", "TS EN 1717", "TS EN 378-1")))
        self.assertIn(f"Harezmi MEK motor v{K.MOTOR_SURUMU}", satirlar["Hesap motoru"])
        self.assertIn("TS 825 (2024)", satirlar["Standart baskıları"])
        self.assertNotIn("TS EN 1717", satirlar["Standart baskıları"])
        self.assertNotIn("TS EN 378-1", satirlar["Standart baskıları"])
        self.assertEqual(satirlar["Belge türü"], K.BELGE_TURU_UYARISI)


class MotorRaporZinciriTestleri(unittest.TestCase):
    """Uygunluk kaydındaki her motor modülü bir uzman PDF üreticisine bağlı olmalı.

    Zincir: ``UYGUNLIK_KAYDI.md`` motoru -> modül anahtarı -> ``REPORT_KEYS`` eşlemesi
    -> ``pdf_registry`` üreticisi. Katalogda yeni bir motor belgelenip rapor bağı
    kurulmazsa bu sınıf kırmızıya döner; böylece "hesapladım ama belge yok" durumu
    sessizce yayına çıkamaz.
    """

    @classmethod
    def setUpClass(cls):
        cls.moduller = [m for m in UK.MOTORLAR
                        if not str(m["modul"]).startswith("sekme")]
        cls.ureticiler = set(pdf_uretici_listesi())

    def test_her_motor_modulu_uzman_ureticiye_bagli(self):
        self.assertTrue(self.moduller, "Uygunluk kaydında modül bazlı motor yok")
        for motor in self.moduller:
            with self.subTest(motor=motor["motor"]):
                anahtar = RB.report_key(motor["modul"])
                self.assertIsNotNone(anahtar, f"{motor['modul']} için PDF anahtarı yok")
                self.assertIn(anahtar, self.ureticiler)

    def test_uzman_ureticileri_gecerli_pdf_uretir(self):
        with tempfile.TemporaryDirectory() as klasor:
            for motor in self.moduller:
                with self.subTest(motor=motor["motor"]):
                    anahtar = RB.report_key(motor["modul"])
                    yol = Path(klasor) / f"{anahtar}.pdf"
                    pdf_uret(
                        anahtar,
                        proje_adi="Yayın Kapısı",
                        muhendis="Test Mühendisi",
                        oda_sicil="12345",
                        girdi_dict={"kapı": 1},
                        sonuc_dict={"kapı": 1},
                        cikti_yolu=str(yol),
                    )
                    veri = yol.read_bytes()
                    self.assertTrue(veri.startswith(b"%PDF"), anahtar)
                    self.assertGreater(len(veri), 2000, anahtar)
