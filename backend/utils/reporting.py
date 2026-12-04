import os, io, tempfile
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
import plotly.io as pio

def create_pptx(df_proje, fig_psikro, hesap_detaylari):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slayt 1: Başlık
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(11), Inches(2))
    tf = txBox.text_frame
    p = tf.add_paragraph()
    p.text = "HAREZMİ MEP Klima Santrali Hesap Raporu"
    p.font.size = Pt(32); p.font.bold = True; p.alignment = PP_ALIGN.CENTER
    p = tf.add_paragraph()
    p.text = f"Tarih: {pd.Timestamp.now().strftime('%d.%m.%Y %H:%M')}"
    p.font.size = Pt(16); p.alignment = PP_ALIGN.CENTER

    # Slayt 2: Kapasite Matrisi
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12), Inches(0.6))
    title.text_frame.text = "Proje Kapasite Matrisi"
    title.text_frame.paragraphs[0].font.size = Pt(20)
    if not df_proje.empty:
        rows, cols = df_proje.shape
        table_shape = slide.shapes.add_table(rows + 1, cols, Inches(0.5), Inches(1), Inches(12), Inches(5))
        table = table_shape.table
        # Başlık satırı
        for j, col_name in enumerate(df_proje.columns):
            cell = table.cell(0, j)
            cell.text = str(col_name)
            for pp in cell.text_frame.paragraphs:
                pp.font.size = Pt(9); pp.font.bold = True; pp.alignment = PP_ALIGN.CENTER
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        # Veri satırları
        for i, (_, row) in enumerate(df_proje.iterrows()):
            for j, val in enumerate(row):
                cell = table.cell(i+1, j)
                cell.text = str(val)
                for pp in cell.text_frame.paragraphs:
                    pp.font.size = Pt(8); pp.alignment = PP_ALIGN.CENTER
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    else:
        txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(10), Inches(2))
        txBox.text_frame.text = "Henüz kaydedilmiş proje bulunmamaktadır."

    # Slayt 3: Psikrometrik Diyagram
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12), Inches(0.6))
    title.text_frame.text = "Psikrometrik Diyagram"
    title.text_frame.paragraphs[0].font.size = Pt(20)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmpfile:
        tmp_path = tmpfile.name
    try:
        pio.write_image(fig_psikro, tmp_path, width=1200, height=600, scale=2)
        slide.shapes.add_picture(tmp_path, Inches(0.5), Inches(1), Inches(12), Inches(5.5))
    finally:
        try:
            os.unlink(tmp_path)
        except PermissionError:
            pass

    # Slayt 4: Hesaplama Detayları
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12), Inches(0.6))
    title.text_frame.text = "Hesaplama Detayları ve Formüller"
    title.text_frame.paragraphs[0].font.size = Pt(20)
    txBox = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(11), Inches(5.5))
    tf = txBox.text_frame
    tf.word_wrap = True
    for line in hesap_detaylari:
        p = tf.add_paragraph()
        p.text = line
        p.font.size = Pt(14)  # detaylar için 14 punto

    pptx_bytes = io.BytesIO()
    prs.save(pptx_bytes)
    pptx_bytes.seek(0)
    return pptx_bytes