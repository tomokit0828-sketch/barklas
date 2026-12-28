// RTFKT INDUSTRY / LAB SPC-1000 — 見学ページ
// 三つの見方を一つの絵面で切り替える: 歩く (実時間の模型) / 見回す (全天球) / 物を見る (回転撮影)
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const $=s=>document.querySelector(s);
const stage=$('#stage'), fade=$('#fade'), here=$('#here'), hint=$('#hint');
const msg=$('#msg'), fill=$('#fill'), load=$('#load');

const D=await (await fetch('tour.json')).json();
const NB=D.spots.map(()=>[]);
for(const [a,b] of D.links){ NB[a].push(b); NB[b].push(a); }

// ---- 絵を出す土台 ----
const renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'high-performance',logarithmicDepthBuffer:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.setSize(innerWidth,innerHeight);
renderer.shadowMap.enabled=false;
renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.toneMappingExposure=0.9;
stage.appendChild(renderer.domElement);
const camera=new THREE.PerspectiveCamera(74,innerWidth/innerHeight,0.06,80);
camera.up.set(0,1,0);
let scene=new THREE.Scene();

// Blender(x,y,z) -> three(x,y,z) = (-x, z, y)。撮影時の正面 -Y が three の -Z になる
const toThree=(p,h=0)=>new THREE.Vector3(-p.x,h,p.y);
const toWalk=(p,h=0)=>new THREE.Vector3(p.x,h,-p.y);   // GLB は Y 上向きで書き出し済み
function aimHall(){ const d=new THREE.Vector3(2,1.6,-2).sub(pos); yaw=Math.atan2(-d.x,-d.z); pitch=0; }   // ホールの中心を向く

// ---- 共通の見回し ----
let yaw=0,pitch=0,fov=74,drag=null,pinch=null;
renderer.domElement.addEventListener('pointerdown',e=>drag={x:e.clientX,y:e.clientY,moved:0});
addEventListener('pointerup',()=>drag=null);
addEventListener('pointermove',e=>{
  if(!drag) return;
  const k=(mode==='part')?.6:0.0022*(fov/74);
  if(mode==='part'){ spinBy((e.clientX-drag.x)*-0.35); }
  else { yaw-=(e.clientX-drag.x)*k; pitch=Math.max(-1.45,Math.min(1.45,pitch-(e.clientY-drag.y)*k)); }
  drag={x:e.clientX,y:e.clientY};
});
addEventListener('wheel',e=>{ if(mode!=='part') fov=Math.max(28,Math.min(100,fov+Math.sign(e.deltaY)*3)); },{passive:true});
addEventListener('touchmove',e=>{
  if(e.touches.length!==2) return;
  const d=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);
  if(pinch) fov=Math.max(28,Math.min(100,fov*pinch/d));
  pinch=d;
},{passive:true});
addEventListener('touchend',()=>pinch=null);
const keys=new Set();
addEventListener('keydown',e=>{keys.add(e.key.toLowerCase()); if(mode==='walk'&&e.key.startsWith('Arrow'))e.preventDefault();});
addEventListener('keyup',e=>keys.delete(e.key.toLowerCase()));
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);});

