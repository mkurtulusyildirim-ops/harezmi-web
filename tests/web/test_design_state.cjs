const test=require('node:test');
const assert=require('node:assert/strict');
const D=require('../../static/js/design_state.js');

test('Hücre sıralaması kimlikleri korur ve sıra alanını yeniler',()=>{
  const a=D.newCell('filtre'),b=D.newCell('fan'),c=D.newCell('sogutucu');
  const next=D.reorderCells([a,b,c],2,0);
  assert.deepEqual(next.map(x=>x.tip),['sogutucu','filtre','fan']);
  assert.deepEqual(next.map(x=>x.sira),[0,1,2]);assert.equal(next[0].id,c.id);assert.equal(a.sira,0);
});
function building(){const root=D.newGroup('A Blok','blok'),a=D.newGroup('Kat 1'),b=D.newGroup('Kat 2');a.zonalar.push(D.newZone('Oda 1'));root.alt_gruplar.push(a,b);return D.normalizeGroups(root);}
test('Mahal taşıma kat, grup ve üst kimliklerini tutarlı tutar',()=>{
  const root=building(),[a,b]=root.alt_gruplar,next=D.moveZone(root,a.id,0,b.id);
  assert.equal(next.alt_gruplar[0].zonalar.length,0);assert.equal(next.alt_gruplar[1].zonalar[0].kat,'Kat 2');assert.equal(next.alt_gruplar[1].zonalar[0].grup_id,b.id);assert.equal(root.alt_gruplar[0].zonalar.length,1);
});
test('Grup döngüsü ve kökü taşıma engellenir',()=>{
  const root=building(),child=D.newGroup('Alt kat');root.alt_gruplar[0].alt_gruplar.push(child);D.normalizeGroups(root);
  assert.throws(()=>D.moveGroup(root,root.id,child.id),/Kök/);assert.throws(()=>D.moveGroup(root,root.alt_gruplar[0].id,child.id),/kendi alt/);
  const next=D.moveGroup(root,child.id,root.alt_gruplar[1].id);assert.equal(D.findGroup(next,child.id).parent_id,root.alt_gruplar[1].id);
});
function duct(){return {segmentler:[{no:1,uzunluk_m:5,debi_m3h:1000,z_bitis_m:0},{no:2,uzunluk_m:4,debi_m3h:600,dal_kaynagi:1,z_bitis_m:0},{no:3,uzunluk_m:3,debi_m3h:400,dal_kaynagi:1,z_bitis_m:0}],dugumler:{}};}
test('Kanal ağında ortak dal bağlantısı ve benzersiz düğümler',()=>{
  const g=D.ductGeometry(duct());assert.equal(g.edges[1].from,'D1');assert.equal(g.edges[2].from,'D1');assert.equal(g.nodes.D1.giden_segmentler.length,2);
});
test('Koordinat sürükleme uzunluğu isteğe bağlı değiştirir',()=>{
  const original=duct(),moved=D.applyDuctPosition(original,'D1',{x:3,y:4,z:12},false);
  assert.equal(moved.segmentler[0].uzunluk_m,5);assert.equal(moved.segmentler[0].z_bitis_m,12);assert.equal(moved.segmentler[1].z_baslangic_m,12);
  const measured=D.applyDuctPosition(original,'D1',{x:3,y:4,z:12},true);assert.equal(measured.segmentler[0].uzunluk_m,13);assert.equal(original.segmentler[0].z_bitis_m,0);
});
test('Kanal döngüsü, eksik kaynak ve bağlı ana hat silme engellenir',()=>{
  const a=duct();a.segmentler[0].dal_kaynagi=3;assert.throws(()=>D.ductGeometry(a),/döngü/);
  const b=duct();b.segmentler[1].dal_kaynagi=99;assert.throws(()=>D.ductGeometry(b),/bulunamadı/);
  assert.throws(()=>D.deleteDuctSegment(duct(),1),/bağlı/);assert.equal(D.deleteDuctSegment(duct(),3).segmentler.length,2);
});
test('Form ile editör aynı nesne ve dizi bağlarını korur',()=>{
  const input={ks:{q_isitma_w:100,hucreler:[D.newCell('filtre'),D.newCell('fan')]},notes:['ilk']};
  const object=input.ks,array=input.ks.hucreler,first=array[0];const next=D.copy(input);next.ks.hucreler=D.reorderCells(next.ks.hucreler,0,1);D.syncInPlace(input,next);
  assert.equal(input.ks,object);assert.equal(input.ks.hucreler,array);assert.equal(input.ks.hucreler[0],first);assert.equal(first.tip,'fan');
  object.q_isitma_w=500;assert.equal(input.ks.q_isitma_w,500);
});
