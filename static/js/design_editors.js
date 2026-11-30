'use strict';
window.HarezmiDesignEditors={
  supports(key){return ['ahu-hucre','hava-hesapla_v6','vrf-tasarim'].includes(key);},
  mount(host,context){
    const D=window.HarezmiDesignState;let input=context.input,history=[],future=[],selected=0,selectedCellId=null,selectedGroup=null,selectedZone=null,selectedNode='R',measure=false,viewer3d=null,mod3d=null;
    const key=context.module,rootSchema=context.schema;let refreshPreview=()=>{},updateHistoryControls=()=>{};
    const names={filtre:'Filtre',on_isitici:'Ön Isıtıcı',isitici:'Isıtıcı',son_isitici:'Son Isıtıcı',sogutucu:'Soğutucu',nemlendirici:'Nemlendirici',fan:'Fan',karisim_kutusu:'Karışım Kutusu',isi_geri_kazanim:'Isı Geri Kazanım',susturucu:'Susturucu',elektrikli_isitici:'Elektrikli Isıtıcı',ultraviolet:'UV',dren_tepesi:'Drenaj',isi_pompasi:'Isı Pompası',diger:'Diğer'};
    function commit(next,redraw=true){
      try{if(key==='hava-hesapla_v6')D.ductGeometry(next.sistem);if(key==='vrf-tasarim'&&next.sistem.kok_grup)D.normalizeGroups(next.sistem.kok_grup);}
      catch(e){toast(e.message);if(redraw)draw();return false;}
      history.push(D.copy(input));if(history.length>60)history.shift();future=[];context.onChange(next);input=context.getInput?context.getInput():next;if(redraw)draw();else updateHistoryControls();return true;
    }
    function undo(){if(!history.length)return;future.push(D.copy(input));const next=history.pop();context.onChange(next);input=context.getInput?context.getInput():next;draw();}
    function redo(){if(!future.length)return;history.push(D.copy(input));const next=future.pop();context.onChange(next);input=context.getInput?context.getInput():next;draw();}
    function schemaFor(name){return rootSchema.$defs?.[name]||{type:'object',properties:{}};}
    function editedField(schema,value,change,name){
      const node=field(schema,D.copy(value),value=>{const next=D.copy(input);change(next,value);if(commit(next,false))refreshPreview();},name,rootSchema);
      return node;
    }
    function draw(){
      host.replaceChildren();try{viewer3d?.dispose();}catch{}viewer3d=null;refreshPreview=()=>{};host.classList.add('designer-panel');const head=el('div','panel-head'),text=el('div');text.append(el('h2','',key==='ahu-hucre'?'Klima Santrali Hücre Düzenleyicisi':key==='vrf-tasarim'?'VRF Blok / Kat / Mahal Ağacı':'Kanal Planı ve Bağlantı Düzenleyicisi'),el('p','',key==='ahu-hucre'?'Hücreleri sürükleyerek sıralayın; seçili hücrenin özelliklerini düzenleyin.':key==='vrf-tasarim'?'Mahalleri katlara bağlayın; aynı ağaç sekiz hesap aşamasında kullanılır.':'Düğümleri sürükleyin; bölüm bağlantıları ve kotlar hesapla birlikte kaydedilir.'));const tools=el('div','actions');tools.style.marginTop='0';const back=button('↶ Geri al',undo,'secondary small'),forward=button('↷ Yinele',redo,'secondary small');back.disabled=!history.length;forward.disabled=!future.length;tools.append(back,forward,button('Tasarımdan hesapla →',()=>$('#calculation-form').requestSubmit(),'small'));head.append(text,tools);host.append(head);
      updateHistoryControls=()=>{back.disabled=!history.length;forward.disabled=!future.length;};
      if(context.save){const save=button('Projeye tasarımı kaydet',async()=>{save.disabled=true;try{await context.save();toast('Tasarım proje dosyasına kaydedildi.');}catch(e){toast(e.message);}finally{save.disabled=false;}},'secondary small');tools.prepend(save);}
      const layout=el('div','designer-layout'),canvas=el('div','designer-surface'),properties=el('div','designer-properties');layout.append(canvas,properties);host.append(layout);
      try{if(key==='ahu-hucre')ahu(canvas,properties);else if(key==='vrf-tasarim')vrf(canvas,properties);else duct(canvas,properties);}catch(e){canvas.append(el('div','message error',e.message));}
    }
    function ahu(canvas,properties){
      const cells=input.ks.hucreler||[],types=schemaFor('HucreTipi').enum||Object.keys(names),toolbar=el('div','designer-toolbar'),type=el('select');const symbols={fan:'◉',filtre:'▥',on_isitici:'≋',son_isitici:'≋',isitici:'≋',sogutucu:'❄',nemlendirici:'≋',isi_geri_kazanim:'⇄',karisim_kutusu:'⇢'};type.setAttribute('aria-label','Eklenecek hücre tipi');types.forEach(t=>{const o=el('option','',names[t]||t);o.value=t;type.append(o);});toolbar.append(type,button('＋ Hücre ekle',()=>{const next=D.copy(input),cell=D.newCell(type.value);cell.sira=next.ks.hucreler.length;next.ks.hucreler.push(cell);selected=cell.sira;selectedCellId=cell.id;commit(next);},'secondary small'));canvas.append(toolbar);
      const flow=el('div','ahu-flow');flow.setAttribute('aria-label','Klima santrali hava akış sırası');canvas.append(flow);
      if(!cells.length)flow.append(el('p','muted','Tasarım için hücre ekleyin.'));
      if(selectedCellId&&cells.some(c=>c.id===selectedCellId))selected=cells.findIndex(c=>c.id===selectedCellId);
      selected=Math.max(0,Math.min(selected,cells.length-1));selectedCellId=cells[selected]?.id||null;
      cells.forEach((cell,i)=>{
        const card=el('div','ahu-cell'+(i===selected?' selected':''));card.draggable=true;card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-label',`${i+1}. ${names[cell.tip]||cell.tip}`);card.dataset.type=cell.tip;
        card.append(el('span','ahu-order',String(i+1).padStart(2,'0')),el('span','ahu-symbol',symbols[cell.tip]||'▣'),el('strong','',cell.etiket||names[cell.tip]||cell.tip));card.onclick=()=>{selected=i;selectedCellId=cell.id;draw();};card.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();selected=i;selectedCellId=cell.id;draw();}};
        card.ondragstart=e=>{e.dataTransfer.setData('text/plain',String(i));e.dataTransfer.effectAllowed='move';};card.ondragover=e=>{e.preventDefault();e.dataTransfer.dropEffect='move';};card.ondrop=e=>{e.preventDefault();const from=Number(e.dataTransfer.getData('text/plain'));if(!Number.isInteger(from)||from<0||from>=cells.length)return;const next=D.copy(input);selectedCellId=cells[from].id;next.ks.hucreler=D.reorderCells(next.ks.hucreler,from,i);selected=i;commit(next);};flow.append(card);if(i<cells.length-1)flow.append(el('span','ahu-arrow','→'));
      });
      refreshPreview=()=>{flow.querySelectorAll('.ahu-cell').forEach((card,i)=>{const c=input.ks.hucreler[i];card.dataset.type=c.tip;card.querySelector('strong').textContent=c.etiket||names[c.tip]||c.tip;card.querySelector('.ahu-symbol').textContent=symbols[c.tip]||'▣';});};
      canvas.append(el('p','designer-caption','Hava akışı soldan sağadır. Şema sırası, motorun hücre sırasıyla aynıdır.'));
      if(!cells.length)return;
      const cell=cells[selected],controls=el('div','actions');const up=button('← Sola taşı',()=>{const next=D.copy(input);next.ks.hucreler=D.reorderCells(cells,selected,selected-1);selected--;commit(next);},'secondary small'),down=button('Sağa taşı →',()=>{const next=D.copy(input);next.ks.hucreler=D.reorderCells(cells,selected,selected+1);selected++;commit(next);},'secondary small');up.disabled=selected===0;down.disabled=selected===cells.length-1;controls.append(up,down,button('Hücreyi kaldır',()=>{const next=D.copy(input);next.ks.hucreler.splice(selected,1);next.ks.hucreler.forEach((c,i)=>c.sira=i);commit(next);},'danger small'));properties.append(el('h3','',`${selected+1}. Hücre Özellikleri`),controls);
      const cellSchema=D.copy(schemaFor('Hucre'));delete cellSchema.properties.id;delete cellSchema.properties.sira;
      properties.append(editedField(cellSchema,cell,(next,value)=>{value.sira=selected;next.ks.hucreler[selected]=value;},'Seçili hücre'));
    }
    function vrf(canvas,properties){
      let root=input.sistem.kok_grup;
      if(!root){canvas.append(el('p','message','Kat/blok tasarımı için bir kök grup oluşturun.'),button('Kat / blok ağacı oluştur',()=>{const next=D.copy(input);next.sistem.kok_grup=D.newGroup('Ana Blok','blok');next.sistem.kok_grup.zonalar=next.sistem.zonalar||[];next.sistem.zonalar=[];selectedGroup=next.sistem.kok_grup.id;commit(next);},'secondary'));return;}
      const all=[],labels=[];function list(g){all.push(g);(g.alt_gruplar||[]).forEach(list);}list(root);
      if(!selectedGroup||!D.findGroup(root,selectedGroup)){selectedGroup=root.id;selectedZone=null;}
      function tree(g,depth=0){
        const wrap=el('div','vrf-tree-group'),row=el('div','vrf-tree-row'+(g.id===selectedGroup&&selectedZone===null?' selected':''));row.style.paddingLeft=(12+depth*20)+'px';const select=button((g.tip==='kat'?'▤ ':g.tip==='blok'?'▦ ':'▸ ')+g.ad,()=>{selectedGroup=g.id;selectedZone=null;draw();},'tree-select');labels.push({node:select,id:g.id});row.append(select,el('span','unit',`${(g.zonalar||[]).length} mahal`));wrap.append(row);
        (g.zonalar||[]).forEach((z,i)=>{const zr=el('div','vrf-zone-row'+(g.id===selectedGroup&&selectedZone===i?' selected':''));zr.style.paddingLeft=(33+depth*20)+'px';const select=button('□ '+z.ad,()=>{selectedGroup=g.id;selectedZone=i;draw();},'tree-select');labels.push({node:select,id:g.id,index:i});zr.append(select,el('span','unit',`${z.sogutma_yuku_kw||0} / ${z.isitma_yuku_kw||0} kW`));wrap.append(zr);});
        (g.alt_gruplar||[]).forEach(child=>wrap.append(tree(child,depth+1)));return wrap;
      }
      canvas.append(tree(root));const selectedG=D.findGroup(root,selectedGroup),zone=selectedZone===null?null:selectedG.zonalar[selectedZone];if(!zone)selectedZone=null;
      refreshPreview=()=>{labels.forEach(l=>{const g=D.findGroup(input.sistem.kok_grup,l.id);l.node.textContent=l.index===undefined?(g.tip==='kat'?'▤ ':g.tip==='blok'?'▦ ':'▸ ')+g.ad:'□ '+g.zonalar[l.index].ad;});};
      const actions=el('div','designer-toolbar');actions.append(button('＋ Alt kat / grup',()=>{const next=D.copy(input),g=D.findGroup(next.sistem.kok_grup,selectedGroup),child=D.newGroup('Yeni kat '+(g.alt_gruplar.length+1),'kat');g.alt_gruplar.push(child);selectedGroup=child.id;selectedZone=null;commit(next);},'secondary small'),button('＋ Mahal ekle',()=>{const next=D.copy(input),g=D.findGroup(next.sistem.kok_grup,selectedGroup);const names=new Set();all.forEach(group=>(group.zonalar||[]).forEach(z=>names.add(z.ad)));let i=1;while(names.has('Yeni mahal '+i))i++;g.zonalar.push(D.newZone('Yeni mahal '+i));selectedZone=g.zonalar.length-1;commit(next);},'secondary small'));canvas.prepend(actions);
      if(zone){
        properties.append(el('h3','','Mahal Özellikleri'));const zoneSchema=D.copy(schemaFor('Zona')),keep=['ad','alan_m2','hacim_m3','sogutma_yuku_kw','isitma_yuku_kw','ic_unite_tipi','ic_unite_adet','yuk_kaynagi'];zoneSchema.properties=Object.fromEntries(Object.entries(zoneSchema.properties||{}).filter(([k])=>keep.includes(k)));
        properties.append(editedField(zoneSchema,zone,(next,v)=>{D.findGroup(next.sistem.kok_grup,selectedGroup).zonalar[selectedZone]=v;},'Seçili mahal'));
        const target=el('select');target.setAttribute('aria-label','Mahalin taşınacağı grup');all.forEach(g=>{const o=el('option','',g.ad);o.value=g.id;target.append(o);});target.value=selectedGroup;
        properties.append(target,button('Mahali seçilen gruba taşı',()=>{try{const next=D.copy(input);next.sistem.kok_grup=D.moveZone(root,selectedGroup,selectedZone,target.value);selectedGroup=target.value;selectedZone=null;commit(next);}catch(e){toast(e.message);}},'secondary small'),button('Mahali kaldır',()=>{const next=D.copy(input);D.findGroup(next.sistem.kok_grup,selectedGroup).zonalar.splice(selectedZone,1);selectedZone=null;commit(next);},'danger small'));
      }else{
        properties.append(el('h3','','Grup Özellikleri'));const s={type:'object',properties:{ad:{type:'string'},tip:{type:'string',enum:['blok','kat','grup','bina','ozel']},aciklama:{type:'string'}}};
        properties.append(editedField(s,selectedG,(next,v)=>{const g=D.findGroup(next.sistem.kok_grup,selectedGroup);Object.assign(g,{ad:v.ad,tip:v.tip,aciklama:v.aciklama});},'Seçili grup'));
        if(selectedGroup!==root.id){const target=el('select');target.setAttribute('aria-label','Grubun taşınacağı üst grup');all.filter(g=>!D.findGroup(selectedG,g.id)).forEach(g=>{const o=el('option','',g.ad);o.value=g.id;target.append(o);});target.value=selectedG.parent_id||root.id;properties.append(target,button('Üst grubu değiştir',()=>{try{const next=D.copy(input);next.sistem.kok_grup=D.moveGroup(root,selectedGroup,target.value);commit(next);}catch(e){toast(e.message);}},'secondary small'));const remove=button('Boş grubu kaldır',()=>{const next=D.copy(input),g=D.findGroup(next.sistem.kok_grup,selectedGroup),parent=D.findGroup(next.sistem.kok_grup,g.parent_id);parent.alt_gruplar=parent.alt_gruplar.filter(c=>c.id!==g.id);selectedGroup=parent.id;commit(next);},'danger small');remove.disabled=!!(selectedG.zonalar.length||selectedG.alt_gruplar.length);properties.append(remove);}
      }
      canvas.append(el('p','designer-caption','Soğutma / ısıtma yükleri kW cinsindedir. Ünite, refnet ve kol hesapları bu ağaca göre yapılır.'));
    }
    function duct(canvas,properties){
      const system=input.sistem,geometry=D.ductGeometry(system),segments=system.segmentler||[];selected=Math.max(0,Math.min(selected,segments.length-1));
      const toolbar=el('div','designer-toolbar');toolbar.append(button('＋ Seçili bölümden dal ekle',()=>{const next=D.copy(input),no=Math.max(0,...segments.map(s=>s.no))+1;next.sistem.segmentler.push({no,uzunluk_m:4,debi_m3h:400,kesit_tipi:'yuvarlak',cap_mm:200,dal_kaynagi:segments[selected]?.no??null,fittings:[],z_baslangic_m:0,z_bitis_m:0});selected=next.sistem.segmentler.length-1;commit(next);},'secondary small'));
      const check=el('input');check.type='checkbox';check.checked=measure;check.id='measure-duct-length';const lab=el('label','','Uzunlukları X/Y/Z koordinatlarından hesapla');lab.htmlFor=check.id;check.onchange=()=>{measure=check.checked;if(measure){try{const next=D.copy(input);next.sistem=D.applyDuctPosition(system,'R',geometry.nodes.R,true);commit(next);}catch(e){measure=false;toast(e.message);draw();}}};const preview3dButton=button('⬡ 3B önizleme',()=>toggle3d(),'secondary small');toolbar.append(check,lab,preview3dButton);canvas.append(toolbar);
      const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 900 380');svg.classList.add('duct-canvas');svg.setAttribute('role','img');svg.setAttribute('aria-label','Sürüklenebilir kanal düğümleri');canvas.append(svg);
      const values=Object.values(geometry.nodes),minx=Math.min(...values.map(n=>n.x),0)-1,miny=Math.min(...values.map(n=>n.y),0)-1,maxx=Math.max(...values.map(n=>n.x),10)+1,maxy=Math.max(...values.map(n=>n.y),4)+1,scale=Math.min(750/(maxx-minx),250/(maxy-miny));
      const xy=n=>[60+(n.x-minx)*scale,60+(n.y-miny)*scale];let dragging=null;
      function shape(tag,attrs,text){const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text!==undefined)n.textContent=text;return n;}
      function render(){
        svg.replaceChildren();for(let x=20;x<900;x+=40)svg.append(shape('line',{x1:x,y1:0,x2:x,y2:380,stroke:'#edf2f5'}));for(let y=20;y<380;y+=40)svg.append(shape('line',{x1:0,y1:y,x2:900,y2:y,stroke:'#edf2f5'}));
        const geo=D.ductGeometry(input.sistem);geo.edges.forEach((e,i)=>{const a=xy(geo.nodes[e.from]),b=xy(geo.nodes[e.to]),line=shape('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:i===selected?'#d27a3a':'#227e8a','stroke-width':i===selected?7:5});line.onclick=()=>{selected=i;selectedNode=e.to;draw();};const s=input.sistem.segmentler[i],text=shape('text',{x:(a[0]+b[0])/2,y:(a[1]+b[1])/2-12,'text-anchor':'middle',fill:'#284c60','font-size':11},`B${e.no} · ${s.debi_m3h} m³/h · ${Number(s.uzunluk_m).toFixed(2)} m`);svg.append(line,text);});
        Object.values(geo.nodes).forEach(node=>{const [x,y]=xy(node),g=shape('g',{'data-node':node.id,tabindex:0,role:'button','aria-label':`Düğüm ${node.id}`});g.append(shape('circle',{cx:x,cy:y,r:selectedNode===node.id?10:8,fill:node.id==='R'?'#173e55':'white',stroke:'#117c83','stroke-width':3}),shape('text',{x,y:y+25,'text-anchor':'middle','font-size':10,fill:'#506a7b'},`${node.id} · z=${Number(node.z).toFixed(2)}`));g.onpointerdown=e=>{e.preventDefault();dragging=node.id;selectedNode=node.id;svg.setPointerCapture(e.pointerId);};g.onkeydown=e=>{const delta={ArrowLeft:[-.1,0],ArrowRight:[.1,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!delta)return;e.preventDefault();const next=D.copy(input);next.sistem=D.applyDuctPosition(input.sistem,node.id,{x:node.x+delta[0],y:node.y+delta[1]},measure);commit(next);};svg.append(g);});
      }
      svg.onpointermove=e=>{if(!dragging)return;const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const pos=p.matrixTransform(svg.getScreenCTM().inverse()),next=D.copy(input);try{next.sistem=D.applyDuctPosition(input.sistem,dragging,{x:Math.round(((pos.x-60)/scale+minx)*100)/100,y:Math.round(((pos.y-60)/scale+miny)*100)/100},measure);context.onChange(next);input=context.getInput?context.getInput():next;render();}catch{}};
      let dragStart=null;svg.addEventListener('pointerdown',()=>{dragStart=D.copy(input);});svg.onpointerup=e=>{if(!dragging)return;dragging=null;if(svg.hasPointerCapture(e.pointerId))svg.releasePointerCapture(e.pointerId);if(dragStart){history.push(dragStart);future=[];}draw();};svg.onpointercancel=()=>{dragging=null;draw();};render();
      canvas.append(el('p','designer-caption','Düğümü fareyle sürükleyin veya seçiliyken yön tuşlarını kullanın (0,10 m). Uzunluk seçeneği kapalıyken plan konumu boru boyunu değiştirmez. 3B önizleme tasarım girdilerinden üretilir; basınç ve ses değerleri hesap sonrası sonuç ekranında görünür.'));
      let stage3d=null;
      function previewScene(mod){
        const current=D.ductGeometry(input.sistem),rows=input.sistem.segmentler||[];
        const list=rows.map((s,i)=>{
          const no=Number(s.no)||i+1,edge=current.edges.find(e=>e.no===no)||{from:'R',to:'D'+no};
          const a=current.nodes[edge.from]||{x:0,y:0,z:0},b=current.nodes[edge.to]||{x:0,y:0,z:0};
          const tip=String(s.kesit_tipi||'').toLowerCase().startsWith('yuv')?'yuvarlak':'dikdortgen';
          const cap=Number(s.cap_mm)||0,en=Number(s.en_mm)||0,boy=Number(s.boy_mm)||0;
          const alan=tip==='yuvarlak'?(cap>0?Math.PI*cap*cap/4e6:0):(en>0&&boy>0?en*boy/1e6:0);
          const debi=Number(s.debi_m3h)||0,hiz=alan>0?debi/3600/alan:0;
          return {no,baslangic_dugumu:edge.from,bitis_dugumu:edge.to,a:[a.x,a.y,a.z],b:[b.x,b.y,b.z],uzunluk_m:Number(s.uzunluk_m)||0,geometri_m:0,debi_m3h:debi,hiz_ms:Math.round(hiz*1000)/1000,dp_surtr_pa:null,dp_fit_pa:null,dp_pa:null,ses_db:null,kesit:{tip,cap_mm:cap,en_mm:en,boy_mm:boy,alan_m2:alan,etiket:tip==='yuvarlak'?`Ø${cap} mm`:`${en}×${boy} mm`},renk:mod.colorFor('hiz',hiz),dal_kaynagi:s.dal_kaynagi??null,fittings:[],menfez:null};
        });
        return {nodes:current.nodes,segments:list,layout:'design'};
      }
      async function mount3d(){
        if(!stage3d)return;
        try{
          mod3d=mod3d||await import('/static/js/duct3d.js?v=20261125-u1');
          if(!stage3d)return;
          try{viewer3d?.dispose();}catch{}
          viewer3d=null;stage3d.replaceChildren();
          viewer3d=mod3d.mount(stage3d,{scene:previewScene(mod3d)});
        }catch(e){if(stage3d)stage3d.replaceChildren(el('p','message error','3B görünüm başlatılamadı: '+e.message));}
      }
      function toggle3d(){
        if(stage3d){try{viewer3d?.dispose();}catch{}viewer3d=null;stage3d.remove();stage3d=null;preview3dButton.textContent='⬡ 3B önizleme';return;}
        stage3d=el('div','duct-3d-stage designer-3d');canvas.insertBefore(stage3d,table);
        preview3dButton.textContent='▦ 3B görünümü kapat';
        mount3d();
      }

      const table=el('table','result-table');const header=el('tr');['Bölüm','Kaynak','Debi (m³/h)','Uzunluk (m)','Kot (m)'].forEach(t=>header.append(el('th','',t)));table.append(header);segments.forEach((s,i)=>{const row=el('tr',i===selected?'selected':'');row.style.cursor='pointer';row.append(el('td','','B'+s.no),el('td','',s.dal_kaynagi?'B'+s.dal_kaynagi:i?'B'+segments[i-1].no:'Fan'),el('td','',String(s.debi_m3h)),el('td','',Number(s.uzunluk_m).toFixed(2)),el('td','',String(s.z_bitis_m||0)));row.onclick=()=>{selected=i;selectedNode='D'+s.no;draw();};table.append(row);});canvas.append(table);
      refreshPreview=()=>{render();if(stage3d&&!stage3d.querySelector('.stale-note')){const note=el('div','message stale-note');note.append(el('span','','Tasarım değişti; 3B görünüm eski kaldı. '),button('⟳ Yenile',()=>{note.remove();mount3d();},'secondary small'));stage3d.append(note);}[...table.querySelectorAll('tr')].slice(1).forEach((row,i)=>{const s=input.sistem.segmentler[i],td=row.querySelectorAll('td');td[2].textContent=String(s.debi_m3h);td[3].textContent=Number(s.uzunluk_m).toFixed(2);td[4].textContent=String(s.z_bitis_m||0);});};
      if(segments.length){const s=segments[selected],schema=D.copy(schemaFor('KanalSegmenti'));delete schema.properties.no;delete schema.properties.baslangic_dugumu;delete schema.properties.bitis_dugumu;if(measure)delete schema.properties.uzunluk_m;properties.append(el('h3','',`B${s.no} · Bölüm Özellikleri`),editedField(schema,s,(next,v)=>{next.sistem.segmentler[selected]=v;next.sistem=D.applyDuctPosition(next.sistem,'D'+v.no,{z:v.z_bitis_m||0},measure);},'Seçili kanal bölümü'));const remove=button('Uç bölümü kaldır',()=>{try{const next=D.copy(input);next.sistem=D.deleteDuctSegment(system,s.no);commit(next);}catch(e){toast(e.message);}},'danger small');remove.disabled=geometry.edges.some(e=>e.from==='D'+s.no);properties.append(remove);}
      const n=D.ductGeometry(input.sistem).nodes[selectedNode];if(n){properties.append(el('h3','',`${selectedNode} · Koordinatlar (m)`));const coords={type:'object',properties:{x:{type:'number'},y:{type:'number'},z:{type:'number'}}};properties.append(editedField(coords,n,(next,v)=>{next.sistem=D.applyDuctPosition(next.sistem,selectedNode,v,measure);},'Seçili düğüm'));}
    }
    if(key==='vrf-tasarim'&&input.sistem.kok_grup)D.normalizeGroups(input.sistem.kok_grup);
    draw();
  }
};
