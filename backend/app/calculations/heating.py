"""Web için arayüzden bağımsız ısıtma hesapları.

Kaynak: masaüstü ui/mekanik_oda/isitma hesapları. Birimler alan adlarında.
Kataloglar masaüstü kaynağından ayrı JSON dosyasına aktarılır.
"""
import math
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field

CAT = json.loads(Path(__file__).with_name('heating_catalogs.json').read_text(encoding='utf-8'))
Positive = float

def positive(**values):
    for key, value in values.items():
        if value <= 0:
            raise ValueError(f'{key} sıfırdan büyük olmalıdır.')

def select_above(values, needed):
    valid = [x for x in values if x >= needed]
    if not valid:
        raise ValueError(f'Hesaplanan {needed:.2f} değeri katalog üst sınırını aşıyor.')
    return min(valid)

def lmtd(a, b):
    positive(sicaklik_farki_1=a, sicaklik_farki_2=b)
    return a if abs(a-b) < 1e-8 else (a-b)/math.log(a/b)

def kazan(isi_yuku_w: float=20000, adet: int=1, emniyet_yuzde: float=10,
          kazan_tipi: str='Yoğuşmalı', yakit: str='Doğalgaz', basinc: str='3 bar'):
    positive(isi_yuku_w=isi_yuku_w, adet=adet)
    verim, yanma = (1.05, .98) if 'Yoğuşmalı' in kazan_tipi else ((.91,.92) if 'Üç Geçişli' in kazan_tipi else (.88,.90))
    ihtiyac = isi_yuku_w*(1+emniyet_yuzde/100)/verim/1000/adet
    catalog = CAT['KAZAN_KATALOG_KUTUPHANESI']
    kw = select_above([c['kw'] for c in catalog], ihtiyac)
    c = next(c for c in catalog if c['kw']==kw)
    brulor = kw/yanma
    motor = 0 if kw<50 else 180 if kw<200 else 370 if kw<500 else 750
    return dict(toplam_watt=isi_yuku_w,kazan_tipi=kazan_tipi,yakit=yakit,basinc=basinc,adet=adet,
                gerekli_kw=ihtiyac,katalog_kw=kw,toplam_katalog_kw=kw*adet,brulor_kw=brulor,
                gaz_debisi_m3h=brulor*860/8250,elektrik_w=c['elektrik_w']+motor,katalog=c)

def radyator(isi_yuku_w: float=1500, tip: str='', yukseklik_mm: float=600,
             t_gidis_c: float=75,t_donus_c: float=65,t_oda_c: float=20,adet: int=1,emniyet_yuzde: float=10):
    positive(isi_yuku_w=isi_yuku_w,adet=adet)
    catalog = CAT['RADYATOR_MENDISLIK_DATA']
    tip = tip or next(iter(catalog))
    if tip not in catalog:
        raise ValueError('Katalogda radyatör tipi bulunamadı.')
    c=catalog[tip]
    dt=lmtd(t_gidis_c-t_oda_c,t_donus_c-t_oda_c)
    q=c['watt_m']*(dt/50)**c['n']
    gerekli=isi_yuku_w*(1+emniyet_yuzde/100)
    miktar=gerekli/q
    birim=c['birim']
    if birim!='metre': miktar=math.ceil(miktar)
    return dict(tip=tip,yukseklik_mm=yukseklik_mm,delta_t_ln_k=dt,birim_guc_w=q,birim=birim,
                toplam_miktar=miktar,cihaz_basi_miktar=miktar/adet if birim=='metre' else math.ceil(miktar/adet),adet=adet,
                gerekli_guc_w=gerekli,katalog_notu='Birim güç masaüstündeki tip kataloğundan alınır; farklı yükseklik için üretici gücünü kontrol edin.')

