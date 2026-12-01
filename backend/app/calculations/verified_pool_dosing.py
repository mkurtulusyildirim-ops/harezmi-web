"""Product-label dose conversion. Never derives an acid dose from a pH difference."""
from typing import Literal
from pydantic import BaseModel,Field,ConfigDict
from core.models.havuz import HavuzProjesi

class VerifiedDose(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    urun_adi:str=Field(default='',max_length=160)
    analiz_referansi:str=Field(default='',max_length=200)
    etiket_referansi:str=Field(default='',max_length=200)
    doz_dogrulandi:bool=False
    miktar_temeli:Literal['aktif','urun']='aktif'
    su_hacmi_m3:float=Field(default=67.5,gt=0,le=100000)
    uygulama_dozu_mg_l:float=Field(default=0,ge=0,le=10000)
    aktif_kutle_yuzde:float=Field(default=12,gt=0,le=100)
    yogunluk_kg_l:float=Field(default=1.2,ge=.1,le=3)
    gunluk_uygulama:int=Field(default=1,ge=0,le=24,strict=True)
    uygulama_suresi_saat:float=Field(default=1,gt=0,le=24)
    dogrulanmis_pompa_l_saat:float=Field(default=1,ge=0,le=100000)
    stok_gunu:float=Field(default=7,ge=0,le=366)
    stok_rezerv_yuzde:float=Field(default=10,ge=0,le=100)
    kullanilabilir_tank_l:float=Field(default=10,ge=0,le=1e6)
    calisma_modu:Literal['hesap','cihaz']='hesap'
    cihaz_markasi_modeli:str=Field(default='',max_length=160)
    cihaz_protokolu:Literal['belirsiz','modbus','mqtt','http']='belirsiz'

def calculate(girdi:VerifiedDose):
    p=VerifiedDose.model_validate(girdi)
    if p.uygulama_dozu_mg_l>0 and (not p.doz_dogrulandi or not all((p.urun_adi.strip(),p.analiz_referansi.strip(),p.etiket_referansi.strip()))):
        raise ValueError('Pozitif doz için ürün, analiz ve etiket referansları ile doğrulama gereklidir. Doz hedef pH/klor ölçümü değildir.')
    if p.gunluk_uygulama*p.uygulama_suresi_saat>24+1e-9:raise ValueError('Çakışmayan günlük dozaj süreleri 24 saati aşamaz.')
    equivalent=p.su_hacmi_m3*p.uygulama_dozu_mg_l/1000
    fraction=p.aktif_kutle_yuzde/100
    product=equivalent/fraction if p.miktar_temeli=='aktif' else equivalent
    litres=product/p.yogunluk_kg_l
    daily=product*p.gunluk_uygulama;daily_l=litres*p.gunluk_uygulama
    stock=daily*p.stok_gunu*(1+p.stok_rezerv_yuzde/100)
    pump=litres/p.uygulama_suresi_saat if p.gunluk_uygulama else 0
    warnings=['Tek ürün için doğrulanmış doz dönüşümüdür; pH reçetesi veya dezenfeksiyon uygunluk onayı değildir. Farklı kimyasalları, özellikle asit ve kloru karıştırmayın.']
    if p.uygulama_dozu_mg_l==0:warnings.append('Doz girilmedi; ürün kullanımı önerilmedi.')
    if pump>p.dogrulanmis_pompa_l_saat:warnings.append('Girilen karşı basınçtaki pompa kapasitesi yetersiz.')
    stock_l=stock/p.yogunluk_kg_l
    if stock_l>p.kullanilabilir_tank_l:warnings.append('Kullanılabilir tank hacmi stok planına yetmiyor.')
    if p.calisma_modu=='cihaz':warnings.append('Cihaz seçeneği bağlantı bekliyor: bu sürüm sensör okumaz ve dozaj komutu göndermez. Protokol, kalibrasyon, akış kilidi ve arıza güvenliği doğrulanmadan etkinleştirilemez.')
    return dict(urun=p.urun_adi,analiz_referansi=p.analiz_referansi,etiket_referansi=p.etiket_referansi,
        uygulanan_su_hacmi_m3=p.su_hacmi_m3,tek_uygulama_aktif_kg=product*fraction,
        tek_uygulama_urun_kg=product,tek_uygulama_urun_l=litres,gunluk_urun_kg=daily,
        gunluk_urun_l=daily_l,stok_urun_kg=stock,stok_urun_l=stock_l,
        gerekli_pompa_l_saat=pump,pompa_acigi_l_saat=max(0,pump-p.dogrulanmis_pompa_l_saat),
        tank_acigi_l=max(0,stock_l-p.kullanilabilir_tank_l),
        cihaz_durumu={'secili_mod':p.calisma_modu,'marka_model':p.cihaz_markasi_modeli,'protokol':p.cihaz_protokolu,'etkin':False,'gonderilen_komut':0},
        hesap_adimlari=[{'asama':'Miktar','formul':'V[m³] × doğrulanmış doz[mg/L] / 1000','deger':equivalent,'birim':'kg'},
            {'asama':'Ürün kütlesi','formul':'aktif bazda m/(aktif yüzde/100); ürün bazda m','deger':product,'birim':'kg'},
            {'asama':'Ürün hacmi','formul':'ürün kg / yoğunluk kg/L','deger':litres,'birim':'L'},
            {'asama':'Pompa','formul':'tek uygulama L / uygulama saati (günlük tekrar >0)','deger':pump,'birim':'L/h'},
            {'asama':'Stok','formul':'günlük ürün × gün × (1+rezerv/100)','deger':stock_l,'birim':'L'}],uyarilar=warnings)

def project(proje:HavuzProjesi,dogrulanmis_doz:VerifiedDose|None=None):
    from core.engines.havuz_motoru import HavuzMotoru
    from backend.app.registry import clean
    if proje.kimyasal is not None:raise ValueError('Eski pH reçetesi yerine doğrulanmış ürün dozu alanını kullanın.')
    result=HavuzMotoru().havuz_projesi_hesapla(proje)
    output=clean(result)
    if dogrulanmis_doz is not None:
        data=dogrulanmis_doz.model_dump()
        if result.havuz_hacmi_sonuc:data['su_hacmi_m3']=result.havuz_hacmi_sonuc.su_hacmi_m3
        output['dogrulanmis_doz_sonuc']=calculate(VerifiedDose.model_validate(data))
    return output
