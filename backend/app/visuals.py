"""Grafikler yalnızca kayıtlı hesap girdileri/sonuçları üzerinden üretilir."""
import io,threading,math
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle,Circle,FancyArrowPatch
LOCK=threading.RLock()
COLORS=['#117c83','#c06938','#315d94','#a87826','#965b84','#6b8e45']

def chart(title,unit,labels,series,kind='bar'):
    return dict(title=title,unit=unit,labels=labels,series=[dict(label=k,data=v) for k,v in series],kind=kind)

def describe(key,inputs,result):
    r=result;out=[];diagrams=[];scene=False
    if not isinstance(r,dict):return dict(charts=[],diagrams=[],scene=False)
    if key=='isi-kaybi':
        rows=r.get('elemanlar',[])
        out.append(chart('Yapı elemanlarına göre ısı kaybı','W',[x['ad'] for x in rows],[('Zamsız',[x['q_zamsiz'] for x in rows]),('Nihai',[x['q_nihai'] for x in rows])]))
        out.append(chart('Isı ihtiyacının bileşenleri','W',['İletim (köprü dahil)','Havalandırma','Sızıntı','Komşu'],[('Isı kaybı',[r.get(k,0) for k in ['iletim_w','havalandirma_w','sizinti_w','komsu_w']])]))
    if key=='isi-kazanci':
        out.append(chart('24 saatlik yük bileşenleri ve RTS sonucu','W',list(range(24)),[(l,r.get(k,[0]*24)) for l,k in [('RTS toplam (emniyetli)','saatlik_w'),('Duvar iletimi','saatlik_duvar_w'),('Cam güneş kazancı','saatlik_gunes_w'),('İç yükler','saatlik_ic_yuk_w')]],'line'))
        out.append(chart('24 saatlik dış hava sıcaklığı','°C',list(range(24)),[('Dış hava',r.get('dis_sicaklik_saatlik_c',[]))],'line'))
        diagrams.append(dict(kind='psychro',title='Psikrometrik süreç: dış / oda / karışım / üfleme'))
    if key=='mahal-havalandirma':
        rows=r.get('mahaller',[])
        out.append(chart('Mahal bazlı taze hava ve egzoz debisi','m³/h',[x['mahal_adi'] for x in rows],[(label,[x[k] for x in rows]) for label,k in [('Taze hava','taze_toplam_m3h'),('Egzoz','toplam_egzoz_m3h'),('Duman','yangin_m3h')]]))
    if key=='ahu-hucre':
        rows=r.get('hucre_sonuclari',[])
        diagrams.extend([dict(kind='ahu',title='Masaüstü hücre şeması'),dict(kind='psychro',title='Yaz / kış psikrometrik süreçleri')])
        out.append(chart('Hücre bazlı basınç kayıpları','Pa',[x.get('etiket',x['tip']) for x in rows],[('Basınç kaybı',[x.get('basinc_kaybi_pa',0) for x in rows])]))
        out.append(chart('Batarya kapasiteleri','kW',['Soğutma duyulur','Soğutma gizli','Ön ısıtıcı','Son ısıtıcı'],[('Kapasite',[r.get(k,0)/1000 for k in ['q_sogutma_duyulur_w','q_sogutma_gizli_w','q_on_isitici_w','q_son_isitici_w']])]))
    if key in ['harici_vrf_hesapla','vrf-tasarim']:
        diagrams.extend([dict(kind='vrf-pipe',title='Masaüstü VRF borulama diyagramı'),dict(kind='vrf-wire',title='Masaüstü VRF kablolama diyagramı')])
        det=r.get('kapasite',{}).get('detaylar',[])
        if det:out.append(chart('Zona bazlı kapasite düzeltmesi','kW',[x['zona_adi'] for x in det],[('Nominal',[x['nominal_kw'] for x in det]),('Düzeltilmiş',[x['duzeltilmis_kw'] for x in det])]))
    if key=='genlesme':diagrams.append(dict(kind='expansion',title='Genleşme tankı ve basınç seviyeleri'))
    if key=='baca':diagrams.append(dict(kind='chimney',title='Baca geometrisi ve basınç bilançosu'))
    if key=='baglanti':diagrams.append(dict(kind='radiator',title='Radyatör / kolon bağlantı şeması'))
    if key in ['boru','denge']:
        rows=r.get('hatlar',[])
        if rows:
            for k,l,u in [('debi_m3h','Hat debileri','m³/h'),('hiz_ms','Hat hızları','m/s'),('kayip_mss','Hat basınç kayıpları','mSS')]:
                out.append(chart(l,u,[x.get('ad',str(i+1)) for i,x in enumerate(rows)],[(l,[x.get(k,0) for x in rows])]))
    if key=='hava-hesapla_v6':
        diagrams.extend([dict(kind='duct-plan',title='Kanal ağı ve dal bağlantıları'),dict(kind='duct-3d',title='Kanal kotları · şematik 3B görünüm')])
        out.append(chart('Kanal basınç kaybı bilançosu','Pa',['Sürtünme','Fittings','Cihaz','Menfez','Fleks'],[('Basınç kaybı',[r.get(k,0) for k in ['toplam_surtunme_pa','toplam_fitting_pa','toplam_cihaz_pa','toplam_menfez_pa','toplam_fleks_pa']])]))
        rows=r.get('kanal_bolumleri',[])
        scene=bool(rows or isinstance(inputs,dict) and (inputs.get('sistem') or {}).get('segmentler'))
        if rows:
            out.append(chart('Bölüm bazlı kanal hızı','m/s',[str(x['no']) for x in rows],[('Hesaplanan hız',[x.get('hesap_hiz',0) for x in rows])]))
    if key=='kesif':
        rows=r.get('kalemler',[])
        out.append(chart('Keşif ve dönem hakedişi','TL',[x['poz'] for x in rows],[('Sözleşme',[x['kesif_tl'] for x in rows]),('Önceki',[x['onceki_tl'] for x in rows]),('Bu dönem',[x['bu_donem_tl'] for x in rows])]))
    if key=='enerji':out.append(chart('Yıllık ısıtma maliyeti karşılaştırması','TL/yıl',['Kazan','Isı pompası'],[('Yıllık maliyet',[r['kazan_yillik_tl'],r['isi_pompasi_yillik_tl']])]))
    # Motorların aynı fiziksel birimdeki hesap sonuçlarını karşılaştır; üretici eğrisi uydurma.
    if not out:
        for suffix,unit in [('_kw','kW'),('_m3h','m³/h'),('_pa','Pa'),('_mbar','mbar')]:
            fields=[k for k,v in r.items() if k.lower().endswith(suffix) and isinstance(v,(float,int)) and not isinstance(v,bool)]
            if len(fields)>=2:out.append(chart('Hesap sonuçları · '+unit,unit,[k.replace('_',' ') for k in fields],[('Hesaplanan',[r[k] for k in fields])]))
    return dict(charts=out,diagrams=diagrams,scene=scene)

