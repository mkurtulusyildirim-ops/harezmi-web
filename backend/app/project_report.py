"""Konsolide proje raporu, malzeme listesi (BOM) ve Excel/PPTX çıktıları.

Masaüstü Sekme 12 raporlama merkezinin web karşılığıdır. Hesap sonuçları
proje genelinde birleştirilir; her modülün ham JSON'u yerine mühendisin
kullanabileceği özet tablolar, BOM ve indirilebilir dosyalar üretilir.
"""

from __future__ import annotations

import io
import json
import math
from datetime import datetime
from typing import Any

from . import project_tools as PT


def _num(value: Any) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _text(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)[:300]
    return str(value if value is not None else "").strip()


def _first(data: Any, keys: tuple[str, ...]) -> Any:
    if not isinstance(data, dict):
        return None
    for key in keys:
        value = data.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _result_identity(result: dict[str, Any]) -> tuple[str, str, str, int]:
    result_data = result.get("result") or {}
    name = _first(result_data, ("secim", "model", "cihaz", "urun", "tip", "etiket", "tag", "ad"))
    if isinstance(name, dict):
        name = _first(name, ("ad", "model", "tip", "etiket", "kod", "name"))
    spec = []
    for key in ("kapasite_kw", "guc_kw", "q_kw", "debi_m3h", "hacim_m3", "cap_mm", "dn", "basinc_pa", "alan_m2", "boyut"):
        value = result_data.get(key)
        if value not in (None, "", 0):
            spec.append(f"{key}: {value}")
    qty = _num(_first(result_data, ("adet", "toplam_adet", "cihaz_adet", "radyator_sayisi"))) or 1
    return (str(name or "").strip(), "; ".join(spec)[:180], result.get("label", ""), int(qty))


def _add_bom(rows: list[dict[str, Any]], seen: dict[tuple[str, str, str], dict[str, Any]], category: str,
             product: str, spec: str = "", qty: int | float = 1) -> None:
    product = str(product or "").strip()
    if not product:
        return
    spec = str(spec or "").strip()[:220]
    key = (category, product.casefold(), spec.casefold())
    if key in seen:
        seen[key]["adet"] += qty
        return
    row = {"kategori": category, "urun": product, "ozellik": spec, "adet": qty}
    seen[key] = row
    rows.append(row)


def _scan_bom(result: dict[str, Any], rows: list[dict[str, Any]], seen: dict[tuple[str, str, str], dict[str, Any]]) -> None:
    module = result.get("module", "")
    data = result.get("result") or {}
    category = {
        "6": "Isıtma", "7": "Soğutma", "8": "Havuz", "9": "Sihhi Tesisat",
        "10": "Yangın", "11": "Buhar", "5": "Klima Santrali", "4": "Havalandırma",
    }.get(str(result.get("tab", "")), "Mekanik Tesisat")
    if module in ("isi-kaybi", "isi-kazanci", "kesif", "enerji"):
        return
    # Motorun kendi malzeme listesi varsa doğrudan kullan.
    for key in ("malzeme_listesi", "bom", "bom_listesi"):
        items = data.get(key) if isinstance(data, dict) else None
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    _add_bom(rows, seen, str(item.get("kategori") or category), str(item.get("urun") or item.get("ad") or ""),
                             str(item.get("ozellik") or item.get("spec") or ""), _num(item.get("adet")) or 1)
            return
    if module == "ahu-hucre":
        for cell in data.get("hucre_sonuclari", []) or []:
            if isinstance(cell, dict):
                _add_bom(rows, seen, "Klima Santrali", str(cell.get("tip") or "AHU hücresi"),
                         f"etiket: {cell.get('etiket', '')}; kayıp: {cell.get('basinc_kaybi_pa', '')} Pa", 1)
        for fan in data.get("fan_sonuclari", []) or []:
            if isinstance(fan, dict):
                _add_bom(rows, seen, "Klima Santrali", str(fan.get("secim") or fan.get("model") or "Fan"),
                         f"debi: {fan.get('debi_m3h', '')} m³/h; basınç: {fan.get('basinc_pa', '')} Pa", 1)
        return
    # Yaygın seçim/ürün alanlarını tara.
    candidates: list[Any] = []
    for key in ("secim", "secimler", "cihazlar", "urunler", "ekipmanlar", "pompalar", "fanlar", "radyatorler",
                "ic_uniteler", "dis_uniteler", "sistem", "sonuc", "ozet"):
        value = data.get(key) if isinstance(data, dict) else None
        if isinstance(value, (dict, list)):
            candidates.append(value)
    if not candidates:
        candidates = [data]
    for candidate in candidates:
        items = candidate if isinstance(candidate, list) else [candidate]
        for item in items:
            if not isinstance(item, dict):
                continue
            product = _first(item, ("model", "secim", "cihaz", "urun", "tip", "etiket", "tag", "ad", "name"))
            if isinstance(product, dict):
                product = _first(product, ("ad", "model", "tip", "etiket", "kod", "name"))
            spec = []
            for key in ("kapasite_kw", "guc_kw", "debi_m3h", "hacim_m3", "cap_mm", "dn", "basinc_pa", "alan_m2"):
                value = item.get(key)
                if value not in (None, "", 0):
                    spec.append(f"{key}: {value}")
            qty = _num(_first(item, ("adet", "toplam_adet", "cihaz_adet"))) or 1
            if product:
                _add_bom(rows, seen, category, _text(product), "; ".join(spec), qty)
    # Modül sonucunda tekil kapasite varsa özet satırı ekle.
    if not any(row["kategori"] == category for row in rows):
        product, spec, _label, qty = _result_identity(result)
        if product:
            _add_bom(rows, seen, category, product, spec, qty)


