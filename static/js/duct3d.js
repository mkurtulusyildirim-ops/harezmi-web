// Kayıtlı kanal hesabından etkileşimli 3B ağ + parçacık akışı.
// Fan eğrisi ve renk skalası backend/scene3d.py ile aynı varsayımları kullanır.
import * as THREE from '/static/js/three/three.module.js';
import {OrbitControls} from '/static/js/three/OrbitControls.js';

export const METRICS={
  hiz:{label:'Hız',unit:'m/s',key:'hiz_ms',bands:[[1.5,'#1e3a8a'],[2.5,'#2563eb'],[4.5,'#16a34a'],[6,'#eab308'],[8,'#f97316'],[Infinity,'#dc2626']]},
  basinc:{label:'Basınç kaybı',unit:'Pa',key:'dp_pa',bands:[[5,'#155e75'],[15,'#0e7490'],[30,'#16a34a'],[60,'#eab308'],[100,'#f97316'],[Infinity,'#dc2626']]},
  ses:{label:'Ses',unit:'dB',key:'ses_db',bands:[[35,'#155e75'],[45,'#16a34a'],[55,'#eab308'],[65,'#f97316'],[Infinity,'#dc2626']]}
};

export function colorFor(metric,value){
  const bands=(METRICS[metric]||METRICS.hiz).bands;
  for(const [limit,color] of bands)if(value<limit)return color;
  return bands[bands.length-1][1];
}

export function metricBands(metric){
  const m=METRICS[metric]||METRICS.hiz;let low=0;
  return m.bands.map(([limit,color])=>{const row={from:low,to:Number.isFinite(limit)?limit:null,color,unit:m.unit};low=limit;return row;});
}

const GORUNTU_KALINLIK=1.7;   // Şematik görünümde kanalı okunur kılmak için görsel kalınlaştırma.

function sectionRadius(section){
  const s=section||{};
  if(s.tip==='yuvarlak')return Math.max(Number(s.cap_mm)||200,50)/2000*GORUNTU_KALINLIK;
  return Math.max(Math.max(Number(s.en_mm)||200,Number(s.boy_mm)||200)/1000/2,.025)*GORUNTU_KALINLIK;
}

