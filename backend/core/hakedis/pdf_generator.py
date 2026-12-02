# core/hakedis/pdf_generator.py
"""
Hakediş & Keşif - PDF Üretici
Emlak Konut formatında 2 sayfalık profesyonel hakediş PDF'i üretir.
"""

import io
import os
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont

from core.hakedis.calculations import D, yuvarla, sayi_yaziyla

# ======================================================================
# FONT KAYDI (Türkçe karakter desteği)
# ======================================================================
# Sıra: Windows Arial -> Linux imajındaki DejaVu Sans -> macOS Arial.
# Linux'ta hiç font kaydedilmezse aile eşlemesi bulunamıyor ve PDF üretimi
# ("can't map family/bold/italic for arial-bold") hatasıyla düşüyordu.
_FONT_CANDIDATES = (
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf",
     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
)


def _register_fonts() -> tuple[str, str]:
    """Türkçe glifleri taşıyan ilk bulunan yazı tipi ailesini kaydeder.

    Hiçbiri yoksa Helvetica'ya düşülür: PDF üretimi sürer, ancak Türkçe
    karakterler eksik kalır. Üretim imajında ``fonts-dejavu-core`` kuruludur.
    """
    for normal, bold in _FONT_CANDIDATES:
        if not os.path.exists(normal):
            continue
        bold_path = bold if os.path.exists(bold) else normal
        try:
            pdfmetrics.registerFont(TTFont("Arial", normal))
            pdfmetrics.registerFont(TTFont("Arial-Bold", bold_path))
            registerFontFamily(
                "Arial", normal="Arial", bold="Arial-Bold",
                italic="Arial", boldItalic="Arial-Bold",
            )
        except Exception:
            continue
        return "Arial", "Arial-Bold"
    return "Helvetica", "Helvetica-Bold"


FONT, FONT_BOLD = _register_fonts()


# ======================================================================
# YARDIMCI FONKSİYONLAR
# ======================================================================
def _tl(x) -> str:
    """Tutarı Türk formatında yazar: 1.234,56"""
    d = D(x)
    s = f"{d:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _tarih_tr(d) -> str:
    """Tarihi dd.MM.yyyy formatında yazar."""
    if d is None:
        return "-"
    if isinstance(d, str):
        return d
    return d.strftime("%d.%m.%Y")


def _yuzde_str(oran_decimal) -> str:
    """Oranı yüzde string'ine çevirir: 0.20 -> 20"""
    v = float(D(oran_decimal) * 100)
    if v == int(v):
        return f"{int(v)}"
    return f"{v:g}".replace(".", ",")


def _imza_bloklari(project, styles_normal):
    """Emlak Konut formatına benzer 3 sütunlu imza bloğu."""
    imza_stil = ParagraphStyle(
        name='Imza', parent=styles_normal, alignment=1,
        fontSize=8, leading=10,
    )
    satirlar = [
        [
            Paragraph(f"<b>{project.yuklenici or 'YÜKLENİCİ'}</b>", imza_stil),
            Paragraph(f"<b>{project.musavir or 'MÜŞAVİR'}</b>", imza_stil),
            Paragraph(f"<b>{project.idare or 'İDARE'}</b>", imza_stil),
        ],
        [
            Paragraph(f"\n\n\n{project.yuklenici_yetkili or '_ _ _ _ _ _'}", imza_stil),
            Paragraph(f"\n\n\n{project.musavir_yetkili or '_ _ _ _ _ _'}", imza_stil),
            Paragraph(f"\n\n\n{project.kontrol_amiri or '_ _ _ _ _ _'}", imza_stil),
        ],
        [
            Paragraph("(Kaşe / İmza)", imza_stil),
            Paragraph("(Kaşe / İmza)", imza_stil),
            Paragraph("(Kaşe / İmza)", imza_stil),
        ],
    ]
    tablo = Table(satirlar, colWidths=[5.7 * cm, 5.7 * cm, 5.6 * cm])
    tablo.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f4f4f4")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tablo


