'use strict';
// Çizimler kayıtlı hesap kimliğine bağlıdır; form değişirse yeniden hesap gerekir.
window.HarezmiVisuals = {
  charts:[], urls:[], viewers:[], cleanups:[],
  clear(){this.charts.forEach(c=>c.destroy());this.charts=[];this.urls.forEach(u=>URL.revokeObjectURL(u));this.urls=[];this.viewers.forEach(v=>{try{v.dispose();}catch{}});this.viewers=[];this.cleanups.forEach(f=>{try{f();}catch{}});this.cleanups=[];},
  async render(host,rid,result,start='ozet'){
    this.clear();host.replaceChildren();
    const navigation=el('div','result-navigation');
    const summary=el('section','result-section'),steps=el('section','result-section'),graphics=el('section','result-section'),report=el('section','result-section');
    const parts=[['Sonuç Tablosu',summary],['Hesap Aşamaları',steps],['Grafik ve Şemalar',graphics],['Teknik Rapor',report]];
    const active=start==='grafik'?2:0;
    parts.forEach(([label,part],i)=>{const b=button(label,()=>{parts.forEach(([,p])=>p.hidden=true);part.hidden=false;navigation.querySelectorAll('button').forEach(x=>x.classList.remove('selected'));b.classList.add('selected');},'secondary small');if(i===active)b.classList.add('selected');navigation.append(b);part.hidden=i!==active;});host.append(navigation,...parts.map(x=>x[1]));
    const filtered=Object.fromEntries(Object.entries(result).filter(([k])=>!['hesap_adimlari','rapor_metni','formul_metni','sistem','saatlik_w','saatlik_duvar_w','saatlik_gunes_w','saatlik_ic_yuk_w','dis_sicaklik_saatlik_c'].includes(k)));
    summary.append(renderResult(filtered));
    if(result.hesap_adimlari?.length){
      result.hesap_adimlari.forEach((s,i)=>{const card=el('div','calculation-step');card.append(el('span','step-index',String(i+1).padStart(2,'0')),el('h3','',s.adim||'Hesap adımı'));if(s.formul)card.append(el('div','step-formula',s.formul));if(s.yerine_koyma)card.append(el('p','',s.yerine_koyma));if(s.girdiler)card.append(renderResult(s.girdiler));if(s.sonuc!==undefined){const v=el('div','step-value');v.append(renderResult(s.sonuc),el('span','unit',' '+(s.birim||'')));card.append(v);}steps.append(card);});
    }else if(result.formul_metni||result.rapor_metni){steps.append(el('p','muted','Hesap motorunun ürettiği ara hesaplar ve formüller:'),el('pre','engineering-report',result.formul_metni||result.rapor_metni));}
    else{steps.append(el('p','message','Bu motor yapılandırılmış formül günlüğü üretmiyor. Ara sonuçlar sonuç tablosunda gösterilir.'));}
    const reportText=result.rapor_metni||result.formul_metni;
    report.append(reportText?el('pre','engineering-report',reportText):el('p','muted','Bu hesap için sayısal sonuçlar ve hesap aşamaları PDF raporuna aktarılır.'));
    try{
      const description=await api('/api/web/visuals/'+rid);
      for(let i=0;i<description.charts.length;i++)graphics.append(this.chartCard(description.charts[i],i,rid));
      for(const d of description.diagrams){
        const box=el('div','visual-card');box.append(el('h3','',d.title));const controls=el('div','actions');controls.style.marginTop='0';const zoom=el('input');zoom.type='range';zoom.min='100';zoom.max='300';zoom.value='100';zoom.setAttribute('aria-label','Şema yakınlaştırma yüzdesi');const value=el('span','unit','%100');controls.append(el('span','unit','Yakınlaştır'),zoom,value,button('↓ Şema PNG indir',()=>this.download(rid,d.kind,d.title),'secondary small'));box.append(controls);const viewport=el('div','diagram-viewport'),img=el('img');img.alt=d.title;viewport.append(img);box.append(viewport);graphics.append(box);zoom.oninput=()=>{img.style.width=zoom.value+'%';img.style.maxWidth='none';value.textContent='%'+zoom.value;};
        try{const response=await fetch('/api/web/graphics/'+rid+'/'+d.kind);if(!response.ok){const msg=await response.json();throw Error(msg.detail||'Şema üretilemedi.');}const url=URL.createObjectURL(await response.blob());this.urls.push(url);img.src=url;}catch(e){viewport.replaceChildren(el('p','message error',e.message));}
      }
      if(description.scene)await this.scene(graphics,rid);
      if(!description.charts.length&&!description.diagrams.length&&!description.scene)graphics.append(el('p','message','Bu hesap için kaynak verilerde tanımlı bir grafik bulunmuyor. Sayısal sonuçlar ve teknik rapor kullanılabilir.'));
      navigation.querySelectorAll('button')[2].addEventListener('click',()=>requestAnimationFrame(()=>{this.charts.forEach(c=>c.resize());this.viewers.forEach(v=>{try{v.resize?.();}catch{}});}));
      if(active===2)requestAnimationFrame(()=>{this.charts.forEach(c=>c.resize());this.viewers.forEach(v=>{try{v.resize?.();}catch{}});});
    }catch(e){graphics.append(el('p','message error',e.message));}
  },
  chartCard(c,i,rid,client=false){
    const box=el('div','visual-card');box.append(el('h3','',c.title));
    const area=el('div','chart-area'),canvas=el('canvas');area.append(canvas);box.append(area);
    box.append(client?button('↓ Grafik PNG indir',()=>this.downloadCanvas(canvas,c.title),'secondary small'):button('↓ Grafik PNG indir',()=>this.download(rid,'chart-'+i,c.title),'secondary small'));
    const colors=['#117c83','#c06938','#315d94','#a87826','#965b84','#6b8e45'];
    const options={responsive:true,maintainAspectRatio:false,animation:false,interaction:{mode:'index',intersect:false},plugins:{legend:{position:'bottom',labels:{boxWidth:12,font:{size:11}}},tooltip:{callbacks:{label(ctx){return ctx.dataset.label+': '+Number(ctx.raw).toLocaleString('tr-TR',{maximumFractionDigits:3})+' '+c.unit;}}}},scales:{y:{title:{display:true,text:c.unit},beginAtZero:c.kind!=='line'},x:{title:{display:c.labels.length===24,text:'Saat'}}}};
    // Gizli panelde ölçüm alamayan grafiği açılışta yeniden boyutlandır.
    const instance=new Chart(canvas,{type:c.kind==='line'?'line':'bar',data:{labels:c.labels,datasets:c.series.map((s,j)=>({label:s.label,data:s.data,borderColor:colors[j%colors.length],backgroundColor:colors[j%colors.length]+'c0',borderWidth:2,pointRadius:s.kind==='point'?4:c.kind==='line'?2:0,showLine:s.kind!=='point',tension:.15}))},options});
    this.charts.push(instance);return box;
  },
  downloadCanvas(canvas,title){try{const a=el('a');a.href=canvas.toDataURL('image/png');a.download=title.replace(/[^\p{L}\p{N}]+/gu,'-')+'.png';a.click();}catch(e){toast(e.message);}},
  async scene(host,rid){
    let data;
    try{data=await api('/api/web/scene/'+rid);}catch(e){host.append(el('p','message error',e.message));return;}
    let mod;
    try{mod=await import('/static/js/duct3d.js?v=20261125-u1');}catch(e){host.append(el('p','message error','3B görüntüleyici yüklenemedi: '+e.message));return;}
    const fmt=(v,u)=>Number(v||0).toLocaleString('tr-TR',{maximumFractionDigits:2})+' '+(u||'');
    const box=el('div','visual-card duct-3d-card');
    box.append(el('h3','','Etkileşimli 3B kanal ağı · akış dinamiği'));
    box.append(el('p','muted','Sürükle: döndür · tekerlek: yaklaş · kanala tıkla: hesap ayrıntısı. Renkler seçili ölçüte göre ölçeklenir; etiketler ve akış parçacıkları kapatılabilir. Görünüm şematiktir; uygulama çizimi değildir.'));
    const toolbar=el('div','duct-3d-toolbar');
    let widen=null;
    widen=button('⤢ Geniş görünüm',()=>{
      const open=!box.classList.contains('genis');
      box.classList.toggle('genis',open);document.body.classList.toggle('duct-3d-lock',open);
      widen.textContent=open?'⤡ Küçült':'⤢ Geniş görünüm';
      setTimeout(()=>{try{viewer?.fit();}catch{}this.charts.forEach(c=>c.resize());},180);
    },'secondary small');
    const onKey=e=>{if(e.key==='Escape'&&box.classList.contains('genis'))widen.click();};
    document.addEventListener('keydown',onKey);
    this.cleanups.push(()=>{document.removeEventListener('keydown',onKey);document.body.classList.remove('duct-3d-lock');});
    const metric=el('select');metric.setAttribute('aria-label','3B renk ölçütü');
    for(const [value,text] of [['hiz','Hız (m/s)'],['basinc','Basınç kaybı (Pa)'],['ses','Ses (dB)']]){const o=el('option','',text);o.value=value;metric.append(o);}
    const labelsToggle=document.createElement('input');labelsToggle.type='checkbox';labelsToggle.id='duct-labels-'+rid;labelsToggle.checked=true;
    const labelsText=el('label','','Bölüm etiketleri');labelsText.htmlFor=labelsToggle.id;
    const flowToggle=document.createElement('input');flowToggle.type='checkbox';flowToggle.id='duct-flow-'+rid;flowToggle.checked=true;
    const flowText=el('label','','Akış parçacıkları');flowText.htmlFor=flowToggle.id;
    toolbar.append(metric,labelsToggle,labelsText,flowToggle,flowText,widen,button('⟲ Kadraja al',()=>viewer?.fit(),'secondary small'),button('↓ Sahne JSON',()=>{try{const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})),a=el('a');a.href=url;a.download='kanal-3d-sahnesi.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);}catch(e){toast(e.message);}},'secondary small'));
    const layout=el('div','duct-3d-layout'),stage=el('div','duct-3d-stage'),side=el('aside','duct-3d-side');
    layout.append(stage,side);box.append(toolbar,layout);host.prepend(box);
    const kpis=el('div','duct-3d-kpis');
    for(const [t,v,u] of [['Fan debisi',data.fan?.debi_m3h,'m³/h'],['Toplam basınç',data.fan?.basinc_pa,'Pa'],['Fan mil gücü',data.fan?.guc_kw,'kW'],['Kritik hat',data.critical_path?.toplam_pa,'Pa'],['Eğri kesişimi (yaklaşık)',data.curves?.kesisim?.debi_m3h,'m³/h'],['Kanal uzunluğu',data.totals?.kanal_uzunlugu_m,'m']]){const item=el('div','kpi');item.append(el('small','',t),el('strong','',fmt(v,u)));kpis.append(item);}
    side.append(el('h4','','Akış özeti'),kpis);
    const legend=el('div','duct-3d-legend');side.append(el('h4','','Renk ölçeği'),legend);
    const drawLegend=()=>{legend.replaceChildren();for(const band of mod.metricBands(metric.value)){const row=el('div','legend-row'),swatch=el('span','legend-swatch');swatch.style.background=band.color;row.append(swatch,el('span','',`${band.from} – ${band.to??'∞'} ${band.unit}`));legend.append(row);}};
    drawLegend();
    const info=el('div','duct-3d-info');info.append(el('p','muted','Bölüm seçmek için modelde bir kanala tıklayın.'));side.append(el('h4','','Seçili bölüm'),info);
    const notes=[...(data.notes||[]),...(data.warnings||[]).slice(0,4)];
    if(notes.length){const ul=el('ul','inspection-notes');for(const text of notes)ul.append(el('li','',text));side.append(ul);}
    function showSegment(s){
      const fmt=(v,u)=>Number.isFinite(Number(v))&&v!==null?Number(v).toLocaleString('tr-TR',{maximumFractionDigits:2})+' '+(u||''):'—';
      info.replaceChildren(el('strong','',`B${s.no} · ${s.kesit?.etiket||''}`));
      const rows=[['Debi',fmt(s.debi_m3h,'m³/h')],['Hız',fmt(s.hiz_ms,'m/s')],['Uzunluk',fmt(s.uzunluk_m,'m')],['Kot',`${s.a[2]} → ${s.b[2]} m`]];
      if(Number.isFinite(s.dp_surtr_pa))rows.push(['Sürtünme',fmt(s.dp_surtr_pa,'Pa')],['Fittings',fmt(s.dp_fit_pa,'Pa')]);
      if(Number.isFinite(s.ses_db))rows.push(['Ses',fmt(s.ses_db,'dB')]);
      for(const [label,value] of rows)info.append(el('p','',`${label}: ${value}`));
      if(s.fittings?.length)info.append(el('p','','Fittings: '+s.fittings.map(f=>f.tip+(f.adet>1?' ×'+f.adet:'')).join(', ')));
      if(s.menfez)info.append(el('p','',`Menfez: ${s.menfez.tip} · ${fmt(s.menfez.debi_m3h,'m³/h')}`));
    }
    let viewer=null;
    try{viewer=mod.mount(stage,{scene:data,onSelect:showSegment});this.viewers.push(viewer);}catch(e){stage.append(el('p','message error','Bu tarayıcıda 3B görünüm başlatılamadı: '+e.message));}
    metric.onchange=()=>{viewer?.setMetric(metric.value);drawLegend();};
    labelsToggle.onchange=()=>viewer?.toggleLabels(labelsToggle.checked);
    flowToggle.onchange=()=>viewer?.toggleParticles(flowToggle.checked);
    for(let i=0;i<(data.charts||[]).length;i++)host.append(this.chartCard(data.charts[i],i,null,true));
  },


  async download(rid,kind,title){try{const res=await fetch('/api/web/graphics/'+rid+'/'+kind);if(!res.ok)throw Error('Grafik indirilemedi.');const url=URL.createObjectURL(await res.blob());const a=el('a');a.href=url;a.download=title.replace(/[^\p{L}\p{N}]+/gu,'-')+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);}catch(e){toast(e.message);}}
};
