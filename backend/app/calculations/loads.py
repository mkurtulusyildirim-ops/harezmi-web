"""Mahal ısı kaybı ve saatlik RTS soğutma yükü."""
import math
from typing import Literal
from pydantic import BaseModel, Field
from core.engines.ts2164_motoru import TS2164HesaplamaMotoru as TS
from data.references import ashrae_veritabani as A
from data.references.havalandirma_veritabani import MAHAL_HAVALANDIRMA

class YapiElemani(BaseModel):
    ad: str='Dış duvar'
    alan_m2: float=20
    u_w_m2k: float=.5
    yon: Literal['K','KD','D','GD','G','GB','B','KB','Yatay','Toprak','-']='K'
    tip: Literal['Duvar','Pencere','Çatı','Döşeme','İç Duvar']='Duvar'
    shgc: float=.42
    komsu_sicaklik_c: float|None=None
    bilesen_kodu: str=''
    kod: str='DD'
    uzunluk_m: float=0
    eleman_yukseklik_m: float=0
    adet: int=1
    bosluk_m2: float=0
    fuga_m: float=0
    dt_manuel: float|None=None
    psi_w_mk: float=0
    isi_koprusu_uzunluk_m: float=0
    chi_w_k: float=0
    isi_koprusu_adet: int=0
    zemin_temasli: bool=False

