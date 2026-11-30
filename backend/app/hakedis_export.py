"""Hakediş sonucunu biçimli Excel çalışma kitabına aktarır."""
from __future__ import annotations

import io
from typing import Any


def build_xlsx(project: dict[str, Any], result: dict[str, Any]) -> bytes:
    """Kayıtlı keşif/hakediş sonucundan .xlsx içeriği üretir."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError as exc:
        raise RuntimeError("Excel için openpyxl paketini yükleyin.") from exc

    data = result.get("result") or {}
    girdi = result.get("input") or {}
    kunye = project.get("data", {}).get("kunye", {}) or {}
    if not isinstance(data.get("kalemler"), list):
        raise ValueError("Excel için keşif kalemi bulunamadı; önce hesabı çalıştırın.")

    wb = Workbook()
    ws = wb.active
    ws.title = "Hakedis"
    mavi = "1E40AF"
    lacivert = "334155"
    acik = "F1F5F9"
    yesil = "DCFCE7"
    kenar = Border(*(Side(style="thin", color="CBD5E1"),) * 4)
    orta = Alignment(horizontal="center", vertical="center")
    sag = Alignment(horizontal="right", vertical="center")

    def baslik(satir, metin, genislik=12):
        ws.merge_cells(start_row=satir, start_column=1, end_row=satir, end_column=genislik)
        cell = ws.cell(row=satir, column=1, value=metin)
        cell.font = Font(bold=True, size=14, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=mavi)
        cell.alignment = orta

    baslik(1, f"HAKEDİŞ TABLOSU — {project.get('name') or 'Proje'}")
    ws["A2"] = f"İş Sahibi: {kunye.get('isveren') or '-'}"
    ws["A3"] = f"Yüklenici: {kunye.get('yuklenici') or kunye.get('proje_muellifi') or '-'}"
    ws["A4"] = f"Hakediş No: {data.get('hakedis_no', 1)}    Dönem: {data.get('donem_tarihi') or '-'}"

    headers = ["Poz", "Açıklama", "Birim", "Sözleşme Miktarı", "Birim Fiyat (TL)", "Keşif (TL)",
               "Önceki Miktar", "Bu Dönem", "Kümülatif", "Kalan", "Gerçekleşme %", "Durum"]
    row_no = 6
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row_no, column=col, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=lacivert)
        cell.alignment = orta
        cell.border = kenar

    for item in data["kalemler"]:
        row_no += 1
        values = [
            item.get("poz"), item.get("aciklama"), item.get("birim"), item.get("miktar"),
            item.get("birim_fiyat_tl"), item.get("kesif_tl"), item.get("onceki_miktar"),
            item.get("bu_donem_miktar"), item.get("kumulatif_miktar"), item.get("kalan_miktar"),
            item.get("gerceklesme_yuzde"), item.get("durum"),
        ]
        for col, value in enumerate(values, 1):
            cell = ws.cell(row=row_no, column=col, value=value)
            cell.border = kenar
            if col in (4, 7, 8, 9, 10):
                cell.number_format = "#,##0.000"
            elif col in (5, 6):
                cell.number_format = "#,##0.00"
                cell.alignment = sag
            elif col == 11:
                cell.number_format = "0.00"
                cell.alignment = sag
            if row_no % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=acik)

    row_no += 2
    summary = [
        ("Sözleşme Bedeli", data.get("sozlesme_bedeli_tl")),
        ("Önceki Dönem İmalatı", data.get("onceki_is_tutari_tl")),
        ("Kümülatif İmalat", data.get("kumulatif_is_tutari_tl")),
        ("Bu Dönem İmalatı", data.get("bu_donem_is_tutari_tl")),
        ("Fiyat Farkı", data.get("fiyat_farki_tl")),
        ("Brüt Tutar", data.get("brut_tl")),
        ("KDV", data.get("kdv_tl")),
        ("KDV Tevkifatı", data.get("tevkifat_tl")),
        ("Stopaj", data.get("stopaj_tl")),
        ("Teminat", data.get("teminat_tl")),
        ("Avans Kesintisi", data.get("avans_kesintisi_tl")),
        ("Ceza", data.get("ceza_tl")),
        ("Toplam Kesinti", data.get("toplam_kesinti_tl")),
        ("Net Ödenecek", data.get("net_odenecek_tl")),
    ]
    for label, value in summary:
        ws.cell(row=row_no, column=5, value=label).font = Font(bold=True)
        ws.cell(row=row_no, column=5).alignment = sag
        cell = ws.cell(row=row_no, column=6, value=value)
        cell.number_format = "#,##0.00"
        cell.alignment = sag
        cell.border = kenar
        if label == "Net Ödenecek":
            ws.cell(row=row_no, column=5).fill = PatternFill("solid", fgColor=yesil)
            cell.fill = PatternFill("solid", fgColor=yesil)
            cell.font = Font(bold=True)
        row_no += 1

    if data.get("net_odenecek_yaziyla"):
        ws.cell(row=row_no + 1, column=1, value=f"Yalnız: {data['net_odenecek_yaziyla']}")

    for col, width in enumerate([10, 48, 9, 16, 16, 14, 14, 12, 14, 12, 14, 14], 1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A7"

    endeksler = girdi.get("endeksler") or []
    if endeksler:
        es = wb.create_sheet("Endeksler")
        es.append(["Bileşen", "Baz Endeks", "Güncel Endeks", "Planlanan Endeks", "Katsayı"])
        for cell in es[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor=lacivert)
        for e in endeksler:
            es.append([e.get("ad"), e.get("baz"), e.get("guncel"), e.get("planlanan"), e.get("katsayi")])
        for col, width in enumerate([22, 14, 14, 16, 12], 1):
            es.column_dimensions[get_column_letter(col)].width = width

    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()