def genlesme(vs_litre:float=300,q_kw:float=25,statik_h_m:float=10,t_gidis_c:float=80,t_donus_c:float=60,
             tank_adedi:int=1,psv_bar:float=3,genlesme_faktoru:float|None=None,on_su_yuzde:float|None=None,antifriz:str='Katkısız'):
    positive(vs_litre=vs_litre,q_kw=q_kw,tank_adedi=tank_adedi)
    if t_gidis_c<=t_donus_c: raise ValueError('Gidiş sıcaklığı dönüşten yüksek olmalıdır.')
    pst=statik_h_m/10; po=pst+.2; pe=psv_bar-.5
    if pe<=po: raise ValueError('Son basınç ön gaz basıncından yüksek olmalıdır.')
    table=CAT.get('GENLESME_TABLOSU',{})
    if genlesme_faktoru is None:
        avg=(t_gidis_c+t_donus_c)/2
        temps=sorted(float(t) for t in table)
        low=max([t for t in temps if t<=avg],default=temps[0]);high=min([t for t in temps if t>=avg],default=temps[-1])
        a=table[str(int(low))][antifriz];b=table[str(int(high))][antifriz]
        genlesme_faktoru=a if low==high else a+(b-a)*(avg-low)/(high-low)
    if on_su_yuzde is None:on_su_yuzde=20 if vs_litre<=15 else .5
    ve=vs_litre*genlesme_faktoru; vv=vs_litre*on_su_yuzde/100; dp=(pe-po)/(pe+1)
    vn=(ve+vv)/dp
    sec=select_above([10,20,35,50,80,100,150,200,300,400,500,600,800,1000,1500,2000,3000,5000],vn/tank_adedi)
    return dict(Vs=vs_litre,Q=q_kw,Ve=ve,Vv=vv,Dp=dp,Vn=vn,Vn_tank=vn/tank_adedi,secilen_litre=sec,tank_adedi=tank_adedi,Po_bar=po,Pe_bar=pe,Pst_bar=pst,n=genlesme_faktoru,k_yuzde=on_su_yuzde,antifriz=antifriz,
                hesap_adimlari=[dict(adim='Genleşme katsayısı',formul='n = katalog interpolasyonu((Tg+Td)/2, antifriz)',sonuc=genlesme_faktoru),dict(adim='Genleşen su',formul='Ve = Vs × n',sonuc=ve,birim='L'),dict(adim='Ön su hacmi',formul='Vv = Vs × k / 100',sonuc=vv,birim='L'),dict(adim='Basınç faktörü',formul='Dp = (Pe − Po) / (Pe + 1)',sonuc=dp),dict(adim='Nominal hacim',formul='Vn = (Ve + Vv) / Dp',sonuc=vn,birim='L'),dict(adim='Katalog seçimi',formul='Vstandart ≥ Vn / adet',sonuc=sec,birim='L/tank')])

def isi_degistirici(t_h_in:float=90,t_h_out:float=70,debi_sicak_m3h:float=5,t_c_in:float=50,t_c_out:float=70,
                    debi_soguk_m3h:float=4,u_w_m2k:float=5000,kirlilik_rf:float=.0001):
    positive(debi_sicak_m3h=debi_sicak_m3h,debi_soguk_m3h=debi_soguk_m3h,u_w_m2k=u_w_m2k)
    if t_h_in<=t_h_out or t_c_out<=t_c_in: raise ValueError('Sıcak ve soğuk taraf sıcaklık sıralamasını kontrol edin.')
    if kirlilik_rf<0: raise ValueError('Kirlilik faktörü negatif olamaz.')
    q=debi_sicak_m3h/3600*1000*4180*(t_h_in-t_h_out)/1000
    qc=debi_soguk_m3h/3600*1000*4180*(t_c_out-t_c_in)/1000
    dt=lmtd(t_h_in-t_c_out,t_h_out-t_c_in); u=1/(1/u_w_m2k+kirlilik_rf)
    return dict(Q_kW=q,soguk_taraf_kw=qc,enerji_dengesizligi_kw=q-qc,LMTD_k=dt,A_m2=q*1000/u/dt,U_duzeltilmis_w_m2k=u)