def isi_kaybi(mahal_adi:str='Oturma Odası',ic_sicaklik_c:float=20,dis_sicaklik_c:float=-3,
              elemanlar:list[YapiElemani]=[YapiElemani()],toplam_kat:int=1,bulundugu_kat:int=1,
              yukseklik_m:float=3,isletme_id:Literal[1,2,3]=1,havalandirma_m3h:float=60,
              geri_kazanim_verim:float=0,sizinti_m3h:float=0,emniyet_yuzde:float=0,
              mahal_alan_m2:float=30,hava_degisim_saat:float=1,
              havalandirma_tipi:Literal['Mekanik','Doğal']='Mekanik',
              sizdirganlik_a:float=2,bina_ruzgar_r:float=.9,
              isitilmayan_hacim:bool=False,hacim_sicaklik_farki_c:float=5,
              komsu_alan_m2:float=0,komsu_sicaklik_c:float=15,komsu_u:float=.5):
    if not elemanlar: raise ValueError('En az bir yapı elemanı ekleyin.')
    if not 0<=geri_kazanim_verim<=1: raise ValueError('Geri kazanım verimi 0 ile 1 arasında olmalıdır.')
    dt=TS.dt_hesapla(ic_sicaklik_c,dis_sicaklik_c,isitilmayan_hacim=isitilmayan_hacim,hacim_sicaklik_farki=hacim_sicaklik_farki_c)
    if dt<=0: raise ValueError('İç sıcaklık dış sıcaklıktan büyük olmalıdır.')
    geometriler=[]
    for e in elemanlar:
        brut=e.uzunluk_m*e.eleman_yukseklik_m*e.adet if e.uzunluk_m>0 and e.eleman_yukseklik_m>0 else e.alan_m2
        net=brut-e.bosluk_m2
        if net<=0 or e.adet<1:raise ValueError('Net alan pozitif, adet en az 1 olmalıdır.')
        edt=e.dt_manuel if e.dt_manuel is not None else dt if e.komsu_sicaklik_c is None else max(0,ic_sicaklik_c-e.komsu_sicaklik_c)
        geometriler.append((e,brut,net,edt))
    alan=sum(net for e,brut,net,edt in geometriler)
    q0=sum(net*e.u_w_m2k*edt for e,brut,net,edt in geometriler)
    d=TS.d_degeri_hesapla(q0,alan,dt)
    zd=TS.zd_orani_bul(isletme_id,TS.d_araligi_bul(d))
    zh=TS.zh_hesapla(toplam_kat,bulundugu_kat,yukseklik_m)
    zw=TS.kat_zam_orani_bul(toplam_kat,bulundugu_kat)
    result=[]
    for e,brut,net,edt in geometriler:
        if e.u_w_m2k<=0: raise ValueError('U değeri pozitif olmalıdır.')
        yon=e.yon if e.komsu_sicaklik_c is None else '-'
        r=TS.eleman_isi_kaybi_hesapla(net,e.u_w_m2k,edt,yon,zd,0 if e.kod.startswith(('İ','I')) else zw,zh if yon!='-' else 0,e.kod,
             psi=e.psi_w_mk,chi=e.chi_w_k,psi_uzunluk=e.isi_koprusu_uzunluk_m,chi_adet=e.isi_koprusu_adet,zemin_temasli=e.zemin_temasli,d_degeri=d)
        result.append(dict(ad=e.ad,kod=e.kod,yon=yon,brut_alan_m2=brut,bosluk_m2=e.bosluk_m2,net_alan_m2=net,u=e.u_w_m2k,dt_k=edt,**r))
    iletim=sum(r['q_nihai'] for r in result)
    hacim=mahal_alan_m2*yukseklik_m
    dogal=1200*hava_degisim_saat*hacim*dt/3600
    mekanik=TS.mekanik_havalandirma_isi(havalandirma_m3h,ic_sicaklik_c,dis_sicaklik_c,geri_kazanim_verim) if havalandirma_tipi=='Mekanik' else 0
    hv=mekanik if mekanik>0 else dogal
    yonler={e.yon for e in elemanlar if e.kod.startswith(('ÇP','DK','DD','TDÖ')) and e.yon!='-'}
    ze=1.2 if len(yonler)>=2 else 1
    fuga=sum(e.fuga_m*e.adet for e in elemanlar)
    qe=TS.sizinti_isi_kaybi_hesapla(fuga,sizdirganlik_a,bina_ruzgar_r,dt,ze)
    siz=TS.mekanik_havalandirma_isi(sizinti_m3h,ic_sicaklik_c,dis_sicaklik_c)+qe
    komsu=TS.komşu_isi_kaybi(komsu_alan_m2,komsu_u,ic_sicaklik_c,komsu_sicaklik_c) if komsu_alan_m2>0 else 0
    kopru=sum(r['kopru_ek'] for r in result)
    toplam=(iletim+hv+siz+komsu)*(1+emniyet_yuzde/100)
    steps=[dict(adim='Sıcaklık farkı',formul='ΔT = Ti − Td (ısıtılmayan hacim düzeltmesi dahil)',yerine_koyma=f'{ic_sicaklik_c} − {dis_sicaklik_c}'+(f' − {hacim_sicaklik_farki_c}' if isitilmayan_hacim else ''),sonuc=dt,birim='K'),
           dict(adim='Geometri ve zamsız kayıp',formul='A_net = L × H × adet − boşluk; Q₀ = Σ(A_net × U × ΔT)',sonuc=q0,birim='W'),
           dict(adim='Bina karakteristiği',formul='D = Q₀ / (ΣA_net × ΔT)',yerine_koyma=f'{q0:.4f} / ({alan:.4f} × {dt:.4f})',sonuc=d,birim='W/m²K'),
           dict(adim='Zamlar',formul='Q_zamlı = Q₀ × [1 + (ZD + ZW + ZH + Z_yön)/100]',sonuc=iletim-kopru-sum(r['zemin_ek'] for r in result),birim='W'),
           dict(adim='Fuga sızıntısı',formul='Qe = Σfuga × a × R × ΔT × Ze',yerine_koyma=f'{fuga} × {sizdirganlik_a} × {bina_ruzgar_r} × {dt} × {ze}',sonuc=qe,birim='W'),
           dict(adim='Doğal havalandırma',formul='Qs = 1200 × n × V × ΔT / 3600',yerine_koyma=f'1200 × {hava_degisim_saat} × {hacim} × {dt} / 3600',sonuc=dogal,birim='W'),
           dict(adim='Mekanik havalandırma',formul='Qs = 1200 × debi × ΔT × (1 − η) / 3600',sonuc=mekanik,birim='W'),
           dict(adim='Nihai toplam',formul='Q = (ΣQ_eleman + Q_sızıntı + Q_havalandırma + Q_komşu) × (1 + emniyet/100)',sonuc=toplam,birim='W')]
    return dict(mahal_adi=mahal_adi,elemanlar=result,iletim_w=iletim,havalandirma_w=hv,sizinti_w=siz,fuga_kaybi_w=qe,komsu_w=komsu,kopru_w=kopru,toplam_w=toplam,toplam_kw=toplam/1000,D=d,ZD=zd,ZH=zh,ZW=zw,Ze=ze,fuga_toplam_m=fuga,dogal_havalandirma_w=dogal,mekanik_havalandirma_w=mekanik,hesap_adimlari=steps,
                uyum_notu='Masaüstü TS2164 motoru kullanılır. Masaüstündeki toplama satırında ısı köprüsünün ikinci kez eklenmesi tekrarlanmaz; köprü her elemanda bir kez dahildir.')

