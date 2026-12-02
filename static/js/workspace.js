'use strict';
const $ = (s, root=document) => root.querySelector(s);
const el = (tag, cls='', text='') => {const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=window.MEK?.t(text)??text;return n;};
const tab = Number(document.body.dataset.tab);
let catalog, currentProject, currentModule, currentSchema, currentInput, currentResult, lastResultId, moduleLoadVersion=0;
const LABELS={girdi:'Tasarım girdileri',sistem:'Sistem',ks:'Klima santrali',proje:'Proje',id:'Kayıt kimliği',tag:'Ekipman etiketi',mahal_adi:'Mahal adı',elemanlar:'Yapı elemanları',alan_m2:'Net alan (m²)',u_w_m2k:'U değeri (W/m²K)',bilesen_kodu:'Kayıtlı U bileşeni kodu',yon:'Yön',tip:'Tip',ad:'Ad',ic_sicaklik_c:'İç sıcaklık (°C)',dis_sicaklik_c:'Dış sıcaklık (°C)',komsu_sicaklik_c:'Komşu sıcaklığı (°C, isteğe bağlı)',shgc:'Güneş ısı kazanç katsayısı',havalandirma_m3h:'Havalandırma debisi (m³/h)',sizinti_m3h:'Sızıntı debisi (m³/h)',geri_kazanim_verim:'Isı geri kazanım verimi (0–1)',t_oda_c:'Oda sıcaklığı (°C)',t_dis_yaz_c:'Yaz dış sıcaklığı (°C)',kisi_sayisi:'Kişi sayısı',cihaz_w:'Cihazların toplam gücü (W)',aydinlatma_w:'Aydınlatma gücü (W)',taze_hava_m3h:'Taze hava debisi (m³/h)',emniyet_yuzde:'Emniyet payı (%)',isi_yuku_w:'Isı yükü (W)',isi_yuku_kw:'Isı yükü (kW)',t_gidis_c:'Gidiş sıcaklığı (°C)',t_donus_c:'Dönüş sıcaklığı (°C)',dt_k:'Sıcaklık farkı (K)',hatlar:'Boru hatları',devreler:'Hidrolik devreler',guc_kw:'Isıl güç (kW)',uzunluk_m:'Uzunluk (m)',esdeger_uzunluk_m:'Armatür eşdeğer uzunluğu (m)',debi_m3h:'Debi (m³/h)',kalemler:'Keşif kalemleri',poz:'Poz numarası',aciklama:'Açıklama',birim:'Birim',miktar:'Sözleşme miktarı',birim_fiyat_tl:'Birim fiyat (TL)',onceki_miktar:'Önceki dönem miktarı',bu_donem_miktar:'Bu dönem miktarı',toplam_w:'Toplam ısı kaybı (W)',toplam_kw:'Toplam ısı kaybı (kW)',pik_kw:'Pik soğutma yükü (kW)',pik_w:'Pik soğutma yükü (W)',pik_saat:'Pik yük saati',ufleme_m3h:'Üfleme debisi (m³/h)',iletim_w:'İletim kaybı (W)',havalandirma_w:'Havalandırma kaybı (W)',sizinti_w:'Sızıntı kaybı (W)',net_odenecek_tl:'Net ödenecek (TL)',kesif_toplam_tl:'Toplam keşif bedeli (TL)',kdv_tl:'KDV (TL)',guc:'Kazan gücü (kW)',d:'Baca çapı (mm)',h:'Baca yüksekliği (m)',t_giris:'Baca gazı giriş sıcaklığı (°C)',t_dis:'Dış hava sıcaklığı (°C)',l_yatay:'Yatay uzunluk (m)',cidar:'Cidar kalınlığı (mm)',yalitim:'Yalıtım kalınlığı (mm)',puruz:'Pürüzlülük (mm)',cati:'Mahyadan yükseklik (m)',coklu:'Bağlı cihaz sayısı',ruzgar:'Rüzgâr hızı (m/s)',kat_adedi:'Kat adedi'};
Object.assign(LABELS,{q_isitma_w:'Isıtma yükü (W)',q_duyulur_w:'Duyulur soğutma yükü (W)',q_gizli_w:'Gizli soğutma yükü (W)',taze_hava_orani:'Taze hava oranı (0–1)',mahal_yaz_kt:'Yaz oda sıcaklığı (°C)',mahal_yaz_rh:'Yaz oda bağıl nemi (%)',mahal_kis_kt:'Kış oda sıcaklığı (°C)',mahal_kis_rh:'Kış oda bağıl nemi (%)',dis_yaz_kt:'Yaz dış kuru termometre (°C)',dis_yaz_yt:'Yaz dış yaş termometre (°C)',dis_kis_kt:'Kış dış sıcaklığı (°C)',sogutma_yuku_kw:'Soğutma yükü (kW)',isitma_yuku_kw:'Isıtma yükü (kW)',ic_unite_tipi:'İç ünite tipi',ic_unite_adet:'İç ünite adedi',hacim_m3:'Mahal hacmi (m³)',yuk_kaynagi:'Yük kaynağı',etiket:'Etiket',ozellikler:'Hücre tasarım özellikleri',dal_kaynagi:'Kaynak bölüm numarası',z_baslangic_m:'Başlangıç kotu (m)',z_bitis_m:'Bitiş kotu (m)',cap_mm:'Çap (mm)',en_mm:'En (mm)',boy_mm:'Boy (mm)',kesit_tipi:'Kesit tipi',rakim_m:'Rakım (m)'});
Object.assign(LABELS,{hava_sicakligi_c:'Hava sıcaklığı (°C)',ortalama_isinim_sicakligi_c:'Ortalama ışınım sıcaklığı (°C, boş: hava sıcaklığı)',hava_hizi_ms:'Hava hızı (m/s)',bagil_nem_yuzde:'Bağıl nem (%)',metabolizma_met:'Metabolizma hızı (met)',giysi_clo:'Giysi yalıtımı (clo)',dis_isi_uretim_w_m2:'Dış iş üretimi (W/m²)',turbulans_yogunlugu_yuzde:'Türbülans yoğunluğu (%)',kategori:'Konfor kategorisi (A/B/C)',pmv:'PMV',ppd:'PPD (%)',dr:'Hava akımı rahatsızlığı DR (%)',cl_giysi_yuzey_sicakligi_c:'Giysi yüzey sıcaklığı (°C)',kategori_hedef:'Hedef kategori',kategori_saglanan:'Sağlanan kategori',uygun:'Uygun',yorum:'Değerlendirme',mahal_tipi:'Mahal tipi',genislik_m:'Genişlik (m)',tavan_yuksekligi_m:'Tavan yüksekliği (m)',calisma_duzlemi_m:'Çalışma düzlemi yüksekliği (m)',armatura_isik_akisi_lm:'Armatür ışık akısı (lm)',armatura_gucu_w:'Armatür gücü (W)',bakim_faktoru:'Bakım faktörü (MF)',tavan_yansima:'Tavan yansıma katsayısı',duvar_yansima:'Duvar yansıma katsayısı',zemin_yansima:'Zemin yansıma katsayısı',armatura_sayisi:'Armatür sayısı (0: otomatik)',hedef_aydinlik_lx:'Hedef aydınlık düzeyi (lx)',saglanan_aydinlik_lx:'Sağlanan aydınlık düzeyi (lx)',hedef_ugr:'Hedef UGR sınırı',hedef_ra:'Hedef renk geriverim indeksi (Ra)',oda_endeksi:'Oda endeksi (k)',kullanma_faktoru:'Kullanma faktörü (UF)',kurulu_guc_w:'Kurulu güç (W)',guc_yogunlugu_w_m2:'Güç yoğunluğu (W/m²)',yerlesim_satir:'Yerleşim satır sayısı',yerlesim_kolon:'Yerleşim kolon sayısı',aralik_uzunluk_m:'Eksen aralığı — uzunluk (m)',aralik_genislik_m:'Eksen aralığı — genişlik (m)',sapma_yuzde:'Sapma (%)',toplam_debi_m3h:'Toplam debi (m³/h)',dallar:'Kanal dalları',fan_debi_m3h:'Fan anma debisi (m³/h)',fan_basinc_pa:'Fan anma basıncı (Pa)',fan_kapali_basinc_pa:'Fan kapalı basıncı (Pa)',dirsek_adet:'Dirsek adedi',zeta:'Ek yerel kayıp katsayısı (ζ)',ortak_basinc_kaybi_pa:'Ortak basınç kaybı (Pa)',sistem_katsayisi:'Sistem katsayısı K',fan_calisma_debi_m3h:'Fan çalışma debisi (m³/h)',fan_calisma_basinc_pa:'Fan çalışma basıncı (Pa)',fan_tasarim_debi_orani_yuzde:'Tasarım debisine oran (%)',dengeleme_gerekli:'Damper gerekli',en_buyuk_damper_pa:'En büyük damper ihtiyacı (Pa)',tasarim_debi_m3h:'Tasarım debisi (m³/h)',hesaplanan_debi_m3h:'Hesaplanan debi (m³/h)',hiz_ms:'Hız (m/s)',lambda_:'Sürtünme katsayısı (λ)',basinc_kaybi_pa:'Basınç kaybı (Pa)',gerekli_damper_pa:'Gerekli damper kaybı (Pa)',gerekli_zeta:'Gerekli ek kayıp katsayısı (ζ)',sehir:'Şehir',opak_alan_m2:'Opak alan (m²)',opak_u_w_m2k:'Opak U değeri (W/m²K)',pencere_alan_m2:'Pencere alanı (m²)',pencere_u_w_m2k:'Pencere U değeri (W/m²K)',pencere_g_degeri:'Cam g değeri',golge_faktoru:'Gölgeleme faktörü',hava_degisim_1h:'Hava değişim sayısı (1/h)',ic_kazanc_w_m2:'İç kazanç (W/m²)',isitma_set_c:'Isıtma set noktası (°C)',sogutma_set_c:'Soğutma set noktası (°C)',kullanim_profili:'Kullanım profili',gunes_faktoru:'Güneş faktörü',isinma_kapasitesi_kj_m2k:'Isınma kapasitesi (kJ/m²K)',kutle_alan_orani:'Kütle/alan oranı',isitma_kwh:'Isıtma enerjisi (kWh)',sogutma_kwh:'Soğutma enerjisi (kWh)',isitma_kwh_m2:'Isıtma enerjisi (kWh/m²)',sogutma_kwh_m2:'Soğutma enerjisi (kWh/m²)',tepe_isitma_w:'Tepe ısıtma yükü (W)',tepe_sogutma_w:'Tepe soğutma yükü (W)',tepe_isitma_w_m2:'Tepe ısıtma yükü (W/m²)',serbest_seri_min_c:'Serbest salınım en düşük (°C)',serbest_seri_max_c:'Serbest salınım en yüksek (°C)',h_tr_is:'H_tr,is — yüzey/iç hava (W/K)',h_tr_ms:'H_tr,ms — kütle/yüzey (W/K)',h_tr_w:'H_tr,w — pencere (W/K)',h_tr_em:'H_tr,em — opak (W/K)',h_ve:'H_ve — havalandırma (W/K)',c_m_mj_k:'Isıl kapasite C_m (MJ/K)',aylik:'Aylık dağılım',dis_ort_c:'Aylık ortalama dış sıcaklık (°C)',model:'Hesap modeli'});
function label(k){return (LABELS[k] ? (window.MEK?.t(LABELS[k])??LABELS[k]) : null) || k.replaceAll('_',' ').replace(/\bkw\b/gi,'kW').replace(/\bm3h\b/g,'m³/h').replace(/\bm2\b/g,'m²').replace(/\byuzde\b/g,'(%)').replace(/\bmm\b/g,'(mm)').replace(/\bbar\b/g,'(bar)').replace(/\bpa\b/g,'(Pa)').replace(/\bc\b/g,'(°C)').replace(/^./,s=>s.toLocaleUpperCase('tr'));}
function toast(text){const t=$('#toast');t.textContent=text;t.style.display='block';clearTimeout(t._timer);t._timer=setTimeout(()=>t.style.display='none',4500);}
async function api(url,options={}){const res=await fetch(url,options);let data;try{data=await res.json();}catch{throw Error('Sunucudan geçerli yanıt alınamadı.');}if(!res.ok){let d=data.detail || data.message || 'İşlem tamamlanamadı.';if(d&&typeof d==='object'&&!Array.isArray(d)&&d.message)d=d.message;if(Array.isArray(d))d=d.map(x=>`${(x.loc||[]).join(' → ')}: ${x.msg}`).join('\n');throw Error(typeof d==='string'?d:JSON.stringify(d));}return data;}
function post(url,data){return api(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});}
function message(parent,text,error=false){const old=$('.local-message',parent);if(old)old.remove();const n=el('div','message local-message'+(error?' error':''),text);parent.append(n);return n;}
function panel(title,subtitle){const n=el('section','panel');if(title){const head=el('div','panel-head'),text=el('div');text.append(el('h2','',title));if(subtitle)text.append(el('p','',subtitle));head.append(text);n.append(head);}return n;}
function button(text,fn,cls=''){const b=el('button','btn '+cls,text);b.type='button';b.addEventListener('click',fn);return b;}
function download(url){fetch(url).then(async r=>{if(!r.ok){let d={};try{d=await r.json();}catch{}throw Error(d.detail||'İndirme başarısız.');}const blob=await r.blob();const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=url.includes('/export/energy-hourly/')?'enerji-8760.csv':url.includes('/export/hakedis/')?'hakedis.xlsx':url.includes('/report/expert/')?'mek-uzman-rapor.pdf':url.includes('/report/')?'mek-calculation-report.pdf':'mek-project.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);}).catch(e=>toast(e.message));}
async function refreshProjects(){const projects=await api('/api/web/projects');if(!projects.length)projects.push(await post('/api/web/projects',{name:'Yeni Proje',data:{}}));if(!projects.some(p=>p.id===window.harezmiProject)){window.harezmiProject=projects[0].id;localStorage.setItem('harezmi-project',window.harezmiProject);}const select=$('#project-select');select.replaceChildren();projects.forEach(p=>{const o=el('option','',p.name);o.value=p.id;select.append(o);});select.value=window.harezmiProject;currentProject=await api('/api/web/project');select.onchange=()=>{localStorage.setItem('harezmi-project',select.value);location.reload();};}
function resolve(s,root){if(s.$ref)s=root.$defs[s.$ref.split('/').at(-1)];if(s.anyOf){const chosen=s.anyOf.find(v=>v.type!=='null')||s.anyOf[0];return {...resolve(chosen,root),...Object.fromEntries(Object.entries(s).filter(([k])=>k!=='anyOf'))};}return s;}
function defaultValue(s,root,depth=0){if(depth>10)return null;s=resolve(s,root);if('default'in s)return structuredClone(s.default);if(s.enum)return s.enum[0];if(s.type==='object'||s.properties){const o={};for(const [k,v]of Object.entries(s.properties||{}))o[k]=defaultValue(v,root,depth+1);return o;}if(s.type==='array')return [];if(s.type==='boolean')return false;if(['number','integer'].includes(s.type))return Math.max(s.minimum||0,(s.exclusiveMinimum||0)+1);return '';}
let fieldCounter=0;
function field(s,value,onChange,name,root,depth=0){
  const hiddenEditorField=(currentModule==='ahu-hucre'&&name==='hucreler')||(currentModule==='hava-hesapla_v6'&&['segmentler','dugumler'].includes(name))||(currentModule==='vrf-tasarim'&&['kok_grup','zonalar','secili_dis_unite','ana_sivi_boru','ana_gaz_boru','brans_borular','seviye_borulari','refnetler','ek_sarj_kg','fabrika_sarj_kg','toplam_sarj_kg','toplam_elektrik_kwh_yil','kombinasyon_orani'].includes(name));
  if(hiddenEditorField&&window.HarezmiDesignEditors?.supports(currentModule)){const hidden=el('div');hidden.hidden=true;return hidden;}
  if(name==='bilesen_kodu')s={...s,enum:['',...Object.keys(currentProject?.data?.u_kutuphane?.bilesenler||{})]};
  const raw=s;s=resolve(s,root);const untyped=!s.type&&!s.properties&&!s.enum;const type=s.type||(s.properties?'object':typeof value==='number'?'number':typeof value==='boolean'?'boolean':'string');const wrap=el('div','field');if(name)wrap.dataset.field=name;
  if(type==='object'){
    wrap.classList.add('wide');const set=el('fieldset'),legend=el('legend','',label(name));set.append(legend);const grid=el('div','form-grid');set.append(grid);wrap.append(set);let obj=value&&typeof value==='object'?value:defaultValue(s,root);if(!obj)obj={};
    if(!s.properties){
      const rows=el('div','wide');grid.append(rows);const valSchema=typeof s.additionalProperties==='object'?s.additionalProperties:{type:'string'};
      function drawMap(){rows.replaceChildren();for(const[k,v]of Object.entries(obj)){const row=el('div','map-row'),keyInput=el('input');keyInput.value=k;keyInput.placeholder='Özellik adı';keyInput.setAttribute('aria-label','Özellik adı');keyInput.onchange=()=>{const next=keyInput.value.trim();if(!next||next in obj&&next!==k){keyInput.value=k;return;}obj[next]=obj[k];if(next!==k)delete obj[k];onChange(obj);drawMap();};row.append(keyInput,field(valSchema,v,x=>{obj[k]=x;onChange(obj);},k,root,depth+1),button('Kaldır',()=>{delete obj[k];onChange(obj);drawMap();},'danger small'));rows.append(row);}}
      drawMap();grid.append(button('＋ Özellik ekle',()=>{let k='özellik';let i=1;while(k in obj)k='özellik '+i++;obj[k]=defaultValue(valSchema,root);onChange(obj);drawMap();},'secondary small'));return wrap;
    }
    if('id' in (s.properties||{})&&!obj.id)obj.id=crypto.randomUUID().replaceAll('-','');
    for(const[k,v]of Object.entries(s.properties||{})){if(k==='id')continue;grid.append(field(v,obj[k],x=>{obj[k]=x;onChange(obj);},k,root,depth+1));}return wrap;
  }
  if(type==='array'){
    wrap.classList.add('wide');const set=el('fieldset');set.append(el('legend','',label(name)));wrap.append(set);let arr=Array.isArray(value)?value:[];const rows=el('div');set.append(rows);
    function draw(){rows.replaceChildren();arr.forEach((v,i)=>{const row=el('div','array-row'),head=el('div','row-title',`${label(name)} · ${i+1}`);head.append(button('Kaldır',()=>{arr.splice(i,1);onChange(arr);draw();},'danger small'));row.append(head);row.append(field(s.items||{},v,x=>{arr[i]=x;onChange(arr);},'',root,depth+1));rows.append(row);});}
    draw();set.append(button('＋ Satır ekle',()=>{arr.push(defaultValue(s.items||{},root));onChange(arr);draw();},'secondary small'));return wrap;
  }
  const id='f-'+(++fieldCounter),lab=el('label','',label(name));lab.htmlFor=id;wrap.append(lab);let input;
  if(s.enum){input=el('select');s.enum.forEach(v=>{const o=el('option','',String(v));o.value=String(v);input.append(o);});input.value=String(value??s.enum[0]);input.onchange=()=>onChange(s.enum.find(v=>String(v)===input.value));}
  else if(type==='boolean'){input=el('input');input.type='checkbox';input.checked=!!value;input.onchange=()=>onChange(input.checked);}
  else if(type==='number'||type==='integer'){input=el('input');input.type='number';input.step=type==='integer'?'1':'any';input.value=value??'';if(s.minimum!==undefined)input.min=s.minimum;if(s.maximum!==undefined)input.max=s.maximum;input.oninput=()=>onChange(input.value===''?null:Number(input.value));}
  else{input=el('input');input.type='text';input.value=value??'';input.oninput=()=>onChange(untyped&&/^[-+]?\d+(\.\d+)?$/.test(input.value.trim())?Number(input.value):input.value);}
  input.id=id;if(s.description)input.title=s.description;wrap.append(input);if(s.description)wrap.append(el('small','',s.description));return wrap;
}
function renderResult(value,depth=0){
  if(value===null||value===undefined)return el('span','muted','—');
  if(typeof value!=='object'){if(typeof value==='string'&&value.length>200)return el('pre','result-text',value);return el('span','',typeof value==='number'?new Intl.NumberFormat(window.MEK?.locale||'tr-TR',{maximumFractionDigits:4}).format(value):typeof value==='boolean'?(value?'Evet':'Hayır'):String(value));}
  if(Array.isArray(value)){const div=el('div');if(!value.length)return el('span','muted','Kayıt yok');value.forEach((v,i)=>{if(typeof v==='object'&&v!==null){const details=el('details');details.open=value.length<4;details.append(el('summary','',`Satır ${i+1}`),renderResult(v,depth+1));div.append(details);}else div.append(el('div','',typeof v==='number'?`${i+1}: ${v.toLocaleString(window.MEK?.locale||'tr-TR',{maximumFractionDigits:3})}`:String(v)));});return div;}
  const table=el('table','result-table');const tbody=el('tbody');table.append(tbody);for(const[k,v]of Object.entries(value)){const row=el('tr'),key=el('td','',label(k)),val=el('td');val.append(renderResult(v,depth+1));row.append(key,val);tbody.append(row);}return table;
}
function chart(values){if(!Array.isArray(values)||values.length!==24)return null;const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 650 220');svg.classList.add('chart');svg.setAttribute('role','img');svg.setAttribute('aria-label','24 saatlik soğutma yükü grafiği');const max=Math.max(...values,1);for(let i=0;i<24;i++){const rect=document.createElementNS(ns,'rect');rect.setAttribute('x',30+i*25);rect.setAttribute('y',180-values[i]/max*145);rect.setAttribute('width',17);rect.setAttribute('height',values[i]/max*145);rect.setAttribute('fill','#21828b');rect.setAttribute('rx',2);const title=document.createElementNS(ns,'title');title.textContent=`${i}:00 · ${values[i].toFixed(1)} W`;rect.append(title);svg.append(rect);if(i%3===0){const text=document.createElementNS(ns,'text');text.setAttribute('x',30+i*25);text.setAttribute('y',205);text.setAttribute('font-size',10);text.setAttribute('fill','#78909e');text.textContent=i+':00';svg.append(text);}}return svg;}
function draftKey(){return `harezmi-draft-${window.harezmiProject}-${currentModule}`;}
function invalidate(){const hadResult=!!currentResult;lastResultId=null;currentResult=null;const p=$('#download-result'),expert=$('#download-expert'),hakedis=$('#download-hakedis');if(p)p.disabled=true;if(expert)expert.disabled=true;if(hakedis)hakedis.disabled=true;if(hadResult){const view=$('#result-view');if(view&&!view.querySelector('.dirty-note'))view.prepend(el('p','message dirty-note','Tasarım veya girdiler değişti. Aşağıdaki sonuç önceki hesaba aittir; güncel sonuç için yeniden hesaplayın.'));}try{localStorage.setItem(draftKey(),JSON.stringify(currentInput));}catch{}}
async function loadBridge(){
  const results=await api('/api/web/results'),heat=new Map(),cool=new Map();for(const r of results){if(r.module==='isi-kaybi'&&!heat.has(r.input.mahal_adi))heat.set(r.input.mahal_adi,r.result.toplam_w||0);if(r.module==='isi-kazanci'&&!cool.has(r.input.mahal_adi))cool.set(r.input.mahal_adi,r.result.pik_w||0);}
  const heating=[...heat.values()].reduce((a,b)=>a+b,0),cooling=[...cool.values()].reduce((a,b)=>a+b,0);
  if(!heating&&!cooling){toast('Önce mahal ısı kaybı veya ısı kazancı hesaplarını kaydedin.');return;}
  const fields={isi_yuku_w:heating,isi_yuku_kw:heating/1000,isitma_yuku_kw:heating/1000,sogutma_yuku_kw:cooling/1000,Q_kW:cooling/1000,mahal_debi:cooling/1000*300};let n=0;
  for(const[k,v]of Object.entries(fields)){if(k in currentInput&&v>0){currentInput[k]=v;n++;}}
  if(currentInput.ks){currentInput.ks.q_isitma_w=heating;currentInput.ks.q_duyulur_w=cooling;currentInput.ks.q_gizli_w=[...cool.keys()].reduce((total,name)=>total+(results.find(r=>r.module==='isi-kazanci'&&r.input.mahal_adi===name)?.result.insan_gizli_w||0),0);currentInput.ks.yuk_kaynagi='toplam';n++;}
  if(currentModule==='harici_sirkulasyon_pompasi_hesapla'){
    const pipes=results.find(r=>r.module==='boru');
    if(pipes){currentInput.harici_basinc_kullan=true;currentInput.dis_basinc_mss=pipes.result.emniyetli_kayip_mss;n++;}
  }
  invalidate();drawCalculation();toast(n?'Kayıtlı mahal toplamları forma aktarıldı.':'Bu hesapta otomatik aktarılacak alan yok; mahal sonuçlarını raporlamadan görebilirsiniz.');
}
async function calculationView(host){
  const preferred={5:'ahu-hucre',7:'vrf-tasarim',8:'havuz_motoru-havuz_projesi_hesapla',10:'yangin_motoru-yangin_projesi_hesapla'}[tab];const modules=catalog.modules.filter(m=>m.tab===tab).sort((a,b)=>(a.key===preferred?-1:0)-(b.key===preferred?-1:0));if(!modules.length){host.append(el('div','message error','Bu sekme için hesap yüklenemedi.'));return;}
  if(tab===4)host.append(menfezCatalogPanel());
  if(tab===13)host.append(ekbPanel());
  if(tab===16)host.append(quantityTakeoffPanel(),hakedisPanel());

  const selection=el('div','module-selector');selection.dataset.tour='selector';const select=el('select');select.id='module-select';select.setAttribute('aria-label','Alt modül');
  const search=el('input');search.type='search';search.placeholder='Modül ara (örn. kazan, VRF, EKB)';search.setAttribute('aria-label','Modül ara');search.style.maxWidth='250px';
  const favoritesKey='harezmi-favorites-'+tab;const favorites=new Set(JSON.parse(localStorage.getItem(favoritesKey)||'[]'));
  const options=()=>modules.slice().sort((a,b)=>(favorites.has(b.key)?1:0)-(favorites.has(a.key)?1:0));
  function drawOptions(){const q=search.value.trim().toLocaleLowerCase('tr-TR');const visible=options().filter(m=>!q||(m.label+' '+m.key).toLocaleLowerCase('tr-TR').includes(q));select.replaceChildren();for(const m of visible){const o=el('option','',(favorites.has(m.key)?'★ ':'')+m.label);o.value=m.key;select.append(o);}if(visible.length)select.value=currentModule&&visible.some(m=>m.key===currentModule)?currentModule:visible[0].key;else{const o=el('option','','Eşleşen modül yok');o.value='';select.append(o);}selection.querySelector('.module-count').textContent=`${visible.length}/${modules.length} alt modül`;}
  const favorite=button('☆ Favori',()=>{if(!select.value)return;favorites.has(select.value)?favorites.delete(select.value):favorites.add(select.value);localStorage.setItem(favoritesKey,JSON.stringify([...favorites]));drawOptions();toast(favorites.has(select.value)?'Favorilere eklendi.':'Favorilerden çıkarıldı.');},'secondary small');
  selection.append(search,select,favorite,el('span','module-count',`${modules.length} alt modül`));host.append(selection,el('div','',undefined));const container=el('div');container.id='calculation-container';host.append(container);
  search.oninput=drawOptions;drawOptions();
  select.onchange=()=>openModule(select.value);
  const query=new URLSearchParams(location.search),requested=query.get('module'),storedId=query.get('result');
  let stored=null;if(storedId){try{stored=(await api('/api/web/results')).find(r=>r.id===storedId)||null;}catch{}if(!stored)toast('Kayıtlı hesap bulunamadı; boş form açıldı.');}
  await openModule(stored?stored.module:modules.some(m=>m.key===requested)?requested:(select.value||modules[0].key),null,stored);
}
async function openModule(key,input,stored){const ticket=++moduleLoadVersion;currentModule=key;$('#module-select').value=key;document.dispatchEvent(new CustomEvent('mek:module',{detail:{module:key,tab}}));const schema=await api('/api/web/schema/'+encodeURIComponent(key));if(ticket!==moduleLoadVersion)return;currentSchema=schema;let saved=null;if(!input&&!stored){try{saved=(await api('/api/web/design/'+encodeURIComponent(key))).inputs;}catch{}}if(ticket!==moduleLoadVersion)return;currentInput=structuredClone(input||(stored&&stored.input)||saved||currentSchema.example);if(!input&&!stored){try{const storedDraft=JSON.parse(localStorage.getItem(draftKey()));if(storedDraft)currentInput={...currentInput,...Object.fromEntries(Object.entries(storedDraft).filter(([k])=>k in currentSchema.schema.properties))};}catch{}}currentResult=null;lastResultId=null;drawCalculation();document.dispatchEvent(new CustomEvent('mek:form-hazir',{detail:{module:key,tab}}));if(stored)await previewStored(stored);}
async function previewStored(record){
  if(!record||!record.result)return;
  currentResult=record.result;lastResultId=record.id;
  const host=$('#result-view');if(!host)return;host.replaceChildren();
  if(record.module==='enerji-saatlik')renderHourlyResult(host,record.result,record.id);
  else if(window.HarezmiVisuals)await window.HarezmiVisuals.render(host,record.id,record.result,'grafik');
  else host.append(renderResult(record.result));
  host.prepend(el('p','message dirty-note','Bu görünüm arşivdeki kayıtlı hesaptan açıldı. Tasarımı değiştirirseniz yeniden hesaplayın.'));
  for(const id of ['download-result','download-expert','download-hakedis']){const b=document.getElementById(id);if(b)b.disabled=false;}
  setTimeout(()=>host.scrollIntoView({block:'start'}),300);
}
function drawCalculation(){
  const host=$('#calculation-container');host.replaceChildren();const grid=el('div','workspace-grid'),left=panel(currentSchema.label,'Tasarım parametrelerini girin. Birimler alan adlarında gösterilir.'),right=panel('Hesap Sonuçları','Başarılı hesaplar aktif projeye otomatik kaydedilir.');left.dataset.tour='form';right.dataset.tour='sonuc-panel';grid.append(left,right);host.append(grid);
  const bridge=button('↗ Mahal sonuçlarını aktar',()=>loadBridge().catch(e=>toast(e.message)),'secondary small');left.append(bridge);bridge.style.marginBottom='18px';
  const docsBtn=button('ℹ Yöntem ve formüller',()=>{if(window.HarezmiDocs)window.HarezmiDocs.open(currentModule);else toast('Belge görüntüleyici yüklenemedi.');},'secondary small');docsBtn.title='Bu modülün yöntemi, formülleri, standartları ve kaynakları';left.querySelector('.panel-head').append(docsBtn);
  if(tab===2||tab===3){
    const rooms=currentProject.data.mahaller||[];
    if(rooms.length){
      const roomSelect=el('select');roomSelect.setAttribute('aria-label','Projedeki mahal');const placeholder=el('option','','Projedeki mahalden girdileri yükle…');placeholder.value='';roomSelect.append(placeholder);
      rooms.forEach((room,i)=>{const o=el('option','',room.ad);o.value=String(i);roomSelect.append(o);});roomSelect.onchange=()=>{if(roomSelect.value==='')return;const room=rooms[Number(roomSelect.value)];if(tab===2&&room.isi_kaybi_girdisi)currentInput={...structuredClone(currentSchema.example),...structuredClone(room.isi_kaybi_girdisi)};else{currentInput.mahal_adi=room.ad;currentInput.kisi_sayisi=room.kisi_sayisi||0;if(room.isi_kaybi_girdisi?.elemanlar)currentInput.elemanlar=structuredClone(room.isi_kaybi_girdisi.elemanlar);}invalidate();drawCalculation();toast('Mahal girdileri yüklendi. Yeniden hesaplayabilirsiniz.');};roomSelect.style.width='100%';roomSelect.style.marginBottom='18px';left.append(roomSelect);
    }
  }
  const form=el('form');form.id='calculation-form';const fields=el('div','form-grid');form.append(fields);for(const[k,s]of Object.entries(currentSchema.schema.properties||{}))fields.append(field(s,currentInput[k],v=>{currentInput[k]=v;invalidate();},k,currentSchema.schema));left.append(form);
  const advanced=el('details');advanced.append(el('summary','','Gelişmiş: JSON girdilerini düzenle'));const json=el('textarea');json.rows=8;json.style.width='100%';json.value=JSON.stringify(currentInput,null,2);advanced.addEventListener('toggle',()=>{if(advanced.open)json.value=JSON.stringify(currentInput,null,2);});advanced.append(json,button('JSON’u forma uygula',()=>{try{const v=JSON.parse(json.value);if(!v||Array.isArray(v)||typeof v!=='object')throw Error('Nesne bekleniyor.');currentInput=v;invalidate();drawCalculation();}catch(e){toast('JSON okunamadı: '+e.message);}},'secondary small'));left.append(advanced);
  const actions=el('div','actions form-actions'),run=el('button','btn','Hesapla ve Kaydet →');run.type='submit';run.dataset.tour='hesapla';actions.append(run,button('Örnek girdilere dön',()=>{currentInput=structuredClone(currentSchema.example);invalidate();drawCalculation();},'secondary'));form.append(actions);
  const result=el('div','results');result.id='result-view';result.dataset.tour='sonuc';const empty=el('div','result-empty');empty.append(el('div','symbol','∑'),el('strong','','Hesaplamaya hazır'),el('p','','Girdilerinizi tamamlayıp Hesapla düğmesine basın.'));result.append(empty);right.append(result);
  right.querySelector('.panel-head').append(button('↔ Alanı genişlet',()=>{grid.classList.toggle('expanded');requestAnimationFrame(()=>window.HarezmiVisuals?.charts.forEach(c=>c.resize()));},'secondary small'));
  const ra=el('div','actions'),pdf=button('↓ PDF raporu',()=>lastResultId&&download('/api/web/report/'+lastResultId),'secondary'),expert=button('↓ Uzman PDF',()=>lastResultId&&download('/api/web/report/expert/'+lastResultId),'secondary');pdf.id='download-result';pdf.disabled=true;expert.id='download-expert';expert.disabled=true;expert.title='Masaüstü motorlarıyla kapak, yöntem, girdi ve sonuç bölümleri';ra.append(pdf,expert);if(currentModule==='kesif'){const excel=button('↓ Hakediş Excel',()=>lastResultId&&download('/api/web/export/hakedis/'+lastResultId),'secondary');excel.id='download-hakedis';excel.disabled=true;ra.append(excel);}if(currentModule==='isi-kaybi'||currentModule==='isi-kazanci')ra.append(button('Tüm mahalleri hesapla',()=>runBatch(currentModule,result),'secondary'));ra.append(button('Yazdır',()=>window.print(),'secondary'));right.append(ra);
  if(window.HarezmiDesignEditors?.supports(currentModule)){
    const editor=panel();grid.prepend(editor);window.HarezmiDesignEditors.mount(editor,{module:currentModule,input:currentInput,schema:currentSchema.schema,getInput:()=>currentInput,onChange:next=>{window.HarezmiDesignState.syncInPlace(currentInput,next);invalidate();},save:async()=>{const module=currentModule,inputs=structuredClone(currentInput);const p=await api('/api/web/project');const saved=await api('/api/web/design/'+encodeURIComponent(module),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({inputs,revision:p.revision})});currentProject.revision=saved.revision;}});
  }
  form.onsubmit=async e=>{e.preventDefault();const submittedModule=currentModule,submittedInput=structuredClone(currentInput);run.disabled=true;run.textContent='Hesaplanıyor…';try{const data=await post('/api/web/calculate/'+encodeURIComponent(submittedModule),submittedInput);if(currentModule!==submittedModule||JSON.stringify(currentInput)!==JSON.stringify(submittedInput)){toast('Hesap başlangıcındaki girdiler kaydedildi. Değişen tasarım için yeniden hesaplayın.');return;}currentResult=data.result;if(data.revision){currentProject.revision=data.revision;currentProject=await api('/api/web/project');}lastResultId=data.id;result.replaceChildren();if(currentModule==='enerji-saatlik')renderHourlyResult(result,currentResult,data.id);else if(window.HarezmiVisuals)await window.HarezmiVisuals.render(result,data.id,currentResult);else result.append(renderResult(currentResult));pdf.disabled=lastResultId!==data.id;const expert=$('#download-expert'),hakedis=$('#download-hakedis');if(expert)expert.disabled=pdf.disabled;if(hakedis)hakedis.disabled=pdf.disabled;toast('Hesaplandı ve aktif projeye kaydedildi.');}catch(err){message(result,err.message,true);}finally{run.disabled=false;run.textContent='Hesapla ve Kaydet →';}};
}
async function runBatch(module,resultHost){
  if(!(currentProject.data.mahaller||[]).length){toast('Projede mahal yok. Proje Künyesi ekranından şablon oluşturun.');return;}
  try{
    const d=await post('/api/web/calculate/batch',{module});
    const box=resultHost||el('div');
    box.replaceChildren();const p=el('div','message');p.textContent=`${d.hesaplanan}/${d.toplam} mahal hesaplandı${d.hatali?` · ${d.hatali} hata`:''}.`;box.append(p);
    const table=el('table','data-table');const head=el('tr');for(const h of ['Mahal','Durum','Isı kaybı W','Isı kazancı W','Hata'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');
    for(const row of d.satirlar){const tr=el('tr');tr.append(el('td','',row.mahal),el('td','',row.durum),el('td','',String(row.sonuc?.toplam_w??'')),el('td','',String(row.sonuc?.pik_w??'')),el('td','',row.hata||''));body.append(tr);}
    table.append(body);box.append(table);toast(p.textContent);
  }catch(e){toast(e.message);}
}
async function projectView(host){
  const grid=el('div','workspace-grid'),main=panel('Proje Bilgileri','Künye ve mahalleri kaydedin; dosyalarınızı içe veya dışa aktarın.'),side=panel('Proje Dosyaları','Her proje için hesaplar ve U kütüphanesi ayrı tutulur.');grid.append(main,side);host.append(grid);
  const data=currentProject.data,kunye={...(data.kunye||{})};const form=el('form'),fields=el('div','form-grid');let name=currentProject.name;fields.append(field({type:'string'},name,v=>name=v,'proje_adi',{}));const defs={sehir:['İSTANBUL','ANKARA','İZMİR','BURSA','ANTALYA','KONYA','TRABZON'],ilce:'',mahalle:'',ada_parsel:'',blok:'',bina_tipi:['Konut','Ofis','Okul','Hastane','Otel','AVM','Spor Tesisi','Endüstriyel','Yüksek Bina'],adres:'',isveren:'',proje_muellifi:'',toplam_alan_m2:1000,kat_sayisi:3,bina_yuksekligi_m:9,bina_genisligi_m:24,dis_sicaklik_td:-3,yaz_kt:33,yaz_yt:24,isitma_sistemi:'Radyatör',sogutma_sistemi:'VRF',sicak_su:'Boyler',teknik_kat:'Bodrum Kat',ekb_hedef_sinif:'A Sınıfı',ges:'Yok',su_kazanimi:'Yok',atik_yonetimi:'Standart Evsel Atık',notlar:''};
  let presets=null;try{presets=await api('/api/web/project/defaults');}catch{}
  try{const u=await api('/api/sekme1/veriler');if(u.sehirler?.length)defs.sehir=u.sehirler;}catch{}
  if(presets){if(presets.sehirler?.length)defs.sehir=presets.sehirler;if(presets.bina_tipleri?.length)defs.bina_tipi=presets.bina_tipleri;const m=presets.mekanik_secenekler||{};const e=presets.enerji_secenekler||{};if(m.isitma_sistemi)defs.isitma_sistemi=m.isitma_sistemi;if(m.sogutma_sistemi)defs.sogutma_sistemi=m.sogutma_sistemi;if(m.sicak_su)defs.sicak_su=m.sicak_su;if(m.teknik_kat)defs.teknik_kat=m.teknik_kat;if(e.ekb_hedef_sinif)defs.ekb_hedef_sinif=e.ekb_hedef_sinif;if(e.ges)defs.ges=e.ges;if(e.su_kazanimi)defs.su_kazanimi=e.su_kazanimi;if(e.atik_yonetimi)defs.atik_yonetimi=e.atik_yonetimi;if(presets.varsayilan_sehir_bilgisi&&!kunye.sehir){Object.assign(kunye,presets.varsayilan_sehir_bilgisi);}}
  for(const[k,v]of Object.entries(defs)){const s=Array.isArray(v)?{type:'string',enum:v}:{type:typeof v==='number'?'number':'string'};kunye[k]??=Array.isArray(v)?v[0]:v;const node=field(s,kunye[k],x=>{kunye[k]=x;if(k==='sehir'&&presets){const info=(presets.sehir_bilgileri||{})[x];if(info){Object.assign(kunye,info);for(const [ik,iv]of Object.entries(info)){const target=form.querySelector(`[data-kunye="${ik}"]`);if(target)target.value=String(iv??'');}}}},k,{});const input=node.querySelector('input,select');if(input)input.dataset.kunye=k;fields.append(node);}
  form.append(fields);const mahalSchema={type:'array',items:{type:'object',properties:{ad:{type:'string',default:'Mahal 1'},alan_m2:{type:'number',default:30},yukseklik_m:{type:'number',default:3},kat:{type:'string',default:'Zemin'},kisi_sayisi:{type:'integer',default:2}}}};let mahaller=structuredClone(data.mahaller||[]);const roomfield=field(mahalSchema,mahaller,v=>mahaller=v,'mahaller',{});roomfield.style.marginTop='24px';form.append(roomfield);const save=el('button','btn','Proje Bilgilerini Kaydet');save.type='submit';const actions=el('div','actions');actions.append(save);form.append(actions);main.append(form);
  form.onsubmit=async e=>{e.preventDefault();save.disabled=true;try{currentProject=await api('/api/web/project',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,data:{...data,kunye,mahaller},revision:currentProject.revision})});await refreshProjects();toast('Proje bilgileri kaydedildi.');}catch(e){message(main,e.message,true);}finally{save.disabled=false;}};
  const newName=el('input');newName.placeholder='Yeni proje adı';newName.setAttribute('aria-label','Yeni proje adı');newName.style.width='100%';side.append(el('h3','','Yeni proje'),newName,button('＋ Proje oluştur',async()=>{try{const p=await post('/api/web/projects',{name:newName.value});localStorage.setItem('harezmi-project',p.id);location.reload();}catch(e){message(side,e.message,true);}},'secondary'));side.lastChild.style.marginTop='10px';
  const drop=el('div','file-drop');drop.append(el('h3','','Proje içe aktar'),el('p','muted','Masaüstü veya Harezmi MEK JSON dosyası'));const file=el('input');file.type='file';file.accept='.json,application/json';file.setAttribute('aria-label','Proje dosyası');drop.append(file);side.append(drop,button('Dosyayı içe aktar',async()=>{if(!file.files.length){toast('Önce JSON dosyası seçin.');return;}const fd=new FormData();fd.append('file',file.files[0]);try{const p=await api('/api/web/import',{method:'POST',body:fd});localStorage.setItem('harezmi-project',p.id);location.reload();}catch(e){message(side,e.message,true);}},'secondary'));
  const exports=el('div','actions');exports.append(button('↓ Projeyi JSON indir',()=>download('/api/web/export'),'secondary'),button('↓ Masaüstü JSON',()=>download('/api/web/export/desktop'),'secondary'),button('↓ SQLite yedeği (yönetici)',()=>download('/api/web/project/backup'),'secondary'));side.append(exports,el('p','message','Web dışa aktarımı künye, U kütüphanesi ve hesap geçmişini içerir. Masaüstü içe aktarımının özgün verileri de proje dosyasında korunur.'));side.append(projectLifecyclePanel());
  await projectExtras(host,data,presets,kunye);
  host.append(ekbPanel());

}
function projectLifecyclePanel(){
  const box=el('div');box.append(el('h3','','Proje yaşam döngüsü'));
  const copyName=el('input');copyName.placeholder=currentProject.name+' (kopya)';copyName.setAttribute('aria-label','Kopya proje adı');
  const actions=el('div','actions');
  actions.append(copyName,button('Projeyi kopyala',async()=>{try{const d=await post('/api/web/projects/'+currentProject.id+'/copy',{name:copyName.value||null});localStorage.setItem('harezmi-project',d.id);location.reload();}catch(e){toast(e.message);}},'secondary'),
    button('Projeyi sil',async()=>{const typed=prompt(`Silmek için proje adını yazın:\n${currentProject.name}`);if(typed!==currentProject.name){toast('Proje adı eşleşmedi.');return;}try{await api('/api/web/projects/'+currentProject.id,{method:'DELETE'});localStorage.removeItem('harezmi-project');location.href='/';}catch(e){toast(e.message);}},'danger'));
  box.append(actions);
  const rev=el('div');box.append(rev);
  async function revisions(){try{const d=await api('/api/web/project/revisions');rev.replaceChildren(el('h3','','Sürüm geçmişi'));if(!d.revisions.length){rev.append(el('p','muted','Henüz kayıtlı sürüm yok; proje kaydedildikçe burada listelenir.'));return;}for(const row of d.revisions.slice(0,20)){const line=el('div','report-row');line.append(el('span','',`Rev ${row.revision} · ${row.name}`),el('small','',new Date(row.created).toLocaleString('tr-TR')),button('Geri yükle',async()=>{if(!confirm(`Rev ${row.revision} geri yüklensin mi? Mevcut veri yeni revizyon olarak korunur.`))return;try{await post('/api/web/project/revisions/'+row.revision+'/restore',{});toast('Sürüm geri yüklendi.');location.reload();}catch(e){toast(e.message);}},'secondary small'));rev.append(line);}}catch(e){rev.replaceChildren(el('p','message error',e.message));}}
  revisions();return box;
}

async function projectExtras(host,data,presets,kunye){
  const p=panel('Mahal Şablonu, Toplu Hesap ve Proje Raporları','Bina tipine göre mahal listesi oluşturun; tüm mahalleri tek istekte hesaplayın ve proje çıktılarını indirin.');
  host.append(p);
  const info=kunye||data.kunye||{};const types=presets?.mahal_sablonlari||{};const type=el('select');type.setAttribute('aria-label','Bina tipi');for(const name of Object.keys(types))type.append(new Option(name,name));type.value=(info.bina_tipi&&types[info.bina_tipi])?info.bina_tipi:(Object.keys(types)[0]||'Konut');
  const height=el('input');height.type='number';height.min='2.4';height.step='0.1';height.value=info.bina_yuksekligi_m||3;height.setAttribute('aria-label','Mahal yüksekliği');
  const counts=el('div','form-grid');counts.style.marginTop='12px';
  function drawCounts(){counts.replaceChildren();for(const name of (types[type.value]||[])){const wrap=el('label','field');wrap.append(el('span','field-label',name));const input=el('input');input.type='number';input.min='0';input.max='500';input.value='1';input.dataset.room=name;wrap.append(input);counts.append(wrap);}}
  type.onchange=drawCounts;drawCounts();
  const actions=el('div','actions');actions.style.marginTop='12px';
  actions.append(button('Mahal listesini oluştur',async()=>{
    const adetler={};for(const input of counts.querySelectorAll('input[data-room]'))adetler[input.dataset.room]=Number(input.value||0);
    try{const d=await post('/api/web/project/mahaller/preset',{bina_tipi:type.value,adetler,yukseklik_m:Number(height.value||3),replace:true});currentProject.revision=d.revision;data.mahaller=d.mahaller;toast(`${d.eklenen} mahal oluşturuldu.`);await roomTable();}catch(e){message(p,e.message,true);}
  }));
  p.append(type,height,counts,actions);
  const summary=el('div');p.append(summary);
  async function roomTable(){
    summary.replaceChildren(el('p','muted','Mahal özeti yükleniyor…'));
    try{const d=await api('/api/web/project/rooms/summary');summary.replaceChildren();
      const k=el('div','kpis');for(const[t,v,u]of [['Mahal',d.mahaller.length,'kayıtlı'],['Isı kaybı',(d.toplam_isi_kaybi_w/1000).toFixed(2),'kW'],['Isı kazancı',(d.toplam_isi_kazanci_w/1000).toFixed(2),'kW']]){const n=el('div','kpi');n.append(el('small','',t),el('strong','',String(v)),el('span','',u));k.append(n);}summary.append(k);
      const table=el('table','data-table');table.append(el('thead',''));table.querySelector('thead').append(el('tr',''));for(const h of ['Mahal','Alan m²','Kat','Isı kaybı W','Isı kazancı W','Durum'])table.querySelector('tr').append(el('th','',h));
      const tbody=el('tbody');for(const row of d.mahaller){const tr=el('tr');for(const value of [row.ad,row.alan_m2,row.kat,row.isi_kaybi_w.toFixed(1),row.isi_kazanci_w.toFixed(1),row.durum])tr.append(el('td','',String(value)));tbody.append(tr);}table.append(tbody);summary.append(table);
    }catch(e){summary.replaceChildren();message(summary,e.message,true);}
  }
  await roomTable();
  const toolbar=el('div','actions');p.append(toolbar);
  for(const [label,module] of [['Tüm mahallerde ısı kaybı','isi-kaybi'],['Tüm mahallerde ısı kazancı','isi-kazanci']])toolbar.append(button(label,async()=>{
    if(!data.mahaller?.length){toast('Önce mahal listesi oluşturun.');return;}
    try{const d=await post('/api/web/calculate/batch',{module});toast(`${d.hesaplanan}/${d.toplam} mahal hesaplandı${d.hatali?` · ${d.hatali} hata`:''}.`);await roomTable();}catch(e){message(p,e.message,true);}
  },'secondary'));
  toolbar.append(button('Mahal Excel indir',()=>download('/api/web/project/rooms/export'),'secondary'));
  toolbar.append(button('Mahal PDF indir',()=>download('/api/web/report/project/rooms'),'secondary'));
  const output=el('div','actions');p.append(output);
  for(const [label,url] of [['Konsolide PDF','/api/web/report/project'],['Konsolide Excel','/api/web/report/project/excel'],['Proje sunumu (PPTX)','/api/web/report/project/pptx'],['BOM Excel','/api/web/report/project/bom.xlsx']])output.append(button('↓ '+label,()=>download(url),'secondary'));
  const importRow=el('div','actions');const file=el('input');file.type='file';file.accept='.xlsx,.xlsm';file.setAttribute('aria-label','Mahal Excel dosyası');importRow.append(file,button('Mahal Excel’den içe aktar',async()=>{if(!file.files.length){toast('Önce Excel dosyası seçin.');return;}const fd=new FormData();fd.append('file',file.files[0]);try{const d=await api('/api/web/project/rooms/import',{method:'POST',body:fd});currentProject.revision=d.revision;data.mahaller=d.mahaller;toast(`${d.okunan} mahal içe aktarıldı.`);await roomTable();}catch(e){message(p,e.message,true);}},'secondary'));p.append(importRow);
}
function ekbPanel(){
  const p=panel('Yaklaşık yıllık enerji ön değerlendirmesi','Proje künyesi ve U kütüphanesinden yıllık ısıtma enerjisi ihtiyacı.');
  const box=el('div'),kayit=currentProject.data.ekb_sonucu;
  function draw(veri,detay){
    box.replaceChildren();
    if(!veri){box.append(el('p','muted','Henüz EKB hesabı yok. Künye ve U kütüphanesini kaydedip hesaplayın.'));return;}
    const kpis=el('div','kpis');
    for(const [t,v,u] of [['Yaklaşık sınıf göstergesi',veri.ekb_sinifi,'Ön değerlendirme'],['Özgül tüketim',veri.ozgul_tuketim,'kWh/m²·yıl'],['Yıllık ihtiyaç',veri.yillik_tuketim_kwh,'kWh/yıl'],['Brüt alan',veri.brut_alan,'m²']]){
      const k=el('div','kpi');k.append(el('small','',t),el('strong','',String(v)),el('span','',u));kpis.append(k);
    }
    box.append(kpis);
    const not=el('p','section-note','Htrans '+veri.h_trans+' W/K · Hvent '+veri.h_vent+' W/K · Referans '+veri.referans_limit+' kWh/m²·yıl. Yaklaşık geometri ve derece-gün modeli; resmî EKB veya standart uygunluk belgesi değildir.');
    box.append(not);
    if(detay?.eksik_bilesenler?.length)box.append(el('p','message','Varsayılan U kullanılan kategoriler: '+detay.eksik_bilesenler.join(', ')));
  }
  draw(kayit?.sonuc,kayit);
  const actions=el('div','actions');
  actions.append(button('EKB hesapla',async()=>{
    actions.querySelector('button').disabled=true;
    try{const veri=await post('/api/web/ekb',{});currentProject.data.ekb_sonucu={sonuc:veri.sonuc,girdi:veri.girdi};currentProject.revision=veri.revision;draw(veri.sonuc,veri);toast('EKB sınıfı: '+veri.sonuc.ekb_sinifi);}
    catch(e){message(p,e.message,true);}
    finally{actions.querySelector('button').disabled=false;}
  }));
  p.append(box,actions);
  return p;
}

function menfezCatalogPanel(){
  const p=panel('Menfez Kataloğu','Excel/CSV ile firma ürünlerini aktif projeye yükleyin; menfez seçiminde kullanılır.');
  const ozet=el('div','section-note'),list=el('div','');
  const file=el('input');file.type='file';file.accept='.xlsx,.xlsm,.csv';file.setAttribute('aria-label','Menfez katalog dosyası');
  const actions=el('div','actions');
  actions.append(file,
    button('Kataloğu yükle',async()=>{
      if(!file.files.length){toast('Önce katalog dosyası seçin.');return;}
      const fd=new FormData();fd.append('file',file.files[0]);
      try{const d=await api('/api/web/menfez-katalog/import',{method:'POST',body:fd});currentProject.revision=d.revision;toast(`${d.eklenen} ürün eklendi, ${d.guncellenen} güncellendi.`);await yenile();if(currentModule==='hava-menfez_sec')await openModule(currentModule);}catch(e){message(p,e.message,true);}
    }),
    button('Şablon indir',()=>download('/api/web/menfez-katalog/sablon'),'secondary'),
    button('Kataloğu temizle',async()=>{
      if(!confirm('Projedeki kullanıcı menfez kataloğu silinsin mi?'))return;
      try{const d=await api('/api/web/menfez-katalog',{method:'DELETE'});currentProject.revision=d.revision;toast('Katalog temizlendi.');await yenile();}catch(e){message(p,e.message,true);}
    },'danger'));
  async function yenile(){
    try{const d=await api('/api/web/menfez-katalog');ozet.textContent=`${d.ozet.firma_sayisi} firma · ${d.ozet.urun_sayisi} kullanıcı ürünü. Standart firmalar: ${d.standart_firmalar.slice(0,6).join(', ')}${d.standart_firmalar.length>6?'…':''}`;
      list.replaceChildren();for(const f of d.ozet.firmalar){const row=el('div','report-row');row.append(el('strong','',f.firma),el('small','',`${f.tip_sayisi} tip · ${f.urun_sayisi} ürün`));list.append(row);}
      if(!d.ozet.firmalar.length)list.append(el('p','muted','Bu projede kullanıcı kataloğu yok; standart katalog kullanılıyor.'));
    }catch(e){message(p,e.message,true);}
  }
  p.append(ozet,actions,list);yenile();return p;
}

function hakedisPanel(){
  const p=panel('Hakediş Dönemleri ve Excel','Keşif kalemlerini Excel’den içe aktarın; hesaplanan dönemleri projede saklayın.');
  const file=el('input');file.type='file';file.accept='.xlsx,.xlsm,.csv';file.setAttribute('aria-label','Hakediş Excel dosyası');
  const actions=el('div','actions');
  actions.append(file,
    button('Excel’den içe aktar',async()=>{
      if(!file.files.length){toast('Önce hakediş dosyası seçin.');return;}
      const fd=new FormData();fd.append('file',file.files[0]);
      try{const d=await api('/api/web/import/hakedis',{method:'POST',body:fd});currentProject.revision=d.revision||currentProject.revision;toast(`${d.okunan_kalem} kalem içe aktarıldı.`);if(d.uyarilar?.length)message(p,d.uyarilar.join(' '));await openModule('kesif');await yenile();}catch(e){message(p,e.message,true);}
    }),
    button('Şablon indir',()=>download('/api/web/import/hakedis/sablon'),'secondary'),
    button('Hesaplanan dönemi kaydet',async()=>{
      if(!lastResultId){toast('Önce hakediş hesabını çalıştırın.');return;}
      try{await post('/api/web/hakedis/donemler',{result_id:lastResultId,donem:currentInput?.donem_tarihi||'',notlar:''});toast('Dönem kaydedildi.');await yenile();}catch(e){message(p,e.message,true);}
    }, 'secondary'),
    button('Kalemleri kütüphaneye ekle',async()=>{
      const kalemler=currentInput?.kalemler||[];
      if(!kalemler.length){toast('Önce keşif kalemleri yükleyin.');return;}
      try{const d=await post('/api/web/hakedis/kutuphane',{kalemler});currentProject.revision=d.revision;toast('Kalem kütüphanesi güncellendi.');await libYenile();}catch(e){message(p,e.message,true);}
    },'secondary'));
  const list=el('div',''),lib=el('div','');
  async function yenile(){
    try{const d=await api('/api/web/hakedis/donemler');list.replaceChildren();
      if(!d.donemler.length){list.append(el('p','muted','Kayıtlı hakediş dönemi yok.'));return;}
      d.donemler.forEach((x,i)=>{const row=el('div','report-row'),info=el('div','report-info');
        info.append(el('strong','',`${x.donem} · ${x.modul}`),el('small','',`${(x.result?.net_odenecek_tl??x.result?.net??'-')} TL · ${x.result_id}`));
        row.append(info,button('Sil',async()=>{try{await api('/api/web/hakedis/donemler/'+i,{method:'DELETE'});await yenile();}catch(e){toast(e.message);}},'danger small'));list.append(row);});
    }catch(e){message(p,e.message,true);}
  }
  async function libYenile(){
    try{const d=await api('/api/web/hakedis/kutuphane');lib.replaceChildren();
      const head=el('div','actions');head.append(el('h3','','İş kalemi kütüphanesi'),button('Temizle',async()=>{if(!confirm('Kalem kütüphanesi silinsin mi?'))return;const x=await api('/api/web/hakedis/kutuphane',{method:'DELETE'});currentProject.revision=x.revision;await libYenile();},'danger small'),
        button('Keşfe uygula',()=>{if(!currentInput){toast('Önce keşif modülünü açın.');return;}currentInput.kalemler=structuredClone(d.kalemler);drawCalculation();toast('Kütüphane keşif kalemlerine uygulandı.');},'secondary small'));
      lib.append(head);
      if(!d.kalemler.length){lib.append(el('p','muted','Kütüphane boş; Excel içe aktarımı kalemleri otomatik ekler.'));return;}
      for(const k of d.kalemler.slice(0,50)){const row=el('div','report-row');row.append(el('span','',`${k.poz} · ${k.aciklama}`),el('small','',`${k.birim||'adet'} · ${k.birim_fiyat_tl||0} TL`));lib.append(row);}
    }catch(e){message(p,e.message,true);}
  }
  p.append(actions,list,lib);yenile();libYenile();p.append(hakedisSettingsPanel());p.append(hakedisRealizationPanel());return p;
}


async function reportToolbar(p){
  const box=el('div','report-tools'),actions=el('div','actions');
  for(const [label,url] of [['Konsolide PDF','/api/web/report/project'],['Konsolide Excel','/api/web/report/project/excel'],['Proje sunumu (PPTX)','/api/web/report/project/pptx'],['BOM Excel','/api/web/report/project/bom.xlsx'],['Mahal raporları PDF','/api/web/report/project/rooms'],['Hakediş tam Excel','/api/web/hakedis/full-excel']])actions.append(button('↓ '+label,()=>download(url),'secondary'));
  const newName=el('input');newName.placeholder='Yeni proje adı';newName.setAttribute('aria-label','Yeni proje adı');newName.style.maxWidth='240px';
  actions.append(newName,button('＋ Proje oluştur',async()=>{if(!newName.value.trim()){toast('Proje adı yazın.');return;}try{const d=await post('/api/web/projects',{name:newName.value.trim()});localStorage.setItem('harezmi-project',d.id);location.reload();}catch(e){toast(e.message);}},'secondary'));
  box.append(actions);p.append(box);
}
async function bomPreview(p){
  const box=el('div');p.append(box);
  try{const d=await api('/api/web/report/project/bom');if(!d.kalemler.length){box.append(el('p','muted','BOM için henüz ürün/hesap verisi yok.'));return;}
    const table=el('table','data-table');const head=el('tr');for(const h of ['Kategori','Ürün / malzeme','Özellik','Adet'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');
    for(const row of d.kalemler.slice(0,80)){const tr=el('tr');tr.append(el('td','',row.kategori),el('td','',row.urun),el('td','',row.ozellik),el('td','',String(row.adet)));body.append(tr);}table.append(body);box.append(el('h3','','Malzeme listesi (BOM) · '+d.toplam+' kalem'),table);
  }catch(e){box.append(el('p','message error',e.message));}
}
function hakedisSettingsPanel(){
  const p=panel('Hakediş Proje Ayarları','Sözleşme, taraflar, kesinti oranları ve fiyat farkı katsayıları. Bu bilgiler hakediş hesabında kullanılır.');
  const form=el('form'),grid=el('div','form-grid');
  const fields={yuklenici:'Yüklenici',idare:'İdare',contract_amount:'Sözleşme bedeli (TL)',ihale_tarihi:'İhale tarihi',yer_teslim:'Yer teslim',is_suresi_gun:'İş süresi (gün)',musavir:'Müşavir',musavir_yetkili:'Müşavir yetkilisi',yuklenici_yetkili:'Yüklenici yetkilisi',kontrol_amiri:'Kontrol amiri',proje_muduru:'Proje müdürü',kdv_yuzde:'KDV %',tevkifat_yuzde:'Tevkifat %',stopaj_yuzde:'Stopaj %',gecici_kabul_yuzde:'Geçici kabul %',ek_teminat_yuzde:'Ek teminat %',avans_yuzde:'Avans kesintisi %',b_katsayisi:'B katsayısı'};
  const numeric=new Set(['contract_amount','is_suresi_gun','kdv_yuzde','tevkifat_yuzde','stopaj_yuzde','gecici_kabul_yuzde','ek_teminat_yuzde','avans_yuzde','b_katsayisi']);
  for(const [key,label] of Object.entries(fields)){const wrap=el('label','field');wrap.append(el('span','field-label',label));const input=el('input');input.dataset.setting=key;if(numeric.has(key)){input.type='number';input.step='0.01';}else input.type='text';wrap.append(input);grid.append(wrap);}
  form.append(grid);const actions=el('div','actions'),save=el('button','btn','Ayarları kaydet');save.type='submit';const msg=el('div');actions.append(save);form.append(actions);p.append(form,msg);
  async function load(){try{const d=await api('/api/web/hakedis/ayarlar');for(const input of form.querySelectorAll('input[data-setting]')){const key=input.dataset.setting;input.value=d[key]??'';}msg.replaceChildren();}catch(e){message(msg,e.message,true);}}
  form.onsubmit=async e=>{e.preventDefault();const body={};for(const input of form.querySelectorAll('input[data-setting]')){const key=input.dataset.setting;body[key]=input.value===''?null:(numeric.has(key)?Number(input.value):input.value);}try{const d=await post('/api/web/hakedis/ayarlar',body);currentProject.revision=d.revision;toast('Hakediş ayarları kaydedildi.');await load();}catch(err){message(msg,err.message,true);}};
  load();return p;
}

function hakedisRealizationPanel(){
  const p=panel('Fiziki Gerçekleşme ve Dönem Hakedişi','Keşif kalemlerine bu dönem miktarı veya kümülatif yüzde girin; fiziki ilerleme, imalat ve kesinti özeti anında hesaplanır.');
  const state={data:null,mode:'miktar'};const top=el('div','actions'),periodSelect=el('select');periodSelect.setAttribute('aria-label','Hakediş dönemi');top.append(periodSelect,button('Tüm proje Excel paketi',()=>download('/api/web/hakedis/full-excel'),'secondary'));p.append(top);
  const kpis=el('div'),tableBox=el('div'),form=el('form'),grid=el('div','form-grid');p.append(kpis,tableBox,form);
  const no=el('input');no.type='number';no.min='1';no.value='1';const tarih=el('input');tarih.type='date';tarih.value=new Date().toISOString().slice(0,10);const not=el('input');not.type='text';not.placeholder='Dönem notu';const mode=el('select');mode.append(new Option('Miktar gir','miktar'),new Option('Kümülatif yüzde gir','oran'));
  for(const [label,input] of [['Hakediş no',no],['Dönem tarihi',tarih],['Not',not],['Giriş türü',mode]]){const wrap=el('label','field');wrap.append(el('span','field-label',label),input);grid.append(wrap);}form.append(grid);
  const actions=el('div','actions'),save=el('button','btn','Dönemi kaydet ve hesapla');save.type='submit';actions.append(save);form.append(actions);const msg=el('div');p.append(msg);
  function draw(){const d=state.data;if(!d)return;kpis.replaceChildren();const k=el('div','kpis');for(const [t,v,u] of [['Fiziki ilerleme',d.fiziki_ilerleme_yuzde+'%',''],['Kümülatif imalat',Number(d.kumulatif_is_tutari_tl||0).toLocaleString('tr-TR'),'TL'],['Bu dönem',Number(d.bu_donem_is_tutari_tl||0).toLocaleString('tr-TR'),'TL'],['Net ödenecek',Number(d.hesap?.net_odenecek_tl??d.net_odenecek_tl??0).toLocaleString('tr-TR'),'TL']]){const n=el('div','kpi');n.append(el('small','',t),el('strong','',String(v)),el('span','',u));k.append(n);}kpis.append(k);
    if(d.hesap?.net_odenecek_yaziyla)kpis.append(el('p','section-note',d.hesap.net_odenecek_yaziyla));
    tableBox.replaceChildren();if(!d.kalemler?.length){tableBox.append(el('p','muted','Keşif kalemi yok; önce Excel içe aktarın veya keşif hesabını çalıştırın.'));return;}
    const table=el('table','data-table');const head=el('tr');for(const h of ['Poz','Açıklama','Sözleşme','Önceki','Bu dönem','Kümülatif','Kalan','Gerçekleşme %'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');
    for(const row of d.kalemler){const tr=el('tr');tr.append(el('td','',row.poz),el('td','',row.aciklama),el('td','',String(row.miktar)),el('td','',String(row.onceki_miktar)),el('td','',String(row.bu_donem_miktar)),el('td','',String(row.kumulatif_miktar)),el('td','',String(row.kalan_miktar)),el('td','',String(row.gerceklesme_yuzde)));body.append(tr);}table.append(body);tableBox.append(table);
    const roots=d.pursantaj_agaci?.children||[];
    if(roots.length){const tree=el('table','data-table pursantaj-table');const th=el('tr');for(const h of ['Grup / pursantaj','Sözleşme TL','Bu dönem TL','Kümülatif TL','Gerçekleşme %','Ağırlık %','Kalem'])th.append(el('th','',h));const thead=el('thead');thead.append(th);tree.append(thead);const tb=el('tbody');
      const addNode=(node,depth)=>{const tr=el('tr');tr.className='pursantaj-row level-'+depth;const name=el('td','',node.ad);name.style.paddingLeft=(8+depth*18)+'px';name.style.fontWeight=depth===0?'700':'500';tr.append(name,el('td','',Number(node.sozlesme_tl||0).toLocaleString('tr-TR')),el('td','',Number(node.bu_donem_tl||0).toLocaleString('tr-TR')),el('td','',Number(node.kumulatif_tl||0).toLocaleString('tr-TR')),el('td','',`${Number(node.gerceklesme_yuzde||0).toFixed(2)}%`),el('td','',`${Number(node.agirlik_yuzde||0).toFixed(2)}%`),el('td','',String(node.kalem_sayisi||0)));tb.append(tr);for(const child of node.children||[])addNode(child,depth+1);};
      for(const node of roots)addNode(node,0);tree.append(tb);tableBox.append(el('h3','','Pursantaj ağacı'),tree);
    }
    const inputTable=el('table','data-table');const ih=el('tr');for(const h of ['Poz','Açıklama','Giriş'])ih.append(el('th','',h));const ith=el('thead');ith.append(ih);inputTable.append(ith);const ib=el('tbody');
    for(const row of d.kalemler){const tr=el('tr');const input=el('input');input.type='number';input.step='0.001';input.min='0';input.dataset.poz=row.poz;input.value=String(d.donem?(state.mode==='oran'?row.gerceklesme_yuzde:row.bu_donem_miktar):0);input.setAttribute('aria-label',`${row.poz} ${state.mode}`);tr.append(el('td','',row.poz),el('td','',row.aciklama),el('td',''));tr.lastChild.append(input);ib.append(tr);}inputTable.append(ib);tableBox.append(el('h3','','Bu dönem girişleri'),inputTable);
    if(d.donem){no.value=d.donem.hakedis_no||no.value;tarih.value=(d.donem.tarih||'').slice(0,10)||tarih.value;not.value=d.donem.notlar||'';}
  }
  async function load(index){try{const d=await api('/api/web/hakedis/gerceklesme'+(index===undefined?'':'?index='+index));state.data=d;periodSelect.replaceChildren(new Option('Yeni dönem (henüz kaydedilmedi)','-1'));for(const [i,period] of (d.donemler||[]).entries())periodSelect.append(new Option(`#${period.hakedis_no} · ${period.tarih}`,''+i));if(index!==undefined)periodSelect.value=''+index;draw();}catch(e){message(msg,e.message,true);}}
  periodSelect.onchange=()=>load(Number(periodSelect.value));
  mode.onchange=()=>{state.mode=mode.value;draw();};
  form.onsubmit=async e=>{e.preventDefault();const miktarlar={},oranlar={};for(const input of tableBox.querySelectorAll('input[data-poz]')){const value=Number(input.value||0);if(!value)continue;if(state.mode==='oran')oranlar[input.dataset.poz]=value;else miktarlar[input.dataset.poz]=value;}
    try{const d=await post('/api/web/hakedis/gerceklesme',{hakedis_no:Number(no.value||1),tarih:tarih.value,notlar:not.value,miktarlar,oranlar});currentProject.revision=d.revision;toast(`Hakediş #${d.donem.hakedis_no} kaydedildi.`);await load((d.donemler||[]).findIndex(x=>x.id===d.donem.id));}catch(err){message(msg,err.message,true);}};
  load();return p;
}

function renderHourlyResult(host,d,resultId=null){
  if(!d||typeof d!=='object'){host.append(renderResult(d));return;}
  window.HarezmiVisuals?.clear();
  if(resultId)host.append(button('↓ Saatlik CSV indir',()=>download('/api/web/export/energy-hourly/'+resultId),'secondary'));
  const k=el('div','kpis');
  for(const [t,v,u] of [['Yıllık ısıtma',Number(d.yillik_isitma_kwh||0).toLocaleString('tr-TR'),'kWh'],['Yıllık soğutma',Number(d.yillik_sogutma_kwh||0).toLocaleString('tr-TR'),'kWh'],['Pik soğutma',Number(d.pik_sogutma_kw||0).toFixed(2),'kW'],['Yıllık maliyet',Number(d.yillik_maliyet_tl||0).toLocaleString('tr-TR'),'TL']]){const n=el('div','kpi');n.append(el('small','',t),el('strong','',String(v)),el('span','',u));k.append(n);}host.append(k);
  if(Array.isArray(d.aylik_isitma_kwh)&&typeof Chart!=='undefined'){
    const card=el('div','visual-card');card.append(el('h3','','Aylık enerji tüketimi'));
    const area=el('div','chart-area'),canvas=el('canvas');area.append(canvas);card.append(area);host.append(card);
    try{
      const months=['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara'];
      const tooltip={callbacks:{label(ctx){return ctx.dataset.label+': '+Number(ctx.raw).toLocaleString('tr-TR',{maximumFractionDigits:0})+' kWh';}}};
      const instance=new Chart(canvas,{type:'bar',data:{labels:months,datasets:[
        {label:'Isıtma',data:d.aylik_isitma_kwh,backgroundColor:'#c06938c0',borderColor:'#c06938',borderWidth:2},
        {label:'Soğutma',data:Array.isArray(d.aylik_sogutma_kwh)?d.aylik_sogutma_kwh:[],backgroundColor:'#117c83c0',borderColor:'#117c83',borderWidth:2}]},options:{responsive:true,maintainAspectRatio:false,animation:false,interaction:{mode:'index',intersect:false},plugins:{legend:{position:'bottom',labels:{boxWidth:12,font:{size:11}}},tooltip},scales:{y:{title:{display:true,text:'kWh'},beginAtZero:true}}}});
      if(window.HarezmiVisuals)window.HarezmiVisuals.charts.push(instance);
    }catch(e){card.append(el('p','message error','Aylık grafik çizilemedi: '+e.message));}
  }

  const graph=chart(d.tipik_gun_elektrik_kwh);if(graph){graph.setAttribute('aria-label','Yıllık ortalama saatlik elektrik tüketimi');host.append(el('h3','','Ortalama günlük elektrik profili'),graph);}
  if(Array.isArray(d.aylik_isitma_kwh)){const table=el('table','data-table');const head=el('tr');for(const h of ['Ay','Isıtma kWh','Soğutma kWh','Elektrik kWh','Doğalgaz kWh'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');for(let i=0;i<12;i++){const tr=el('tr');tr.append(el('td','',String(i+1)),el('td','',String(d.aylik_isitma_kwh[i]??0)),el('td','',String(d.aylik_sogutma_kwh?.[i]??0)),el('td','',String(d.aylik_elektrik_kwh?.[i]??0)),el('td','',String(d.aylik_dogalgaz_kwh?.[i]??0)));body.append(tr);}table.append(body);host.append(el('h3','','Aylık enerji'),table);}
  if(d.yontem)host.append(el('p','section-note',String(d.yontem)));
  if(Array.isArray(d.uyarilar)&&d.uyarilar.length){const ul=el('ul','inspection-notes');for(const text of d.uyarilar)ul.append(el('li','',text));host.append(ul);}
  const detail=el('details');detail.append(el('summary','','8760 saatlik ham profil (JSON)'),el('pre','inspect-text',JSON.stringify({saatlik_isitma_kw:d.saatlik_isitma_kw,saatlik_sogutma_kw:d.saatlik_sogutma_kw,saatlik_elektrik_kwh:d.saatlik_elektrik_kwh},null,0).slice(0,12000)));host.append(detail);
}
function energyDashboard(host,results){
  const p=panel('Enerji ve Karbon Göstergeleri','Son enerji hesabından yıllık maliyet, CO₂, doğalgaz ve birincil enerji özeti.');
  const result=results.find(r=>r.module==='enerji');
  const hourly=results.find(r=>r.module==='enerji-saatlik');
  if(!result&&!hourly){p.append(el('p','muted','Henüz enerji hesabı yok. Enerji Simülasyonu sekmesindeki “Yıllık enerji ve maliyet karşılaştırması” veya “8760 saatlik enerji profili” modülünü çalıştırın.'));host.append(p);return;}
  if(result){const d=result.result||{};const k=el('div','kpis');
    for(const [t,v,u] of [['CO₂',Number(d.co2_kg||0).toLocaleString('tr-TR'),'kg/yıl'],['Doğalgaz',Number(d.kazan_yakit_m3||0).toLocaleString('tr-TR'),'m³/yıl'],['Birincil enerji',Number(d.birincil_enerji_kwh||0).toLocaleString('tr-TR'),'kWh/yıl'],['Yıllık maliyet',Number(d.yillik_toplam_tl||0).toLocaleString('tr-TR'),'TL/yıl']]){const n=el('div','kpi');n.append(el('small','',t),el('strong','',String(v)),el('span','',u));k.append(n);}p.append(k,el('p','section-note',d.yontem||''));
    if(Array.isArray(d.aylik_isitma_kwh)){const table=el('table','data-table');const head=el('tr');for(const h of ['Ay','Isıtma kWh','Soğutma kWh'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');for(let i=0;i<12;i++){const tr=el('tr');tr.append(el('td','',String(i+1)),el('td','',String(d.aylik_isitma_kwh[i]??0)),el('td','',String(d.aylik_sogutma_kwh?.[i]??0)));body.append(tr);}table.append(body);p.append(table);}}
  if(hourly){p.append(el('h3','','8760 saatlik profil'));renderHourlyResult(p,hourly.result||{},hourly.id);}else p.append(el('p','muted','Saatlik profil için Enerji Simülasyonu sekmesindeki “8760 saatlik enerji profili” modülünü çalıştırın.'));
  host.append(p);
}
async function dashboard(host){
  const results=await api('/api/web/results'),summary=roomSummary(results),banner=el('div','project-banner');banner.append(el('div','eyebrow','AKTİF PROJE'),el('h2','',currentProject.name),el('p','',`${currentProject.data.kunye?.sehir||'Konum belirtilmedi'} · ${currentProject.data.kunye?.bina_tipi||'Bina tipi belirtilmedi'}`));host.append(banner);
  const kpis=el('div','kpis');for(const[t,v,u]of [['Kayıtlı mahal',(currentProject.data.mahaller||[]).length,'Proje künyesindeki mahaller'],['Isıtma yükü',(summary.heat/1000).toFixed(2),'kW · son mahal hesapları'],['Soğutma yükü',(summary.cool/1000).toFixed(2),'kW · son mahal hesapları'],['Hesap kaydı',results.length,'Bu projedeki kayıtlar']]){const k=el('div','kpi');k.append(el('small','',t),el('strong','',String(v)),el('span','',u));kpis.append(k);}host.append(kpis);
  energyDashboard(host,results);host.append(el('h2','','Tasarım modülleri'));const cards=el('div','card-grid');cards.style.marginTop='18px';for(const [id,title]of Object.entries(catalog.tabs)){const count=catalog.modules.filter(m=>m.tab===Number(id)).length;if(!count)continue;const a=el('a','module-card');a.href='/sekme'+id;a.append(el('div','number',String(id).padStart(2,'0')),el('h3','',title),el('p','',`${count} alt modül · Hesapla ve raporla →`));cards.append(a);}host.append(cards);if(catalog.errors.length)message(host,'Yüklenemeyen hesaplar: '+catalog.errors.map(e=>e.module+': '+e.error).join('\n'),true);
}
function roomSummary(results){const heat=new Map(),cool=new Map();for(const r of results){if(r.module==='isi-kaybi'&&!heat.has(r.input.mahal_adi))heat.set(r.input.mahal_adi,r.result.toplam_w||0);if(r.module==='isi-kazanci'&&!cool.has(r.input.mahal_adi))cool.set(r.input.mahal_adi,r.result.pik_w||0);}return {heat:[...heat.values()].reduce((a,b)=>a+b,0),cool:[...cool.values()].reduce((a,b)=>a+b,0)};}
async function reports(host){const p=panel('Hesap ve Rapor Arşivi','Kayıtlı girdileri yeniden açın veya PDF raporunu indirin.');host.append(p);await reportToolbar(p);await bomPreview(p);const rows=await api('/api/web/results');const bimLinks=(await api('/api/web/bim/links')).links;if(!rows.length){p.append(el('p','muted','Henüz kayıtlı hesap yok. Önce bir hesap modülünü çalıştırın.'));return;}for(const r of rows){const row=el('div','report-row'),info=el('div','report-info');info.append(el('strong','',r.label+(r.input.mahal_adi?' · '+r.input.mahal_adi:'')),el('small','',new Date(r.created).toLocaleString(window.MEK?.locale||'tr-TR')));const link=bimLinks.find(b=>b.result_id===r.id);if(link)info.append(el('small','message'+(link.stale?' error':''),link.stale?'BIM modeli değişti: güncel tasarım için yeniden hesaplayın.':'BIM elemanı: '+link.name+' · '+link.guid));const actions=el('div','actions');const panelModule=catalog.modules.find(m=>m.key===r.module);if(panelModule)actions.append(button('Panoyu aç',()=>{location.href=`/sekme${panelModule.tab}?result=${encodeURIComponent(r.id)}`;},'secondary small'));actions.append(button('PDF indir',()=>download('/api/web/report/'+r.id),'secondary small'),button('Uzman PDF',()=>download('/api/web/report/expert/'+r.id),'secondary small'));if(r.module==='kesif')actions.append(button('Hakediş Excel',()=>download('/api/web/export/hakedis/'+r.id),'secondary small'));actions.append(button('Sil',async()=>{if(!confirm('Bu hesap kaydı silinsin mi?'))return;try{await api('/api/web/results/'+r.id,{method:'DELETE'});toast('Hesap kaydı silindi.');location.reload();}catch(e){toast(e.message);}},'danger small'));const mod=catalog.modules.find(m=>m.key===r.module);if(mod)actions.append(button('Girdileri aç',()=>{localStorage.setItem(`harezmi-draft-${window.harezmiProject}-${r.module}`,JSON.stringify(r.input));location.href=`/sekme${mod.tab}?module=${encodeURIComponent(r.module)}`;},'secondary small'));const detail=el('details');detail.append(el('summary','','Sonucu göster'),renderResult(r.result));info.append(detail);row.append(info,actions);p.append(row);}}
function inspectView(host){
  const kind=tab===14?'pdf':'dxf',p=panel(kind.toUpperCase()+' Dosya Denetimi','U değeri/mahal çıkarımı, standart kontrolü ve projeye aktarım · En fazla 25 MB');host.append(p);
  p.append(el('p','section-note',kind==='pdf'?'PDF metninden U değerleri ve mahal satırları çıkarılır; metin katmanı yoksa yerel OCR (PyMuPDF + RapidOCR) devreye girer. Sonuçlar TS 825/ASHRAE limitleriyle karşılaştırılır ve seçilenler projeye aktarılır.':'DXF katmanları, sembolleri ve etiketleri disiplin kurallarıyla çapraz denetlenir; .dwg dosyaları ODA File Converter/LibreDWG varsa otomatik DXF’e çevrilir.'));
  api('/api/web/system/capabilities').then(c=>{const item=kind==='pdf'?c.ocr:c.dwg;const text=kind==='pdf'?`Yerel OCR: ${item.available?'hazır':'kapalı'} · ${item.engine||''}`:`DWG dönüştürücü: ${item.available?item.converter:'bulunamadı'}${item.available?'':' · HAREZMI_ODA_CONVERTER ayarlayın veya DXF yükleyin'}`;p.append(el('p','muted',text));}).catch(()=>{});
  let discipline=null;if(kind==='dxf'){discipline=el('select');for(const [key,label] of [['havalandirma','Havalandırma'],['isitma','Isıtma'],['sihhi','Sıhhi Tesisat'],['yangin','Yangın']])discipline.append(new Option(label,key));discipline.setAttribute('aria-label','Denetim disiplini');p.append(discipline);}
  const drop=el('div','file-drop'),file=el('input');file.type='file';file.accept=kind==='pdf'?'.pdf':'.dxf,.dwg';file.setAttribute('aria-label',kind.toUpperCase()+' dosyası');drop.append(file);p.append(drop);
  let raporFile=null;if(kind==='dxf'){raporFile=el('input');raporFile.type='file';raporFile.accept='.pdf';raporFile.setAttribute('aria-label','Karşılaştırılacak PDF raporu (isteğe bağlı)');const raporWrap=el('div','file-drop');raporWrap.append(el('p','muted','İsteğe bağlı: menfez/radyatör sayısı için PDF raporu ekleyin (çapraz denetim).'),raporFile);p.append(raporWrap);}
  const result=el('div','results'),run=button('Dosyayı denetle',async()=>{
    if(!file.files.length){toast('Önce bir dosya seçin.');return;}run.disabled=true;result.replaceChildren(el('p','muted','Dosya okunuyor ve çıkarım yapılıyor…'));
    try{const fd=new FormData();fd.append('file',file.files[0]);if(raporFile?.files?.length)fd.append('rapor',raporFile.files[0]);const qs=kind==='dxf'?'?disiplin='+encodeURIComponent(discipline.value):'';const data=await api('/api/web/inspect/'+kind+qs,{method:'POST',body:fd});result.replaceChildren();if(kind==='pdf')renderPdfInspection(result,data);else renderDxfInspection(result,data);}
    catch(e){result.replaceChildren();message(result,e.message,true);}finally{run.disabled=false;}
  });p.append(run,result);
}
function inspectKpis(data){
  const k=el('div','kpis');const items=data.tur==='pdf'?[['Sayfa',data.sayfa_sayisi,''],['Bileşen',data.kontrol_ozeti?.bilesen??0,'U değeri'],['Mahal',data.kontrol_ozeti?.mahal??0,'çıkarıldı'],['Limit üstü',data.kontrol_ozeti?.limit_ustu??0,'bileşen']]:[['Katman',data.denetim_ozeti?.katman_sayisi??0,''],['Metin',data.denetim_ozeti?.metin_sayisi??0,'etiket'],['Nesne',data.denetim_ozeti?.varlik_sayisi??0,''],['Uyarı',data.uyarilar?.length??0,'']];
  for(const [t,v,u] of items){const n=el('div','kpi');n.append(el('small','',t),el('strong','',String(v)),el('span','',u));k.append(n);}return k;
}
function renderPdfInspection(host,data){
  host.append(inspectKpis(data));
  if(data.ocr?.ocr_applied)host.append(el('p','section-note',`OCR uygulandı · sayfa ${data.ocr.ocr_pages?.join(', ')||'-'} · ortalama güven ${data.ocr.ocr_score??'-'}. Ondalık ayırıcı ve sembolleri doğrulayın.`));
  if(data.ocr?.errors?.length)host.append(el('p','message error','OCR notları: '+data.ocr.errors.join('; ')));
  if(data.limitler)host.append(el('p','section-note',`${data.limitler.sehir} · bölge ${data.limitler.bolge} · Td ${data.limitler.td} °C · limitler: duvar ${data.limitler.duvar}, çatı ${data.limitler.cati}, taban ${data.limitler.taban}, pencere ${data.limitler.pencere} W/m²K.`));
  if(data.uyarilar?.length){const w=el('ul','inspection-warnings');for(const text of data.uyarilar)w.append(el('li','',text));host.append(el('h3','','Uyarılar'),w);}
  const components=el('div');host.append(el('h3','','Yapı bileşenleri'),components);
  if(!data.bilesenler?.length)components.append(el('p','muted','U bileşeni çıkarılamadı.'));
  else{const table=el('table','data-table');const head=el('tr');for(const h of ['Aktar','Kod','U','Limit','Tip','Durum','Açıklama'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');
    for(const row of data.bilesenler){const tr=el('tr');const check=el('input');check.type='checkbox';check.checked=row.durum==='uygun'||row.durum==='limit üstü';check.dataset.kod=row.kod;const c=el('td');c.append(check);tr.append(c,el('td','',row.kod),el('td','',String(row.u)),el('td','',String(row.limit??'-')),el('td','',row.limit_tipi||row.tip||''),el('td','',row.durum),el('td','',row.aciklama||''));body.append(tr);}table.append(body);components.append(table);}
  const rooms=el('div');host.append(el('h3','','Mahaller'),rooms);
  if(!data.mahaller?.length)rooms.append(el('p','muted','Mahal satırı çıkarılamadı.'));
  else{const table=el('table','data-table');const head=el('tr');for(const h of ['Aktar','Mahal','Alan m²','Eleman'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');
    for(const row of data.mahaller){const tr=el('tr');const check=el('input');check.type='checkbox';check.checked=true;check.dataset.mahal=row.ad;const c=el('td');c.append(check);tr.append(c,el('td','',row.ad),el('td','',String(row.alan_m2??'')),el('td','',String(row.elemanlar?.length??0)));body.append(tr);}table.append(body);rooms.append(table);}
  const actions=el('div','actions');const msg=el('div');actions.append(button('Seçilenleri projeye aktar',async()=>{
    const secili=data.bilesenler?.filter(row=>components.querySelector(`input[data-kod="${CSS.escape(row.kod)}"]`)?.checked)||[];
    const mahaller=data.mahaller?.filter(row=>rooms.querySelector(`input[data-mahal="${CSS.escape(row.ad)}"]`)?.checked)||[];
    if(!secili.length&&!mahaller.length){toast('Aktarılacak kayıt seçin.');return;}
    try{const d=await post('/api/web/inspect/pdf/import',{bilesenler:secili,mahaller,dosya:data.dosya,sehir:data.limitler?.sehir});currentProject.revision=d.revision;currentProject=await api('/api/web/project');toast(`${d.bilesen_eklenen} bileşen ve ${d.mahal_eklenen} mahal projeye aktarıldı.`);}catch(e){message(msg,e.message,true);}
  }));host.append(actions,msg);
  const detail=el('details');detail.append(el('summary','','Çıkarılan metni göster'),el('pre','inspect-text',data.metin_onizleme||''));host.append(detail);
}
function renderDxfInspection(host,data){
  host.append(inspectKpis(data));
  if(data.donusturucu)host.append(el('p','section-note',`${data.kaynak_dosya||'DWG'} → DXF dönüşümü: ${data.donusturucu}. Katman, ölçek ve sembol sadakatini kontrol edin.`));
  if(data.onizleme_svg){const box=el('div','dxf-preview');box.innerHTML=data.onizleme_svg;host.append(box);}
  if(data.uyarilar?.length){const w=el('ul','inspection-warnings');for(const text of data.uyarilar)w.append(el('li','',text));host.append(el('h3','','Denetim uyarıları'),w);}
  if(data.bilgi_notlari?.length){const w=el('ul','inspection-notes');for(const text of data.bilgi_notlari)w.append(el('li','',text));host.append(el('h3','','Bilgi notları'),w);}
  if(data.hatalar?.length)host.append(el('p','message error','DXF bütünlük hataları: '+data.hatalar.slice(0,5).join('; ')));
  const table=el('table','data-table');const head=el('tr');for(const h of ['Katman','Renk','Açık','Kilitli','Nesne'])head.append(el('th','',h));const thead=el('thead');thead.append(head);table.append(thead);const body=el('tbody');
  for(const layer of data.katmanlar||[]){const tr=el('tr');tr.append(el('td','',layer.ad),el('td','',String(layer.renk)),el('td','',layer.acik?'Evet':'Hayır'),el('td','',layer.kilitli?'Evet':'Hayır'),el('td','',String(data.katman_geometri?.[layer.ad]?.toplam??0)));body.append(tr);}table.append(body);host.append(el('h3','','Katmanlar'),table);
  const actions=el('div','actions');actions.append(button('Denetim sonucunu projeye işle',async()=>{try{const d=await post('/api/web/inspect/dxf/import',{dosya:data.dosya,disiplin:data.denetim?.disiplin,rapor_sayilari:data.rapor_sayilari||{}});currentProject.revision=d.revision;toast('DXF denetim özeti projeye kaydedildi.');}catch(e){toast(e.message);}}));host.append(actions);
}

function assistantView(host){const p=panel('Proje Asistanı','Yerel Ollama modeliyle aktif proje ve son hesaplar üzerinden konuşun.');host.append(p);p.append(el('p','section-note','Bu ekran bilgisayarınızdaki Ollama servisini kullanır (127.0.0.1:11434). Model adı kurulu modelle eşleşmelidir.'));const model=el('input');model.value='mistral';model.placeholder='Ollama model adı';model.setAttribute('aria-label','Ollama model adı');p.append(model);const log=el('div','chat-log'),form=el('form'),input=el('textarea');input.rows=4;input.style.width='100%';input.style.marginTop='18px';input.placeholder='Projedeki hesapları değerlendirmek için sorunuzu yazın…';input.setAttribute('aria-label','Asistana sorunuz');input.required=true;const send=el('button','btn','Soruyu Gönder');send.type='submit';const voice=button('🎤 Sesle sor',()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){toast('Bu tarayıcı ses tanımayı desteklemiyor.');return;}const rec=new SR();rec.lang='tr-TR';rec.interimResults=false;rec.onresult=ev=>{const text=ev.results[0][0].transcript;input.value=text;form.requestSubmit();};rec.onerror=()=>toast('Ses tanıma hatası. Mikrofon iznini kontrol edin.');rec.start();toast('Dinleniyor…');},'secondary');if(!(window.SpeechRecognition||window.webkitSpeechRecognition)){voice.disabled=true;voice.title='Tarayıcı ses tanımayı desteklemiyor.';}form.append(input,send,voice);p.append(log,form);form.onsubmit=async e=>{e.preventDefault();send.disabled=true;const text=input.value;log.append(el('div','chat-bubble user',text));input.value='';try{const data=await post('/api/web/assistant',{message:text,model:model.value});const bubble=el('div','chat-bubble',data.response);log.append(bubble);const read=button('🔊 Yanıtı oku',()=>{if(!('speechSynthesis'in window)){toast('Bu tarayıcı metin okumayı desteklemiyor.');return;}const u=new SpeechSynthesisUtterance(data.response);u.lang='tr-TR';speechSynthesis.cancel();speechSynthesis.speak(u);},'secondary small');log.append(read);}catch(e){message(log,e.message,true);}finally{send.disabled=false;log.scrollTop=log.scrollHeight;}};host.append(assistantTools(),agentPanel());}
function assistantTools(){
  const p=panel('Proje İçi Arama, Dosya ve Görsel Analizi','Asistanın kullandığı proje bağlamını arayın; PDF/Excel dosyası veya görsel yükleyerek yerel modelle analiz edin.');
  const search=el('div'),sinput=el('input');sinput.placeholder='Örn: kazan seçimi, daire ısı kaybı, hakediş';sinput.setAttribute('aria-label','Proje içi arama');const sresults=el('div');
  search.append(el('h3','','Proje içi arama'),sinput,button('Ara',async()=>{try{const d=await post('/api/web/assistant/search',{query:sinput.value,limit:10});sresults.replaceChildren();for(const row of d.sonuclar){const item=el('div','report-row');item.append(el('strong','',`${row.tur} · ${row.baslik}`),el('small','',row.ozet));sresults.append(item);}if(!d.sonuclar.length)sresults.append(el('p','muted','Eşleşen kayıt yok.'));}catch(e){message(sresults,e.message,true);}},'secondary'),sresults);
  const fileBox=el('div'),file=el('input');file.type='file';file.accept='.pdf,.xlsx,.xlsm,.csv,.json,.txt,.md,.png,.jpg,.jpeg,.webp,.tif,.tiff';file.setAttribute('aria-label','Analiz dosyası');const fileOut=el('pre','inspect-text');
  fileBox.append(el('h3','','Dosya analizi'),file,button('Dosyayı çıkar',async()=>{if(!file.files.length){toast('Dosya seçin.');return;}const fd=new FormData();fd.append('file',file.files[0]);try{const d=await api('/api/web/assistant/file',{method:'POST',body:fd});fileOut.textContent=(d.ozet||'')+'\n\n---\n'+(d.metin||'').slice(0,6000);toast(`${d.dosya} · ${d.metin_uzunlugu} karakter çıkarıldı.`);}catch(e){toast(e.message);}},'secondary'),fileOut);
  const visionBox=el('div'),image=el('input');image.type='file';image.accept='image/*';image.setAttribute('aria-label','Görsel dosyası');const prompt=el('input');prompt.value='Bu görseldeki mekanik tesisat unsurlarını, etiketleri ve okunabilir değerleri açıkla.';prompt.setAttribute('aria-label','Görsel sorusu');const visionOut=el('pre','inspect-text');
  visionBox.append(el('h3','','Görsel analizi (yerel Ollama)'),image,prompt,button('Görseli analiz et',async()=>{if(!image.files.length){toast('Görsel seçin.');return;}const data=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=reject;r.readAsDataURL(image.files[0]);});try{const d=await post('/api/web/assistant/vision',{prompt:prompt.value,model:'llava',image_base64:data});visionOut.textContent=d.response;}catch(e){visionOut.textContent=e.message;}},'secondary'),visionOut);
  const voiceBox=el('div'),voiceFile=el('input');voiceFile.type='file';voiceFile.accept='.wav,audio/wav';voiceFile.multiple=true;voiceFile.setAttribute('aria-label','Ses profili WAV kayıtları');const voiceOut=el('p','muted');
  voiceBox.append(el('h3','','Ses profili (hafif doğrulama)'),el('p','section-note','1–3 adet WAV kaydı yükleyin. Profil yalnızca bu projede ve yerel veritabanında tutulur; biyometrik güvenlik sertifikası değildir.'),voiceFile,
    button('Profili kaydet',async()=>{if(!voiceFile.files.length){toast('WAV kaydı seçin.');return;}const fd=new FormData();for(const f of voiceFile.files)fd.append('files',f);try{const d=await api('/api/web/assistant/voice/enroll',{method:'POST',body:fd});if(d.revision)currentProject.revision=d.revision;voiceOut.textContent=`Profil kaydedildi · ${d.ornek_sayisi} örnek · tutarlılık ${d.tutarlilik}`;toast('Ses profili kaydedildi.');}catch(e){voiceOut.textContent=e.message;}},'secondary'),
    button('Kayıtla doğrula',async()=>{if(!voiceFile.files.length){toast('Doğrulama için WAV kaydı seçin.');return;}const fd=new FormData();fd.append('file',voiceFile.files[0]);try{const d=await api('/api/web/assistant/voice/verify',{method:'POST',body:fd});voiceOut.textContent=`${d.dogrulandi?'Doğrulandı':'Eşleşmedi'} · benzerlik ${d.benzerlik} / eşik ${d.esik}`;toast(d.dogrulandi?'Ses profili doğrulandı.':'Ses profili eşleşmedi.');}catch(e){voiceOut.textContent=e.message;}},'secondary'),voiceOut);
  p.append(search,fileBox,visionBox,voiceBox);return p;
}

function agentPanel(){
  const p=panel('Hesap Ajanı','Araç seçen ajan; proje tasarımı veya doğrulanmış örnekle hesabı çalıştırır. Ollama yoksa kural tabanlı planlayıcı kullanılır.');
  const msg=el('textarea');msg.rows=3;msg.style.width='100%';msg.placeholder='Örn: Isı kaybı hesabını çalıştır · /hesapla hava-fan_sec · EKB sınıfını hesapla';msg.setAttribute('aria-label','Ajan isteği');
  const useLlm=el('input');useLlm.type='checkbox';useLlm.id='agent-llm';useLlm.style.width='16px';useLlm.style.height='16px';
  const llmLabel=el('label','', 'Model ile planla (Ollama)');llmLabel.htmlFor='agent-llm';llmLabel.style.display='inline-flex';llmLabel.style.gap='7px';llmLabel.style.alignItems='center';
  const run=button('Ajanı çalıştır',async()=>{
    if(!msg.value.trim()){toast('Bir istek yazın.');return;}
    run.disabled=true;out.replaceChildren();
    try{
      const d=await post('/api/web/assistant/agent',{message:msg.value.trim(),model:'mistral',use_llm:useLlm.checked,execute:true});
      const head=el('div','message');head.textContent=`Araç: ${d.tool}${d.module?' · '+d.module:''}${d.input_source?' · '+d.input_source:''} · ${d.summary||''}`;out.append(head);
      if(d.plan?.reason)out.append(el('p','section-note','Plan gerekçesi: '+d.plan.reason+(d.plan.llm?' (model)':' (kural)')));
      if(d.note)out.append(el('p','section-note',d.note));
      const data=el('pre');data.style.whiteSpace='pre-wrap';data.style.maxHeight='380px';data.style.overflow='auto';
      data.textContent=JSON.stringify(d.result??d,null,2).slice(0,8000);out.append(data);
      if(d.id)out.append(button('PDF raporunu indir',()=>download('/api/web/report/'+d.id),'secondary'));
      if(d.tool==='hesapla')toast('Hesap tamamlandı ve projeye kaydedildi.');
    }catch(e){message(out,e.message,true);}
    finally{run.disabled=false;}
  });
  const out=el('div');
  const actions=el('div','actions');actions.append(run,llmLabel);llmLabel.prepend(useLlm);
  p.append(msg,actions,out);return p;
}


document.addEventListener('DOMContentLoaded',async()=>{
  const nav=$(`[data-nav="${tab}"]`);if(nav){nav.classList.add('active');nav.setAttribute('aria-current','page');}const host=$('#workspace');
  // Sekme 1 (Isıl Performans / U hesabı) arayüzünü sekme1.html içindeki Alpine uygulaması kurar.
  // Çalışma alanı bu sekmeyi devralırsa #workspace boşaltılır ve U hesabı ekranı kaybolur.
  if(tab===1){try{await refreshProjects();}catch{}return;}
  try{await refreshProjects();if(!host)return;catalog=await api('/api/web/catalog');host.replaceChildren();if(tab===19){const bim=await import('/static/js/bim_view.js?v=20261125-u1');await bim.mount(host,{api,post,field,renderResult,project:window.harezmiProject});}else if(tab===0)await projectView(host);else if(tab===18)await dashboard(host);else if(tab===12)await reports(host);else if(tab===14||tab===15)inspectView(host);else if(tab===17)assistantView(host);else await calculationView(host);}catch(e){if(host){host.replaceChildren();message(host,e.message,true);}else toast(e.message);}
});



function quantityTakeoffPanel(){
 const p=panel('DXF / IFC otomatik miktar çıkarımı','Çizim/model miktarlarını birimleri ve kaynaklarıyla çıkarın. Taslak oluşturmak rapor hakkı tüketmez.');
 p.append(el('p','section-note','DXF: modelspace çizgi, yay, çember, polyline ve dönüştürülebilen bloklar. IFC: seçtiğiniz türlerin açık miktarları; eksik miktar geometriden tahmin edilmez. Çizgi uzunluğu otomatik olarak fiziksel boru veya kanal sayılmaz.'));
 const file=el('input');file.type='file';file.accept='.dxf,.ifc';file.setAttribute('aria-label','Metraj kaynak dosyası');p.append(file);
 const unit=el('select');unit.setAttribute('aria-label','DXF çizim birimi');for(const [value,label]of [['','DXF dosyasındaki birim'],['mm','Milimetre'],['cm','Santimetre'],['m','Metre'],['in','İnç'],['ft','Feet']])unit.append(new Option(label,value));p.append(unit);
 const names=el('input');names.value='Length,NetArea,NetVolume';names.setAttribute('aria-label','IFC miktar adları');p.append(el('label','','IFC miktar adları (virgülle)'),names);
 const types=el('input');types.value='IfcFlowSegment,IfcFlowTerminal,IfcFlowFitting';types.setAttribute('aria-label','IFC eleman türleri');p.append(el('label','','IFC eleman türleri (virgülle)'),types);
 const output=el('div'),actions=el('div','actions');let draft=null;
 const report=button('Metraj raporu oluştur',()=>{if(draft)download('/api/web/report/'+encodeURIComponent(draft.id));});report.disabled=true;
 const csv=button('Keşif için CSV indir',()=>{
  if(!draft)return;const safe=x=>{let v=String(x??'');if(/^[\s]*[=+@-]|^[\t\r\n]/.test(v))v="'"+v;return '"'+v.replaceAll('"','""')+'"';};
  const rows=[['poz','aciklama','birim','miktar','birim_fiyat_tl'],...draft.result.ozet.map((r,i)=>['M'+(i+1),r.grup+' · '+r.aciklama,r.birim,r.miktar,0])];
  const blob=new Blob(['\ufeff'+rows.map(r=>r.map(safe).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=el('a');a.href=url;a.download='mek-metraj-kesif.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 });csv.disabled=true;
 const run=button('Kaynak dosyadan miktarları çıkar',async()=>{
  if(!file.files.length){toast('Önce DXF veya IFC dosyası seçin.');return;}run.disabled=true;draft=null;report.disabled=true;csv.disabled=true;output.replaceChildren();
  try{const source=file.files[0],fd=new FormData();fd.append('file',source);
   if(source.name.toLowerCase().endsWith('.ifc')){const model=await api('/api/web/bim/models',{method:'POST',body:fd});draft=await post('/api/web/takeoff/ifc',{model_id:model.id,quantities:names.value.split(',').map(v=>v.trim()).filter(Boolean),types:types.value.split(',').map(v=>v.trim()).filter(Boolean)});}
   else draft=await api('/api/web/takeoff/dxf'+(unit.value?'?unit='+encodeURIComponent(unit.value):''),{method:'POST',body:fd});
   output.append(renderResult(draft.result));report.disabled=false;csv.disabled=false;toast('Kaynaklı metraj taslağı hazır. Miktar ve birimleri doğrulayın.');
  }catch(e){message(output,e.message,true);}finally{run.disabled=false;}
 });actions.append(run,report,csv);p.append(actions,el('p','muted','CSV birim fiyatları sıfırdır; fiyat, poz ve birimi doğruladıktan sonra Hakediş Excel/CSV içe aktarımıyla kullanın. Metre, alan ve hacim toplamları birbirine eklenmez.'),output);return p;
}
