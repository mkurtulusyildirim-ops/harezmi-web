(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.HarezmiDesignState=api;})(globalThis,function(){
  'use strict';
  const copy=x=>structuredClone(x);
  const uid=()=>globalThis.crypto.randomUUID().replaceAll('-','');
  function syncInPlace(target,source){
    if(Array.isArray(target)&&Array.isArray(source)){source.forEach((v,i)=>{if(v&&typeof v==='object'&&target[i]&&typeof target[i]==='object'&&Array.isArray(v)===Array.isArray(target[i]))syncInPlace(target[i],v);else target[i]=copy(v);});target.length=source.length;return target;}
    for(const key of Object.keys(target))if(!(key in source))delete target[key];
    for(const [key,v]of Object.entries(source)){if(v&&typeof v==='object'&&target[key]&&typeof target[key]==='object'&&Array.isArray(v)===Array.isArray(target[key]))syncInPlace(target[key],v);else target[key]=copy(v);}return target;
  }
  function reorderCells(cells,from,to){const next=copy(cells);if(from<0||from>=next.length||to<0||to>=next.length)return next;next.splice(to,0,next.splice(from,1)[0]);next.forEach((c,i)=>c.sira=i);return next;}
  function newCell(tip){return {id:uid(),tip,etiket:'',sira:0,ozellikler:{}};}
  function newZone(name='Yeni mahal'){return {ad:name,alan_m2:25,hacim_m3:75,sogutma_yuku_kw:5,isitma_yuku_kw:6,ic_unite_tipi:'kaset_4yon',ic_unite_adet:1,yuk_kaynagi:'manuel'};}
  function newGroup(ad='Yeni kat',tip='kat'){return {id:uid(),ad,tip,parent_id:null,seviye:0,alt_gruplar:[],zonalar:[],aciklama:''};}
  function findGroup(group,id){if(!group)return null;if(group.id===id)return group;for(const child of group.alt_gruplar||[]){const found=findGroup(child,id);if(found)return found;}return null;}
  function containsGroup(group,id){return !!findGroup(group,id);}
  function normalizeGroups(group,parent=null,level=0,floor=''){
    if(!group.id)group.id=uid();group.parent_id=parent;group.seviye=level;group.alt_gruplar??=[];group.zonalar??=[];
    if(group.tip==='kat')floor=group.ad;
    group.zonalar.forEach(z=>{z.grup_id=group.id;z.grup_adi=group.ad;z.kat=floor;});
    group.alt_gruplar.forEach(c=>normalizeGroups(c,group.id,level+1,floor));return group;
  }
  function moveGroup(group,id,targetId){
    const next=copy(group),moving=findGroup(next,id),target=findGroup(next,targetId);
    if(!moving||!target)throw Error('Taşınacak grup veya hedef bulunamadı.');
    if(next.id===id)throw Error('Kök grup başka bir grubun altına taşınamaz.');
    if(containsGroup(moving,targetId))throw Error('Bir grup kendi alt grubuna taşınamaz.');
    const parent=findGroup(next,moving.parent_id);if(!parent)throw Error('Üst grup bulunamadı.');
    parent.alt_gruplar=parent.alt_gruplar.filter(c=>c.id!==id);target.alt_gruplar.push(moving);
    return normalizeGroups(next);
  }
  function moveZone(group,fromId,index,toId){const next=copy(group),from=findGroup(next,fromId),to=findGroup(next,toId);if(!from||!to||!from.zonalar[index])throw Error('Mahal veya grup bulunamadı.');const zone=from.zonalar.splice(index,1)[0];to.zonalar.push(zone);return normalizeGroups(next);}
  function ductGeometry(system){
    const numbers=new Set(),nodes={},edges=[],parents={},old=system.dugumler||{},children={};
    const segments=system.segmentler||[];
    for(let i=0;i<segments.length;i++){
      const s=segments[i];if(numbers.has(s.no))throw Error('Bölüm numarası yinelenemez.');numbers.add(s.no);
      parents[s.no]=s.dal_kaynagi??(i?segments[i-1].no:null);
    }
    for(const s of segments){let n=s.no;const path=new Set();while(n!==null){if(path.has(n))throw Error('Kanal ağı döngü içeriyor.');path.add(n);if(!(n in parents))throw Error('Kaynak bölüm bulunamadı.');n=parents[n];}}
    const hasLayout=Object.values(old).some(n=>Number(n.x)!==0||Number(n.y)!==0);
    nodes.R=hasLayout&&old.R?copy(old.R):{id:'R',x:0,y:0,z:0};
    function place(no){
      const id='D'+no;if(nodes[id])return nodes[id];const s=segments.find(x=>x.no===no),parent=parents[no],a=parent===null?nodes.R:place(parent);
      const branch=children[parent]||0;children[parent]=branch+1;
      nodes[id]=hasLayout&&old[id]?copy(old[id]):{id,x:a.x+Number(s.uzunluk_m||1),y:a.y+branch*4,z:Number(s.z_bitis_m||0)};
      return nodes[id];
    }
    for(const s of segments){place(s.no);edges.push({no:s.no,from:parents[s.no]===null?'R':'D'+parents[s.no],to:'D'+s.no});}
    Object.values(nodes).forEach(n=>{n.gelen_segmentler=[];n.giden_segmentler=[];});
    edges.forEach((e,i)=>{nodes[e.from].giden_segmentler.push(i);nodes[e.to].gelen_segmentler.push(i);});return {nodes,edges};
  }
  function applyDuctPosition(system,nodeId,point,measure=false){
    const next=copy(system),geometry=ductGeometry(next),node=geometry.nodes[nodeId];if(!node)throw Error('Düğüm bulunamadı.');
    for(const k of ['x','y','z']){if(point[k]!==undefined){const v=Number(point[k]);if(!Number.isFinite(v))throw Error('Koordinat sonlu bir sayı olmalıdır.');node[k]=v;}}
    next.dugumler=geometry.nodes;
    for(const edge of geometry.edges){const s=next.segmentler.find(x=>x.no===edge.no),a=geometry.nodes[edge.from],b=geometry.nodes[edge.to];s.baslangic_dugumu=edge.from;s.bitis_dugumu=edge.to;s.z_baslangic_m=a.z;s.z_bitis_m=b.z;if(measure){const l=Math.hypot(b.x-a.x,b.y-a.y,b.z-a.z);if(l<.01)throw Error('Kanal uzunluğu en az 0,01 m olmalıdır.');s.uzunluk_m=Math.round(l*1000)/1000;}}
    return next;
  }
  function deleteDuctSegment(system,no){
    const next=copy(system),index=next.segmentler.findIndex(s=>s.no===no);if(index<0)return next;
    const geometry=ductGeometry(next);if(geometry.edges.some(e=>e.from==='D'+no))throw Error('Önce bu bölüme bağlı dalları kaldırın veya bağlantılarını değiştirin.');
    next.segmentler.splice(index,1);delete (next.dugumler||{})['D'+no];return next;
  }
  return {copy,uid,syncInPlace,reorderCells,newCell,newZone,newGroup,findGroup,normalizeGroups,moveGroup,moveZone,ductGeometry,applyDuctPosition,deleteDuctSegment};
});