// ---- 見回す (全天球) ----
const texCache=new Map();
function pano(i){
  const id=D.spots[i].id;
  if(!texCache.has(id)) texCache.set(id,new Promise((res,rej)=>new THREE.TextureLoader().load(
    'pano/'+id+'.jpg',t=>{t.mapping=THREE.EquirectangularReflectionMapping;t.colorSpace=THREE.SRGBColorSpace;res(t);},undefined,rej)));
  return texCache.get(id);
}
let cur=0;
const panoScene=new THREE.Scene();
const hsEls=[];
async function passGate(g){                       // 扉。通るのに手間がかかることを見せる
  const el=document.getElementById('gate');
  el.innerHTML='<b>'+g.title+'</b>'+g.lines.map(x=>'<i>'+x+'</i>').join('');
  el.classList.add('on'); await new Promise(r=>setTimeout(r,g.sec||2000));
  el.classList.remove('on'); await new Promise(r=>setTimeout(r,320));
}
async function goSpot(i,quiet){
  const t=await pano(i);
  const g=D.spots[i].gate;
  if(!quiet&&g&&i!==cur){ fade.style.opacity=1; await new Promise(r=>setTimeout(r,200)); await passGate(g); }
  else if(!quiet){ fade.style.opacity=1; await new Promise(r=>setTimeout(r,200)); }
  cur=i; panoScene.background=t; here.textContent=D.spots[i].name;
  if(D.spots[i].info) showInfo(D.spots[i].info);
  buildHotspots(); drawMap(); fade.style.opacity=0;
  for(const j of NB[i]) pano(j);
}
function buildHotspots(){
  hsEls.forEach(e=>e.remove()); hsEls.length=0;
  if(mode!=='look') return;
  for(const j of NB[cur]){
    const d=toThree(D.spots[j]).sub(toThree(D.spots[cur]));
    const dist=d.length(); d.normalize().multiplyScalar(6); d.y=-2.5;
    const el=document.createElement('div'); el.className='hs';
    el.innerHTML='<b>'+D.spots[j].id.slice(0,2)+'</b><span>'+D.spots[j].name+'  '+dist.toFixed(1)+' M</span>';
    el.onclick=()=>goSpot(j); el.dir3=d; document.body.appendChild(el); hsEls.push(el);
  }
}

// ---- 歩く (実時間の模型) ----
let walkScene=null, walkReady=null, walkPlaced=false, pos=new THREE.Vector3();
function buildWalk(){
  if(walkReady) return walkReady;
  walkReady=(async()=>{
    const s=new THREE.Scene(); s.background=new THREE.Color(0x0b0b0c);
    const pm=new THREE.PMREMGenerator(renderer);
    s.environment=pm.fromScene(new RoomEnvironment(),0.04).texture; s.environmentIntensity=0.22;
    for(const y of [-7,-4.3,-1.3,1.2,3.7]){
      const l=new THREE.PointLight(0xfafff8,8,17,2); l.position.set(2,4.1,-y); s.add(l);   // three 座標 (x,z,-y)
    }
    s.add(new THREE.HemisphereLight(0xc8d2e0,0x14141a,0.35));
    const sun=new THREE.DirectionalLight(0xdbe6ff,0.45); sun.position.set(9,4,3);
    s.add(sun); s.add(sun.target); sun.target.position.set(1,1,3);
    const g=await new Promise((res,rej)=>new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
      .load(D.walk.glb,res,e=>{ if(e.total){msg.textContent='真空引き '+Math.round(e.loaded/e.total*100)+' %';
        fill.style.width=(e.loaded/e.total*100)+'%';} },rej));
    g.scene.traverse(o=>{ const ms=o.material?(Array.isArray(o.material)?o.material:[o.material]):[];
      for(const m of ms){ if(m.emissive&&m.emissiveIntensity!==undefined){ m.emissiveIntensity*=0.12; }
        if(m.color&&m.color.r>0.93&&m.color.g>0.93&&m.color.b>0.93) m.color.multiplyScalar(0.80); } });   // Blender は AgX、three は ACES。発光と白を抑える
    s.add(g.scene);
    return s;
  })();
  return walkReady;
}
function walkStep(dt){
  const dir=new THREE.Vector3(-Math.sin(yaw),0,-Math.cos(yaw));
  const right=new THREE.Vector3(-dir.z,0,dir.x);
  const v=1.3*dt*(keys.has('shift')?2.4:1);
  if(keys.has('w')||keys.has('arrowup'))   pos.addScaledVector(dir,v);
  if(keys.has('s')||keys.has('arrowdown')) pos.addScaledVector(dir,-v);
  if(keys.has('a')||keys.has('arrowleft')) pos.addScaledVector(right,-v);
  if(keys.has('d')||keys.has('arrowright'))pos.addScaledVector(right,v);
  if(keys.has('q')) pos.y-=v; if(keys.has('e')) pos.y+=v;
  pos.x=Math.max(-4.1,Math.min(8.1,pos.x));            // three x = blender x
  pos.z=Math.max(-4.9,Math.min(8.9,pos.z));          // three z = -blender y
  pos.y=Math.max(.35,Math.min(4.3,pos.y));
  camera.position.copy(pos);
}

