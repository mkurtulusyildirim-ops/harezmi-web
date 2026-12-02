"""Konfor (ISO 7730), aydınlatma (EN 12464-1), kanal ağı ve 5R1C enerji motorları.

Testler yalnızca kamuya açık fonksiyonları kullanır ve sonuçları standart
bağıntılarla / analitik çözümlerle karşılaştırır. Amaç: web sürümünün
masaüstünden bağımsız hesap çekirdeğinin fiziksel olarak doğru kalması.
"""
import math
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# Kayıt defteri masaüstü hesap paketlerini `core.*` adıyla yükler; bu yüzden
# backend dizini de arama yolunda olmalı (uygulama açılışında aynı düzen kurulur).
sys.path.insert(0, str(ROOT / "backend"))

from backend.app import registry as R
from backend.app.calculations import aydinlatma as A, dinamik_enerji as E
from backend.app.calculations import kanal_agi as N, konfor as K


class KonforTestleri(unittest.TestCase):
    """ISO 7730 Ek A-D bağıntıları ve kategori değerlendirmesi."""

    def test_iso_7730_referans_ornegi(self):
        """ISO 7730 Ek D örneği: 22 °C, 0.5 clo, 1.2 met, %60 RH → PMV ≈ -0.75."""
        sonuc = K.pmv_ppd_hesapla(22, 22, 0.10, 60, 1.2, 0.5)
        self.assertAlmostEqual(sonuc["pmv"], -0.75, delta=0.03)
        self.assertAlmostEqual(sonuc["ppd"], 17.0, delta=0.5)
        self.assertGreater(sonuc["cl_giysi_yuzey_sicakligi_c"], 22)

    def test_ppd_minimumu_pmv_sifirinda(self):
        """PPD eğrisi PMV=0 civarında en az %5 olmalı (ISO 7730 bağıntısı)."""
        en_iyi = min((K.pmv_ppd_hesapla(t, t, 0.10, 50, 1.2, 0.5)["ppd"]
                     for t in [x / 10 for x in range(200, 280)]))
        self.assertAlmostEqual(en_iyi, 5.0, delta=0.2)

    def test_pmv_sicaklikla_artar(self):
        seri = [K.pmv_ppd_hesapla(t, t, 0.10, 50, 1.2, 0.5)["pmv"] for t in range(19, 29)]
        self.assertEqual(seri, sorted(seri), "PMV sıcaklıkla tek düze artmalı")
        self.assertLess(seri[0], 0)
        self.assertGreater(seri[-1], 0)

    def test_isinim_sicakligi_pmv_dusurur(self):
        """Yüksek ortalama ışınım sıcaklığı serin havayı dengeler (PMV artar)."""
        taban = K.pmv_ppd_hesapla(21, 21, 0.10, 50, 1.2, 0.5)["pmv"]
        isinimli = K.pmv_ppd_hesapla(21, 27, 0.10, 50, 1.2, 0.5)["pmv"]
        self.assertGreater(isinimli, taban)

    def test_kategori_sinirlari(self):
        """Kategori A/B/C eşikleri ISO 7730 Tablo A.1 ile uyumlu olmalı."""
        self.assertEqual(K.KATEGORILER["A"], {"pmv": 0.20, "ppd": 6.0, "dr": 10.0})
        self.assertEqual(K.KATEGORILER["B"], {"pmv": 0.50, "ppd": 10.0, "dr": 20.0})
        self.assertEqual(K.KATEGORILER["C"], {"pmv": 0.70, "ppd": 15.0, "dr": 30.0})
        serin = K.pmv_ppd_hesapla(22, 22, 0.10, 60, 1.2, 0.5)
        self.assertEqual(serin["kategori_saglanan"], "D")
        self.assertFalse(serin["uygun"])
        ilik = K.pmv_ppd_hesapla(25, 25, 0.10, 50, 1.2, 0.5)
        self.assertEqual(ilik["kategori_saglanan"], "A")
        self.assertTrue(ilik["uygun"])
        gevsek = K.pmv_ppd_hesapla(25, 25, 0.10, 50, 1.2, 0.5, kategori="A")
        self.assertEqual(gevsek["kategori_hedef"], "A")

    def test_hava_akimi_rahatsizligi(self):
        """DR: 0.05 m/s altı sıfır, hız arttıkça artar, 20 °C altında raporlanmaz."""
        self.assertEqual(K.pmv_ppd_hesapla(24, 24, 0.05, 50)["dr"], 0.0)
        yavas = K.pmv_ppd_hesapla(24, 24, 0.15, 50)["dr"]
        hizli = K.pmv_ppd_hesapla(24, 24, 0.40, 50)["dr"]
        self.assertGreater(hizli, yavas)
        self.assertEqual(K.pmv_ppd_hesapla(18, 18, 0.30, 50)["dr"], 0.0)

    def test_gecersiz_girdiler(self):
        for kwargs in ({"giysi_clo": 2.5}, {"metabolizma_met": 0.5},
                       {"hava_hizi_ms": 1.5}, {"bagil_nem_yuzde": 0.5}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    K.pmv_ppd_hesapla(**kwargs)


class AydinlatmaTestleri(unittest.TestCase):
    """EN 12464-1 lümen yöntemi: oda endeksi, UF, armatür adedi, yerleşim."""

    def hesapla(self, **kwargs):
        return A.lumen_yontemi(**kwargs)

    def test_oda_endeksi_ve_uf_bagintilari(self):
        sonuc = self.hesapla(uzunluk_m=6, genislik_m=4, tavan_yuksekligi_m=3.0,
                             calisma_duzlemi_m=0.8)
        alan = 6 * 4
        h_m = 3.0 - 0.8
        self.assertAlmostEqual(sonuc["oda_endeksi"], round(alan / (h_m * 10), 3), places=3)
        self.assertGreaterEqual(sonuc["kullanma_faktoru"], 0.25)
        self.assertLessEqual(sonuc["kullanma_faktoru"], 1.20)

    def test_armatur_adedi_ve_saglanan_aydinlik(self):
        sonuc = self.hesapla()
        alan = sonuc["alan_m2"]
        beklenen = math.ceil(sonuc["hedef_aydinlik_lx"] * alan /
                             (sonuc["armatura_isik_akisi_lm"] * sonuc["kullanma_faktoru"]
                              * sonuc["bakim_faktoru"]))
        self.assertEqual(sonuc["armatura_adet"], beklenen)
        saglanan = (sonuc["armatura_adet"] * sonuc["armatura_isik_akisi_lm"]
                    * sonuc["kullanma_faktoru"] * sonuc["bakim_faktoru"] / alan)
        self.assertAlmostEqual(sonuc["saglanan_aydinlik_lx"], saglanan, delta=1.0)
        self.assertGreaterEqual(sonuc["saglanan_aydinlik_lx"], sonuc["hedef_aydinlik_lx"])
        self.assertTrue(sonuc["uygun"])
        self.assertAlmostEqual(sonuc["guc_yogunlugu_w_m2"],
                               round(sonuc["armatura_adet"] * sonuc["armatura_gucu_w"] / alan, 2),
                               places=2)

    def test_armatur_sayisi_elle_verilebilir(self):
        taban = self.hesapla()
        elle = self.hesapla(armatura_sayisi=2 * taban["armatura_adet"])
        self.assertEqual(elle["armatura_adet"], 2 * taban["armatura_adet"])
        self.assertAlmostEqual(elle["saglanan_aydinlik_lx"],
                               2 * taban["saglanan_aydinlik_lx"], delta=2.0)

    def test_yerlesim_izgarasi_armatur_sayisini_kapar(self):
        sonuc = self.hesapla(uzunluk_m=12, genislik_m=7)
        self.assertGreaterEqual(sonuc["yerlesim_satir"] * sonuc["yerlesim_kolon"],
                                sonuc["armatura_adet"])
        h_m = 3.0 - 0.8
        self.assertLessEqual(sonuc["aralik_uzunluk_m"], 1.5 * h_m + 1e-9)
        self.assertLessEqual(sonuc["aralik_genislik_m"], 1.5 * h_m + 1e-9)

    def test_mahal_tipi_hedefleri(self):
        koridor = self.hesapla(mahal_tipi="Koridor / dolaşım alanı")
        self.assertEqual(koridor["hedef_aydinlik_lx"], 100)
        self.assertEqual(koridor["hedef_ugr"], 25)
        self.assertEqual(koridor["hedef_ra"], 40)
        ofis = self.hesapla()
        self.assertEqual(ofis["hedef_aydinlik_lx"], 500)
        self.assertTrue(ofis["ugr_hesaplanmadi"])

    def test_koyu_tavan_daha_cok_armatur_ister(self):
        acik = self.hesapla(tavan_yansima=0.70, duvar_yansima=0.50)
        koyu = self.hesapla(tavan_yansima=0.30, duvar_yansima=0.30)
        self.assertLessEqual(koyu["kullanma_faktoru"], acik["kullanma_faktoru"])
        self.assertGreaterEqual(koyu["armatura_adet"], acik["armatura_adet"])

    def test_gecersiz_girdiler(self):
        with self.assertRaises(ValueError):
            self.hesapla(uzunluk_m=0)
        with self.assertRaises(ValueError):
            self.hesapla(bakim_faktoru=0.01)
        with self.assertRaises(ValueError):
            self.hesapla(armatura_isik_akisi_lm=0)


class KanalAgiTestleri(unittest.TestCase):
    """Paralel dal hidroliği: kütle korunumu, eşit basınç, damper ve fan noktası."""

    def setUp(self):
        self.sonuc = N.paralel_dal_dengeleme()
        self.dallar = self.sonuc["dallar"]

    def test_kutle_korunumu(self):
        toplam = sum(d["hesaplanan_debi_m3h"] for d in self.dallar)
        self.assertAlmostEqual(toplam, self.sonuc["toplam_debi_m3h"], delta=1.0)
        tasarim = sum(d["tasarim_debi_m3h"] for d in self.dallar)
        self.assertAlmostEqual(tasarim, self.sonuc["toplam_debi_m3h"], delta=1.0)

    def test_paralel_dallarda_basinc_esit(self):
        basinc = {d["basinc_kaybi_pa"] for d in self.dallar}
        self.assertEqual(len(basinc), 1, f"Δp eşit değil: {basinc}")
        self.assertAlmostEqual(basinc.pop(), self.sonuc["ortak_basinc_kaybi_pa"], places=1)

    def test_dusuk_direncli_dal_fazla_debi_alir(self):
        """315 mm dal, 250 mm dala göre daha fazla debi çeker (aynı tasarım debisi)."""
        debiler = {d["cap_mm"]: d["hesaplanan_debi_m3h"] for d in self.dallar}
        self.assertGreater(debiler[315.0], debiler[250.0])
        for d in self.dallar:
            beklenen = 1 if d["hesaplanan_debi_m3h"] > d["tasarim_debi_m3h"] else -1
            self.assertEqual(beklenen, 1 if d["sapma_yuzde"] >= 0 else -1)

    def test_damper_kaybi_ve_zeta_tutarliligi(self):
        rho = N.HAVA_YOGUNLUGU
        for d in self.dallar:
            alan = math.pi * (d["cap_mm"] / 1000.0) ** 2 / 4.0
            hiz = d["hesaplanan_debi_m3h"] / 3600.0 / alan
            self.assertAlmostEqual(d["hiz_ms"], hiz, delta=0.02)
            if d["gerekli_damper_pa"] > 0:
                zeta = d["gerekli_damper_pa"] / (0.5 * rho * hiz ** 2)
                self.assertAlmostEqual(d["gerekli_zeta"], zeta, delta=0.03)
            else:
                self.assertEqual(d["gerekli_zeta"], 0.0)

    def test_dengeleme_gerekli_bayragi(self):
        en_buyuk = max(d["gerekli_damper_pa"] for d in self.dallar)
        self.assertEqual(self.sonuc["en_buyuk_damper_pa"], round(en_buyuk, 1))
        self.assertEqual(self.sonuc["dengeleme_gerekli"], en_buyuk > 5.0)

    def test_fan_calisma_noktasi_iki_egriyi_de_saglar(self):
        sonuc = self.sonuc
        q = sonuc["fan_calisma_debi_m3h"] / 3600.0
        k = sonuc["sistem_katsayisi"]
        self.assertAlmostEqual(sonuc["fan_calisma_basinc_pa"], k * q ** 2, delta=0.5)
        a, b = 90.0, (90.0 - 60.0) / (3000.0 / 3600.0)
        self.assertAlmostEqual(k * q ** 2, a - b * q, delta=0.5)
        self.assertAlmostEqual(sonuc["fan_tasarim_debi_orani_yuzde"],
                               q * 3600.0 / sonuc["toplam_debi_m3h"] * 100.0, delta=0.2)

    def test_ozdes_dallar_dengede(self):
        """Aynı çap/uzunluktaki iki dal debiyi eşit paylaşır, damper gerekmez."""
        dallar = [N.KanalDali(ad="A", debi_m3h=1000, cap_mm=250, uzunluk_m=15, dirsek_adet=2),
                  N.KanalDali(ad="B", debi_m3h=1000, cap_mm=250, uzunluk_m=15, dirsek_adet=2)]
        sonuc = N.paralel_dal_dengeleme(2000, dallar, fan_debi_m3h=2000,
                                        fan_basinc_pa=45, fan_kapali_basinc_pa=70)
        debiler = [d["hesaplanan_debi_m3h"] for d in sonuc["dallar"]]
        self.assertAlmostEqual(debiler[0], 1000.0, delta=1.0)
        self.assertAlmostEqual(debiler[1], 1000.0, delta=1.0)
        self.assertEqual(sonuc["en_buyuk_damper_pa"], 0.0)
        self.assertFalse(sonuc["dengeleme_gerekli"])

    def test_surtunme_katsayisi(self):
        """Haaland: λ çapa göre azalır, laminer rejimde 64/Re geçerli."""
        self.assertAlmostEqual(N.surtunme_katsayisi(1000, 200), 0.064, places=4)
        buyuk = N.surtunme_katsayisi(1.2e5, 315)
        kucuk = N.surtunme_katsayisi(1.2e5, 160)
        self.assertLess(buyuk, kucuk)
        self.assertTrue(0.01 < buyuk < 0.04)
        with self.assertRaises(ValueError):
            N.surtunme_katsayisi(0, 200)

    def test_gecersiz_toplam_debi(self):
        with self.assertRaises(ValueError):
            N.paralel_dal_dengeleme(0)


class DinamikEnerjiTestleri(unittest.TestCase):
    """5R1C saatlik çekirdek: analitik kararlı durum ve enerji korunumu."""

    SABIT_IKLIM = dict(kis_tasarim_c=0.0, yaz_tasarim_c=0.0,
                       yillik_ortalama_c=0.0, mevsim_genlik_k=0.0)

    def kosu(self, iklim=None, gunes=0.0, **kwargs):
        parametre = dict(alan_m2=100.0, hacim_m3=260.0, opak_alan_m2=120.0,
                         opak_u_w_m2k=0.45, pencere_alan_m2=25.0, pencere_u_w_m2k=1.6,
                         hava_degisim_1h=0.6, ic_kazanc_w_m2=0.0, gunes_faktoru=0.0)
        parametre.update(kwargs)
        with mock.patch.object(E, "_iklim", lambda _sehir: dict(iklim or self.SABIT_IKLIM)), \
                mock.patch.object(E, "_gunes", lambda *_a, **_k: gunes):
            return E.saatlik_enerji(sehir="TEST", **parametre)

    @staticmethod
    def esdeger_iletkenlik(sonuc):
        """5R1C ağının dış havaya eşdeğer iletkenliği (W/K).

        Hava düğümünden dışarı: H_ve (havalandırma) + yüzey üzerinden H_tr_w
        ile kütle dalı (H_tr_ms seri H_tr_em) paralel, H_tr_is ile seri.
        """
        kutle_dali = 1.0 / (1.0 / sonuc["h_tr_ms"] + 1.0 / sonuc["h_tr_em"])
        yuzey = sonuc["h_tr_w"] + kutle_dali
        return sonuc["h_ve"] + 1.0 / (1.0 / sonuc["h_tr_is"] + 1.0 / yuzey)

    def test_sabit_sicaklikta_isitma_analitik_cozumle_uyusur(self):
        """Dış hava 0 °C sabit: ısıtma yükü H_eş·ΔT·8760 olmalı."""
        sonuc = self.kosu(isitma_set_c=21.0, sogutma_set_c=99.0)
        beklenen_w_k = self.esdeger_iletkenlik(sonuc)
        gerceklesen_w_k = sonuc["isitma_kwh"] * 1000.0 / (21.0 * 8760.0)
        self.assertAlmostEqual(gerceklesen_w_k, beklenen_w_k, delta=0.02 * beklenen_w_k)
        # Günlük ±3 K salınım nedeniyle tepe yük ortalama yükün biraz üzerindedir.
        tepe = sonuc["tepe_isitma_w"]
        self.assertGreater(tepe, 0.95 * 21.0 * beklenen_w_k)
        self.assertLess(tepe, 1.25 * 21.0 * beklenen_w_k)
        self.assertEqual(sonuc["sogutma_kwh"], 0.0)

    def test_sabit_yuksek_sicaklikta_sogutma(self):
        iklim = dict(kis_tasarim_c=30.0, yaz_tasarim_c=30.0,
                     yillik_ortalama_c=30.0, mevsim_genlik_k=0.0)
        sonuc = self.kosu(iklim=iklim, isitma_set_c=-99.0, sogutma_set_c=26.0)
        beklenen_w_k = self.esdeger_iletkenlik(sonuc)
        gerceklesen_w_k = sonuc["sogutma_kwh"] * 1000.0 / (4.0 * 8760.0)
        self.assertAlmostEqual(gerceklesen_w_k, beklenen_w_k, delta=0.02 * beklenen_w_k)
        # Serbest salınım set noktasını aşıyor (soğutma devrede) ama dış havayı geçmiyor.
        self.assertGreater(sonuc["serbest_seri_max_c"], 26.0)
        self.assertLess(sonuc["serbest_seri_max_c"], 30.5)
        self.assertGreater(sonuc["tepe_sogutma_w"], 0.0)

    def test_aylik_toplam_yillik_toplami_verir(self):
        sonuc = self.kosu()
        self.assertEqual(len(sonuc["aylik"]), 12)
        self.assertEqual([a["ay"] for a in sonuc["aylik"]], list(range(1, 13)))
        self.assertAlmostEqual(sum(a["isitma_kwh"] for a in sonuc["aylik"]),
                               sonuc["isitma_kwh"], delta=3.0)
        self.assertAlmostEqual(sum(a["sogutma_kwh"] for a in sonuc["aylik"]),
                               sonuc["sogutma_kwh"], delta=3.0)
        self.assertTrue(all(-30.0 < a["dis_ort_c"] < 45.0 for a in sonuc["aylik"]))

    def test_yalitim_isi_ihtiyacini_azaltir(self):
        zayif = self.kosu(opak_u_w_m2k=0.90, pencere_u_w_m2k=2.6)
        iyi = self.kosu(opak_u_w_m2k=0.20, pencere_u_w_m2k=1.0)
        self.assertGreater(zayif["isitma_kwh"], iyi["isitma_kwh"])
        self.assertGreater(self.esdeger_iletkenlik(zayif), self.esdeger_iletkenlik(iyi))

    def test_set_noktasi_yuk_artirir(self):
        dusuk = self.kosu(isitma_set_c=20.0, sogutma_set_c=99.0)
        yuksek = self.kosu(isitma_set_c=24.0, sogutma_set_c=99.0)
        self.assertGreater(yuksek["isitma_kwh"], dusuk["isitma_kwh"])
        self.assertAlmostEqual(yuksek["isitma_kwh"] / dusuk["isitma_kwh"], 24.0 / 20.0,
                               delta=0.05)

    def test_gercek_iklim_ve_gunes(self):
        """Referans iklim/güneş verisiyle İstanbul ve Erzurum makul aralıkta kalmalı."""
        ist = E.saatlik_enerji(sehir="İSTANBUL")
        erz = E.saatlik_enerji(sehir="ERZURUM")
        self.assertTrue(20.0 < ist["isitma_kwh_m2"] < 120.0, ist["isitma_kwh_m2"])
        self.assertGreater(erz["isitma_kwh_m2"], ist["isitma_kwh_m2"])
        self.assertEqual(len(ist["ornek_gun_sicaklik"]), 48)
        self.assertLess(ist["serbest_seri_min_c"], ist["serbest_seri_max_c"])
        self.assertIn("5R1C", ist["model"])

    def test_hesap_suresi_makul(self):
        baslangic = time.perf_counter()
        self.kosu()
        self.assertLess(time.perf_counter() - baslangic, 2.0, "Saatlik çözüm çok yavaş")

    def test_gecersiz_girdiler(self):
        with self.assertRaises(ValueError):
            self.kosu(alan_m2=0)
        with self.assertRaises(ValueError):
            self.kosu(hava_degisim_1h=-1)
        with self.assertRaises(ValueError):
            self.kosu(opak_alan_m2=5000, opak_u_w_m2k=2.0)


class RegistryKaydiTestleri(unittest.TestCase):
    """Yeni motorlar kayıt defterine doğru sekme ve imzayla girmeli."""

    @classmethod
    def setUpClass(cls):
        R.load()

    def test_modul_kayitlari(self):
        beklenen = {"konfor-pmv_ppd": 3, "aydinlatma-lumen": 20,
                    "hava-paralel_dal": 4, "enerji-saatlik_5r1c": 13}
        for anahtar, sekme in beklenen.items():
            with self.subTest(modul=anahtar):
                self.assertIn(anahtar, R.ITEMS)
                oge = R.ITEMS[anahtar]
                self.assertEqual(oge["tab"], sekme)
                self.assertTrue(oge["label"])
                self.assertTrue(oge["description"])
                self.assertIn(sekme, R.TABS)

    def test_kayit_hatasi_yok(self):
        ilgili = [e for e in R.ERRORS if any(k in e["module"] for k in
                                            ("konfor", "aydinlatma", "kanal", "enerji"))]
        self.assertEqual(ilgili, [])

    def test_semalar_uretilebilir(self):
        for anahtar in ("konfor-pmv_ppd", "aydinlatma-lumen",
                        "hava-paralel_dal", "enerji-saatlik_5r1c"):
            with self.subTest(modul=anahtar):
                sema = R.ITEMS[anahtar]["model"].model_json_schema()
                self.assertTrue(sema.get("properties"), anahtar)


class Ts825UyumTestleri(unittest.TestCase):
    """Ana U hesabı motoru, TS 825 limitlerini rapor motoruyla aynı tablodan almalı."""

    @classmethod
    def setUpClass(cls):
        from data.references import u_referans as U
        from backend.app.routers import sekme1 as S1
        cls.U = U
        cls.S1 = S1

    def _istek(self, bilesen_tipi, u_hedef=0.50):
        """Hedef U değerini verecek tek katmanlı (λ=1 W/mK) bileşen isteği üretir."""
        d_cm = round(100.0 * (1.0 / u_hedef - (0.13 + 0.04)), 4)
        return self.S1.HesapRequest(
            proje_adi="TS825", sehir="İSTANBUL", bilesen_tipi=bilesen_tipi, kod="T1",
            katmanlar=[{"kod": "TEST", "d_cm": d_cm, "lamda": 1.0}],
            saydamlar=[])

    def test_bilesen_anahtari_eslesmesi(self):
        eslesme = {
            "1- Dış Duvar (Rsi: 0.13, Rse: 0.04)": "duvar",
            "3- Isıtılmayan Hacme Komşu Duvar": "duvar",
            "5- Dış Hava ile Temas Eden Çatı/Tavan": "cati",
            "6- Havalandırılan Çatı Altı Tavan": "cati",
            "8- Isıtılmayan Hacim Üstü Döşeme (Bodrum Tavanı)": "taban",
            "10- Toprağa Oturan Taban/Döşeme": "taban",
            "Bilinmeyen bileşen": "duvar",
        }
        for ad, beklenen in eslesme.items():
            with self.subTest(bilesen=ad):
                self.assertEqual(self.S1._ts825_bilesen_anahtari(ad), beklenen)

    def test_limit_rapor_motoruyla_ayni_kaynaktan(self):
        for sehir in ("İSTANBUL", "ANKARA", "ERZURUM", "ANTALYA"):
            bolge = self.U.bolge_getir(sehir)
            for tip in ("duvar", "cati", "taban"):
                with self.subTest(sehir=sehir, tip=tip):
                    self.assertEqual(
                        self.S1.u_referans.ts825_limit_getir(bolge, tip),
                        self.U.TS825_LIMITLER[bolge][tip])

    def test_cati_duvardan_siki_denetlenir(self):
        """İstanbul (2. bölge): çatı 0.40, duvar 0.60 — aynı U değeri farklı sonuç verir."""
        duvar = self.S1.thermal_result(self._istek("1- Dış Duvar"))
        cati = self.S1.thermal_result(self._istek("5- Dış Hava ile Temas Eden Çatı/Tavan"))
        self.assertEqual(duvar["bolge"], 2)
        self.assertEqual(duvar["limit_tipi"], "duvar")
        self.assertEqual(cati["limit_tipi"], "cati")
        self.assertAlmostEqual(duvar["limit"], self.U.TS825_LIMITLER[2]["duvar"], places=6)
        self.assertAlmostEqual(cati["limit"], self.U.TS825_LIMITLER[2]["cati"], places=6)
        self.assertAlmostEqual(duvar["u_val"], cati["u_val"], delta=1e-6)
        u = duvar["u_val"]
        self.assertEqual(duvar["ts825_uygun"], u <= duvar["limit"])
        self.assertEqual(cati["ts825_uygun"], u <= cati["limit"])
        if self.U.TS825_LIMITLER[2]["cati"] < u <= self.U.TS825_LIMITLER[2]["duvar"]:
            self.assertTrue(duvar["ts825_uygun"])
            self.assertFalse(cati["ts825_uygun"])

    def test_taban_limiti_uygulanir(self):
        taban = self.S1.thermal_result(
            self._istek("10- Toprağa Oturan Taban/Döşeme", u_hedef=0.48))
        self.assertEqual(taban["limit_tipi"], "taban")
        self.assertAlmostEqual(taban["limit"], self.U.TS825_LIMITLER[2]["taban"], places=6)
        self.assertEqual(taban["ts825_uygun"], taban["u_val"] <= 0.50)


if __name__ == "__main__":
    unittest.main(verbosity=2)
