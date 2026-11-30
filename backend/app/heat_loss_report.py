"""Readable heat-loss report. Reads immutable stored results; never reruns the engine."""
import io,math,datetime,threading
from pathlib import Path
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,LongTable,PageBreak,KeepTogether,Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4

NAVY=colors.HexColor('#142a45');BLUE=colors.HexColor('#2056bd');MUTED=colors.HexColor('#52667d');LINE=colors.HexColor('#dbe3ec');PALE=colors.HexColor('#f0f5fb');ORANGE=colors.HexColor('#b55b18')
FONT_LOCK=threading.RLock();WIDTH=A4[0]-88

def fonts():
 with FONT_LOCK:
  if 'ReportBody' in pdfmetrics.getRegisteredFontNames():return
  paths=[('C:/Windows/Fonts/arial.ttf','C:/Windows/Fonts/arialbd.ttf'),('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]
  if not any(Path(normal).exists() for normal,_ in paths):
   import matplotlib
   bundled=Path(matplotlib.get_data_path())/'fonts/ttf'
   paths.append((str(bundled/'DejaVuSans.ttf'),str(bundled/'DejaVuSans-Bold.ttf')))
  for normal,bold in paths:
   if Path(normal).exists():
    pdfmetrics.registerFont(TTFont('ReportBody',normal));pdfmetrics.registerFont(TTFont('ReportBold',bold if Path(bold).exists() else normal));return
  raise RuntimeError('Türkçe PDF için Arial veya DejaVu Sans yazı tipi gereklidir.')

def number(value,digits=2):
 if value is None:return 'Kaydedilmedi'
 if isinstance(value,(int,float)) and not isinstance(value,bool):
  if not math.isfinite(value):return 'Geçersiz değer'
  return f'{value:,.{digits}f}'.replace(',','_').replace('.',',').replace('_','.')
 return str(value)

def audit(record,context):
 i,r=record['input'],record['result'];items=[]
 if context and context.get('stale'):items.append(('YENİDEN HESAP GEREKLİ','Modelin yeni bir sürümü yüklendi. Bu rapor eski model sürümüne aittir.'))
 rows=r.get('elemanlar',[])
 q0=sum(e.get('net_alan_m2',0)*e.get('u',0)*e.get('dt_k',0) for e in rows)
 stored_q0=next((s.get('sonuc') for s in r.get('hesap_adimlari',[]) if s.get('adim')=='Geometri ve zamsız kayıp'),None)
 if stored_q0 is not None and not math.isclose(q0,stored_q0,rel_tol=1e-7,abs_tol=.01):items.append(('SAYISAL FARK','Elemanların A × U × sıcaklık farkı toplamı kayıtlı zamsız kayıpla uyuşmuyor.'))
 base=sum(r.get(k,0) for k in ('iletim_w','havalandirma_w','sizinti_w','komsu_w'))
 margin=i.get('emniyet_yuzde')
 if margin is not None and not math.isclose(base*(1+margin/100),r['toplam_w'],rel_tol=1e-7,abs_tol=.01):items.append(('SAYISAL FARK','Bileşenler ve emniyet payı, kayıtlı toplamla uyuşmuyor. Sonuç değiştirilmeden gösterildi.'))
 if i.get('havalandirma_tipi')=='Mekanik' and r.get('mekanik_havalandirma_w')==0 and r.get('havalandirma_w',0)>0:items.append(('HAVA HESABINI İNCELEYİN','Mekanik havalandırma sonucu sıfır olmasına rağmen motor doğal havalandırma değerini toplamda kullanmış. Tasarım kabulünü inceleyin.'))
 if context:
  applied=context.get('applied_fields',{})
  if not applied and not context.get('envelope'):items.append(('ELLE GİRİŞ','Model elemanıyla ilişki var; bu hesapta modelden otomatik aktarıldığı kayıtlı bir alan yok.'))
  elif any('GrossFloorArea' in str(v.get('source','')) for v in applied.values()):items.append(('BRÜT ALAN','Modelden brüt döşeme alanı aktarılmış. Kullanılacak mahal alanını doğrulayın.'))
  envelope=context.get('envelope')
  if envelope:
   shell=envelope.get('shell_check')
   if shell:
    missing=str(len(shell['missing_geometry'])) if 'missing_geometry' in shell else 'bilinmiyor'
    text=shell.get('label','Kontrol edilemedi')+'. Açık kenar: '+str(shell.get('open_edge_count','bilinmiyor'))+'; eksik geometri: '+missing+'. Bu kenar kontrolü, hacim ve ısıl kabuk tamlığı onayı değildir.'
    items.insert(0,('MAHAL KABUĞUNU İNCELEYİN' if shell.get('status')!='matched_edges' else 'KENAR KONTROLÜ',text))
   skipped=len(envelope.get('skipped_boundaries',[]))
   if skipped:items.append(('SINIR KAPSAMI',str(skipped)+' iç, sanal veya özel sınır bu dış yüzey aktarımına dahil edilmedi. Bunların tasarım değerlendirmesi ayrıca yapılmalıdır.'))
   if any(s['area_source']=='Kullanıcı düzeltmesi' for s in envelope['surfaces']):items.append(('ALAN DÜZELTMESİ','En az bir yüzey alanı modelden farklı veya eksik olduğu için kullanıcı tarafından girildi.'))
 items.append(('KAPSAM KONTROLÜ','Sonuç yalnızca girilen yapı elemanları ve tasarım kabulleri içindir. Tüm duvar, pencere, çatı ve döşemelerin kapsandığı ayrıca kontrol edilmelidir.'))
 return items

def model_image(model,guid):
 if not model:return None
 from matplotlib.figure import Figure
 from matplotlib.backends.backend_agg import FigureCanvasAgg
 from mpl_toolkits.mplot3d.art3d import Poly3DCollection
 import numpy as np
 selected=next((e for e in model['elements'] if e['guid']==guid),None)
 if not selected or not selected.get('mesh'):return None
 mesh=selected['mesh'];v=np.asarray(mesh['vertices'],dtype=float).reshape(-1,3);offset=v.min(axis=0);v=v-offset
 fig=Figure(figsize=(8,4.6),dpi=150,facecolor='#f6f8fc');FigureCanvasAgg(fig);ax=fig.add_subplot(111,projection='3d');ax.set_facecolor('#f6f8fc')
 faces=np.asarray(mesh['faces'],dtype=int).reshape(-1,3)
 if len(faces)>20000:return None
 ax.add_collection3d(Poly3DCollection(v[faces],facecolors='#6a9fdb',edgecolors='#234f84',linewidths=.5,alpha=.2))
 low=v.min(axis=0);high=v.max(axis=0);extent=np.maximum(high-low,.1)
 ax.set_xlim(low[0]-.1,high[0]+.1);ax.set_ylim(low[1]-.1,high[1]+.1);ax.set_zlim(low[2]-.1,high[2]+.1);ax.set_box_aspect(extent);ax.view_init(24,-52)
 ax.set_xlabel('X (m)',fontsize=9);ax.set_ylabel('Y (m)',fontsize=9);ax.set_zlabel('Z (m)',fontsize=9);ax.tick_params(labelsize=8)
 fig.subplots_adjust(left=.02,right=.9,bottom=.03,top=.98)
 buffer=io.BytesIO();fig.savefig(buffer,format='png',dpi=150);buffer.seek(0);return buffer

def build(project,record,context=None,model=None):
 fonts();i,r=record['input'],record['result'];rows=r.get('elemanlar',[]);checks=audit(record,context)
 styles={
 'body':ParagraphStyle('body',fontName='ReportBody',fontSize=9,leading=13,textColor=NAVY,spaceAfter=5),
 'small':ParagraphStyle('small',fontName='ReportBody',fontSize=7.5,leading=10.5,textColor=MUTED),
 'title':ParagraphStyle('title',fontName='ReportBold',fontSize=25,leading=30,textColor=NAVY,spaceAfter=10),
 'h2':ParagraphStyle('h2',fontName='ReportBold',fontSize=15,leading=19,textColor=NAVY,spaceBefore=12,spaceAfter=9,keepWithNext=True),
 'h3':ParagraphStyle('h3',fontName='ReportBold',fontSize=10,leading=14,textColor=BLUE,spaceBefore=9,spaceAfter=5,keepWithNext=True),
 'label':ParagraphStyle('label',fontName='ReportBold',fontSize=8,leading=11,textColor=BLUE,spaceAfter=8),
 'kpi':ParagraphStyle('kpi',fontName='ReportBold',fontSize=29,leading=35,textColor=BLUE),
 }
 def p(text,style='body'):
  text=str(text).translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉','0123456789'))
  return Paragraph(escape(text).replace('\n','<br/>').replace('\u2011','-').replace('\u2013','-').replace('\u2014','-'),styles[style])
 def table(data,widths,header=True,compact=False):
  cells=[[v if isinstance(v,Paragraph) else p(v,'small') for v in row] for row in data]
  t=LongTable(cells,colWidths=widths,repeatRows=1 if header else 0,hAlign='LEFT',splitInRow=1)
  rules=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),4 if compact else 7),('BOTTOMPADDING',(0,0),(-1,-1),4 if compact else 7),('LINEBELOW',(0,0),(-1,-1),.35,LINE),('ROWBACKGROUNDS',(0,1 if header else 0),(-1,-1),[colors.white,colors.HexColor('#f7f9fc')])]
  if header:rules += [('BACKGROUND',(0,0),(-1,0),PALE)]
  t.setStyle(TableStyle(rules));return t
 def heading(title,subtitle=None):
  story.append(p(title,'h2'))
  if subtitle:story.append(p(subtitle))
 def source(name):
  a=(context or {}).get('applied_fields',{}).get(name)
  return 'BIM: '+a.get('source','') if a else ('Kayıtlı kullanıcı girdisi' if name in i else 'Kaynak girdisi kaydedilmedi')
 def datum(name,unit=''):
  if name=='geri_kazanim_verim' and name in i:return number(i[name]*100,1)+' %'
  if name in ('toplam_kat','bulundugu_kat') and name in i:return number(i[name],0)
  return number(i.get(name))+((' '+unit) if name in i and unit else '')
 def date(value):
  try:return datetime.datetime.fromisoformat(value).astimezone(ZoneInfo('Europe/Istanbul')).strftime('%d.%m.%Y %H:%M')
  except (ValueError,TypeError):return str(value)
 class ReportDocument(SimpleDocTemplate):
  def afterPage(self):footer(self.canv,self)
 story=[];stream=io.BytesIO();doc=ReportDocument(stream,pagesize=A4,leftMargin=44,rightMargin=44,topMargin=63,bottomMargin=45,title='Mahal Isı Kaybı Raporu',author='Harezmi Jarvis')
 def footer(canvas,doc):
  canvas.saveState();canvas.setStrokeColor(LINE);canvas.line(44,40,A4[0]-44,40);canvas.setFont('ReportBody',7);canvas.setFillColor(MUTED);canvas.drawString(44,28,'Hesap kaydı '+record['id'][:12]+' | Sonuçlar bağımsız mühendislik onayı değildir.');canvas.drawRightString(A4[0]-44,28,str(doc.page));canvas.setFont('ReportBold',8);canvas.setFillColor(BLUE);canvas.drawString(44,A4[1]-35,'HAREZMİ JARVIS / HESAP RAPORU');canvas.restoreState()

 # 1. A readable decision summary, with no equipment-selection claim.
 story.extend([p('01 / SONUÇ ÖZETİ','label'),p('Mahal ısı kaybı','title'),p(project['name']),p('Mahal: '+str(r.get('mahal_adi',i.get('mahal_adi','Belirtilmedi')))+' | '+date(record['created']),'small'),Spacer(1,16)])
 card=table([[p('HESAPLANAN TOPLAM ISITMA YÜKÜ','label')],[p(number(r['toplam_w']/1000,3)+' kW','kpi')],[p(number(r['toplam_w'],1)+' W | Girilen koşullar ve emniyet payı dahil','small')]], [WIDTH],False);story.extend([card,Spacer(1,12)])
 story.append(p('Bu değer, tanımlanan mahal için hesaplanan ısıtma yüküdür. Doğrudan kazan, radyatör veya cihaz seçimi değildir; çalışma sıcaklıkları ve cihaz performansı ayrıca değerlendirilir.'))
 base=sum(r.get(k,0) for k in ('iletim_w','havalandirma_w','sizinti_w','komsu_w'));margin_w=r['toplam_w']-base
 components=[('Yapı elemanlarından kayıp',r.get('iletim_w',0),'Düzeltmeler ve kayıtlı ısı köprüleri dahil'),('Havalandırma',r.get('havalandirma_w',0),'Toplamda kullanılan tek havalandırma değeri'),('Sızıntı ve fuga',r.get('sizinti_w',0),'Kayıtlı sızıntı debisi ve fuga hesabı'),('Ek komşu hacim hesabı',r.get('komsu_w',0),'Ayrıca girilmiş komşu yüzey hesabı'),('Emniyet payı',margin_w,'Yüzde: '+datum('emniyet_yuzde'))]
 heading('Toplam nasıl oluştu?')
 story.append(table([['Bileşen','Isı kaybı (W)','Açıklama']]+[[a,number(b,1),c] for a,b,c in components]+[['TOPLAM',number(r['toplam_w'],1),'Bileşenlerin emniyet paylı toplamı']],[180,85,WIDTH-265]))
 heading('Okumadan geçmeyin')
 for tag,text in checks[:3]:story.append(p(tag+': '+text,'small'))
 story.append(p('BIM bağlantısı yalnızca kaynak takibi ve açıkça aktarılan alanlar içindir; modelin eksiksiz olduğu veya tasarımın standarda uygunluğu anlamına gelmez.','small'))

 # 2. Inputs and envelope: source is explicit, missing saved inputs stay missing.
 story.append(PageBreak());story.extend([p('02 / GİRDİLER VE KAYNAKLARI','label'),p('Hangi veriler kullanıldı?','title')])
 params=[('mahal_alan_m2','Mahal alanı','m²'),('yukseklik_m','Mahal yüksekliği','m'),('ic_sicaklik_c','İç sıcaklık','°C'),('dis_sicaklik_c','Dış sıcaklık','°C'),('toplam_kat','Bina kat sayısı',''),('bulundugu_kat','Hesaplanan kat',''),('havalandirma_tipi','Havalandırma türü',''),('havalandirma_m3h','Mekanik hava debisi','m³/h'),('geri_kazanim_verim','Isı geri kazanım oranı','0-1'),('hava_degisim_saat','Doğal hava değişimi','1/h'),('sizinti_m3h','Ek sızıntı debisi','m³/h'),('emniyet_yuzde','Emniyet payı','%')]
 story.append(table([['Girdi','Değer','Veri kaynağı']]+[[label,datum(key,unit),source(key)] for key,label,unit in params],[160,100,WIDTH-260]))
 heading('Tanımlanan yapı elemanları','Aşağıdaki alanlar mahal alanından farklıdır; ısı kaybı hesabına girilen yüzeylerdir.')
 envelope=(context or {}).get('envelope')
 if envelope:
  sources=envelope['surfaces'];data=[['Eleman / yön','Net alan\n(m²)','U\n(W/m²K)','Fark\n(K)','Kayıp\n(W)','Veri kaynağı']]
  for e,s in zip(rows,sources):
   area='Kullanıcı' if s['area_source']=='Kullanıcı düzeltmesi' else 'BIM sınırı'
   u='BIM özelliği' if s['u_source'].startswith('Pset_') else 'Kullanıcı'
   data.append([str(e.get('ad',''))+' / '+str(e.get('yon','-')),number(e.get('net_alan_m2')),number(e.get('u'),3),number(e.get('dt_k'),1),number(e.get('q_nihai'),1),'Alan: '+area+'\nU: '+u+'\nYön: kullanıcı'])
  story.append(table(data,[140,60,65,50,65,WIDTH-380]))
  story.append(p('BIM alanı, seçili mahale ait açık sınır poligonunun net alanıdır. U değeri yalnızca açık ve uygun birimli model özelliği varsa aktarılır. Yön kullanıcı tarafından doğrulanır.','small'))
 else:
  story.append(table([['Eleman / yön','Net alan\n(m²)','U\n(W/m²K)','Sıcaklık\nfarkı (K)','Son kayıp\n(W)']]+[[str(e.get('ad',''))+' / '+str(e.get('yon','-')),number(e.get('net_alan_m2')),number(e.get('u'),3),number(e.get('dt_k'),1),number(e.get('q_nihai'),1)] for e in rows],[180,75,80,80,WIDTH-415]))
  story.append(p('U değerleri ve yönler bu kayıtta BIM yüzey aktarımıyla ilişkilendirilmemiştir. Proje U kütüphanesi kullanılmışsa hesap kaydında çözülmüş U değeri gösterilir.','small'))

 # 3. Calculation sequence and an independently checked arithmetic reconciliation.
 story.append(PageBreak());story.extend([p('03 / HESAP ADIMLARI','label'),p('Sonuca giden hesap','title')])
 steps=r.get('hesap_adimlari',[])
 for idx,step in enumerate(steps,1):
  description=step.get('adim','Hesap adımı');extra=''
  if description in ('Doğal havalandırma','Mekanik havalandırma'):
   candidate=step.get('sonuc',0);extra=' [aday değer; iki havalandırma sonucu birlikte toplanmaz]'
  block=[p(str(idx)+'. '+description,'h3'),p(step.get('formul',''),'small')]
  if step.get('yerine_koyma'):block.append(p('Yerine koyma: '+str(step['yerine_koyma']),'small'))
  block.append(p('Kayıtlı sonuç: '+number(step.get('sonuc'),3)+' '+str(step.get('birim',''))+extra))
  story.append(KeepTogether(block))
 heading('Toplamın aritmetik kontrolü')
 values=' + '.join(number(r.get(k,0),1) for k in ('iletim_w','havalandirma_w','sizinti_w','komsu_w'))
 story.append(p('Emniyet öncesi: '+values+' = '+number(base,1)+' W'))
 story.append(p('Kayıtlı toplam: '+number(r['toplam_w'],1)+' W. Eklenen emniyet: '+number(margin_w,1)+' W.'))
 story.append(p('Isı köprüsü kaybı ('+number(r.get('kopru_w'),1)+' W), yapı elemanlarının son kayıpları içinde yer alır; toplamda ikinci kez eklenmez.','small'))

 # 4. A real snapshot of selected IFC geometry, without inventing walls or systems.
 if context:
  story.append(PageBreak());story.extend([p('04 / BIM MODELİ VE KONTROLLER','label'),p('Hesabın modeldeki karşılığı','title')])
  story.append(table([['Seçili eleman',context.get('name','')],['IFC türü / kat',context.get('ifc_type','')+' / '+str(context.get('storey') or 'Belirtilmedi')],['Model durumu','ESKİ SÜRÜM - yeniden hesap gerekli' if context.get('stale') else 'Bu rapor alınırken projenin son yüklenen modeli']],[135,WIDTH-135],False))
  if envelope and envelope.get('shell_check'):
   shell=envelope['shell_check'];story.append(p('Mahalin kenar kontrolü: '+shell.get('label','Kontrol edilemedi')+'. Kısıtlı kapsam onayı: '+('Var' if envelope.get('scope_acknowledged') else 'Verilmedi / gerekmiyor')+'.','small'))
  picture=model_image(model,context['guid'])
  if picture:story.extend([Spacer(1,8),Image(picture,width=WIDTH,height=WIDTH*4.6/8),p('Görüntü, bu hesapla ilişkilendirilen model sürümündeki seçili elemanın gerçek IFC geometrisidir. Koordinatlar görünüm için yerel başlangıca ötelenmiştir; kuzey yönü veya hesap yüzeylerinin tamlığı gösterilmez.','small')])
  else:story.append(p('Bu kayıt için gösterilebilir eleman geometrisi yok. Yerine temsili bir bina çizilmedi.'))
  heading('Değerlendirme ve sınırlar')
  for tag,text in checks:story.append(p(tag+': '+text,'small'))
  story.append(p('Kullanıcı girdi onayı: '+('Var' if context.get('confirmed_by_user') else 'Kayıt yok')+'. Bu onay, bağımsız mühendislik doğrulaması değildir.','small'))

 # 5. Identifiers and secondary parameters are kept out of the main narrative.
 story.append(PageBreak());story.extend([p('TEKNİK EK / İZLENEBİLİRLİK','label'),p('Kayıt ve yöntem bilgileri','title')])
 technical=[['Hesap kayıt kimliği',record['id']],['Modül',record['module']],['Kayıt tarihi (Türkiye)',date(record['created'])],['Rapor biçimi','Isı kaybı - okunabilir şablon v1']]
 if context:
  technical += [['Model dosyası',context.get('filename','')],['Model sürüm kimliği',context.get('model_id','')],['IFC şeması',context.get('ifc_schema','')],['IFC GlobalId',context.get('guid','')],['Model SHA-256',context.get('model_sha256','')]]
 story.append(table([['Kayıt','Değer']]+technical,[150,WIDTH-150],compact=bool(envelope)))
 if envelope:
  heading('Yüzeylerin IFC kaynak kayıtları')
  for surface in envelope['surfaces']:
   story.extend([p(surface['name'],'h3'),p('Eleman GlobalId: '+str(surface['element_guid']),'small'),p('Sınır GlobalId: '+surface['boundary_id'],'small'),p('Alan: '+surface['area_source']+' | U: '+surface['u_source']+' | Yön: '+surface['direction_source'],'small')])
 heading('İlave hesap parametreleri')
 extra=[('isletme_id','İşletme sınıfı',''),('isitilmayan_hacim','Isıtılmayan hacim düzeltmesi',''),('hacim_sicaklik_farki_c','Hacim sıcaklık düzeltmesi','°C'),('sizdirganlik_a','Fuga sızdırganlık katsayısı a',''),('bina_ruzgar_r','Rüzgâr katsayısı R',''),('komsu_alan_m2','Ek komşu yüzey alanı','m²'),('komsu_sicaklik_c','Ek komşu hacim sıcaklığı','°C'),('komsu_u','Ek komşu yüzey U değeri','W/m²K')]
 story.append(table([['Parametre','Kaydedilen girdi']]+[[label,('Evet' if i[key] else 'Hayır') if isinstance(i.get(key),bool) else datum(key,unit)] for key,label,unit in extra],[270,WIDTH-270],compact=bool(envelope)))
 heading('Yöntem notu')
 story.append(p('Mevcut uygulamadaki TS2164 adlı hesap motorunun kaydedilmiş sonuçları kullanılmıştır. Rapor üretimi hesabı yeniden çalıştırmaz ve kayıtlı sonucu değiştirmez. Bu adlandırma güncel standart uygunluğunun belgesi değildir.'))
 if any(tag=='SAYISAL FARK' for tag,_ in checks):story.append(p('UYARI: Kayıtlı veriler arasında sayısal tutarsızlık bulundu; sonuçlar düzeltilmeden raporlandı.'))
 else:story.append(p('Gösterilen aritmetik kontrollerde kayıtlı bileşen toplamları arasında fark bulunmadı. Bu kontrol, formül ve tasarım kabullerinin bağımsız doğrulaması değildir.'))
 doc.build(story);stream.seek(0);return stream
