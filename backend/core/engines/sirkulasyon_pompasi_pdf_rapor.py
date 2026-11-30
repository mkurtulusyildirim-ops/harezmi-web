# core/engines/sirkulasyon_pompasi_pdf_rapor.py
"""
Sirkülasyon Pompası Hesap Raporu için PDF üretici motoru.
ReportLab kütüphanesini kullanır.
"""

import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, 
    PageBreak, Image
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Türkçe karakter desteği için font kaydı (ReportLab'in varsayılan fontları
# Türkçe karakterleri desteklemez. Projenizde bir .ttf dosyası yoksa
# DejaVuSans gibi bir fontu sisteme kurmanız gerekebilir.)
# Bu örnekte, sistemde yaygın bulunan bir fontu kullanmayı deniyoruz.
try:
    # Windows için yaygın font yolları
    font_paths = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # Linux
        "/System/Library/Fonts/Supplemental/Arial.ttf",      # macOS
    ]
    font_found = False
    for fp in font_paths:
        if os.path.exists(fp):
            pdfmetrics.registerFont(TTFont('RaporFont', fp))
            font_found = True
            break
    
    if not font_found:
        print("UYARI: Türkçe karakter destekli font bulunamadı. Varsayılan font kullanılacak.")
        pdfmetrics.registerFont(TTFont('RaporFont', 'Helvetica')) # Fallback
except Exception as e:
    print(f"Font kayıt hatası: {e}")
    pdfmetrics.registerFont(TTFont('RaporFont', 'Helvetica'))


