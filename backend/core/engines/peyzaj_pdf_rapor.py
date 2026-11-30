# core/engines/peyzaj_pdf_rapor.py
"""
Peyzaj Hidroforu - Uzman Muhendislik PDF Raporu.

ReportLab kullanir. Havuz PDF stili ile uyumludur.
Tum metinler Turkce karakter desteklidir (DejaVuSans).

Kullanim:
    from core.engines.peyzaj_pdf_rapor import PeyzajPdfRapor
    rapor = PeyzajPdfRapor(
        proje_adi="Ornek Peyzaj",
        proje_konum="Marmara",
        rapor_no="PEY-001",
        hazirlayan="Muhendis Adi",
    )
    rapor.tum_bolumleri_ekle(sonuc, girdi, bitkiler, zonlar)
    rapor.kaydet("peyzaj_rapor.pdf")

Standartlar:
- TS EN 12484-1/2/3
- ASABE/ICC 802-2014
- ICC GG127-14
- DIN 1988
- FAO-56
"""

from __future__ import annotations

import os
import logging
from datetime import datetime
from typing import List, Tuple, Optional, Dict, Any, Union

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)


# ============================================================
# RENK PALETI (Havuz PDF ile uyumlu)
# ============================================================
RENK_LACIVERT = colors.HexColor("#0B3D91")
RENK_KOYU_MAVI = colors.HexColor("#1E3A8A")
RENK_ACIK_MAVI = colors.HexColor("#DBEAFE")
RENK_ACIK_GRI = colors.HexColor("#F5F5F5")
RENK_ORTA_GRI = colors.HexColor("#CCCCCC")
RENK_METIN = colors.HexColor("#1A1A1A")
RENK_SOLUK = colors.HexColor("#666666")

RENK_UYARI_BG = colors.HexColor("#FFF3CD")
RENK_UYARI_BORDER = colors.HexColor("#FFC107")
RENK_UYARI_METIN = colors.HexColor("#856404")

RENK_HATA_BG = colors.HexColor("#F8D7DA")
RENK_HATA_BORDER = colors.HexColor("#DC3545")
RENK_HATA_METIN = colors.HexColor("#721C24")

RENK_BASARI_BG = colors.HexColor("#D1FAE5")
RENK_BASARI_BORDER = colors.HexColor("#10B981")
RENK_BASARI_METIN = colors.HexColor("#065F46")

RENK_FORMUL_BG = colors.HexColor("#EFF6FF")
RENK_FORMUL_BORDER = colors.HexColor("#93C5FD")