# ======================================================================
# ANA PDF ÜRETİCİ
# ======================================================================
def generate_pdf(project, ozet: dict, hakkedis_no: int, donem,
                 tum_donemler: list = None) -> io.BytesIO:
    """
    Emlak Konut formatında profesyonel hakediş PDF'i (2 sayfa).
    
    Args:
        project: Project nesnesi (SQLAlchemy)
        ozet: ozet_hesapla() çıktısı (dict)
        hakkedis_no: int - hakediş numarası
        donem: date - dönem tarihi
        tum_donemler: opsiyonel dönem listesi (ileride kullanılabilir)
    
    Returns:
        io.BytesIO: PDF içeriği (seek(0) yapılmış)
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title=f"Hakedis_{hakkedis_no}",
        author=project.yuklenici or "",
        fontName=FONT,
    )

    # ========== STİLLER ==========
    styles = getSampleStyleSheet()
    baslik_stil = ParagraphStyle(
        "Baslik", parent=styles["Title"],
        fontSize=14, spaceAfter=2, fontName=FONT_BOLD
    )
    normal = ParagraphStyle(
        'Normal', parent=styles['Normal'],
        fontName=FONT, fontSize=9
    )
    normal_kucuk = ParagraphStyle('NK', parent=normal, fontSize=8, leading=10)
    hucre = ParagraphStyle('Hucre', parent=normal, fontSize=8.5, leading=11)
    hucre_b = ParagraphStyle('HucreB', parent=hucre, fontName=FONT_BOLD)
    hucre_r = ParagraphStyle('HucreR', parent=hucre, alignment=2)
    hucre_c = ParagraphStyle('HucreC', parent=hucre, alignment=1)

    # ==================================================================
    # SAYFA 1: HAKEDİŞ RAPORU (KAPAK)
    # ==================================================================
    antet = Table(
        [[
            Paragraph(f"<b>{project.idare or 'İDARE'}</b>", hucre_b),
            Paragraph("<b>HAKEDİŞ RAPORU</b>", ParagraphStyle(
                'Antet', parent=hucre_b, alignment=1, fontSize=11)),
            Paragraph(
                f"<b>Hakediş No:</b> {hakkedis_no}<br/>"
                f"<b>Tarih:</b> {_tarih_tr(donem)}", hucre
            ),
        ]],
        colWidths=[6 * cm, 6 * cm, 6 * cm],
    )
    antet.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#1F4E79")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef2f7")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story = [antet, Spacer(1, 8)]

    story.append(Paragraph(
        f"<b>{(project.name or '-').upper()}</b>",
        ParagraphStyle('ProjeBaslik', parent=baslik_stil, alignment=1, fontSize=12),
    ))
    story.append(Spacer(1, 10))

    # Taraflar
    taraflar = Table(
        [
            [Paragraph("<b>İş Sahibi</b>", hucre_b), Paragraph(project.idare or "-", hucre)],
            [Paragraph("<b>Yüklenici</b>", hucre_b), Paragraph(project.yuklenici or "-", hucre)],
            [Paragraph("<b>Müşavir</b>", hucre_b), Paragraph(project.musavir or "-", hucre)],
        ],
        colWidths=[4 * cm, 14 * cm],
    )
    taraflar.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#999999")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f4f4")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(taraflar)
    story.append(Spacer(1, 10))

    # Sözleşme bilgileri
    soz_data = [
        [
            Paragraph("<b>Sözleşme Bedeli (TL)</b>", hucre_b),
            Paragraph(_tl(project.contract_amount), hucre_r),
            Paragraph("<b>İhale Tarihi</b>", hucre_b),
            Paragraph(_tarih_tr(project.ihale_tarihi), hucre_c),
        ],
        [
            Paragraph("<b>İşin Süresi (Gün)</b>", hucre_b),
            Paragraph(str(project.is_suresi_gun or "-"), hucre_c),
            Paragraph("<b>Yer Teslim Tarihi</b>", hucre_b),
            Paragraph(_tarih_tr(project.yer_teslim), hucre_c),
        ],
    ]
    soz_tablo = Table(soz_data, colWidths=[4.5 * cm, 4.5 * cm, 4.5 * cm, 4.5 * cm])
    soz_tablo.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#999999")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f4f4")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f4f4f4")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(soz_tablo)
    story.append(Spacer(1, 12))

    # Fiziki Gerçekleşme
    sozlesme_bedeli = float(D(project.contract_amount)) or 1.0
    ilerleme_orani = float(D(ozet["work_done"])) / sozlesme_bedeli
    story.append(Paragraph("<b>Fiziki Gerçekleşme</b>", ParagraphStyle(
        'BolumBaslik', parent=hucre_b, fontSize=10, spaceBefore=6, spaceAfter=4,
        textColor=colors.HexColor("#1F4E79")
    )))
    ilerleme_tablo = Table(
        [[
            Paragraph("<b>Kümülatif İlerleme Oranı</b>", hucre_b),
            Paragraph(f"<b>% {ilerleme_orani*100:.2f}</b>", hucre_r),
            Paragraph("<b>Bu Hakediş İmalat Tutarı</b>", hucre_b),
            Paragraph(f"{_tl(ozet['work_done'])} TL", hucre_r),
        ]],
        colWidths=[5 * cm, 4 * cm, 5 * cm, 4 * cm],
    )
    ilerleme_tablo.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#999999")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f4f4")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f4f4f4")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(ilerleme_tablo)
    story.append(Spacer(1, 20))
    story.append(_imza_bloklari(project, normal_kucuk))

    # ==================================================================
    # SAYFA 2: HAKEDİŞ RAPORU ÖZETİ
    # ==================================================================
    story.append(PageBreak())

    antet2 = Table(
        [[
            Paragraph(f"<b>{(project.name or '-')[:80]}</b>", hucre_b),
            Paragraph("<b>HAKEDİŞ RAPORU ÖZETİ</b>", ParagraphStyle(
                'Antet2', parent=hucre_b, alignment=1, fontSize=11)),
            Paragraph(
                f"<b>Hakediş No:</b> {hakkedis_no}<br/>"
                f"<b>Tarih:</b> {_tarih_tr(donem)}<br/>"
                f"<b>Sayfa No:</b> 2", hucre
            ),
        ]],
        colWidths=[6 * cm, 6 * cm, 6 * cm],
    )
    antet2.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#1F4E79")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef2f7")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(antet2)
    story.append(Spacer(1, 10))

    # Özet satırları (Emlak Konut standardı: A-M-O harf kodları)
    rows = [
        ["", "AÇIKLAMA", "", "TUTAR (TL)"],
        ["A", "Toplam İmalat Tutarı", "", _tl(ozet["work_done"])],
        ["B", "Toplam Fiyat Farkı (FF)", "", _tl(ozet["price_diff"])],
        ["C", "Toplam Hakediş Tutarı (İmalat + FF)", "A + B", _tl(ozet["gross"])],
        ["F", f"KDV (%{_yuzde_str(project.kdv_orani)})",
         "E × " + _yuzde_str(project.kdv_orani) + "%", _tl(ozet["vat"])],
        ["G", "Bu Hakediş Toplam Tutarı (İmalat + FF + KDV)", "E + F",
         _tl(yuvarla(D(ozet["gross"]) + D(ozet["vat"])))],
        ["", "KESİNTİLER:", "", ""],
        ["H", f"Stopaj (%{_yuzde_str(project.stopaj_orani)})",
         "E × " + _yuzde_str(project.stopaj_orani) + "%",
         f"-{_tl(ozet['stamp_tax'])}"],
        ["I", f"KDV Tevkifatı (%{_yuzde_str(project.tevkifat_orani)})",
         "F × " + _yuzde_str(project.tevkifat_orani) + "%",
         f"-{_tl(ozet['vat_withholding'])}"],
        ["İ", f"Geçici Kabul Kesintisi (%{_yuzde_str(project.gecici_kabul_orani)})",
         "E × " + _yuzde_str(project.gecici_kabul_orani) + "%",
         f"-{_tl(ozet['provisional_acceptance'])}"],
        ["J", f"Ek Kesin Teminat (%{_yuzde_str(project.ek_teminat_orani)})",
         "E × " + _yuzde_str(project.ek_teminat_orani) + "%",
         f"-{_tl(ozet['extra_collateral'])}"],
        ["K", "Cezalar", "", f"-{_tl(ozet['penalty'])}"],
        ["L", f"Avans Kesintisi (%{_yuzde_str(project.avans_kesinti_orani)})",
         "E × " + _yuzde_str(project.avans_kesinti_orani) + "%",
         f"-{_tl(ozet['advance_deduction'])}"],
        ["M", "KESİNTİLER TOPLAMI", "H+I+İ+J+K+L", _tl(ozet["total_deductions"])],
        ["O", "BU HAKEDİŞLE YÜKLENİCİYE ÖDENECEK TUTAR",
         "(G - M) + N", _tl(ozet["net_payable"])],
    ]

    # Satırları Paragraph nesnelerine dönüştür
    satirlar_p = []
    for i, row in enumerate(rows):
        if i == 0:
            satirlar_p.append([
                Paragraph("", hucre_c),
                Paragraph(f"<b>{row[1]}</b>", hucre_b),
                Paragraph(f"<b>{row[2]}</b>", hucre_c),
                Paragraph(f"<b>{row[3]}</b>", hucre_r),
            ])
        elif row[1] == "KESİNTİLER:":
            satirlar_p.append([
                Paragraph("", hucre_c),
                Paragraph(f"<b>{row[1]}</b>", ParagraphStyle(
                    'SubBas', parent=hucre_b,
                    textColor=colors.HexColor("#1F4E79"))),
                Paragraph("", hucre_c),
                Paragraph("", hucre_r),
            ])
        elif row[0] in ("M", "O"):
            satirlar_p.append([
                Paragraph(f"<b>{row[0]}</b>", hucre_c),
                Paragraph(f"<b>{row[1]}</b>", hucre_b),
                Paragraph(f"<b>{row[2]}</b>", hucre_c),
                Paragraph(f"<b>{row[3]}</b>", ParagraphStyle(
                    'Net', parent=hucre_r,
                    fontName=FONT_BOLD, fontSize=10)),
            ])
        else:
            satirlar_p.append([
                Paragraph(row[0], hucre_c),
                Paragraph(row[1], hucre),
                Paragraph(row[2], hucre_c),
                Paragraph(row[3], hucre_r),
            ])

    ozet_tablo = Table(
        satirlar_p,
        colWidths=[1.2 * cm, 8.3 * cm, 3 * cm, 5.5 * cm]
    )
    ozet_tablo.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 6), (-1, 6), colors.HexColor("#eef2f7")),
        ("BACKGROUND", (0, 13), (-1, 13), colors.HexColor("#eef2f7")),
        ("BACKGROUND", (0, 14), (-1, 14), colors.HexColor("#fff3cd")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(ozet_tablo)
    story.append(Spacer(1, 10))

    # Yazıyla
    yaziyla = sayi_yaziyla(D(ozet["net_payable"]))
    story.append(Paragraph(f"<b>Yazıyla:</b> {yaziyla}", normal))
    story.append(Spacer(1, 20))
    story.append(_imza_bloklari(project, normal_kucuk))

    # Build
    doc.build(story)
    buffer.seek(0)
    return buffer