def _figure(title,w=10,h=5):
    fig=Figure(figsize=(w,h),dpi=140,facecolor='white');ax=fig.add_subplot(111)
    ax.set_title(title,color='#173e55',fontsize=12,pad=18);return fig,ax

def _png(fig):
    stream=io.BytesIO();fig.savefig(stream,format='png',bbox_inches='tight',facecolor='white');return stream.getvalue()

def render_chart(c):
    with LOCK:
        fig,ax=_figure(c['title']);series=c['series'];labels=c['labels']
        if c['kind']=='line':
            for i,s in enumerate(series):ax.plot(labels,s['data'],label=s['label'],color=COLORS[i%len(COLORS)],linewidth=1.8)
        else:
            width=.8/max(1,len(series))
            for i,s in enumerate(series):ax.bar([j-.4+width/2+i*width for j in range(len(labels))],s['data'],width=width,label=s['label'],color=COLORS[i%len(COLORS)])
            ax.set_xticks(range(len(labels)),labels,rotation=25,ha='right')
        ax.set_ylabel(c['unit']);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);ax.legend(fontsize=8)
        fig.tight_layout();return _png(fig)

def _psychro(points,paths):
    from core.thermo import Psychro
    fig,ax=_figure('Psikrometrik süreç · hesap noktaları',11,6)
    temps=[-10+i*.5 for i in range(121)]
    for rh in [10,20,30,40,50,60,70,80,90,100]:
        ratios=[float(Psychro.humidity_ratio(t,rh)) for t in temps]
        ax.plot(temps,ratios,color='#8fa8b8',lw=.5,alpha=.5)
        if ratios[80]<30:ax.text(temps[80],ratios[80],str(rh)+'%',fontsize=6,color='#8a9eaa')
    for ids,label,color in paths:
        data=[points[i] for i in ids if i in points]
        if data:ax.plot([d['t_c'] for d in data],[d['x_g_kg'] for d in data],'o-',color=color,label=label,lw=2,markersize=5)
    offsets={'adp':(-35,-18),'supply':(8,13),'humid':(-8,-20),'heat1':(8,-16),'winter':(-28,-20),'mix':(8,8),'room':(8,-16),'out':(8,10),'heat2':(8,8)}
    for k,p in points.items():ax.annotate(p['ad'],(p['t_c'],p['x_g_kg']),xytext=offsets.get(k,(8,9)),textcoords='offset points',fontsize=8)
    ax.set(xlim=(-10,50),ylim=(0,30),xlabel='Kuru termometre sıcaklığı (°C)',ylabel='Mutlak nem (g/kg kuru hava)')
    ax.grid(alpha=.12);ax.legend(fontsize=8);return fig

