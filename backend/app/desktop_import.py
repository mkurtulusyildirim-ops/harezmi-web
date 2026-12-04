"""Masaüstü JSON yapısını kayıpsız korur ve web girdilerine açıkça eşler."""


def to_desktop(project):
    """Web projesini masaüstü ``proje_kunyesi``/mahal yapısına çevirir."""
    data = project.get("data", {}) or {}
    kunye = data.get("kunye", {}) or {}
    lib = data.get("u_kutuphane", {}) or {}
    proje_kunyesi = {
        "kurumsal_proje_adi": project.get("name") or kunye.get("proje_adi") or "Proje",
        "proje_adi": project.get("name"),
        "sehir": kunye.get("sehir") or "İSTANBUL",
        "ilce": kunye.get("ilce", ""), "mahalle": kunye.get("mahalle", ""),
        "ada_parsel": kunye.get("ada_parsel", ""), "blok": kunye.get("blok", ""),
        "bina_tipi": kunye.get("bina_tipi", ""), "yukseklik": kunye.get("bina_yukseklik_m"),
        "genislik": kunye.get("bina_genisligi_m"), "kat_sayisi": kunye.get("kat_sayisi", 1),
        "toplam_insaat_alani_m2": kunye.get("toplam_alan_m2"),
        "dis_sicaklik_td": kunye.get("dis_sicaklik_td"),
    }
    bilesenler = {}
    detaylar = {}
    for code, value in (lib.get("bilesenler") or {}).items():
        if isinstance(value, dict):
            bilesenler[code] = value.get("u_val", value.get("u", value.get("U", 0)))
            detaylar[code] = {
                "bilesen_tipi": value.get("bilesen_tipi", "Dış Duvar"),
                "katmanlar": [
                    {"kod": layer.get("kod", ""), "d_cm": layer.get("d_cm", 0), "lamda": layer.get("lamda", 0)}
                    for layer in (value.get("katmanlar") or [])
                ],
                "psi": value.get("psi", 0), "chi": value.get("chi", 0),
                "bridge_length": value.get("bridge_len", 0), "bridge_count": value.get("bridge_cnt", 0),
            }
        else:
            bilesenler[code] = value
            detaylar[code] = {"bilesen_tipi": "Dış Duvar", "katmanlar": []}
    mahaller = {}
    for room in data.get("mahaller", []) or []:
        inputs = room.get("isi_kaybi_girdisi") or {}
        elements = []
        for element in inputs.get("elemanlar", []) or []:
            elements.append({
                "kod": element.get("kod") or element.get("ad", ""),
                "yon": element.get("yon", "-"), "l": element.get("uzunluk_m", 0),
                "h": element.get("eleman_yukseklik_m", 0), "alan": element.get("alan_m2", 0),
                "adet": element.get("adet", 1), "bosluk": element.get("bosluk_m2", 0),
                "fuga": element.get("fuga_m", 0), "u": element.get("u_w_m2k", 0),
                "dt_manuel": element.get("dt_manuel"), "psi": element.get("psi_w_mk", 0),
                "chi": element.get("chi_w_k", 0), "psi_uzunluk": element.get("isi_koprusu_uzunluk_m", 0),
                "chi_adet": element.get("isi_koprusu_adet", 0), "zemin_temasli": element.get("zemin_temasli", False),
                "shgc": element.get("shgc", 0.42),
            })
        summary = room.get("son_isi-kaybi") or {}
        mahaller[room.get("ad", "Mahal")] = {
            "metadata": {"kat_adi": room.get("kat", ""), "ti": inputs.get("ic_sicaklik_c", 20),
                         "isitilmayan_hacim": inputs.get("isitilmayan_hacim", False)},
            "alan": room.get("alan_m2", 0), "yukseklik": room.get("yukseklik_m", 3),
            "elemanlar": elements,
            "hesap_ozeti": {"toplam_isi": summary.get("toplam_w", 0) if isinstance(summary, dict) else 0},
        }
    return {
        "proje_adi": project.get("name") or "Proje",
        "proje_kunyesi": proje_kunyesi,
        "bilesenler": bilesenler,
        "detaylar": detaylar,
        "saydamlar": lib.get("saydamlar") or {},
        "mahaller": mahaller,
        "aktarim_notu": "Harezmi MEP projesinden masaüstü JSON biçimine aktarıldı.",
    }