# ============================================================
# FONT KAYDI (TURKCE KARAKTERLER)
# ============================================================
def _font_kaydet() -> Tuple[str, str]:
    """Tam Unicode destekli font kaydeder (Turkce + ozel karakterler).

    Oncelik sirasi:
    1) ReportLab'in Vera fontu (tam Latin Extended-A)
    2) ReportLab'in DejaVu fontu (varsa)
    3) Windows Arial (bazi glyph sorunlari olabilir)
    4) Helvetica (son care)
    """
    import reportlab
    rl_path = os.path.dirname(reportlab.__file__)
    fonts_dir = os.path.join(rl_path, "fonts")

    # 1) ReportLab Vera (tam Latin Extended-A - Turkce icin ideal)
    vera = os.path.join(fonts_dir, "Vera.ttf")
    vera_bd = os.path.join(fonts_dir, "VeraBd.ttf")
    vera_it = os.path.join(fonts_dir, "VeraIt.ttf")
    vera_bi = os.path.join(fonts_dir, "VeraBI.ttf")

    if os.path.exists(vera):
        try:
            pdfmetrics.registerFont(TTFont("PeyzajFont", vera))
            if os.path.exists(vera_bd):
                pdfmetrics.registerFont(TTFont("PeyzajFont-Bold", vera_bd))
                if os.path.exists(vera_it):
                    pdfmetrics.registerFont(TTFont("PeyzajFont-Italic", vera_it))
                if os.path.exists(vera_bi):
                    pdfmetrics.registerFont(TTFont("PeyzajFont-BoldItalic", vera_bi))
                from reportlab.pdfbase.pdfmetrics import registerFontFamily
                registerFontFamily(
                    "PeyzajFont",
                    normal="PeyzajFont",
                    bold="PeyzajFont-Bold",
                    italic="PeyzajFont-Italic" if os.path.exists(vera_it) else "PeyzajFont",
                    boldItalic="PeyzajFont-BoldItalic" if os.path.exists(vera_bi) else "PeyzajFont-Bold",
                )
                logger.info(f"Vera Sans + Bold kaydedildi: {vera}")
                return ("PeyzajFont", "PeyzajFont-Bold")
            logger.info(f"Vera kaydedildi (bold yok): {vera}")
            return ("PeyzajFont", "PeyzajFont")
        except Exception as e:
            logger.warning(f"Vera kaydi basarisiz: {e}")

    # 2) DejaVu (varsa)
    for fname, boldname in [("DejaVuSans.ttf", "DejaVuSans-Bold.ttf")]:
        dejavu = os.path.join(fonts_dir, fname)
        if os.path.exists(dejavu):
            try:
                pdfmetrics.registerFont(TTFont("PeyzajFont", dejavu))
                bd = os.path.join(fonts_dir, boldname)
                if os.path.exists(bd):
                    pdfmetrics.registerFont(TTFont("PeyzajFont-Bold", bd))
                    from reportlab.pdfbase.pdfmetrics import registerFontFamily
                    registerFontFamily(
                        "PeyzajFont",
                        normal="PeyzajFont",
                        bold="PeyzajFont-Bold",
                        italic="PeyzajFont",
                        boldItalic="PeyzajFont-Bold",
                    )
                    logger.info("DejaVu Sans + Bold kaydedildi")
                    return ("PeyzajFont", "PeyzajFont-Bold")
                return ("PeyzajFont", "PeyzajFont")
            except Exception as e:
                logger.warning(f"DejaVu kaydi basarisiz: {e}")

    # 3) Windows sistem fontu
    adaylar = [
        (r"C:\\Windows\\Fonts\\arial.ttf", r"C:\\Windows\\Fonts\\arialbd.ttf"),
        (r"C:\\Windows\\Fonts\\segoeui.ttf", r"C:\\Windows\\Fonts\\segoeuib.ttf"),
        (r"C:\\Windows\\Fonts\\calibri.ttf", r"C:\\Windows\\Fonts\\calibrib.ttf"),
    ]
    for normal_yol, bold_yol in adaylar:
        if os.path.exists(normal_yol):
            try:
                pdfmetrics.registerFont(TTFont("PeyzajFont", normal_yol))
                if os.path.exists(bold_yol):
                    pdfmetrics.registerFont(TTFont("PeyzajFont-Bold", bold_yol))
                    from reportlab.pdfbase.pdfmetrics import registerFontFamily
                    registerFontFamily(
                        "PeyzajFont",
                        normal="PeyzajFont",
                        bold="PeyzajFont-Bold",
                        italic="PeyzajFont",
                        boldItalic="PeyzajFont-Bold",
                    )
                    logger.info(f"Font kaydedildi: {normal_yol} + Bold")
                    return ("PeyzajFont", "PeyzajFont-Bold")
                return ("PeyzajFont", "PeyzajFont")
            except Exception as e:
                logger.warning(f"Font hatasi ({normal_yol}): {e}")

    # 4) Son care
    logger.warning("Uygun font bulunamadi, Helvetica kullanilacak")
    return (FONT_NORMAL, FONT_BOLD)


FONT_NORMAL, FONT_BOLD = _font_kaydet()


