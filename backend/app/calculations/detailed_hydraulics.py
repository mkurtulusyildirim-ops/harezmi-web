"""Masaüstü ısıtma boru hesap zinciri: debi → DN → Re → f → hf → ζ → cihaz → pompa."""
import math,re
from pydantic import BaseModel,Field
from typing import Literal

FLUIDS={'Su (80°C)':{'rho':971.8,'cp':4197,'nu':3.65e-7},'Su (60°C)':{'rho':983.2,'cp':4185,'nu':4.75e-7},'Su (40°C)':{'rho':992.2,'cp':4179,'nu':6.58e-7}}
ZETA={'D':.6,'D45':.3,'T':1.5,'TD':.4,'V':4.,'K':.6,'B':6.,'P':2.5,'C':2.,'TV':2.5,'R':1.5}
DNS=[15,20,25,32,40,50,65,80,100,125,150,200,250,300]

class Hat(BaseModel):
    ad:str='Hat 1'
    guc_kw:float=25
    uzunluk_m:float=30
    armatur_kodlari:str=Field(default='2D,1V',description='D: dirsek, D45: 45° dirsek, T: te, TD: düz te, V: vana, K: küresel vana, B: batarya, P: pislik tutucu, C: çekvalf, TV: termostatik vana, R: redüksiyon. Örnek: 2D,1V')
    dn_mm:int|None=None
    esdeger_uzunluk_m:float=0

class Cihaz(BaseModel):
    ad:str='Kazan / eşanjör'
    basinc_kaybi_kpa:float=15

def boru(hatlar:list[Hat]=[Hat()],dt_k:float=20,v_max_ms:float=1.5,puruz_mm:float=.045,
         akiskan:Literal['Su (80°C)','Su (60°C)','Su (40°C)']='Su (80°C)',emniyet_yuzde:float=10,
         cihazlar:list[Cihaz]=[Cihaz()],hat_baglantisi:Literal['Seri kritik güzergâh','Paralel devreler']='Seri kritik güzergâh'):
    if not hatlar or dt_k<=0 or v_max_ms<=0:raise ValueError('En az bir hat ve pozitif ΔT / hız gerekir.')
    fdata=FLUIDS[akiskan];rho,cp,nu=(fdata[k] for k in ['rho','cp','nu']);rows=[];steps=[];warnings=[]
    for h in hatlar:
        if h.guc_kw<=0 or h.uzunluk_m<=0:raise ValueError('Hat gücü ve uzunluğu pozitif olmalıdır.')
        mass=h.guc_kw*1000/(cp*dt_k);volume=mass/rho;dh=math.sqrt(4*volume/math.pi/v_max_ms)
        dn=h.dn_mm
        if dn is None:
            options=[d for d in DNS if d/1000>=dh]
            if not options:raise ValueError('Gerekli çap katalog üst sınırını aşıyor.')
            dn=min(options)
        if dn not in DNS:raise ValueError('DN katalog listesinden seçilmelidir.')
        d=dn/1000;v=volume/(math.pi*d*d/4);reynolds=v*d/nu
        factor=64/reynolds if reynolds<2300 else (-1.8*math.log10((puruz_mm/1000/d/3.7)**1.11+6.9/reynolds))**-2
        hf=factor*((h.uzunluk_m+h.esdeger_uzunluk_m)/d)*v*v/(2*9.81)
        zeta=0
        for part in h.armatur_kodlari.replace(' ','').split(','):
            if not part or part=='-':continue
            match=re.fullmatch(r'(\d*)([A-Za-z]+\d*)',part)
            if not match or match[2].upper() not in ZETA:raise ValueError('Bilinmeyen armatür kodu: '+part)
            zeta+=(int(match[1]) if match[1] else 1)*ZETA[match[2].upper()]
        hz=zeta*v*v/(2*9.81);r=hf*9810/(h.uzunluk_m+h.esdeger_uzunluk_m)
        if v>v_max_ms:warnings.append(f'{h.ad}: {v:.2f} m/s hız sınırı aşıldı.')
        if r>300:warnings.append(f'{h.ad}: birim sürtünme {r:.1f} Pa/m > 300 Pa/m.')
        rows.append(dict(ad=h.ad,guc_kw=h.guc_kw,kutlesel_debi_kg_s=mass,debi_m3h=volume*3600,hesap_cap_mm=dh*1000,dn=dn,hiz_ms=v,reynolds=reynolds,surtunme_faktoru=factor,surtunme_mss=hf,yerel_mss=hz,zeta=zeta,birim_kayip_pa_m=r,kayip_mss=hf+hz,armatur_kodlari=h.armatur_kodlari))
        for name,formula,value,unit in [('Kütlesel debi','ṁ = Q × 1000 / (cp × ΔT)',mass,'kg/s'),('Hacimsel debi','V̇ = ṁ / ρ × 3600',volume*3600,'m³/h'),('Hesap çapı','D = √(4V̇ / (π × vmax))',dh*1000,'mm'),('Reynolds','Re = v × D / ν',reynolds,''),('Sürtünme faktörü','f = 64/Re (laminer); Haaland (türbülanslı)',factor,''),('Hat sürtünmesi','hf = f × L/D × v²/(2g)',hf,'mSS'),('Yerel kayıp','hz = Σζ × v²/(2g)',hz,'mSS')]:steps.append(dict(adim=h.ad+' · '+name,formul=formula,sonuc=value,birim=unit))
    if any(c.basinc_kaybi_kpa<0 for c in cihazlar):raise ValueError('Cihaz basınç kaybı negatif olamaz.')
    pipe=sum(x['kayip_mss'] for x in rows) if hat_baglantisi=='Seri kritik güzergâh' else max(x['kayip_mss'] for x in rows)
    cihaz=sum(c.basinc_kaybi_kpa for c in cihazlar)/9.807
    system=pipe+cihaz;safe=system*(1+emniyet_yuzde/100)
    steps.extend([dict(adim='Cihaz kayıpları',formul='Hcihaz = ΣΔPcihaz (kPa) / 9.807',sonuc=cihaz,birim='mSS'),dict(adim='Sistem toplamı',formul=('ΣHhat' if hat_baglantisi=='Seri kritik güzergâh' else 'max(Hdevre)')+' + Hcihaz',sonuc=system,birim='mSS'),dict(adim='Pompa basıncı',formul='Hpompa = Hsistem × (1 + emniyet/100)',sonuc=safe,birim='mSS')])
    return dict(hatlar=rows,akiskan_ozellikleri=fdata,cihazlar=[c.model_dump() for c in cihazlar],toplam_sistem_kayip_mss=system,emniyetli_kayip_mss=safe,pompa_bar=safe*.0980665,toplam_debi_m3h=sum(x['debi_m3h'] for x in rows),toplam_yuk_kw=sum(x.guc_kw for x in hatlar),cihaz_kayip_mss=cihaz,uyarilar=warnings,hesap_adimlari=steps,hat_baglantisi=hat_baglantisi)