def isi_kazanci(mahal_adi:str='Oturma Odası',t_oda_c:float=24,t_dis_yaz_c:float=35,gunluk_genlik_c:float=10,
                elemanlar:list[YapiElemani]=[YapiElemani()],kisi_sayisi:int=2,
                aktivite:Literal['Ofis / Masa Başı','AVM / Mağaza','Restoran / Kafe','Konut / Otel','Spor Salonu','Okul / Sınıf']='Konut / Otel',
                profil:Literal['Ofis (08-18)','7/24 Kesintisiz','AVM (10-22)','Konut (Akşam Yoğun)','Okul (09-16)']='Konut (Akşam Yoğun)',
                cihaz_w:float=150,aydinlatma_w:float=100,taze_hava_m3h:float=60,emniyet_yuzde:float=10,
                dis_bagil_nem_yuzde:float=50,oda_bagil_nem_yuzde:float=50,ufleme_c:float=13,ufleme_bagil_nem_yuzde:float=90):
    if t_oda_c<=13: raise ValueError('Oda sıcaklığı 13 °C üzerinde olmalıdır.')
    if kisi_sayisi<0: raise ValueError('Kişi sayısı negatif olamaz.')
    temps=[t_dis_yaz_c-gunluk_genlik_c/2*(1-math.sin((h-9)*math.pi/12)) for h in range(24)]
    hourly=[0.]*24; wall_sum=[0.]*24;solar_sum=[0.]*24;internal_sum=[0.]*24
    for e in elemanlar:
        walls=[];solar=[]
        for t in range(24):
            if e.tip in ['Duvar','Çatı','Döşeme']:
                walls.append(max(0,sum(A.CTS[i]*(e.u_w_m2k*e.alan_m2*(temps[(t-i)%24]+4-t_oda_c)) for i in range(24))))
                solar.append(0)
            elif e.tip=='Pencere':
                walls.append(max(0,e.u_w_m2k*e.alan_m2*(temps[t]-t_oda_c)))
                solar.append(A.SOLAR_DATA.get(e.yon,[0]*24)[t]*e.alan_m2*e.shgc)
            else: walls.append(0);solar.append(0)
        for t in range(24):
            hourly[t]+=sum(A.RTS[i]*(walls[(t-i)%24]*.6+solar[(t-i)%24]*.8) for i in range(24))+walls[t]*.4+solar[t]*.2
            wall_sum[t]+=walls[t];solar_sum[t]+=solar[t]
    for t in range(24):
        internal_sum[t]=(kisi_sayisi*A.INSAN_AKTIVITE[aktivite]['sensible']+cihaz_w+aydinlatma_w)*A.KULLANIM_PROFILI[profil][t]
        hourly[t]+=internal_sum[t]
    hourly=[x*(1+emniyet_yuzde/100) for x in hourly]
    peak=max(hourly); hour=hourly.index(peak)
    latent=kisi_sayisi*A.INSAN_AKTIVITE[aktivite]['latent']
    fresh=max(0,1200*taze_hava_m3h*(t_dis_yaz_c-t_oda_c)/3600)
    if ufleme_c>=t_oda_c:raise ValueError('Üfleme sıcaklığı oda sıcaklığından düşük olmalıdır.')
    for rh in [dis_bagil_nem_yuzde,oda_bagil_nem_yuzde,ufleme_bagil_nem_yuzde]:
        if not 0<=rh<=100:raise ValueError('Bağıl nem yüzde 0 ile 100 arasında olmalıdır.')
    def humidity(t,rh):
        pv=(rh/100)*610.78*math.exp(17.2694*t/(t+237.3));return .621945*pv/(101325-pv)
    def enthalpy(t,w):return 1.006*t+w*(2501+1.86*t)
    wo=humidity(t_dis_yaz_c,dis_bagil_nem_yuzde);wr=humidity(t_oda_c,oda_bagil_nem_yuzde);ws=humidity(ufleme_c,ufleme_bagil_nem_yuzde)
    supply=max(taze_hava_m3h,peak/(1200*(t_oda_c-ufleme_c))*3600)
    ms=supply*1.2/3600;mf=taze_hava_m3h*1.2/3600;mr=max(0,ms-mf)
    hm=(mf*enthalpy(t_dis_yaz_c,wo)+mr*enthalpy(t_oda_c,wr))/ms if ms else enthalpy(t_dis_yaz_c,wo)
    tm=(mf*t_dis_yaz_c+mr*t_oda_c)/ms if ms else t_dis_yaz_c
    wm=(mf*wo+mr*wr)/ms if ms else wo
    coil=ms*max(0,hm-enthalpy(ufleme_c,ws));coil_s=ms*1.006*max(0,tm-ufleme_c)
    points=[dict(ad='Dış hava',t_c=t_dis_yaz_c,x_g_kg=wo*1000),dict(ad='Oda',t_c=t_oda_c,x_g_kg=wr*1000),dict(ad='Karışım',t_c=tm,x_g_kg=wm*1000),dict(ad='Üfleme',t_c=ufleme_c,x_g_kg=ws*1000)]
    return dict(mahal_adi=mahal_adi,pik_w=peak,pik_kw=peak/1000,pik_saat=hour,saatlik_w=hourly,dis_sicaklik_saatlik_c=temps,
                insan_gizli_w=latent,taze_hava_duyulur_w=fresh,serpantin_yaklasik_kw=(peak+latent+fresh)/1000,
                ufleme_m3h=supply,serpantin_toplam_kw=coil,serpantin_duyulur_kw=coil_s,serpantin_gizli_kw=max(0,coil-coil_s),SHR=coil_s/coil if coil else 0,
                saatlik_duvar_w=wall_sum,saatlik_gunes_w=solar_sum,saatlik_ic_yuk_w=internal_sum,psikrometrik_noktalar=points,
                hesap_adimlari=[dict(adim='24 saatlik dış sıcaklık',formul='T[h] = Td − ΔT_gün/2 × (1 − sin((h−9)π/12))',sonuc=temps,birim='°C'),
                dict(adim='Duvar / çatı iletimi',formul='Qduvar[t] = Σ CTS[i] × U × A × (Td[t−i] + 4 − Toda)',sonuc=max(wall_sum),birim='W'),
                dict(adim='Cam güneş yükü',formul='Qgüneş[t] = I[yön,t] × A × SHGC',sonuc=max(solar_sum),birim='W'),
                dict(adim='RTS dönüşümü',formul='Q[t] = Σ RTS[i] × (0.6Qduvar[t−i] + 0.8Qgüneş[t−i]) + 0.4Qduvar[t] + 0.2Qgüneş[t] + Qiç[t]',sonuc=peak,birim='W (emniyetli pik)'),
                dict(adim='Üfleme debisi',formul='V = max(Vtaze, Qpik × 3600 / (1200 × (Toda − Tüfleme)))',sonuc=supply,birim='m³/h'),
                dict(adim='Karışım entalpisi',formul='hkarışım = (ṁtaze × hdış + ṁdönüş × hoda) / ṁüfleme',sonuc=hm,birim='kJ/kg'),
                dict(adim='Serpantin',formul='Qserpantin = ṁ × (hkarışım − hüfleme); Qduyulur = ṁ × 1.006 × ΔT',sonuc=coil,birim='kW')],
                varsayimlar=['Saatlik CTS/RTS katsayıları masaüstü referans dosyasından alınır. Nemli hava entalpisi kJ/kg cinsindedir; duyulur/gizli ayrımı aynı birimle yapılır.'])

