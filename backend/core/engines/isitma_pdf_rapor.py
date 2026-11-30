# core/engines/isitma_pdf_rapor.py
"""
Isitma Boru Capi Hesabi - PDF Rapor Ureticisi.

ReportLab kullanir. Peyzaj PDF stili ile uyumludur.
Tum metinler Turkce karakter desteklidir (Vera Sans).

Kullanim:
    from core.engines.isitma_pdf_rapor import IsitmaPdfRapor
    rapor = IsitmaPdfRapor(
        proje_adi="Ornek Proje",
        hazirlayan="Muhendis Adi",
        girdi_dict={...},
        bolum_detaylari=[...],
        ozet_dict={...},
    )
    rapor.kaydet("isitma_rapor.pdf")

Standartlar:
- TS 1252
- EN 12828
- ASHRAE Handbook
"""

from __future__ import annotations

import os
import logging
from datetime import datetime
from typing import List, Tuple, Optional, Dict, Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)


# ============================================================
# RENK PALETI (Peyzaj PDF ile uyumlu)
# ============================================================
RENK_LACIVERT = colors.HexColor("#0B3D91")
RENK_KOYU_MAVI = colors.HexColor("#1E3A8A")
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
    """ReportLab Vera Sans fontunu kaydeder."""
    try:
        import reportlab
        rl_path = os.path.dirname(reportlab.__file__)
        fonts_dir = os.path.join(rl_path, "fonts")

        vera = os.path.join(fonts_dir, "Vera.ttf")
        vera_bd = os.path.join(fonts_dir, "VeraBd.ttf")
        vera_it = os.path.join(fonts_dir, "VeraIt.ttf")
        vera_bi = os.path.join(fonts_dir, "VeraBI.ttf")

        if os.path.exists(vera):
            pdfmetrics.registerFont(TTFont("IsitmaFont", vera))
            if os.path.exists(vera_bd):
                pdfmetrics.registerFont(TTFont("IsitmaFont-Bold", vera_bd))
                if os.path.exists(vera_it):
                    pdfmetrics.registerFont(TTFont("IsitmaFont-Italic", vera_it))
                if os.path.exists(vera_bi):
                    pdfmetrics.registerFont(TTFont("IsitmaFont-BoldItalic", vera_bi))
                from reportlab.pdfbase.pdfmetrics import registerFontFamily
                registerFontFamily(
                    "IsitmaFont",
                    normal="IsitmaFont",
                    bold="IsitmaFont-Bold",
                    italic="IsitmaFont-Italic" if os.path.exists(vera_it) else "IsitmaFont",
                    boldItalic="IsitmaFont-BoldItalic" if os.path.exists(vera_bi) else "IsitmaFont-Bold",
                )
                logger.info("Vera Sans + Bold kaydedildi")
                return ("IsitmaFont", "IsitmaFont-Bold")
            return ("IsitmaFont", "IsitmaFont")

        # Windows fallback
        for normal_yol, bold_yol in [
            (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
            (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        ]:
            if os.path.exists(normal_yol):
                pdfmetrics.registerFont(TTFont("IsitmaFont", normal_yol))
                if os.path.exists(bold_yol):
                    pdfmetrics.registerFont(TTFont("IsitmaFont-Bold", bold_yol))
                    from reportlab.pdfbase.pdfmetrics import registerFontFamily
                    registerFontFamily(
                        "IsitmaFont",
                        normal="IsitmaFont",
                        bold="IsitmaFont-Bold",
                        italic="IsitmaFont",
                        boldItalic="IsitmaFont-Bold",
                    )
                    return ("IsitmaFont", "IsitmaFont-Bold")
                return ("IsitmaFont", "IsitmaFont")
    except Exception as e:
        logger.warning(f"Font kaydi basarisiz: {e}")

    return ("Helvetica", "Helvetica-Bold")


FONT_NORMAL, FONT_BOLD = _font_kaydet()


# ============================================================
# ANA SINIF
# ============================================================
class IsitmaPdfRapor:
    """Isitma boru capi hesabi icin uzman muhendislik PDF raporu."""

    def __init__(
        self,
        proje_adi: str = "Isitma Projesi",
        hazirlayan: str = "Harezmi Jarvis",
        proje_no: str = "",
    ):
        self.proje_adi = proje_adi
        self.hazirlayan = hazirlayan
        self.proje_no = proje_no or self._proje_no_uret()
        self.tarih = datetime.now()

        self._story: List[Any] = []

    @staticmethod
    def _proje_no_uret() -> str:
        return f"ISI-{datetime.now():%Y%m%d-%H%M%S}"

    # =========================================================
    # ANA GIRIS
    # =========================================================
    def tum_bolumleri_ekle(
        self,
        girdi_dict: Dict[str, Any],
        bolum_detaylari: List[Dict[str, Any]],
        ozet_dict: Dict[str, Any],
        uyarilar: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Tum rapor bolumlerini olustur."""
        self._bolum_kunye(girdi_dict)
        self._bolum_tasarim_kriterleri(girdi_dict)
        self._bolum_bolum_detaylari(bolum_detaylari)
        self._bolum_hidrolik_ozet(ozet_dict)
        self._bolum_denetimler(uyarilar or [], ozet_dict)
        self._bolum_pompa(ozet_dict)
        self._bolum_imza()

    # =========================================================
    # 1. KUNYE
    # =========================================================
    def _bolum_kunye(self, girdi: Dict[str, Any]) -> None:
        self._story.append(self._baslik("ISITMA TESISATI BORU HESAP RAPORU"))
        self._story.append(self._alt_baslik(
            "TS 1252 / EN 12828 / ASHRAE Handbook Uyumlu"
        ))
        self._story.append(Spacer(1, 6 * mm))

        meta = [
            ["Proje Adi:", self.proje_adi, "Rapor No:", self.proje_no],
            ["Hazirlayan:", self.hazirlayan, "Tarih:",
             self.tarih.strftime("%d.%m.%Y %H:%M")],
            ["Akimkan:", girdi.get("akiskan", "-"), "Malzeme:",
             girdi.get("malzeme", "-")],
            ["Delta T:", f"{girdi.get('dt', 0)} K", "V_max:",
             f"{girdi.get('v_max', 0)} m/s"],
        ]
        self._story.append(self._meta_tablo(meta))
        self._story.append(Spacer(1, 6 * mm))

    # =========================================================
    # 2. TASARIM KRITERLERI
    # =========================================================
    def _bolum_tasarim_kriterleri(self, girdi: Dict[str, Any]) -> None:
        self._story.append(self._bolum_basligi("1. TASARIM KRITERLERI"))

        satirlar = [
            ["Parametre", "Deger", "Birim"],
            ["Akimkan tipi", str(girdi.get("akiskan", "-")), "-"],
            ["Boru malzemesi", str(girdi.get("malzeme", "-")), "-"],
            ["Sicaklik farki (Delta T)", f"{girdi.get('dt', 0):.1f}", "K"],
            ["Tavsiye edilen max hiz", f"{girdi.get('v_max', 0):.2f}", "m/s"],
            ["Boru puruzlulugu (epsilon)", f"{girdi.get('epsilon', 0):.3f}", "mm"],
            ["Genel emniyet payi", f"{girdi.get('emniyet', 0):.0f}", "%"],
        ]
        self._story.append(self._genel_tablo(satirlar, [70*mm, 50*mm, 40*mm]))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 3. BOLUM DETAYLARI
    # =========================================================
    def _bolum_bolum_detaylari(self, bolumler: List[Dict[str, Any]]) -> None:
        self._story.append(self._bolum_basligi("2. BOLUM DETAYLARI (Kademeli Hidrolik)"))

        if not bolumler:
            self._story.append(Paragraph(
                "Bolum verisi yok.",
                self._govde_stil(),
            ))
            return

        satirlar = [[
            "No", "DN", "Yuk", "Uzunluk", "Hiz", "Re",
            "h_f", "h_z", "Toplam"
        ]]

        for b in bolumler:
            satirlar.append([
                str(b.get("hat_no", "-")),
                str(b.get("dn", "-")),
                f"{b.get('yuk', 0):.1f} {b.get('birim', '')}",
                f"{b.get('uzunluk', 0):.1f} m",
                f"{b.get('v_gercek', 0):.2f} m/s",
                f"{b.get('Re', 0):.0f}",
                f"{b.get('h_f', 0):.3f} m",
                f"{b.get('h_z', 0):.3f} m",
                f"{b.get('bolum_kayip', 0):.3f} m",
            ])

        kolon_genislik = [10*mm, 14*mm, 24*mm, 22*mm, 20*mm, 20*mm, 20*mm, 20*mm, 20*mm]
        self._story.append(self._genel_tablo(satirlar, kolon_genislik))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 4. HIDROLIK OZET
    # =========================================================
    def _bolum_hidrolik_ozet(self, ozet: Dict[str, Any]) -> None:
        self._story.append(self._bolum_basligi("3. HIDROLIK OZET"))

        satirlar = [
            ["Parametre", "Deger", "Birim"],
            ["Toplam surtunme kaybi", f"{ozet.get('toplam_surtunme', 0):.3f}", "mSS"],
            ["Toplam yerel kayip", f"{ozet.get('toplam_yerel', 0):.3f}", "mSS"],
            ["Boru devresi toplam", f"{ozet.get('net_kayip', 0):.3f}", "mSS"],
            ["Cihaz basinc kayiplari", f"{ozet.get('cihaz_toplam_mss', 0):.3f}", "mSS"],
            ["<b>TOPLAM SISTEM KAYBI</b>",
             f"<b>{ozet.get('toplam_sistem_kayip', 0):.3f}</b>", "<b>mSS</b>"],
            ["Emniyetli tasarim degeri",
             f"{ozet.get('emniyetli_kayip', 0):.3f}", "mSS"],
        ]
        self._story.append(self._genel_tablo(satirlar, [70*mm, 50*mm, 40*mm]))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 5. DENETIMLER
    # =========================================================
    def _bolum_denetimler(
        self,
        uyarilar: List[Dict[str, Any]],
        ozet: Dict[str, Any],
    ) -> None:
        self._story.append(self._bolum_basligi("4. DENETIMLER"))

        if not uyarilar:
            self._story.append(self._durum_kutusu(
                "OK",
                "Tum denetimler basarili",
                "Sistem hidrolik ve standart sinirlari icindedir."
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
    # 6. POMPA SECIMI
    # =========================================================
    def _bolum_pompa(self, ozet: Dict[str, Any]) -> None:
        self._story.append(self._bolum_basligi("5. POMPA SECIMI"))

        pompa_mss = ozet.get("emniyetli_kayip", 0)
        pompa_bar = pompa_mss * 0.0980665

        satirlar = [
            ["Parametre", "Deger", "Birim"],
            ["<b>Gerekli pompa basinci</b>",
             f"<b>{pompa_mss:.2f}</b>", "<b>mSS</b>"],
            ["<b>Gerekli pompa basinci</b>",
             f"<b>{pompa_bar:.3f}</b>", "<b>bar</b>"],
        ]
        self._story.append(self._genel_tablo(satirlar, [70*mm, 50*mm, 40*mm]))
        self._story.append(Spacer(1, 3 * mm))

        self._story.append(Paragraph(
            "NOT: Pompa debi kapasitesi secilirken sistemin toplam debisi "
            "esas alinmalidir. Bu tablodaki kademeli kayiplar sadece en "
            "uzak/kritik cihaz devresinin basinc dusum yolunu gosterir.",
            self._govde_stil(),
        ))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # 7. IMZA
    # =========================================================
    def _bolum_imza(self) -> None:
        self._story.append(self._bolum_basligi("6. IMZA VE ONAY"))

        satirlar = [
            ["Hazirlayan", "Kontrol Eden", "Onaylayan"],
            ["\n\n\n", "\n\n\n", "\n\n\n"],
            ["Ad Soyad:", "Ad Soyad:", "Ad Soyad:"],
            ["Tarih:", "Tarih:", "Tarih:"],
            ["Imza / Kase:", "Imza / Kase:", "Imza / Kase:"],
        ]
        self._story.append(self._genel_tablo(satirlar, [56*mm, 56*mm, 56*mm]))
        self._story.append(Spacer(1, 5 * mm))

    # =========================================================
    # YARDIMCILAR - STILLER
    # =========================================================
    def _baslik(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "Baslik", fontName=FONT_BOLD, fontSize=16,
            textColor=RENK_LACIVERT, alignment=TA_CENTER,
            spaceAfter=2 * mm, leading=20,
        )
        return Paragraph(metin, st)

    def _alt_baslik(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "AltBaslik", fontName=FONT_NORMAL, fontSize=10,
            textColor=RENK_SOLUK, alignment=TA_CENTER,
            spaceAfter=2 * mm, leading=13,
        )
        return Paragraph(metin, st)

    def _bolum_basligi(self, metin: str) -> Paragraph:
        st = ParagraphStyle(
            "Bolum", fontName=FONT_BOLD, fontSize=12,
            textColor=RENK_LACIVERT, alignment=TA_LEFT,
            spaceBefore=4 * mm, spaceAfter=3 * mm, leading=15,
        )
        return Paragraph(metin, st)

    def _govde_stil(self) -> ParagraphStyle:
        return ParagraphStyle(
            "Govde", fontName=FONT_NORMAL, fontSize=9,
            textColor=RENK_METIN, alignment=TA_LEFT, leading=12,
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
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def _genel_tablo(
        self,
        satirlar: List[List[str]],
        genislikler: List[float],
    ) -> Table:
        st_h = ParagraphStyle("TH", fontName=FONT_BOLD, fontSize=9,
                              textColor=colors.white, leading=12)
        st_c = ParagraphStyle("TC", fontName=FONT_NORMAL, fontSize=8.5,
                              textColor=RENK_METIN, leading=11)

        veri = []
        veri.append([Paragraph(str(h), st_h) for h in satirlar[0]])
        for s in satirlar[1:]:
            veri.append([Paragraph(str(c), st_c) for c in s])

        t = Table(veri, colWidths=genislikler, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RENK_LACIVERT),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BOX", (0, 0), (-1, -1), 0.5, RENK_ORTA_GRI),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, RENK_ORTA_GRI),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, RENK_ACIK_GRI]),
        ]))
        return t

    # =========================================================
    # DURUM KUTUSU (Denetim)
    # =========================================================
    def _durum_kutusu(self, seviye: str, mesaj: str, oneri: str = "") -> Table:
        seviye = seviye.upper()
        if seviye == "OK":
            bg, br, mt = RENK_BASARI_BG, RENK_BASARI_BORDER, RENK_BASARI_METIN
        elif seviye == "UYARI":
            bg, br, mt = RENK_UYARI_BG, RENK_UYARI_BORDER, RENK_UYARI_METIN
        elif seviye == "HATA":
            bg, br, mt = RENK_HATA_BG, RENK_HATA_BORDER, RENK_HATA_METIN
        else:
            bg, br, mt = RENK_ACIK_GRI, RENK_ORTA_GRI, RENK_METIN

        st = ParagraphStyle("Durum", fontName=FONT_BOLD, fontSize=9,
                            textColor=mt, leading=12)
        st_n = ParagraphStyle("DurumN", fontName=FONT_NORMAL, fontSize=8.5,
                              textColor=mt, leading=11)

        icerik = f"[{seviye}] {mesaj}"
        satirlar = [[Paragraph(icerik, st)]]
        if oneri:
            satirlar.append([Paragraph(f"-> {oneri}", st_n)])

        t = Table(satirlar, colWidths=[170*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg),
            ("BOX", (0, 0), (-1, -1), 0.8, br),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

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
            title="Isitma Boru Hesap Raporu",
            author=self.hazirlayan,
            subject="TS 1252 / EN 12828 / ASHRAE",
        )
        doc.build(
            self._story,
            onFirstPage=self._sayfa_dekor,
            onLaterPages=self._sayfa_dekor,
        )
        logger.info(f"PDF olusturuldu: {dosya_yolu}")
        return dosya_yolu

    def _sayfa_dekor(self, canvas, doc) -> None:
        """Her sayfada footer."""
        canvas.saveState()
        w, h = A4

        canvas.setStrokeColor(RENK_ORTA_GRI)
        canvas.setLineWidth(0.5)
        canvas.line(20*mm, 12*mm, w - 20*mm, 12*mm)

        canvas.setFont(FONT_NORMAL, 7.5)
        canvas.setFillColor(RENK_SOLUK)
        canvas.drawString(
            20*mm, 8*mm,
            f"{self.proje_adi} | Rapor No: {self.proje_no}"
        )
        canvas.drawRightString(w - 20*mm, 8*mm, f"Sayfa {doc.page}")

        if doc.page > 1:
            canvas.setFont(FONT_NORMAL, 7.5)
            canvas.setFillColor(RENK_SOLUK)
            canvas.drawString(20*mm, h - 12*mm, "ISITMA BORU HESAP RAPORU")
            canvas.drawRightString(w - 20*mm, h - 12*mm, self.proje_no)
            canvas.setStrokeColor(RENK_ORTA_GRI)
            canvas.line(20*mm, h - 14*mm, w - 20*mm, h - 14*mm)

        canvas.restoreState()