// ---- 物を見る (回転撮影) ----
let part=null, pf=0, imgs=[];
function spinBy(dx){ if(!part) return; pf=(pf+Math.round(dx)+part.frames*8)%part.frames; showFrame(); }
function showFrame(){ imgs.forEach((im,i)=>im.style.display=(i===pf)?'block':'none'); }
async function goPart(k){
  part=D.parts[k]; pf=0;
  imgs.forEach(i=>i.remove()); imgs=[];
  here.textContent=part.name;
  if(part.info) showInfo(part.info);
  let n=0;
  for(let i=0;i<part.frames;i++){
    const im=new Image(); im.className='spin'; im.src=`part/${part.id}/${String(i).padStart(2,'0')}.jpg`;
    im.style.display='none'; im.onload=()=>{ n++; };
    stage.appendChild(im); imgs.push(im);
  }
  showFrame();
  for(const b of document.querySelectorAll('#parts button')) b.classList.toggle('on',+b.dataset.k===k);
  drawScale();
}
// ---- 実寸の目安 ----
let scaleOn=false;
function drawScale(){
  const el=document.getElementById('scale');
  if(!scaleOn||mode!=='part'||!part||!part.px_per_m){ el.innerHTML=''; el.classList.add('hide'); return; }
  el.classList.remove('hide');
  const k=Math.min(innerWidth,innerHeight)/(D.render?D.render.px:900);   // 絵は contain で出しているので短辺で決まる
  const m=part.px_per_m*k;                                               // 画面上の 1 m
  const h=1.70*m, w=0.46*m, y0=innerHeight-56;
  const man=`M${w*.5},0 c${w*.13},0 ${w*.13},${h*.105} 0,${h*.105} c-${w*.13},0 -${w*.13},-${h*.105} 0,-${h*.105} Z`;
  el.innerHTML=`<svg width="${w*2.6}" height="${h+48}" viewBox="0 0 ${w*2.6} ${h+48}">
    <g transform="translate(${w*0.1},24)" fill="#8d8d96">
      <ellipse cx="${w*.5}" cy="${h*.055}" rx="${w*.115}" ry="${h*.052}"/>
      <path d="M${w*.5-w*.21},${h*.115} h${w*.42} l${w*.05},${h*.33} h-${w*.11} l-${w*.02},${h*.5} h-${w*.1} l-${w*.04},-${h*.33}
               l-${w*.04},${h*.33} h-${w*.1} l-${w*.02},-${h*.5} h-${w*.11} Z"/>
    </g>
    <g transform="translate(${w*1.5},24)" stroke="#8d8d96" stroke-width="1" fill="none">
      <line x1="0" y1="0" x2="0" y2="${m}"/><line x1="-5" y1="0" x2="5" y2="0"/><line x1="-5" y1="${m}" x2="5" y2="${m}"/>
    </g>
    <text x="${w*1.5+10}" y="${24+m*.5}" fill="#8d8d96" font-size="10" dominant-baseline="middle">1 m</text>
    <text x="0" y="${h+42}" fill="#8d8d96" font-size="9.5">身長 1.70 m／被写体の中心の奥行きでの比較</text>
  </svg>`;
  el.style.bottom='56px';
}
addEventListener('resize',drawScale);
function buildPartBar(){
  const bar=$('#parts'); bar.innerHTML='';
  D.parts.forEach((p,k)=>{ const b=document.createElement('button'); b.textContent=p.name; b.dataset.k=k;
    b.dataset.n=String(k+1).padStart(2,'0');
    b.onclick=()=>goPart(k); bar.appendChild(b); });
}

