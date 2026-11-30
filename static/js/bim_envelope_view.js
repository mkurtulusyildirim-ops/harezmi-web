const element=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
export function reviewPanel(data,onApply,onError,onDirty=()=>{},onCancel=()=>{}){
 const panel=element('section');panel.className='bim-envelope-review';panel.append(element('h3','Mahalle ilişkili dış yüzeyler'),element('p',data.scope));
 let revision=0;const changed=()=>{revision++;onDirty();};
 const shell=data.shell_check||{status:'unverified',label:'Kenar kontrol kaydı yok'};
 const shellStatus=element('p','Mahalin kenar kontrolü: '+shell.label+' · Açık kenar: '+(shell.open_edge_count??'bilinmiyor')+' · Eksik geometri: '+(shell.missing_geometry?.length??'bilinmiyor'));
 shellStatus.className=shell.status==='matched_edges'?'message':'message error';panel.append(shellStatus,element('p',shell.limits||'Bu sonuç, tam mahal kabuğu ve mühendislik uygunluk onayı değildir.'));
 if(!data.rows.length){panel.append(element('p','Bu mahal için açık fiziksel dış sınır yok. Yapı elemanlarını mevcut formda elle tanımlayın.'));return panel;}
 const reviews=[];
 for(const row of data.rows){
  const card=element('fieldset');card.append(element('legend',row.name+' · '+(row.kind||'Desteklenmeyen tür')));
  const detail=element('p','IFC elemanı: '+row.element_guid+' · Sınır: '+row.boundary_id);detail.className='muted';card.append(detail);
  const controls=element('div');controls.className='form-grid';
  function field(label,control){const l=element('label',label);l.append(control);controls.append(l);return control;}
  const area=element('input');area.type='number';area.min='.000001';area.step='any';area.value=row.area_m2??'';field('Net yüzey alanı (m²)',area);
  const u=element('input');u.type='number';u.min='.000001';u.max='100';u.step='any';u.value=row.u?.value??'';u.placeholder='U değeri gerekli';field('U değeri (W/m²K)',u);
  const direction=element('select');for(const value of ['', 'K','KD','D','GD','G','GB','B','KB','Yatay']){const o=element('option',value||'Yönü doğrulayın');o.value=value;direction.append(o);}field('Yön / yatay yüzey',direction);
  const override=element('input');override.type='checkbox';field('Eksik veya değiştirdiğim alanı kullanıcı düzeltmesi olarak onaylıyorum',override);
  card.append(controls,element('p',row.u?'Model U kaynağı: '+row.u.source:'Modelde açık birimli U değeri yok; kullanıcı girişi gerekiyor.'));
  for(const control of [area,u,direction,override]){control.addEventListener('input',changed);control.addEventListener('change',changed);}
  for(const issue of row.issues){const p=element('p',issue);p.className='message error';card.append(p);}
  panel.append(card);reviews.push({row,area,u,direction,override});
 }
 if(data.skipped.length)panel.append(element('p',data.skipped.length+' sınır dış yüzey aktarımına dahil edilmedi (iç/sanal/özel sınır). Bunlar için ayrı tasarım kontrolü gerekir.'));
 const scopeAck=element('input');scopeAck.type='checkbox';scopeAck.setAttribute('aria-label','Eksik mahal kabuğu kapsamında devam etmeyi onaylıyorum');scopeAck.addEventListener('change',changed);
 if(shell.status!=='matched_edges'){const label=element('label','Eksik veya doğrulanamayan mahal kabuğuyla yalnızca bu dış yüzeylerin hesaplanacağını biliyorum. ');label.prepend(scopeAck);panel.append(label);}
 const apply=element('button','Yüzeyleri kontrol ettim, hesap formuna uygula');apply.type='button';apply.className='btn secondary';
 apply.onclick=async()=>{const values=reviews.map(r=>({boundary_id:r.row.boundary_id,area_m2:Number(r.area.value),u_w_m2k:Number(r.u.value),direction:r.direction.value,area_override_confirmed:r.override.checked}));if(values.some(v=>!v.direction||!(v.area_m2>0)||!(v.u_w_m2k>0)))return onError('Her yüzey için pozitif alan, U değeri ve yön gereklidir.');if(shell.status!=='matched_edges'&&!scopeAck.checked)return onError('Eksik veya doğrulanamayan mahal kabuğu kapsamını ayrıca onaylayın.');const currentRevision=revision;apply.disabled=true;try{await onApply(values,scopeAck.checked,()=>revision===currentRevision&&!panel.hidden);}catch(e){if(revision===currentRevision&&!panel.hidden)onError(e.message);}finally{apply.disabled=false;}};
 const cancel=element('button','İncelemeyi kapat, elle girişe devam et');cancel.type='button';cancel.className='btn secondary small';cancel.onclick=()=>{revision++;panel.hidden=true;onCancel();};
 panel.append(apply,cancel);return panel;
}