def isi_pompasi(isi_yuku_kw:float=25,kaynak_tipi:Literal['Hava-Su','Su-Su','Toprak-Su']='Hava-Su',
                gidis_sicaklik_c:float=40,dis_hava_c:float=-3,rakim_m:float=40,kritik_basinc_mss:float=15,
                eszamanlilik:float=.85,emniyet_yuzde:float=10,calisma_saati:float=2000,bivalan_c:float=-5,eta_hava:float=.41):
    positive(isi_yuku_kw=isi_yuku_kw)
    if kaynak_tipi=='Hava-Su' and dis_hava_c<=-15 and gidis_sicaklik_c>=55:
        raise ValueError('Bu dış hava / gidiş sıcaklığı kombinasyonu hava kaynaklı pompa sınırını aşıyor.')
    fs=1-max(0,gidis_sicaklik_c-35)*.012
    positive(sicaklik_duzeltmesi=fs)
    fd=.88 if kaynak_tipi=='Hava-Su' and -5<=dis_hava_c<=5 else 1
    fr=1+max(0,rakim_m)/1000*.045
    yuk=isi_yuku_kw*eszamanlilik
    oran=min(1,max(.4,(gidis_sicaklik_c-bivalan_c)/max(1,gidis_sicaklik_c-dis_hava_c)))
    kompresor=yuk*oran
    rez=max(0,math.ceil(yuk*(1+emniyet_yuzde/100)-kompresor)) if kaynak_tipi=='Hava-Su' else 0
    eta=eta_hava+(.1 if kaynak_tipi=='Su-Su' else .06 if kaynak_tipi=='Toprak-Su' else 0)
    cop=max(1.9,min(5.8,(gidis_sicaklik_c+273.15)/max(5,gidis_sicaklik_c-dis_hava_c)*eta*fd-(gidis_sicaklik_c-35)*.035))
    gerekli=kompresor*fr/(fs*fd)
    kw=select_above([c['model_kw'] for c in CAT['ISI_POMPASI_KATALOGU']],gerekli)
    p=kompresor*fr/cop
    return dict(cop=cop,katalog_kw=kw,gerekli_kw=gerekli,rezistans_kw=rez,elektrik_kw=p,yillik_kwh=p*calisma_saati,
                buffer_l=max(100,math.ceil(math.ceil(kw*8.5)/50)*50),debi_m3h=yuk*.86/5,toplam_basinc_mss=(kritik_basinc_mss+3)*(1+emniyet_yuzde/100))

class BoruHatti(BaseModel):
    ad: str='Hat 1'
    guc_kw: float=25
    uzunluk_m: float=30
    esdeger_uzunluk_m: float=5
    debi_m3h: float=0

def boru_hesabi(hatlar:list[BoruHatti]=[BoruHatti()],dt_k:float=20,v_max_ms:float=1.5,
                emniyet_yuzde:float=10,puruz_mm:float=.045,yogunluk_kg_m3:float=977.8,viskozite_m2_s:float=.000000413):
    positive(dt_k=dt_k,v_max_ms=v_max_ms,yogunluk_kg_m3=yogunluk_kg_m3,viskozite_m2_s=viskozite_m2_s)
    if not hatlar: raise ValueError('En az bir hat ekleyin.')
    result=[]
    for h in hatlar:
        positive(guc_kw=h.guc_kw,uzunluk_m=h.uzunluk_m)
        debi=h.debi_m3h or h.guc_kw*.86/dt_k
        cap=select_above([15,20,25,32,40,50,65,80,100,125,150,200,250,300],math.sqrt(4*debi/3600/math.pi/v_max_ms)*1000)
        d=cap/1000; v=debi/3600/(math.pi*d*d/4); re=v*d/viskozite_m2_s
        f=64/re if re<2300 else .25/math.log10(puruz_mm/1000/3.7/d+5.74/re**.9)**2
        kayip=f*(h.uzunluk_m+h.esdeger_uzunluk_m)/d*yogunluk_kg_m3*v*v/2*(1+emniyet_yuzde/100)
        result.append(dict(ad=h.ad,debi_m3h=debi,dn=cap,hiz_ms=v,reynolds=re,kayip_pa=kayip,kayip_mss=kayip/yogunluk_kg_m3/9.81))
    return dict(hatlar=result,toplam_debi_m3h=sum(x['debi_m3h'] for x in result),kritik_kayip_mss=max(x['kayip_mss'] for x in result))

def hidrolik_denge(devreler:list[BoruHatti]=[BoruHatti()],t_gidis_c:float=75,t_donus_c:float=65,emniyet_yuzde:float=15):
    result=boru_hesabi(devreler,t_gidis_c-t_donus_c,1.5,emniyet_yuzde)
    maxp=max(h['kayip_pa'] for h in result['hatlar'])
    for h in result['hatlar']:
        h['dengeleme_pa']=maxp-h['kayip_pa']
        h['vana_kv']=h['debi_m3h']/math.sqrt(h['dengeleme_pa']/100000) if h['dengeleme_pa']>0 else None
    return result

class GazHatti(BaseModel):
    ad:str='Kazan hattı'
    debi_m3h:float=3
    uzunluk_m:float=15
    esdeger_uzunluk_m:float=3