def build_bom(project: dict[str, Any], results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: dict[tuple[str, str, str], dict[str, Any]] = {}
    for result in results:
        try:
            _scan_bom(result, rows, seen)
        except Exception:
            continue
    # U kütüphanesi bileşenleri
    components = (project.get("data", {}).get("u_kutuphane", {}) or {}).get("bilesenler", {}) or {}
    for code, value in components.items():
        u_value = value.get("u_val", value.get("u", value.get("U"))) if isinstance(value, dict) else value
        _add_bom(rows, seen, "Yapı Bileşeni", str(code), f"U: {u_value} W/m²K", 1)
    room_count = len(project.get("data", {}).get("mahaller", []) or [])
    if room_count:
        _add_bom(rows, seen, "Proje Kapsamı", "Tanımlı mahal", f"{room_count} mahal", room_count)
    rows.sort(key=lambda row: (row["kategori"], row["urun"].casefold()))
    return rows


def project_overview(project: dict[str, Any], results: list[dict[str, Any]]) -> dict[str, Any]:
    summary = PT.room_summary(project, results)
    latest: dict[str, dict[str, Any]] = {}
    for result in results:
        latest.setdefault(result.get("module", ""), result)
    return {
        "proje": project.get("name"),
        "kunye": project.get("data", {}).get("kunye", {}) or {},
        "mahal_sayisi": len(project.get("data", {}).get("mahaller", []) or []),
        "hesap_sayisi": len(results),
        "modul_sayisi": len(latest),
        "isi_kaybi_w": summary["toplam_isi_kaybi_w"],
        "isi_kazanci_w": summary["toplam_isi_kazanci_w"],
        "ekb": project.get("data", {}).get("ekb_sonucu"),
        "bom": build_bom(project, results),
        "mahal_ozeti": summary,
        "tarih": datetime.now().isoformat(timespec="seconds"),
    }



def _style_sheet(ws, freeze: str = "A2") -> None:
    from openpyxl.styles import Alignment, Font, PatternFill
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1E40AF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = freeze


def build_xlsx(project: dict[str, Any], results: list[dict[str, Any]]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.utils import get_column_letter

    overview = project_overview(project, results)
    wb = Workbook()
    ws = wb.active
    ws.title = "Proje"
    ws.append(["Alan", "Değer"])
    _style_sheet(ws)
    kunye = overview["kunye"]
    rows = [
        ("Proje adı", overview["proje"]), ("Şehir", kunye.get("sehir")), ("İlçe", kunye.get("ilce")),
        ("Ada / parsel", kunye.get("ada_parsel")), ("Blok / etap", kunye.get("blok")),
        ("Bina tipi", kunye.get("bina_tipi")), ("Toplam alan m²", kunye.get("toplam_alan_m2")),
        ("Kat sayısı", kunye.get("kat_sayisi")), ("Bina yüksekliği m", kunye.get("bina_yuksekligi_m")),
        ("İşveren", kunye.get("isveren")), ("Proje müellifi", kunye.get("proje_muellifi")),
        ("Mahal sayısı", overview["mahal_sayisi"]), ("Hesap kaydı", overview["hesap_sayisi"]),
        ("Toplam ısı kaybı W", overview["isi_kaybi_w"]), ("Toplam ısı kazancı W", overview["isi_kazanci_w"]),
        ("Rapor tarihi", overview["tarih"]),
    ]
    for row in rows:
        ws.append(list(row))
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 60

    ozet = wb.create_sheet("Ozet")
    ozet.append(["Modül", "Etiket", "Tarih", "Özet değerler"])
    _style_sheet(ozet)
    for result in results:
        data = result.get("result") or {}
        metrics = {key: value for key, value in data.items() if isinstance(value, (int, float, str, bool)) and key not in ("hesap_adimlari",)} if isinstance(data, dict) else {}
        ozet.append([result.get("module"), result.get("label"), result.get("created"), json.dumps(metrics, ensure_ascii=False)[:1500]])
    for index, width in enumerate([28, 38, 24, 100], 1):
        ozet.column_dimensions[get_column_letter(index)].width = width

    mahal = wb.create_sheet("Mahaller")
    mahal.append(["Mahal", "Alan m²", "Yükseklik m", "Kat", "Kişi", "Isı kaybı W", "Isı kazancı W", "Durum"])
    _style_sheet(mahal)
    for row in overview["mahal_ozeti"]["mahaller"]:
        mahal.append([row["ad"], row["alan_m2"], next((r.get("yukseklik_m") for r in project.get("data", {}).get("mahaller", []) if r.get("ad") == row["ad"]), ""),
                      row["kat"], next((r.get("kisi_sayisi") for r in project.get("data", {}).get("mahaller", []) if r.get("ad") == row["ad"]), ""),
                      row["isi_kaybi_w"], row["isi_kazanci_w"], row["durum"]])

    sonuc = wb.create_sheet("Sonuclar")
    sonuc.append(["Modül", "Etiket", "Mahal", "Kayıt no", "Tarih", "Girdi", "Sonuç"])
    _style_sheet(sonuc)
    for result in results:
        sonuc.append([result.get("module"), result.get("label"), (result.get("input") or {}).get("mahal_adi", ""),
                      result.get("id"), result.get("created"),
                      json.dumps(result.get("input") or {}, ensure_ascii=False)[:3000],
                      json.dumps(result.get("result") or {}, ensure_ascii=False)[:3000]])

    bom = wb.create_sheet("BOM")
    bom.append(["Kategori", "Ürün / Malzeme", "Özellik", "Adet"])
    _style_sheet(bom)
    for row in overview["bom"]:
        bom.append([row["kategori"], row["urun"], row["ozellik"], row["adet"]])

    u = wb.create_sheet("U_Kutuphanesi")
    u.append(["Kod", "U (W/m²K)", "Bileşen tipi", "Katman sayısı", "Kaynak"])
    _style_sheet(u)
    for code, value in ((project.get("data", {}).get("u_kutuphane", {}) or {}).get("bilesenler", {}) or {}).items():
        if isinstance(value, dict):
            u.append([code, value.get("u_val", value.get("u", value.get("U"))), value.get("bilesen_tipi"), len(value.get("katmanlar", []) or []), value.get("kaynak", "U kütüphanesi")])
        else:
            u.append([code, value, "", 0, "U kütüphanesi"])

    ekb = wb.create_sheet("EKB")
    ekb.append(["Alan", "Değer"])
    _style_sheet(ekb)
    for key, value in ((overview.get("ekb") or {}).get("sonuc") or {}).items():
        if isinstance(value, (int, float, str)):
            ekb.append([key, value])
    for sheet in (mahal, sonuc, bom, u, ekb):
        for index, width in enumerate([28, 38, 38, 18, 18, 60, 60], 1):
            if index <= sheet.max_column:
                sheet.column_dimensions[get_column_letter(index)].width = width
    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()



def _pdf_font() -> str:
    from pathlib import Path
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for path in (Path("C:/Windows/Fonts/arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if path.exists():
            try:
                pdfmetrics.registerFont(TTFont("HarezmiUnicode", str(path)))
                return "HarezmiUnicode"
            except Exception:
                continue
    return "Helvetica"


def _table(data: list[list[Any]], widths: list[float] | None = None, font: str = "Helvetica", font_size: float = 8):
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle

    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def _esc(value: Any) -> str:
    from xml.sax.saxutils import escape

    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str) if isinstance(value, (dict, list)) else str(value)
    return escape(text[:2000])



def build_pdf(project: dict[str, Any], results: list[dict[str, Any]]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

    overview = project_overview(project, results)
    font = _pdf_font()
    stream = io.BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, rightMargin=1.5 * cm, leftMargin=1.5 * cm,
                            topMargin=1.4 * cm, bottomMargin=1.5 * cm,
                            title=f"{overview['proje']} · Konsolide Rapor", author="Harezmi MEP")
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["Normal"], fontName=font, fontSize=9, leading=13)
    small = ParagraphStyle("small", parent=body, fontSize=7.5, leading=10)
    heading = ParagraphStyle("heading", parent=styles["Heading2"], fontName=font, fontSize=13, leading=17,
                             textColor=colors.HexColor("#1e3a8a"), spaceBefore=10, spaceAfter=6)
    cover = ParagraphStyle("cover", parent=styles["Title"], fontName=font, fontSize=24, leading=30,
                           textColor=colors.HexColor("#0f172a"))
    elements: list[Any] = [
        Spacer(1, 3 * cm),
        Paragraph("MEKANİK · ELEKTRİK · TESİSAT", cover),
        Paragraph("KONSOLİDE PROJE RAPORU", heading),
        Spacer(1, 0.8 * cm),
        Paragraph(_esc(overview["proje"]), ParagraphStyle("name", parent=cover, fontSize=17, leading=22)),
        Spacer(1, 0.5 * cm),
    ]
    kunye = overview["kunye"]
    cover_rows = [
        ("Şehir / konum", " / ".join(str(kunye.get(k) or "") for k in ("sehir", "ilce", "mahalle") if kunye.get(k)) or "-"),
        ("Ada / parsel / blok", " / ".join(str(kunye.get(k) or "") for k in ("ada_parsel", "blok") if kunye.get(k)) or "-"),
        ("Bina tipi", kunye.get("bina_tipi") or "-"),
        ("Toplam alan", f"{kunye.get('toplam_alan_m2') or '-'} m²"),
        ("Mahal / hesap", f"{overview['mahal_sayisi']} mahal · {overview['hesap_sayisi']} hesap"),
        ("Rapor tarihi", overview["tarih"].replace("T", " ")),
    ]
    elements.append(_table([["Künye", "Değer"]] + [[_esc(a), _esc(b)] for a, b in cover_rows],
                           widths=[4.2 * cm, 12.5 * cm], font=font, font_size=9))
    elements.append(Spacer(1, 0.5 * cm))
    elements.append(Paragraph("Bu rapor web çalışma alanındaki kayıtlı hesap girdi ve sonuçlarından otomatik üretilmiştir. "
                              "Standart uygunluk değerlendirmesi ayrıca yetkili mühendis tarafından doğrulanmalıdır.", small))
    elements.append(PageBreak())

    elements.append(Paragraph("1. Proje Özeti", heading))
    kpi_rows = [
        ["Gösterge", "Değer"],
        ["Toplam ısı kaybı", f"{overview['isi_kaybi_w']:,.1f} W"],
        ["Toplam ısı kazancı", f"{overview['isi_kazanci_w']:,.1f} W"],
        ["Hesap kaydı", str(overview["hesap_sayisi"])],
        ["BOM kalem sayısı", str(len(overview["bom"]))],
    ]
    if overview.get("ekb"):
        ekb_result = (overview["ekb"] or {}).get("sonuc") or {}
        kpi_rows.extend([["EKB sınıfı", str(ekb_result.get("ekb_sinifi", "-"))],
                         ["Özgül tüketim", f"{ekb_result.get('ozgul_tuketim', '-')} kWh/m²·yıl"]])
    elements.append(_table(kpi_rows, widths=[7 * cm, 9.7 * cm], font=font, font_size=9))
    elements.append(Spacer(1, 0.4 * cm))

    elements.append(Paragraph("2. Mahal Yükleri", heading))
    rooms = overview["mahal_ozeti"]["mahaller"]
    if rooms:
        room_rows = [["Mahal", "Alan m²", "Kat", "Isı kaybı W", "Isı kazancı W", "Durum"]]
        for row in rooms[:150]:
            room_rows.append([_esc(row["ad"]), row.get("alan_m2", ""), _esc(row.get("kat", "")),
                              f"{float(row.get('isi_kaybi_w') or 0):,.1f}", f"{float(row.get('isi_kazanci_w') or 0):,.1f}", row.get("durum", "")])
        elements.append(_table(room_rows, widths=[4.3 * cm, 2.1 * cm, 2.2 * cm, 3.0 * cm, 3.0 * cm, 2.1 * cm], font=font, font_size=7.5))
        if len(rooms) > 150:
            elements.append(Paragraph(f"İlk 150 mahal gösterildi; toplam {len(rooms)} mahal.", small))
    else:
        elements.append(Paragraph("Projede tanımlı mahal yok.", body))
    elements.append(Spacer(1, 0.4 * cm))



    elements.append(Paragraph("3. Malzeme Listesi (BOM)", heading))
    bom_rows = [["Kategori", "Ürün / malzeme", "Özellik", "Adet"]]
    for row in overview["bom"][:250]:
        bom_rows.append([_esc(row["kategori"]), _esc(row["urun"]), _esc(row["ozellik"]), _esc(row["adet"])])
    if len(bom_rows) > 1:
        elements.append(_table(bom_rows, widths=[3.1 * cm, 5.4 * cm, 6.7 * cm, 1.5 * cm], font=font, font_size=7.5))
        if len(overview["bom"]) > 250:
            elements.append(Paragraph(f"İlk 250 kalem gösterildi; toplam {len(overview['bom'])} kalem.", small))
    else:
        elements.append(Paragraph("BOM için yeterli hesap/ürün verisi yok.", body))
    elements.append(PageBreak())

    elements.append(Paragraph("4. Hesap Modülü Özetleri", heading))
    seen_modules: set[str] = set()
    for result in results:
        module = result.get("module", "")
        if module in seen_modules or module in ("kesif", "hakedis"):
            continue
        seen_modules.add(module)
        data = result.get("result") or {}
        elements.append(Paragraph(f"{result.get('label', module)}" + (f" · {result.get('input', {}).get('mahal_adi', '')}" if isinstance(result.get("input"), dict) and result.get("input", {}).get("mahal_adi") else ""), heading))
        metrics = []
        if isinstance(data, dict):
            for key, value in data.items():
                if len(metrics) >= 24:
                    break
                if isinstance(value, (int, float, bool)) and not isinstance(value, bool):
                    metrics.append([_esc(key), _esc(round(value, 4) if isinstance(value, float) else value)])
                elif isinstance(value, str) and len(value) < 300 and key in ("secim", "model", "tip", "durum", "yontem", "ozet", "sonuc"):
                    metrics.append([_esc(key), _esc(value)])
        if not metrics:
            metrics = [["Sonuç", _esc(data)]]
        elements.append(_table([["Alan", "Değer"]] + metrics, widths=[5.5 * cm, 11.2 * cm], font=font, font_size=7.5))
        elements.append(Spacer(1, 0.25 * cm))
    if not seen_modules:
        elements.append(Paragraph("Kayıtlı hesap yok.", body))

    # Grafikler: yalnızca ilk 8 kayıt için, hata durumunda rapor devam eder.
    try:
        from . import visuals as V
        from reportlab.platypus import Image
        chart_count = 0
        for result in results:
            if chart_count >= 8:
                break
            desc = V.describe(result["module"], result["input"], result["result"])
            if not desc.get("charts"):
                continue
            chart = desc["charts"][0]
            elements.append(Paragraph("Grafik · " + _esc(chart.get("title", result.get("label", ""))), heading))
            elements.append(Image(io.BytesIO(V.render_chart(chart)), width=440, height=240, kind="proportional"))
            elements.append(Spacer(1, 0.25 * cm))
            chart_count += 1
    except Exception:
        pass

    # Hakediş özeti varsa ekle.
    try:
        from . import hakedis_workflow as HW
        hk = HW.realization(project, results=results)
        if hk.get("kalemler"):
            elements.append(PageBreak())
            elements.append(Paragraph("5. Hakediş / Keşif Özeti", heading))
            elements.append(_table([
                ["Gösterge", "Değer"],
                ["Sözleşme bedeli", f"{hk.get('sozlesme_bedeli_tl', 0):,.2f} TL"],
                ["Kümülatif imalat", f"{hk.get('kumulatif_is_tutari_tl', 0):,.2f} TL"],
                ["Fiziki ilerleme", f"%{hk.get('fiziki_ilerleme_yuzde', 0):.2f}"],
                ["Kalan iş", f"{hk.get('kalan_is_tutari_tl', 0):,.2f} TL"],
            ], widths=[7 * cm, 9.7 * cm], font=font, font_size=9))
            rows = [["Poz", "Açıklama", "Miktar", "Kümülatif", "Gerçekleşme %"]]
            for item in hk["kalemler"][:100]:
                rows.append([_esc(item.get("poz", "")), _esc(item.get("aciklama", "")), item.get("miktar", 0),
                             item.get("kumulatif_miktar", 0), round(float(item.get("gerceklesme_yuzde", 0) or 0), 2)])
            elements.append(Spacer(1, 0.2 * cm))
            elements.append(_table(rows, widths=[2.2 * cm, 7.2 * cm, 2.4 * cm, 2.6 * cm, 2.3 * cm], font=font, font_size=7.5))
    except Exception:
        pass

    def footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont(font, 7)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawString(1.5 * cm, 0.8 * cm, "Harezmi MEP · Konsolide Proje Raporu")
        canvas.drawRightString(A4[0] - 1.5 * cm, 0.8 * cm, f"Sayfa {doc_obj.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()



def build_pptx(project: dict[str, Any], results: list[dict[str, Any]]) -> bytes:
    """Proje sunumu üretir; python-pptx kurulu değilse açık hata verir."""
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except ImportError as exc:
        raise RuntimeError("PowerPoint sunumu için python-pptx paketini yükleyin (pip install python-pptx).") from exc

    overview = project_overview(project, results)
    prs = Presentation()
    # Kapak
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "MEKANİK TESİSAT PROJE ÖZETİ"
    slide.placeholders[1].text = f"{overview['proje']}\n{overview['kunye'].get('sehir', '')} · {overview['tarih'][:10]}"
    # KPI
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Proje Göstergeleri"
    text = (
        f"Mahal sayısı: {overview['mahal_sayisi']}\n"
        f"Hesap kaydı: {overview['hesap_sayisi']}\n"
        f"Toplam ısı kaybı: {overview['isi_kaybi_w']:,.1f} W\n"
        f"Toplam ısı kazancı: {overview['isi_kazanci_w']:,.1f} W\n"
        f"BOM kalemi: {len(overview['bom'])}\n"
    )
    if overview.get("ekb"):
        ekb_result = (overview["ekb"] or {}).get("sonuc") or {}
        text += f"EKB sınıfı: {ekb_result.get('ekb_sinifi', '-')}\nÖzgül tüketim: {ekb_result.get('ozgul_tuketim', '-')} kWh/m²·yıl"
    slide.placeholders[1].text = text
    # Mahal tablosu
    rooms = overview["mahal_ozeti"]["mahaller"]
    if rooms:
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = "Mahal Yükleri"
        rows = min(len(rooms), 12) + 1
        table = slide.shapes.add_table(rows, 4, Inches(0.5), Inches(1.4), Inches(9), Inches(0.4 * rows)).table
        for col, header in enumerate(["Mahal", "Alan m²", "Isı kaybı W", "Isı kazancı W"]):
            table.cell(0, col).text = header
        for index, room in enumerate(rooms[:12], 1):
            table.cell(index, 0).text = str(room["ad"])
            table.cell(index, 1).text = str(room.get("alan_m2", ""))
            table.cell(index, 2).text = f"{float(room.get('isi_kaybi_w') or 0):,.0f}"
            table.cell(index, 3).text = f"{float(room.get('isi_kazanci_w') or 0):,.0f}"
    # BOM
    if overview["bom"]:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Malzeme Listesi (ilk 12)"
        lines = [f"• {row['urun']} · {row['adet']} adet · {row['kategori']}" for row in overview["bom"][:12]]
        slide.placeholders[1].text = "\n".join(lines)
    # Modül özetleri
    latest: dict[str, dict[str, Any]] = {}
    for result in results:
        latest.setdefault(result.get("module", ""), result)
    for module, result in list(latest.items())[:8]:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = str(result.get("label") or module)[:70]
        data = result.get("result") or {}
        metrics = []
        if isinstance(data, dict):
            for key, value in data.items():
                if len(metrics) >= 10:
                    break
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    metrics.append(f"{key}: {value}")
                elif isinstance(value, str) and len(value) < 200:
                    metrics.append(f"{key}: {value}")
        slide.placeholders[1].text = "\n".join(metrics) or "Sonuç kaydı özetlenemedi."
    stream = io.BytesIO()
    prs.save(stream)
    return stream.getvalue()

