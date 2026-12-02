"""İzinli hesaplar, tip doğrulaması ve web form şemaları."""
import inspect, importlib, json, math, dataclasses, enum, typing,threading
from pathlib import Path
from pydantic import BaseModel,create_model, ConfigDict, TypeAdapter
from fastapi.encoders import jsonable_encoder

TABS={0:'Proje Künyesi',1:'U Değeri / Isıl Performans',2:'Isı Kaybı',3:'Isı Kazancı',4:'Havalandırma',5:'Klima Santrali',6:'Isıtma',7:'Soğutma',8:'Havuz',9:'Sıhhi Tesisat',10:'Yangın',11:'Buhar',12:'Raporlama',13:'Enerji Simülasyonu',14:'PDF Denetimi',15:'DXF Denetimi',16:'Hakediş & Keşif',17:'Yapay Zeka Asistanı',18:'Proje Panosu',19:'BIM Model ve Hesap Bağlantısı',20:'Aydınlatma'}
ITEMS={}
ERRORS=[]

class SogutmaDevresi(BaseModel):
    aciklama:str='Fancoil devresi'
    q:float=5000
    dn:typing.Literal['DN15','DN20','DN25','DN32','DN40','DN50','DN65','DN80','DN100']='DN25'
    l:float=20
    dirsek:int=4
    tbag:int=2
    cihaz_kayip_kpa:float=20

class VrfZona(BaseModel):
    ad:str='Oda 1'
    alan_m2:float=25
    sogutma:float=5
    isitma:float=6
    ic_unite_adet:int=1
    tip:typing.Literal['Kaset Tip (4 Yönlü)','Kaset Tip (2 Yönlü)','Duvar Tipi','Gizli Tavan (Düşük Statik)','Gizli Tavan (Orta Statik)','Yer Tipi (Konsol)','Tavan Tipi (Serbest Üfleme)']='Kaset Tip (4 Yönlü)'

class Filtre(BaseModel):
    tip:str='G4'
    basinc_kaybi:float=75

def clean(v):
    if dataclasses.is_dataclass(v): return {f.name:clean(getattr(v,f.name)) for f in dataclasses.fields(v)}
    if isinstance(v,enum.Enum): return v.value
    if isinstance(v,dict): return {str(k):clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple,set)): return [clean(x) for x in v]
    if isinstance(v,float) and not math.isfinite(v): return None
    if hasattr(v,'model_dump'): return clean(v.model_dump())
    if hasattr(v,'to_dict'): return clean(v.to_dict())
    return jsonable_encoder(v)

