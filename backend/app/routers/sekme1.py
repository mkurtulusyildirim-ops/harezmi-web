from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from pathlib import Path
import io, traceback, tempfile, os
from datetime import datetime

from core.hesap_motoru import UValueCalculator, CondensationAnalyzer
from data.references import u_referans

router = APIRouter(prefix="/api/sekme1", tags=["sekme1"])
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

from backend.app import storage

def proje_id(request):
    pid = request.headers.get("X-Project-ID", "default")
    storage.get_project(pid)
    return pid


class KatmanModel(BaseModel):
    kod: str
    d_cm: float
    lamda: float
    hafif_harc: Optional[bool] = False
    kuvars_kumu: Optional[bool] = False

class SaydamModel(BaseModel):
    kod: str
    u: float

class HesapRequest(BaseModel):
    proje_adi: str
    sehir: str
    bilesen_tipi: str
    kod: str
    ri: float = 0.130
    rd: float = 0.040
    psi: float = 0
    chi: float = 0
    bridge_len: float = 0
    bridge_cnt: int = 0
    kopru_zammi: float = 5
    ti: float = 20
    rhi: float = 50
    rhe: float = 80
    katmanlar: List[KatmanModel]
    saydamlar: List[SaydamModel]

@router.get("/", response_class=HTMLResponse)
async def get_sekme1(request: Request):
    return templates.TemplateResponse(request, "sekme1.html")