# ============================================================
# ANA SINIF
# ============================================================
class PeyzajPdfRapor:
    """Uzman muhendislik seviyesinde peyzaj hidrofor PDF raporu."""

    def __init__(
        self,
        proje_adi: str = "Peyzaj Sulama Projesi",
        proje_konum: str = "",
        rapor_no: str = "",
        hazirlayan: str = "Harezmi Jarvis",
    ):
        self.proje_adi = proje_adi
        self.proje_konum = proje_konum
        self.rapor_no = rapor_no or self._rapor_no_uret()
        self.hazirlayan = hazirlayan
        self.tarih = datetime.now()

        # Icerik tamponlari
        self._story: List[Any] = []

    @staticmethod
    def _rapor_no_uret() -> str:
        return f"PEY-{datetime.now():%Y%m%d-%H%M%S}"

    # =========================================================
    # ANA GIRIS: Tum bolumleri ekle
    # =========================================================
    def tum_bolumleri_ekle(
        self,
        sonuc: Any,
        girdi: Any,
        bitkiler: List[Any],
        zonlar: List[Any],
    ) -> None:
        """Hesap sonucundan tum rapor bolumlerini olusturur."""
        # Sayfa 1: Kunye + Standartlar
        self._bolum_kunye(sonuc, girdi)
        self._bolum_standartlar()
        self._bolum_su_ihtiyaci(sonuc, bitkiler)
        self._bolum_sprinkler(sonuc, zonlar)
        self._bolum_zon_analizi(sonuc, zonlar)
        self._bolum_hidrolik(sonuc, zonlar)
        self._bolum_pompa(sonuc)
        self._bolum_denetimler(sonuc)
        self._bolum_yorum(sonuc, girdi)
        self._bolum_imza()
        self._bolum_ekler()

    # =========================================================
    # 1. KUNYE
    # =========================================================
    def _bolum_kunye(self, sonuc: Any, girdi: Any) -> None:
        self._story.append(self._baslik("PEYZAJ HİDROFOR HESAP RAPORU"))
        self._story.append(self._alt_baslik(
            "TS EN 12484 / ASABE ICC 802 / DIN 1988 / FAO-56 Uyumlu"
        ))
        self._story.append(Spacer(1, 6 * mm))

        standart = "TS EN 12484 / ASABE ICC 802"
        meta = [
            ["Proje Adı:", self.proje_adi, "Rapor No:", self.rapor_no],
            ["Proje Konumu:", self.proje_konum or "-", "Tarih:",
             self.tarih.strftime("%d.%m.%Y %H:%M")],
            ["Hazırlayan:", self.hazirlayan, "Tasarım Ayı:",
             str(getattr(girdi, "ay", "-"))],
            ["Su Kaynağı:", getattr(girdi, "su_kaynagi", "-"),
             "Çek Valf:", "VAR" if getattr(girdi, "cekvalf_var", False) else "YOK"],
        ]
        self._story.append(self._meta_tablo(meta))
        self._story.append(Spacer(1, 6 * mm))

    # =========================================================
    # 2. STANDARTLAR
    # =========================================================
    def _bolum_standartlar(self) -> None:
        self._story.append(self._bolum_basligi("1. TASARIM STANDARTLARI"))

        satirlar = [
            ["Standart", "Kapsam", "Uygulama Alanı"],
            ["TS EN 12484-1", "Otomatik sulama sistemleri - Tasarım",
             "Zonlama, boru yerleşimi"],
            ["TS EN 12484-2", "Boru ve fittings",
             "Hidrolik hesap"],
            ["TS EN 12484-3", "Kontrolcü ve vana",
             "Sistem otomasyonu"],
            ["ASABE/ICC 802", "Sprinkler performans",
             "Sprinkler seçimi, yoğunluk"],
            ["ICC GG127-14", "Sulama tasarım kodu",
             "Geri akış koruması"],
            ["DIN 1988", "Hidrofor basınç ayarları",
             "Pompa seçimi"],
            ["FAO-56", "Evapotranspirasyon",
             "Bitki su ihtiyacı"],
        ]
        self._story.append(self._genel_tablo(satirlar, [30*mm, 75*mm, 65*mm]))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 3. SU IHTIYACI
    # =========================================================
    def _bolum_su_ihtiyaci(self, sonuc: Any, bitkiler: List[Any]) -> None:
        self._story.append(self._bolum_basligi("2. BİTKİ SU İHTİYACI (FAO-56)"))

        # Formul kutusu
        formuller = [
            "ETc  = ET0  x  Kc              (bitki su tüketimi, mm/gün)",
            "Net  = ETc  x  (1 - yağış%)    (net su ihtiyacı, mm/gün)",
            "Brüt = Net / Ea              (brüt su ihtiyacı, mm/gün)",
            "V    = Brüt  x  Alan / 1000    (günlük su hacmi, m3/gün)",
        ]
        self._story.append(self._formul_kutusu(formuller))
        self._story.append(Spacer(1, 4 * mm))

        # Ozet tablo
        satirlar = [
            ["Parametre", "Değer", "Birim"],
            ["Referans ET0",
             f"{getattr(sonuc, 'toplam_et0_mm_gun', 0):.2f}", "mm/gün"],
            ["Ağırlıklı ETc",
             f"{getattr(sonuc, 'toplam_etc_mm_gun', 0):.2f}", "mm/gün"],
            ["Net su ihtiyacı",
             f"{getattr(sonuc, 'toplam_net_ihtiyac_mm_gun', 0):.2f}", "mm/gün"],
            ["Brüt su ihtiyacı",
             f"{getattr(sonuc, 'toplam_brut_ihtiyac_mm_gun', 0):.2f}", "mm/gün"],
            ["<b>Günlük su hacmi</b>",
             f"<b>{getattr(sonuc, 'toplam_su_ihtiyaci_m3_gun', 0):.2f}</b>",
             "<b>m3/gün</b>"],
        ]
        self._story.append(self._genel_tablo(satirlar, [70*mm, 50*mm, 50*mm]))
        self._story.append(Spacer(1, 4 * mm))

        # Bitki detay tablo
        if bitkiler:
            self._story.append(self._kucuk_baslik("Bitki Alanları Detayı"))
            detay = [["#", "Bitki Tipi", "Alan (m2)", "Dönem", "Kc"]]
            for i, b in enumerate(bitkiler, 1):
                detay.append([
                    str(i),
                    self._bitki_ad(getattr(b, "bitki_tipi", "")),
                    f"{getattr(b, 'alan_m2', 0):.1f}",
                    getattr(b, "donem", "mid"),
                    f"{self._kc_al(getattr(b, 'bitki_tipi', ''), getattr(b, 'donem', 'mid')):.2f}",
                ])
            self._story.append(self._genel_tablo(
                detay, [12*mm, 55*mm, 35*mm, 30*mm, 38*mm]
            ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 4. SPRINKLER VE YOGUNLUK
    # =========================================================
    def _bolum_sprinkler(self, sonuc: Any, zonlar: List[Any]) -> None:
        self._story.append(self._bolum_basligi(
            "3. SPRİNKELER SEÇİMİ VE YAĞIŞ YOĞUNLUĞU"
        ))

        formuller = [
            "q = Kd  x  P^x                    (sprinkler debisi, l/sa)",
            "i = q  x  katsayı / (S1  x  S2)    (yağış yoğunluğu, mm/sa)",
            "Kontrol: i <= toprak infiltrasyonu",
        ]
        self._story.append(self._formul_kutusu(formuller))
        self._story.append(Spacer(1, 4 * mm))

        # Ilk zon icin sprinkler bilgisi
        if zonlar:
            z0 = zonlar[0]
            sp_kod = getattr(z0, "sprinkler_kod", "")
            sp = self._sprinkler_bilgi(sp_kod)
            if sp:
                satirlar = [
                    ["Özellik", "Değer"],
                    ["Sprinkler Modeli", sp.get("ad", sp_kod)],
                    ["Tip", sp.get("tip", "-")],
                    ["Kd katsayısı", f"{sp.get('kd_katsayi', 0):.1f}"],
                    ["Basınç üssü (x)", f"{sp.get('x_us', 0.5):.2f}"],
                    ["Çalışma basıncı", f"{sp.get('p_calisma_bar', 0):.1f} bar"],
                    ["Çalışma debisi", f"{sp.get('q_l_saat', 0):.0f} l/sa"],
                    ["Atış yarıçapı", f"{sp.get('atis_yaricap_m', 0):.1f} m"],
                ]
                self._story.append(self._genel_tablo(
                    satirlar, [60*mm, 60*mm]
                ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 5. ZON ANALIZI
    # =========================================================
    def _bolum_zon_analizi(self, sonuc: Any, zonlar: List[Any]) -> None:
        self._story.append(self._bolum_basligi("4. ZON ANALİZİ VE DEBİ"))

        satirlar = [[
            "Zon", "Bitki", "Alan (m2)", "Sprinkler", "Adet",
            "Q (m3/sa)", "Yoğunluk (mm/sa)",
        ]]
        zon_detay = getattr(sonuc, "zonlar", []) or []
        for i, z in enumerate(zonlar, 1):
            det = zon_detay[i-1] if i-1 < len(zon_detay) else {}
            satirlar.append([
                str(i),
                self._bitki_ad(getattr(z, "bitki_tipi", ""))[:12],
                f"{getattr(z, 'alan_m2', 0):.1f}",
                self._sprinkler_kisa(getattr(z, "sprinkler_kod", "")),
                str(getattr(z, "sprinkler_adet", 0)),
                f"{det.get('q_zon_m3_saat', 0):.2f}",
                f"{det.get('yogunluk_mm_saat', 0):.2f}",
            ])

        self._story.append(self._genel_tablo(
            satirlar,
            [12*mm, 30*mm, 22*mm, 40*mm, 15*mm, 25*mm, 26*mm],
        ))
        self._story.append(Spacer(1, 4 * mm))

        # Toplam
        toplam_q = getattr(sonuc, "toplam_debi_m3_saat", 0)
        toplam_spr = getattr(sonuc, "toplam_sprinkler", 0)
        self._story.append(Paragraph(
            f"<b>Toplam sprinkler sayısı:</b> {toplam_spr} adet &nbsp; | &nbsp; "
            f"<b>Emniyetli sistem debisi:</b> {toplam_q:.2f} m3/saat",
            self._govde_stil(),
        ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 6. HIDROLIK HESAP
    # =========================================================
    def _bolum_hidrolik(self, sonuc: Any, zonlar: List[Any]) -> None:
        self._story.append(self._bolum_basligi(
            "5. HİDROLİK HESAP (Kritik Hat)"
        ))

        formuller = [
            "Darcy-Weisbach:  h_f = f  x  (L/D)  x  v^2/(2g)",
            "Reynolds:        Re = v*D / nu",
            "Swamee-Jain:     f = 0.25 / [log10(epsilon/3.7D + 5.74/Re0*9)]^2",
            "Yerel kayıp:     h_z = Sum-zeta  x  v^2/(2g)",
            "HMT (toplam):    H = Hgeo + J + Pr + 5 m",
        ]
        self._story.append(self._formul_kutusu(formuller))
        self._story.append(Spacer(1, 4 * mm))

        kritik_zon = getattr(sonuc, "kritik_zon_no", 1)
        satirlar = [
            ["Parametre", "Sembol", "Değer", "Birim"],
            ["Kritik hat uzunluğu", "L",
             f"{self._zone_uzunluk(zonlar, kritik_zon):.1f}", "m"],
            ["Geometrik yükseklik", "Hgeo",
             f"{getattr(sonuc, 'hgeo_m', 0):.2f}", "m"],
            ["Sürtünme kaybı", "h_f",
             f"{getattr(sonuc, 'surtunme_kaybi_m', 0):.3f}", "m"],
            ["Yerel kayıplar", "h_z",
             f"{getattr(sonuc, 'yerel_kayip_m', 0):.3f}", "m"],
            ["Kalan basınç (Pr)", "Pr",
             f"{getattr(sonuc, 'kalan_basinc_m', 0):.2f}", "m"],
            ["<b>Toplam HMT</b>", "<b>H</b>",
             f"<b>{getattr(sonuc, 'hmt_m', 0):.2f}</b>", "<b>mSS</b>"],
        ]
        self._story.append(self._genel_tablo(
            satirlar, [55*mm, 20*mm, 45*mm, 50*mm]
        ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 7. POMPA
    # =========================================================
    def _bolum_pompa(self, sonuc: Any) -> None:
        self._story.append(self._bolum_basligi("6. HİDROFOR SEÇİM SONUCU"))

        satirlar = [
            ["Parametre", "Değer", "Birim"],
            ["<b>Pompa debisi</b>",
             f"<b>{getattr(sonuc, 'pompa_debi_m3_saat', 0):.2f}</b>",
             "<b>m3/saat</b>"],
            ["Pompa basıncı",
             f"{getattr(sonuc, 'pompa_basinc_m', 0):.2f}", "mSS"],
            ["<b>Pompa basıncı</b>",
             f"<b>{getattr(sonuc, 'pompa_basinc_bar', 0):.2f}</b>",
             "<b>bar</b>"],
            ["Devreye girme",
             f"{getattr(sonuc, 'devreye_girme_bar', 0):.2f}", "bar"],
            ["Devreden çıkma",
             f"{getattr(sonuc, 'devreden_cikma_bar', 0):.2f}", "bar"],
        ]
        self._story.append(self._genel_tablo(
            satirlar, [70*mm, 50*mm, 50*mm]
        ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 8. DENETIMLER
    # =========================================================
    def _bolum_denetimler(self, sonuc: Any) -> None:
        self._story.append(self._bolum_basligi("7. DENETİMLER VE UYARILAR"))

        uyarilar = getattr(sonuc, "uyarilar", []) or []

        if not uyarilar:
            self._story.append(self._durum_kutusu(
                "OK", "Tüm denetimler başarılı",
                "Sistem hidrolik ve standart sınırları içindedir."
            ))
        else:
            for u in uyarilar:
                seviye = u.get("seviye", "BILGI")
                mesaj = u.get("mesaj", "")
                oneri = u.get("oneri", "")
                self._story.append(self._durum_kutusu(seviye, mesaj, oneri))
                self._story.append(Spacer(1, 2 * mm))

        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 9. MUHENDISLIK YORUMU
    # =========================================================
    def _bolum_yorum(self, sonuc: Any, girdi: Any) -> None:
        self._story.append(self._bolum_basligi("8. MÜHENDİSLİK YORUMU"))

        paragraflar = self._yorum_uret(sonuc, girdi)
        for p in paragraflar:
            self._story.append(Paragraph(p, self._govde_stil()))
            self._story.append(Spacer(1, 3 * mm))

        self._story.append(Spacer(1, 3 * mm))

    # =========================================================
    # 10. IMZA
    # =========================================================
    def _bolum_imza(self) -> None:
        self._story.append(self._bolum_basligi("9. İMZA VE ONAY"))

        satirlar = [
            ["Hazırlayan", "Kontrol Eden", "Onaylayan"],
            ["", "", ""],  # imza bos satirlar
            ["Ad Soyad:", "Ad Soyad:", "Ad Soyad:"],
            ["Tarih:", "Tarih:", "Tarih:"],
            ["İmza / Kaşe:", "İmza / Kaşe:", "İmza / Kaşe:"],
        ]
        self._story.append(self._genel_tablo(
            satirlar, [56*mm, 56*mm, 56*mm]
        ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # EKLER
    # =========================================================
    def _bolum_ekler(self) -> None:
        self._story.append(PageBreak())
        self._story.append(self._bolum_basligi("EK A: STANDART REFERANSLARI"))

        satirlar = [
            ["Standart", "Madde", "Konu"],
            ["TS EN 12484-1", "Madde 4.2", "Zonlama prensipleri"],
            ["TS EN 12484-2", "Madde 5.1", "Boru boyutlandırma"],
            ["TS EN 12484-3", "Madde 6.3", "Kontrolcü seçimi"],
            ["ASABE/ICC 802", "Madde 3.1", "Sprinkler debi denklemi"],
            ["ASABE/ICC 802", "Madde 5.4", "Mikro sulama basınç limiti (2.8 bar)"],
            ["ICC GG127", "Madde 4.5", "Geri akış koruması"],
            ["DIN 1988", "Madde 10", "Hidrofor basınç ayarları"],
            ["FAO-56", "Bölüm 7", "Kc katsayıları"],
        ]
        self._story.append(self._genel_tablo(
            satirlar, [40*mm, 30*mm, 100*mm]
        ))
        self._story.append(Spacer(1, 6 * mm))

        self._story.append(self._bolum_basligi("EK B: FORMÜL SÖZLÜĞÜ"))
        formuller = [
            "ETc = ET0  x  Kc  ->  bitki su tüketimi",
            "q = Kd  x  P^x  ->  sprinkler debisi",
            "i = q / (S1  x  S2)  ->  yağış yoğunluğu",
            "Re = v * D / nu  ->  Reynolds sayısı",
            "f = Swamee-Jain  ->  sürtünme katsayısı",
            "h_f = f * (L/D) * v^2/(2g)  ->  sürtünme kaybı",
            "h_z = Sum-zeta * v^2/(2g)  ->  yerel kayıplar",
            "HMT = Hgeo + J + Pr + 5m  ->  toplam basınç",
        ]
        self._story.append(self._formul_kutusu(formuller))

    # =========================================================
    # YARDIMCILAR - METIN STILLERI
    # =========================================================
    def _baslik(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "Baslik", fontName=FONT_BOLD, fontSize=18,
            textColor=RENK_LACIVERT, alignment=TA_CENTER,
            spaceAfter=2*mm, leading=22,
        )
        return Paragraph(metin, st)

    def _alt_baslik(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "AltBaslik", fontName=FONT_NORMAL, fontSize=11,
            textColor=RENK_SOLUK, alignment=TA_CENTER,
            spaceAfter=2*mm, leading=14,
        )
        return Paragraph(metin, st)

    def _bolum_basligi(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "Bolum", fontName=FONT_BOLD, fontSize=13,
            textColor=RENK_LACIVERT, alignment=TA_LEFT,
            spaceBefore=4*mm, spaceAfter=3*mm, leading=16,
        )
        return Paragraph(metin, st)

    def _kucuk_baslik(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "KucukBaslik", fontName=FONT_BOLD, fontSize=10,
            textColor=RENK_KOYU_MAVI, alignment=TA_LEFT,
            spaceBefore=2*mm, spaceAfter=2*mm, leading=13,
        )
        return Paragraph(metin, st)

    def _govde_stil(self) -> ParagraphStyle:
        return ParagraphStyle(
            "Govde", fontName=FONT_NORMAL, fontSize=9.5,
            textColor=RENK_METIN, alignment=TA_LEFT,
            leading=13, spaceAfter=2*mm,
        )

    # =========================================================
    # YARDIMCILAR - TABLOLAR
    # =========================================================
    def _meta_tablo(self, satirlar: List[List[str]]) -> Table:
        st_lbl = ParagraphStyle("ML", fontName=FONT_BOLD, fontSize=9, leading=12)
        st_val = ParagraphStyle("MV", fontName=FONT_NORMAL, fontSize=9, leading=12)
        veri = []
        for s in satirlar:
            veri.append([
                Paragraph(s[0], st_lbl), Paragraph(str(s[1]), st_val),
                Paragraph(s[2], st_lbl), Paragraph(str(s[3]), st_val),
            ])
        t = Table(veri, colWidths=[30*mm, 55*mm, 30*mm, 55*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), RENK_ACIK_GRI),
            ("BOX", (0, 0), (-1, -1), 0.5, RENK_ORTA_GRI),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, RENK_ORTA_GRI),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    def _genel_tablo(
        self,
        satirlar: List[List[str]],
        genislikler: List[float],
    ) -> Table:
        st_h = ParagraphStyle("TH", fontName=FONT_BOLD, fontSize=9,
                              textColor=colors.white, leading=12)
        st_c = ParagraphStyle("TC", fontName=FONT_NORMAL, fontSize=9,
                              textColor=RENK_METIN, leading=12)
        st_c_b = ParagraphStyle("TCB", fontName=FONT_BOLD, fontSize=9,
                                textColor=RENK_METIN, leading=12)

        veri = []
        # Baslik satiri
        veri.append([Paragraph(str(h), st_h) for h in satirlar[0]])
        # Diger satirlar
        for s in satirlar[1:]:
            satir = []
            for i, c in enumerate(s):
                if "<b>" in str(c):
                    satir.append(Paragraph(str(c), st_c_b))
                else:
                    satir.append(Paragraph(str(c), st_c))
            veri.append(satir)

        t = Table(veri, colWidths=genislikler, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RENK_LACIVERT),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BOX", (0, 0), (-1, -1), 0.5, RENK_ORTA_GRI),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, RENK_ORTA_GRI),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, RENK_ACIK_GRI]),
        ]))
        return t

    # =========================================================
    # FORMUL KUTUSU
    # =========================================================
    def _formul_kutusu(self, formuller: List[str]) -> Table:
        st = ParagraphStyle(
            "Formul", fontName=FONT_NORMAL, fontSize=8.5,
            textColor=RENK_METIN, leading=12,
        )
        veri = [[Paragraph(f, st)] for f in formuller]
        t = Table(veri, colWidths=[170*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), RENK_FORMUL_BG),
            ("BOX", (0, 0), (-1, -1), 0.8, RENK_FORMUL_BORDER),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    # =========================================================
    # DURUM KUTUSU (Denetim)
    # =========================================================
    def _durum_kutusu(self, seviye: str, mesaj: str, oneri: str = "") -> Table:
        seviye = seviye.upper()
        if seviye == "OK":
            bg, br, mt = RENK_BASARI_BG, RENK_BASARI_BORDER, RENK_BASARI_METIN
            ikon = "OK"
        elif seviye == "UYARI":
            bg, br, mt = RENK_UYARI_BG, RENK_UYARI_BORDER, RENK_UYARI_METIN
            ikon = "UYARI"
        elif seviye == "HATA":
            bg, br, mt = RENK_HATA_BG, RENK_HATA_BORDER, RENK_HATA_METIN
            ikon = "HATA"
        else:
            bg, br, mt = RENK_ACIK_GRI, RENK_ORTA_GRI, RENK_METIN
            ikon = seviye

        st = ParagraphStyle(
            "Durum", fontName=FONT_BOLD, fontSize=9,
            textColor=mt, leading=12,
        )
        st_n = ParagraphStyle(
            "DurumN", fontName=FONT_NORMAL, fontSize=8.5,
            textColor=mt, leading=11,
        )

        icerik = f"[{ikon}] {mesaj}"
        satirlar = [[Paragraph(icerik, st)]]
        if oneri:
            satirlar.append([Paragraph(f"-> {oneri}", st_n)])

        t = Table(satirlar, colWidths=[170*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg),
            ("BOX", (0, 0), (-1, -1), 0.8, br),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    # =========================================================
    # YORUM URETICI
    # =========================================================
    def _yorum_uret(self, sonuc: Any, girdi: Any) -> List[str]:
        p = []

        # P1: Genel ozet
        alan = 0
        for z in getattr(sonuc, "zonlar", []) or []:
            alan += z.get("alan_m2", 0)
        p.append(
            f"Bu rapor, <b>{self.proje_adi}</b> projesi kapsamında "
            f"toplam <b>{alan:.0f} m2</b> peyzaj alanı için hazırlanmıştır. "
            f"Hesap, TS EN 12484 ve ASABE/ICC 802 standartlarına uygun "
            f"olarak, FAO-56 evapotranspirasyon yöntemi ile bitki su "
            f"ihtiyacı üzerinden yapılmıştır."
        )

        # P2: Su ihtiyaci
        su = getattr(sonuc, "toplam_su_ihtiyaci_m3_gun", 0)
        et0 = getattr(sonuc, "toplam_et0_mm_gun", 0)
        p.append(
            f"Tasarım ayı için referans evapotranspirasyon değeri "
            f"<b>ET0 = {et0:.2f} mm/gün</b> olarak alınmıştır. Bu değer "
            f"bitki katsayıları (Kc) ile çarpılarak ağırlıklı ETc "
            f"hesaplanmış, sulama verimi göz önünde bulundurularak "
            f"günlük net su ihtiyacı <b>{su:.2f} m3/gün</b> olarak "
            f"belirlenmiştir."
        )

        # P3: Hidrolik
        hmt = getattr(sonuc, "hmt_m", 0)
        q = getattr(sonuc, "pompa_debi_m3_saat", 0)
        bar = getattr(sonuc, "pompa_basinc_bar", 0)
        p.append(
            f"Hidrolik hesaplamalar Darcy-Weisbach denklemi ve yerel "
            f"kayıp katsayıları (zeta) kullanılarak yapılmıştır. Sistem "
            f"için gerekli pompa debisi <b>Q = {q:.2f} m3/saat</b> ve "
            f"toplam manometrik yükseklik <b>HMT = {hmt:.2f} mSS "
            f"({bar:.2f} bar)</b> olarak hesaplanmıştır."
        )

        # P4: Kritik noktalar (uyarilara gore)
        uyarilar = getattr(sonuc, "uyarilar", []) or []
        kritik = [u for u in uyarilar
                  if u.get("seviye") in ("HATA", "UYARI")]
        if kritik:
            p.append(
                f"<b>Kritik Noktalar:</b> Sistemde "
                f"{len(kritik)} adet kritik durum tespit edilmiştir. "
                f"Bunların öncelik sırasına göre çözülmesi önerilir."
            )
        else:
            p.append(
                "<b>Kritik Nokta:</b> Sistem, hidrolik ve standart "
                "sınırları içinde tasarlanmıştır. Mevcut tasarım "
                "uygulanabilir."
            )

        # P5: Oneri
        p.append(
            "<b>Genel Öneri:</b> Uygulama öncesi zemin etüdü, "
            "sprinkler üretici katalog değerlerinin teyidi ve "
            "yerel su kaynağı basınç ölçümü yapılması önerilir. "
            "Sistemin sezonluk kontrolcü ayarları bitki gelişim "
            "dönemine göre güncellenmelidir."
        )

        return p

    # =========================================================
    # KUCUK YARDIMCILAR
    # =========================================================
    def _bitki_ad(self, kod: str) -> str:
        try:
            from data.references.peyzaj_katalog import BITKI_KATSAYILARI
            return BITKI_KATSAYILARI.get(kod, {}).get("ad", kod)
        except Exception:
            return kod

    def _kc_al(self, bitki: str, donem: str) -> float:
        try:
            from data.references.peyzaj_katalog import kc_degeri
            return kc_degeri(bitki, donem)
        except Exception:
            return 0.70

    def _sprinkler_bilgi(self, kod: str) -> Dict:
        try:
            from data.references.peyzaj_katalog import SPRINKLER_KATALOGU
            return SPRINKLER_KATALOGU.get(kod, {})
        except Exception:
            return {}

    def _sprinkler_kisa(self, kod: str) -> str:
        sp = self._sprinkler_bilgi(kod)
        ad = sp.get("ad", kod)
        return ad[:18] if len(ad) > 18 else ad

    def _zone_uzunluk(self, zonlar: List[Any], zon_no: int) -> float:
        for z in zonlar:
            if getattr(z, "zon_no", 0) == zon_no:
                return getattr(z, "kritik_hat_uzunluk_m", 0)
        return 0

    # =========================================================
    # KAYDET
    # =========================================================
    def kaydet(self, dosya_yolu: str) -> str:
        doc = SimpleDocTemplate(
            dosya_yolu,
            pagesize=A4,
            leftMargin=20 * mm,
            rightMargin=20 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title="Peyzaj Hidrofor Hesap Raporu",
            author=self.hazirlayan,
            subject="TS EN 12484 / ASABE ICC 802 / DIN 1988",
        )
        doc.build(
            self._story,
            onFirstPage=self._sayfa_dekor,
            onLaterPages=self._sayfa_dekor,
        )
        logger.info(f"PDF olusturuldu: {dosya_yolu}")
        return dosya_yolu

    def _sayfa_dekor(self, canvas, doc) -> None:
        """Her sayfada header + footer."""
        canvas.saveState()
        w, h = A4

        # Footer cizgi
        canvas.setStrokeColor(RENK_ORTA_GRI)
        canvas.setLineWidth(0.5)
        canvas.line(20*mm, 12*mm, w - 20*mm, 12*mm)

        # Sol footer
        canvas.setFont(FONT_NORMAL, 7.5)
        canvas.setFillColor(RENK_SOLUK)
        canvas.drawString(
            20*mm, 8*mm,
            f"{self.proje_adi} | Rapor No: {self.rapor_no}"
        )

        # Sag footer
        canvas.drawRightString(
            w - 20*mm, 8*mm,
            f"Sayfa {doc.page}"
        )

        # Ust header (ilk sayfa disinda)
        if doc.page > 1:
            canvas.setFont(FONT_NORMAL, 7.5)
            canvas.setFillColor(RENK_SOLUK)
            canvas.drawString(20*mm, h - 12*mm,
                              "PEYZAJ HİDROFOR HESAP RAPORU")
            canvas.drawRightString(w - 20*mm, h - 12*mm,
                                   self.rapor_no)
            canvas.setStrokeColor(RENK_ORTA_GRI)
            canvas.line(20*mm, h - 14*mm, w - 20*mm, h - 14*mm)

        canvas.restoreState()