def clean_input(v):
    if dataclasses.is_dataclass(v):return {f.name:clean_input(getattr(v,f.name)) for f in dataclasses.fields(v) if f.init}
    if isinstance(v,enum.Enum):return v.value
    if isinstance(v,BaseModel):return {name:clean_input(getattr(v,name)) for name in type(v).model_fields}
    if isinstance(v,dict):return {str(k):clean_input(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [clean_input(x) for x in v]
    return v

def title(s):
    return s.replace('harici_','').replace('_hesapla','').replace('_hesabi','').replace('_',' ').strip().capitalize()

def add(key,tab,label,fn,example=None,description=''):
    # Bazı eski motorlarda dönüş tipi yalnızca belge amaçlı ve import edilmemiş.
    # Form için yalnızca girdi türlerini çözümle.
    hints={k:(eval(v,fn.__globals__) if isinstance(v,str) else v)
           for k,v in inspect.get_annotations(fn).items() if k!='return'}
    fields={}
    for name,p in inspect.signature(fn).parameters.items():
        if name in ['self','cls']: continue
        hint=hints.get(name,typing.Any)
        if p.default is None:hint=typing.Optional[hint]
        fields[name]=(hint,... if p.default is inspect.Parameter.empty else p.default)
    if 'devruler' in fields:fields['devruler']=(list[SogutmaDevresi],[SogutmaDevresi()])
    if 'zonalar' in fields:fields['zonalar']=(list[VrfZona],[VrfZona()])
    if 'filtreler' in fields:fields['filtreler']=(list[Filtre],[])
    model=create_model('Input_'+key.replace('-','_'),__config__=ConfigDict(extra='forbid',allow_inf_nan=False),**fields)
    ITEMS[key]={'tab':tab,'label':label,'fn':fn,'model':model,'example':example,'description':description,'lock':threading.RLock()}

def load():
    if ITEMS: return
    from .calculations import heating,loads
    from .calculations.baca import BacaWeb
    add('isi-kaybi',2,'Mahal ısı kaybı',loads.isi_kaybi)
    add('isi-kazanci',3,'Saatlik RTS ısı kazancı',loads.isi_kazanci)
    add('mahal-havalandirma',4,'Mahal taze hava, egzoz ve duman debileri',loads.mahal_havalandirma)
    for key,label,name in [('kazan','Kazan seçimi','kazan'),('radyator','Radyatör seçimi','radyator'),('genlesme','Genleşme tankı','genlesme'),('isi-pompasi','Isı pompası','isi_pompasi'),('boru','Isıtma boru çapı','boru_hesabi'),('dogalgaz','Doğalgaz boru çapı','dogalgaz'),('akumulasyon','Akümülasyon tankı','akumulasyon'),('boyler','Boyler seçimi','boyler'),('esanjör','Isı değiştirici','isi_degistirici'),('denge','Hidrolik denge','hidrolik_denge'),('baglanti','Radyatör bağlantı detayları','radyator_baglanti')]:
        add(key,6,label,getattr(heating,name))
    add('baca',6,'Baca termal ve basınç hesabı',BacaWeb().hesapla)
    manifest=json.loads(Path(__file__).with_name('calculations').joinpath('manifest.json').read_text(encoding='utf8'))
    for m in manifest:
        try:
            cls=getattr(importlib.import_module('.calculations.'+m['module'],__package__),m['class'])
            fn=getattr(cls(),m['method'])
            tab=6 if m['source'].startswith('isitma/') else 5 if 'klima_santrali' in m['module'] else 7
            add(m['method'],tab,title(m['method']),fn)
        except Exception as e: ERRORS.append({'module':m['module'],'error':str(e)})
    specs=[(8,'havuz_motoru','HavuzMotoru'),(9,'sihhi_motoru','SihhiMotoru'),(10,'yangin_motoru','YanginMotoru'),(11,'buhar_motoru','BuharMotoru')]
    for tab,module,clsname in specs:
        try:
            motor=getattr(importlib.import_module('core.engines.'+module),clsname)()
            for name,fn in inspect.getmembers(motor,inspect.ismethod):
                if name.endswith('_hesapla'):
                    add(module+'-'+name,tab,title(name),fn)
        except Exception as e: ERRORS.append({'module':module,'error':str(e)})
    try:
        from core.engines.havalandirma_motoru import HavalandirmaMotoru
        motor=HavalandirmaMotoru()
        for name,method in [
            ('hesapla_v6','hesapla_v6'),('kanal_boyutlandir','kanal_boyutlandir'),('fan_sec','fan_sec'),
            ('menfez_sec','menfez_sec'),('basinclandirma_merdiven','basinclandirma_merdiven_detayli'),
            ('basinclandirma_asansor','basinclandirma_asansor_detayli'),
            ('siginak_havalandirma','siginak_havalandirma_detayli'),
            ('siginak_taze_hava','siginak_taze_hava'),
            ('otopark_havalandirma','otopark_havalandirma_detayli'),
            ('duman_kontrolu','duman_kontrolu'),('psikrometri','psikrometri'),
        ]:
            add('hava-'+name,4,title(name),getattr(motor,method))
        from core.engines.yardimci_hesap_motoru import YardimciHesapMotoru
        yardimci=YardimciHesapMotoru()
        add('hava-fan_akustik',4,'Fan akustik ve NC değeri',yardimci.fan_akustik_hesapla,
            description='Fan gücü, debi ve basıncından LwA/NC tahmini, hedef dB için susturucu uzunluğu.')
        add('hava-kanal_surtunme',4,'Kanal sürtünme kaybı · Darcy-Weisbach',yardimci.kanal_surtunme_hesapla,
            description='Malzeme pürüzlülüğü, Reynolds ve sürtünme katsayısı ile tek segment basınç kaybı.')
        add('hava-ashrae_62_1',4,'ASHRAE 62.1 Rp/Ra taze hava',yardimci.ashrae_62_1_taze_hava,
            description='ASHRAE 62.1-2019 Tablo 6-1 kişi ve alan bazlı taze hava debisi.')
        add('sihhi-su_boru_kaybi',9,'Su borusu basınç kaybı',yardimci.su_boru_kaybi_hesapla,
            description='Hazen-Williams veya Darcy-Weisbach ile su borusu kaybı ve önerilen çap.')
        add('yangin-sprinkler_uzak_alan',10,'Sprinkler uzak alan hidroliği',yardimci.sprinkler_uzak_alan_hesapla,
            description='NFPA 13 uzak alan için sprinkler debisi, boru kaybı ve toplam basınç ihtiyacı (basitleştirilmiş).')
        from core.engines.klima_santrali_motoru import KlimaSantraliMotoru
        add('ahu-hucre',5,'Hücre tabanlı klima santrali',KlimaSantraliMotoru().hesapla)
    except Exception as e: ERRORS.append({'module':'havalandirma/ahu','error':str(e)})
    for module,clsname,tab,methods in [
        ('bom_motoru','BOMMotoru',4,['hesapla']),('esp_motoru','ESPMotoru',4,['hesapla']),
        ('ses_motoru','SesMotoru',4,['hesapla']),('yalitim_motoru','YalitimMotoru',4,['hesapla','yogusma_kontrolu']),
        ('sartname_motoru','SartnameMotoru',4,['kontrol']),('ahu_model_secim_motoru','AhuModelSecimMotoru',5,['sec']),
        ('peyzaj_hidrofor_motoru','PeyzajHidroforMotoru',9,['hesapla','sprinkler_yogunluk']),
        ('vrv_secim_motoru','VrvSecimMotoru',7,['hesapla']),('vrv_boru_motoru','VrvBoruMotoru',7,['hesapla']),
        ('vrv_sarj_motoru','VrvSarjMotoru',7,['hesapla']),('vrv_kapasite_motoru','VrvKapasiteMotoru',7,['hesapla']),
        ('vrv_enerji_motoru','VrvEnerjiMotoru',7,['hesapla']),('vrv_refnet_motoru','VrvRefnetMotoru',7,['hesapla']),
        ('vrv_yag_motoru','VrvYagMotoru',7,['hesapla']),('vrv_ses_motoru','VrvSesMotoru',7,['hesapla'])]:
        try:
            motor=getattr(importlib.import_module('core.engines.'+module),clsname)()
            for method in methods:add(module+'-'+method,tab,title(module.replace('_motoru',''))+' · '+title(method),getattr(motor,method))
        except Exception as e:ERRORS.append({'module':module,'error':str(e)})
    try:
        from .calculations import konfor,aydinlatma,kanal_agi,dinamik_enerji
        add('konfor-pmv_ppd',3,'PMV/PPD konfor (ISO 7730)',konfor.pmv_ppd_hesapla,
            description='Hava sıcaklığı, nem, hava hızı, giysi ve aktiviteye göre PMV/PPD, DR ve kategori (A/B/C).')
        add('aydinlatma-lumen',20,'Aydınlatma lümen yöntemi (EN 12464-1)',aydinlatma.lumen_yontemi,
            description='Oda endeksi ve bakım faktörüyle armatür adedi, sağlanan aydınlık düzeyi ve güç yoğunluğu.')
        add('hava-paralel_dal',4,'Paralel kanal dalı dengeleme (Hardy-Cross)',kanal_agi.paralel_dal_dengeleme,
            description='Paralel dallarda Newton-Raphson akış dağılımı, damper ihtiyacı ve fan çalışma noktası.')
        add('enerji-saatlik_5r1c',13,'Saatlik enerji simülasyonu (ISO 52016-1 5R1C)',dinamik_enerji.saatlik_enerji,
            description='Saatlik 5R1C modeliyle yıllık ısıtma/soğutma enerjisi, tepe yükler ve aylık dağılım.')
    except Exception as e:ERRORS.append({'module':'konfor/aydinlatma/kanal/enerji','error':str(e)})
    try:
        from .calculations.peyzaj import hesapla_denetimli
        mevcut=ITEMS['peyzaj_hidrofor_motoru-hesapla']
        add('peyzaj_hidrofor_motoru-hesapla',mevcut['tab'],mevcut['label'],hesapla_denetimli,
            description='Peyzaj hidroforu + peyzaj_dogrulama denetim kuralları (hız, basınç, infiltrasyon, geri akış, depo).')
    except Exception as e:ERRORS.append({'module':'peyzaj_dogrulama','error':str(e)})
    from .calculations.extras import kesif,enerji
    from .calculations.hourly import enerji_saatlik
    add('kesif',16,'Metraj, keşif ve dönem hakedişi',kesif)
    from .quantity_takeoff import summarize
    add('metraj',16,'DXF / IFC kaynaklı miktar özeti',summarize)
    add('enerji',13,'Yıllık enerji ve maliyet karşılaştırması',enerji)
    add('enerji-saatlik',13,'8760 saatlik enerji profili ve pik yükler',enerji_saatlik)
    from .calculations import exact_heating
    from .calculations.detailed_hydraulics import boru
    add('boru',6,'Isıtma boru çapı · ayrıntılı hidrolik hesap',boru)
    manifest=json.loads(Path(__file__).with_name('calculations').joinpath('exact_manifest.json').read_text(encoding='utf8'))
    for m in manifest:
        old=ITEMS[m['key']]
        add(m['key'],6,old['label'],getattr(exact_heating,m['cls'])().hesapla,description='Masaüstü hesap bloğundan aktarıldı; ara işlemler ve teknik rapor dahildir.')
    from .calculations.vrf_design import vrf_tasarim
    add('vrf-tasarim',7,'VRF kat / blok tasarımı · tüm hesap aşamaları',vrf_tasarim)
    from .calculations.verified_pool_dosing import calculate as verified_dose,project as verified_pool_project
    add('havuz-dogrulanmis-doz',8,'Analiz / etiket doğrulanmış ürün miktarı ve pompa hesabı',verified_dose)
    add('havuz_motoru-havuz_projesi_hesapla',8,'Havuz proje akışı · doğrulanmış kimyasal doz seçeneği',verified_pool_project)

def schema(key):
    item=ITEMS[key]; s=item['model'].model_json_schema()
    example=item['example'] or example_for(s,s)
    options={}
    if key=='radyator':
        from .calculations.exact_heating import RADYATOR_MENDISLIK_DATA
        options['tip']=list(RADYATOR_MENDISLIK_DATA)
        example['tip']=options['tip'][0]
    if key=='isi-pompasi':
        from .calculations.exact_heating import YAPI_TURU_STANDARTLARI
        options['yapi_turu']=list(YAPI_TURU_STANDARTLARI)
        options['kaynak_tipi']=['Hava-Su (Dış Hava Kaynaklı)','Su-Su (Su Kaynaklı)','Toprak-Su (Toprak Kaynaklı)']
    if key=='baglanti':
        from .calculations.exact_heating import RadyatorBaglantiDetaylariFrameWeb
        options.update(baglanti_tip=['Çapraz Bağlantı','Aynı Taraf Bağlantı','Alttan Bağlantı'],baglanti_dn=list(RadyatorBaglantiDetaylariFrameWeb.DN_IC_CAP),kolon_dn=list(RadyatorBaglantiDetaylariFrameWeb.DN_IC_CAP))
    if key=='genlesme':
        from .calculations.heating import CAT
        options['antifriz']=list(next(iter(CAT['GENLESME_TABLOSU'].values())))
    if key=='enerji-saatlik':
        s.setdefault('properties',{}).setdefault('isitma_kaynagi',{})['enum']=['gaz','isi pompasi','elektrik']
        example['isitma_kaynagi']='gaz'
        try:
            from data.references import u_referans
            cities=sorted(u_referans.sehirleri_getir())
            s.setdefault('properties',{}).setdefault('sehir',{})['enum']=cities
            example['sehir']='İSTANBUL' if 'İSTANBUL' in cities else (cities[0] if cities else 'İSTANBUL')
        except Exception:
            pass
    if key in ('hava-siginak_taze_hava','hava-siginak_havalandirma'):
        from core.engines.havalandirma_motoru import FILTRE_KAYIP
        options['filtre']=list(FILTRE_KAYIP)
    if key=='hava-otopark_havalandirma':options['sistem_tipi']=['kanal','jet_fan']
    if key=='hava-fan_akustik':options['fan_tipi']=['Radyal','Aksiyel']
    if key=='hava-kanal_surtunme':
        from core.services.duct_friction_calculator import DuctFrictionCalculator
        options['malzeme']=list(DuctFrictionCalculator.PURUZLULUK)
    if key=='sihhi-su_boru_kaybi':
        from core.services.water_pipe_calculator import WaterPipeCalculator
        options['malzeme']=list(WaterPipeCalculator().c_values)
        options['yontem']=['hazen_williams','darcy_weisbach']
    if key=='hava-ashrae_62_1':
        from data.references.ashrae_veritabani import ASHRAE_62_1
        options['mahal_tipi']=[name for name,row in ASHRAE_62_1.items() if row]
    for field,values in options.items():
        if field in s.get('properties',{}):s['properties'][field]['enum']=values
    if key=='harici_sogutma_kulesi_hesapla':example['hava_debi']=250000
    if key=='ahu_model_secim_motoru-sec':example.update(firma='Fanmak',debi_m3h=5000)
    if key=='peyzaj_hidrofor_motoru-hesapla':
        from data.references.peyzaj_katalog import SPRINKLER_KATALOGU
        code=next(iter(SPRINKLER_KATALOGU))
        example.update(bitkiler=[dict(bitki_tipi='cim',alan_m2=200,donem='mid',sira_no=1)],zonlar=[dict(zon_no=1,bitki_tipi='cim',alan_m2=200,sprinkler_kod=code,sprinkler_adet=4,sprinkler_arasi_m=6,sira_arasi_m=6,kritik_hat_uzunluk_m=30,kot_farki_m=2)])
    if key=='ahu-hucre':
        from core.models.klima_santrali import KlimaSantrali,HucreTipi
        ks=KlimaSantrali(tag='KS-01',q_isitma_w=25000,q_duyulur_w=15000)
        for tip in [HucreTipi.FILTRE,HucreTipi.ON_ISITICI,HucreTipi.FAN]:ks.hucre_ekle(tip)
        example={'ks':clean(ks)}
    if key=='metraj':
        example={'kalemler':[{'kaynak_id':'elle-1','grup':'Doğrulanacak örnek',
            'aciklama':'Elle girilen uzunluk','birim':'m','miktar':1}], 'dosya':'','sha256':''}
    if key=='vrf-tasarim':
        from core.models.vrv import VrvSistemi,ZonGrubu,Zona,DugumTipi
        root=ZonGrubu(ad='A Blok',tip=DugumTipi.BLOK)
        for floor_no in [1,2]:
            floor=ZonGrubu(ad=f'Kat {floor_no}',tip=DugumTipi.KAT)
            for room_no in [1,2]:floor.zonalar.append(Zona(ad=f'Kat {floor_no} · Oda {room_no}',alan_m2=25,hacim_m3=75,sogutma_yuku_kw=5,isitma_yuku_kw=6))
            root.alt_gruplar.append(floor)
        example['sistem']=VrvSistemi(proje_adi='VRF Kat Projesi',kok_grup=root).to_dict()
    if key=='havuz_motoru-havuz_projesi_hesapla':
        from core.models.havuz import (HavuzProjesi,HavuzHacmiGirdi,HavuzSuDengesiGirdi,
            HavuzSirkulasyonGirdi,HavuzFiltrasyonGirdi,HavuzIsiKaybiGirdi,HavuzIsitmaGirdi,
            HavuzPompaGirdi,HavuzBoruGirdi,HavuzNemAlmaGirdi)
        # A project form must contain actual stages. Chemical recipes are not
        # inferred from pH readings or enabled through a project example.
        example={'proje':clean(HavuzProjesi(havuz_hacmi=HavuzHacmiGirdi(),
            su_dengesi=HavuzSuDengesiGirdi(),sirkulasyon=HavuzSirkulasyonGirdi(),
            filtrasyon=HavuzFiltrasyonGirdi(),isi_kaybi=HavuzIsiKaybiGirdi(),
            isitma=HavuzIsitmaGirdi(),pompa=HavuzPompaGirdi(),boru=HavuzBoruGirdi(),
            nem_alma=HavuzNemAlmaGirdi()))}
        from .calculations.verified_pool_dosing import VerifiedDose
        example['dogrulanmis_doz']=VerifiedDose().model_dump()
    if key=='yangin_motoru-yangin_projesi_hesapla':
        from core.models.yangin import (YanginProjesi,HidrantGirdi,SprinklerGirdi,
            AlgilamaGirdi,DamperGirdi,DolapGirdi,HidrolikGirdi,PompaGirdi,DepoGirdi,BoruCapiGirdi)
        example={'proje':clean(YanginProjesi(hidrant=HidrantGirdi(),sprinkler=SprinklerGirdi(),
            algilama=AlgilamaGirdi(),damper=DamperGirdi(),dolap=DolapGirdi(),
            hidrolik=HidrolikGirdi(),pompa=PompaGirdi(),depo=DepoGirdi(),boru_capi=BoruCapiGirdi()))}
    if 'sistem' in s.get('properties',{}) and 'KanalSistemi' in str(s['properties']['sistem']):
        from core.models.havalandirma import KanalSistemi,KanalSegmenti,KesitTipi
        system=KanalSistemi()
        system.segmentler=[KanalSegmenti(no=1,uzunluk_m=8,debi_m3h=1000,kesit_tipi=KesitTipi.YUVARLAK,cap_mm=300),KanalSegmenti(no=2,uzunluk_m=5,debi_m3h=600,kesit_tipi=KesitTipi.YUVARLAK,cap_mm=250,dal_kaynagi=1),KanalSegmenti(no=3,uzunluk_m=4,debi_m3h=400,kesit_tipi=KesitTipi.YUVARLAK,cap_mm=200,dal_kaynagi=1,z_bitis_m=1.5)]
        example['sistem']=clean(system.to_dict())
    return dict(key=key,tab=item['tab'],label=item['label'],description=item['description'],schema=s,example=example)

def example_for(s,root,depth=0):
    if depth>9:return None
    if '$ref' in s: return example_for(root['$defs'][s['$ref'].split('/')[-1]],root,depth+1)
    if 'default' in s: return s['default']
    if 'enum' in s:return s['enum'][0]
    if 'anyOf' in s:return example_for(next((a for a in s['anyOf'] if a.get('type')!='null'),s['anyOf'][0]),root,depth+1)
    t=s.get('type')
    if t=='object' or 'properties' in s: return {k:example_for(v,root,depth+1) for k,v in s.get('properties',{}).items()}
    if t=='array':return []
    if t=='boolean':return False
    if t in ['number','integer']:return max(s.get('minimum',0),s.get('exclusiveMinimum',0)+1)
    return ''

def calculate(key,payload):
    from .mek_pilot import require_module
    require_module(key)
    item=ITEMS[key]; req=item['model'].model_validate(payload)
    # Keep typed nested dataclasses and enums for the original engineering engines.
    kwargs={name:getattr(req,name) for name in item['model'].model_fields}
    project_stages={
        'havuz_motoru-havuz_projesi_hesapla':('havuz_hacmi','su_dengesi','sirkulasyon','filtrasyon',
            'isi_kaybi','isitma','kimyasal','pompa','boru','nem_alma','sus_fiskiye','buhar_entegrasyon'),
        'yangin_motoru-yangin_projesi_hesapla':('hidrant','sprinkler','algilama','damper','dolap',
            'hidrolik','pompa','gazli','depo','boru_capi'),
    }
    if key in project_stages:
        project=kwargs['proje']
        if not any(getattr(project,name,None) is not None for name in project_stages[key]):
            raise ValueError('En az bir proje alt modülü seçilmeli ve girdileri doldurulmalıdır.')
        if key=='havuz_motoru-havuz_projesi_hesapla' and project.kimyasal is not None:
            require_module('havuz_motoru-havuz_kimyasal_hesapla')
        # Imported projects can contain historical outputs. Recalculate only
        # selected stages; never return a deactivated stage's old result.
        for field in dataclasses.fields(project):
            if field.name.endswith('_sonuc'):setattr(project,field.name,None)
    if 'sistem' in kwargs and type(kwargs['sistem']).__name__=='KanalSistemi':
        segments=kwargs['sistem'].segmentler
        numbers=[s.no for s in segments]
        if len(set(numbers))!=len(numbers):raise ValueError('Kanal bölüm numaraları benzersiz olmalıdır.')
        parents={s.no:(s.dal_kaynagi if s.dal_kaynagi is not None else segments[i-1].no if i else None) for i,s in enumerate(segments)}
        for number,parent in parents.items():
            if parent is not None and parent not in parents:raise ValueError(f'B{number}: kaynak bölüm bulunamadı.')
            visited=set();node=number
            while node is not None:
                if node in visited:raise ValueError('Kanal ağında döngü oluşturulamaz.')
                visited.add(node);node=parents.get(node)
    positive_names={'isi_yuku_w','isi_yuku_kw','yuk_w','guc_kw','Q_kw','Q_kW','vs_litre','q_kw','dt_k','v_max_ms','adet','tank_adedi','tank_sayisi','kat_adedi','sure_saat','debi_sicak_m3h','debi_soguk_m3h','u_w_m2k'}
    def validate(value,name=''):
        if isinstance(value,(int,float)) and not isinstance(value,bool):
            if not math.isfinite(value):raise ValueError(f'{name}: sonlu bir sayı girilmelidir.')
            if name in positive_names and value<=0:raise ValueError(f'{name}: sıfırdan büyük olmalıdır.')
        elif isinstance(value,dict):
            for k,v in value.items():validate(v,k)
        elif isinstance(value,list):
            for v in value:validate(v,name)
        elif dataclasses.is_dataclass(value):validate(dataclasses.asdict(value))
        elif hasattr(value,'model_dump'):validate(value.model_dump())
    validate(kwargs)
    for name in ['devruler','zonalar','filtreler']:
        if name in kwargs:kwargs[name]=[x.model_dump() for x in kwargs[name]]
    with item['lock']:
        result=clean(item['fn'](**kwargs))
        if key=='hava-hesapla_v6' and isinstance(result,dict):
            for node_id,point in payload.get('sistem',{}).get('dugumler',{}).items():
                node=kwargs['sistem'].dugumler.get(node_id)
                if node is not None:
                    node.x=float(point.get('x',0));node.y=float(point.get('y',0));node.z=float(point.get('z',0))
            result['sistem']=clean(kwargs['sistem'])
            result['kanal_bolumleri']=[clean(x) for x in kwargs['sistem'].segmentler]
    if isinstance(result,dict) and result.get('basarili') is False: raise ValueError(result.get('hata','Hesap yapılamadı.'))
    if result is None: raise ValueError('Hesap motoru sonuç üretmedi.')
    return result