def dogalgaz(hatlar:list[GazHatti]=[GazHatti()],basinc_mbar:Literal[21,50,300]=21,emniyet_yuzde:float=10):
    if not hatlar: raise ValueError('En az bir gaz hattı ekleyin.')
    vmax=15 if basinc_mbar==300 else 6
    izin=50 if basinc_mbar==300 else 2.5 if basinc_mbar==50 else 1
    result=[]
    for h in hatlar:
        positive(debi_m3h=h.debi_m3h,uzunluk_m=h.uzunluk_m)
        cap=select_above([15,20,25,32,40,50,65,80,100,125,150,200],math.sqrt(4*h.debi_m3h/3600/math.pi/vmax)*1000)
        d=cap/1000; v=h.debi_m3h/3600/(math.pi*d*d/4); re=v*d/1.5e-5
        f=64/re if re<2300 else .3164/re**.25
        l=h.uzunluk_m+h.esdeger_uzunluk_m
        if basinc_mbar==300:
            p1=1.31325; dp=(p1-math.sqrt(max(0,p1*p1-232100*.61*l*h.debi_m3h**1.82/(cap/10)**4.82/100000)))*1000
        else: dp=f*l/d*.72*v*v/2/100
        result.append(dict(ad=h.ad,dn=cap,hiz_ms=v,kayip_mbar=dp))
    toplam=sum(h['kayip_mbar'] for h in result)*(1+emniyet_yuzde/100)
    return dict(hatlar=result,toplam_debi_m3h=sum(h.debi_m3h for h in hatlar),toplam_kayip_mbar=toplam,izin_verilen_mbar=izin,uygunluk=toplam<=izin)

def akumulasyon(kisi:int=50,tuketim_l_kisi_gun:float=60,t_gidis_c:float=60,t_soguk_c:float=7,
                 sure_saat:float=2,emniyet_yuzde:float=10,tank_sayisi:int=1,yalitim_mm:float=50,ortam_c:float=20,
                 mod:Literal['KSS','ISITMA']='KSS',kazan_kw:float=25):
    positive(kisi=kisi,sure_saat=sure_saat,tank_sayisi=tank_sayisi,yalitim_mm=yalitim_mm)
    dt=t_gidis_c-t_soguk_c; positive(sicaklik_farki=dt)
    hacim=kisi*tuketim_l_kisi_gun*.3*.8 if mod=='KSS' else max(kazan_kw*600/4.18/dt,kazan_kw*30)*(1+emniyet_yuzde/100)
    guc=hacim*4.18*dt/(sure_saat*3600)*(1+emniyet_yuzde/100) if mod=='KSS' else kazan_kw*(1+emniyet_yuzde/100)
    d=(4*(hacim/1000)/math.pi/2)**(1/3); alan=math.pi*d*2*d+2*math.pi*(d/2)**2
    return dict(toplam_hacim_l=hacim,tank_basi_hacim_l=hacim/tank_sayisi,toplam_guc_kw=guc,serpantin_basi_kw=guc/tank_sayisi,isi_kaybi_kw=alan*(t_gidis_c-ortam_c)/(yalitim_mm/1000/.04)/1000)

def boyler(kisi:int=50,tuketim_l_kisi_gun:float=60,eszamanlilik:float=.3,t_boyler_c:float=60,t_soguk_c:float=7,
           sure_saat:float=2,emniyet_yuzde:float=10,u_w_m2k:float=1000):
    positive(kisi=kisi,sure_saat=sure_saat,u_w_m2k=u_w_m2k)
    dt=t_boyler_c-t_soguk_c; positive(sicaklik_farki=dt)
    hacim=kisi*tuketim_l_kisi_gun*eszamanlilik*.75
    guc=hacim*4.18*dt/(sure_saat*3600)*(1+emniyet_yuzde/100)
    logdt=lmtd(80-t_boyler_c,60-t_soguk_c)
    return dict(hacim_l=hacim,guc_kw=guc,serpantin_m2=guc*1000/u_w_m2k/logdt,debi_m3h=guc*.86/dt,LMTD_k=logdt)

def radyator_baglanti(yuk_w:float=1500,t_gidis_c:float=75,t_donus_c:float=65,kat_yukseklik_m:float=3,kat_adedi:int=5,emniyet_yuzde:float=10):
    positive(yuk_w=yuk_w,kat_adedi=kat_adedi)
    dt=t_gidis_c-t_donus_c; positive(sicaklik_farki=dt)
    debi=yuk_w/1000*.86/dt*(1+emniyet_yuzde/100)
    dn=select_above([15,20,25,32,40,50],math.sqrt(4*debi/3600/math.pi/.8)*1000)
    return dict(debi_m3h=debi,baglanti_dn=dn,kolon_boru_m=2*kat_yukseklik_m*kat_adedi,termostatik_vana_adedi=kat_adedi,donus_vanasi_adedi=kat_adedi)