class SirkulasyonPompasiPdfRapor:
    """Sirkülasyon pompası hesap sonuçlarını PDF olarak raporlar."""

    def __init__(self, proje_adi="Isıtma Projesi", hazirlayan="Harezmi Jarvis"):
        self.proje_adi = proje_adi
        self.hazirlayan = hazirlayan
        self.styles = getSampleStyleSheet()
        self._stil_ayarla()

    def _stil_ayarla(self):
        """Özel paragraf stillerini tanımlar."""
        self.styles.add(ParagraphStyle(
            name='RaporBaslik',
            parent=self.styles['Heading1'],
            fontName='RaporFont',
            fontSize=16,
            textColor=colors.HexColor("#1e3a8a"),
            spaceAfter=10,
            alignment=1  # Ortala
        ))
        self.styles.add(ParagraphStyle(
            name='RaporAltBaslik',
            parent=self.styles['Heading2'],
            fontName='RaporFont',
            fontSize=12,
            textColor=colors.HexColor("#0f766e"),
            spaceBefore=12,
            spaceAfter=6
        ))
        self.styles.add(ParagraphStyle(
            name='NormalMetin',
            parent=self.styles['Normal'],
            fontName='RaporFont',
            fontSize=9,
            leading=12
        ))
        self.styles.add(ParagraphStyle(
            name='KucukMetin',
            parent=self.styles['Normal'],
            fontName='RaporFont',
            fontSize=8,
            textColor=colors.grey
        ))

    def _tablo_olustur(self, data, col_widths=None, style_komutlari=None):
        """Genel amaçlı tablo oluşturucu."""
        if col_widths is None:
            col_widths = [A4[0] - 40*mm] * len(data[0]) if data else []
        
        tablo = Table(data, colWidths=col_widths)
        
        varsayilan_stil = [
            ('FONTNAME', (0, 0), (-1, -1), 'RaporFont'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]
        
        if style_komutlari:
            varsayilan_stil.extend(style_komutlari)
        
        tablo.setStyle(TableStyle(varsayilan_stil))
        return tablo

    def rapor_olustur(self, pompa_verileri: list, dosya_yolu: str):
        """
        Pompa verilerini PDF raporu olarak kaydeder.
        
        Args:
            pompa_verileri: Her biri şu anahtarları içeren sözlük listesi:
                - etiket, tip, q_kw, dt, debi, basinc, motor_kw
            dosya_yolu: PDF dosyasının kaydedileceği tam yol.
        """
        doc = SimpleDocTemplate(
            dosya_yolu,
            pagesize=A4,
            rightMargin=20*mm,
            leftMargin=20*mm,
            topMargin=20*mm,
            bottomMargin=20*mm,
            title=f"{self.proje_adi} - Sirkülasyon Pompası Raporu",
            author=self.hazirlayan
        )
        
        hikaye = []
        
        # --- Başlık ---
        hikaye.append(Paragraph(f"{self.proje_adi}", self.styles['RaporBaslik']))
        hikaye.append(Paragraph("Sirkülasyon Pompası Hesap Raporu", self.styles['RaporAltBaslik']))
        hikaye.append(Spacer(1, 5*mm))
        
        # --- Meta Bilgiler ---
        meta_data = [
            ["Hazırlayan:", self.hazirlayan, "Tarih:", datetime.now().strftime("%d.%m.%Y %H:%M")],
        ]
        meta_tablo = Table(meta_data, colWidths=[25*mm, 60*mm, 20*mm, 60*mm])
        meta_tablo.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'RaporFont'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
            ('TEXTCOLOR', (2, 0), (2, -1), colors.grey),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ]))
        hikaye.append(meta_tablo)
        hikaye.append(Spacer(1, 8*mm))
        
        # --- Özet Tablo (Tüm Pompalar) ---
        hikaye.append(Paragraph("Pompa Dağıtım Çizelgesi", self.styles['RaporAltBaslik']))
        
        if not pompa_verileri:
            hikaye.append(Paragraph("Kayıtlı pompa bulunamadı.", self.styles['NormalMetin']))
        else:
            ozet_data = [["#", "Pompa Tanımı", "Sistem Tipi", "Kapasite (kW)", "ΔT (K)", "Debi (m³/h)", "Basınç (mSS)", "Motor (kW)"]]
            for i, p in enumerate(pompa_verileri, 1):
                ozet_data.append([
                    str(i),
                    p.get("etiket", "-"),
                    p.get("tip", "-"),
                    f"{p.get('q_kw', 0):.1f}",
                    f"{p.get('dt', 0):.0f}",
                    f"{p.get('debi', 0):.3f}",
                    f"{p.get('basinc', 0):.2f}",
                    f"{p.get('motor_kw', 0):.3f}",
                ])
            
            ozet_tablo = self._tablo_olustur(
                ozet_data,
                col_widths=[8*mm, 40*mm, 35*mm, 20*mm, 15*mm, 20*mm, 20*mm, 20*mm]
            )
            hikaye.append(ozet_tablo)
        
        hikaye.append(Spacer(1, 8*mm))
        
        # --- Her Pompa İçin Detay Sayfası (isteğe bağlı, çok pompa varsa) ---
        for i, p in enumerate(pompa_verileri, 1):
            hikaye.append(PageBreak())
            hikaye.append(Paragraph(f"{i}. {p.get('etiket', 'Pompa')}", self.styles['RaporAltBaslik']))
            
            detay_data = [
                ["Parametre", "Değer", "Birim"],
                ["Sistem Tipi", p.get("tip", "-"), "-"],
                ["Kapasite", f"{p.get('q_kw', 0):.2f}", "kW"],
                ["Sıcaklık Farkı (ΔT)", f"{p.get('dt', 0):.1f}", "K"],
                ["Hacimsel Debi", f"{p.get('debi', 0):.3f}", "m³/h"],
                ["Toplam Basınç", f"{p.get('basinc', 0):.2f}", "mSS"],
                ["Motor Gücü", f"{p.get('motor_kw', 0):.3f}", "kW"],
            ]
            
            detay_tablo = self._tablo_olustur(
                detay_data,
                col_widths=[60*mm, 60*mm, 40*mm],
                style_komutlari=[('ALIGN', (1, 1), (1, -1), 'RIGHT')]
            )
            hikaye.append(detay_tablo)
            hikaye.append(Spacer(1, 5*mm))
            
            # Notlar
            notlar = """
            <b>Not:</b> Pompa seçimi yapılırken, hesaplanan debi ve basınç değerlerinin 
            pompa eğrisi üzerindeki işletme noktasına karşılık geldiğinden emin olunmalıdır. 
            Emniyet marjları ve verim değerleri proje şartnamesine göre kontrol edilmelidir.
            """
            hikaye.append(Paragraph(notlar, self.styles['KucukMetin']))
        
        # --- Altbilgi ---
        def _altbilgi(canvas, doc):
            canvas.saveState()
            canvas.setFont('RaporFont', 7)
            canvas.setFillColor(colors.grey)
            canvas.drawString(20*mm, 10*mm, f"{self.proje_adi} - Sirkülasyon Pompası Raporu")
            canvas.drawRightString(A4[0] - 20*mm, 10*mm, f"Sayfa {doc.page}")
            canvas.restoreState()
        
        doc.build(hikaye, onFirstPage=_altbilgi, onLaterPages=_altbilgi)
        return dosya_yolu