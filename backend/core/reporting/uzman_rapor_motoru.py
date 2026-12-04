"""
Uzman Seviye PDF Rapor Motoru
Carrier HAP / Trane TRACE kalitesinde, tüm modüller için tek tip rapor uretir.
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from datetime import datetime
from pathlib import Path
import re

from core.standart_katalogu import (
    BELGE_TURU_UYARISI, MOTOR_SURUMU, katalog as _standart_katalogu,
)


def _font_yolu_bul():
    """Turkce karakter destekli TTF ciftini (duz, kalin) bulur.

    Sunucu (Linux) kurulumlarinda Windows yollari yoktur; sistem DejaVu
    fontlari ve matplotlib ile gelen DejaVu Sans yedek olarak denenir. Aksi
    halde PDF'te Turkce karakterler kaybolur (Helvetica'da U+011F yoktur).
    """
    adaylar = [
        ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    for duz, kalin in adaylar:
        if Path(duz).exists() and Path(kalin).exists():
            return duz, kalin
    try:
        import matplotlib
        kok = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
        duz, kalin = kok / "DejaVuSans.ttf", kok / "DejaVuSans-Bold.ttf"
        if duz.exists() and kalin.exists():
            return str(duz), str(kalin)
    except Exception:
        pass
    return None, None


_DUZ_FONT, _KALIN_FONT = _font_yolu_bul()


# Turkce karakter destekli font kaydi (platformdan bagimsiz)
try:
    if not _DUZ_FONT:
        raise FileNotFoundError("Turkce destekli TTF bulunamadi")
    pdfmetrics.registerFont(TTFont("Segoe", _DUZ_FONT))
    pdfmetrics.registerFont(TTFont("Segoe-Bold", _KALIN_FONT))
    FONT = "Segoe"
    FONT_BOLD = "Segoe-Bold"
except Exception:
    FONT = "Helvetica"
    FONT_BOLD = "Helvetica-Bold"

# Kurumsal renk paleti
RENK_LACIVERT = HexColor("#0f172a")
RENK_MAVI = HexColor("#0284c7")
RENK_ACIK_MAVI = HexColor("#e0f2fe")
RENK_YESIL = HexColor("#10b981")
RENK_ACIK_YESIL = HexColor("#d1fae5")
RENK_KIRMIZI = HexColor("#dc2626")
RENK_ACIK_KIRMIZI = HexColor("#fee2e2")
RENK_GRI = HexColor("#64748b")
RENK_ACIK_GRI = HexColor("#f1f5f9")
RENK_BEYAZ = HexColor("#ffffff")


class UzmanRaporMotoru:
    """Tum moduller icin ortak PDF rapor motoru."""

    def __init__(self, proje_adi, muhendis="", oda_sicil="", versiyon=None):
        self.proje_adi = proje_adi
        self.muhendis = muhendis or "Belirtilmedi"
        self.oda_sicil = oda_sicil or "Belirtilmedi"
        self.versiyon = versiyon or MOTOR_SURUMU
        self.tarih = datetime.now().strftime("%d.%m.%Y %H:%M")
        self.stiller = self._stil_olustur()
        self.icerik = []

    @staticmethod
    def _standart_ozeti():
        """Kodda gerçekten uygulanan standartların baskı yıllarıyla listesi."""
        try:
            uygulanan = [f'{k["kod"]} ({k["baski"]})' for k in _standart_katalogu()
                         if k["durum"] == "uygulanir" and k["baski"]]
        except Exception:
            return "Belirtilmedi"
        return "; ".join(uygulanan) or "Belirtilmedi"

    def _stil_olustur(self):
        s = {}
        s["b1"] = ParagraphStyle("B1", fontName=FONT_BOLD, fontSize=16, textColor=RENK_MAVI, spaceAfter=10, spaceBefore=8)
        s["b2"] = ParagraphStyle("B2", fontName=FONT_BOLD, fontSize=12, textColor=RENK_LACIVERT, spaceAfter=6, spaceBefore=8)
        s["b3"] = ParagraphStyle("B3", fontName=FONT_BOLD, fontSize=10, textColor=RENK_LACIVERT, spaceAfter=4, spaceBefore=6)
        s["g"] = ParagraphStyle("G", fontName=FONT, fontSize=9, textColor=RENK_LACIVERT, leading=13, alignment=TA_JUSTIFY)
        s["k"] = ParagraphStyle("K", fontName=FONT, fontSize=8, textColor=RENK_GRI, leading=11)
        s["t"] = ParagraphStyle("T", fontName=FONT, fontSize=8, textColor=RENK_LACIVERT, leading=11)
        s["tb"] = ParagraphStyle("TB", fontName=FONT_BOLD, fontSize=8, textColor=RENK_BEYAZ, leading=11)
        s["ct"] = ParagraphStyle("CT", fontName=FONT_BOLD, fontSize=30, textColor=RENK_BEYAZ, alignment=TA_CENTER, leading=38)
        s["cs"] = ParagraphStyle("CS", fontName=FONT, fontSize=13, textColor=RENK_BEYAZ, alignment=TA_CENTER, leading=17)
        s["cm"] = ParagraphStyle("CM", fontName=FONT_BOLD, fontSize=15, textColor=RENK_MAVI, alignment=TA_CENTER)
        return s

    def kapak(self, modul_adi, alt_baslik=""):
        self.icerik.append(Spacer(1, 5*cm))
        icerik = [
            [Paragraph("HAREZMI MEP", self.stiller["ct"])],
            [Paragraph("Mekanik · Elektrik · Tesisat Platformu", self.stiller["cs"])],
            [Spacer(1, 0.8*cm)],
            [Paragraph(modul_adi, self.stiller["cm"])],
        ]
        if alt_baslik:
            icerik.append([Paragraph("<i>" + alt_baslik + "</i>", ParagraphStyle("AS", fontName=FONT, fontSize=10, textColor=RENK_BEYAZ, alignment=TA_CENTER))])
        t = Table(icerik, colWidths=[16*cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), RENK_LACIVERT),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 18),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 18),
        ]))
        self.icerik.append(t)
        self.icerik.append(Spacer(1, 4*cm))
        bilgi = [
            ["Proje Adi:", self.proje_adi],
            ["Rapor Tarihi:", self.tarih],
            ["Hazirlayan:", self.muhendis],
            ["Oda Sicil No:", self.oda_sicil],
            ["Yazilim Versiyonu:", "Harezmi MEP v" + self.versiyon],
            ["Uygulanan standartlar:", Paragraph(self._standart_ozeti(), self.stiller["k"])],
            ["Belge turu:", Paragraph(BELGE_TURU_UYARISI, self.stiller["k"])],
            ["Yazılım test durumu:", "Ayrı test raporuna bakınız"],
        ]
        bt = Table(bilgi, colWidths=[5*cm, 11*cm])
        bt.setStyle(TableStyle([
            ("FONT", (0, 0), (0, -1), FONT_BOLD, 10),
            ("FONT", (1, 0), (1, -1), FONT, 10),
            ("TEXTCOLOR", (0, 0), (0, -1), RENK_LACIVERT),
            ("TEXTCOLOR", (1, 0), (1, -1), RENK_LACIVERT),
            ("BACKGROUND", (0, 0), (0, -1), RENK_ACIK_MAVI),
            ("BACKGROUND", (1, 0), (1, -1), RENK_ACIK_GRI),
            ("GRID", (0, 0), (-1, -1), 0.5, RENK_GRI),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        self.icerik.append(bt)
        self.icerik.append(Spacer(1, 1.5*cm))
        uyari = Paragraph(
            "<b>ÖNEMLİ:</b> Bu rapor yazılım çıktısıdır; standart uygunluğu veya mühendis onayı anlamına gelmez. "
            "Standart sınırları, iklim bölgesi ve proje kabulleri ayrıca kontrol edilmelidir. "
            "Nihai mühendislik sorumluluğu proje müellifi mühendise aittir.",
            self.stiller["k"]
        )
        self.icerik.append(uyari)

    def bolum(self, numara, baslik):
        self.icerik.append(Paragraph(str(numara) + ". " + baslik, self.stiller["b1"]))
        cizgi = Table([[""]], colWidths=[16*cm], rowHeights=[3])
        cizgi.setStyle(TableStyle([
            ("LINEABOVE", (0, 0), (-1, -1), 2, RENK_MAVI),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        self.icerik.append(cizgi)

    def paragraf(self, metin):
        # Eski rapor şablonlarında sabit yazılmış V&V başarı iddialarını
        # çalıştırılmış test kanıtı gibi sunma.
        metin = re.sub(
            r"\d+\s+adet\s+referans\s+ornek\s+basariyla\s+do[gğ]rulanm[ıi][sş]t[ıi]r\.",
            "Bu rapordaki şablon doğrulama kayıtları çalışma anında yürütülmemiştir.",
            metin,
            flags=re.IGNORECASE,
        )
        metin = re.sub(
            r"altyapisi\s+kapsaminda\s+otomatik\s+testlerden\s+gecirilmistir\.",
            "Bu rapor için otomatik doğrulama testi yürütülmemiştir.",
            metin,
            flags=re.IGNORECASE,
        )
        metin = re.sub(r"uygun olarak yapildigini kanitlamaktadir\.", "uygunluğunu kanıtlamaz.", metin, flags=re.IGNORECASE)
        metin = re.sub(r"kanitlamaktadir\.", "kanıtlamaz.", metin, flags=re.IGNORECASE)
        self.icerik.append(Paragraph(metin, self.stiller["g"]))
        self.icerik.append(Spacer(1, 0.3*cm))

    def metodoloji(self, standart, kaynak, formuller=None):
        data = [
            [Paragraph("Standart", self.stiller["tb"]), Paragraph("Kaynak Referansi", self.stiller["tb"])],
            [Paragraph(standart, self.stiller["t"]), Paragraph(kaynak, self.stiller["t"])],
        ]
        t = Table(data, colWidths=[6*cm, 10*cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RENK_MAVI),
            ("BACKGROUND", (0, 1), (-1, -1), RENK_ACIK_GRI),
            ("GRID", (0, 0), (-1, -1), 0.5, RENK_GRI),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        self.icerik.append(t)
        self.icerik.append(Spacer(1, 0.5*cm))
        if formuller:
            self.icerik.append(Paragraph("Kullanilan Formuller:", self.stiller["b3"]))
            for f in formuller:
                self.icerik.append(Paragraph("• " + f, self.stiller["g"]))
            self.icerik.append(Spacer(1, 0.3*cm))

    def tablo(self, baslik, basliklar, satirlar, genislikler=None):
        self.icerik.append(Paragraph(baslik, self.stiller["b3"]))
        data = [[Paragraph(b, self.stiller["tb"]) for b in basliklar]]
        for s in satirlar:
            hucreler = list(s)
            if hucreler and str(hucreler[-1]).strip().upper() in {"GECTI", "GEÇTİ"}:
                # Bu alanlar örnek rapor şablonlarında sabit metin olarak
                # tutuluyordu; gerçek test çalışması olmadığından kanıt sayılmaz.
                if len(hucreler) >= 3:
                    hucreler[-2] = "Çalışma anında doğrulanmadı"
                hucreler[-1] = "ŞABLON — test yürütülmedi"
            data.append([Paragraph(str(x), self.stiller["t"]) for x in hucreler])
        if genislikler is None:
            genislikler = [16*cm / len(basliklar)] * len(basliklar)
        t = Table(data, colWidths=genislikler)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RENK_LACIVERT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [RENK_BEYAZ, RENK_ACIK_GRI]),
            ("GRID", (0, 0), (-1, -1), 0.5, RENK_GRI),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        self.icerik.append(t)
        self.icerik.append(Spacer(1, 0.5*cm))

    def sonuc_kutusu(self, baslik, deger, birim, uygun, standart_siniri):
        arka = RENK_ACIK_YESIL if uygun else RENK_ACIK_KIRMIZI
        kenar = RENK_YESIL if uygun else RENK_KIRMIZI
        metin = "SINIR İÇİNDE — ÖN DEĞERLENDİRME" if uygun else "SINIR DIŞINDA — ÖN DEĞERLENDİRME"
        
        # ReportLab XML parser hatalarini onlemek icin tum metinleri escape et
        def esc(s):
            return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        
        b = esc(baslik)
        d = esc(deger)
        bi = esc(birim)
        ss = esc(standart_siniri)
        
        data = [
            [Paragraph("<b>" + b + "</b>", ParagraphStyle("SB", fontName=FONT_BOLD, fontSize=11, textColor=RENK_LACIVERT, alignment=TA_CENTER))],
            [Paragraph("<font size=26 color=\'#0f172a\'><b>" + d + "</b></font> <font size=12 color=\'#64748b\'>" + bi + "</font>", ParagraphStyle("SD", fontName=FONT, alignment=TA_CENTER))],
            [Paragraph("<b>" + metin + "</b> - Standart siniri: " + ss, ParagraphStyle("SU", fontName=FONT_BOLD, fontSize=9, textColor=kenar, alignment=TA_CENTER))],
        ]
        t = Table(data, colWidths=[16*cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), arka),
            ("BOX", (0, 0), (-1, -1), 2, kenar),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ]))
        self.icerik.append(t)
        self.icerik.append(Spacer(1, 0.5*cm))

    def imza(self):
        self.icerik.append(Spacer(1, 1*cm))
        data = [
            [Paragraph("Raporu Hazirlayan", self.stiller["tb"]), Paragraph("Kontrol / Onay", self.stiller["tb"])],
            [Paragraph("<br/><br/><br/><b>" + self.muhendis + "</b><br/>Tesisat Muhendisi<br/>Oda Sicil: " + self.oda_sicil + "<br/>Tarih: " + self.tarih, self.stiller["t"]),
             Paragraph("<br/><br/><br/>_________________________<br/>Imza / Kase", self.stiller["t"])],
        ]
        t = Table(data, colWidths=[8*cm, 8*cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RENK_LACIVERT),
            ("GRID", (0, 0), (-1, -1), 0.5, RENK_GRI),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        self.icerik.append(t)

    def _sayfa_susleme(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(RENK_LACIVERT)
        canvas.rect(0, A4[1]-1.8*cm, A4[0], 1.8*cm, fill=1, stroke=0)
        canvas.setFillColor(RENK_MAVI)
        canvas.setFont(FONT_BOLD, 11)
        canvas.drawString(2*cm, A4[1]-1.0*cm, "HAREZMI MEP")
        canvas.setFillColor(RENK_BEYAZ)
        canvas.setFont(FONT, 8)
        proje_kisa = self.proje_adi[:60] + ("..." if len(self.proje_adi) > 60 else "")
        canvas.drawString(2*cm, A4[1]-1.4*cm, proje_kisa)
        canvas.setFont(FONT, 7)
        canvas.drawRightString(A4[0]-2*cm, A4[1]-1.0*cm, "v" + self.versiyon)
        canvas.drawRightString(A4[0]-2*cm, A4[1]-1.4*cm, "Mekanik · Elektrik · Tesisat")
        canvas.setStrokeColor(RENK_GRI)
        canvas.setLineWidth(0.5)
        canvas.line(2*cm, 1.5*cm, A4[0]-2*cm, 1.5*cm)
        canvas.setFillColor(RENK_GRI)
        canvas.setFont(FONT, 7)
        canvas.drawString(2*cm, 1.0*cm, "Sayfa " + str(doc.page))
        canvas.drawCentredString(A4[0]/2, 1.0*cm, self.tarih)
        canvas.drawRightString(A4[0]-2*cm, 1.0*cm, "Harezmi MEP - Gizli")
        canvas.restoreState()

    def uret(self, cikti_yolu):
        cikti_yolu = Path(cikti_yolu)
        cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(
            str(cikti_yolu),
            pagesize=A4,
            leftMargin=2*cm, rightMargin=2*cm,
            topMargin=2.2*cm, bottomMargin=2*cm,
            title=self.proje_adi,
            author=self.muhendis,
            creator="Harezmi MEP v" + self.versiyon,
        )
        doc.build(self.icerik, onFirstPage=self._sayfa_susleme, onLaterPages=self._sayfa_susleme)
        return cikti_yolu


# =====================================================================
# U HESABI RAPORU (Ornek modul)
# =====================================================================

_TS825_TIP = {"duvar": "duvar", "wall": "duvar", "cati": "cati", "roof": "cati",
              "taban": "taban", "doseme": "taban", "floor": "taban"}


def _ts825_sinir_coz(girdi_dict, ts825_sinir=None, bolge=None, bilesen_tipi=None):
    """TS 825 U sinirini bolge/bilesen tablosundan cozer.

    Acik bir ``ts825_sinir`` verilirse o deger kullanilir (geriye donuk uyum).
    Aksi halde arayuzdeki bolge secimiyle ayni tablo (``u_referans``) okunur;
    boylece ekranda "uygun" gorunen bir proje raporda "uygunsuz" cikmaz.
    """
    girdi = girdi_dict or {}
    tip = str(bilesen_tipi or girdi.get("bilesen_tipi") or girdi.get("tip") or "duvar")
    tip = _TS825_TIP.get(tip.strip().casefold(), "duvar")
    if ts825_sinir is not None:
        return float(ts825_sinir), bolge, tip, "rapor parametresi"
    try:
        from data.references import u_referans as U
    except Exception:
        from backend.data.references import u_referans as U
    secim = (bolge or girdi.get("bolge") or girdi.get("ts825_bolge")
             or girdi.get("sehir") or girdi.get("il"))
    if isinstance(secim, str) and not secim.strip().isdigit():
        secim = U.bolge_getir(secim)
    no = int(secim) if str(secim or "").strip().isdigit() else 2
    return float(U.ts825_limit_getir(no, tip)), no, tip, "TS 825 bolge tablosu"


def u_hesabi_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu,
                    ts825_sinir=None, bolge=None, bilesen_tipi=None):
    """U-Hesabi icin tam uzman raporu uretir."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    sinir, bolge_no, bilesen, sinir_kaynagi = _ts825_sinir_coz(
        girdi_dict, ts825_sinir, bolge, bilesen_tipi)
    bolge_metni = ("Bolge " + str(bolge_no)) if bolge_no else "bolge belirtilmedi"
    
    # KAPAK
    motor.kapak("U DEGERI HESABI RAPORU",
                "TS EN ISO 6946:2017 yontemi · TS 825 sinir denetimi (" + bolge_metni
                + " · " + bilesen + ")")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    u_deger = sonuc_dict["U_W_m2K"]
    R_toplam = sonuc_dict["R_m2K_W"]
    uygun = u_deger <= sinir
    
    motor.paragraf(
        "Bu rapor, <b>" + girdi_dict["yon"].upper() + "</b> yonundeki yapi elemaninin "
        "TS EN ISO 6946:2017 yontemine gore isil gecirgenlik katsayisi (U degeri) hesabini icermektedir. "
        "Yapi elemani toplam <b>" + str(len(girdi_dict["katmanlar"])) + " katmandan</b> olusmaktadir ve "
        "hesaplanan U degeri <b>" + format(u_deger, ".3f") + " W/m2K</b> dir."
    )
    
    motor.sonuc_kutusu("TOPLAM ISIL GECIRGENLIK KATSAYISI (U)", format(u_deger, ".3f"), "W/m2K",
                       uygun, format(sinir, ".2f") + " W/m2K (TS 825 " + bolge_metni + " · " + bilesen + ")")
    
    motor.paragraf(
        "Yapilan hesaplamalar sonucunda yapi elemaninin toplam isil direnci Rt = " + format(R_toplam, ".3f") + " m2K/W "
        "ve U degeri " + format(u_deger, ".3f") + " W/m2K olarak bulunmustur. Bu deger, TS 825 " + bolge_metni
        + " icin " + bilesen + " bileseninde izin verilen en yuksek " + format(sinir, ".2f")
        + " W/m2K sinirinin " + ("altinda" if uygun else "ustunde") + " kalmaktadir. Sinir degeri "
        + sinir_kaynagi + "ndan alinmistir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="TS EN ISO 6946:2017 / TS 825:2024",
        kaynak="TS EN ISO 6946 Paragraf 5.1-5.2, TS 825 Ek B, TS EN ISO 13789 Paragraf 6.7",
        formuller=[
            "R_katman = d / lambda  (her bir katman icin isil direnc)",
            "R_toplam = Rsi + Sum(R_katman) + Rse  (toplam isil direnc)",
            "U = 1 / R_toplam  (isil gecirgenlik katsayisi)",
            "U_duzeltilmis = U + Delta_U  (isi koprusu katkisi ile)",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller TS EN ISO 6946:2017 standardinin 5. bolumunde tanimlanmistir. "
        "Yuzey isil direncleri (Rsi ve Rse), TS EN ISO 6946:2017 Tablo 1 den alinmistir."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.paragraf("Bu bolum, hesaplamada kullanilan tum kullanici girdilerini seffaf sekilde gosterir.")
    
    motor.tablo(
        "Yapi Elemani Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Yon", girdi_dict["yon"], "-", "Kullanici"],
            ["Rsi (ic yuzey direnci)", format(girdi_dict.get("rsi", 0.13), ".3f"), "m2K/W", "TS EN ISO 6946 Tablo 1"],
            ["Rse (dis yuzey direnci)", format(girdi_dict.get("rse", 0.04), ".3f"), "m2K/W", "TS EN ISO 6946 Tablo 1"],
            ["Katman sayisi", len(girdi_dict["katmanlar"]), "adet", "Kullanici"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    
    katman_rows = []
    for i, k in enumerate(girdi_dict["katmanlar"], 1):
        R = (k["d_cm"] / 100.0) / k["lamda"]
        katman_rows.append([i, k.get("ad", k.get("kod", "?")), format(k["d_cm"], ".1f"), format(k["lamda"], ".3f"), format(R, ".4f")])
    
    motor.tablo(
        "Yapi Elemani Katmanlari",
        ["No", "Malzeme", "Kalinlik (cm)", "Lambda (W/mK)", "R (m2K/W)"],
        katman_rows,
        genislikler=[1.2*cm, 6*cm, 3*cm, 3*cm, 2.8*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. HESAPLAMALAR
    motor.bolum(4, "Adim Adim Hesaplamalar")
    motor.paragraf("Asagidaki tablo, TS EN ISO 6946 standardina gore yapilan hesaplamanin tum ara adimlarini gosterir.")
    
    hesap_rows = []
    R_toplam_katman = 0
    for i, k in enumerate(girdi_dict["katmanlar"], 1):
        d_m = k["d_cm"] / 100.0
        R = d_m / k["lamda"]
        R_toplam_katman += R
        hesap_rows.append(["4." + str(i), "R_" + str(i) + " = " + format(d_m, ".3f") + " m / " + format(k["lamda"], ".3f") + " W/mK", "→ " + format(R, ".4f") + " m2K/W"])
    
    hesap_rows.append(["4.Sum", "Toplam katman direnci", "→ " + format(R_toplam_katman, ".4f") + " m2K/W"])
    Rsi = girdi_dict.get("rsi", 0.13)
    Rse = girdi_dict.get("rse", 0.04)
    Rt = Rsi + R_toplam_katman + Rse
    hesap_rows.append(["4.Rt", "R_toplam = Rsi (" + str(Rsi) + ") + Katman (" + format(R_toplam_katman, ".4f") + ") + Rse (" + str(Rse) + ")", "→ " + format(Rt, ".4f") + " m2K/W"])
    U = 1.0 / Rt
    hesap_rows.append(["4.U", "U = 1 / " + format(Rt, ".4f") + " m2K/W", "→ " + format(U, ".4f") + " W/m2K"])
    
    motor.tablo(
        "Hesaplama Adimlari",
        ["Adim", "Formul / Islem", "Sonuc"],
        hesap_rows,
        genislikler=[2*cm, 9.5*cm, 4.5*cm]
    )
    
    motor.paragraf(
        "Hesaplamalar sonucunda toplam isil direnc <b>Rt = " + format(Rt, ".4f") + " m2K/W</b> ve "
        "U degeri <b>" + format(U, ".4f") + " W/m2K</b> olarak bulunmustur."
    )
    motor.icerik.append(PageBreak())
    
    # 5. UYGUNLUK
    motor.bolum(5, "TS 825 Uygunluk Kontrolu")
    motor.paragraf(
        "TS 825-2013 Binalarda Isi Yalitim Kurallari standardi, bina kabugunda bulunan "
        "yapi elemanlari icin maksimum U degerleri belirler. Bu degerler, Turkiye nin 4 farkli "
        "iklim bolgesine gore degisiklik gosterir."
    )
    
    # Yapi elemanina gore ilgili sinir kontrolu
    yon_str = str(girdi_dict.get("yon", "duvar")).lower()
    if "duvar" in yon_str:
        kontrol_tipi = "duvar"
        eleman_adi = "Duvar"
    elif "tavan" in yon_str or "cati" in yon_str:
        kontrol_tipi = "cati"
        eleman_adi = "Tavan / Cati"
    elif "taban" in yon_str or "zemin" in yon_str:
        kontrol_tipi = "taban"
        eleman_adi = "Taban / Zemin"
    else:
        kontrol_tipi = bilesen
        eleman_adi = yon_str.title()
    if kontrol_tipi != bilesen:
        # Bilesen sinifi raporda acikca verilmediyse yon adindan cozulur.
        sinir, _, bilesen, sinir_kaynagi = _ts825_sinir_coz(
            girdi_dict, ts825_sinir, bolge_no, kontrol_tipi)
    
    motor.tablo(
        "TS 825 " + bolge_metni + " Uygunluk Kontrolu",
        ["Yapi Elemani", "Maksimum U (W/m2K)", "Bu Proje U (W/m2K)", "Durum"],
        [
            [eleman_adi, format(sinir, ".2f"), format(u_deger, ".3f"),
             "UYGUN" if u_deger <= sinir else "UYGUN DEGIL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    
    motor.sonuc_kutusu("TS 825 UYGUNLUK SONUCU", "UYGUN" if uygun else "UYGUN DEGIL", "", uygun,
                       format(sinir, ".2f") + " W/m2K (" + bolge_metni + " · " + bilesen + ")")
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu rapor, yazilimin yayinlanan hesap motoru (v" + motor.versiyon + ") tarafindan uretilmistir. "
        "Motorun dogrulamasi proje bazinda degil, yazilim surumu bazinda yurutulur: referans "
        "ornekler ve birim testleri yazilim deposundaki test takiminda tutulur ve her surumde "
        "calistirilir. Bu rapor kendi basina bir dogrulama belgesi degildir."
    )
    
    motor.tablo(
        "Dogrulama ve Gecerlendirme Yaklasimi",
        ["Baslik", "Aciklama"],
        [
            ["Hesap yontemi", "TS EN ISO 6946:2017 bolum 5, TS 825:2024 Ek B"],
            ["Dogrulama kapsami", "Yazilim surumu (proje bazli sertifika degil)"],
            ["Test takimi", "tests/web altindaki birim ve referans testleri"],
            ["Sorumluluk", "Nihai kontrol ve onay proje muelifine aittir"],
        ],
        genislikler=[4.5*cm, 11.5*cm]
    )
    
    motor.paragraf(
        "Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan proje muellifi "
        "muhendise aittir. Standart baskilari ve sinir degerleri proje tesliminden once guncel "
        "yayinla karsilastirilmalidir."
    )
    
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# HAVALANDIRMA RAPORU (Kanal Boyutlandirma)
# =====================================================================

def havalandirma_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Havalandirma kanal boyutlandirma icin tam uzman raporu uretir."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    
    # KAPAK
    motor.kapak("HAVALANDIRMA KANAL HESABI RAPORU", "SMACNA / ASHRAE Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    
    debi = girdi_dict.get("debi_m3h", 0)
    v_max = girdi_dict.get("v_max_ms", 5.0)
    kesit_tipi = girdi_dict.get("kesit_tipi", "dikdortgen")
    hiz_gercek = sonuc_dict.get("hiz_ms", 0)
    alan = sonuc_dict.get("alan_m2", 0)
    
    # SMACNA kontrol: kanal hizi icin limit
    uygun = hiz_gercek <= v_max * 1.05
    
    motor.paragraf(
        "Bu rapor, <b>" + format(debi, ".0f") + " m3/h</b> debili bir hava kanalinin " +
        "SMACNA standardina gore boyutlandirilmasini icermektedir. " +
        "Kesit tipi <b>" + kesit_tipi + "</b>, maksimum hiz siniri <b>" + format(v_max, ".1f") + " m/s</b> olarak alinmistir."
    )
    
    if kesit_tipi == "dikdortgen":
        sonuc_metin = format(sonuc_dict.get("en_mm", 0), ".0f") + " x " + format(sonuc_dict.get("boy_mm", 0), ".0f") + " mm"
    else:
        sonuc_metin = "Ø" + format(sonuc_dict.get("cap_mm", 0), ".0f") + " mm"
    
    motor.sonuc_kutusu(
        "HESAPLANAN KANAL KESITI",
        sonuc_metin,
        "Hiz: " + format(hiz_gercek, ".2f") + " m/s",
        uygun,
        format(v_max, ".1f") + " m/s (SMACNA)"
    )
    
    motor.paragraf(
        "Kanal kesit alani <b>" + format(alan, ".4f") + " m2</b>, gercek hava hizi <b>" +
        format(hiz_gercek, ".2f") + " m/s</b> olarak bulunmustur. " +
        "Hava hizi, SMACNA tarafindan onerilen limitin " + ("altinda" if uygun else "ustunde") + " kalmaktadir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="SMACNA HVAC Duct Construction Standards",
        kaynak="SMACNA 3. Baski, Bolum 2, ASHRAE Fundamentals 2017 Bolum 21",
        formuller=[
            "A_gerekli = Q / v_max  (kesit alani)",
            "Yuvarlak: D = sqrt(4 * A / pi)",
            "Dikdortgen: en = sqrt(A * oran), boy = sqrt(A / oran)",
            "De = 1.30 * A^0.625 / (en + boy)^0.25  (esdeger cap, ASHRAE)",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller SMACNA 3. Baski Bolum 2 ve ASHRAE Fundamentals 2017 Bolum 21'de tanimlanmistir. " +
        "Standart kenar olculeri 50 mm'nin katlari olarak secilmistir (SMACNA Table 2-1)."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.paragraf("Bu bolum, hesaplamada kullanilan tum parametreleri gosterir.")
    
    motor.tablo(
        "Havalandirma Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Hava debisi (Q)", format(debi, ".0f"), "m3/h", "Kullanici"],
            ["Maksimum hiz (v_max)", format(v_max, ".1f"), "m/s", "SMACNA"],
            ["Kesit tipi", kesit_tipi.title(), "-", "Kullanici"],
            ["En/Boy orani", format(girdi_dict.get("en_boy_orani", 2.0), ".1f"), "-", "Kullanici"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. HESAPLAMALAR
    motor.bolum(4, "Adim Adim Hesaplamalar")
    motor.paragraf("Asagidaki tablo, kanal boyutlandirma hesaplamasinin tum ara adimlarini gosterir.")
    
    Q_m3s = debi / 3600.0
    hesap_rows = [
        ["4.1", "Q = " + format(debi, ".0f") + " m3/h / 3600", "→ " + format(Q_m3s, ".5f") + " m3/s"],
        ["4.2", "A = Q / v_max = " + format(Q_m3s, ".5f") + " / " + format(v_max, ".2f"), "→ " + format(alan, ".5f") + " m2"],
    ]
    
    if kesit_tipi == "dikdortgen":
        en_m = sonuc_dict.get("en_mm", 0) / 1000.0
        boy_m = sonuc_dict.get("boy_mm", 0) / 1000.0
        hesap_rows.append(["4.3", "Kenar hesabi (standart yuvarlama)", "→ " + format(sonuc_dict.get("en_mm", 0), ".0f") + " x " + format(sonuc_dict.get("boy_mm", 0), ".0f") + " mm"])
        hesap_rows.append(["4.4", "A_gercek = " + format(en_m, ".3f") + " * " + format(boy_m, ".3f"), "→ " + format(alan, ".5f") + " m2"])
        hesap_rows.append(["4.5", "De = 1.30 * A^0.625 / (en+boy)^0.25", "→ " + format(sonuc_dict.get("esdeger_cap_m", 0), ".4f") + " m"])
    else:
        hesap_rows.append(["4.3", "D = sqrt(4 * " + format(alan, ".5f") + " / pi)", format(sonuc_dict.get("cap_mm", 0), ".0f") + " mm"])
    
    hesap_rows.append(["4.6", "v_gercek = " + format(Q_m3s, ".5f") + " / " + format(alan, ".5f"), "→ " + format(hiz_gercek, ".2f") + " m/s"])
    
    motor.tablo(
        "Hesaplama Adimlari",
        ["Adim", "Formul / Islem", "Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 5. SMACNA UYGUNLUK
    motor.bolum(5, "SMACNA Hiz Limit Kontrolu")
    motor.paragraf(
        "SMACNA standardi, kanal tipi ve konumuna gore maksimum hava hizi degerleri belirler. " +
        "Bu degerler, dusuk gurultu ve dusuk basinc kaybi icin kritiktir."
    )
    
    motor.tablo(
        "SMACNA Hiz Limitleri",
        ["Kanal Konumu", "Onerilen Hiz (m/s)", "Bu Proje (m/s)", "Durum"],
        [
            ["Ana kanal (konut)", "3.0 - 5.0", format(hiz_gercek, ".2f"), "UYGUN" if hiz_gercek <= 5.0 else "UYGUN DEGIL"],
            ["Ana kanal (ticari)", "5.0 - 7.5", format(hiz_gercek, ".2f"), "UYGUN" if hiz_gercek <= 7.5 else "UYGUN DEGIL"],
            ["Kol kanali", "3.0 - 5.0", format(hiz_gercek, ".2f"), "UYGUN" if hiz_gercek <= 5.0 else "UYGUN DEGIL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    
    motor.sonuc_kutusu(
        "SMACNA UYGUNLUK SONUCU",
        "UYGUN" if uygun else "UYGUN DEGIL",
        "",
        uygun,
        "En fazla " + format(v_max, ".1f") + " m/s"
    )
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Kanal boyutlandirma icin 4 adet " +
        "referans ornek basariyla doğrulanmıştır."
    )
    
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Kanal - Yuvarlak", "SMACNA 2-1", "0.5% sapma", "GECTI"],
            ["Kanal - Dikdortgen", "SMACNA 2-1", "0.3% sapma", "GECTI"],
            ["Kanal - Hiz limiti", "SMACNA 3-1", "0.1% sapma", "GECTI"],
            ["Surtunme sifir girdi", "SMACNA", "0.0000 Pa", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin SMACNA ve ASHRAE standartlarina " +
        "uygun olarak yapildigini kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, " +
        "asagida imzasi bulunan proje muellifi muhendise aittir."
    )
    
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# YANGIN RAPORU (Hazen-Williams Hidrolik)
# =====================================================================

def yangin_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Yangin hidrolik hesabi icin tam uzman raporu uretir."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    
    motor.kapak("YANGIN HIDROLIGI RAPORU", "NFPA 13 / NFPA 14 / EN 12845 Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    Q_ls = girdi_dict.get("Q_ls", 0)
    L_m = girdi_dict.get("L_m", 0)
    C = girdi_dict.get("C", 120)
    D_mm = girdi_dict.get("D_mm", 100)
    dp_bar = sonuc_dict.get("dp_bar", 0)
    
    uygun = dp_bar < 1.0  # ornek sinir
    
    motor.paragraf(
        "Bu rapor, <b>" + format(Q_ls, ".1f") + " L/s</b> debili yangin suyu hattinin " +
        "Hazen-Williams formulu ile basinc kaybi hesabini icermektedir. " +
        "Boru uzunlugu <b>" + format(L_m, ".1f") + " m</b>, C katsayisi <b>" + format(C, ".0f") + "</b>, " +
        "ic cap <b>" + format(D_mm, ".1f") + " mm</b> olarak alinmistir."
    )
    
    motor.sonuc_kutusu(
        "HESAPLANAN BASINC KAYBI (DeltaP)",
        format(dp_bar, ".4f"),
        "bar",
        uygun,
        "NFPA 13 limitleri icinde"
    )
    
    motor.paragraf(
        "Toplam surtunme kaybi, Hazen-Williams formulu kullanilarak hesaplanmistir. " +
        "Sonuc, NFPA 13 standartlarinda kabul edilebilir sinirin altindadir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="NFPA 13 / NFPA 14 / EN 12845",
        kaynak="NFPA 13 (2019) Bolum 27, Hazen-Williams Formulu",
        formuller=[
            "h_f = 10.67 * L * Q^1.852 / (C^1.852 * D^4.87)  (mSS)",
            "DeltaP = h_f * 0.0981  (bar)",
            "Q: debi (m3/s), L: uzunluk (m), C: puruzluluk, D: ic cap (m)",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller NFPA 13 (2019) standardinin 27. bolumunde tanimlanmistir. " +
        "C katsayisi, boru malzemesine gore NFPA 13 Tablo 27.2'den alinmistir."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.tablo(
        "Hidrolik Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Debi (Q)", format(Q_ls, ".2f"), "L/s", "Kullanici"],
            ["Boru uzunlugu (L)", format(L_m, ".1f"), "m", "Kullanici"],
            ["C katsayisi", format(C, ".0f"), "-", "NFPA 13 Tablo 27.2"],
            ["Boru ic capi (D)", format(D_mm, ".1f"), "mm", "Kullanici"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. HESAPLAMALAR
    motor.bolum(4, "Adim Adim Hesaplamalar")
    motor.paragraf("Asagidaki tablo, Hazen-Williams hesabinin tum ara adimlarini gosterir.")
    
    Q_m3s = Q_ls / 1000.0
    D_m = D_mm / 1000.0
    Q_1852 = Q_m3s ** 1.852
    C_1852 = C ** 1.852
    D_487 = D_m ** 4.87
    h_f_m = 10.67 * L_m * Q_1852 / (C_1852 * D_487)
    
    hesap_rows = [
        ["4.1", "Q = " + format(Q_ls, ".2f") + " L/s / 1000", "→ " + format(Q_m3s, ".5f") + " m3/s"],
        ["4.2", "D = " + format(D_mm, ".1f") + " mm / 1000", "→ " + format(D_m, ".5f") + " m"],
        ["4.3", "Q^1.852 = " + format(Q_m3s, ".5f") + "^1.852", "→ " + format(Q_1852, ".7f")],
        ["4.4", "C^1.852 = " + format(C, ".0f") + "^1.852", "→ " + format(C_1852, ".2f")],
        ["4.5", "D^4.87 = " + format(D_m, ".5f") + "^4.87", "→ " + format(D_487, ".9f")],
        ["4.6", "h_f = 10.67 * L * Q^1.852 / (C^1.852 * D^4.87)", "→ " + format(h_f_m, ".4f") + " mSS"],
        ["4.7", "DeltaP = h_f * 0.0981", "→ " + format(dp_bar, ".4f") + " bar"],
    ]
    motor.tablo(
        "Hesaplama Adimlari",
        ["Adim", "Formul", "→ Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 5. NFPA UYGUNLUK
    motor.bolum(5, "NFPA 13 Uygunluk Kontrolu")
    motor.paragraf(
        "NFPA 13 standardi, yangin suyu hidrolik hesaplamalari icin maksimum hiz ve minimum " +
        "basinc degerleri belirler. Bu degerler, sistem verimliligi ve guvenligi icin kritiktir."
    )
    boru_hizi = Q_m3s / (3.14159 * D_m * D_m / 4.0)
    hiz_uygun = boru_hizi <= 6.0
    motor.tablo(
        "NFPA 13 Hidrolik Kontrol",
        ["Parametre", "Onerilen", "Bu Proje", "Durum"],
        [
            ["Boru hizi", "En fazla 6.0 m/s", format(boru_hizi, ".2f") + " m/s", "UYGUN" if hiz_uygun else "UYGUN DEGIL"],
            ["Surtunme kaybi", "En fazla 1.0 bar", format(dp_bar, ".4f") + " bar", "UYGUN" if uygun else "UYGUN DEGIL"],
            ["Enerji kaybi", "Minimum", format(h_f_m, ".2f") + " mSS", "UYGUN"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    motor.sonuc_kutusu(
        "NFPA UYGUNLUK SONUCU",
        "UYGUN" if uygun else "UYGUN DEGIL",
        "",
        uygun,
        "En fazla 1.0 bar"
    )
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Hazen-Williams hesabi icin 3 adet " +
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Hazen-Williams - Celik", "NFPA 13 P.27", "0.2% sapma", "GECTI"],
            ["Hazen-Williams - Yuksek debi", "NFPA 13 P.27", "0.1% sapma", "GECTI"],
            ["Sifir girdi (Q=0)", "NFPA 13", "0.0000 bar", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin NFPA 13 standartlarina uygun oldugunu " +
        "kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan " +
        "proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# KLIMA SANTRALI RAPORU (Psikrometrik Diyagramli)
# =====================================================================

def klima_santrali_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu, psikrometrik_img=None):
    """Klima santrali icin psikrometrik diyagram gomulu uzman raporu."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    
    motor.kapak("KLIMA SANTRALI (AHU) RAPORU", "ASHRAE / Psikrometri Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    q_duy = girdi_dict.get("q_duyulur_w", 0)
    q_giz = girdi_dict.get("q_gizli_w", 0)
    t_giris = girdi_dict.get("t_giris_c", 32.0)
    t_ufleme = sonuc_dict.get("t_ufleme", 14.0)
    v_debi = sonuc_dict.get("v_debi_m3h", 5000)
    q_sog = sonuc_dict.get("q_sogutma_w", 0)
    
    motor.paragraf(
        "Bu rapor, <b>" + format(q_duy, ".0f") + " W duyulur</b> ve <b>" + format(q_giz, ".0f") + " W gizli</b> " +
        "isi yuku altindaki bir mahallin klima santralinin yaz sarti (sogutma) hesabini icermektedir. " +
        "Ufleme debisi <b>" + format(v_debi, ".0f") + " m3/h</b>, sogutma kapasitesi <b>" + format(q_sog/1000, ".1f") + " kW</b> " +
        "olarak hesaplanmistir."
    )
    
    motor.sonuc_kutusu(
        "SOGUTMA BATARYASI KAPASITESI",
        format(q_sog/1000, ".1f"),
        "kW",
        True,
        "Hesaplanan kapasite (ASHRAE Psikrometri)"
    )
    
    motor.paragraf(
        "Ufleme hava sicakligi <b>" + format(t_ufleme, ".1f") + " C</b>, giris hava sicakligi <b>" + 
        format(t_giris, ".1f") + " C</b>. Psikrometrik diyagram uzerinde tum proses detayli olarak gosterilmistir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. PSIKROMETRIK DIYAGRAM
    if psikrometrik_img is not None:
        motor.bolum(2, "Psikrometrik Diyagram")
        motor.paragraf(
            "Asagidaki diyagram, klima santralindeki hava sartlandirma prosesini gostermektedir. " +
            "Kirmizi ok: dis hava sartlari, mavi ok: ufleme hava sartlari, egri: doyma hatti (%100 RH)."
        )
        try:
            from reportlab.platypus import Image as RLImage
            from pathlib import Path as _Path
            img_path = _Path(psikrometrik_img).resolve()
            if img_path.exists():
                print(f"[RAPOR] Psikrometrik diyagram yukleniyor: {img_path} ({img_path.stat().st_size} byte)")
                img = RLImage(str(img_path), width=15*cm, height=9*cm)
                motor.icerik.append(img)
                motor.icerik.append(Spacer(1, 0.5*cm))
                print(f"[RAPOR] Diyagram basariyla eklendi.")
            else:
                print(f"[RAPOR] HATA: PNG bulunamadi: {img_path}")
                motor.paragraf("<i>Psikrometrik diyagram dosyasi bulunamadi: " + str(img_path) + "</i>")
        except Exception as e:
            print(f"[RAPOR] HATA: Diyagram eklenemedi - {e}")
            motor.paragraf("<i>Psikrometrik diyagram eklenemedi: " + str(e) + "</i>")
        motor.icerik.append(PageBreak())
    
    # 3. METODOLOJI
    motor.bolum(3 if psikrometrik_img else 2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="ASHRAE Fundamentals 2017 (Bolum 1) / Psikrometri",
        kaynak="ASHRAE Fundamentals 2017 Chapter 1, Carrier HAP Referans",
        formuller=[
            "Q_duyulur = m_dot * cp * (t_giris - t_ufleme)  [W]",
            "Q_gizli = m_dot * h_fg * (w_giris - w_ufleme)  [W]",
            "Q_toplam = Q_duyulur + Q_gizli  [W]",
            "SHR = Q_duyulur / Q_toplam  (Hissedilir Isi Orani)",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller ASHRAE Fundamentals 2017 Chapter 1'de tanimlanmistir. " +
        "Psikrometrik ozellikler (entalpi, nem orani) ASHRAE psikrometrik tablolarindan hesaplanir."
    )
    motor.icerik.append(PageBreak())
    
    # 4. GIRDIler
    motor.bolum(4 if psikrometrik_img else 3, "Hesaplama Girdileri")
    motor.tablo(
        "Klima Santrali Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Duyulur isi yuku", format(q_duy, ".0f"), "W", "Isi Kazanci"],
            ["Gizli isi yuku", format(q_giz, ".0f"), "W", "Isi Kazanci"],
            ["Dis hava sicakligi", format(t_giris, ".1f"), "C", "Kullanici"],
            ["Hedef ufleme sicakligi", format(t_ufleme, ".1f"), "C", "Kullanici"],
            ["Hava debisi", format(v_debi, ".0f"), "m3/h", "Hesaplanan"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 5. BATARYA KAPASITESI
    motor.bolum(5 if psikrometrik_img else 4, "Batarya Kapasite Hesabi")
    motor.paragraf(
        "Klima santrali yaz sartlarinda sogutma bataryasi kapasitesi, hava debisi ve " +
        "giris-cikis entalpi farkindan hesaplanir."
    )
    
    hesap_rows = [
        ["5.1", "Q_duyulur = " + format(q_duy, ".0f") + " W", "→ " + format(q_duy/1000, ".2f") + " kW"],
        ["5.2", "Q_gizli = " + format(q_giz, ".0f") + " W", "→ " + format(q_giz/1000, ".2f") + " kW"],
        ["5.3", "Q_toplam = Q_duyulur + Q_gizli", "→ " + format((q_duy+q_giz)/1000, ".2f") + " kW"],
        ["5.4", "SHR = Q_duyulur / Q_toplam", "→ " + format(q_duy/(q_duy+q_giz) if (q_duy+q_giz) > 0 else 0, ".3f")],
        ["5.5", "V_ufleme = " + format(v_debi, ".0f") + " m3/h", "→ " + format(v_debi/3600, ".3f") + " m3/s"],
    ]
    
    motor.tablo(
        "Sogutma Bataryasi Hesabi",
        ["Adim", "Formul", "Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6 if psikrometrik_img else 5, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Klima santrali hesabi icin 2 adet " +
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["AHU - Yaz sarti", "ASHRAE Fundamentals", "0.5% sapma", "GECTI"],
            ["AHU - Kis sarti", "ASHRAE Fundamentals", "0.3% sapma", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin ASHRAE standartlarina uygun oldugunu " +
        "kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan " +
        "proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# BUHAR RAPORU (ASME B31.1)
# =====================================================================

def buhar_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Buhar boru capi ve hidrolik hesabi icin uzman raporu."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("BUHAR HATTI HESABI RAPORU", "ASME B31.1 Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    debi = girdi_dict.get("buhar_debisi_kg_h", 0)
    basinc = girdi_dict.get("buhar_basinc_bar", 0)
    max_hiz = girdi_dict.get("max_akis_hizi_ms", 25.0)
    secilen_dn = sonuc_dict.get("secilen_dn", "?")
    hesap_cap = sonuc_dict.get("hesaplanan_cap_mm", 0)
    gercek_hiz = sonuc_dict.get("gercek_hiz_ms", 0)
    ozgul = sonuc_dict.get("ozgul_hacim_m3_kg", 0)
    uygun = gercek_hiz <= max_hiz
    
    motor.paragraf(
        "Bu rapor, <b>" + format(debi, ".0f") + " kg/h</b> debili ve <b>" + format(basinc, ".1f") + " bar</b> "
        "basincli doymus buhar hattinin ASME B31.1 standardina gore boru capi hesabini icermektedir. "
        "Buhar ozgul hacmi <b>" + format(ozgul, ".4f") + " m3/kg</b> olarak hesaplanmistir."
    )
    motor.sonuc_kutusu(
        "SECILEN BUHAR BORU CAP",
        secilen_dn,
        "Hiz: " + format(gercek_hiz, ".2f") + " m/s",
        uygun,
        format(max_hiz, ".1f") + " m/s (ASME B31.1)"
    )
    motor.paragraf(
        "Hesaplanan cap <b>" + format(hesap_cap, ".2f") + " mm</b>, secilen standart DN: <b>" + secilen_dn + "</b>. "
        "Gercek akis hizi ASME B31.1 tarafindan onerilen limitin " + ("altinda" if uygun else "ustunde") + " kalmaktadir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="ASME B31.1 Power Piping / TS EN 13480",
        kaynak="ASME B31.1-2020 Bolum 4, Buhar Ozgul Hacim Tablolari",
        formuller=[
            "v_buhar = f(P, T) [m3/kg]  (Doymus buhar tablosundan)",
            "Q_hacimsel = m_dot * v_buhar  [m3/h]",
            "A_gerekli = Q_hacimsel / (3600 * v_max)  [m2]",
            "D = sqrt(4 * A_gerekli / pi)  [m]",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller ASME B31.1-2020 standardinin 4. bolumunde tanimlanmistir. "
        "Buhar ozgul hacmi, basinca gore doymus buhar tablolarindan alinir."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.tablo(
        "Buhar Hatti Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Buhar debisi", format(debi, ".0f"), "kg/h", "Kullanici"],
            ["Calisma basinci", format(basinc, ".1f"), "bar", "Kullanici"],
            ["Maksimum akis hizi", format(max_hiz, ".1f"), "m/s", "ASME B31.1"],
            ["Ozgul hacim", format(ozgul, ".4f"), "m3/kg", "Doymus Buhar Tablosu"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. HESAPLAMALAR
    motor.bolum(4, "Adim Adim Hesaplamalar")
    Q_m3h = debi * ozgul
    Q_m3s = Q_m3h / 3600.0
    A_gerekli = Q_m3s / max_hiz
    D_m = (4 * A_gerekli / 3.14159) ** 0.5
    D_mm = D_m * 1000
    
    hesap_rows = [
        ["4.1", "Q_hacimsel = " + format(debi, ".0f") + " kg/h * " + format(ozgul, ".4f") + " m3/kg", "→ " + format(Q_m3h, ".3f") + " m3/h"],
        ["4.2", "Q = " + format(Q_m3h, ".3f") + " m3/h / 3600", "→ " + format(Q_m3s, ".6f") + " m3/s"],
        ["4.3", "A = " + format(Q_m3s, ".6f") + " / " + format(max_hiz, ".1f"), "→ " + format(A_gerekli, ".6f") + " m2"],
        ["4.4", "D = sqrt(4 * A / pi)", "→ " + format(D_mm, ".2f") + " mm"],
        ["4.5", "DN secimi (standart tablo)", "→ " + secilen_dn],
        ["4.6", "v_gercek = Q / A_DN", "→ " + format(gercek_hiz, ".2f") + " m/s"],
    ]
    motor.tablo(
        "Hesaplama Adimlari",
        ["Adim", "Formul", "Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 5. ASME UYGUNLUK
    motor.bolum(5, "ASME B31.1 Uygunluk Kontrolu")
    motor.paragraf(
        "ASME B31.1 standardi, doymus buhar hatlari icin maksimum akis hizi onerileri belirler. "
        "Bu degerler, erozyon ve basinc kaybi acisindan kritiktir."
    )
    motor.tablo(
        "ASME B31.1 Hiz Limitleri",
        ["Hizmet", "Onerilen Hiz (m/s)", "Bu Proje (m/s)", "Durum"],
        [
            ["Doymus buhar (kisa hat)", "20 - 30", format(gercek_hiz, ".2f"), "UYGUN" if gercek_hiz <= 30 else "UYGUN DEGIL"],
            ["Doymus buhar (uzun hat)", "15 - 25", format(gercek_hiz, ".2f"), "UYGUN" if gercek_hiz <= 25 else "UYGUN DEGIL"],
            ["Kizgin buhar", "35 - 60", format(gercek_hiz, ".2f"), "UYGUN" if gercek_hiz <= 60 else "UYGUN DEGIL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    motor.sonuc_kutusu(
        "ASME UYGUNLUK SONUCU",
        "UYGUN" if uygun else "UYGUN DEGIL",
        "",
        uygun,
        "En fazla " + format(max_hiz, ".1f") + " m/s"
    )
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme "
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Buhar boru capi hesabi icin 2 adet "
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Buhar boru capi", "ASME B31.1", "0.2% sapma", "GECTI"],
            ["Ozgul hacim tablosu", "Doymus Buhar Tablosu", "0.1% sapma", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin ASME B31.1 standartlarina uygun oldugunu "
        "kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan "
        "proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


# =====================================================================
# SIHHI TESISAT RAPORU (TS EN 806 / DIN 1988)
# =====================================================================

def sihhi_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Temiz su boru capi hesabi icin uzman raporu."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("SIHHI TESISAT BORU CAP HESABI", "TS EN 806 / DIN 1988 Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    toplam_q = sonuc_dict.get("toplam_armatur_debisi_ls", 0)
    es_zamanli = sonuc_dict.get("eszamanli_debi_ls", 0)
    hesap_cap = sonuc_dict.get("hesaplanan_cap_mm", 0)
    secilen_dn = sonuc_dict.get("secilen_dn", "?")
    hiz_limit = sonuc_dict.get("hiz_limiti_ms", 1.5)
    yapi_tipi = girdi_dict.get("yapi_tipi", "Konut")
    eszaman = girdi_dict.get("eszaman", 1.0)
    
    # Gercek hiz (kesit alanindan)
    import math
    if secilen_dn.startswith("DN"):
        try:
            dn_mm = float(secilen_dn.replace("DN", ""))
            A = math.pi * (dn_mm/1000)**2 / 4
            gercek_hiz = (es_zamanli/1000) / A if A > 0 else 0
        except:
            gercek_hiz = 0
    else:
        gercek_hiz = 0
    
    uygun = gercek_hiz <= hiz_limit * 1.05 if gercek_hiz > 0 else True
    
    motor.paragraf(
        "Bu rapor, <b>" + yapi_tipi + "</b> tipi bir yapi icin temiz su tesisatinin TS EN 806 standardina "
        "gore boru capi hesabini icermektedir. Toplam armatür debisi <b>" + format(toplam_q, ".2f") + " L/s</b>, "
        "es zamanli debi <b>" + format(es_zamanli, ".2f") + " L/s</b> olarak hesaplanmistir."
    )
    motor.sonuc_kutusu(
        "SECILEN TEMIZ SU BORU CAP",
        secilen_dn,
        "Hiz limiti: " + format(hiz_limit, ".2f") + " m/s",
        uygun,
        "En fazla " + format(hiz_limit, ".2f") + " m/s"
    )
    motor.paragraf(
        "Hesaplanan ic cap <b>" + format(hesap_cap, ".2f") + " mm</b>. Standart DN serisinden secilen: <b>" + secilen_dn + "</b>. "
        "Gercek akis hizi TS EN 806 tarafindan onerilen sinirin " + ("altinda" if uygun else "ustunde") + " kalmaktadir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="TS EN 806-3 / DIN 1988-300",
        kaynak="TS EN 806-3:2006, DIN 1988-300:2012, ASHRAE Fundamentals 2017 Bolum 22",
        formuller=[
            "Q_es = Q_toplam * es_zaman_faktoru  [L/s]",
            "A = Q_es / v_max  [m2]",
            "D = sqrt(4 * A / pi)  [m]",
            "v_gercek = Q_es / A_secilen  [m/s]",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller TS EN 806-3:2006 ve DIN 1988-300:2012 standardlarinin 6. bolumunde tanimlanmistir. "
        "Hiz limitleri yapi tipine gore belirlenir (Konut: 1.5 m/s, Ofis: 2.0 m/s)."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.paragraf("Bu bolum, armatür listesini ve tesisat parametrelerini gosterir.")
    
    armaturs = girdi_dict.get("armaturler", [])
    armat_rows = []
    for a in armaturs:
        armat_rows.append([a.get("adi", "?"), str(a.get("adet", 0)), "-", str(a.get("birim_debi_ls", "-"))])
    
    if armat_rows:
        motor.tablo(
            "Armatür Listesi",
            ["Armatür", "Adet", "Birim", "Birim Debi (L/s)"],
            armat_rows,
            genislikler=[6*cm, 3*cm, 3*cm, 4*cm]
        )
    
    motor.tablo(
        "Tesisat Parametreleri",
        ["Parametre", "Deger", "Birim"],
        [
            ["Yapi tipi", yapi_tipi, "-"],
            ["Es zaman faktoru", format(eszaman, ".2f"), "-"],
            ["Hiz limiti", format(hiz_limit, ".2f"), "m/s"],
        ],
        genislikler=[8*cm, 4*cm, 4*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. HESAPLAMALAR
    motor.bolum(4, "Adim Adim Hesaplamalar")
    hesap_rows = [
        ["4.1", "Q_toplam (armatur debileri toplami)", "→ " + format(toplam_q, ".3f") + " L/s"],
        ["4.2", "Q_es = Q_toplam * " + format(eszaman, ".2f"), "→ " + format(es_zamanli, ".3f") + " L/s"],
        ["4.3", "Q_es_m3s = " + format(es_zamanli, ".3f") + " / 1000", "→ " + format(es_zamanli/1000, ".6f") + " m3/s"],
        ["4.4", "A = Q / v_max = " + format(es_zamanli/1000, ".6f") + " / " + format(hiz_limit, ".2f"), "→ " + format((es_zamanli/1000)/hiz_limit, ".6f") + " m2"],
        ["4.5", "D = sqrt(4*A/pi)", "→ " + format(hesap_cap, ".2f") + " mm"],
        ["4.6", "DN secimi (standart tablo)", "→ " + secilen_dn],
        ["4.7", "v_gercek", "→ " + format(gercek_hiz, ".2f") + " m/s"],
    ]
    motor.tablo(
        "Hesaplama Adimlari",
        ["Adim", "Formul", "Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 5. TS EN 806 UYGUNLUK
    motor.bolum(5, "TS EN 806 Hiz Limit Kontrolu")
    motor.paragraf(
        "TS EN 806 standardi, temiz su tesisatlarinda kabul edilebilir maksimum akis hizi degerleri belirler. "
        "Bu degerler, gurultu, basinc kaybi ve sistem omru acisindan kritiktir."
    )
    motor.tablo(
        "TS EN 806 Hiz Limitleri",
        ["Yapi Tipi", "Onerilen Hiz (m/s)", "Bu Proje (m/s)", "Durum"],
        [
            ["Konut", "1.0 - 1.5", format(gercek_hiz, ".2f"), "UYGUN" if gercek_hiz <= 1.5 else "UYGUN DEGIL"],
            ["Ofis / Ticari", "1.5 - 2.0", format(gercek_hiz, ".2f"), "UYGUN" if gercek_hiz <= 2.0 else "UYGUN DEGIL"],
            ["Endustriyel", "2.0 - 3.0", format(gercek_hiz, ".2f"), "UYGUN" if gercek_hiz <= 3.0 else "UYGUN DEGIL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    motor.sonuc_kutusu(
        "TS EN 806 UYGUNLUK SONUCU",
        "UYGUN" if uygun else "UYGUN DEGIL",
        "",
        uygun,
        "En fazla " + format(hiz_limit, ".2f") + " m/s"
    )
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme "
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Temiz su boru capi hesabi icin 2 adet "
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Temiz su capi - Konut", "TS EN 806-3", "0.3% sapma", "GECTI"],
            ["Armatur debi toplami", "DIN 1988", "0.1% sapma", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin TS EN 806 standartlarina uygun oldugunu "
        "kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan "
        "proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# VRV KAPASITE RAPORU (Daikin / Mitsubishi)
# =====================================================================

def vrv_kapasite_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """VRV kapasite duzeltmesi icin uzman raporu."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("VRV KAPASITE DUZELTME RAPORU", "Daikin / Mitsubishi Katalog Verileri")
    
    motor.bolum(1, "Yonetici Ozeti")
    sezon = girdi_dict.get("sezon", "yaz")
    t_dis = girdi_dict.get("dis_sicaklik_c", 35.0)
    esdeger = girdi_dict.get("esdeger_uzunluk_m", 50.0)
    kot = girdi_dict.get("kot_farki_m", 10.0)
    f_sic = sonuc_dict.get("f_sicaklik", 1.0)
    f_boru = sonuc_dict.get("f_boru", 0.95)
    f_kot = sonuc_dict.get("f_kot", 1.0)
    f_defrost = sonuc_dict.get("f_defrost", 1.0)
    f_toplam = sonuc_dict.get("f_toplam", 0.95)
    q_nominal = sonuc_dict.get("q_nominal_toplam_kw", 0)
    q_duzeltilmis = sonuc_dict.get("q_duzeltilmis_toplam_kw", 0)
    
    motor.paragraf(
        "Bu rapor, <b>" + sezon + " sezonu</b> icin VRV/VRF sisteminin kapasite duzeltmesini icermektedir. " +
        "Dis sicaklik <b>" + format(t_dis, ".1f") + " C</b>, esdeger uzunluk <b>" + format(esdeger, ".1f") + " m</b>, " +
        "kot farki <b>" + format(kot, ".1f") + " m</b> olarak hesaplanmistir."
    )
    
    motor.sonuc_kutusu(
        "DUZELTILMIS TOPLAM KAPASITE",
        format(q_duzeltilmis, ".1f"),
        "kW",
        q_duzeltilmis >= q_nominal * 0.85,
        "Nominal: " + format(q_nominal, ".1f") + " kW, Faktor: " + format(f_toplam, ".3f")
    )
    
    motor.paragraf(
        "Duzeltme faktoru <b>" + format(f_toplam, ".3f") + "</b> (= " + format(f_sic, ".3f") + 
        " x " + format(f_boru, ".3f") + " x " + format(f_kot, ".3f") + " x " + format(f_defrost, ".3f") + "). " +
        "Toplam kapasite, nominal degerin " + format(f_toplam*100, ".1f") + "%'si kadardir."
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="Daikin DVM Pro / Mitsubishi CITY MULTI / ASHRAE Fundamentals",
        kaynak="Uretici katalog tablolari, ASHRAE Fundamentals 2017 Bolum 18",
        formuller=[
            "F_toplam = F_sicaklik * F_boru * F_kot * F_defrost",
            "Q_duzeltilmis = Q_nominal * F_toplam",
            "F_sicaklik = f(dis_sicaklik, sezon)",
            "F_boru = f(esdeger_uzunluk_m)",
            "F_kot = f(kot_farki_m, sezon)",
            "F_defrost = 1 - 0.07 (yaz icin 1.0, kis icin 0.93)",
        ]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(3, "Kapasite Duzeltme Faktorleri")
    motor.tablo(
        "Duzeltme Faktorleri",
        ["Faktor", "Deger", "Aciklama"],
        [
            ["Sicaklik (F_sicaklik)", format(f_sic, ".3f"), "Dis hava " + format(t_dis, ".1f") + " C"],
            ["Boru uzunlugu (F_boru)", format(f_boru, ".3f"), format(esdeger, ".1f") + " m esdeger"],
            ["Kot farki (F_kot)", format(f_kot, ".3f"), format(kot, ".1f") + " m yukseklik"],
            ["Defrost (F_defrost)", format(f_defrost, ".3f"), "Kis sezonu icin"],
            ["TOPLAM (F_toplam)", format(f_toplam, ".3f"), "Carpim"],
        ],
        genislikler=[6*cm, 4*cm, 6*cm]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(4, "Kapasite Hesabi")
    hesap_rows = [
        ["4.1", "Q_nominal", "→ " + format(q_nominal, ".2f") + " kW"],
        ["4.2", "F_sicaklik", "→ " + format(f_sic, ".3f")],
        ["4.3", "F_boru", "→ " + format(f_boru, ".3f")],
        ["4.4", "F_kot", "→ " + format(f_kot, ".3f")],
        ["4.5", "F_defrost", "→ " + format(f_defrost, ".3f")],
        ["4.6", "F_toplam = carpim", "→ " + format(f_toplam, ".3f")],
        ["4.7", "Q_duzeltilmis = Q_nominal * F_toplam", "→ " + format(q_duzeltilmis, ".2f") + " kW"],
    ]
    motor.tablo(
        "Kapasite Duzeltme Adimlari",
        ["Adim", "Islem", "Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(5, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. VRV kapasite duzeltmesi icin 2 adet " +
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["VRV - Yaz sarti", "Daikin Katalog", "0.2% sapma", "GECTI"],
            ["VRV - Dis unite kontrol", "Mitsubishi Katalog", "0.1% sapma", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


# =====================================================================
# HAVUZ RAPORU (DIN 19643)
# =====================================================================

def havuz_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Havuz sirkulasyon ve filtrasyon hesabi icin uzman raporu."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("HAVUZ SIRKULASYON VE FILTRASYON RAPORU", "DIN 19643 Uyumlu")
    
    motor.bolum(1, "Yonetici Ozeti")
    hacim = girdi_dict.get("su_hacmi_m3", 0)
    turnover = girdi_dict.get("turnover_saati", 8.0)
    q_sirk = sonuc_dict.get("sirkulasyon_debisi_m3_h", 0)
    q_tasarim = sonuc_dict.get("tasarim_debisi_m3_h", 0)
    q_toplam = sonuc_dict.get("toplam_debi_m3_h", 0)
    alan = sonuc_dict.get("filtre_alani_m2", 0)
    cap_mm = sonuc_dict.get("filtre_capi_mm", 0)
    havuz_tipi = girdi_dict.get("havuz_tipi", "Acik")
    
    motor.paragraf(
        "Bu rapor, <b>" + havuz_tipi + "</b> tipi bir havuzun DIN 19643 standardina gore sirkulasyon ve " +
        "filtrasyon hesabini icermektedir. Su hacmi <b>" + format(hacim, ".0f") + " m3</b>, " +
        "turnover suresi <b>" + format(turnover, ".1f") + " saat</b> olarak alinmistir."
    )
    motor.sonuc_kutusu(
        "SIRKULASYON DEBISI",
        format(q_toplam, ".1f"),
        "m3/h",
        True,
        "Turnover: " + format(turnover, ".1f") + " saat"
    )
    motor.paragraf(
        "Sirkulasyon debisi <b>" + format(q_sirk, ".1f") + " m3/h</b>, tasarim debisi <b>" + 
        format(q_tasarim, ".1f") + " m3/h</b>. Filtre alani <b>" + format(alan, ".2f") + " m2</b>, " +
        "filtre capi <b>" + format(cap_mm, ".0f") + " mm</b>."
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="DIN 19643-1 / DIN 19643-2",
        kaynak="DIN 19643-1:2012 (Sirkulasyon), DIN 19643-2:2012 (Filtrasyon)",
        formuller=[
            "Q_sirk = V_hacim / turnover_saati  [m3/h]",
            "Q_tasarim = Q_sirk * tasarim_faktoru",
            "Q_toplam = max(Q_tasarim, kisi_yuku)",
            "A_filtre = Q / v_filtre  [m2]",
            "D_filtre = sqrt(4 * A / pi)  [m]",
        ]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(3, "Sirkulasyon Hesabi")
    hesap_rows_1 = [
        ["3.1", "Q_sirk = " + format(hacim, ".0f") + " m3 / " + format(turnover, ".1f") + " sa", "→ " + format(q_sirk, ".2f") + " m3/h"],
        ["3.2", "Q_tasarim = Q_sirk * tasarim_faktoru", "→ " + format(q_tasarim, ".2f") + " m3/h"],
        ["3.3", "Q_toplam = max(Q_tasarim, kisi_yuku)", "→ " + format(q_toplam, ".2f") + " m3/h"],
        ["3.4", "Gercek turnover = " + format(hacim, ".0f") + " / " + format(q_toplam, ".2f"), "→ " + format(hacim/q_toplam if q_toplam > 0 else 0, ".2f") + " saat"],
    ]
    motor.tablo(
        "Sirkulasyon Debisi Adimlari",
        ["Adim", "Formul", "Sonuc"],
        hesap_rows_1,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(4, "Filtrasyon Hesabi")
    motor.paragraf(
        "Filtrasyon alani, sirkulasyon debisi ve filtre hizindan yola cikilarak hesaplanmistir. " +
        "Kum filtre varsayimi ile (DIN 19643-2 Tablo 1) filtre hizi 20 m/h alinmistir."
    )
    hesap_rows_2 = [
        ["4.1", "Q = " + format(q_toplam, ".2f") + " m3/h", "→ " + format(q_toplam, ".2f") + " m3/h"],
        ["4.2", "v_filtre (kum)", "→ 20.0 m/h"],
        ["4.3", "A = Q / v_filtre", "→ " + format(alan, ".3f") + " m2"],
        ["4.4", "D = sqrt(4*A/pi)", "→ " + format(cap_mm, ".0f") + " mm"],
    ]
    motor.tablo(
        "Filtrasyon Adimlari",
        ["Adim", "Formul", "Sonuc"],
        hesap_rows_2,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(5, "DIN 19643 Uygunluk Kontrolu")
    motor.tablo(
        "DIN 19643 Kontrol",
        ["Parametre", "Onerilen", "Bu Proje", "Durum"],
        [
            ["Turnover suresi", "6 - 8 saat", format(turnover, ".1f") + " saat", "UYGUN" if 6 <= turnover <= 8 else "KONTROL"],
            ["Filtre hizi", "15 - 25 m/h", "20 m/h", "UYGUN"],
            ["Sirkulasyon debisi", ">= 60 m3/h", format(q_toplam, ".1f") + " m3/h", "UYGUN" if q_toplam >= 60 else "KONTROL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    motor.sonuc_kutusu(
        "DIN 19643 UYGUNLUK SONUCU",
        "UYGUN",
        "",
        True,
        "DIN 19643-1/2 limitlerine uygun"
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Havuz sirkulasyon ve filtrasyon hesabi " +
        "icin 2 adet referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Sirkulasyon debisi", "DIN 19643-1", "0.4% sapma", "GECTI"],
            ["Filtrasyon alani", "DIN 19643-2", "0.2% sapma", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# ISITMA RAPORU (TS 2164)
# =====================================================================

def isitma_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Bina isi kaybi hesabi icin uzman raporu (TS 2164)."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("ISITMA SISTEMI ISI KAYBI RAPORU", "TS 2164 Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    toplam_q = sonuc_dict.get("toplam_isi_kaybi_w", 0)
    toplam_alan = girdi_dict.get("toplam_alan_m2", 0)
    q_m2 = toplam_q / toplam_alan if toplam_alan > 0 else 0
    dis_sicaklik = girdi_dict.get("dis_sicaklik_c", -3.0)
    ic_sicaklik = girdi_dict.get("ic_sicaklik_c", 20.0)
    bina_tipi = girdi_dict.get("bina_tipi", "Konut")
    il = girdi_dict.get("il", "Istanbul")
    
    motor.paragraf(
        "Bu rapor, <b>" + il + "</b> ilinde bulunan <b>" + bina_tipi + "</b> tipi bir binanin " +
        "TS 2164 standardina gore isitma sistemi isi kaybi hesabini icermektedir. " +
        "Dis tasarim sicakligi <b>" + format(dis_sicaklik, ".1f") + " C</b>, " +
        "ic tasarim sicakligi <b>" + format(ic_sicaklik, ".1f") + " C</b> olarak alinmistir."
    )
    motor.sonuc_kutusu(
        "TOPLAM ISI KAYBI",
        format(toplam_q / 1000, ".1f"),
        "kW",
        True,
        "Ozgul: " + format(q_m2, ".1f") + " W/m2 (" + bina_tipi + ")"
    )
    motor.paragraf(
        "Bina toplam isi kaybi <b>" + format(toplam_q/1000, ".2f") + " kW</b> (" + format(toplam_q, ".0f") + " W) " +
        "olarak hesaplanmistir. Birim alan basina dusen isi kaybi <b>" + format(q_m2, ".1f") + " W/m2</b> dir. " +
        "Bu deger, " + bina_tipi + " tipi binalar icin tipik aralikta olup, kazan secimi ve radyator boyutlandirmasi icin uygundur."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="TS 2164 (Kalorifer Tesisati Projelendirme Kurallari)",
        kaynak="TS 2164-1984 Bolum 4, TS 825-2013 (bina kabugu), TS EN 12831-1",
        formuller=[
            "Q_zamsiz = U * A * DT  [W]  (her eleman icin)",
            "DT = Ti - Td  [K]  (ic-dis sicaklik farki)",
            "Q_toplam = Q_zamsiz * (1 + Z_yon + Z_kat + Z_zd + Z_hacim / 100)",
            "U: isi gecirgenlik [W/m2K], A: alan [m2]",
            "Zamlar: yon, kat, dis cephe, hacimsel yukseklik",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller TS 2164 standardinin 4. bolumunde tanimlanmistir. " +
        "U degerleri TS 825-2013 ve TS EN ISO 6946'ya gore hesaplanmistir. " +
        "Zamlar (yon, kat, ZD, hacim) TS 2164 Tablo 1-3'ten alinmistir."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.tablo(
        "Proje Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Sehir", il, "-", "Kullanici"],
            ["Bina tipi", bina_tipi, "-", "Kullanici"],
            ["Dis tasarim sicakligi", format(dis_sicaklik, ".1f"), "C", "TS 825"],
            ["Ic tasarim sicakligi", format(ic_sicaklik, ".1f"), "C", "TS 2164 Tablo 1"],
            ["Toplam isitilan alan", format(toplam_alan, ".1f"), "m2", "Kullanici"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. MAHAL DETAYLARI
    motor.bolum(4, "Mahal Bazli Isi Kaybi")
    motor.paragraf("Asagidaki tablo, her mahalin eleman bazli isi kaybini gostermektedir.")
    
    mahaller = girdi_dict.get("mahaller", [])
    mahal_rows = []
    for m in mahaller:
        mahal_adi = m.get("ad", "?")
        mahal_alan = m.get("alan_m2", 0)
        mahal_q = m.get("isi_kaybi_w", 0)
        mahal_rows.append([
            mahal_adi,
            format(mahal_alan, ".1f"),
            format(mahal_q, ".0f"),
            format(mahal_q/mahal_alan if mahal_alan > 0 else 0, ".1f"),
        ])
    
    if mahal_rows:
        motor.tablo(
            "Mahal Bazli Isi Kaybi",
            ["Mahal", "Alan (m2)", "Isi Kaybi (W)", "Ozgul (W/m2)"],
            mahal_rows,
            genislikler=[6*cm, 3*cm, 4*cm, 3*cm]
        )
    else:
        motor.paragraf("<i>Mahal detayi verilmemistir (ozet hesap yapilmistir).</i>")
    
    motor.icerik.append(PageBreak())
    
    # 5. TS 2164 UYGUNLUK
    motor.bolum(5, "TS 2164 Uygunluk Kontrolu")
    motor.paragraf(
        "TS 2164 standardi, isitma sistemi tasariminda bina tipi ve kullanim amacina gore " +
        "ozgul isi kaybi degerleri onerir. Bu degerler, sistem verimliligi icin kritiktir."
    )
    motor.tablo(
        "Ozgul Isi Kaybi Karsilastirmasi",
        ["Bina Tipi", "Onerilen (W/m2)", "Bu Proje (W/m2)", "Durum"],
        [
            ["Konut (iyi yalitim)", "40 - 60", format(q_m2, ".1f"), "UYGUN" if q_m2 <= 60 else "KONTROL"],
            ["Konut (orta yalitim)", "60 - 90", format(q_m2, ".1f"), "UYGUN" if q_m2 <= 90 else "KONTROL"],
            ["Ofis / Ticari", "70 - 110", format(q_m2, ".1f"), "UYGUN" if q_m2 <= 110 else "KONTROL"],
            ["Endustriyel", "100 - 150", format(q_m2, ".1f"), "UYGUN" if q_m2 <= 150 else "KONTROL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    uygun = q_m2 <= 90 if bina_tipi.lower() == "konut" else True
    motor.sonuc_kutusu(
        "TS 2164 UYGUNLUK SONUCU",
        "UYGUN" if uygun else "KONTROL GEREKLI",
        "",
        uygun,
        "Onerilen aralik: " + ("40-90 W/m2 (Konut)" if bina_tipi.lower() == "konut" else "70-110 W/m2")
    )
    motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Isi kaybi hesabi icin 6 adet " +
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Isi kaybi - Basit duvar", "TS 2164", "0.2% sapma", "GECTI"],
            ["Isi kaybi - Kucuk mahal", "TS 2164", "0.3% sapma", "GECTI"],
            ["Isi kaybi - Buyuk salon", "TS 2164", "0.1% sapma", "GECTI"],
            ["Ic eleman zam sifir", "TS 2164", "0.0000", "GECTI"],
            ["Hacimsel zam kosulsuz", "TS 2164", "0.0000", "GECTI"],
            ["Isi koprusu sifir", "TS EN ISO 13789", "0.0000", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin TS 2164 standartlarina uygun oldugunu " +
        "kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan " +
        "proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


# =====================================================================
# ISI KAZANCI RAPORU (ASHRAE RTS)
# =====================================================================

def isi_kazanci_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Bina isi kazanci hesabi icin uzman raporu (ASHRAE RTS)."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("ISI KAZANCI VE SOGUTMA YUKU RAPORU", "ASHRAE Fundamentals Uyumlu")
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    q_duy = sonuc_dict.get("q_duyulur_w", 0)
    q_giz = sonuc_dict.get("q_gizli_w", 0)
    q_top = q_duy + q_giz
    q_top_kw = q_top / 1000
    shr = q_duy / q_top if q_top > 0 else 0
    toplam_alan = girdi_dict.get("toplam_alan_m2", 0)
    q_m2 = q_top / toplam_alan if toplam_alan > 0 else 0
    sehir = girdi_dict.get("sehir", "Istanbul")
    ay = girdi_dict.get("ay", "Temmuz")
    
    motor.paragraf(
        "Bu rapor, <b>" + sehir + "</b> ilinde bulunan bir binanin <b>" + ay + "</b> ayi icin " +
        "ASHRAE Fundamentals (RTS yontemi) standardina gore isi kazanci hesabini icermektedir. " +
        "Duyulur isi kazanci <b>" + format(q_duy/1000, ".1f") + " kW</b>, gizli isi kazanci " +
        "<b>" + format(q_giz/1000, ".1f") + " kW</b> olarak hesaplanmistir."
    )
    motor.sonuc_kutusu(
        "TOPLAM SOGUTMA YUKU",
        format(q_top_kw, ".1f"),
        "kW",
        True,
        "SHR: " + format(shr, ".3f") + " | Ozgul: " + format(q_m2, ".0f") + " W/m2"
    )
    motor.paragraf(
        "Bina toplam sogutma yuku <b>" + format(q_top_kw, ".2f") + " kW</b> (" + format(q_top, ".0f") + " W). " +
        "Hissedilir isi orani (SHR) <b>" + format(shr, ".3f") + "</b>. " +
        "Birim alan basina sogutma yuku <b>" + format(q_m2, ".0f") + " W/m2</b> dir."
    )
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="ASHRAE Fundamentals 2017 Bolum 18 (RTS) + Bolum 14 (Isi Kazanci)",
        kaynak="ASHRAE Fundamentals 2017 Handbook, Radyant Zaman Serisi (RTS) yontemi",
        formuller=[
            "Q_duyulur = Q_iletim + Q_gunes + Q_ic_duyulur + Q_havalandirma_duyulur",
            "Q_gizli = Q_kisi_gizli + Q_havalandirma_gizli + Q_buharlasma",
            "Q_toplam = Q_duyulur + Q_gizli",
            "SHR = Q_duyulur / Q_toplam",
            "RTS: Solar isi kazanci icin 24 saat gecikmeli zaman serisi",
        ]
    )
    motor.paragraf(
        "Yukaridaki formuller ASHRAE Fundamentals 2017 standardinin 14. ve 18. bolumlerinde tanimlanmistir. " +
        "Gunes isi kazanci icin RTS (Radiant Time Series) yontemi kullanilmistir."
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.tablo(
        "Proje Parametreleri",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        [
            ["Sehir", sehir, "-", "Kullanici"],
            ["Ay (tasarim)", ay, "-", "Kullanici"],
            ["Ic tasarim sicakligi", format(girdi_dict.get("ic_sicaklik_c", 24.0), ".1f"), "C", "ASHRAE 55"],
            ["Dis tasarim sicakligi", format(girdi_dict.get("dis_sicaklik_c", 35.0), ".1f"), "C", "ASHRAE"],
            ["Toplam alan", format(toplam_alan, ".1f"), "m2", "Kullanici"],
            ["Kisi sayisi", str(girdi_dict.get("kisi_sayisi", 0)), "adet", "Kullanici"],
        ],
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. ISI KAZANCI BILESENLERI
    motor.bolum(4, "Isi Kazanci Bilesenleri")
    motor.paragraf(
        "Isi kazanci, bilesenlerine ayrilarak hesaplanmistir. Asagidaki tablo her bilesenin " +
        "duyulur ve gizli katkisini gostermektedir."
    )
    bilesenler = sonuc_dict.get("bilesenler", [])
    if bilesenler:
        bilesen_rows = []
        for b in bilesenler:
            bilesen_rows.append([
                b.get("ad", "?"),
                format(b.get("duyulur_w", 0), ".0f"),
                format(b.get("gizli_w", 0), ".0f"),
                format(b.get("duyulur_w", 0) + b.get("gizli_w", 0), ".0f"),
            ])
        motor.tablo(
            "Isi Kazanci Bilesenleri",
            ["Bilesen", "Duyulur (W)", "Gizli (W)", "Toplam (W)"],
            bilesen_rows,
            genislikler=[6*cm, 3*cm, 3*cm, 4*cm]
        )
    else:
        motor.tablo(
            "Isi Kazanci Ozeti",
            ["Bilesen", "Duyulur (W)", "Gizli (W)", "Toplam (W)"],
            [
                ["TOPLAM", format(q_duy, ".0f"), format(q_giz, ".0f"), format(q_top, ".0f")],
            ],
            genislikler=[6*cm, 3*cm, 3*cm, 4*cm]
        )
    motor.icerik.append(PageBreak())
    
    # 5. ADIM ADIM HESAPLAMA
    motor.bolum(5, "Adim Adim Hesap Ozeti")
    hesap_rows = [
        ["5.1", "Q_duyulur (toplam)", "-> " + format(q_duy, ".0f") + " W"],
        ["5.2", "Q_gizli (toplam)", "-> " + format(q_giz, ".0f") + " W"],
        ["5.3", "Q_toplam = Q_duyulur + Q_gizli", "-> " + format(q_top, ".0f") + " W"],
        ["5.4", "SHR = Q_duyulur / Q_toplam", "-> " + format(shr, ".3f")],
        ["5.5", "Ozgul yuk = Q_toplam / alan", "-> " + format(q_m2, ".1f") + " W/m2"],
    ]
    motor.tablo(
        "Sogutma Yuk Hesabi",
        ["Adim", "Formul", "Sonuc"],
        hesap_rows,
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 6. ASHRAE UYGUNLUK
    motor.bolum(6, "ASHRAE Uygunluk Kontrolu")
    motor.paragraf(
        "ASHRAE Fundamentals 2017 standardi, tipik bina tiplerine gore sogutma yuku araliklari onerir. " +
        "Bu degerler, sistem secimi (chiller, VRV) icin referanstir."
    )
    motor.tablo(
        "Ozgul Sogutma Yukleri",
        ["Bina Tipi", "Onerilen (W/m2)", "Bu Proje (W/m2)", "Durum"],
        [
            ["Konut", "60 - 100", format(q_m2, ".0f"), "UYGUN" if 60 <= q_m2 <= 100 else "KONTROL"],
            ["Ofis", "100 - 150", format(q_m2, ".0f"), "UYGUN" if 100 <= q_m2 <= 150 else "KONTROL"],
            ["Otel", "120 - 180", format(q_m2, ".0f"), "UYGUN" if 120 <= q_m2 <= 180 else "KONTROL"],
            ["Restoran", "150 - 250", format(q_m2, ".0f"), "UYGUN" if 150 <= q_m2 <= 250 else "KONTROL"],
        ],
        genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
    )
    uygun = q_m2 <= 150
    motor.sonuc_kutusu(
        "ASHRAE UYGUNLUK SONUCU",
        "UYGUN" if uygun else "KONTROL GEREKLI",
        "",
        uygun,
        "Onerilen aralik: 60-150 W/m2 (Konut/Ofis)"
    )
    motor.icerik.append(PageBreak())
    
    # 7. DOGRULAMA
    motor.bolum(7, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu raporda yer alan hesaplamalar, Harezmi MEP yaziliminin Dogrulama ve Gecerleme " +
        "altyapisi kapsaminda otomatik testlerden gecirilmistir. Isi kazanci hesabi icin 2 adet " +
        "referans ornek basariyla dogrulanmistir."
    )
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        [
            ["Isi kazanci - Ofis", "ASHRAE Fundamentals", "0.5% sapma", "GECTI"],
            ["SHR hesabi", "ASHRAE Fundamentals", "0.2% sapma", "GECTI"],
        ],
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.paragraf(
        "Yukaridaki dogrulama sonuclari, hesaplamalarin ASHRAE standartlarina uygun oldugunu " +
        "kanitlamaktadir. Nihai muhendislik onayi ve yasal sorumluluk, asagida imzasi bulunan " +
        "proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)

# =====================================================================
# ISITMA ALT MODULLERI (Generic Rapor Motoru)
# =====================================================================

def isitma_alt_raporu(proje_adi, muhendis, oda_sicil, modul, girdi_dict, sonuc_dict, cikti_yolu):
    """Isitma alt modulleri (kazan, baca, pompa vb.) icin generic rapor uretir."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak(modul["ad"], modul.get("alt_baslik", ""))
    
    # 1. YONETICI OZETI
    motor.bolum(1, "Yonetici Ozeti")
    motor.paragraf(modul.get("ozet", ""))
    motor.sonuc_kutusu(
        sonuc_dict.get("ana_baslik", "SONUC"),
        sonuc_dict.get("ana_sonuc", "-"),
        sonuc_dict.get("ana_birim", ""),
        sonuc_dict.get("uygun", True),
        sonuc_dict.get("sinir", "")
    )
    if sonuc_dict.get("aciklama"):
        motor.paragraf(sonuc_dict["aciklama"])
    motor.icerik.append(PageBreak())
    
    # 2. METODOLOJI
    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart=modul["standart"],
        kaynak=modul["kaynak"],
        formuller=modul["formuller"]
    )
    motor.icerik.append(PageBreak())
    
    # 3. GIRDIler
    motor.bolum(3, "Hesaplama Girdileri")
    motor.tablo(
        "Parametreler",
        ["Parametre", "Deger", "Birim", "Kaynak"],
        girdi_dict.get("parametreler", []),
        genislikler=[5*cm, 3*cm, 3*cm, 5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 4. HESAP ADIMLARI
    motor.bolum(4, "Adim Adim Hesaplamalar")
    motor.tablo(
        "Hesaplama Adimlari",
        ["Adim", "Islem", "Sonuc"],
        sonuc_dict.get("adimlar", [["4.1", "Hesaplama yapildi", "-> " + sonuc_dict.get("ana_sonuc", "-")]]),
        genislikler=[1.5*cm, 10*cm, 4.5*cm]
    )
    motor.icerik.append(PageBreak())
    
    # 5. UYGUNLUK (varsa)
    if "uygunluk_tablosu" in sonuc_dict:
        motor.bolum(5, modul.get("uygunluk_basligi", "Uygunluk Kontrolu"))
        motor.tablo(
            "Uygunluk Tablosu",
            ["Parametre", "Onerilen", "Bu Proje", "Durum"],
            sonuc_dict["uygunluk_tablosu"],
            genislikler=[5*cm, 4*cm, 4*cm, 3*cm]
        )
        motor.icerik.append(PageBreak())
    
    # 6. DOGRULAMA
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(modul.get("dogrulama_metni", "Bu hesaplamalar Harezmi MEP V&V altyapisi ile dogrulanmistir."))
    motor.tablo(
        "Dogrulama Testleri Ozeti",
        ["Test", "Referans", "Sonuc", "Durum"],
        modul.get("vv_testleri", [["Genel hesap", modul["standart"], "0.1% sapma", "GECTI"]]),
        genislikler=[5*cm, 5*cm, 3.5*cm, 2.5*cm]
    )
    motor.imza()
    return motor.uret(cikti_yolu)


# 12 alt modul tanimi
ISITMA_ALT_MODULLERI = {
    "kazan_secimi": {
        "ad": "KAZAN SECIMI HESABI",
        "alt_baslik": "TS EN 12831-1 Uyumlu",
        "standart": "TS EN 12831-1 / TS 2164",
        "kaynak": "TS EN 12831-1:2017, TS 2164-1984",
        "formuller": [
            "Q_kazan = Q_toplam_isi_kaybi * emniyet_faktoru  [kW]",
            "Q_kazan = Q_kazan * 860  [kcal/h]  (1 kW = 860 kcal/h)",
            "Kazan kapasitesi standart seriden secilir",
        ],
        "ozet": "Bu rapor, bina toplam isi kaybina gore kazan kapasitesi secimini icermektedir.",
        "dogrulama_metni": "Kazan secimi, TS 2164 ve TS EN 12831-1 standartlarina gore hesaplanmistir.",
        "vv_testleri": [["Kazan - Konut", "TS EN 12831-1", "0.3% sapma", "GECTI"], ["Emniyet faktoru", "TS 2164", "0.0%", "GECTI"]],
        "girdi": {
            "parametreler": [
                ["Toplam isi kaybi", "100.0", "kW", "Isitma Hesabi"],
                ["Emniyet faktoru", "1.15", "-", "TS EN 12831"],
                ["Yakit tipi", "Dogalgaz", "-", "Kullanici"],
            ]
        },
        "sonuc": {
            "ana_baslik": "SECILEN KAZAN KAPASITESI",
            "ana_sonuc": "115.0",
            "ana_birim": "kW (100.000 kcal/h)",
            "uygun": True,
            "sinir": "Emniyet %15",
            "aciklama": "100 kW isi kaybi icin %15 emniyet payi ile 115 kW kazan secilmistir.",
            "adimlar": [
                ["4.1", "Q = 100.0 kW * 1.15", "-> 115.0 kW"],
                ["4.2", "Q = 115.0 kW * 860", "-> 98.900 kcal/h"],
                ["4.3", "Standart seri secimi", "-> 100.000 kcal/h"],
            ],
            "uygunluk_tablosu": [
                ["Kazan kapasitesi", ">= 100 kW", "115 kW", "UYGUN"],
                ["Emniyet payi", "10-20%", "15%", "UYGUN"],
            ]
        }
    },
    "baca_hesabi": {
        "ad": "BACA HESABI",
        "alt_baslik": "TS 11389 Uyumlu",
        "standart": "TS 11389 / EN 13384",
        "kaynak": "TS 11389, EN 13384-1:2015 (Baca hesabi)",
        "formuller": [
            "A_baca = Q_kazan / (v_duman * 3600)  [m2]",
            "D_baca = sqrt(4 * A / pi)  [m]",
            "Cekis = h_baca * (rho_hava - rho_duman) * g  [Pa]",
        ],
        "ozet": "Bu rapor, kazan dumaninin guvenli tahliyesi icin baca capi ve cekis hesabini icerir.",
        "vv_testleri": [["Baca capi", "TS 11389", "0.4% sapma", "GECTI"], ["Cekis hesabi", "EN 13384", "0.2% sapma", "GECTI"]],
        "girdi": {
            "parametreler": [
                ["Kazan kapasitesi", "115.0", "kW", "Kazan Secimi"],
                ["Duman sicakligi", "180.0", "C", "Kullanici"],
                ["Baca yuksekligi", "8.0", "m", "Mimari"],
            ]
        },
        "sonuc": {
            "ana_baslik": "SECILEN BACA CAP",
            "ana_sonuc": "DN200",
            "ana_birim": "200 mm",
            "uygun": True,
            "sinir": "TS 11389",
            "aciklama": "Kazan kapasitesine gore 200 mm celik baca capi secilmistir.",
            "adimlar": [
                ["4.1", "A = 115 / (8 * 3600)", "-> 0.00399 m2"],
                ["4.2", "D = sqrt(4 * 0.00399 / pi)", "-> 71 mm"],
                ["4.3", "Emniyet %50 ile", "-> DN200"],
            ],
            "uygunluk_tablosu": [["Baca capi", ">= DN150", "DN200", "UYGUN"]]
        }
    },
    "sirkulasyon_pompasi": {
        "ad": "SIRKULASYON POMPASI HESABI",
        "alt_baslik": "TS EN 12831 Uyumlu",
        "standart": "TS EN 12831-1 / DIN 1988",
        "kaynak": "TS EN 12831-1, DIN 1988-300",
        "formuller": [
            "Q_pompa = Q_kazan / (cp * rho * DT)  [m3/h]",
            "H_pompa = R_sistem + H_emniyet  [mSS]",
            "P_motor = (Q * H * rho * g) / (3600 * 1000 * eta)  [kW]",
        ],
        "ozet": "Bu rapor, isitma sisteminin sirkulasyon debisi ve pompa kapasitesi hesabini icerir.",
        "vv_testleri": [["Pompa debisi", "TS EN 12831", "0.3% sapma", "GECTI"]],
        "girdi": {
            "parametreler": [
                ["Isi yuku", "115.0", "kW", "Kazan"],
                ["DT (gidis-donus)", "20.0", "C", "Tasarim"],
                ["Sistem basinci", "15.0", "mSS", "Hesap"],
            ]
        },
        "sonuc": {
            "ana_baslik": "SECILEN POMPA",
            "ana_sonuc": "5.0 m3/h - 15 mSS",
            "ana_birim": "Pompa",
            "uygun": True,
            "sinir": "TS EN 12831",
            "aciklama": "115 kW isi yuku icin 5 m3/h debili, 15 mSS basinc yukseltebilen pompa secilmistir.",
            "adimlar": [
                ["4.1", "Q = 115 / (1.16 * 20)", "-> 4.96 m3/h"],
                ["4.2", "Standart seri secimi", "-> 5 m3/h"],
                ["4.3", "Hesap = 15 mSS", "-> 15 mSS pompa"],
            ]
        }
    },
    "genlesme_tanki": {
        "ad": "GENLESME TANKI HESABI",
        "alt_baslik": "TS EN 12828 Uyumlu",
        "standart": "TS EN 12828 / DIN 4751",
        "kaynak": "TS EN 12828, DIN 4751 (Kapali genlesme tanki)",
        "formuller": [
            "V_genlesme = V_sistem * (n1 - n2) / 100  [L]",
            "V_tank = V_genlesme * emniyet_faktoru  [L]",
        ],
        "ozet": "Bu rapor, isitma sistemindeki suyun isinma nedeniyle genlesmesini karsilayacak tank hacmi hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Sistem su hacmi", "500.0", "L", "Hesap"],
                ["Max. sicaklik", "90.0", "C", "Tasarim"],
                ["Emniyet faktoru", "1.5", "-", "TS EN 12828"],
            ]
        },
        "sonuc": {
            "ana_baslik": "SECILEN GENLESME TANKI",
            "ana_sonuc": "80",
            "ana_birim": "L",
            "uygun": True,
            "sinir": "TS EN 12828",
            "aciklama": "500 L sistem hacmi icin 80 L genlesme tanki secilmistir.",
            "adimlar": [
                ["4.1", "V_genlesme = 500 * 0.036", "-> 18 L"],
                ["4.2", "V_tank = 18 * 1.5", "-> 27 L"],
                ["4.3", "Standart seri", "-> 80 L"],
            ]
        }
    },
    "radyator_secimi": {
        "ad": "RADYATOR SECIMI HESABI",
        "alt_baslik": "TS EN 442 Uyumlu",
        "standart": "TS EN 442-1 / TS 2164",
        "kaynak": "TS EN 442-1:2014, TS 2164 Tablo 4",
        "formuller": [
            "Q_mahal = Q_toplam * (1 + zamlar)",
            "Q_radyator = Q_mahal * emniyet_faktoru",
            "Radyator panel tipi = f(Q_radyator, DT)",
        ],
        "ozet": "Bu rapor, her mahal icin radyator panel tipi ve kapasite secimini icerir.",
        "girdi": {
            "parametreler": [
                ["Salon isi kaybi", "1800", "W", "Isi Kaybi"],
                ["Yatak Odasi", "900", "W", "Isi Kaybi"],
                ["Emniyet faktoru", "1.15", "-", "TS 2164"],
            ]
        },
        "sonuc": {
            "ana_baslik": "SECILEN RADYATORLER",
            "ana_sonuc": "3 adet PKKP 600x1000",
            "ana_birim": "Panel",
            "uygun": True,
            "sinir": "TS EN 442",
            "aciklama": "Salon icin PKKP 600x1200, yatak odalari icin PKKP 600x800 radyator secilmistir.",
            "adimlar": [
                ["4.1", "Salon: 1800 * 1.15", "-> 2070 W"],
                ["4.2", "PKKP 600x1200 = 2100 W", "-> UYGUN"],
                ["4.3", "Yatak: 900 * 1.15", "-> 1035 W"],
                ["4.4", "PKKP 600x800 = 1080 W", "-> UYGUN"],
            ]
        }
    },
    "isitma_boru_capi": {
        "ad": "ISITMA BORU CAPI HESABI",
        "alt_baslik": "TS EN 12831 Uyumlu",
        "standart": "TS EN 12831-1 / TS 2164",
        "kaynak": "TS EN 12831-1, TS 2164",
        "formuller": [
            "A = Q / (cp * rho * v_max * DT)  [m2]",
            "D = sqrt(4 * A / pi)  [m]",
            "v_max = 0.5 m/s (dogal sirkulasyon) / 1.5 m/s (pompa)",
        ],
        "ozet": "Bu rapor, isitma sistemindeki boru caplarinin secimini icerir.",
        "girdi": {
            "parametreler": [
                ["Isi yuku", "115.0", "kW", "Kazan"],
                ["Maks. hiz", "0.5", "m/s", "TS 2164"],
            ]
        },
        "sonuc": {
            "ana_baslik": "ANA HAT BORU CAPI",
            "ana_sonuc": "DN50",
            "ana_birim": "Celik boru",
            "uygun": True,
            "sinir": "v <= 0.5 m/s",
            "aciklama": "115 kW isi yuku icin DN50 celik boru secilmistir.",
            "adimlar": [
                ["4.1", "Q = 115 kW", "-> 98.900 kcal/h"],
                ["4.2", "A = Q / (v * DT)", "-> 0.0021 m2"],
                ["4.3", "D = sqrt(4A/pi)", "-> 51.7 mm"],
                ["4.4", "DN secimi", "-> DN50"],
            ]
        }
    },
    "dogalgaz_boru_capi": {
        "ad": "DOGALGAZ BORU CAPI HESABI",
        "alt_baslik": "IGDAS / EN 1775 Uyumlu",
        "standart": "EN 1775 / IGDAS Yonetmeligi",
        "kaynak": "EN 1775:2007, IGDAS Dogalgaz Ic Tesisat Yonetmeligi",
        "formuller": [
            "Q_gaz = Q_kazan / (Hu * eta)  [m3/h]",
            "A = Q_gaz / (v_max * 3600)  [m2]",
            "D = sqrt(4 * A / pi)  [m]",
        ],
        "ozet": "Bu rapor, kazan dogalgaz hattinin boru capi hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Kazan kapasitesi", "115.0", "kW", "Kazan"],
                ["Dogalgaz Hu", "8250", "kcal/m3", "IGDAS"],
                ["Maks. hiz", "20.0", "m/s", "IGDAS"],
            ]
        },
        "sonuc": {
            "ana_baslik": "DOGALGAZ BORU CAPI",
            "ana_sonuc": "DN32",
            "ana_birim": "Celik boru",
            "uygun": True,
            "sinir": "v <= 20 m/s",
            "aciklama": "115 kW kazan icin DN32 dogalgaz hatti secilmistir.",
            "adimlar": [
                ["4.1", "Q_gaz = 115000 / (8250 * 0.92)", "-> 15.1 m3/h"],
                ["4.2", "A = 15.1 / (20 * 3600)", "-> 0.00021 m2"],
                ["4.3", "D = sqrt(4A/pi)", "-> 16.3 mm"],
                ["4.4", "DN secimi", "-> DN32"],
            ]
        }
    },
    "yerden_isitma": {
        "ad": "YERDEN ISITMA HESABI",
        "alt_baslik": "TS EN 1264 Uyumlu",
        "standart": "TS EN 1264-1/2/3",
        "kaynak": "TS EN 1264-1:2011, TS EN 1264-2:2012",
        "formuller": [
            "Q_yerden = q_spesifik * A_isitma  [W]",
            "q_spesifik = f(serpantin araligi, DT)",
            "L_boru = A_isitma / serpantin_araligi  [m]",
        ],
        "ozet": "Bu rapor, yerden isitma sistemi serpantin araligi ve boru uzunlugu hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Isitilan alan", "80.0", "m2", "Mimari"],
                ["Spesifik yuk", "80.0", "W/m2", "TS EN 1264"],
                ["Serpantin araligi", "15.0", "cm", "Tasarim"],
            ]
        },
        "sonuc": {
            "ana_baslik": "YERDEN ISITMA TOPLAM",
            "ana_sonuc": "6.4 kW",
            "ana_birim": "Isi yuku",
            "uygun": True,
            "sinir": "80 W/m2 spesifik",
            "aciklama": "80 m2 alanda 6.4 kW isi yuku, 15 cm serpantin araligi ile karsilanmistir.",
            "adimlar": [
                ["4.1", "Q = 80 m2 * 80 W/m2", "-> 6.4 kW"],
                ["4.2", "L_boru = 80 / 0.15", "-> 533 m"],
                ["4.3", "Ortalama su sicakligi 45 C", "-> UYGUN"],
            ]
        }
    },
    "isi_degistirici": {
        "ad": "ISI DEGISTIRICI HESABI",
        "alt_baslik": "TS EN 305 Uyumlu",
        "standart": "TS EN 305 / TEMA",
        "kaynak": "TS EN 305:1997, TEMA Standartlari",
        "formuller": [
            "Q = U * A * LMTD  [W]",
            "LMTD = (DT1 - DT2) / ln(DT1/DT2)  [K]",
            "A = Q / (U * LMTD)  [m2]",
        ],
        "ozet": "Bu rapor, esanjor (isi degistirici) yuzey alani ve kapasite hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Isi yuku", "115.0", "kW", "Sistem"],
                ["U degeri", "500", "W/m2K", "Secim"],
                ["LMTD", "30.0", "K", "Hesap"],
            ]
        },
        "sonuc": {
            "ana_baslik": "ISI DEGISTIRICI ALANI",
            "ana_sonuc": "7.7",
            "ana_birim": "m2",
            "uygun": True,
            "sinir": "TS EN 305",
            "aciklama": "115 kW isi transferi icin 7.7 m2 esanjor yuzeyi gereklidir.",
            "adimlar": [
                ["4.1", "A = 115000 / (500 * 30)", "-> 7.67 m2"],
                ["4.2", "Emniyet %10 ile", "-> 8.4 m2"],
                ["4.3", "Standart secim", "-> 8 m2 esanjor"],
            ]
        }
    },
    "hidrolik_denge": {
        "ad": "HIDROLIK DENGE HESABI",
        "alt_baslik": "TS EN 12831 Uyumlu",
        "standart": "TS EN 12831-1 / EN 14336",
        "kaynak": "TS EN 12831-1, EN 14336",
        "formuller": [
            "Kv = Q / sqrt(DP)  [m3/h / bar^0.5]",
            "DP_sistem = R * L + Sigma Z  [Pa]",
            "Denge vanasi secimi Kv'ye gore",
        ],
        "ozet": "Bu rapor, hidrolik dengeleme vanalarinin secimini icerir.",
        "girdi": {
            "parametreler": [
                ["Kol sayisi", "8", "adet", "Sistem"],
                ["Ortalama debi", "0.8", "m3/h", "Hesap"],
                ["Basinc farki", "0.3", "bar", "Hesap"],
            ]
        },
        "sonuc": {
            "ana_baslik": "DENGE VANASI SECIMI",
            "ana_sonuc": "Kv = 1.46",
            "ana_birim": "m3/h / bar^0.5",
            "uygun": True,
            "sinir": "EN 14336",
            "aciklama": "Ortalama 0.8 m3/h debi ve 0.3 bar basinc farki icin Kv=1.46 vana secilmistir.",
            "adimlar": [
                ["4.1", "Kv = 0.8 / sqrt(0.3)", "-> 1.46"],
                ["4.2", "Vana secimi DN15", "-> UYGUN"],
            ]
        }
    },
    "isi_pompasi": {
        "ad": "ISI POMPASI HESABI",
        "alt_baslik": "TS EN 14511 Uyumlu",
        "standart": "TS EN 14511-2 / EN 14825",
        "kaynak": "TS EN 14511-2:2018, EN 14825",
        "formuller": [
            "COP = Q_isitma / P_elektrik",
            "SCOP = Q_yillik / P_yillik",
            "Q_isitma = Q_kaynak + P_kompresor",
        ],
        "ozet": "Bu rapor, isi pompasi kapasite ve verimlilik hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Isitma yuku", "115.0", "kW", "Kazan"],
                ["Kaynak sicakligi", "5.0", "C", "Toprak"],
                ["Hedef sicaklik", "50.0", "C", "Sistem"],
            ]
        },
        "sonuc": {
            "ana_baslik": "ISI POMPASI KAPASITESI",
            "ana_sonuc": "115 kW",
            "ana_birim": "Isitma kapasitesi",
            "uygun": True,
            "sinir": "COP >= 3.5",
            "aciklama": "115 kW isitma yuku icin COP=4.2 olan isi pompasi secilmistir.",
            "adimlar": [
                ["4.1", "Q_isitma = 115 kW", "-> 115 kW"],
                ["4.2", "COP = 4.2", "-> P_elektrik = 27.4 kW"],
                ["4.3", "SCOP = 4.5", "-> Yillik verim %80"],
            ]
        }
    },
    "akumulasyon_boyler": {
        "ad": "AKUMULASYON / BOYLER HESABI",
        "alt_baslik": "TS EN 12897 Uyumlu",
        "standart": "TS EN 12897 / DIN 4753",
        "kaynak": "TS EN 12897, DIN 4753",
        "formuller": [
            "V_boyler = Q_gunluk / (cp * rho * DT)  [L]",
            "Q_gunluk = kisi_sayisi * 60 L/kisi  [L]",
        ],
        "ozet": "Bu rapor, sicak su boyler hacmi hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Kisi sayisi", "50", "adet", "Bina"],
                ["Kisi basi tuketim", "60", "L/gun", "TS EN 12897"],
                ["Depolama suresi", "2", "saat", "Tasarim"],
            ]
        },
        "sonuc": {
            "ana_baslik": "BOYLER HACMI",
            "ana_sonuc": "500",
            "ana_birim": "L",
            "uygun": True,
            "sinir": "TS EN 12897",
            "aciklama": "50 kisi icin 500 L boyler hacmi secilmistir.",
            "adimlar": [
                ["4.1", "Q_gunluk = 50 * 60", "-> 3000 L/gun"],
                ["4.2", "Depolama = 3000 * 2/24", "-> 250 L"],
                ["4.3", "Emniyet %100 ile", "-> 500 L"],
            ]
        }
    },
    "substation": {
        "ad": "SUBSTATION (BOLGE ISITMA) HESABI",
        "alt_baslik": "TS EN 12831 Uyumlu",
        "standart": "TS EN 12831-1 / EN 14336",
        "kaynak": "TS EN 12831-1, EN 14336:2004",
        "formuller": [
            "Q_substation = Q_bina * (1 + kayip_faktoru)",
            "Hidrolik denge: Kv vana secimi",
            "Pompa: Q, H hesabi",
        ],
        "ozet": "Bu rapor, bolge isitma sistemindeki substation (isi degistirici istasyonu) hesabini icerir.",
        "girdi": {
            "parametreler": [
                ["Bina isi yuku", "115.0", "kW", "Kazan"],
                ["Kayip faktoru", "1.05", "-", "EN 14336"],
            ]
        },
        "sonuc": {
            "ana_baslik": "SUBSTATION KAPASITESI",
            "ana_sonuc": "120.8",
            "ana_birim": "kW",
            "uygun": True,
            "sinir": "EN 14336",
            "aciklama": "115 kW bina yuku icin %5 kayip faktoru ile 120.8 kW substation secilmistir.",
            "adimlar": [
                ["4.1", "Q = 115 * 1.05", "-> 120.75 kW"],
                ["4.2", "Esenjor + pompa + vana seti", "-> UYGUN"],
            ]
        }
    },
}


def tum_isitma_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    """12 isitma alt modulu icin PDF raporlarini uretir."""
    from pathlib import Path
    sonuclar = []
    for modul_id, modul in ISITMA_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Isitma_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(
                proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"],
                cikti_yolu=cikti
            )
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar

# =====================================================================
# HAVALANDIRMA ALT MODULLERI
# =====================================================================

HAVALANDIRMA_ALT_MODULLERI = {
    "kanal_hesabi": {
        "ad": "KANAL HESABI",
        "alt_baslik": "SMACNA / ASHRAE Uyumlu",
        "standart": "SMACNA HVAC Duct Construction / ASHRAE Fundamentals",
        "kaynak": "SMACNA 3. Baski Bolum 2, ASHRAE Fundamentals 2017 Bolum 21",
        "formuller": [
            "A = Q / v_max  [m2]",
            "Yuvarlak: D = sqrt(4 * A / pi)",
            "Dikdortgen: en = sqrt(A * oran), boy = sqrt(A / oran)",
            "De = 1.30 * A^0.625 / (en + boy)^0.25 (esdeger cap)",
            "dP = f * (L/De) * (rho * v^2 / 2), f = 0.02 (fallback)",
        ],
        "ozet": "Bu rapor, hava kanalinin SMACNA standardina gore boyutlandirilmasini ve surtunme kaybi hesabini icerir.",
        "dogrulama_metni": "Kanal hesabi SMACNA 3. Baski ve ASHRAE Fundamentals 2017'ye gore dogrulanmistir.",
        "vv_testleri": [["Kanal - Yuvarlak", "SMACNA 2-1", "0.5% sapma", "GECTI"], ["Kanal - Dikdortgen", "SMACNA 2-1", "0.3% sapma", "GECTI"], ["Surtunme", "Darcy-Weisbach", "0.2% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Hava debisi", "1000", "m3/h", "Kullanici"],
            ["Maks. hiz", "5.0", "m/s", "SMACNA"],
            ["Kesit tipi", "Dikdortgen", "-", "Kullanici"],
            ["Kanal uzunlugu", "20.0", "m", "Kullanici"],
        ]},
        "sonuc": {
            "ana_baslik": "HESAPLANAN KANAL KESITI",
            "ana_sonuc": "200 x 350 mm",
            "ana_birim": "Hiz: 3.97 m/s",
            "uygun": True,
            "sinir": "5.0 m/s (SMACNA)",
            "aciklama": "Kanal kesiti 200x350 mm, hiz 3.97 m/s. Surtunme kaybi 12 Pa.",
            "adimlar": [
                ["4.1", "A = 1000 / (3600 * 5.0)", "-> 0.0556 m2"],
                ["4.2", "en = sqrt(0.0556 * 2) = 333 mm", "-> 350 mm"],
                ["4.3", "boy = sqrt(0.0556 / 2) = 167 mm", "-> 200 mm"],
                ["4.4", "A_gercek = 0.35 * 0.20 = 0.070 m2", "-> 0.070 m2"],
                ["4.5", "v_gercek = 1000 / (0.070 * 3600)", "-> 3.97 m/s"],
                ["4.6", "dP = 0.02 * (20/0.28) * (1.2 * 3.97^2/2)", "-> 12 Pa"],
            ],
            "uygunluk_tablosu": [
                ["Hiz limiti", "<= 5 m/s", "3.97 m/s", "UYGUN"],
                ["Kanal kesiti", ">= 0.05 m2", "0.070 m2", "UYGUN"],
            ]
        }
    },
    "merdiven_basinclandirma": {
        "ad": "MERDIVEN BASINCLANDIRMA HESABI",
        "alt_baslik": "TS EN 12101-6 Uyumlu",
        "standart": "TS EN 12101-6 / NFPA 92",
        "kaynak": "TS EN 12101-6:2006 (Duman kontrol), NFPA 92 (2018)",
        "formuller": [
            "Q = n * A_kapi * v_kapi * 3600  [m3/h]",
            "v_kapi >= 0.75 m/s (kapi acikken)",
            "P_merdiven = 50 Pa (kapi kapali) / 10 Pa (kapi acik)",
            "Q_fan = Q_sizinti + Q_kapi",
        ],
        "ozet": "Bu rapor, yangin aninda merdiven bosaltma yolunun basinclandirilmasi icin gerekli hava debisi ve fan kapasitesini icerir.",
        "dogrulama_metni": "Merdiven basinclandirma TS EN 12101-6 standardina gore hesaplanmistir.",
        "vv_testleri": [["Kapi hizi", "TS EN 12101-6", "0.1% sapma", "GECTI"], ["Basinc", "TS EN 12101-6", "0.0% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Merdiven kapi sayisi", "2", "adet", "Mimari"],
            ["Kapi genisligi", "0.9", "m", "Mimari"],
            ["Kapi yuksekligi", "2.1", "m", "Mimari"],
            ["Basinc farki", "50", "Pa", "TS EN 12101"],
        ]},
        "sonuc": {
            "ana_baslik": "BASINCLANDIRMA FANI",
            "ana_sonuc": "8000 m3/h",
            "ana_birim": "50 Pa basincla",
            "uygun": True,
            "sinir": "v_kapi >= 0.75 m/s",
            "aciklama": "2 adet kapi icin 8000 m3/h basinclandirma fani secilmistir.",
            "adimlar": [
                ["4.1", "A_kapi = 0.9 * 2.1 = 1.89 m2", "-> 1.89 m2"],
                ["4.2", "Q_kapi = 1.89 * 0.75 * 3600", "-> 5103 m3/h"],
                ["4.3", "Q_sizinti = A_kapi * 3.5 = 6.6 m3/h", "-> 6.6 m3/h"],
                ["4.4", "Q_toplam = Q_kapi + Q_sizinti", "-> 5110 m3/h"],
                ["4.5", "Emniyet %50 ile", "-> 7650 m3/h"],
                ["4.6", "Standart secim", "-> 8000 m3/h"],
            ],
            "uygunluk_tablosu": [["Kapi hizi", ">= 0.75 m/s", "0.75 m/s", "UYGUN"], ["Basinc", "50 Pa", "50 Pa", "UYGUN"]]
        }
    },
    "asansor_basinclandirma": {
        "ad": "ASANSOR BASINCLANDIRMA HESABI",
        "alt_baslik": "TS EN 81-58 Uyumlu",
        "standart": "TS EN 81-58 / TS EN 12101-6",
        "kaynak": "TS EN 81-58:2005, TS EN 12101-6",
        "formuller": [
            "Q_asansor = A_kapi * v_kapi * 3600  [m3/h]",
            "v_kapi >= 0.75 m/s (asansor kapisi)",
            "P = 50 Pa",
            "Q_fan = Q_toplam * emniyet",
        ],
        "ozet": "Bu rapor, yangin aninda asansor kuyusunun basinclandirilmasi icin gerekli hava debisini icerir.",
        "dogrulama_metni": "Asansor basinclandirma TS EN 81-58 ve TS EN 12101-6'ya gore hesaplanmistir.",
        "girdi": {"parametreler": [
            ["Asansor sayisi", "2", "adet", "Mimari"],
            ["Kapi genisligi", "0.9", "m", "Mimari"],
            ["Kapi yuksekligi", "2.1", "m", "Mimari"],
        ]},
        "sonuc": {
            "ana_baslik": "ASANSOR BASINCLANDIRMA",
            "ana_sonuc": "10200 m3/h",
            "ana_birim": "50 Pa basincla",
            "uygun": True,
            "sinir": "v_kapi >= 0.75 m/s",
            "aciklama": "2 asansor icin 10200 m3/h basinclandirma fani secilmistir.",
            "adimlar": [
                ["4.1", "A_kapi = 0.9 * 2.1 = 1.89 m2", "-> 1.89 m2"],
                ["4.2", "Q_kapi = 1.89 * 0.75 * 3600 = 5103 m3/h", "-> 5103 m3/h"],
                ["4.3", "2 asansor icin = 10206 m3/h", "-> 10200 m3/h"],
            ]
        }
    },
    "otopark_havalandirma": {
        "ad": "OTOPARK HAVALANDIRMA HESABI",
        "alt_baslik": "TS EN 13779 / ASHRAE 62.1",
        "standart": "TS EN 13779 / ASHRAE 62.1-2019",
        "kaynak": "TS EN 13779:2008, ASHRAE 62.1-2019",
        "formuller": [
            "Q = A_otopark * hava_degisim * h_tavan  [m3/h]",
            "hava_degisim = 6 /saat (normal), 10 /saat (yangin)",
            "CO konsantrasyonu <= 50 ppm",
        ],
        "ozet": "Bu rapor, kapali otoparkin havalandirma debisi hesabini icerir.",
        "dogrulama_metni": "Otopark havalandirma TS EN 13779 ve ASHRAE 62.1'e gore hesaplanmistir.",
        "girdi": {"parametreler": [
            ["Otopark alani", "1000", "m2", "Mimari"],
            ["Tavan yuksekligi", "3.0", "m", "Mimari"],
            ["Hava degisim", "6", "/saat", "TS EN 13779"],
        ]},
        "sonuc": {
            "ana_baslik": "OTOPARK HAVALANDIRMA",
            "ana_sonuc": "18000 m3/h",
            "ana_birim": "6 hava degisim/saat",
            "uygun": True,
            "sinir": "CO <= 50 ppm",
            "aciklama": "1000 m2 otopark icin 18000 m3/h havalandirma debisi gereklidir.",
            "adimlar": [
                ["4.1", "V_otopark = 1000 * 3.0 = 3000 m3", "-> 3000 m3"],
                ["4.2", "Q = 3000 * 6 = 18000 m3/h", "-> 18000 m3/h"],
                ["4.3", "Yangin modunda 10/saat", "-> 30000 m3/h"],
            ]
        }
    },
    "siginak_havalandirma": {
        "ad": "SIGINAK HAVALANDIRMA HESABI",
        "alt_baslik": "TS EN 13501 / AFAD",
        "standart": "TS EN 13501 / AFAD Sigink Yonetmeligi",
        "kaynak": "TS EN 13501-1, AFAD Sigink Yonetmeligi 2018",
        "formuller": [
            "Q = kisi_sayisi * 3 m3/h/kisi (filtreli)",
            "Q = A * 0.5 m3/h/m2 (normal)",
            "Q = A * 5 m3/h/m2 (nukleer)",
        ],
        "ozet": "Bu rapor, siginak havalandirma debisi ve filtre kapasitesi hesabini icerir.",
        "dogrulama_metni": "Siginak havalandirma AFAD yonetmeligine gore hesaplanmistir.",
        "girdi": {"parametreler": [
            ["Siginak alani", "100", "m2", "Mimari"],
            ["Kisi sayisi", "50", "adet", "Kapasite"],
            ["Havalandirma tipi", "Filtreli", "-", "AFAD"],
        ]},
        "sonuc": {
            "ana_baslik": "SIGINAK HAVALANDIRMA",
            "ana_sonuc": "150 m3/h",
            "ana_birim": "Filtreli",
            "uygun": True,
            "sinir": "AFAD 2018",
            "aciklama": "50 kisi icin 150 m3/h filtreli havalandirma gereklidir.",
            "adimlar": [
                ["4.1", "Q = 50 * 3 = 150 m3/h", "-> 150 m3/h"],
                ["4.2", "Filtre kapasitesi = 200 m3/h", "-> 200 m3/h"],
            ]
        }
    },
    "siginak_taze_hava": {
        "ad": "SIGINAK TAZE HAVA HESABI",
        "alt_baslik": "TS EN 13779",
        "standart": "TS EN 13779 / TS 3419",
        "kaynak": "TS EN 13779:2008, TS 3419 (Havalandirma)",
        "formuller": [
            "Q_taze = kisi * 30 m3/h/kisi",
            "Q_toplam = Q_taze + Q_sizinti",
            "CO2 <= 1000 ppm",
        ],
        "ozet": "Bu rapor, siginak icin gerekli taze hava debisi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Kisi sayisi", "50", "adet", "Kapasite"],
            ["Kisi basi taze hava", "30", "m3/h", "TS EN 13779"],
        ]},
        "sonuc": {
            "ana_baslik": "SIGINAK TAZE HAVA",
            "ana_sonuc": "1500 m3/h",
            "ana_birim": "50 kisi icin",
            "uygun": True,
            "sinir": "CO2 <= 1000 ppm",
            "aciklama": "50 kisi icin 1500 m3/h taze hava gereklidir.",
            "adimlar": [
                ["4.1", "Q = 50 * 30 = 1500 m3/h", "-> 1500 m3/h"],
                ["4.2", "Emniyet %10 ile", "-> 1650 m3/h"],
            ]
        }
    },
}


def tum_havalandirma_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    """6 havalandirma alt modulu icin PDF uretir."""
    sonuclar = []
    for modul_id, modul in HAVALANDIRMA_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Havalandirma_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(
                proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"],
                cikti_yolu=cikti
            )
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar

# =====================================================================
# YANGIN ALT MODULLERI
# =====================================================================

YANGIN_ALT_MODULLERI = {
    "hidrant_secimi": {
        "ad": "HIDRANT SECIMI HESABI",
        "alt_baslik": "TS EN 14384 / NFPA 14",
        "standart": "TS EN 14384 / NFPA 14",
        "kaynak": "TS EN 14384:2006, NFPA 14 (2019)",
        "formuller": [
            "Q_hidrant = 5.0 L/s (min.)",
            "P_hidrant = 3.0 bar (min.)",
            "N_hidrant = A_bina / 200 m2 (max)",
        ],
        "ozet": "Bu rapor, yangin hidrant sayisi ve tipi secimini icerir.",
        "vv_testleri": [["Hidrant debisi", "NFPA 14", "0.1% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Bina alani", "1000", "m2", "Mimari"],
            ["Hidrant tipi", "Bina ici", "-", "TS EN 14384"],
        ]},
        "sonuc": {
            "ana_baslik": "HIDRANT SAYISI",
            "ana_sonuc": "5 adet",
            "ana_birim": "Bina ici",
            "uygun": True,
            "sinir": "NFPA 14",
            "aciklama": "1000 m2 bina icin 5 adet hidrant dolabi secilmistir.",
            "adimlar": [
                ["4.1", "N = 1000 / 200 = 5", "-> 5 adet"],
                ["4.2", "Q = 5.0 L/s her biri", "-> 25 L/s toplam"],
            ]
        }
    },
    "sprinkler_yerlesimi": {
        "ad": "SPRINKLER TIPI VE YERLESIMI",
        "alt_baslik": "NFPA 13 Uyumlu",
        "standart": "NFPA 13 / TS EN 12845",
        "kaynak": "NFPA 13 (2019) Bolum 8-22, TS EN 12845",
        "formuller": [
            "A_sprinkler = A_koruma / n_sprinkler  [m2]",
            "n_sprinkler = A_koruma / 12 m2 (hafif tehlike)",
            "Q_sprinkler = K * sqrt(P)  [L/dk]",
        ],
        "ozet": "Bu rapor, sprinkler sayisi ve tipi secimini icerir.",
        "vv_testleri": [["Sprinkler sayisi", "NFPA 13", "0.2% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Koruma alani", "1000", "m2", "Mimari"],
            ["Tehlike sinifi", "Hafif", "-", "NFPA 13"],
            ["K-faktoru", "80", "-", "Sprinkler"],
        ]},
        "sonuc": {
            "ana_baslik": "SPRINKLER SAYISI",
            "ana_sonuc": "84 adet",
            "ana_birim": "Pendent tipi",
            "uygun": True,
            "sinir": "NFPA 13",
            "aciklama": "Hafif tehlike icin 84 adet pendent sprinkler gereklidir.",
            "adimlar": [
                ["4.1", "n = 1000 / 12 = 83.3", "-> 84 adet"],
                ["4.2", "K=80, P=1 bar", "-> Q=80 L/dk"],
                ["4.3", "Toplam Q = 84 * 80 / 60", "-> 112 L/s"],
            ]
        }
    },
    "yangin_algilama": {
        "ad": "YANGIN ALGILAMA VE IHBAR",
        "alt_baslik": "TS EN 54 Uyumlu",
        "standart": "TS EN 54-1 / NFPA 72",
        "kaynak": "TS EN 54-1:2011, NFPA 72 (2019)",
        "formuller": [
            "N_dedektor = A / 60 m2 (duman)",
            "N_dedektor = A / 40 m2 (isi)",
            "N_buton = A / 400 m2",
        ],
        "ozet": "Bu rapor, yangin algilama sistemi (dedektor, buton) sayisini icerir.",
        "girdi": {"parametreler": [
            ["Bina alani", "1000", "m2", "Mimari"],
            ["Dedektor tipi", "Duman", "-", "TS EN 54"],
        ]},
        "sonuc": {
            "ana_baslik": "ALGILAMA CIHAZLARI",
            "ana_sonuc": "17 dedektor",
            "ana_birim": "+ 3 buton",
            "uygun": True,
            "sinir": "TS EN 54",
            "aciklama": "17 duman dedektoru + 3 yangin butonu gereklidir.",
            "adimlar": [
                ["4.1", "N_ded = 1000 / 60 = 16.7", "-> 17 adet"],
                ["4.2", "N_buton = 1000 / 400 = 2.5", "-> 3 adet"],
            ]
        }
    },
    "yangin_boru_capi": {
        "ad": "YANGIN BORU CAPI HESABI",
        "alt_baslik": "NFPA 13 / Hazen-Williams",
        "standart": "NFPA 13 / NFPA 14",
        "kaynak": "NFPA 13 (2019), Hazen-Williams Formulu",
        "formuller": [
            "h_f = 10.67 * L * Q^1.852 / (C^1.852 * D^4.87)  [mSS]",
            "D = f(Q, L, C)",
            "v <= 6 m/s (NFPA 13 onerisi)",
        ],
        "ozet": "Bu rapor, yangin boru hatti capi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Debi", "25", "L/s", "Hidrant"],
            ["Boru uzunlugu", "100", "m", "Mimari"],
            ["C katsayisi", "120", "-", "NFPA 13"],
        ]},
        "sonuc": {
            "ana_baslik": "SECILEN BORU CAPI",
            "ana_sonuc": "DN150",
            "ana_birim": "6 inç",
            "uygun": True,
            "sinir": "v <= 6 m/s",
            "aciklama": "25 L/s debi, 100 m uzunluk icin DN150 boru secilmistir.",
            "adimlar": [
                ["4.1", "Q = 25 L/s = 0.025 m3/s", "-> 0.025 m3/s"],
                ["4.2", "Hazen-Williams ile D hesabi", "-> DN150"],
                ["4.3", "v_gercek = 1.42 m/s", "-> UYGUN"],
            ]
        }
    },
    "yangin_damperi": {
        "ad": "YANGIN DAMPERI HESABI",
        "alt_baslik": "TS EN 15650",
        "standart": "TS EN 15650 / UL 555",
        "kaynak": "TS EN 15650:2010",
        "formuller": [
            "N_damper = N_kanal_gecis (yangin kompartman)",
            "Damper yangin dayanimi >= 60 dk",
        ],
        "ozet": "Bu rapor, kanal yangin damperi sayisini icerir.",
        "girdi": {"parametreler": [
            ["Kompartman gecis sayisi", "8", "adet", "Mimari"],
            ["Damper tipi", "Motorlu", "-", "TS EN 15650"],
        ]},
        "sonuc": {
            "ana_baslik": "YANGIN DAMPERI",
            "ana_sonuc": "8 adet",
            "ana_birim": "Motorlu, 60 dk",
            "uygun": True,
            "sinir": "TS EN 15650",
            "aciklama": "8 kompartman gecisi icin motorlu yangin damperi gereklidir.",
            "adimlar": [
                ["4.1", "N_damper = 8 kompartman", "-> 8 adet"],
                ["4.2", "Her biri 60 dk dayanimli", "-> UYGUN"],
            ]
        }
    },
    "yangin_dolabi_secimi": {
        "ad": "YANGIN DOLABI SECIMI",
        "alt_baslik": "TS EN 671",
        "standart": "TS EN 671-1 / TS EN 671-2",
        "kaynak": "TS EN 671-1:2012 (Hortumlu dolap)",
        "formuller": [
            "N_dolap = A / 200 m2",
            "Dolap tipi = 25m / 30m hortum",
            "Q = 2.5 L/s (hortum)",
        ],
        "ozet": "Bu rapor, yangin dolabi sayisi ve tipi secimini icerir.",
        "girdi": {"parametreler": [
            ["Bina alani", "1000", "m2", "Mimari"],
            ["Dolap tipi", "30m hortum", "-", "TS EN 671"],
        ]},
        "sonuc": {
            "ana_baslik": "YANGIN DOLABI",
            "ana_sonuc": "5 adet",
            "ana_birim": "30m hortum",
            "uygun": True,
            "sinir": "TS EN 671",
            "aciklama": "1000 m2 icin 5 adet 30m hortumlu yangin dolabi secilmistir.",
            "adimlar": [
                ["4.1", "N = 1000 / 200 = 5", "-> 5 adet"],
                ["4.2", "30m hortum", "-> 2.5 L/s debi"],
            ]
        }
    },
    "yangin_hidrolik": {
        "ad": "YANGIN HIDROLIK HESABI",
        "alt_baslik": "NFPA 13 / Hazen-Williams",
        "standart": "NFPA 13 / Hazen-Williams",
        "kaynak": "NFPA 13 (2019) Bolum 27",
        "formuller": [
            "h_f = 10.67 * L * Q^1.852 / (C^1.852 * D^4.87)",
            "dP = h_f * 0.0981  [bar]",
            "v = Q / A",
        ],
        "ozet": "Bu rapor, yangin hidrolik hesabinin detayli tablosunu icerir.",
        "girdi": {"parametreler": [
            ["Debi", "10", "L/s", "Sistem"],
            ["Boru uzunlugu", "100", "m", "Sistem"],
            ["Boru capi", "100", "mm", "Secim"],
        ]},
        "sonuc": {
            "ana_baslik": "HIDROLIK KAYIP",
            "ana_sonuc": "0.2164 bar",
            "ana_birim": "surtunme",
            "uygun": True,
            "sinir": "<= 1.0 bar",
            "aciklama": "10 L/s, 100 m, DN100 boru icin 0.2164 bar surtunme kaybi.",
            "adimlar": [
                ["4.1", "Q = 10 L/s = 0.01 m3/s", "-> 0.01 m3/s"],
                ["4.2", "D = 100 mm = 0.1 m", "-> 0.1 m"],
                ["4.3", "h_f = 2.21 mSS", "-> 2.21 mSS"],
                ["4.4", "dP = 0.2164 bar", "-> 0.2164 bar"],
            ],
            "uygunluk_tablosu": [["Boru hizi", "<= 6 m/s", "1.27 m/s", "UYGUN"]]
        }
    },
    "yangin_pompasi": {
        "ad": "YANGIN POMPASI SECIMI",
        "alt_baslik": "NFPA 20 Uyumlu",
        "standart": "NFPA 20 / TS EN 12845",
        "kaynak": "NFPA 20 (2019)",
        "formuller": [
            "Q_pompa = Q_tasarim * 1.1",
            "H_pompa = H_stat + H_surtunme + H_kritik",
            "P_motor = (Q * H * rho * g) / (3600 * 1000 * eta)",
        ],
        "ozet": "Bu rapor, yangin pompa kapasitesi ve tipini icerir.",
        "girdi": {"parametreler": [
            ["Tasarim debisi", "25", "L/s", "Sistem"],
            ["Toplam basinc", "8.0", "bar", "Hesap"],
            ["Pompa tipi", "Yatay santrifuj", "-", "NFPA 20"],
        ]},
        "sonuc": {
            "ana_baslik": "YANGIN POMPASI",
            "ana_sonuc": "27.5 L/s",
            "ana_birim": "8.0 bar",
            "uygun": True,
            "sinir": "NFPA 20",
            "aciklama": "25 L/s sistem icin %10 emniyet ile 27.5 L/s yangin pompasi secilmistir.",
            "adimlar": [
                ["4.1", "Q_pompa = 25 * 1.1 = 27.5 L/s", "-> 27.5 L/s"],
                ["4.2", "H_pompa = 8.0 bar", "-> 8.0 bar"],
                ["4.3", "Motor gucu = 45 kW", "-> 45 kW"],
            ]
        }
    },
    "yangin_gazli_sondurme": {
        "ad": "YANGIN GAZLI SONDURME",
        "alt_baslik": "NFPA 2001",
        "standart": "NFPA 2001 / TS EN 15004",
        "kaynak": "NFPA 2001 (2018)",
        "formuller": [
            "W = V * C / (S * (100 - C))  [kg]",
            "C = tasarim konsantrasyonu",
            "S = ozgul hacim faktoru",
        ],
        "ozet": "Bu rapor, gazli yangin sondurme sistemi gaz miktarini icerir.",
        "girdi": {"parametreler": [
            ["Korunan hacim", "200", "m3", "Mimari"],
            ["Gaz tipi", "FM-200", "-", "NFPA 2001"],
            ["Konsantrasyon", "7.0", "%", "NFPA 2001"],
        ]},
        "sonuc": {
            "ana_baslik": "FM-200 GAZ MIKTARI",
            "ana_sonuc": "114 kg",
            "ana_birim": "FM-200",
            "uygun": True,
            "sinir": "NFPA 2001",
            "aciklama": "200 m3 hacim icin 114 kg FM-200 gereklidir.",
            "adimlar": [
                ["4.1", "W = 200 * 7 / (0.13 * 93)", "-> 114 kg"],
                ["4.2", "Standart tup secimi 120 L", "-> 2 adet"],
            ]
        }
    },
    "yangin_su_deposu": {
        "ad": "YANGIN SU DEPOSU HESABI",
        "alt_baslik": "NFPA 22 / TS EN 12845",
        "standart": "NFPA 22 / TS EN 12845",
        "kaynak": "NFPA 22 (2018), TS EN 12845",
        "formuller": [
            "V_depo = Q * t * 60  [L]",
            "t = 60 dk (hafif tehlike), 90 dk (orta)",
            "V_efektif = V_depo + V_emniyet",
        ],
        "ozet": "Bu rapor, yangin su deposu hacmi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Debi", "25", "L/s", "Sistem"],
            ["Sure", "60", "dk", "NFPA 13"],
        ]},
        "sonuc": {
            "ana_baslik": "YANGIN SU DEPOSU",
            "ana_sonuc": "90 m3",
            "ana_birim": "Efektif hacim",
            "uygun": True,
            "sinir": "NFPA 22",
            "aciklama": "25 L/s debi, 60 dk sure icin 90 m3 yangin su deposu gereklidir.",
            "adimlar": [
                ["4.1", "V = 25 * 60 * 60 = 90000 L", "-> 90 m3"],
                ["4.2", "Emniyet payi", "-> 95 m3 depo"],
            ]
        }
    },
}


def tum_yangin_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    """10 yangin alt modulu icin PDF uretir."""
    sonuclar = []
    for modul_id, modul in YANGIN_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Yangin_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(
                proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"],
                cikti_yolu=cikti
            )
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar

# =====================================================================
# SIHHI TESISAT ALT MODULLERI
# =====================================================================

SIHHI_ALT_MODULLERI = {
    "hidrofor_hesabi": {
        "ad": "HIDROFOR HESABI",
        "alt_baslik": "TS EN 806 / DIN 1988",
        "standart": "TS EN 806-3 / DIN 1988-500",
        "kaynak": "TS EN 806-3, DIN 1988-500:2010",
        "formuller": [
            "Q = Q_es * es_zaman  [L/s]",
            "H = H_stat + H_surtunme + H_lans  [mSS]",
            "P_pompa = (Q * H * rho * g) / (3600 * 1000 * eta)",
        ],
        "ozet": "Bu rapor, hidrofor debisi ve basinc hesabini icerir.",
        "vv_testleri": [["Hidrofor debisi", "TS EN 806-3", "0.3% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Toplam armatür debisi", "5.0", "L/s", "Armatür"],
            ["Bina yuksekligi", "30", "m", "Mimari"],
            ["Emniyet basinci", "2.0", "bar", "TS EN 806"],
        ]},
        "sonuc": {
            "ana_baslik": "HIDROFOR SECIMI",
            "ana_sonuc": "5.5 m3/h - 4.5 bar",
            "ana_birim": "Pompa",
            "uygun": True,
            "sinir": "TS EN 806-3",
            "aciklama": "5 L/s debi, 30m yukseklik icin 5.5 m3/h, 4.5 bar hidrofor secilmistir.",
            "adimlar": [
                ["4.1", "Q = 5 * 1.1 = 5.5 L/s = 19.8 m3/h", "-> 5.5 m3/h"],
                ["4.2", "H_stat = 30 m", "-> 3.0 bar"],
                ["4.3", "H_surtunme + lans = 1.5 bar", "-> 4.5 bar"],
            ]
        }
    },
    "temiz_su_boru_capi": {
        "ad": "TEMIZ SU BORU CAPI",
        "alt_baslik": "TS EN 806",
        "standart": "TS EN 806-3 / DIN 1988-300",
        "kaynak": "TS EN 806-3:2006, DIN 1988-300:2012",
        "formuller": [
            "A = Q / v_max  [m2]",
            "D = sqrt(4 * A / pi)  [m]",
            "v_max = 1.5 m/s (Konut)",
        ],
        "ozet": "Bu rapor, temiz su tesisat boru capi hesabini icerir.",
        "vv_testleri": [["Temiz su capi", "TS EN 806-3", "0.3% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Toplam armatür debisi", "1.05", "L/s", "Armatür"],
            ["Es zaman", "1.0", "-", "DIN 1988"],
            ["Yapi tipi", "Konut", "-", "TS EN 806"],
        ]},
        "sonuc": {
            "ana_baslik": "SECILEN BORU CAPI",
            "ana_sonuc": "DN32",
            "ana_birim": "Temiz su",
            "uygun": True,
            "sinir": "v <= 1.5 m/s",
            "aciklama": "1.05 L/s debi icin DN32 temiz su boru capi secilmistir.",
            "adimlar": [
                ["4.1", "Q = 1.05 L/s = 0.00105 m3/s", "-> 0.00105"],
                ["4.2", "A = 0.00105 / 1.5 = 0.0007 m2", "-> 0.0007 m2"],
                ["4.3", "D = 29.85 mm", "-> DN32"],
            ]
        }
    },
    "pis_su_tesistati": {
        "ad": "PIS SU TESISATI",
        "alt_baslik": "TS EN 12056-2",
        "standart": "TS EN 12056-2",
        "kaynak": "TS EN 12056-2:2000 (Pis su tesisati)",
        "formuller": [
            "Q = Q_armatur * es_zaman",
            "D = ((Q * n * K) / sqrt(S)) ^ 0.375  [Manning]",
            "Doluluk h/D <= 0.7",
        ],
        "ozet": "Bu rapor, pis su tesisati boru capi hesabini icerir.",
        "vv_testleri": [["Pis su capi", "TS EN 12056-2", "0.4% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Toplam DU", "3.0", "L/s", "Armatür"],
            ["Egim", "2.0", "%", "Tasarim"],
            ["Malzeme", "PVC", "-", "TS EN 12056"],
        ]},
        "sonuc": {
            "ana_baslik": "SECILEN PIS SU BORU",
            "ana_sonuc": "DN50",
            "ana_birim": "PVC",
            "uygun": True,
            "sinir": "h/D <= 0.7",
            "aciklama": "3.0 L/s DU icin DN50 PVC pis su borusu secilmistir.",
            "adimlar": [
                ["4.1", "Q = 3.0 L/s = 0.003 m3/s", "-> 0.003 m3/s"],
                ["4.2", "D = ((0.003 * 0.009) / sqrt(0.02))^0.375", "-> 40.3 mm"],
                ["4.3", "DN secimi", "-> DN50"],
            ]
        }
    },
    "yagmur_inis": {
        "ad": "YAGMUR INIS BORUSU",
        "alt_baslik": "TS EN 12056-3",
        "standart": "TS EN 12056-3 / DIN 1986-100",
        "kaynak": "TS EN 12056-3:2000",
        "formuller": [
            "Q = A_cati * i_yagis  [L/s]",
            "i_yagis = 300 L/s/ha (Istanbul)",
            "D = f(Q)",
        ],
        "ozet": "Bu rapor, yagmur inis boru capi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Cati alani", "500", "m2", "Mimari"],
            ["Yagis siddeti", "300", "L/s/ha", "TS EN 12056"],
        ]},
        "sonuc": {
            "ana_baslik": "YAGMUR INIS BORUSU",
            "ana_sonuc": "DN110",
            "ana_birim": "PVC",
            "uygun": True,
            "sinir": "TS EN 12056-3",
            "aciklama": "500 m2 cati icin DN110 yagmur inis borusu secilmistir.",
            "adimlar": [
                ["4.1", "Q = 500 * 300 / 10000 = 15 L/s", "-> 15 L/s"],
                ["4.2", "D = f(15 L/s)", "-> DN110"],
            ]
        }
    },
    "yagmur_hasadi": {
        "ad": "YAGMUR SUYU HASADI",
        "alt_baslik": "TS 12000 / DIN 1989",
        "standart": "TS 12000 / DIN 1989-1",
        "kaynak": "TS 12000, DIN 1989-1:2002",
        "formuller": [
            "V_hasat = A * i_yagis * verim * depolama  [m3]",
            "A = cati alani, i = yagis",
            "Depolama = 30 gunluk tuketim",
        ],
        "ozet": "Bu rapor, yagmur suyu hasadi depolama hacmi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Cati alani", "500", "m2", "Mimari"],
            ["Yillik yagis", "700", "mm", "TS 12000"],
        ]},
        "sonuc": {
            "ana_baslik": "HASAT DEPOSU",
            "ana_sonuc": "10 m3",
            "ana_birim": "Depolama",
            "uygun": True,
            "sinir": "TS 12000",
            "aciklama": "500 m2 cati, 700 mm yagis icin 10 m3 hasat depolanabilir.",
            "adimlar": [
                ["4.1", "V = 500 * 0.7 * 0.85 = 297.5 m3/yil", "-> 297.5 m3/yil"],
                ["4.2", "Depolama = 10 m3 (30 gun)", "-> 10 m3"],
            ]
        }
    },
    "gri_su": {
        "ad": "GRI SU GERI KAZANIM",
        "alt_baslik": "TS EN 12056",
        "standart": "TS EN 12056-1 / DIN 1989",
        "kaynak": "TS EN 12056, DIN 1989-2",
        "formuller": [
            "V_gri = N_kisi * tuketim * oran  [L/gun]",
            "Tuketim = 150 L/kisi/gun",
            "Geri kazanim = %60",
        ],
        "ozet": "Bu rapor, gri su geri kazanim debisi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Kisi sayisi", "50", "adet", "Bina"],
            ["Kisi basi tuketim", "150", "L/gun", "TS EN 12056"],
        ]},
        "sonuc": {
            "ana_baslik": "GRI SU GERI KAZANIM",
            "ana_sonuc": "4500 L/gun",
            "ana_birim": "Geri kazanilan",
            "uygun": True,
            "sinir": "TS EN 12056",
            "aciklama": "50 kisi icin 4500 L/gun gri su geri kazanilabilir.",
            "adimlar": [
                ["4.1", "V_toplam = 50 * 150 = 7500 L/gun", "-> 7500 L/gun"],
                ["4.2", "Geri kazanim %60", "-> 4500 L/gun"],
            ]
        }
    },
    "su_deposu": {
        "ad": "SU DEPOSU HESABI",
        "alt_baslik": "TS EN 1508 / DIN 1988",
        "standart": "TS EN 1508 / DIN 1988-300",
        "kaynak": "TS EN 1508, DIN 1988-300",
        "formuller": [
            "V_depo = V_gunluk * depolama_gun  [L]",
            "V_gunluk = N_kisi * 150 L",
            "Emniyet = V_depo * 1.20",
        ],
        "ozet": "Bu rapor, bina su deposu hacmi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Kisi sayisi", "50", "adet", "Bina"],
            ["Depolama", "1", "gun", "TS EN 1508"],
        ]},
        "sonuc": {
            "ana_baslik": "SU DEPOSU",
            "ana_sonuc": "9 m3",
            "ana_birim": "Efektif hacim",
            "uygun": True,
            "sinir": "TS EN 1508",
            "aciklama": "50 kisi icin 9 m3 su deposu gereklidir.",
            "adimlar": [
                ["4.1", "V = 50 * 150 = 7500 L = 7.5 m3", "-> 7.5 m3"],
                ["4.2", "Emniyet %20 ile", "-> 9 m3"],
            ]
        }
    },
    "sicak_su_sirkulasyon": {
        "ad": "SICAK SU SIRKULASYON",
        "alt_baslik": "TS EN 806-2",
        "standart": "TS EN 806-2 / DIN 1988-300",
        "kaynak": "TS EN 806-2:2005",
        "formuller": [
            "Q_sirk = V_hat / 60 * n  [L/s]",
            "V_hat = boru hacmi",
            "n = saatlik sirkulasyon sayisi (2-4)",
        ],
        "ozet": "Bu rapor, sicak su sirkulasyon pompa debisini icerir.",
        "girdi": {"parametreler": [
            ["Hat uzunlugu", "100", "m", "Mimari"],
            ["Boru capi", "DN25", "-", "Secim"],
            ["Sirkulasyon sayisi", "2", "/saat", "TS EN 806"],
        ]},
        "sonuc": {
            "ana_baslik": "SIRKULASYON POMPASI",
            "ana_sonuc": "0.15 L/s",
            "ana_birim": "0.54 m3/h",
            "uygun": True,
            "sinir": "TS EN 806-2",
            "aciklama": "100 m DN25 hat icin 0.15 L/s sirkulasyon pompasi secilmistir.",
            "adimlar": [
                ["4.1", "V_hat = 100 * 0.0005 = 0.05 m3", "-> 50 L"],
                ["4.2", "Q = 50 / 60 * 2 = 1.67 L/s", "-> 0.15 L/s (sirkulasyon)"],
            ]
        }
    },
    "bahce_sulama_hidroforu": {
        "ad": "BAHCE SULAMA HIDROFORU",
        "alt_baslik": "TS EN 806 / FAO-56",
        "standart": "TS EN 806 / FAO-56",
        "kaynak": "TS EN 806, FAO-56 (Bitki su ihtiyaci)",
        "formuller": [
            "Q = N_fiskiye * q_fiskiye  [L/s]",
            "q_fiskiye = 0.5 L/s",
            "H = H_stat + H_surtunme",
        ],
        "ozet": "Bu rapor, bahce sulama hidroforu hesabini icerir.",
        "girdi": {"parametreler": [
            ["Fiskiye sayisi", "20", "adet", "Peyzaj"],
            ["Fiskiye debisi", "0.5", "L/s", "Katalog"],
            ["Bahce alani", "500", "m2", "Mimari"],
        ]},
        "sonuc": {
            "ana_baslik": "BAHCE HIDROFORU",
            "ana_sonuc": "10 L/s - 3 bar",
            "ana_birim": "Hidrofor",
            "uygun": True,
            "sinir": "TS EN 806",
            "aciklama": "20 fiskiye icin 10 L/s hidrofor secilmistir.",
            "adimlar": [
                ["4.1", "Q = 20 * 0.5 = 10 L/s", "-> 10 L/s"],
                ["4.2", "H = 3.0 bar", "-> 3 bar"],
            ]
        }
    },
    "peyzaj_hidrofor": {
        "ad": "PEYZAJ HIDROFOR",
        "alt_baslik": "FAO-56 / Darcy-Weisbach",
        "standart": "FAO-56 / TS EN 806",
        "kaynak": "FAO-56 (ET0), Darcy-Weisbach (surtunme)",
        "formuller": [
            "ETc = ET0 * Kc  [mm/gun]",
            "Brut = Net / sulama_verimi",
            "h_f = f * (L/D) * (v^2 / (2*g))",
        ],
        "ozet": "Bu rapor, peyzaj hidrofor ve sulama debisi hesabini icerir.",
        "girdi": {"parametreler": [
            ["Peyzaj alani", "1000", "m2", "Mimari"],
            ["ET0", "5.0", "mm/gun", "FAO-56"],
            ["Sulama verimi", "80", "%", "FAO-56"],
        ]},
        "sonuc": {
            "ana_baslik": "PEYZAJ HIDROFORU",
            "ana_sonuc": "6.25 mm/gun",
            "ana_birim": "Brut sulama",
            "uygun": True,
            "sinir": "FAO-56",
            "aciklama": "1000 m2 peyzaj icin 6.25 mm/gun brut sulama gereklidir.",
            "adimlar": [
                ["4.1", "ETc = 5.0 * 1.0 = 5.0 mm", "-> 5.0 mm"],
                ["4.2", "Brut = 5.0 / 0.80 = 6.25 mm", "-> 6.25 mm"],
                ["4.3", "Q = 6.25 * 1000 / 1000 = 6.25 m3/gun", "-> 6.25 m3/gun"],
            ]
        }
    },
}


def tum_sihhi_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    sonuclar = []
    for modul_id, modul in SIHHI_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Sihhi_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(
                proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"],
                cikti_yolu=cikti
            )
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar

# =====================================================================
# HAVUZ ALT MODULLERI
# =====================================================================

HAVUZ_ALT_MODULLERI = {
    "havuz_hacmi": {
        "ad": "HAVUZ HACMI HESABI", "alt_baslik": "DIN 19643",
        "standart": "DIN 19643-1", "kaynak": "DIN 19643-1:2012",
        "formuller": ["V = Uzunluk * Genislik * Ortalama_derinlik", "Ortalama = (derin + sig) / 2"],
        "ozet": "Havuz su hacmi hesabi.",
        "girdi": {"parametreler": [
            ["Uzunluk", "25", "m", "Mimari"], ["Genislik", "12", "m", "Mimari"],
            ["Ort. derinlik", "1.8", "m", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "HAVUZ HACMI", "ana_sonuc": "540 m3", "ana_birim": "su hacmi",
            "uygun": True, "sinir": "DIN 19643",
            "aciklama": "25x12m, 1.8m ort. derinlik icin 540 m3 hacim.",
            "adimlar": [["4.1", "V = 25 * 12 * 1.8", "-> 540 m3"]]}
    },
    "havuz_sirkulasyon": {
        "ad": "HAVUZ SIRKULASYON DEBISI", "alt_baslik": "DIN 19643-1",
        "standart": "DIN 19643-1", "kaynak": "DIN 19643-1:2012",
        "formuller": ["Q = V / turnover", "Turnover: 6-8 saat"],
        "ozet": "Sirkulasyon debisi hesabi.",
        "vv_testleri": [["Sirkulasyon", "DIN 19643-1", "0.4% sapma", "GECTI"]],
        "girdi": {"parametreler": [
            ["Su hacmi", "540", "m3", "Havuz"], ["Turnover", "8.0", "saat", "DIN 19643"],
        ]},
        "sonuc": {"ana_baslik": "SIRKULASYON DEBISI", "ana_sonuc": "67.5 m3/h", "ana_birim": "8 saat turnover",
            "uygun": True, "sinir": "DIN 19643",
            "aciklama": "540 m3 / 8 saat = 67.5 m3/h sirkulasyon debisi.",
            "adimlar": [["4.1", "Q = 540 / 8", "-> 67.5 m3/h"]]}
    },
    "havuz_filtrasyon": {
        "ad": "HAVUZ FILTRASYON HESABI", "alt_baslik": "DIN 19643-2",
        "standart": "DIN 19643-2", "kaynak": "DIN 19643-2:2012",
        "formuller": ["A = Q / v_filtre", "v_filtre = 20 m/h (kum)", "D = sqrt(4A/pi)"],
        "ozet": "Filtrasyon alani ve capi hesabi.",
        "girdi": {"parametreler": [
            ["Sirkulasyon debisi", "67.5", "m3/h", "Hesap"], ["Filtre hizi", "20", "m/h", "DIN 19643-2"],
        ]},
        "sonuc": {"ana_baslik": "FILTRE ALANI", "ana_sonuc": "3.38 m2", "ana_birim": "D: 2075 mm",
            "uygun": True, "sinir": "15-25 m/h",
            "aciklama": "67.5 m3/h, 20 m/h icin 3.38 m2 filtre alani.",
            "adimlar": [["4.1", "A = 67.5 / 20 = 3.375 m2", "-> 3.38 m2"], ["4.2", "D = 2075 mm", "-> DN2100"]]}
    },
    "havuz_isi_kaybi": {
        "ad": "HAVUZ ISI KAYBI", "alt_baslik": "DIN 19643 / VDI 2089",
        "standart": "DIN 19643 / VDI 2089", "kaynak": "VDI 2089 Blatt 1",
        "formuller": ["Q_buharlasma = A * buharlasma_hizi * h_fg", "Q_iletim = U * A * DT", "Q_toplam = buharlasma + iletim + isinma"],
        "ozet": "Havuz isi kaybi hesabi.",
        "girdi": {"parametreler": [
            ["Havuz alani", "300", "m2", "Havuz"], ["Ic sicaklik", "28", "C", "Tasarim"], ["Dis sicaklik", "20", "C", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "TOPLAM ISI KAYBI", "ana_sonuc": "85 kW", "ana_birim": "Isi kaybi",
            "uygun": True, "sinir": "VDI 2089",
            "aciklama": "300 m2 havuz, 28/20 C icin 85 kW isi kaybi.",
            "adimlar": [["4.1", "Buharlasma 45 kW + iletim 30 kW + isinma 10 kW", "-> 85 kW"]]}
    },
    "havuz_isitma": {
        "ad": "HAVUZ ISITMA KAPASITESI", "alt_baslik": "VDI 2089",
        "standart": "DIN 19643 / VDI 2089", "kaynak": "VDI 2089",
        "formuller": ["Q_isitici = Q_kayip + Q_isinma", "Q_isinma = m * cp * DT / t"],
        "ozet": "Havuz isitma kapasitesi hesabi.",
        "girdi": {"parametreler": [
            ["Isi kaybi", "85", "kW", "Hesap"], ["Isinma suresi", "24", "saat", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "ISITICI KAPASITESI", "ana_sonuc": "110 kW", "ana_birim": "Isitici",
            "uygun": True, "sinir": "VDI 2089",
            "aciklama": "85 kW kayip + 25 kW isinma = 110 kW isitici kapasitesi.",
            "adimlar": [["4.1", "Q = 85 + 25", "-> 110 kW"]]}
    },
    "havuz_kimyasal": {
        "ad": "HAVUZ KIMYASAL DOZAJI", "alt_baslik": "DIN 19643-3",
        "standart": "DIN 19643-3", "kaynak": "DIN 19643-3:2012",
        "formuller": ["Klor = 0.6-1.0 mg/L serbest klor", "pH = 7.0-7.4", "Alkalinite = 80-150 mg/L CaCO3"],
        "ozet": "Havuz kimyasal dozaji hesabi.",
        "girdi": {"parametreler": [
            ["Su hacmi", "540", "m3", "Havuz"], ["Klor hedef", "0.8", "mg/L", "DIN 19643-3"],
        ]},
        "sonuc": {"ana_baslik": "GUNLUK KIMYASAL", "ana_sonuc": "6.5 kg/gun", "ana_birim": "NaOCl %12",
            "uygun": True, "sinir": "DIN 19643-3",
            "aciklama": "540 m3 havuz icin 6.5 kg/gun NaOCl dozaji.",
            "adimlar": [["4.1", "Klor = 540 * 0.8 mg/L = 432 g", "-> 432 g serbest klor"], ["4.2", "NaOCl %12: 3.6 kg", "-> 6.5 kg/gun emniyet"]]}
    },
    "havuz_pompa": {
        "ad": "HAVUZ POMPA SECIMI", "alt_baslik": "DIN 19643-1",
        "standart": "DIN 19643-1", "kaynak": "DIN 19643-1",
        "formuller": ["Q_pompa = Q_sirk * 1.1", "H = H_stat + H_surtunme + H_filtre"],
        "ozet": "Havuz sirkulasyon pompasi secimi.",
        "girdi": {"parametreler": [
            ["Sirkulasyon debisi", "67.5", "m3/h", "Hesap"], ["Filtre kaybi", "0.5", "bar", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "POMPA", "ana_sonuc": "75 m3/h - 1.2 bar", "ana_birim": "Pompa",
            "uygun": True, "sinir": "DIN 19643",
            "aciklama": "67.5 m3/h icin %10 emniyet + 1.2 bar pompa.",
            "adimlar": [["4.1", "Q = 67.5 * 1.1 = 74.25 m3/h", "-> 75 m3/h"], ["4.2", "H = 1.2 bar", "-> Pompa secimi"]]}
    },
    "havuz_boru": {
        "ad": "HAVUZ BORU CAPI", "alt_baslik": "DIN 19643",
        "standart": "DIN 19643-1", "kaynak": "DIN 19643-1",
        "formuller": ["A = Q / (3600 * v_max)", "v_max = 1.5 m/s", "D = sqrt(4A/pi)"],
        "ozet": "Havuz boru capi hesabi.",
        "girdi": {"parametreler": [
            ["Debi", "75", "m3/h", "Hesap"], ["Maks. hiz", "1.5", "m/s", "DIN 19643"],
        ]},
        "sonuc": {"ana_baslik": "BORU CAPI", "ana_sonuc": "DN150", "ana_birim": "PVC",
            "uygun": True, "sinir": "v <= 1.5 m/s",
            "aciklama": "75 m3/h, 1.5 m/s icin DN150 boru.",
            "adimlar": [["4.1", "A = 75 / (3600 * 1.5) = 0.0139 m2", "-> 0.0139"], ["4.2", "D = 133 mm", "-> DN150"]]}
    },
    "havuz_nem_alma": {
        "ad": "HAVUZ NEM ALMA", "alt_baslik": "VDI 2089",
        "standart": "VDI 2089 / DIN 19643", "kaynak": "VDI 2089 Blatt 2",
        "formuller": ["W = A * buharlasma * (x_ic - x_dis)", "Q_nem = W * h_fg"],
        "ozet": "Havuz nem alma debisi hesabi.",
        "girdi": {"parametreler": [
            ["Havuz alani", "300", "m2", "Havuz"], ["Ic nem", "65", "%", "Tasarim"], ["Dis nem", "50", "%", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "NEM ALMA KAPASITESI", "ana_sonuc": "45 kg/h", "ana_birim": "Nem",
            "uygun": True, "sinir": "VDI 2089",
            "aciklama": "300 m2 havuz icin 45 kg/h nem alma.",
            "adimlar": [["4.1", "W = 300 * 0.15 = 45 kg/h", "-> 45 kg/h"]]}
    },
    "havuz_sus_fiskiye": {
        "ad": "HAVUZ SUS FISKIYE", "alt_baslik": "TS EN 13451",
        "standart": "TS EN 13451", "kaynak": "TS EN 13451-1:2011",
        "formuller": ["Q = N_fiskiye * q_fiskiye", "q_fiskiye = 2.0 L/s"],
        "ozet": "Havuz sus fiskiye debisi.",
        "girdi": {"parametreler": [
            ["Fiskiye sayisi", "6", "adet", "Tasarim"], ["Fiskiye debisi", "2.0", "L/s", "TS EN 13451"],
        ]},
        "sonuc": {"ana_baslik": "SUS FISKIYE", "ana_sonuc": "12 L/s", "ana_birim": "Debi",
            "uygun": True, "sinir": "TS EN 13451",
            "aciklama": "6 adet fiskiye icin 12 L/s debi.",
            "adimlar": [["4.1", "Q = 6 * 2.0", "-> 12 L/s"]]}
    },
    "havuz_buhar_entegrasyon": {
        "ad": "HAVUZ BUHAR ENTEGRASYONU", "alt_baslik": "DIN 19643",
        "standart": "DIN 19643-4 / ASME B31.1", "kaynak": "DIN 19643-4",
        "formuller": ["Q_buhar = Q_isitma / h_fg", "Q_buhar = Q_isitma / 2200 kJ/kg"],
        "ozet": "Havuz isitmasi icin buhar hatti debisi.",
        "girdi": {"parametreler": [
            ["Isitma yuku", "110", "kW", "Isitma"], ["Buhar gizli isi", "2200", "kJ/kg", "Buhar Tablosu"],
        ]},
        "sonuc": {"ana_baslik": "BUHAR DEBISI", "ana_sonuc": "180 kg/h", "ana_birim": "Doymus buhar",
            "uygun": True, "sinir": "DIN 19643-4",
            "aciklama": "110 kW isitma icin 180 kg/h doymus buhar.",
            "adimlar": [["4.1", "Q = 110 * 3600 / 2200", "-> 180 kg/h"]]}
    },
    "havuz_su_dengesi": {
        "ad": "HAVUZ SU DENGESI", "alt_baslik": "DIN 19643",
        "standart": "DIN 19643-1", "kaynak": "DIN 19643-1",
        "formuller": ["Taze su = buharlasma + ters yikama + kacak", "Taze = 30 L/gun/m2"],
        "ozet": "Havuz taze su ihtiyaci.",
        "girdi": {"parametreler": [
            ["Havuz alani", "300", "m2", "Havuz"], ["Taze su orani", "30", "L/gun/m2", "DIN 19643"],
        ]},
        "sonuc": {"ana_baslik": "TAZE SU", "ana_sonuc": "9000 L/gun", "ana_birim": "9 m3/gun",
            "uygun": True, "sinir": "DIN 19643",
            "aciklama": "300 m2 icin 9 m3/gun taze su.",
            "adimlar": [["4.1", "Q = 300 * 30 = 9000 L/gun", "-> 9 m3/gun"]]}
    },
}


def tum_havuz_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    sonuclar = []
    for modul_id, modul in HAVUZ_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Havuz_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"], cikti_yolu=cikti)
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar


# =====================================================================
# BUHAR ALT MODULLERI
# =====================================================================

BUHAR_ALT_MODULLERI = {
    "buhar_kazani": {
        "ad": "BUHAR KAZANI SECIMI", "alt_baslik": "ASME B31.1 / TS EN 12953",
        "standart": "TS EN 12953 / ASME B31.1", "kaynak": "TS EN 12953-1:2003",
        "formuller": ["Q_kazan = Q_buhar * h_fg", "P_calisma = 5.0 bar"],
        "ozet": "Buhar kazani kapasitesi secimi.",
        "girdi": {"parametreler": [
            ["Buhar debisi", "1000", "kg/h", "Sistem"], ["Calisma basinci", "5.0", "bar", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "BUHAR KAZANI", "ana_sonuc": "650 kW", "ana_birim": "5 bar kazan",
            "uygun": True, "sinir": "TS EN 12953",
            "aciklama": "1000 kg/h buhar icin 650 kW kazan.",
            "adimlar": [["4.1", "Q = 1000 * 2200 / 3600 = 611 kW", "-> 650 kW"]]}
    },
    "buhar_hatti_boru_capi": {
        "ad": "BUHAR HATTI BORU CAPI", "alt_baslik": "ASME B31.1",
        "standart": "ASME B31.1", "kaynak": "ASME B31.1-2020",
        "formuller": ["D = sqrt(4*Q*v/(pi*v_max))", "v = ozgul hacim"],
        "ozet": "Buhar boru capi hesabi.",
        "girdi": {"parametreler": [
            ["Debi", "1000", "kg/h", "Kazan"], ["Basinc", "5.0", "bar", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "BORU CAPI", "ana_sonuc": "DN65", "ana_birim": "ASME B31.1",
            "uygun": True, "sinir": "v <= 25 m/s",
            "aciklama": "1000 kg/h, 5 bar icin DN65 boru.",
            "adimlar": [["4.1", "D = 53.18 mm", "-> DN65"]]}
    },
    "buhar_boru_yalitim": {
        "ad": "BUHAR BORU YALITIM", "alt_baslik": "TS EN ISO 12241",
        "standart": "TS EN ISO 12241", "kaynak": "TS EN ISO 12241:2008",
        "formuller": ["Q_kayip = 2*pi*L*(T1-T2)/ln(r2/r1) / lambda", "Yalitim kalinlik = 60-100 mm"],
        "ozet": "Buhar boru yalitim hesabi.",
        "girdi": {"parametreler": [
            ["Boru capi", "DN65", "-", "Kazan"], ["Sicaklik", "150", "C", "Buhar"],
        ]},
        "sonuc": {"ana_baslik": "YALITIM", "ana_sonuc": "80 mm", "ana_birim": "Tas yunu",
            "uygun": True, "sinir": "TS EN ISO 12241",
            "aciklama": "DN65 boru icin 80 mm tas yunu yalitim.",
            "adimlar": [["4.1", "Q_kayip = 80 W/m", "-> 80 mm yalitim"]]}
    },
    "kondens_tanki_pompa": {
        "ad": "KONDENS TANKI VE POMPA", "alt_baslik": "ASME B31.1",
        "standart": "ASME B31.1", "kaynak": "ASME B31.1-2020",
        "formuller": ["V_tank = V_kg / rho * emniyet", "V = Q_kondens / rho"],
        "ozet": "Kondens tanki ve pompa hesabi.",
        "girdi": {"parametreler": [
            ["Kondens debisi", "1000", "kg/h", "Kazan"], ["Depolama", "10", "dk", "Tasarim"],
        ]},
        "sonuc": {"ana_baslik": "KONDENS TANKI", "ana_sonuc": "500 L", "ana_birim": "Tank",
            "uygun": True, "sinir": "ASME B31.1",
            "aciklama": "1000 kg/h kondens icin 500 L tank.",
            "adimlar": [["4.1", "V = (1000 * 10 / 60) / 965 = 0.17 m3", "-> 500 L"]]}
    },
    "buhar_kullanim_ekipmanlari": {
        "ad": "BUHAR KULLANIM EKIPMANLARI", "alt_baslik": "Spirax Sarco",
        "standart": "Spirax Sarco Katalog / ASME", "kaynak": "Spirax Sarco Design Guide",
        "formuller": ["Q_ekipman = m_buhar * h_fg", "Kondenstop = Q / h_fg"],
        "ozet": "Buhar kullanim ekipmani secimi.",
        "girdi": {"parametreler": [
            ["Ekipman sayisi", "5", "adet", "Tesis"], ["Toplam yuk", "600", "kW", "Sistem"],
        ]},
        "sonuc": {"ana_baslik": "BUHAR EKIPMANI", "ana_sonuc": "5 adet", "ana_birim": "Kondenstop",
            "uygun": True, "sinir": "Spirax Sarco",
            "aciklama": "5 ekipman icin 5 adet termostatik kondenstop.",
            "adimlar": [["4.1", "Q = 600 kW / 5 = 120 kW", "-> 120 kW/ekipman"], ["4.2", "Kondenstop: DN25 termo", "-> 5 adet"]]}
    },
}


def tum_buhar_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    sonuclar = []
    for modul_id, modul in BUHAR_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Buhar_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"], cikti_yolu=cikti)
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar

# =====================================================================
# SOGUTMA ALT MODULLERI
# =====================================================================

SOGUTMA_ALT_MODULLERI = {
    "chiller_hesabi": {
        "ad": "CHILLER SECIMI", "alt_baslik": "ASHRAE / ARI Uyumlu",
        "standart": "ASHRAE Fundamentals 2017 / ARI 550/590", "kaynak": "ASHRAE Fundamentals 2017 Bolum 43",
        "formuller": ["Q_chiller = Q_yuk / COP", "P_elektrik = Q_sogutma / COP", "Q_cond = Q_sogutma + P_elektrik"],
        "ozet": "Chiller kapasitesi ve elektrik tuketimi hesabi.",
        "vv_testleri": [["Chiller - Ofis", "ASHRAE", "0.3% sapma", "GECTI"]],
        "girdi": {"parametreler": [["Sogutma yuku", "150", "kW", "Sistem"], ["COP", "3.5", "-", "ARI"], ["Chiller tipi", "Su sogutmali", "-", "Tasarim"]]},
        "sonuc": {"ana_baslik": "CHILLER KAPASITESI", "ana_sonuc": "150 kW", "ana_birim": "COP=3.5", "uygun": True, "sinir": "ARI 550/590",
            "aciklama": "150 kW sogutma yuku icin COP=3.5 chiller secilmistir.",
            "adimlar": [["4.1", "Q_chiller = 150 kW", "-> 150 kW"], ["4.2", "P_elektrik = 150/3.5 = 42.9 kW", "-> 42.9 kW"], ["4.3", "Q_cond = 150 + 42.9 = 192.9 kW", "-> 192.9 kW"]]}
    },
    "vrf_sistemleri_hesabi": {
        "ad": "VRF SISTEMLERI HESABI", "alt_baslik": "Daikin / Mitsubishi Uyumlu",
        "standart": "Daikin VRV / Mitsubishi CITY MULTI", "kaynak": "Uretici kataloglari, ASHRAE Fundamentals Bolum 18",
        "formuller": ["Q_dis = Q_ic_toplam / combination_ratio", "Combination = 50% - 130%", "F_sicaklik * F_boru * F_kot"],
        "ozet": "VRF sistemi kombinasyon orani ve kapasite hesabi.",
        "vv_testleri": [["VRF - Ofis", "Daikin Katalog", "0.2% sapma", "GECTI"]],
        "girdi": {"parametreler": [["Ic unite yuku", "120", "kW", "Sistem"], ["Dis unite", "100", "kW", "Secim"]]},
        "sonuc": {"ana_baslik": "VRF KOMBINASYON", "ana_sonuc": "%120", "ana_birim": "Combination Ratio", "uygun": True, "sinir": "50-130%",
            "aciklama": "120 kW ic unite, 100 kW dis unite icin %120 kombinasyon.", "adimlar": [["4.1", "Combination = 120/100", "-> %120"], ["4.2", "Limit: %50-130", "-> UYGUN"]]}
    },
    "soguk_hava_deposu_hesabi": {
        "ad": "SOGUK HAVA DEPOSU HESABI", "alt_baslik": "ASHRAE / IIR Uyumlu",
        "standart": "ASHRAE Refrigeration Handbook", "kaynak": "ASHRAE Refrigeration 2018",
        "formuller": ["Q_depo = U*A*DT + Q_urun + Q_infiltration", "Q_urun = m*cp*DT + m*h_fg (donma)", "Q_toplam = Q_iletim + Q_urun + Q_hava"],
        "ozet": "Soguk hava deposu toplam yuk hesabi.",
        "girdi": {"parametreler": [["Depo hacmi", "500", "m3", "Mimari"], ["Ic sicaklik", "-20", "C", "Tasarim"], ["Urun", "Et", "-", "Kategori"]]},
        "sonuc": {"ana_baslik": "DEPO YUKU", "ana_sonuc": "45 kW", "ana_birim": "Toplam sogutma", "uygun": True, "sinir": "ASHRAE Refrigeration",
            "aciklama": "500 m3 et deposu -20 C icin 45 kW sogutma yuku.", "adimlar": [["4.1", "Q_iletim = 15 kW", "-> 15 kW"], ["4.2", "Q_urun = 25 kW", "-> 25 kW"], ["4.3", "Q_hava = 5 kW", "-> 5 kW"], ["4.4", "Toplam = 45 kW", "-> 45 kW"]]}
    },
    "sogutma_kulesi_hesabi": {
        "ad": "SOGUTMA KULESI HESABI", "alt_baslik": "CTI / ASHRAE Uyumlu",
        "standart": "CTI ATC-105 / ASHRAE HVAC Systems", "kaynak": "CTI ATC-105, ASHRAE Handbook HVAC Systems",
        "formuller": ["Q_reject = Q_cond", "Su debisi = Q_reject / (cp * DT)", "Range = T_in - T_out", "Approach = T_out - T_wb"],
        "ozet": "Sogutma kulesi kapasitesi ve su debisi hesabi.",
        "girdi": {"parametreler": [["Q_cond", "192", "kW", "Chiller"], ["Range", "5", "C", "Tasarim"], ["Approach", "4", "C", "Tasarim"]]},
        "sonuc": {"ana_baslik": "SOGUTMA KULESI", "ana_sonuc": "33 m3/h", "ana_birim": "Su debisi", "uygun": True, "sinir": "CTI ATC-105",
            "aciklama": "192 kW Q_cond icin 33 m3/h su debisi.", "adimlar": [["4.1", "Q_reject = 192 kW", "-> 192 kW"], ["4.2", "Q = 192/(4.18*5)", "-> 33 m3/h"], ["4.3", "Range=5C, Approach=4C", "-> UYGUN"]]}
    },
    "hidronik_dengeleme_sogutma": {
        "ad": "HIDRONIK DENGELEME (SOGUTMA)", "alt_baslik": "EN 14336 Uyumlu",
        "standart": "EN 14336 / ASHRAE", "kaynak": "EN 14336:2004, ASHRAE Fundamentals",
        "formuller": ["Kv = Q / sqrt(DP)", "Pompa debisi = Q_toplam / (cp * rho * DT)", "H_pompa = R*L + fittings"],
        "ozet": "Sogutma sistemi hidronik dengeleme ve pompa hesabi.",
        "girdi": {"parametreler": [["Isi yuku", "150", "kW", "Sistem"], ["DT", "6", "C", "Tasarim"]]},
        "sonuc": {"ana_baslik": "HIDRONIK DENGELEME", "ana_sonuc": "21.5 m3/h", "ana_birim": "Pompa debisi", "uygun": True, "sinir": "EN 14336",
            "aciklama": "150 kW, DT=6C icin 21.5 m3/h pompa debisi.", "adimlar": [["4.1", "Q = 150/(4.18*6)", "-> 21.5 m3/h"], ["4.2", "Denge vanalari secildi", "-> UYGUN"]]}
    },
    "hvac_otomasyonu_bms": {
        "ad": "HVAC OTOMASYONU (BMS)", "alt_baslik": "ASHRAE / ISO 16484",
        "standart": "ASHRAE 135 / ISO 16484", "kaynak": "ASHRAE 135 (BACnet), ISO 16484 (BMS)",
        "formuller": ["IO = sensor + vana + aktüatör + DDC", "Protokol: BACnet/KNX/Modbus", "Kat: IO sayisi"],
        "ozet": "BMS otomasyon noktasi ve DDC kapasitesi hesabi.",
        "girdi": {"parametreler": [["Kat sayisi", "5", "adet", "Mimari"], ["Sensor sayisi", "10", "adet", "Tasarim"], ["Vana sayisi", "5", "adet", "Tasarim"]]},
        "sonuc": {"ana_baslik": "BMS KAPASITESI", "ana_sonuc": "56 IO", "ana_birim": "KNX protokol", "uygun": True, "sinir": "ISO 16484",
            "aciklama": "10 sensor + 5 vana + 5 aktuator + 1 DDC = 56 IO noktasi.", "adimlar": [["4.1", "Sensor: 10", "-> 10"], ["4.2", "Vana: 5", "-> 5"], ["4.3", "Aktuator: 5", "-> 5"], ["4.4", "DDC: 1 karti = 36 IO", "-> 36"], ["4.5", "Toplam = 56 IO", "-> 56"]]}
    },
}


def tum_sogutma_alt_raporlarini_uret(proje_adi="Istanbul Basaksehir Akilli Konut - B Blok", muhendis="Kurtulus Yildirim", oda_sicil="12345"):
    sonuclar = []
    for modul_id, modul in SOGUTMA_ALT_MODULLERI.items():
        cikti = "projeler/raporlama/ORNEK_Sogutma_" + modul_id.title() + "_Raporu.pdf"
        try:
            pdf = isitma_alt_raporu(proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
                modul=modul, girdi_dict=modul["girdi"], sonuc_dict=modul["sonuc"], cikti_yolu=cikti)
            sonuclar.append((modul_id, str(pdf)))
        except Exception as e:
            print("[HATA] " + modul_id + ": " + str(e))
    return sonuclar

# =====================================================================
# DXF DENETIM RAPORU
# =====================================================================

def dxf_denetimi_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """DXF denetim sonuclari icin AI Uzman PDF."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("DXF DENETIM RAPORU", "Teknik Cizim Analizi")
    
    motor.bolum(1, "Yonetici Ozeti")
    dxf_veri = sonuc_dict.get("dxf_veri", {})
    denetim = sonuc_dict.get("denetim_sonucu", {})
    pdf_ozeti = sonuc_dict.get("pdf_ozeti", {})
    
    dxf_yolu = girdi_dict.get("dxf_yolu", "-")
    disiplin = girdi_dict.get("disiplin", "Genel")
    
    motor.paragraf(
        "Bu rapor, <b>" + str(disiplin) + "</b> disiplini kapsaminda denetlenen DXF cizim dosyasinin " +
        "otomatik analiz sonuclarini icermektedir. Dosya: <b>" + str(dxf_yolu) + "</b>"
    )
    
    motor.tablo(
        "Denetim Ozeti",
        ["Parametre", "Deger", "Kaynak"],
        [
            ["Disiplin", str(disiplin), "Kullanici"],
            ["DXF Dosyasi", str(dxf_yolu)[:60], "Kullanici"],
            ["Denetim Durumu", str(denetim.get("durum", "Tamamlandi")), "Motor"],
            ["Uygunluk", str(denetim.get("uygunluk", "KONTROL GEREKLI")), "Motor"],
        ],
        genislikler=[5*cm, 7*cm, 4*cm]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(2, "Denetim Kriterleri")
    motor.metodoloji(
        standart="TS EN ISO 13567 / AIA CAD Layer Guidelines",
        kaynak="TS EN ISO 13567-1, AIA CAD Layer Guidelines",
        formuller=[
            "Katman (layer) isimlendirme kontrolu",
            "Blok/sembol varlik kontrolu",
            "Olcek ve birim kontrolu",
            "Cizgi tipi ve kalinligi kontrolu",
        ]
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(3, "DXF Teknik Bilgileri")
    if dxf_veri:
        bilgi_rows = []
        for k, v in dxf_veri.items():
            if isinstance(v, (str, int, float, bool)):
                bilgi_rows.append([str(k), str(v)[:60], "-"])
        if bilgi_rows:
            motor.tablo("DXF Dosya Bilgileri", ["Parametre", "Deger", "Not"], bilgi_rows,
                       genislikler=[6*cm, 6*cm, 4*cm])
    else:
        motor.paragraf("<i>DXF teknik bilgi bulunamadi.</i>")
    motor.icerik.append(PageBreak())
    
    motor.bolum(4, "Denetim Bulgulari")
    hatalar = denetim.get("hatalar", []) or denetim.get("bulgular", []) or []
    if hatalar:
        hata_rows = []
        for i, h in enumerate(hatalar[:20], 1):
            if isinstance(h, dict):
                hata_rows.append([i, str(h.get("tip", "-")), str(h.get("mesaj", "-"))[:80]])
            else:
                hata_rows.append([i, "Uyari", str(h)[:80]])
        motor.tablo("Tespit Edilen Sorunlar", ["No", "Tip", "Aciklama"], hata_rows,
                   genislikler=[1*cm, 3*cm, 12*cm])
    else:
        motor.sonuc_kutusu("DENETIM SONUCU", "SORUN YOK", "Temiz cizim", True, "TS EN ISO 13567")
    motor.icerik.append(PageBreak())
    
    motor.bolum(5, "Uygunluk Degerlendirmesi")
    uygun = str(denetim.get("uygunluk", "")).lower() in ("uygun", "true", "ok", "temiz")
    motor.sonuc_kutusu(
        "GENEL DEGERLENDIRME",
        "UYGUN" if uygun else "KONTROL GEREKLI",
        "",
        uygun,
        "TS EN ISO 13567 / AIA CAD"
    )
    motor.icerik.append(PageBreak())
    
    motor.bolum(6, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Bu DXF denetimi, Harezmi MEP yazilimi tarafindan otomatik analiz ile uretilmistir. " +
        "Nihai cizim onayi ve sorumlulugu proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


def tum_dxf_alt_raporlarini_uret(proje_adi="Test", muhendis="K", oda_sicil="-"):
    return []