// ---- 説明 ----
function showInfo(o){
  $('#info').classList.remove('hide');
  $('#ititle').textContent=o.title||''; $('#icode').textContent=o.code||''; $('#ilead').textContent=o.lead||'';
  $('#ispec').innerHTML=(o.spec||[]).map(([a,b])=>`<tr><td>${a}</td><td>${b}</td></tr>`).join('');
  $('#irefs').textContent=o.refs||'';
}
$('#infoclose').onclick=()=>$('#info').classList.add('hide');
function showLog(){                                // 主の日誌
  $('#info').classList.remove('hide');
  $('#ititle').textContent=D.log.title; $('#icode').textContent='LOG / DAY 0001 - 1435'; $('#ilead').textContent='';
  $('#ispec').innerHTML=D.log.entries.map(([a,b])=>`<tr><td>${a}</td><td class="lg">${b}</td></tr>`).join('');
  $('#irefs').textContent='運転開始から数えた日。日付は施設の時計に合わせてある。';
}
$('#logbtn').onclick=showLog;
$('#scalebtn').onclick=()=>{ scaleOn=!scaleOn; $('#scalebtn').classList.toggle('on',scaleOn); drawScale(); };

// ---- 図面 ----
function drawMap(){
  const W=184,H=148,x0=-4.6,x1=8.6,y0=-9.4,y1=5.4;
  const px=v=>((v-x0)/(x1-x0))*W, py=v=>H-((v-y0)/(y1-y0))*H;
  let s=`<svg viewBox="0 0 ${W} ${H}">`;
  s+=`<rect x="${px(-4.2)}" y="${py(5)}" width="${px(8.2)-px(-4.2)}" height="${py(-9)-py(5)}" fill="none" stroke="#3a3a42"/>`;
  s+=`<path d="M ${px(-4.03)} ${py(-2.8)} H ${px(-0.55)} V ${py(-4.2)} H ${px(-1.10)} V ${py(-8.25)} H ${px(-3.55)} V ${py(-5.95)} H ${px(-4.03)} Z" fill="#ffffff10" stroke="#4a4a54" stroke-dasharray="2 2"/>`;
  for(const [a,b] of D.links) s+=`<line x1="${px(D.spots[a].x)}" y1="${py(D.spots[a].y)}" x2="${px(D.spots[b].x)}" y2="${py(D.spots[b].y)}" stroke="#33333b"/>`;
  D.spots.forEach((p,i)=>{ s+=`<circle class="dot${(mode==='look'&&i===cur)?' on':''}" data-i="${i}" cx="${px(p.x)}" cy="${py(p.y)}" r="${(mode==='look'&&i===cur)?4:3}"/>`; });
  if(mode==='walk') s+=`<circle class="you" cx="${px(-pos.x)}" cy="${py(pos.z)}" r="4"/>`;
  s+='</svg>';
  const m=$('#map'); m.innerHTML=s;
  m.querySelectorAll('.dot').forEach(d=>d.onclick=()=>{
    const i=+d.dataset.i;
    if(mode==='walk'){ walkPlaced=true; pos.copy(toWalk(D.spots[i],1.6)); aimHall(); }
    else { if(mode!=='look') setMode('look'); goSpot(i); }
  });
}

// ---- 切り替え ----
let mode='look';
const HINT={
  walk:'移動: W A S D ・矢印キー ／ 視線: ドラッグ ／ 上下: Q E ／ 速足: Shift<br>図面の点を押すとその地点へ飛びます',
  look:'見回す: ドラッグ ／ 寄る: ホイール・二本指<br>移動: 床の丸印を押す、または図面の点',
  part:'回す: 横にドラッグ ／ 一覧は下の帯から'};
async function setMode(m){
  if(m===mode&&m!=='look') return;
  mode=m; hint.innerHTML=HINT[m]; document.body.dataset.mode=m;
  renderer.domElement.style.display=(m==='part')?'none':'block';   // three が画布に display を直書きするので打ち消す
  for(const b of document.querySelectorAll('#modes button')) b.classList.toggle('on',b.dataset.mode===m);
  $('#parts').classList.toggle('hide',m!=='part');
  imgs.forEach(i=>i.style.display='none');
  hsEls.forEach(e=>e.style.display='none');
  if(m==='walk'){
    load.style.display='flex'; load.style.opacity=1; msg.textContent='真空引き';
    scene=await buildWalk();
    if(!walkPlaced){ walkPlaced=true; pos.copy(toWalk(D.spots[cur]||D.spots[0],1.6)); aimHall(); }
    here.textContent='歩く';
    load.style.opacity=0; setTimeout(()=>load.style.display='none',400);
  }else if(m==='look'){
    scene=panoScene; camera.position.set(0,0,0); await goSpot(cur,true);
  }else{
    scene=new THREE.Scene(); scene.background=new THREE.Color(0x0b0b0c);
    if(!part) await goPart(0); else { imgs.forEach((im,i)=>im.style.display=(i===pf)?'block':'none'); here.textContent=part.name; }
  }
  buildHotspots(); drawMap(); drawScale();
}
for(const b of document.querySelectorAll('#modes button')) b.onclick=()=>setMode(b.dataset.mode);