export function mount(host,{scene:data,onSelect}={}){
  const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.domElement.setAttribute('aria-label','Etkileşimli 3B kanal ağı; sürükleyerek döndürün, tekerlekle yaklaşın.');
  host.append(renderer.domElement);
  const scene=new THREE.Scene();
  const camera=new THREE.PerspectiveCamera(45,1,.01,100000);
  camera.up.set(0,0,1);
  const controls=new OrbitControls(camera,renderer.domElement);
  controls.enableDamping=true;controls.dampingFactor=.08;
  scene.add(new THREE.HemisphereLight(0xdff2ff,0x1b2c44,1.9));
  const key=new THREE.DirectionalLight(0xffffff,2.6);key.position.set(30,-40,60);scene.add(key);
  const fill=new THREE.DirectionalLight(0x8fd4ff,1.1);fill.position.set(-30,30,-20);scene.add(fill);

  const group=new THREE.Group();scene.add(group);
  const segments=Array.isArray(data?.segments)?data.segments:[];
  const meshes=[];
  const labelItems=[];
  let currentMetric='hiz',labelsOn=true,particlesOn=true,dragging=null,sceneSpan=10,dataBounds=null;

  function disposeObject(object){
    if(object.geometry)object.geometry.dispose();
    if(object.material){
      const list=Array.isArray(object.material)?object.material:[object.material];
      for(const m of list){for(const key of ['map','alphaMap','emissiveMap'])if(m[key])m[key].dispose();m.dispose();}
    }
  }

  function build(){
    const bounds=new THREE.Box3();
    for(const segment of segments){
      const a=new THREE.Vector3(...segment.a),b=new THREE.Vector3(...segment.b);
      bounds.expandByPoint(a);bounds.expandByPoint(b);
      const direction=b.clone().sub(a),length=direction.length();
      if(length<1e-6)continue;
      direction.divideScalar(length);
      const section=segment.kesit||{};
      let geometry,axis;
      if(section.tip==='yuvarlak'){
        const radius=sectionRadius(section);
        geometry=new THREE.CylinderGeometry(radius,radius,length,20,1,false);
        axis=new THREE.Vector3(0,1,0);
      }else{
        const width=Math.max(Number(section.en_mm)||200,50)/1000*GORUNTU_KALINLIK;
        const height=Math.max(Number(section.boy_mm)||200,50)/1000*GORUNTU_KALINLIK;
        geometry=new THREE.BoxGeometry(length,width,height);
        axis=new THREE.Vector3(1,0,0);
      }
      const material=new THREE.MeshStandardMaterial({color:segment.renk||'#4fb3c9',metalness:.12,roughness:.42,emissive:new THREE.Color(segment.renk||'#4fb3c9'),emissiveIntensity:.27,transparent:true,opacity:.96});
      const mesh=new THREE.Mesh(geometry,material);
      mesh.position.copy(a).add(b).multiplyScalar(.5);
      mesh.quaternion.setFromUnitVectors(axis,direction);
      mesh.userData.segment=segment;mesh.userData.renk=segment.renk||'#4fb3c9';
      const edges=new THREE.LineSegments(new THREE.EdgesGeometry(geometry,35),new THREE.LineBasicMaterial({color:0xffffff,transparent:true,opacity:.16}));
      mesh.add(edges);
      group.add(mesh);meshes.push(mesh);
    }

    const radii={};
    for(const segment of segments){
      const radius=sectionRadius(segment.kesit);
      for(const id of [segment.baslangic_dugumu,segment.bitis_dugumu])radii[id]=Math.max(radii[id]||0,radius);
    }
    const jointMaterial=new THREE.MeshStandardMaterial({color:'#a9c9dc',metalness:.35,roughness:.35});
    for(const [id,node] of Object.entries(data?.nodes||{})){
      const radius=radii[id]||.08;
      const joint=new THREE.Mesh(new THREE.SphereGeometry(radius*1.02,18,12),jointMaterial.clone());
      joint.position.set(node.x,node.y,node.z);group.add(joint);
    }

    if(!bounds.isEmpty()){
      dataBounds=bounds.clone();
      const size=bounds.getSize(new THREE.Vector3());
      const center=bounds.getCenter(new THREE.Vector3());
      const shellGeometry=new THREE.BoxGeometry(size.x+2.5,size.y+2.5,size.z+2.5);
      const shell=new THREE.Mesh(shellGeometry,new THREE.MeshBasicMaterial({color:0x3d7ea6,transparent:true,opacity:.045,side:THREE.DoubleSide,depthWrite:false}));
      shell.position.copy(center);group.add(shell);
      const shellWire=new THREE.LineSegments(new THREE.EdgesGeometry(shellGeometry),new THREE.LineBasicMaterial({color:0x3d7ea6,transparent:true,opacity:.22}));
      shellWire.position.copy(center);group.add(shellWire);
      const span=Math.max(size.x,size.y,10);sceneSpan=span;
      const grid=new THREE.GridHelper(span*2.2,Math.max(6,Math.round(span/1.5)),0x2b5c86,0x17324d);
      grid.rotation.x=Math.PI/2;grid.position.set(center.x,center.y,bounds.min.z-.4);
      grid.material.transparent=true;grid.material.opacity=.4;group.add(grid);
      const axes=new THREE.AxesHelper(Math.max(span*.18,1));axes.position.set(bounds.min.x,bounds.min.y,bounds.min.z);group.add(axes);
    }
  }

  const labelLayer=document.createElement('div');labelLayer.className='duct-3d-labels';host.append(labelLayer);
  function buildLabels(){
    labelLayer.replaceChildren();labelItems.length=0;
    for(const segment of segments){
      const a=new THREE.Vector3(...segment.a),b=new THREE.Vector3(...segment.b);
      const mid=a.clone().add(b).multiplyScalar(.5);
      const node=document.createElement('div');node.className='duct-label';node.dataset.no=String(segment.no);
      const title=document.createElement('strong');title.textContent=`B${segment.no}`;
      const line=document.createElement('span');line.textContent=`${segment.debi_m3h} m³/h · ${segment.hiz_ms} m/s`;
      const sub=document.createElement('small');
      sub.textContent=[segment.kesit?.etiket,Number.isFinite(segment.dp_pa)?`${segment.dp_pa} Pa`:''].filter(Boolean).join(' · ');
      node.append(title,line,sub);
      labelLayer.append(node);labelItems.push({node,mid});
    }
    if(segments.length>45){labelLayer.style.display='none';labelsOn=false;}
  }
  function updateLabels(width,height){
    if(!labelsOn)return;
    const placed=[];
    for(const item of labelItems){
      const v=item.mid.clone().project(camera);
      if(v.z>1||v.z<-1){item.node.style.display='none';continue;}
      item.node.style.display='';
      if(!item.w){item.w=item.node.offsetWidth||120;item.h=item.node.offsetHeight||46;}
      const x=(v.x*.5+.5)*width;
      let y=(-v.y*.5+.5)*height;
      // Etiketler üst üste binerse alttaki kutu kadar aşağı kaydırılır.
      for(let attempt=0;attempt<6;attempt++){
        const rect={l:x-item.w/2,r:x+item.w/2,t:y-item.h/2,b:y+item.h/2};
        const clash=placed.find(p=>rect.l<p.r&&rect.r>p.l&&rect.t<p.b&&rect.b>p.t);
        if(!clash)break;
        y=clash.b+item.h/2+5;
      }
      placed.push({l:x-item.w/2,r:x+item.w/2,t:y-item.h/2,b:y+item.h/2});
      item.node.style.transform=`translate(-50%,-50%) translate(${x}px,${y}px)`;
    }
  }

  let flow=null;
  function buildParticles(){
    if(flow){group.remove(flow.points);disposeObject(flow.points);flow=null;}
    if(!segments.length)return;
    const perSegment=Math.max(2,Math.min(14,Math.round(90/segments.length)));
    const items=[];
    for(const segment of segments){
      const a=new THREE.Vector3(...segment.a),b=new THREE.Vector3(...segment.b);
      const speed=.05+Math.min(Number(segment.hiz_ms)||0,12)*.03;
      for(let i=0;i<perSegment;i++)items.push({a,b,t:(i/perSegment+Math.random()*.25)%1,speed});
    }
    const positions=new Float32Array(items.length*3);
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.BufferAttribute(positions,3));
    const material=new THREE.PointsMaterial({color:0xeaffff,size:Math.max(.09,sceneSpan/110),sizeAttenuation:true,transparent:true,opacity:.95,depthWrite:false,depthTest:false});
    const points=new THREE.Points(geometry,material);points.frustumCulled=false;points.renderOrder=3;
    group.add(points);flow={items,points,positions};
  }
  function updateParticles(delta){
    if(!flow)return;
    const {items,positions,points}=flow;
    for(let i=0;i<items.length;i++){
      const item=items[i];item.t=(item.t+delta*item.speed)%1;
      positions[i*3]=item.a.x+(item.b.x-item.a.x)*item.t;
      positions[i*3+1]=item.a.y+(item.b.y-item.a.y)*item.t;
      positions[i*3+2]=item.a.z+(item.b.z-item.a.z)*item.t;
    }
    points.geometry.attributes.position.needsUpdate=true;
  }

  const ray=new THREE.Raycaster(),pointer=new THREE.Vector2();
  let selected=null,down=null;
  function select(mesh){
    if(selected&&selected!==mesh){selected.material.emissive.set(selected.userData.renk);selected.material.emissiveIntensity=.27;selected.material.opacity=.96;}
    selected=mesh||null;
    if(selected){selected.material.emissive.setHex(0x1d4ed8);selected.material.emissiveIntensity=.6;selected.material.opacity=1;onSelect?.(selected.userData.segment);}
  }
  renderer.domElement.addEventListener('pointerdown',event=>{down=[event.clientX,event.clientY];});
  renderer.domElement.addEventListener('pointerup',event=>{
    if(event.button!==0||!down||Math.hypot(event.clientX-down[0],event.clientY-down[1])>5)return;
    const rect=renderer.domElement.getBoundingClientRect();
    pointer.set((event.clientX-rect.left)/rect.width*2-1,-((event.clientY-rect.top)/rect.height)*2+1);
    ray.setFromCamera(pointer,camera);
    const hit=ray.intersectObjects(meshes,false)[0];
    if(hit)select(hit.object);
  });

  function fit(){
    const box=dataBounds&&!dataBounds.isEmpty()?dataBounds:new THREE.Box3().setFromObject(group);
    if(box.isEmpty())return;
    width=host.clientWidth||0;height=host.clientHeight||0;
    if(width<2||height<2)return;   // Gizli panelde kadraj hesaplanmaz.
    renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();
    const center=box.getCenter(new THREE.Vector3());
    const radius=Math.max(box.getSize(new THREE.Vector3()).length()/2,1);
    const direction=new THREE.Vector3(.55,-.72,.45).normalize();
    // Kadraj, kanal uçlarını (gerçek siluet) sığdıracak şekilde ayarlanır.
    const points=[];
    for(const segment of segments){points.push(new THREE.Vector3(...segment.a),new THREE.Vector3(...segment.b));}
    if(!points.length)for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z])points.push(new THREE.Vector3(x,y,z));
    let distance=radius*2.6;
    // Görünüm alanına göre mesafeyi ayarla: dar panellerde yatay taşmayı önler.
    // Hedef: en dış kanal ucu NDC'de ~0.89 kalsın (%11 kenar payı, yuvarlak dirsek payı dahil).
    const target=1/1.12;
    for(let pass=0;pass<8;pass++){
      camera.position.copy(center).addScaledVector(direction,distance);
      camera.lookAt(center);camera.updateMatrixWorld();
      let ratio=0;
      for(const point of points){const p=point.clone().project(camera);ratio=Math.max(ratio,Math.abs(p.x),Math.abs(p.y));}
      if(!Number.isFinite(ratio)||ratio<=0)break;
      const correction=Math.min(Math.max(ratio/target,.7),1.4);
      if(Math.abs(correction-1)<.005)break;
      distance*=correction;
    }
    camera.position.copy(center).addScaledVector(direction,distance);
    camera.lookAt(center);camera.updateMatrixWorld();
    camera.near=Math.max(distance/800,.01);camera.far=distance*20+radius*20;camera.updateProjectionMatrix();
    controls.target.copy(center);controls.update();
    // Kadraj değişir değişmez kareyi tazele: ilk boyamada boş panel görünmesin.
    updateLabels(width,height);
    renderer.render(scene,camera);
  }

  let width=1,height=1,userMoved=false;
  controls.addEventListener('start',()=>{userMoved=true;});
  const resize=new ResizeObserver(()=>{
    width=host.clientWidth||1;height=host.clientHeight||1;
    renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();
    if(!userMoved)fit();
  });
  resize.observe(host);
  // Görünürlük: IntersectionObserver bazı ortamlarda yanlış "görünmez" bildirip çizimi
  // tamamen durdurabiliyordu. Bunun yerine seyrek aralıklarla konum ölçümü yapılır.
  let onscreen=true,frame=0;
  function checkOnscreen(){
    if(!host.isConnected){onscreen=false;return;}
    const rect=host.getBoundingClientRect();
    if(rect.width<2||rect.height<2){onscreen=false;return;}
    onscreen=rect.bottom>0&&rect.right>0&&rect.top<(window.innerHeight||0)&&rect.left<(window.innerWidth||0);
  }

  let last=performance.now();
  renderer.setAnimationLoop(()=>{
    const now=performance.now(),delta=Math.min((now-last)/1000,.05);last=now;
    if(document.hidden)return;
    if(frame++%30===0)checkOnscreen();
    if(!onscreen)return;
    controls.update();
    if(particlesOn)updateParticles(delta);
    updateLabels(width,height);
    renderer.render(scene,camera);
  });

  width=host.clientWidth||1;height=host.clientHeight||1;
  renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();
  build();buildLabels();buildParticles();fit();

  return {
    fit,
    resize(){
      // Sekme değişiminde panel yeni görünür olduğunda ölçü sıfırdan büyür;
      // bu durumda kadraj da tazelenir (kullanıcı kamerayı oynatmadıysa).
      const w=host.clientWidth||0,h=host.clientHeight||0;
      if(w<2||h<2)return;
      width=w;height=h;
      renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();
      frame=0;
      if(!userMoved)fit();
    },
    setMetric(metric){
      if(!METRICS[metric])return;
      currentMetric=metric;
      for(const mesh of meshes){
        const segment=mesh.userData.segment;
        const color=colorFor(metric,Number(segment[METRICS[metric].key])||0);
        mesh.material.color.set(color);mesh.material.emissive.set(color);mesh.userData.renk=color;
      }
      return currentMetric;
    },
    toggleLabels(on){labelsOn=!!on;labelLayer.style.display=labelsOn?'':'none';},
    toggleParticles(on){particlesOn=!!on;if(flow)flow.points.visible=particlesOn;},
    dispose(){
      renderer.setAnimationLoop(null);resize.disconnect();controls.dispose();
      group.traverse(disposeObject);
      renderer.dispose();host.replaceChildren();
    }
  };
}