def normalize(data):
    from data.references import u_referans
    kunye={**data.get('proje_tanimi',{}),**data.get('proje_kunyesi',{}),**data.get('proje_bilgileri',{})}
    if not kunye and 'mahaller' not in data:kunye=dict(data)
    kunye['toplam_alan_m2']=kunye.get('toplam_insaat_alani_m2',kunye.get('toplam_alan_m2',0))
    kunye['bina_yuksekligi_m']=kunye.get('yukseklik',0)
    name=data.get('proje_adi') or kunye.get('kurumsal_proje_adi') or data.get('name') or 'Masaüstü projesi'
    city=kunye.get('sehir','İSTANBUL');td=kunye.get('dis_sicaklik_td')
    if td is None:td=u_referans.td_getir(city)
    if td is None:td=-3
    lib={'bilesenler':{},'saydamlar':data.get('saydamlar',{})}
    for code,value in data.get('bilesenler',{}).items():
        detail=data.get('detaylar',{}).get(code,{})
        layers=[]
        for layer in detail.get('katmanlar',[]):
            layers.append(dict(kod=layer.get('kod',''),d_cm=float(layer.get('d_cm',layer.get('d',0))),lamda=float(layer.get('lamda',0)),hafif_harc=bool(layer.get('hafif_harç',False)),kuvars_kumu=bool(layer.get('kuvars_kumu',False))))
        lib['bilesenler'][code]=dict(proje_adi=str(name),sehir=city,bilesen_tipi=detail.get('bilesen_tipi','Dış Duvar'),kod=code,katmanlar=layers,u_val=value if isinstance(value,(int,float)) else value.get('u_val',value.get('u',0)),ri=.13,rd=.04,psi=float(detail.get('psi',0)),chi=float(detail.get('chi',0)),bridge_len=float(detail.get('bridge_length',0)),bridge_cnt=int(float(detail.get('bridge_count',0))),ti=20,rhi=50,rhe=80,saydamlar=[])
    rooms=[]
    directions={'Kuzey':'K','Kuzeydoğu':'KD','Doğu':'D','Güneydoğu':'GD','Güney':'G','Güneybatı':'GB','Batı':'B','Kuzeybatı':'KB','Yatay':'Yatay','Toprak':'Toprak','-':'-'}
    rawrooms=data.get('mahaller',{})
    entries=rawrooms.items() if isinstance(rawrooms,dict) else [(r.get('ad','Mahal'),r) for r in rawrooms]
    for roomname,m in entries:
        md=m.get('metadata',{});elements=[]
        for e in m.get('elemanlar',[]):
            code=e.get('kod','');tip='Pencere' if code.startswith(('ÇP','P','CP')) else 'Çatı' if code.startswith(('TAV','CT','ÇT')) else 'Döşeme' if 'DÖ' in code else 'Duvar'
            elements.append(dict(ad=code,kod=code,tip=tip,yon=directions.get(e.get('yon'),e.get('yon','-')),alan_m2=float(e.get('alan',0)),u_w_m2k=float(e.get('u',.5)),uzunluk_m=float(e.get('l',0)),eleman_yukseklik_m=float(e.get('h',0)),adet=int(e.get('adet',1)),bosluk_m2=float(e.get('bosluk',0)),fuga_m=float(e.get('fuga',0)),dt_manuel=e.get('dt_manuel'),psi_w_mk=float(e.get('psi',0)),chi_w_k=float(e.get('chi',0)),isi_koprusu_uzunluk_m=float(e.get('psi_uzunluk',0)),isi_koprusu_adet=int(e.get('chi_adet',0)),zemin_temasli=bool(e.get('zemin_temasli',False)),shgc=float(e.get('shgc',.42))))
        h=float(m.get('yukseklik',3));area=float(m.get('alan',0))
        inputs=dict(mahal_adi=roomname,ic_sicaklik_c=float(md.get('ti',20)),dis_sicaklik_c=float(td),elemanlar=elements,mahal_alan_m2=area,yukseklik_m=h,isitilmayan_hacim=bool(md.get('isitilmayan_hacim',False)),hacim_sicaklik_farki_c=float(md.get('hacim_sicaklik_farki',5)),toplam_kat=int(kunye.get('kat_sayisi',1)))
        rooms.append(dict(ad=roomname,alan_m2=area,yukseklik_m=h,kat=str(md.get('kat_adi','')),kisi_sayisi=0,isi_kaybi_girdisi=inputs,masaustu_toplam_w=m.get('hesap_ozeti',{}).get('toplam_isi')))
    return str(name),dict(desktop_import=data,kunye=kunye,mahaller=rooms,u_kutuphane=lib,aktarim_notu='Künye, mahaller, yapı elemanları, katmanlar ve U değerleri eşlendi. Eski hesap toplamları özgün kayıtlardır; güncel form girdileriyle yeniden hesaplayabilirsiniz.')
