const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {parseHTML}=require('linkedom');
const D=require('../../static/js/design_state.js');
const fixtures=JSON.parse(fs.readFileSync(__dirname+'/editor_fixtures.json','utf8'));
function setup(key){
  const {window}=parseHTML('<html><body data-tab="5"><div id="calculation-container"></div><div id="toast"></div></body></html>');
  // LinkeDOM'da select.value salt okunur; gerçek tarayıcı davranışını testte tamamla.
  Object.defineProperty(window.HTMLSelectElement.prototype,'value',{configurable:true,get(){return [...this.options].find(o=>o.selected)?.value??this.options[0]?.value??'';},set(value){[...this.options].forEach(o=>o.selected=o.value===String(value));}});
  window.HarezmiDesignState=D;window.harezmiProject='default';const stored=new Map();
  const context=vm.createContext({window,document:window.document,structuredClone,crypto:globalThis.crypto,console,setTimeout:()=>0,clearTimeout:()=>{},URL,Headers,Intl,requestAnimationFrame:fn=>fn(),localStorage:{getItem:k=>stored.get(k)||null,setItem:(k,v)=>stored.set(k,v)},fetch:()=>{throw Error('Bu testte ağ çağrısı beklenmiyor.');}});
  vm.runInContext(fs.readFileSync(__dirname+'/../../static/js/workspace.js','utf8'),context);
  vm.runInContext(fs.readFileSync(__dirname+'/../../static/js/design_editors.js','utf8'),context);
  context.fixture=structuredClone(fixtures[key]);context.moduleKey=key;
  vm.runInContext('currentModule=moduleKey;currentSchema=fixture;currentInput=structuredClone(fixture.example);currentProject={id:"default",data:{},revision:1};drawCalculation();',context);
  function btn(text){const b=[...window.document.querySelectorAll('button')].find(b=>b.textContent===text);assert.ok(b,'Düğme bulunamadı: '+text);return b;}
  const click=text=>btn(text).dispatchEvent(new window.Event('click',{bubbles:true}));
  const input=()=>vm.runInContext('structuredClone(currentInput)',context);
  function edit(label,value){const l=[...window.document.querySelectorAll('label')].find(l=>l.textContent===label);assert.ok(l,'Alan bulunamadı: '+label);const node=window.document.getElementById(l.htmlFor||l.getAttribute('for'));assert.ok(node);node.value=String(value);node.dispatchEvent(new window.Event('input',{bubbles:true}));return node;}
  return {window,context,click,input,edit};
}
test('AHU editörü ekler, sıralar, geri alır ve form yükünü korur',()=>{
  const ui=setup('ahu-hucre'),before=ui.input();
  ui.click('＋ Hücre ekle');assert.equal(ui.input().ks.hucreler.length,before.ks.hucreler.length+1);
  ui.click('← Sola taşı');assert.equal(ui.input().ks.hucreler.at(-2).tip,'filtre');
  ui.click('↶ Geri al');assert.equal(ui.input().ks.hucreler.at(-1).tip,'filtre');
  const value=ui.input().ks.q_isitma_w;ui.edit('Etiket','Yeni filtre');
  ui.edit('Isıtma yükü (W)',value+5000);
  assert.equal(ui.input().ks.hucreler.at(-1).etiket,'Yeni filtre');assert.equal(ui.input().ks.q_isitma_w,value+5000);
});
test('VRF editörü yeni kat ve mahal ekler; grup metadata güncel kalır',()=>{
  const ui=setup('vrf-tasarim'),before=ui.input().sistem.kok_grup.alt_gruplar.length;
  ui.click('＋ Alt kat / grup');ui.click('＋ Mahal ekle');const group=ui.input().sistem.kok_grup.alt_gruplar.at(-1);
  assert.equal(ui.input().sistem.kok_grup.alt_gruplar.length,before+1);assert.equal(group.zonalar.length,1);assert.equal(group.zonalar[0].grup_id,group.id);assert.equal(group.zonalar[0].kat,group.ad);
  ui.click('↶ Geri al');assert.equal(ui.input().sistem.kok_grup.alt_gruplar.at(-1).zonalar.length,0);
  ui.click('↷ Yinele');assert.equal(ui.input().sistem.kok_grup.alt_gruplar.at(-1).zonalar.length,1);
});
test('Kanal editörü dal ekler; koordinat değişikliği girdilere işlenir',()=>{
  const ui=setup('hava-hesapla_v6'),before=ui.input().sistem.segmentler.length;
  ui.click('＋ Seçili bölümden dal ekle');assert.equal(ui.input().sistem.segmentler.length,before+1);assert.equal(ui.input().sistem.segmentler.at(-1).dal_kaynagi,1);
  ui.edit('X',2);assert.equal(ui.input().sistem.dugumler.R.x,2);
  ui.click('↶ Geri al');assert.equal(ui.input().sistem.dugumler.R?.x??0,0);
});
test('AHU sürükle-bırak gerçek hücreyi taşır ve seçili tutar',()=>{
  const ui=setup('ahu-hucre'),cards=ui.window.document.querySelectorAll('.ahu-cell'),dragged=ui.input().ks.hucreler[2].id;
  const drop=new ui.window.Event('drop',{bubbles:true,cancelable:true});drop.dataTransfer={getData:()=>String(2)};cards[0].dispatchEvent(drop);
  assert.equal(ui.input().ks.hucreler[0].id,dragged);assert.equal(ui.window.document.querySelector('.ahu-cell.selected .ahu-order').textContent,'01');
});
test('Grafik yüklenirken tasarım değişirse eski PDF düğmesi açılmaz',async()=>{
  const ui=setup('ahu-hucre');let release;const gate=new Promise(resolve=>release=resolve);
  ui.window.HarezmiVisuals={render:async()=>gate};ui.context.fakePost=async()=>({id:'record-1',result:{q_isitma_toplam_w:100}});vm.runInContext('post=fakePost',ui.context);
  const pending=ui.window.document.getElementById('calculation-form').onsubmit({preventDefault(){}});
  await Promise.resolve();await Promise.resolve();vm.runInContext('currentInput.ks.q_isitma_w+=100;invalidate()',ui.context);release();await pending;
  assert.equal(ui.window.document.getElementById('download-result').disabled,true);
});
