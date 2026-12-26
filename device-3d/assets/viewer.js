'use strict';
try { start(D3, JSON.parse(document.getElementById('data').textContent)); }
catch (err) {
  document.getElementById('error').textContent = 'مدل اجرا نشد. پشتیبانی WebGL 2 و شتاب گرافیکی مرورگر را بررسی کنید. ' + err.message;
  console.error(err);
}
function start(T, data) {
  const $ = id => document.getElementById(id);
  const txt = (id,s) => { $(id).textContent = s; };
  const v = (a=[0,0,0]) => new T.Vector3(...a), rad = Math.PI/180;
  const fa = x => x.toLocaleString('fa-IR',{maximumFractionDigits:2});
  const cv = $('model'), stage=$('stage'), calloutsEl=$('callouts');
  const renderer = new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1,2));
  renderer.localClippingEnabled = true;
  // ACES Filmic tone mapping (4) + PCF soft shadows (1) for PBR photorealism.
  renderer.toneMapping = 4;
  renderer.toneMappingExposure = 1.12;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = 1;

  // True Physically-Based Rendering (MeshPhysicalMaterial) built directly on Three.js r187's internal Material & GPU PMREM shader.
  const BaseMat = Object.getPrototypeOf(T.MeshPhongMaterial);
  const protoEuler = new T.MeshPhongMaterial().envMapRotation;
  class PhysicalMat extends BaseMat {
    constructor(opts) {
      super();
      this.isMeshStandardMaterial = true;
      this.isMeshPhysicalMaterial = true;
      this.type = 'MeshPhysicalMaterial';
      this.defines = { STANDARD: '', PHYSICAL: '' };
      this.color = new T.Color(0xffffff);
      this.roughness = 0.45;
      this.metalness = 0.15;
      this.map = null;
      this.lightMap = null; this.lightMapIntensity = 1;
      this.aoMap = null; this.aoMapIntensity = 1;
      this.emissive = new T.Color(0x000000); this.emissiveIntensity = 1; this.emissiveMap = null;
      this.bumpMap = null; this.bumpScale = 1;
      this.normalMap = null; this.normalMapType = 0; this.normalScale = new T.Vector2(1, 1);
      this.displacementMap = null; this.displacementScale = 1; this.displacementBias = 0;
      this.roughnessMap = null; this.metalnessMap = null; this.alphaMap = null;
      this.envMap = null; this.envMapRotation = protoEuler.clone(); this.envMapIntensity = 1.15;
      this.wireframe = false; this.wireframeLinewidth = 1; this.wireframeLinecap = 'round'; this.wireframeLinejoin = 'round';
      this.flatShading = false; this.fog = true;
      this.ior = 1.5; this.reflectivity = 0.5; this.refractionRatio = 0.98;
      this.clearcoat = 0; this.clearcoatRoughness = 0.12; this.clearcoatMap = null; this.clearcoatRoughnessMap = null;
      this.clearcoatNormalMap = null; this.clearcoatNormalScale = new T.Vector2(1, 1);
      this.sheen = 0; this.sheenRoughness = 1; this.sheenColor = new T.Color(0x000000);
      this.sheenColorMap = null; this.sheenRoughnessMap = null;
      this.transmission = 0; this.transmissionMap = null; this.thickness = 0; this.thicknessMap = null;
      this.attenuationDistance = Infinity; this.attenuationColor = new T.Color(0xffffff);
      this.iridescence = 0; this.iridescenceIOR = 1.3; this.iridescenceThicknessMinimum = 100; this.iridescenceThicknessMaximum = 400;
      this.iridescenceMap = null; this.iridescenceThicknessMap = null;
      this.anisotropy = 0; this.anisotropyRotation = 0; this.anisotropyMap = null;
      this.specularIntensity = 1.0; this.specularColor = new T.Color(0xffffff);
      this.specularIntensityMap = null; this.specularColorMap = null;
      this.diffuseRoughness = 0; this.diffuseRoughnessMap = null;
      this.dispersion = 0; this.retroreflectivity = 0;
      if (opts) this.setValues(opts);
    }
  }

  const scene = new T.Scene(), camera = new T.PerspectiveCamera(31,1,0.01,1e5);
  const controls = new T.OrbitControls(camera,cv);
  controls.screenSpacePanning = true;
  controls.zoomSpeed = 1.2;

  // High-contrast 256x256 HDRI-style softbox reflection cube (auto-prefiltered by Three.js GPU PMREM for PBR metals & glass).
  const studio = new T.CubeTexture(Array.from({length:6},(_,i)=>{
    const face=document.createElement('canvas'); face.width=face.height=256;
    const ctx=face.getContext('2d');
    if(i===2){
      const g=ctx.createRadialGradient(128,128,10,128,128,175);
      g.addColorStop(0,'#ffffff'); g.addColorStop(.32,'#f6faff'); g.addColorStop(.72,'#bdd0e5'); g.addColorStop(1,'#84a0be');
      ctx.fillStyle=g; ctx.fillRect(0,0,256,256);
      ctx.fillStyle='#ffffff'; ctx.fillRect(24,34,208,40); ctx.fillRect(24,182,208,40);
      ctx.fillStyle='rgba(255,250,238,0.95)'; ctx.fillRect(88,92,80,72);
    }else if(i===3){
      const g=ctx.createRadialGradient(128,128,10,128,128,170);
      g.addColorStop(0,'#56514b'); g.addColorStop(.65,'#313842'); g.addColorStop(1,'#1e252f');
      ctx.fillStyle=g; ctx.fillRect(0,0,256,256);
    }else{
      const g=ctx.createLinearGradient(0,0,0,256);
      for(const [p,c] of [[0,'#98b8da'],[.18,'#d4e6f8'],[.38,'#fffcf5'],[.49,'#aeb5bf'],[.52,'#3c4552'],[.74,'#283240'],[1,'#19212c']]) g.addColorStop(p,c);
      ctx.fillStyle=g; ctx.fillRect(0,0,256,256);
      ctx.fillStyle='#ffffff'; ctx.fillRect(18,26,90,30); ctx.fillRect(142,42,92,24);
      ctx.fillStyle='rgba(210,236,255,0.55)'; ctx.fillRect(16,90,224,12);
    }
    return face;
  }));
  studio.colorSpace = 'srgb';
  studio.needsUpdate = true;
  scene.environment = studio;
  scene.environmentIntensity = 1.05;

  // 4-point PBR studio/industrial lighting rig.
  const hemiLight = new T.HemisphereLight(0xf6f9ff, 0x6f685f, 0.72);
  scene.add(hemiLight);
  const keyLight = new T.DirectionalLight(0xfff3dd, 2.35);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.bias = -0.00032;
  keyLight.shadow.radius = 2.8;
  scene.add(keyLight); scene.add(keyLight.target);
  const fillLight = new T.DirectionalLight(0xb8d8ff, 0.85);
  fillLight.position.set(-4.5, 3.2, -3.5); scene.add(fillLight);
  const rimLight = new T.DirectionalLight(0xf2f8ff, 0.72);
  rimLight.position.set(-2.5, 4.5, 5.5); scene.add(rimLight);
  const bounceLight = new T.DirectionalLight(0xd9cdb8, 0.30);
  bounceLight.position.set(1.5, -5.0, 2.0); scene.add(bounceLight);

  // Tri-channel PBR procedural texture factory (Albedo Map + Bump Map + Roughness Map).
  const BaseTex = Object.getPrototypeOf(T.CubeTexture);
  const texCache = new Map();
  function rng(seed) {
    let s = seed | 0;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }
  function makeCanvasTex(kind, sx, sy) {
    const k = `${kind}|${sx}|${sy}`;
    if (texCache.has(k)) return texCache.get(k);
    const sz = 256;
    const ac = document.createElement('canvas'), bc = document.createElement('canvas'), rc = document.createElement('canvas');
    ac.width = ac.height = bc.width = bc.height = rc.width = rc.height = sz;
    const ax = ac.getContext('2d'), bx = bc.getContext('2d'), rx = rc.getContext('2d');
    const rand = rng(kind.split('').reduce((h,c)=>h*31+c.charCodeAt(0), 13));
    ax.fillStyle = '#f2f2f2'; ax.fillRect(0,0,sz,sz);
    bx.fillStyle = '#808080'; bx.fillRect(0,0,sz,sz);
    // RoughnessMap: white=full material roughness, darker=glossier micro-variation
    rx.fillStyle = '#dcdcdc'; rx.fillRect(0,0,sz,sz);
    let bumpAmt = 0.6;
    if (kind === 'concrete' || kind === 'asphalt') {
      const base = kind === 'asphalt' ? 208 : 240, grain = kind === 'asphalt' ? 60 : 24;
      rx.fillStyle = '#efefef'; rx.fillRect(0,0,sz,sz);
      for (let i = 0; i < 3800; i++) {
        const x = rand()*sz, y = rand()*sz, w = 1 + rand()*2.5;
        const v0 = Math.max(110, Math.min(255, base + (rand()-.5)*grain))|0;
        ax.fillStyle = `rgb(${v0},${v0},${v0})`; ax.fillRect(x,y,w,w);
        const bv = Math.max(36, Math.min(224, 128 + (rand()-.5)*grain*2.3))|0;
        bx.fillStyle = `rgb(${bv},${bv},${bv})`; bx.fillRect(x,y,w,w);
        if (i % 4 === 0) { const rv = Math.max(175, Math.min(255, 224 + (rand()-.5)*56))|0; rx.fillStyle=`rgb(${rv},${rv},${rv})`; rx.fillRect(x,y,w,w); }
      }
      if (kind === 'concrete') {
        ax.strokeStyle = 'rgba(130,126,120,0.48)'; ax.lineWidth = 2;
        bx.strokeStyle = '#323232'; bx.lineWidth = 3;
        rx.strokeStyle = '#ffffff'; rx.lineWidth = 3;
        for (const p of [0, 128]) {
          for (const ctx of [ax, bx, rx]) { ctx.beginPath(); ctx.moveTo(p,0); ctx.lineTo(p,sz); ctx.moveTo(0,p); ctx.lineTo(sz,p); ctx.stroke(); }
        }
      }
      bumpAmt = kind === 'asphalt' ? 1.15 : 0.78;
    } else if (kind === 'tile' || kind === 'raised') {
      const n = 4, step = sz / n;
      rx.fillStyle = kind === 'raised' ? '#c8c8c8' : '#b4b4b4'; rx.fillRect(0,0,sz,sz);
      for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
        const tone = (kind === 'raised' ? 236 : 244) + ((rand()-.5)*14)|0;
        ax.fillStyle = `rgb(${tone},${tone},${tone})`; ax.fillRect(c*step+1, r*step+1, step-2, step-2);
        const bt = 136 + ((rand()-.5)*12)|0;
        bx.fillStyle = `rgb(${bt},${bt},${bt})`; bx.fillRect(c*step+2, r*step+2, step-4, step-4);
      }
      for (let i = 0; i < 1200; i++) {
        const x=rand()*sz, y=rand()*sz, v0=228+(rand()*22)|0;
        ax.fillStyle=`rgba(${v0},${v0},${v0},0.35)`; ax.fillRect(x,y,2,2);
      }
      ax.strokeStyle = kind === 'raised' ? 'rgba(92,102,114,0.62)' : 'rgba(148,140,128,0.46)';
      ax.lineWidth = kind === 'raised' ? 2.5 : 2;
      bx.strokeStyle = '#222222'; bx.lineWidth = 3;
      rx.strokeStyle = '#ffffff'; rx.lineWidth = 3;
      for (let i = 0; i <= n; i++) {
        const p = i * step;
        for (const ctx of [ax, bx, rx]) { ctx.beginPath(); ctx.moveTo(p,0); ctx.lineTo(p,sz); ctx.moveTo(0,p); ctx.lineTo(sz,p); ctx.stroke(); }
      }
      bumpAmt = 0.72;
    } else if (kind === 'plaster') {
      rx.fillStyle = '#f0f0f0'; rx.fillRect(0,0,sz,sz);
      for (let i = 0; i < 2800; i++) {
        const x=rand()*sz, y=rand()*sz, r0=1+rand()*3;
        const v0=238+((rand()-.5)*18)|0, b0=128+((rand()-.5)*46)|0;
        ax.fillStyle=`rgb(${v0},${v0},${v0})`; ax.fillRect(x,y,r0,r0);
        bx.fillStyle=`rgb(${b0},${b0},${b0})`; bx.fillRect(x,y,r0,r0);
      }
      bumpAmt = 0.48;
    } else if (kind === 'metal' || kind === 'steel') {
      const sharp = kind === 'steel';
      rx.fillStyle = sharp ? '#b2b2b2' : '#cecece'; rx.fillRect(0,0,sz,sz);
      for (let y = 0; y < sz; y++) {
        const d = (rand()-.5) * (sharp ? 28 : 20);
        const v0 = Math.max(195, Math.min(255, 240 + d))|0;
        const b0 = Math.max(60, Math.min(200, 128 + d * 2.2))|0;
        const rv = Math.max(85, Math.min(240, (sharp ? 175 : 205) - d * 2.2))|0;
        ax.fillStyle = `rgb(${v0},${v0},${v0})`; ax.fillRect(0,y,sz,1);
        bx.fillStyle = `rgb(${b0},${b0},${b0})`; bx.fillRect(0,y,sz,1);
        rx.fillStyle = `rgb(${rv},${rv},${rv})`; rx.fillRect(0,y,sz,1);
      }
      if (sharp) {
        for (let i = 0; i < 160; i++) {
          const x=rand()*sz, y=rand()*sz, l=22+rand()*70;
          ax.fillStyle='rgba(255,255,255,0.22)'; ax.fillRect(x,y,l,1);
          rx.fillStyle='rgba(120,120,120,0.45)'; rx.fillRect(x,y,l,1);
        }
      }
      bumpAmt = sharp ? 0.34 : 0.40;
    } else if (kind === 'painted') {
      rx.fillStyle = '#c8c8c8'; rx.fillRect(0,0,sz,sz);
      for (let i = 0; i < 3200; i++) {
        const x=rand()*sz, y=rand()*sz, r0=1.2+rand()*2.6;
        const v0=242+((rand()-.5)*12)|0, b0=128+((rand()-.5)*34)|0, rv=202+((rand()-.5)*46)|0;
        ax.fillStyle=`rgb(${v0},${v0},${v0})`; ax.fillRect(x,y,r0,r0);
        bx.fillStyle=`rgb(${b0},${b0},${b0})`; bx.fillRect(x,y,r0,r0);
        rx.fillStyle=`rgb(${rv},${rv},${rv})`; rx.fillRect(x,y,r0,r0);
      }
      bumpAmt = 0.36;
    } else if (kind === 'insulation') {
      rx.fillStyle = '#bcbcbc'; rx.fillRect(0,0,sz,sz);
      for (let y = 0; y < sz; y++) {
        const v0 = 240 + ((rand()-.5)*14)|0;
        ax.fillStyle = `rgb(${v0},${v0},${v0})`; ax.fillRect(0,y,sz,1);
      }
      for (const y of [0, 64, 128, 192]) {
        ax.fillStyle = 'rgba(120,128,138,0.45)'; ax.fillRect(0,y,sz,3);
        ax.fillStyle = 'rgba(255,255,255,0.55)'; ax.fillRect(0,y+3,sz,2);
        bx.fillStyle = '#2a2a2a'; bx.fillRect(0,y,sz,3);
        bx.fillStyle = '#e0e0e0'; bx.fillRect(0,y+3,sz,2);
        rx.fillStyle = '#ffffff'; rx.fillRect(0,y,sz,3);
        for (let rpx = 16; rpx < sz; rpx += 32) {
          ax.fillStyle = '#9aa4ae'; ax.beginPath(); ax.arc(rpx, y+8, 2.2, 0, Math.PI*2); ax.fill();
          bx.fillStyle = '#f0f0f0'; bx.beginPath(); ax.arc(rpx, y+8, 2.4, 0, Math.PI*2); bx.fill();
        }
      }
      for (const x of [0, 128]) {
        ax.fillStyle = 'rgba(130,138,146,0.35)'; ax.fillRect(x,0,2,sz);
        bx.fillStyle = '#484848'; bx.fillRect(x,0,2,sz);
      }
      bumpAmt = 0.65;
    } else if (kind === 'rack' || kind === 'grating') {
      const isG = kind === 'grating';
      ax.fillStyle = isG ? '#d6dce2' : '#e2e6ea'; ax.fillRect(0,0,sz,sz);
      bx.fillStyle = '#d8d8d8'; bx.fillRect(0,0,sz,sz);
      rx.fillStyle = '#c4c4c4'; rx.fillRect(0,0,sz,sz);
      ax.fillStyle = isG ? '#363f48' : '#58606a';
      bx.fillStyle = '#181818'; rx.fillStyle = '#ffffff';
      if (isG) {
        for (let y = 3; y < sz; y += 14) for (let x = 3; x < sz; x += 28) {
          ax.fillRect(x,y,22,9); bx.fillRect(x,y,22,9); rx.fillRect(x,y,22,9);
        }
      } else {
        for (let y = 2; y < sz; y += 8) for (let x = 2 + (y%16?4:0); x < sz; x += 8) {
          ax.fillRect(x,y,4,4); bx.fillRect(x,y,4,4); rx.fillRect(x,y,4,4);
        }
      }
      bumpAmt = 1.05;
    } else if (kind === 'ceramic') {
      rx.fillStyle = '#e8e8e8'; rx.fillRect(0,0,sz,sz);
      for (let i = 0; i < 1800; i++) {
        const x=rand()*sz, y=rand()*sz, r0=2.5+rand()*4.5;
        const v0 = 190 + (rand()*64)|0;
        const gA = ax.createRadialGradient(x-r0*.3,y-r0*.3,0.4,x,y,r0);
        gA.addColorStop(0,`rgb(${Math.min(255,v0+18)},${Math.min(255,v0+14)},${Math.min(255,v0+8)})`);
        gA.addColorStop(1,`rgb(${Math.max(100,v0-42)},${Math.max(100,v0-45)},${Math.max(100,v0-48)})`);
        ax.fillStyle=gA; ax.beginPath(); ax.arc(x,y,r0,0,Math.PI*2); ax.fill();
        const gB = bx.createRadialGradient(x,y,0.4,x,y,r0);
        gB.addColorStop(0,'#f2f2f2'); gB.addColorStop(1,'#383838');
        bx.fillStyle=gB; bx.beginPath(); bx.arc(x,y,r0,0,Math.PI*2); bx.fill();
      }
      bumpAmt = 1.45;
    } else if (kind === 'foliage') {
      rx.fillStyle = '#f2f2f2'; rx.fillRect(0,0,sz,sz);
      for (let i = 0; i < 2400; i++) {
        const x=rand()*sz, y=rand()*sz, r0=2+rand()*6;
        const v0 = 145 + (rand()*110)|0, b0 = 50 + (rand()*195)|0;
        ax.fillStyle=`rgb(${v0},${Math.min(255,v0+18)},${Math.max(0,v0-22)})`;
        ax.beginPath(); ax.arc(x,y,r0,0,Math.PI*2); ax.fill();
        bx.fillStyle=`rgb(${b0},${b0},${b0})`;
        bx.beginPath(); bx.arc(x,y,r0,0,Math.PI*2); bx.fill();
      }
      bumpAmt = 1.6;
    } else if (kind === 'wood') {
      rx.fillStyle = '#d6d6d6'; rx.fillRect(0,0,sz,sz);
      for (let y = 0; y < sz; y++) {
        const wv = Math.sin(y * 0.22) * 10 + (rand()-.5)*14;
        const v0 = Math.max(185, Math.min(255, 232 + wv))|0;
        const b0 = Math.max(70, Math.min(190, 128 + wv*2.2))|0;
        ax.fillStyle = `rgb(${v0},${v0},${v0})`; ax.fillRect(0,y,sz,1);
        bx.fillStyle = `rgb(${b0},${b0},${b0})`; bx.fillRect(0,y,sz,1);
      }
      bumpAmt = 0.45;
    }
    const map = new BaseTex(ac), bump = new BaseTex(bc), roughMap = new BaseTex(rc);
    for (const t of [map, bump, roughMap]) {
      t.wrapS = t.wrapT = 1000;
      t.repeat.set(sx, sy);
      t.anisotropy = 4;
      t.needsUpdate = true;
    }
    map.colorSpace = 'srgb';
    const entry = {map, bump, roughMap, bumpAmt};
    texCache.set(k, entry);
    return entry;
  }

  // Soft studio ground floor disc receiving realistic contact shadows.
  function makeFloorDisc() {
    const c = document.createElement('canvas'); c.width = c.height = 512;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(256,256,20,256,256,252);
    g.addColorStop(0,'rgba(255,255,255,0.92)');
    g.addColorStop(.52,'rgba(255,255,255,0.62)');
    g.addColorStop(.82,'rgba(255,255,255,0.18)');
    g.addColorStop(1,'rgba(255,255,255,0)');
    ctx.fillStyle=g; ctx.fillRect(0,0,512,512);
    ctx.strokeStyle='rgba(255,255,255,0.16)'; ctx.lineWidth=1.5;
    for (const r of [90, 155, 215]) { ctx.beginPath(); ctx.arc(256,256,r,0,Math.PI*2); ctx.stroke(); }
    const tex = new BaseTex(c); tex.colorSpace='srgb'; tex.needsUpdate=true;
    const mat = new PhysicalMat({
      color:0x1b293b, map:tex, transparent:true, opacity:0.58, depthWrite:false,
      roughness:0.86, metalness:0.05, envMapIntensity:0.5
    });
    const mesh = new T.Mesh(new T.CylinderGeometry(1,1,0.001,64), mat);
    mesh.receiveShadow = true; mesh.castShadow = false;
    return {mesh, mat};
  }
  const floorDisc = makeFloorDisc();
  scene.add(floorDisc.mesh);

  // 3D Measurement Ruler overlay group (two glowing point markers + connecting cylinder).
  const measureGroup = new T.Group();
  scene.add(measureGroup);
  const measureMatA = new PhysicalMat({color:0x76e3cd, emissive:0x2aa890, emissiveIntensity:0.65, roughness:0.25, metalness:0.2, depthTest:false});
  const measureMatLine = new PhysicalMat({color:0xffe26a, emissive:0xc99c24, emissiveIntensity:0.55, roughness:0.3, metalness:0.2, depthTest:false});
  const mDotA = new T.Mesh(new T.SphereGeometry(1,16,12), measureMatA);
  const mDotB = new T.Mesh(new T.SphereGeometry(1,16,12), measureMatA);
  const mRod  = new T.Mesh(new T.CylinderGeometry(1,1,1,12), measureMatLine);
  mDotA.renderOrder = mDotB.renderOrder = mRod.renderOrder = 999;
  mDotA.visible = mDotB.visible = mRod.visible = false;
  measureGroup.add(mDotA, mDotB, mRod);

  const plane1=new T.Plane(), plane2=new T.Plane();
  let activePlanes=[], clipInter=false;
  const matPool = new Map(), geomPool = new Map();
  const materials = [], meshes = [], layers = [], motions = new Map();
  const basis={documented:'مستند',analogous:'بر اساس مدل مشابه',inferred:'استنباطی',concept:'طرح مفهومی'};
  const THEME_ORDER = ['dark', 'light', 'studio'];
  const THEME_LABELS = {dark:'محیط تیره', light:'نور روز', studio:'آتلیه گرم'};
  let themeName = THEME_ORDER.includes(data.theme) ? data.theme : 'dark';
  let mode, solo=null, selected=null, flipCut=false, showLabels=false, spinning=false, animExplode=false, animDir=1, lastTick=0;
  let showRef=false, refOverlayOn=false, shadowsOn=true, measureMode=false, measurePts=[];
  let frame=0, animId=0, camAnim=null;
  const refList = (data.refImages ?? []).map(r=>({name:r.name,src:r.src,opacity:r.opacity??45}));
  const hasShell=data.parts.some(p=>p.shell), hasShift=data.parts.some(p=>p.shift?.some(x=>x));
  const initialMode = data.mode ?? (hasShell?'glass':'solid');
  const home = data.view ?? [1,.65,1.45];
  const dirs = [
    {name:'نمای اصلی',from:home},
    ...(data.views || []),
    {name:'ایزومتریک جلو-راست',from:[1,.72,1]},
    {name:'ایزومتریک جلو-چپ',from:[-1,.72,1]},
    {name:'ایزومتریک پشت-راست',from:[1,.72,-1]},
    {name:'ایزومتریک پشت-چپ',from:[-1,.72,-1]},
    {name:'دید ناظر (سطح چشم)',from:[1.25,.14,1.4]},
    {name:'روبه‌رو',from:[0,0,1]},
    {name:'پشت',from:[0,0,-1]},
    {name:'راست',from:[1,0,0]},
    {name:'چپ',from:[-1,0,0]},
    {name:'بالا (پلان)',from:[0,1,.00001]},
    {name:'پایین',from:[0,-1,.00001]}
  ];
  const buttons=Array.from(document.querySelectorAll('[data-mode]'));
  const modeName=Object.fromEntries(buttons.map(b=>[b.dataset.mode,b.textContent]));
  txt('title',data.title); txt('sub',data.subtitle ?? 'نمایش تعاملی سه‌بعدی'); txt('notice',data.note);
  if (data.specs?.length) {
    $('specsWrap').hidden=false;
    for (const sp of data.specs) {
      const tr=document.createElement('tr'), td1=document.createElement('td'), td2=document.createElement('td');
      td1.textContent=sp.label; td2.textContent=sp.value; td2.dir='auto'; tr.append(td1,td2); $('specsTbl').append(tr);
    }
  }
  for (const s of data.sources ?? []) {
    const li=document.createElement('li'); li.textContent=s; li.dir='auto'; $('refs').append(li);
  }
  if (!data.sources?.length) $('refs').replaceWith(document.createTextNode('منبع اندازه‌گیری یا کاتالوگ ثبت نشده است.'));
  $('about').onclick=()=>$('sources').showModal(); $('close').onclick=()=>$('sources').close();
  $('export3d').onclick=()=>$('exportDlg').showModal(); $('closeExp').onclick=()=>$('exportDlg').close();
  dirs.forEach(({name},i)=>$('view').add(new Option(name,String(i))));

  function applyTheme() {
    stage.classList.toggle('light', themeName==='light');
    stage.classList.toggle('studio', themeName==='studio');
    $('themeBtn').textContent = THEME_LABELS[themeName];
    $('themeBtn').setAttribute('aria-pressed', String(themeName!=='dark'));
    if (themeName === 'light') {
      renderer.toneMappingExposure = 1.18;
      scene.environmentIntensity = 1.15;
      hemiLight.color.setHex(0xffffff); hemiLight.groundColor.setHex(0x8e877e); hemiLight.intensity = 0.85;
      keyLight.color.setHex(0xfff5e4); keyLight.intensity = 2.45;
      fillLight.color.setHex(0xc8e0ff); fillLight.intensity = 0.90;
      floorDisc.mat.color.setHex(0xd6dde5); floorDisc.mat.opacity = 0.62;
    } else if (themeName === 'studio') {
      renderer.toneMappingExposure = 1.14;
      scene.environmentIntensity = 1.12;
      hemiLight.color.setHex(0xfff5e6); hemiLight.groundColor.setHex(0x4f463d); hemiLight.intensity = 0.70;
      keyLight.color.setHex(0xffe8c6); keyLight.intensity = 2.50;
      fillLight.color.setHex(0x9bc4f0); fillLight.intensity = 0.78;
      floorDisc.mat.color.setHex(0x282d34); floorDisc.mat.opacity = 0.70;
    } else {
      renderer.toneMappingExposure = 1.12;
      scene.environmentIntensity = 1.05;
      hemiLight.color.setHex(0xf4f8ff); hemiLight.groundColor.setHex(0x5c6b7c); hemiLight.intensity = 0.72;
      keyLight.color.setHex(0xfff3dd); keyLight.intensity = 2.35;
      fillLight.color.setHex(0xb4d5ff); fillLight.intensity = 0.85;
      floorDisc.mat.color.setHex(0x162436); floorDisc.mat.opacity = 0.68;
    }
  }
  function refreshRefUI() {
    $('refSelect').replaceChildren();
    refList.forEach((r,i)=>$('refSelect').add(new Option(r.name,String(i))));
    const cur=refList[+$('refSelect').value]||refList[0]||null;
    $('refPanel').hidden=!showRef;
    $('refBtn').setAttribute('aria-pressed',String(showRef));
    $('refModeBtn').setAttribute('aria-pressed',String(refOverlayOn));
    $('refEmpty').hidden=!!cur;
    $('refOpRow').hidden=!(cur && refOverlayOn);
    $('refPip').hidden=!(cur && !refOverlayOn);
    $('refOverlay').hidden=!(showRef && cur && refOverlayOn);
    if(cur) {
      $('refPip').src=cur.src; $('refOverImg').src=cur.src;
      $('refOverImg').style.opacity=String(+$('refOp').value/100);
    }
    txt('refOpOut',fa(+$('refOp').value)+'٪');
  }
  $('refBtn').onclick=()=>{showRef=!showRef; refreshRefUI();};
  $('refModeBtn').onclick=()=>{refOverlayOn=!refOverlayOn; refreshRefUI();};
  $('refOp').oninput=refreshRefUI;
  $('refSelect').onchange=()=>{
    const cur=refList[+$('refSelect').value];
    if(cur && cur.opacity!==undefined) $('refOp').value=cur.opacity;
    refreshRefUI();
  };
  $('refLoadBtn').onclick=()=>$('refFile').click();
  $('refFile').onchange=e=>{
    const f=e.target.files?.[0]; if(!f) return;
    refList.push({name:f.name,src:URL.createObjectURL(f),opacity:45});
    refreshRefUI(); $('refSelect').value=String(refList.length-1); refreshRefUI();
    e.target.value='';
  };
  $('themeBtn').onclick=()=>{
    themeName = THEME_ORDER[(THEME_ORDER.indexOf(themeName)+1)%THEME_ORDER.length];
    applyTheme(); render();
  };
  $('shadowBtn').onclick=()=>{
    shadowsOn=!shadowsOn; renderer.shadowMap.enabled=shadowsOn; keyLight.castShadow=shadowsOn;
    $('shadowBtn').setAttribute('aria-pressed',String(shadowsOn));
    update();
    for(const m of materials) m.mat.needsUpdate=true;
    render();
  };

  function clearMeasure() {
    measurePts=[]; mDotA.visible=mDotB.visible=mRod.visible=false;
    $('measureTag').hidden=!measureMode;
    txt('measureOut', 'خط‌کش فعال: دو نقطه روی مدل کلیک کنید');
    render();
  }
  function updateMeasureVisual() {
    const rDot = Math.max(0.25, refRadius * 0.011);
    const rRod = rDot * 0.36;
    if (measurePts.length >= 1) {
      mDotA.position.copy(measurePts[0]); mDotA.scale.setScalar(rDot); mDotA.visible = true;
    } else mDotA.visible = false;
    if (measurePts.length >= 2) {
      const a = measurePts[0], b = measurePts[1], diff = b.clone().sub(a), dist = diff.length();
      mDotB.position.copy(b); mDotB.scale.setScalar(rDot); mDotB.visible = true;
      mRod.position.copy(a).addScaledVector(diff, 0.5);
      mRod.scale.set(rRod, Math.max(dist, 1e-4), rRod);
      mRod.quaternion.setFromUnitVectors(new T.Vector3(0,1,0), diff.clone().normalize());
      mRod.visible = true;
      const out = $('measureOut'); out.replaceChildren();
      out.append('فاصله: ');
      const c1 = document.createElement('code');
      c1.textContent = `${dist.toFixed(1)} mm  (ΔX:${Math.abs(diff.x).toFixed(1)} · ΔY:${Math.abs(diff.y).toFixed(1)} · ΔZ:${Math.abs(diff.z).toFixed(1)})`;
      out.append(c1);
    } else {
      mDotB.visible = mRod.visible = false;
      if (measurePts.length === 1) txt('measureOut', 'نقطه اول ثبت شد — نقطه دوم را روی مدل کلیک کنید');
    }
    $('measureTag').hidden = !measureMode && !measurePts.length;
    render();
  }
  $('measureBtn').onclick=()=>{
    measureMode=!measureMode;
    $('measureBtn').setAttribute('aria-pressed',String(measureMode));
    cv.style.cursor = measureMode ? 'crosshair' : '';
    if (measureMode && !measurePts.length) clearMeasure();
    else if (!measureMode && !measurePts.length) $('measureTag').hidden = true;
  };
  $('measureClear').onclick=clearMeasure;

  function geometry(o) {
    const {at,rot,scale,tag,color,alpha,rough,metal,tex,texScale,...shape}=o;
    const key=JSON.stringify(shape);
    if(geomPool.has(key)) return geomPool.get(key);
    let g;
    const r=o.r, h=o.h, arc=(o.arc??360)*rad;
    switch(o.type) {
      case 'box': g=o.radius ? new T.RoundedBoxGeometry(...o.size,2,o.radius) : new T.BoxGeometry(...o.size); break;
      case 'cylinder': g=new T.CylinderGeometry(o.top??r,r,h,64).rotateX(Math.PI/2); break;
      case 'sphere': g=new T.SphereGeometry(r,24,16); break;
      case 'torus': g=new T.TorusGeometry(r,o.tube,16,72,arc); break;
      case 'ring': {
        const xy=(radius,angle)=>new T.Vector2(radius*Math.cos(angle),radius*Math.sin(angle));
        const s=new T.Shape(), a=(o.start??0)*rad, b=a+arc;
        s.absarc(0,0,r,a,b,false);
        if(arc>=2*Math.PI-1e-8){
          const hole=new T.Path(); hole.absarc(0,0,o.inner,a,b,true); s.holes.push(hole);
        }else{
          const e=xy(o.inner,b); s.lineTo(e.x,e.y); s.absarc(0,0,o.inner,b,a,true); s.closePath();
        }
        g=new T.ExtrudeGeometry(s,{depth:h,curveSegments:Math.max(4,Math.ceil(arc*7)),bevelEnabled:false}).translate(0,0,-h/2); break;
      }
      case 'plate': {
        const s=new T.Shape(o.outline.map(p=>new T.Vector2(...p))); s.closePath();
        for(const [x,y,rr] of o.holes??[]){const hole=new T.Path();hole.absarc(x,y,rr,0,2*Math.PI,true);s.holes.push(hole);}
        for(const poly of o.cutouts??[]){const hole=new T.Path(poly.map(p=>new T.Vector2(...p)));hole.closePath();s.holes.push(hole);}
        const bv=o.bevel??0;
        if(bv>0) {
          const depth=Math.max(1e-4,h-2*bv);
          g=new T.ExtrudeGeometry(s,{depth,bevelEnabled:true,bevelThickness:bv,bevelSize:bv,bevelSegments:2,curveSegments:20}).translate(0,0,-depth/2);
        }else{
          g=new T.ExtrudeGeometry(s,{depth:h,bevelEnabled:false,curveSegments:20}).translate(0,0,-h/2);
        }
        break;
      }
      case 'lathe': {
        const pts=o.profile.map(([pr,pz])=>new T.Vector2(pr,pz));
        const segs=o.segments??48, st=(o.start??0)*rad;
        g=new T.LatheGeometry(pts,segs,st,arc).rotateX(Math.PI/2).rotateZ(Math.PI/2); break;
      }
      case 'helix': {
        const top=o.top??r, turns=o.turns, n=Math.max(16,Math.ceil(turns*16));
        const pts=[];
        for(let i=0;i<=n;i++){
          const t=i/n, ang=t*turns*Math.PI*2, rr=r+(top-r)*t;
          pts.push(new T.Vector3(rr*Math.cos(ang),rr*Math.sin(ang),-h/2+h*t));
        }
        const segs=o.segments??Math.min(480,Math.max(32,Math.ceil(turns*24)));
        g=new T.TubeGeometry(new T.CatmullRomCurve3(pts,false),segs,o.tube,10,false); break;
      }
      case 'loft': {
        const secs=o.sections, m=secs.length, n=secs[0].length, pos=[], idx=[];
        for(let s=0;s<m;s++) for(let j=0;j<n;j++) pos.push(...secs[s][j]);
        for(let s=0;s<m-1;s++) {
          const r0=s*n, r1=(s+1)*n;
          for(let j=0;j<n;j++) {
            const jn=(j+1)%n;
            idx.push(r0+j,r0+jn,r1+jn, r0+j,r1+jn,r1+j);
          }
        }
        if(o.cap!==false) {
          const addCap=(ringIdx,flip)=>{
            let cx=0,cy=0,cz=0;
            for(const pt of secs[ringIdx]){cx+=pt[0];cy+=pt[1];cz+=pt[2];}
            const ci=pos.length/3; pos.push(cx/n,cy/n,cz/n);
            const base=ringIdx*n;
            for(let j=0;j<n;j++){
              const jn=(j+1)%n;
              if(flip) idx.push(ci,base+jn,base+j); else idx.push(ci,base+j,base+jn);
            }
          };
          addCap(0,true); addCap(m-1,false);
        }
        g=new T.BufferGeometry(); g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
        g.setIndex(idx); g.computeVertexNormals(); break;
      }
      case 'path': {
        const curve=new T.CatmullRomCurve3(o.points.map(p=>v(p)),!!o.closed);
        g=new T.TubeGeometry(curve,Math.max(10,o.points.length*3),r,8,!!o.closed); break;
      }
      case 'mesh': {
        g=new T.BufferGeometry(); g.setAttribute('position',new T.Float32BufferAttribute(o.points.flat(),3));
        if(o.colors) g.setAttribute('color',new T.Float32BufferAttribute(o.colors.flat(),3));
        g.setIndex(o.faces.flat()); g.computeVertexNormals(); break;
      }
      default: throw Error('نوع هندسه ناشناخته است');
    }
    g.computeBoundingBox(); geomPool.set(key,g); return g;
  }
  function item(o,parent,p) {
    let node;
    if(o.type==='group') {
      node=new T.Group(); o.items.forEach(child=>item(child,node,p));
    }else{
      const hasVC=!!o.colors;
      const tScale = o.texScale ?? [1,1];
      const key=[p.id,o.color,o.alpha,o.metal,o.rough,hasVC,o.tex??'',tScale.join(',')].join('|');
      let mat=matPool.get(key);
      if(!mat) {
        const origMetal=o.metal??.25, origRough=Math.max(0.06, o.rough??.38);
        const origColor=hasVC ? new T.Color(0xffffff) : new T.Color(o.color??p.color);
        const texEntry = o.tex ? makeCanvasTex(o.tex, tScale[0], tScale[1]) : null;
        // Subtle clearcoat on epoxy-painted & glazed tile surfaces for physical sheen.
        const origCoat = (o.tex==='painted'||o.tex==='tile') ? 0.38 : (origRough < 0.25 && origMetal < 0.4 ? 0.35 : 0);
        mat=new PhysicalMat({
          color:origColor.clone(), vertexColors:hasVC,
          metalness:origMetal, roughness:origRough,
          clearcoat:origCoat, clearcoatRoughness:0.20,
          side:T.DoubleSide, envMapIntensity:1.15,
          map:texEntry?texEntry.map:null, bumpMap:texEntry?texEntry.bump:null,
          roughnessMap:texEntry?texEntry.roughMap:null, bumpScale:1.0
        });
        mat.forceSinglePass=true; matPool.set(key,mat);
        materials.push({mat,p,alpha:o.alpha??1,origColor,origMetal,origRough,origCoat,hasVC,texEntry});
      }
      node=new T.Mesh(geometry(o),mat);
      node.userData.part=p.id;
      node.castShadow = (o.alpha??1) >= 0.95;
      node.receiveShadow = true;
      meshes.push(node);
    }
    node.position.copy(v(o.at)); if(o.rot) node.rotation.set(...o.rot.map(x=>x*rad));
    if(o.scale) node.scale.set(...o.scale);
    if(o.tag) node.name=o.tag;
    parent.add(node);
  }
  for(const m of data.motions??[]) {
    const label=document.createElement('label'), out=document.createElement('output'), input=document.createElement('input');
    input.type='range'; input.id='motion-'+m.id; input.min=m.min??0; input.max=m.max; input.step='any'; input.value=m.initial??0;
    label.className='step'; label.htmlFor=input.id; label.append(m.name,out); $('motions').append(label,input);
    motions.set(m.id,{...m,input,out});
    input.oninput=()=>{
      for(const l of layers) {
        if(l.part.motion===m.id && (!l.show || (solo && solo!==l.part.id))) {
          if(solo && solo!==l.part.id) solo=null;
          l.show=true;
        }
      }
      update(); render();
    };
  }
  for (const part of data.parts) {
    const root=new T.Group(); scene.add(root);
    part.items.forEach(o=>item(o,root,part));
    const initShow = !part.hidden;
    const row=document.createElement('div'), check=document.createElement('input'), name=document.createElement('button'), one=document.createElement('button');
    check.type='checkbox'; check.checked=initShow; check.setAttribute('aria-label','نمایش '+part.name);
    const dot=document.createElement('i'); dot.style.setProperty('--color',part.color);
    name.className='name'; name.append(dot,part.name); name.title=part.info;
    one.className='solo'; one.textContent='تکی'; one.setAttribute('aria-label','فقط '+part.name);
    row.className='row'; row.append(check,name,one); $('layers').append(row);
    const pin=document.createElement('button'); pin.className='pin'; pin.hidden=true;
    const pDot=document.createElement('i'); pDot.style.setProperty('--color',part.color);
    pin.append(pDot,part.name); pin.onclick=()=>choose(part.id); calloutsEl.append(pin);
    const layer={part,root,check,row,one,pin,show:initShow,initShow}; layers.push(layer);
    name.onclick=()=>choose(part.id);
    check.onchange=()=>{
      if(solo) {for(const l of layers) l.show=(l.part.id===solo); solo=null;}
      layer.show=check.checked; if(!layers.some(l=>l.show)) layer.show=true;
      if(!layer.show && selected===part.id) selected=null;
      update(); render();
    };
    one.onclick=()=>{
      solo=solo===part.id?null:part.id; selected=solo; update(); fit();
    };
  }

  // Compute assembled dimensions, place studio floor disc, and calibrate shadow frustum (including slide travel).
  scene.updateMatrixWorld(true);
  const refBox=new T.Box3();
  for(const l of layers) refBox.expandByObject(l.root);
  const refDim=refBox.getSize(v()), refCenter=refBox.getCenter(v());
  const shadowBox=refBox.clone();
  for(const l of layers) {
    const m=motions.get(l.part.motion);
    if(m && m.type==='slide') {
      const pb=new T.Box3().setFromObject(l.root), ax=v(m.axis).normalize();
      for(const lim of [m.min??0, m.max]) {
        const sb=pb.clone(); sb.translate(ax.clone().multiplyScalar(lim)); shadowBox.union(sb);
      }
    }
  }
  const shadowCenter=shadowBox.getCenter(v()), shadowRadius=Math.max(shadowBox.getSize(v()).length()*0.5, 1.0);
  const refRadius=Math.max(refDim.length()*0.5, 1.0);
  const dimText=`${refDim.x.toFixed(1)} × ${refDim.y.toFixed(1)} × ${refDim.z.toFixed(1)} mm`;
  txt('dims', dimText);
  const floorR = Math.max(refDim.x, refDim.z, refRadius) * 1.45;
  floorDisc.mesh.scale.set(floorR, 1, floorR);
  floorDisc.mesh.position.set(refCenter.x, refBox.min.y - refRadius * 0.002, refCenter.z);
  keyLight.target.position.copy(shadowCenter);
  keyLight.position.copy(shadowCenter).add(new T.Vector3(0.82, 1.48, 0.92).normalize().multiplyScalar(shadowRadius * 2.4));
  const sc = keyLight.shadow.camera;
  sc.left = -shadowRadius * 1.3; sc.right = shadowRadius * 1.3;
  sc.top = shadowRadius * 1.3; sc.bottom = -shadowRadius * 1.3;
  sc.near = shadowRadius * 0.2; sc.far = shadowRadius * 5.6;
  sc.updateProjectionMatrix();
  keyLight.shadow.normalBias = refRadius * 0.002;
  const baseBump = Math.max(0.15, Math.min(24.0, refRadius * 0.0012));
  for (const m of materials) {
    if (m.texEntry) m.mat.bumpScale = baseBump * m.texEntry.bumpAmt;
  }

  const inCut = pt => !activePlanes.length || (clipInter ? activePlanes.some(pl=>pl.distanceToPoint(pt)>=0) : activePlanes.every(pl=>pl.distanceToPoint(pt)>=0));
  function updateCallouts() {
    if(!showLabels) { for(const l of layers) l.pin.hidden=true; return; }
    const w=stage.clientWidth, h=stage.clientHeight;
    for(const l of layers) {
      if(!l.root.visible) { l.pin.hidden=true; continue; }
      const pt=l.part.callout ? v(l.part.callout).applyMatrix4(l.root.matrixWorld) : new T.Box3().setFromObject(l.root).getCenter(v());
      if(!inCut(pt)) { l.pin.hidden=true; continue; }
      const ndc=pt.project(camera);
      if(ndc.z<-1 || ndc.z>1) { l.pin.hidden=true; continue; }
      const sx=(ndc.x+1)*w/2, sy=(1-ndc.y)*h/2;
      if(sx<12 || sx>w-12 || sy<44 || sy>h-44) { l.pin.hidden=true; continue; }
      l.pin.hidden=false; l.pin.style.left=sx+'px'; l.pin.style.top=sy+'px';
      l.pin.classList.toggle('active',l.part.id===selected);
    }
  }
  const render=()=>{if(!frame) frame=requestAnimationFrame(()=>{frame=0;renderer.render(scene,camera);updateCallouts();});};
  controls.addEventListener('change',render);

  function choose(id) {
    selected=selected===id?null:id;
    if(selected) {
      if(solo && solo!==id) solo=id;
      layers.find(l=>l.part.id===id).show=true;
    }
    update(); if(solo) fit(); else render();
    if(selected) $('detail').scrollIntoView({block:'nearest',behavior:'smooth'});
  }
  function update() {
    for(const m of motions.values()) m.out.textContent=fa(+m.input.value)+(m.type==='rotate'?'°':' mm');
    for (const l of layers) {
      const {root,part,row,one,check}=l, m=motions.get(part.motion);
      root.position.set(0,0,0); root.quaternion.identity();
      if(m) {
        const axis=v(m.axis).normalize(), value=+m.input.value;
        if(m.type==='rotate') {
          const p=v(m.pivot); root.quaternion.setFromAxisAngle(axis,value*rad);
          root.position.copy(p).sub(p.clone().applyQuaternion(root.quaternion));
        }else root.position.copy(axis).multiplyScalar(value);
      }
      if(mode==='explode') root.position.addScaledVector(v(part.shift),+$('spread').value/100);
      root.visible=check.checked=solo?part.id===solo:l.show;
      row.classList.toggle('off',!root.visible); row.classList.toggle('active',part.id===selected);
      one.setAttribute('aria-pressed',part.id===solo); one.textContent=part.id===solo?'بازگشت':'تکی';
    }
    scene.updateMatrixWorld(true);
    const cut=mode==='cut';
    activePlanes=[]; clipInter=false;
    if(cut) {
      const axis=$('axis').value.toLowerCase(), ext=bounds(), pct=+$('clip').value/100, style=$('cutStyle').value;
      if(style==='half') {
        const s=flipCut?1:-1, p=ext.min[axis]+(ext.max[axis]-ext.min[axis])*pct;
        plane1.normal.set(0,0,0); plane1.normal[axis]=s; plane1.constant=-s*p;
        activePlanes=[plane1];
      }else if(style==='quarter') {
        const [a1,a2]={x:['y','z'],y:['x','z'],z:['x','y']}[axis];
        const s1=flipCut?1:-1, s2=-1;
        const p1=ext.min[a1]+(ext.max[a1]-ext.min[a1])*pct;
        const p2=ext.min[a2]+(ext.max[a2]-ext.min[a2])*pct;
        plane1.normal.set(0,0,0); plane1.normal[a1]=s1; plane1.constant=-s1*p1;
        plane2.normal.set(0,0,0); plane2.normal[a2]=s2; plane2.constant=-s2*p2;
        activePlanes=[plane1,plane2]; clipInter=true;
      }else{
        const span=ext.max[axis]-ext.min[axis], halfW=Math.max(span*0.08,1e-4);
        const p=ext.min[axis]+span*pct;
        plane1.normal.set(0,0,0); plane1.normal[axis]=-1; plane1.constant=p+halfW;
        plane2.normal.set(0,0,0); plane2.normal[axis]=1; plane2.constant=-(p-halfW);
        activePlanes=[plane1,plane2];
      }
    }
    const isWire=mode==='wire', isClay=mode==='clay', isXray=mode==='xray';
    const opVal=Number($('opacity').value)/100;
    const partOpacity = new Map();
    for(const itemM of materials) {
      const {mat,p,alpha,origColor,origMetal,origRough,origCoat,hasVC,texEntry}=itemM;
      const isGlassShell = (mode==='glass' && p.shell && !solo);
      let a=alpha;
      if(isGlassShell) a=alpha*(1-opVal);
      else if(isXray && !solo && p.id!==selected) a=alpha*Math.max(0.06,1-opVal);
      partOpacity.set(mat, a);
      const nextClipLen=activePlanes.length;
      const curClipLen=mat.clippingPlanes?mat.clippingPlanes.length:0;
      const nextVC=hasVC && !isClay;
      const useTex = !!(texEntry && !isClay && !isWire && !isGlassShell);
      const nextMap = useTex ? texEntry.map : null;
      const nextBump = useTex ? texEntry.bump : null;
      const nextRoughMap = useTex ? texEntry.roughMap : null;
      const nextCoat = isClay ? 0 : (isGlassShell ? 1.0 : origCoat);
      if(mat.transparent!==(a<1) || curClipLen!==nextClipLen || mat.clipIntersection!==clipInter || mat.wireframe!==isWire || mat.vertexColors!==nextVC || mat.map!==nextMap || (mat.clearcoat>0)!==(nextCoat>0)) mat.needsUpdate=true;
      mat.vertexColors=nextVC; mat.map=nextMap; mat.bumpMap=nextBump; mat.roughnessMap=nextRoughMap;
      if(isClay) {
        mat.color.setHex(0xd8dfe8); mat.metalness=0.04; mat.roughness=0.84; mat.clearcoat=0; mat.envMapIntensity=0.45;
      } else if(isGlassShell) {
        mat.color.copy(origColor).lerp(new T.Color(0xcceeff), 0.42);
        mat.metalness=0.05; mat.roughness=0.07; mat.clearcoat=1.0; mat.clearcoatRoughness=0.05; mat.envMapIntensity=1.55;
      } else {
        mat.color.copy(origColor); mat.metalness=origMetal; mat.roughness=origRough;
        mat.clearcoat=origCoat; mat.clearcoatRoughness=0.20; mat.envMapIntensity=1.15;
      }
      mat.wireframe=isWire;
      mat.opacity=a; mat.visible=a>0; mat.transparent=a<1; mat.depthWrite=a>=1;
      mat.clippingPlanes=nextClipLen?activePlanes:null; mat.clipIntersection=clipInter;
      mat.emissive.setHex(p.id===selected&&!solo?0x15463e:0);
    }
    for(const m of meshes) m.castShadow = (partOpacity.get(m.material) ?? 1) >= 0.85 && !isWire;
    floorDisc.mesh.visible = shadowsOn && !isWire && !isXray && !solo && mode!=='explode';

    const cur=layers.find(l=>l.part.id===selected)?.part;
    $('detail').hidden=!cur;
    if(cur) {
      txt('selected',cur.name); txt('info',cur.info);
      txt('sourceLabel',basis[cur.basis]+(cur.refs?.length?' · منبع '+cur.refs.map(fa).join('، '):''));
      const meta=$('partMeta'); meta.replaceChildren();
      for(const [lbl,val] of [['کد',cur.code],['جنس',cur.material],['تعداد',cur.qty?fa(cur.qty)+' عدد':null]]) {
        if(!val) continue;
        const b=document.createElement('span'); b.className='badge'; b.textContent=lbl+': '+val; meta.append(b);
      }
    }
    txt('status',cur?.name??(modeName[mode]+'  ·  '+fa(layers.filter(l=>l.root.visible).length)+' جزء'));
    txt('opacityLbl', isXray?'شفافیت کل مدل':'شفافیت پوسته');
    for(const [src,out] of [['opacity','alphaOut'],['spread','spreadOut'],['clip','clipOut']]) txt(out,fa(+$(src).value)+'٪');
    for(const b of buttons) b.setAttribute('aria-pressed',b.dataset.mode===mode);
    $('flipCut').setAttribute('aria-pressed',String(flipCut));
    $('glassControl').hidden=!(mode==='glass'||mode==='xray');
    $('explodeControl').hidden=mode!=='explode';
    $('cutControl').hidden=mode!=='cut';
    if(mode!=='explode' && animExplode) toggleAnimExplode(false);
    $('tuning').hidden=(mode==='solid'||mode==='wire'||mode==='clay')&&!motions.size;
  }
  function bounds(id) {
    const b=new T.Box3();
    for(const l of layers) if(l.root.visible && (!id||l.part.id===id)) b.expandByObject(l.root);
    return b;
  }
  function fit(from, id, at, radius, instant=false) {
    const z=(from?v(from):camera.position.clone().sub(controls.target)).normalize();
    if(!z.lengthSq()) z.copy(v(home)).normalize();
    if(Math.abs(z.y)>.999999) {z.z=.0001; z.normalize();}
    const x=v([0,1,0]).cross(z).normalize(), y=z.clone().cross(x);
    const b=bounds(id), center=at?v(at):b.getCenter(v());
    const slope=Math.tan(camera.fov*rad/2), allSize=Math.max(bounds().getSize(v()).length(),1e-7);
    let d=0;
    if(radius) d=radius/Math.sin(Math.atan(slope*Math.min(1,camera.aspect)));
    else for (const l of layers) if (l.root.visible && (!id || id===l.part.id)) {
      l.root.traverse(o=>{
        if (!o.isMesh) return;
        const {min:a,max:b}=o.geometry.boundingBox, p=v();
        for(let i=0;i<8;i++) {
          p.set(i&1?a.x:b.x,i&2?a.y:b.y,i&4?a.z:b.z).applyMatrix4(o.matrixWorld).sub(center);
          d=Math.max(d,p.dot(z)+Math.max(Math.abs(p.dot(x))/camera.aspect,Math.abs(p.dot(y)))/slope);
        }
      });
    }
    d=Math.max(d*(stage.clientHeight<450?1.35:1.18),allSize/1e4);
    camera.near=Math.max(allSize/1e6,Math.min(d,allSize)*.001);camera.far=Math.max(allSize,d)*150;
    controls.minDistance=camera.near*5; controls.maxDistance=camera.far*.3; camera.updateProjectionMatrix();
    const dstPos = center.clone().addScaledVector(z,d);
    if (instant || !document.body.dataset.ready) {
      camAnim=null; camera.position.copy(dstPos); controls.target.copy(center); controls.update(); render();
    } else {
      camAnim={p0:camera.position.clone(),p1:dstPos,t0:controls.target.clone(),t1:center.clone(),start:performance.now(),dur:300};
      ensureLoop();
    }
  }
  function setMode(next) {
    mode=next;
    if(mode==='glass' && !layers.some(l=>l.part.shell && l.show)) {
      for(const l of layers) if(l.part.shell) l.show=true;
    }
    update(); fit();
  }
  function tick(ts) {
    if(!spinning && !animExplode && !camAnim) { animId=0; return; }
    const dt=Math.min(0.05,(ts-(lastTick||ts))/1000); lastTick=ts;
    if(camAnim) {
      const k=Math.min(1,(ts-camAnim.start)/camAnim.dur), e=1-(1-k)**3;
      camera.position.lerpVectors(camAnim.p0,camAnim.p1,e);
      controls.target.lerpVectors(camAnim.t0,camAnim.t1,e);
      controls.update();
      if(k>=1) camAnim=null;
    }
    if(spinning && !camAnim) {
      const off=camera.position.clone().sub(controls.target), ang=dt*0.55, c=Math.cos(ang), s=Math.sin(ang);
      off.set(off.x*c-off.z*s,off.y,off.x*s+off.z*c);
      camera.position.copy(controls.target).add(off); controls.update();
    }
    if(animExplode && mode==='explode') {
      let val=+$('spread').value + animDir*dt*42;
      if(val>=100){val=100;animDir=-1;} else if(val<=0){val=0;animDir=1;}
      $('spread').value=val.toFixed(1); update(); render();
    }
    animId=requestAnimationFrame(tick);
  }
  function ensureLoop() { if(!animId && (spinning||animExplode||camAnim)) { lastTick=0; animId=requestAnimationFrame(tick); } }
  function toggleSpin(on) {
    spinning=on??!spinning; $('spinBtn').setAttribute('aria-pressed',String(spinning)); ensureLoop();
  }
  function toggleAnimExplode(on) {
    animExplode=on??!animExplode; $('animExplode').setAttribute('aria-pressed',String(animExplode));
    $('animExplode').textContent=animExplode?'توقف':'پخش'; ensureLoop();
  }
  function reset(instant=false) {
    toggleSpin(false); toggleAnimExplode(false);
    solo=selected=null; flipCut=false; layers.forEach(l=>l.show=l.initShow);
    measureMode=false; $('measureBtn').setAttribute('aria-pressed','false'); cv.style.cursor=''; clearMeasure();
    $('view').value='0'; $('spread').value=data.spread??80; $('opacity').value=data.opacity??75;
    $('clip').value=50; $('axis').value='Y'; $('cutStyle').value='half';
    for(const m of motions.values()) m.input.value=m.initial??0;
    mode=initialMode; applyTheme(); update(); fit(home,null,null,null,instant); document.querySelector('aside').scrollTop=0;
  }
  for (const b of buttons) {
    b.hidden=(b.dataset.mode==='glass'&&!hasShell)||(b.dataset.mode==='explode'&&!hasShift);
    b.onclick=()=>setMode(b.dataset.mode);
  }
  $('view').onchange=()=>{
    const idx=+$('view').value, d=dirs[idx];
    toggleSpin(false); toggleAnimExplode(false);
    if(idx===0) { reset(); return; }
    if(d.mode) mode=d.mode;
    if(d.spread!==undefined) $('spread').value=d.spread;
    if(d.opacity!==undefined) $('opacity').value=d.opacity;
    if(d.cut) {
      if(d.cut.axis) $('axis').value=d.cut.axis;
      if(d.cut.pos!==undefined) $('clip').value=d.cut.pos;
      if(d.cut.flip!==undefined) flipCut=d.cut.flip;
      if(d.cut.style) $('cutStyle').value=d.cut.style;
    }
    if(d.motions) { for(const [mid,val] of Object.entries(d.motions)) if(motions.has(mid)) motions.get(mid).input.value=val; }
    solo=selected=null;
    if(d.only) { const set=new Set(d.only); layers.forEach(l=>l.show=set.has(l.part.id)); }
    else if(d.hide) { const set=new Set(d.hide); layers.forEach(l=>l.show=!set.has(l.part.id)); }
    else layers.forEach(l=>l.show=true);
    update(); fit(d.from,null,d.at,d.radius);
  };
  $('focus').onclick=()=>fit(null,selected);
  $('fit').onclick=()=>fit(); $('reset').onclick=()=>reset();
  $('labelsBtn').onclick=()=>{showLabels=!showLabels;$('labelsBtn').setAttribute('aria-pressed',String(showLabels));updateCallouts();};
  $('spinBtn').onclick=()=>toggleSpin();
  $('animExplode').onclick=()=>toggleAnimExplode();
  $('flipCut').onclick=()=>{flipCut=!flipCut; update(); render();};
  $('showAll').onclick=()=>{solo=selected=null; layers.forEach(l=>l.show=true); update();fit();};
  for(const id of ['opacity','axis','cutStyle','clip','spread']) $(id).oninput=()=>{update();if(id==='spread')fit(null,null,null,null,true);else render();};
  for(const id of ['plus','minus']) $(id).onclick=()=>{camAnim=null;camera.position.sub(controls.target).multiplyScalar(id==='plus'?.8:1.25).add(controls.target);controls.update();};
  window.addEventListener('keydown',e=>{
    if(e.target.matches('input,select,textarea')) return;
    const modeKeys=['solid','glass','xray','explode','cut','wire','clay'];
    if(e.key>='1'&&e.key<='7'){
      const m=modeKeys[+e.key-1], btn=buttons.find(b=>b.dataset.mode===m&&!b.hidden);
      if(btn) setMode(m);
    }else if(e.key==='r'||e.key==='R') reset();
    else if(e.key==='f'||e.key==='F') fit();
    else if(e.key==='m'||e.key==='M') $('measureBtn').click();
    else if(e.key===' '){e.preventDefault(); toggleSpin();}
  });
  let down;
  cv.addEventListener('pointerdown',e=>{camAnim=null;if(spinning)toggleSpin(false);down=e.isPrimary&&e.button===0?[e.clientX,e.clientY]:null;});
  cv.addEventListener('pointerup',e=>{
    if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4) return;
    down=null; const b=cv.getBoundingClientRect(), ray=new T.Raycaster();
    ray.setFromCamera(new T.Vector2((e.clientX-b.x)/b.width*2-1,1-(e.clientY-b.y)/b.height*2),camera);
    const hits=ray.intersectObjects(meshes,false).filter(h=>h.object.material.visible && layers.some(l=>l.part.id===h.object.userData.part&&l.root.visible) && inCut(h.point));
    const hit=hits.find(h=>h.object.material.opacity>.4)??hits[0];
    if(!hit) return;
    if(measureMode) {
      if(measurePts.length>=2) measurePts=[hit.point.clone()];
      else measurePts.push(hit.point.clone());
      updateMeasureVisual();
      return;
    }
    choose(hit.object.userData.part);
  });

  function downloadBlob(blob, filename) {
    if(!blob) return;
    const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download=filename; a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),10000);
  }
  function savePng() {
    renderer.render(scene,camera);
    const out=document.createElement('canvas'); out.width=cv.width; out.height=cv.height;
    const ctx=out.getContext('2d');
    ctx.fillStyle=themeName==='light'?'#e6ebf2':(themeName==='studio'?'#232830':'#101b2a');
    ctx.fillRect(0,0,out.width,out.height); ctx.drawImage(cv,0,0);
    out.toBlob(b=>downloadBlob(b,'device-'+mode+'.png'));
  }
  function saveSheet() {
    camAnim=null;
    const saved={mode,solo,selected,flipCut,spread:$('spread').value,opacity:$('opacity').value,clip:$('clip').value,
      axis:$('axis').value,cutStyle:$('cutStyle').value,show:layers.map(l=>l.show),
      camPos:camera.position.clone(),target:controls.target.clone(),w:stage.clientWidth,h:stage.clientHeight};
    const tileW=600, tileH=440, pad=24, headH=96, cols=3, rows=2;
    const out=document.createElement('canvas');
    out.width=cols*tileW+(cols+1)*pad; out.height=headH+rows*tileH+(rows+1)*pad;
    const ctx=out.getContext('2d');
    ctx.fillStyle='#0b121e'; ctx.fillRect(0,0,out.width,out.height);
    ctx.fillStyle='#0e1725'; ctx.fillRect(0,0,out.width,headH);
    ctx.strokeStyle='#28394b'; ctx.lineWidth=2; ctx.beginPath(); ctx.moveTo(0,headH); ctx.lineTo(out.width,headH); ctx.stroke();
    ctx.direction='rtl'; ctx.textAlign='right'; ctx.fillStyle='#f0f6ff';
    ctx.font='bold 28px Vaz,Tahoma,sans-serif'; ctx.fillText(data.title,out.width-pad,42);
    ctx.fillStyle='#a5b8d1'; ctx.font='16px Vaz,Tahoma,sans-serif';
    ctx.fillText(data.subtitle??'شیت چندنما کاتالوگی',out.width-pad,74);
    ctx.direction='ltr'; ctx.textAlign='left'; ctx.fillStyle='#76e3cd';
    ctx.font='16px monospace'; ctx.fillText('Dims: '+dimText,pad,56);

    const tiles=[
      {label:'نمای اصلی (کامل)',mode:'solid',from:home},
      hasShell?{label:'نمای شیشه‌ای',mode:'glass',from:home,opacity:75}:{label:'نمای اشعه ایکس',mode:'xray',from:home,opacity:72},
      hasShift?{label:'نمای انفجاری',mode:'explode',from:home,spread:82}:{label:'نمای پشت',mode:'solid',from:[-1,.65,-1.2]},
      {label:'برش سه‌چهارم',mode:'cut',from:[1.2,.85,1.2],cut:{style:'quarter',axis:'Z',pos:50,flip:false}},
      {label:'نمای روبه‌رو',mode:'solid',from:[0,0,1]},
      {label:'نمای فنی (سیمی)',mode:'wire',from:[1.1,.7,-1.1]}
    ];
    solo=selected=null; layers.forEach(l=>l.show=true);
    renderer.setPixelRatio(1); renderer.setSize(tileW,tileH,false);
    camera.aspect=tileW/tileH; camera.updateProjectionMatrix();
    tiles.forEach((t,idx)=>{
      mode=t.mode;
      if(t.spread!==undefined) $('spread').value=t.spread;
      if(t.opacity!==undefined) $('opacity').value=t.opacity;
      if(t.cut) { $('cutStyle').value=t.cut.style; $('axis').value=t.cut.axis; $('clip').value=t.cut.pos; flipCut=t.cut.flip; }
      update(); fit(t.from,null,null,null,true); renderer.render(scene,camera);
      const col=idx%cols, row=Math.floor(idx/cols);
      const x=pad+col*(tileW+pad), y=headH+pad+row*(tileH+pad);
      const grd=ctx.createRadialGradient(x+tileW*.5,y+tileH*.5,20,x+tileW*.5,y+tileH*.5,tileW*.7);
      grd.addColorStop(0,themeName==='light'?'#eff3f7':(themeName==='studio'?'#343942':'#203347'));
      grd.addColorStop(1,themeName==='light'?'#d1dae4':(themeName==='studio'?'#1a1e25':'#0d1624'));
      ctx.fillStyle=grd; ctx.fillRect(x,y,tileW,tileH);
      ctx.drawImage(cv,x,y,tileW,tileH);
      ctx.strokeStyle='#2c425a'; ctx.lineWidth=2; ctx.strokeRect(x,y,tileW,tileH);
      ctx.fillStyle='#0c1726dd'; ctx.fillRect(x+tileW-220,y+12,208,34);
      ctx.strokeStyle='#395670'; ctx.lineWidth=1; ctx.strokeRect(x+tileW-220,y+12,208,34);
      ctx.direction='rtl'; ctx.textAlign='right'; ctx.fillStyle='#76e3cd';
      ctx.font='bold 15px Vaz,Tahoma,sans-serif'; ctx.fillText(t.label,x+tileW-22,y+34);
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
    mode=saved.mode; solo=saved.solo; selected=saved.selected; flipCut=saved.flipCut;
    $('spread').value=saved.spread; $('opacity').value=saved.opacity; $('clip').value=saved.clip;
    $('axis').value=saved.axis; $('cutStyle').value=saved.cutStyle;
    layers.forEach((l,i)=>l.show=saved.show[i]);
    size(); update(); camera.position.copy(saved.camPos); controls.target.copy(saved.target); controls.update(); render();
    out.toBlob(b=>downloadBlob(b,'device-sheet.png'));
  }
  function collectTriangles(cb) {
    scene.updateMatrixWorld(true);
    const a=new T.Vector3(), b=new T.Vector3(), c=new T.Vector3();
    for(const l of layers) {
      if(!l.root.visible) continue;
      l.root.traverse(obj=>{
        if(!obj.isMesh || !obj.material.visible) return;
        const g=obj.geometry, pos=g.getAttribute('position'), idx=g.getIndex(), mat=obj.matrixWorld;
        const count=idx?idx.count:pos.count;
        for(let i=0;i<count;i+=3) {
          const i0=idx?idx.getX(i):i, i1=idx?idx.getX(i+1):i+1, i2=idx?idx.getX(i+2):i+2;
          a.fromBufferAttribute(pos,i0).applyMatrix4(mat);
          b.fromBufferAttribute(pos,i1).applyMatrix4(mat);
          c.fromBufferAttribute(pos,i2).applyMatrix4(mat);
          cb(l.part.id,a,b,c);
        }
      });
    }
  }
  function exportOBJ() {
    const out=['# Exported from device-3d viewer (units: mm)'];
    let vOff=1, lastPart=null;
    collectTriangles((pid,a,b,c)=>{
      if(pid!==lastPart){out.push('o '+pid); lastPart=pid;}
      out.push(`v ${a.x.toFixed(4)} ${a.y.toFixed(4)} ${a.z.toFixed(4)}`);
      out.push(`v ${b.x.toFixed(4)} ${b.y.toFixed(4)} ${b.z.toFixed(4)}`);
      out.push(`v ${c.x.toFixed(4)} ${c.y.toFixed(4)} ${c.z.toFixed(4)}`);
      out.push(`f ${vOff} ${vOff+1} ${vOff+2}`);
      vOff+=3;
    });
    downloadBlob(new Blob([out.join('\n')],{type:'text/plain;charset=utf-8'}),'device-model.obj');
  }
  function exportSTL() {
    const tris=[];
    collectTriangles((_,a,b,c)=>tris.push([a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z]));
    const buf=new ArrayBuffer(84+tris.length*50), view=new DataView(buf);
    view.setUint32(80,tris.length,true);
    let off=84;
    const e1=new T.Vector3(), e2=new T.Vector3(), n=new T.Vector3();
    for(const t of tris) {
      e1.set(t[3]-t[0],t[4]-t[1],t[5]-t[2]); e2.set(t[6]-t[0],t[7]-t[1],t[8]-t[2]);
      n.crossVectors(e1,e2).normalize();
      for(const val of [n.x,n.y,n.z,...t]) { view.setFloat32(off,val,true); off+=4; }
      view.setUint16(off,0,true); off+=2;
    }
    downloadBlob(new Blob([buf],{type:'application/octet-stream'}),'device-model.stl');
  }
  function exportGLB() {
    // Pure-JS glTF 2.0 binary (.glb) encoder with PBR materials, smooth normals, vertex colors & meter scaling.
    scene.updateMatrixWorld(true);
    const gltfMats = [], matIdxMap = new Map();
    const gltfMeshes = [], gltfNodes = [{name:'device_root', scale:[0.001,0.001,0.001], children:[]}];
    const bufferViews = [], accessors = [], binChunks = [];
    let byteOffset = 0;

    function pushFloatChunk(arr, target, type, minMax) {
      const f32 = new Float32Array(arr);
      const u8 = new Uint8Array(f32.buffer);
      const bvIdx = bufferViews.length;
      bufferViews.push({buffer:0, byteOffset, byteLength:u8.byteLength, target});
      binChunks.push(u8);
      byteOffset += u8.byteLength;
      const acc = {bufferView:bvIdx, componentType:5126, count:arr.length / (type==='VEC3'?3:4), type};
      if (minMax) { acc.min = minMax.min; acc.max = minMax.max; }
      const accIdx = accessors.length;
      accessors.push(acc);
      return accIdx;
    }
    function getMatIndex(m) {
      if (matIdxMap.has(m)) return matIdxMap.get(m);
      const c = m.color;
      const gm = {
        pbrMetallicRoughness: {
          baseColorFactor: [+c.r.toFixed(4), +c.g.toFixed(4), +c.b.toFixed(4), +m.opacity.toFixed(4)],
          metallicFactor: +(m.metalness ?? 0.2).toFixed(3),
          roughnessFactor: +(m.roughness ?? 0.45).toFixed(3)
        },
        doubleSided: true
      };
      if (m.opacity < 0.999) gm.alphaMode = 'BLEND';
      const idx = gltfMats.length;
      gltfMats.push(gm);
      matIdxMap.set(m, idx);
      return idx;
    }

    const a=new T.Vector3(), b=new T.Vector3(), c=new T.Vector3();
    const e1=new T.Vector3(), e2=new T.Vector3(), n=new T.Vector3();
    for (const l of layers) {
      if (!l.root.visible) continue;
      const buckets = new Map(); // matIdx -> {pos:[], norm:[], col:[]|null}
      l.root.traverse(obj => {
        if (!obj.isMesh || !obj.material.visible) return;
        const g = obj.geometry, pos = g.getAttribute('position'), idx = g.getIndex(), colAttr = g.getAttribute('color');
        const useVC = !!(obj.material.vertexColors && colAttr);
        const mi = getMatIndex(obj.material);
        const bKey = mi + '|' + (useVC ? 1 : 0);
        if (!buckets.has(bKey)) buckets.set(bKey, {mi, pos:[], norm:[], col:useVC ? [] : null});
        const bk = buckets.get(bKey), mw = obj.matrixWorld;
        const count = idx ? idx.count : pos.count;
        for (let i = 0; i < count; i += 3) {
          const i0 = idx ? idx.getX(i) : i, i1 = idx ? idx.getX(i+1) : i+1, i2 = idx ? idx.getX(i+2) : i+2;
          a.fromBufferAttribute(pos, i0).applyMatrix4(mw);
          b.fromBufferAttribute(pos, i1).applyMatrix4(mw);
          c.fromBufferAttribute(pos, i2).applyMatrix4(mw);
          e1.subVectors(b, a); e2.subVectors(c, a);
          n.crossVectors(e1, e2);
          const len = n.length();
          if (len > 1e-12) n.divideScalar(len); else n.set(0, 1, 0);
          bk.pos.push(a.x,a.y,a.z, b.x,b.y,b.z, c.x,c.y,c.z);
          bk.norm.push(n.x,n.y,n.z, n.x,n.y,n.z, n.x,n.y,n.z);
          if (useVC) {
            bk.col.push(
              colAttr.getX(i0), colAttr.getY(i0), colAttr.getZ(i0),
              colAttr.getX(i1), colAttr.getY(i1), colAttr.getZ(i1),
              colAttr.getX(i2), colAttr.getY(i2), colAttr.getZ(i2)
            );
          }
        }
      });
      const primitives = [];
      for (const bk of buckets.values()) {
        if (!bk.pos.length) continue;
        const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
        for (let i = 0; i < bk.pos.length; i += 3) {
          for (let k = 0; k < 3; k++) {
            const val = bk.pos[i+k];
            if (val < min[k]) min[k] = val;
            if (val > max[k]) max[k] = val;
          }
        }
        const attrs = {
          POSITION: pushFloatChunk(bk.pos, 34962, 'VEC3', {min, max}),
          NORMAL: pushFloatChunk(bk.norm, 34962, 'VEC3')
        };
        if (bk.col) attrs.COLOR_0 = pushFloatChunk(bk.col, 34962, 'VEC3');
        primitives.push({attributes: attrs, material: bk.mi});
      }
      if (primitives.length) {
        const mIdx = gltfMeshes.length;
        gltfMeshes.push({name: l.part.id, primitives});
        const nIdx = gltfNodes.length;
        gltfNodes.push({name: l.part.id, mesh: mIdx});
        gltfNodes[0].children.push(nIdx);
      }
    }
    const binPad = (4 - (byteOffset % 4)) % 4;
    const binTotal = byteOffset + binPad;
    const gltf = {
      asset: {version: '2.0', generator: 'device-3d v4.0 PBR exporter'},
      scene: 0,
      scenes: [{name: data.title, nodes: [0]}],
      nodes: gltfNodes,
      meshes: gltfMeshes,
      materials: gltfMats,
      bufferViews,
      accessors,
      buffers: [{byteLength: binTotal}]
    };
    const jsonRaw = new TextEncoder().encode(JSON.stringify(gltf));
    const jsonPad = (4 - (jsonRaw.byteLength % 4)) % 4;
    const jsonLen = jsonRaw.byteLength + jsonPad;
    const totalLen = 12 + 8 + jsonLen + 8 + binTotal;
    const out = new ArrayBuffer(totalLen), dv = new DataView(out), u8out = new Uint8Array(out);
    dv.setUint32(0, 0x46546C67, true);
    dv.setUint32(4, 2, true);
    dv.setUint32(8, totalLen, true);
    dv.setUint32(12, jsonLen, true);
    dv.setUint32(16, 0x4E4F534A, true);
    u8out.set(jsonRaw, 20);
    for (let i = 0; i < jsonPad; i++) u8out[20 + jsonRaw.byteLength + i] = 0x20;
    const binHdr = 20 + jsonLen;
    dv.setUint32(binHdr, binTotal, true);
    dv.setUint32(binHdr + 4, 0x004E4942, true);
    let pOff = binHdr + 8;
    for (const chunk of binChunks) { u8out.set(chunk, pOff); pOff += chunk.byteLength; }
    downloadBlob(new Blob([out], {type: 'model/gltf-binary'}), 'device-model.glb');
  }

  $('save').onclick=savePng;
  $('sheet').onclick=saveSheet;
  $('expGlb').onclick=()=>{$('exportDlg').close(); exportGLB();};
  $('expPng').onclick=()=>{$('exportDlg').close(); savePng();};
  $('expSheet').onclick=()=>{$('exportDlg').close(); saveSheet();};
  $('expObj').onclick=()=>{$('exportDlg').close(); exportOBJ();};
  $('expStl').onclick=()=>{$('exportDlg').close(); exportSTL();};

  function size(){const w=Math.max(1,stage.clientWidth),h=Math.max(1,stage.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
  size();reset(true);refreshRefUI();
  let wh=stage.clientWidth+':'+stage.clientHeight;
  new ResizeObserver(()=>{const next=stage.clientWidth+':'+stage.clientHeight;if(next!==wh){wh=next;size();fit(null,null,null,null,true);}}).observe(stage);
  requestAnimationFrame(()=>{document.body.dataset.ready='yes';});
}