def render_diagram(record,kind):
    key=record['module'];p=record['input'];r=record['result']
    with LOCK:
        if kind in ['duct-plan','duct-3d']:
            rows=r.get('kanal_bolumleri',p.get('sistem',{}).get('segmentler',[]))
            if not rows:raise ValueError('Kanal bölümü eklenmemiş.')
            positions={};lines=[];children={};saved=p.get('sistem',{}).get('dugumler',{})
            actual=any(float(n.get('x',0)) or float(n.get('y',0)) for n in saved.values())
            for i,s in enumerate(rows):
                parent=s.get('dal_kaynagi') if s.get('dal_kaynagi') is not None else rows[i-1]['no'] if i else None
                start=positions.get(parent,(0.,0.,s.get('z_baslangic_m',0)))
                start_id=s.get('baslangic_dugumu') or ('R' if parent is None else 'D'+str(parent))
                if actual and start_id in saved:start=tuple(float(saved[start_id].get(k,0)) for k in ['x','y','z'])
                count=children.get(parent,0);children[parent]=count+1
                end=(start[0]+s['uzunluk_m'],start[1]+(count*3 if parent is not None else 0),s.get('z_bitis_m',0))
                end_id=s.get('bitis_dugumu') or 'D'+str(s['no'])
                if actual and end_id in saved:end=tuple(float(saved[end_id].get(k,0)) for k in ['x','y','z'])
                positions[s['no']]=end;lines.append((s,start,end))
            fig=Figure(figsize=(11,6),dpi=140)
            ax=fig.add_subplot(111,projection='3d') if kind=='duct-3d' else fig.add_subplot(111)
            for s,a,b in lines:
                color=COLORS[(s['no']-1)%len(COLORS)]
                if kind=='duct-3d':
                    ax.plot([a[0],b[0]],[a[1],b[1]],[a[2],b[2]],color=color,lw=4)
                    ax.text(b[0],b[1],b[2],f"  B{s['no']} · {s['debi_m3h']:g} m³/h",fontsize=8)
                else:
                    ax.plot([a[0],b[0]] if actual else [a[0],a[0],b[0]],[a[1],b[1]] if actual else [a[1],b[1],b[1]],color=color,lw=4)
                    size=f"Ø{s['cap_mm']:g}" if s.get('cap_mm') else f"{s.get('en_mm',0)}×{s.get('boy_mm',0)}"
                    ax.annotate(f"B{s['no']} · {s['debi_m3h']:g} m³/h\n{size} mm · L={s['uzunluk_m']:.2f} m",((a[0]+b[0])/2,(a[1]+b[1])/2 if actual else b[1]),xytext=(0,10),textcoords='offset points',fontsize=8,ha='center')
                    ax.scatter([a[0],b[0]],[a[1],b[1]],color=color,s=18)
            ax.set_xlabel('X (m)' if actual else 'Kümülatif bölüm uzunluğu (m)');ax.set_ylabel('Y (m)' if actual else 'Şematik dal yerleşimi');ax.grid(alpha=.2)
            if kind=='duct-3d':ax.set_zlabel('Kot (m)')
            else:
                ax.margins(x=.15,y=.5)
                if actual:ax.set_aspect('equal',adjustable='datalim')
            ax.set_title('Kanal yerleşimi · kaydedilmiş X/Y/Z koordinatları' if actual else 'Kanal bağlantı şeması · otomatik yerleşim şematiktir',fontsize=11,pad=22)
            return _png(fig)
        if kind in ['vrf-pipe','vrf-wire']:
            from core.models.vrv import VrvSistemi
            from core.engines.vrv_diyagram_motoru import VrvDiyagramMotoru
            system=VrvSistemi.from_dict(r['sistem'])
            motor=VrvDiyagramMotoru(system)
            return motor.borulama_png() if kind=='vrf-pipe' else motor.kablolama_png()
        if kind=='ahu':
            from core.engines.ahu_sema_motoru import AhuSemaMotoru
            cells=sorted(p['ks']['hucreler'],key=lambda c:c.get('sira',0))
            return _png(AhuSemaMotoru().ciz([c['tip'] for c in cells],baslik=p['ks'].get('tag','Klima Santrali'),debi=r['v_debi_m3h']))
        if kind=='psychro':
            if key=='isi-kazanci':
                points={str(i):v for i,v in enumerate(r['psikrometrik_noktalar'])}
                paths=[(['0','2','3'],'Dış → karışım → üfleme',COLORS[0]),(['1','2'],'Dönüş → karışım',COLORS[1])]
            else:
                from core.thermo import Psychro
                ks=p['ks'];t=ks.get('mahal_yaz_kt',26);rh=ks.get('mahal_yaz_rh',50)
                points={
                  'out':dict(ad='Dış hava (yaz)',t_c=ks.get('dis_yaz_kt',33),x_g_kg=float(Psychro.outdoor_humidity_ratio(ks.get('dis_yaz_kt',33),ks.get('dis_yaz_yt',24)))),
                  'room':dict(ad='Oda (yaz)',t_c=t,x_g_kg=float(Psychro.humidity_ratio(t,rh))),
                  'mix':dict(ad='Karışım',t_c=r['t_karisim_yaz'],x_g_kg=r['x_karisim_yaz']),
                  'supply':dict(ad='Üfleme (yaz)',t_c=r['t_ufleme_yaz'],x_g_kg=r['x_ufleme_yaz']),
                  'adp':dict(ad='ADP',t_c=r['t_adp'],x_g_kg=r['x_adp']),
                  'winter':dict(ad='Kış giriş',t_c=r['t_giris_kis'],x_g_kg=r['x_giris_kis']),
                  'heat1':dict(ad='Ön ısıtma',t_c=r['t2'],x_g_kg=r['x2']),
                  'humid':dict(ad='Nemlendirme',t_c=r['t3'],x_g_kg=r['x3']),
                  'heat2':dict(ad='Kış üfleme',t_c=r['t_ufleme_kis'],x_g_kg=ks.get('mahal_kis_rh',50) and r.get('x_ufleme_kis',r['x3']))}
                paths=[(['out','mix','supply','adp'],'Yaz soğutma',COLORS[0]),(['room','mix'],'Karışım',COLORS[2]),(['winter','heat1','humid','heat2'],'Kış ısıtma / nemlendirme',COLORS[1])]
            return _png(_psychro(points,paths))
        fig,ax=_figure({'expansion':'Genleşme tankı · hacim ve basınç','chimney':'Baca geometrisi ve çekiş','radiator':'Radyatör bağlantı detayı'}[kind],10,5)
        ax.set_xlim(0,10);ax.set_ylim(0,6);ax.axis('off')
        def text(x,y,s,color='#23485f'):ax.text(x,y,s,fontsize=10,color=color,ha='center',va='center')
        if kind=='expansion':
            ax.add_patch(Rectangle((1,1),2,3.8,fill=False,edgecolor=COLORS[0],lw=2));ratio=min(.9,max(.1,(r['Ve']+r['Vv'])/r['Vn']))
            ax.add_patch(Rectangle((1,1),2,3.8*ratio,color='#b4dfe4'));ax.plot([2,2,5],[1,.5,.5],color=COLORS[0],lw=3)
            text(2,5.25,f"{r['secilen_litre']} L × {r['tank_adedi']} tank")
            text(6.5,4.5,f"Vs = {r['Vs']:.1f} L  |  Vn = {r['Vn']:.2f} L")
            text(6.5,3.6,f"Ve = {r['Ve']:.2f} L  |  Vv = {r['Vv']:.2f} L")
            for i,k in enumerate(['Pst_bar','Po_bar','Pe_bar']):text(6.5,2.7-i*.65,f"{k.split('_')[0]} = {r[k]:.2f} bar")
        elif kind=='chimney':
            h=p.get('h',10);d=p.get('d',150);ax.add_patch(Rectangle((1,.6),2,1,fill=False,edgecolor=COLORS[1],lw=2));ax.plot([3,4,4],[1.1,1.1,5],color=COLORS[0],lw=12)
            text(2,1.1,f"{p.get('guc',0):.0f} kW");text(4,5.5,f'Ø {d:g} mm');text(2.8,3.5,f'H = {h:g} m')
            for i,(k,l) in enumerate([('efektif_cekis_pa','Efektif çekiş'),('toplam_kayip_pa','Toplam kayıp'),('fark_pa','Bakiye')]):text(7,4.2-i*.8,f"{l}: {r[k]:.2f} Pa")
            text(7,1.4,r['durum'],COLORS[1])
        elif kind=='radiator':
            ax.add_patch(Rectangle((3,2),4,2,fill=False,edgecolor='#315d94',lw=2))
            for x in range(4,7):ax.plot([x,x],[2,4],color='#9bb2bd')
            ax.plot([1,3],[4,4],color='#bd5143',lw=3);ax.plot([7,9],[2,2],color='#315d94',lw=3)
            text(1.5,4.5,f"{p['t_gidis_c']} °C");text(8.5,1.5,f"{p['t_donus_c']} °C");text(5,3,p['baglanti_tip'])
            text(5,.7,f"Bağlantı: {r['baglanti_dn']} | Kolon: {r['kolon_dn']} | Debi: {r['debi_m3h']:.3f} m³/h")
            text(5,5.3,'Şematik gösterim; uygulama ölçüsü değildir')
        return _png(fig)