// ---- 毎コマ ----
const v3=new THREE.Vector3(); const clock=new THREE.Clock();
let mapTick=0;
function frame(){
  requestAnimationFrame(frame);
  const dt=Math.min(clock.getDelta(),.1);
  camera.fov+=(fov-camera.fov)*.2; camera.updateProjectionMatrix();
  camera.rotation.set(0,0,0); camera.rotateY(yaw); camera.rotateX(pitch);
  if(mode==='walk'&&walkPlaced){ walkStep(dt); if((mapTick=(mapTick+1)%20)===0) drawMap(); }
  if(mode==='look'){
    camera.position.set(0,0,0);
    for(const el of hsEls){
      v3.copy(el.dir3).project(camera);
      const vis=v3.z<1&&Math.abs(v3.x)<1.1&&Math.abs(v3.y)<1.1;
      el.style.display=vis?'block':'none';
      if(vis){ el.style.left=((v3.x*.5+.5)*innerWidth)+'px'; el.style.top=((-v3.y*.5+.5)*innerHeight)+'px'; }
    }
  }
  if(mode!=='part') renderer.render(scene,camera);
}


// ---- 運転状態。止まらない施設なので、来るたび進んでいる ----
const T0=Date.UTC(2023,0,23);                       // 稼働開始
const st=$('#state');
function two(n){return String(n).padStart(2,'0');}
function tick(){
  const now=Date.now(), d=Math.floor((now-T0)/86400000);
  const h=Math.floor((now-T0)/3600000)%36, m=Math.floor(now/60000)%60, s=Math.floor(now/1000)%60;
  const u=[0,1,2].map(i=>['稼働','充電','待機'][Math.floor(now/1000/420+i*1.7)%3]);
  const egg=74-((d%74));
  st.innerHTML=`運転 <b>${d.toLocaleString()}</b> 日<br>`+
    `SPC-1000 成長中 <b>${two(h)}:${two(m)}:${two(s)}</b><br>`+
    `EI-1 37.5 ℃ 残り <b>${egg}</b> 日<br>`+
    `AUTOMATON 01 ${u[0]} / 02 ${u[1]} / 03 ${u[2]}`;
}
tick(); setInterval(tick,1000);

// ---- 始める ----
buildPartBar();
const BOOT=[['VC-1 CARTRIDGE','600 kWh / 20.7 h'],['BUS','18.0 kW  CONV 0.62'],
 ['SPC-1000 CHAMBER','8.0E-6 Pa'],['CR-1','ISO 14644-1 CLASS 5  +15 Pa'],
 ['FFU 18','25,328 m3/h  568 ACH'],['EI-1','37.5 C  32 %RH  DAY 45'],
 ['AD-3','01 02 CHARGED  03 EMPTY'],['AUTOMATON 01-03','ONLINE'],['KEEPER MELLOW','PRESENT']];
const boot=document.getElementById('boot');
for(let i=0;i<BOOT.length;i++){
  const [a,b]=BOOT[i];
  boot.innerHTML+=(i?'\n':'')+a.padEnd(22,'.')+' <span class="k">'+b+'</span>';
  fill.style.width=(8+i*5)+'%';
  await new Promise(r=>setTimeout(r,105));
}
msg.textContent='真空引き';
await pano(0); fill.style.width='70%';
await setMode('look');
fill.style.width='100%';
load.style.opacity=0; setTimeout(()=>load.style.display='none',420);
frame();