@router.get("/veriler")
async def get_veriler(request: Request):
    GLOBAL_KUTUPHANE = storage.library(proje_id(request))
    try:
        sehirler = u_referans.sehirleri_getir()
        bilesen_tipleri = u_referans.BILESEN_TIPLERI
        malzeme_kodlari = u_referans.malzeme_listesini_getir()
        malzemeler = []
        for kod in malzeme_kodlari:
            res = u_referans.malzeme_bilgisi_ara(kod)
            if res:
                malzemeler.append({"kod": kod, "ad": res[0], "lamda": res[1]})
        return {
            "status": "success",
            "sehirler": sehirler,
            "bilesen_tipleri": bilesen_tipleri,
            "malzemeler": malzemeler,
            "kutuphane": GLOBAL_KUTUPHANE
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

_TR_HARF_TABLOSU = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def _ts825_bilesen_anahtari(bilesen_tipi: str) -> str:
    """Bileşen tipini TS 825 limit tablosundaki anahtara (duvar/cati/taban) çevirir.

    Rapor motoru da aynı tabloyu (``u_referans.TS825_LIMITLER``) kullanır; burada
    yalnızca kullanıcı seçiminden tablo anahtarı türetilir. Eşleşme bulunamazsa
    en yaygın bileşen olan duvar limiti uygulanır.
    """
    ad = str(bilesen_tipi or "").translate(_TR_HARF_TABLOSU).upper()
    if "DUVAR" in ad:
        return "duvar"
    # "Isıtılmayan hacim üstü döşeme (bodrum tavanı)" gibi adlarda hem döşeme hem
    # tavan geçer; bileşenin kendisi döşeme olduğu için taban limiti önceliklidir.
    if "DOSEME" in ad or "TABAN" in ad:
        return "taban"
    if "CATI" in ad or "TAVAN" in ad:
        return "cati"
    return "duvar"


def thermal_result(req):
    from backend.app.mek_pilot import require_module
    require_module("u-hesabi")
    if not req.katmanlar:
        raise ValueError("En az bir katman ekleyin.")
    if not 0 <= req.rhi <= 100 or not 0 <= req.rhe <= 100:
        raise ValueError("Bağıl nem yüzde 0 ile 100 arasında olmalıdır.")
    layers=[]
    for kat in req.katmanlar:
        if kat.d_cm <= 0 or kat.lamda <= 0:
            raise ValueError("Katman kalınlığı ve ısı iletkenliği pozitif olmalıdır.")
        layers.append(dict(kod=kat.kod,ad=kat.kod,d_cm=kat.d_cm,lamda=kat.lamda,hafif_harç=kat.hafif_harc,kuvars_kumu=kat.kuvars_kumu))
    calc=UValueCalculator(u_referans)
    calc.set_surface_resistances(req.ri,req.rd)
    calc.set_thermal_bridges(req.psi,req.chi,req.bridge_len,req.bridge_cnt)
    u_val,R_top,updated,u_bridge=calc.calculate_u(layers)
    Te=u_referans.td_getir(req.sehir)
    if Te is None:raise ValueError("Seçilen şehrin dış tasarım sıcaklığı bulunamadı.")
    risk,glaser=CondensationAnalyzer.analyze(updated,req.ti,req.rhi/100,Te,req.rhe/100,req.ri,req.rd,u_referans)
    region=u_referans.bolge_getir(req.sehir)
    limit_tipi=_ts825_bilesen_anahtari(req.bilesen_tipi)
    limit=u_referans.ts825_limit_getir(region,limit_tipi)
    interior='İç Duvar' in req.bilesen_tipi or 'İÇ DUVAR' in req.bilesen_tipi
    steps=[]
    for i,k in enumerate(updated):
        lam=k['lamda']
        if k.get('hafif_harç'):lam=max(.001,lam-.06)
        if k.get('kuvars_kumu'):lam*=1.2
        steps.append(dict(adim=str(i+1)+'. katman · '+k['kod'],formul='R = (d_cm / 100) / λ_düzeltilmiş',yerine_koyma=f"({k['d_cm']} / 100) / {lam}",sonuc=k['r_kat'],birim='m²K/W'))
    steps.extend([dict(adim='Toplam direnç',formul='Rtop = Ri + ΣRkatman + Rd',sonuc=R_top,birim='m²K/W'),dict(adim='Isı köprüsü',formul='Uköprü = ψ × L + χ × N (masaüstü motoru: A=1 m²)',sonuc=u_bridge,birim='W/m²K'),dict(adim='Toplam U',formul='U = 1/Rtop + Uköprü',sonuc=u_val,birim='W/m²K'),dict(adim='Buhar difüzyonu',formul='Sd = Σ(μ × d)',sonuc=glaser.get('Sd_top',0),birim='m')])
    return dict(status='success',u_val=u_val,R_top=R_top,u_bridge=u_bridge,limit=limit,bolge=region,limit_tipi=limit_tipi,limit_uygulanir=not interior,ts825_uygun=True if interior else u_val<=limit,sinif='A' if u_val<=.4 else 'B' if u_val<=.55 else 'C' if u_val<=.7 else 'D' if u_val<=.9 else 'E',risk=risk,glaser=glaser,updated_layers=updated,hesap_adimlari=steps,dis_sicaklik_c=Te)

@router.post("/hesapla")
async def hesapla(req: HesapRequest):
    try:
        return thermal_result(req)
    except (ValueError,ZeroDivisionError) as e:
        return JSONResponse(status_code=422,content={"status":"error","message":str(e)})

@router.post("/kaydet")
async def kutuphaneye_kaydet(req: dict, request: Request):
    pid = proje_id(request)
    GLOBAL_KUTUPHANE = storage.library(pid)
    try:
        islem, kod, icerik = req.get("islem"), req.get("kod"), req.get("icerik")
        if islem == 'bilesen':
            GLOBAL_KUTUPHANE["bilesenler"][kod] = icerik
            verified = thermal_result(HesapRequest.model_validate(icerik))
            storage.save_result(pid, 'u-hesabi', 'U Değeri / Glaser · '+str(kod), icerik, verified,consume_quota=False)
        elif islem == 'saydam':
            for s in icerik.get("saydamlar", []):
                if s.get("kod"):
                    GLOBAL_KUTUPHANE["saydamlar"][s["kod"]] = s.get("u", 0)
        storage.save_library(pid, GLOBAL_KUTUPHANE)
        return {"status": "success", "kutuphane": GLOBAL_KUTUPHANE}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.post("/sil")
async def kutuphaneden_sil(req: dict, request: Request):
    pid = proje_id(request)
    GLOBAL_KUTUPHANE = storage.library(pid)
    try:
        islem, kod = req.get("islem"), req.get("kod")
        if islem == 'bilesen': GLOBAL_KUTUPHANE["bilesenler"].pop(kod, None)
        elif islem == 'saydam': GLOBAL_KUTUPHANE["saydamlar"].pop(kod, None)
        storage.save_library(pid, GLOBAL_KUTUPHANE)
        return {"status": "success", "kutuphane": GLOBAL_KUTUPHANE}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.post("/pdf")
async def pdf_rapor_olustur(req: Dict[str, Any], request: Request):
    if os.getenv('HAREZMI_MODE','local') == 'production':
        # Never trust browser-supplied U/Glaser outputs for a public report.
        from backend.app.web_router import report
        from fastapi import HTTPException
        try:
            model=HesapRequest.model_validate(req)
            verified=thermal_result(model)
            rid=storage.save_result(proje_id(request),'u-hesabi','U Değeri / Glaser',model.model_dump(),verified)
            return report(rid,request)
        except HTTPException:raise
        except (ValueError,TypeError) as e:raise HTTPException(422,str(e))

    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import cm

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=1.5*cm, leftMargin=1.5*cm, topMargin=1.5*cm, bottomMargin=1.5*cm)
        styles = getSampleStyleSheet()
        
        h1 = ParagraphStyle('Heading1', parent=styles['Heading1'], fontSize=16, alignment=1)
        h2 = ParagraphStyle('Heading2', parent=styles['Heading2'], fontSize=12, spaceBefore=10, spaceAfter=6)
        normal = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=9)
        cell = ParagraphStyle('Cell', parent=normal, fontSize=8, alignment=1)
        cell_left = ParagraphStyle('CellLeft', parent=normal, fontSize=8, alignment=0)
        
        elements = []
        proje_adi = str(req.get('proje_adi', 'Belirtilmemiş'))
        sehir = str(req.get('sehir', '-'))
        
        kutuphane = req.get('kutuphane', {})
        bilesenler = kutuphane.get('bilesenler', {})
        saydamlar = kutuphane.get('saydamlar', {})
        
        mevcut_kod = str(req.get('kod', 'Mevcut'))
        if req.get('katmanlar'):
            bilesenler[mevcut_kod] = {
                "u_val": req.get('u_val', 0), "katmanlar": req.get('katmanlar', []),
                "glaser": req.get('glaser', {})
            }

        # KAPAK
        elements.append(Paragraph("ISIL PERFORMANS RAPORU (TS 825:2024)", h1))
        elements.append(Spacer(1, 0.5*cm))
        info_data = [["Proje", proje_adi], ["Şehir", sehir], ["Tarih", datetime.now().strftime('%d.%m.%Y %H:%M')]]
        t_info = Table(info_data, colWidths=[4*cm, 12*cm])
        t_info.setStyle(TableStyle([('BACKGROUND', (0,0), (0,-1), colors.HexColor("#f1f5f9")), ('BOX', (0,0), (-1,-1), 0.5, colors.black), ('PADDING', (0,0), (-1,-1), 6)]))
        elements.append(t_info)
        elements.append(Spacer(1, 1*cm))

        tum_elemanlar = {**bilesenler, **saydamlar}
        if tum_elemanlar:
            elements.append(Paragraph("BİNA YAPI ELEMANLARI LİSTESİ", h2))
            tab_data = [[Paragraph("No", cell), Paragraph("Kod", cell), Paragraph("Tip", cell), Paragraph("U (W/m²K)", cell)]]
            for idx, (kod, val) in enumerate(tum_elemanlar.items(), 1):
                tip = "Yapı" if kod in bilesenler else "Kapı/Pencere"
                u_v = val.get("u_val", val) if isinstance(val, dict) else val
                tab_data.append([Paragraph(str(idx), cell), Paragraph(str(kod), cell), Paragraph(tip, cell), Paragraph(f"{float(u_v):.3f}", cell)])
            t_ozet = Table(tab_data, colWidths=[1.5*cm, 4*cm, 5*cm, 3.5*cm])
            t_ozet.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2c3e50")), ('TEXTCOLOR', (0,0), (-1,0), colors.white), ('GRID', (0,0), (-1,-1), 0.5, colors.black), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            elements.append(t_ozet)
            elements.append(PageBreak())

        # DETAYLAR
        for kod, bilesen in bilesenler.items():
            if not isinstance(bilesen, dict) or "katmanlar" not in bilesen: continue
            katmanlar = bilesen["katmanlar"]
            u_val = bilesen.get("u_val", 0)
            
            eleman = []
            eleman.append(Paragraph(f"Yapı Elemanı: <b>{kod}</b>", h2))
            eleman.append(Paragraph(f"Hesaplanan U Değeri: <b>{float(u_val):.4f} W/m²K</b>", normal))
            eleman.append(Spacer(1, 0.3*cm))

            tab_data = [[Paragraph(h, cell) for h in ["No", "Malzeme", "d (cm)", "λ (W/mK)", "R (m²K/W)"]]]
            r_list = []
            for i, k in enumerate(katmanlar, 1):
                d, l = float(k.get('d_cm', 0)), float(k.get('lamda', 0))
                r_val = (d/100.0)/l if l > 0 else 0
                r_list.append(r_val)
                tab_data.append([Paragraph(str(i), cell), Paragraph(str(k.get('kod','')), cell_left), Paragraph(f"{d:.1f}", cell), Paragraph(f"{l:.3f}", cell), Paragraph(f"{r_val:.3f}", cell)])
            
            t_kat = Table(tab_data, colWidths=[1.5*cm, 6*cm, 2.5*cm, 2.5*cm, 2.5*cm])
            t_kat.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2c3e50")), ('TEXTCOLOR', (0,0), (-1,0), colors.white), ('GRID', (0,0), (-1,-1), 0.5, colors.black), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
            eleman.append(t_kat)
            eleman.append(Spacer(1, 0.3*cm))

            # Kesit
            fig_sec, ax = plt.subplots(figsize=(10, 1.5))
            cur_x = 0
            toplam_d = sum([float(k.get('d_cm', 1)) for k in katmanlar]) or 1
            for i, k in enumerate(katmanlar):
                w = (float(k.get('d_cm', 1)) / toplam_d) * 10
                ax.add_patch(plt.Rectangle((cur_x, 0.5), w, 1.0, facecolor=['#94A3B8', '#CBD5E1', '#64748B'][i%3], edgecolor="black"))
                ax.text(cur_x + w/2, 1.0, str(k.get('kod','')), ha='center', va='center', rotation=90, fontsize=8)
                cur_x += w
            ax.set_xlim(-0.1, cur_x+0.1); ax.set_ylim(0, 2); ax.axis('off')
            sec_buf = io.BytesIO(); fig_sec.savefig(sec_buf, format='png', bbox_inches='tight'); sec_buf.seek(0); plt.close(fig_sec)
            eleman.append(Image(sec_buf, width=16*cm, height=2.5*cm))
            eleman.append(Spacer(1, 0.3*cm))

            # Glaser
            glaser = bilesen.get('glaser', req.get('glaser', {}))
            if glaser and glaser.get('x_R') and len(glaser.get('x_R')) > 0:
                fig_gl, ax_gl = plt.subplots(figsize=(8, 3))
                ax_gl.plot(glaser['x_R'], glaser['y_T'], 'b-o')
                ax2 = ax_gl.twinx()
                ax2.plot(glaser['x_R'], glaser['y_P'], 'r-s')
                ax2.plot(glaser['x_R'], glaser['y_Psat'], 'k--')
                gl_buf = io.BytesIO(); fig_gl.savefig(gl_buf, format='png', bbox_inches='tight'); gl_buf.seek(0); plt.close(fig_gl)
                eleman.append(Image(gl_buf, width=16*cm, height=6*cm))

            elements.append(KeepTogether(eleman))
            elements.append(PageBreak())

        doc.build(elements)
        buffer.seek(0)
        return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=Rapor.pdf"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": traceback.format_exc()})