class HavaMahali(BaseModel):
    mahal_adi:str='Ofis 1'
    mahal_tipi:str=Field(default=next(iter(MAHAL_HAVALANDIRMA)),json_schema_extra={'enum':list(MAHAL_HAVALANDIRMA)})
    alan_m2:float=30
    kisi:int=5
    yukseklik_m:float=3

def mahal_havalandirma(mahaller:list[HavaMahali]=[HavaMahali()]):
    from data.references.havalandirma_veritabani import MAHAL_HAVALANDIRMA
    results=[]
    for m in mahaller:
        if m.mahal_tipi not in MAHAL_HAVALANDIRMA:raise ValueError('Mahal tipi katalogdan seçilmelidir: '+', '.join(MAHAL_HAVALANDIRMA))
        d=MAHAL_HAVALANDIRMA[m.mahal_tipi]
        kisi=m.kisi*d['taze_hava_m3h_kisi'];alan=m.alan_m2*d['taze_hava_m3h_m2'];egzoz=m.alan_m2*d['egzoz_m3h_m2'];yangin=m.alan_m2*m.yukseklik_m*d['yangin_degisim']
        results.append(dict(mahal_adi=m.mahal_adi,katalog=d,taze_kisi_m3h=kisi,taze_alan_m3h=alan,taze_toplam_m3h=kisi+alan,egzoz_m3h=egzoz,yangin_m3h=yangin,toplam_egzoz_m3h=max(egzoz,yangin)))
    return dict(mahaller=results,toplam_taze_m3h=sum(x['taze_toplam_m3h'] for x in results),toplam_egzoz_m3h=sum(x['toplam_egzoz_m3h'] for x in results),hesap_adimlari=[dict(adim='Taze hava',formul='Vtaze = kişi × kişi başı debi + alan × alan başı debi'),dict(adim='Egzoz / duman',formul='Vegzoz = max(alan × egzoz katsayısı, alan × yükseklik × yangın hava değişimi)')])
