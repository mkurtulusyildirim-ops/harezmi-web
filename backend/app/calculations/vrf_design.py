"""Kat/blok hiyerarşisini masaüstü VRF motorlarının tümüne aynı sistemle aktarır."""
from typing import Literal
from dataclasses import asdict
from core.models.vrv import VrvSistemi
from core.engines.vrv_secim_motoru import VrvSecimMotoru
from core.engines.vrv_boru_motoru import VrvBoruMotoru
from core.engines.vrv_sarj_motoru import VrvSarjMotoru
from core.engines.vrv_kapasite_motoru import VrvKapasiteMotoru
from core.engines.vrv_enerji_motoru import VrvEnerjiMotoru
from core.engines.vrv_ses_motoru import VrvSesMotoru
from core.engines.vrv_refnet_motoru import VrvRefnetMotoru
from core.engines.vrv_yag_motoru import VrvYagMotoru

def vrf_tasarim(sistem:VrvSistemi,sezon:Literal['yaz','kis']='yaz',dis_ic_mesafe_m:float=30,
                ana_hat_m:float=25,kot_farki_m:float=6,dikey_hat_m:float=6,dis_unite_mesafe_m:float=10,
                birim_fiyat_tl_kwh:float=4.5):
    if min(dis_ic_mesafe_m,ana_hat_m,dikey_hat_m,dis_unite_mesafe_m,birim_fiyat_tl_kwh)<0:
        raise ValueError('Uzunluk, mesafe ve birim fiyat negatif olamaz.')
    ids=set()
    def walk(group,parent=None,level=0,floor=''):
        if level>12:raise ValueError('En fazla 12 grup seviyesi kullanılabilir.')
        if not group.id or group.id in ids:raise ValueError('VRF grup kimlikleri boş veya yinelenen olamaz.')
        ids.add(group.id);group.parent_id=parent;group.seviye=level
        if group.tip.value=='kat':floor=group.ad
        for zone in group.zonalar:zone.grup_id=group.id;zone.grup_adi=group.ad;zone.kat=floor
        for child in group.alt_gruplar:walk(child,group.id,level+1,floor)
    if sistem.kok_grup:
        if sistem.zonalar:raise ValueError('Kat/blok ağacı kullanılırken düz zona listesi boş olmalıdır.')
        walk(sistem.kok_grup)
    zones=list(sistem.tum_zonalar())
    if not zones:raise ValueError('En az bir mahal ekleyin.')
    if len(zones)>500:raise ValueError('Tek sistem için en fazla 500 mahal kullanılabilir.')
    names=set()
    for z in zones:
        if z.ad in names:raise ValueError('VRF mahal adları sistem içinde benzersiz olmalıdır: '+z.ad)
        names.add(z.ad)
        if z.alan_m2<=0 or z.max_yuk_kw<=0 or z.ic_unite_adet<1:raise ValueError(z.ad+': alan, yük ve iç ünite adedi pozitif olmalıdır.')
        if z.sogutma_yuku_kw<0 or z.isitma_yuku_kw<0:raise ValueError(z.ad+': yük negatif olamaz.')
    # Her aşama aynı nesnenin bir önceki aşamada seçilen ünite/boru verilerini kullanır.
    selection=VrvSecimMotoru().hesapla(sistem,diversite_orani=sistem.diversite_orani)
    if not sistem.secili_dis_unite:raise ValueError('Katalogda dış ünite seçilemedi.')
    refnet=VrvRefnetMotoru().hesapla(sistem)
    sistem.refnetler=[a.refnet for a in refnet.refnetler]
    pipe=VrvBoruMotoru().hesapla(sistem,dis_unite_ic_mesafe_m=dis_ic_mesafe_m,ana_hat_uzunluk_m=ana_hat_m,kot_farki_dis_ic_m=kot_farki_m,dikey_hat_m=dikey_hat_m)
    charge=VrvSarjMotoru().hesapla(sistem)
    capacity=VrvKapasiteMotoru().hesapla(sistem,sezon=sezon,esdeger_uzunluk_m=pipe.toplam_esdeger_uzunluk_m,kot_farki_m=kot_farki_m)
    energy=VrvEnerjiMotoru().hesapla(sistem,mahal_tipi=sistem.mahal_tipi,birim_fiyat_tl_kwh=birim_fiyat_tl_kwh)
    sound=VrvSesMotoru().hesapla(sistem,mahal_tipi=sistem.mahal_tipi,dis_unite_mesafe_m=dis_unite_mesafe_m)
    oil=VrvYagMotoru().hesapla(sistem,dikey_hat_m=dikey_hat_m,yatay_hat_m=ana_hat_m)
    stages=[('İç ve dış ünite seçimi','Mahaller → iç ünite kataloğu → toplam iç kapasite → dış ünite / CR',selection),
            ('Refnet dağılımı','Kat/blok ağacı → dallanma noktaları → joint / header',refnet),
            ('Boru çapı ve limitler','Alt kol kapasitesi → sıvı/gaz çapı → eşdeğer uzunluk / kot limitleri',pipe),
            ('Soğutucu şarjı','Fabrika şarjı + Σ(sıvı boru uzunluğu × kg/m) → EN 378 kontrolü',charge),
            ('Kapasite düzeltmesi','Nominal kapasite × sıcaklık × boru × kot × defrost katsayıları',capacity),
            ('Enerji ve maliyet','Sezonluk yük / düzeltilmiş verim × çalışma saatleri',energy),
            ('Ses değerlendirmesi','İç ünite + dış ünite mesafe etkisi → mahal ses sınırı',sound),
            ('Yağ dönüşü','Dikey hat → trap konumları; gaz hızı kontrolü',oil)]
    warnings=[]
    for label,_,value in stages:
        for warning in getattr(value,'uyarilar',[]):warnings.append(label+': '+str(warning))
    warnings.extend(pipe.limit_ihlalleri)
    return dict(proje_adi=sistem.proje_adi,firma=sistem.firma,sezon=sezon,mahal_sayisi=len(zones),
                dis_unite_model=sistem.secili_dis_unite.model,toplam_ic_kapasite_kw=selection.toplam_ic_kapasite_kw,
                dis_unite_kapasite_kw=selection.dis_unite_kapasite_kw,kombinasyon_orani=selection.kombinasyon_orani,
                secim=asdict(selection),refnet=asdict(refnet),borulama=asdict(pipe),sarj=asdict(charge),
                kapasite=asdict(capacity),enerji=asdict(energy),ses=asdict(sound),yag_donusu=asdict(oil),
                sistem=sistem.to_dict(),uyarilar=warnings,
                hesap_adimlari=[dict(adim=label,formul=formula,sonuc=asdict(value)) for label,formula,value in stages])
