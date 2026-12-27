import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const canvas = document.getElementById('canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.08, 360);
scene.add(camera);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloomPass = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.26, 0.55, 0.85);
composer.addPass(bloomPass);
composer.addPass(new OutputPass());

const inkUniform = { value: 0.42 };
const treated = new WeakSet();
function applySongShader(mat) {
  if (!mat || treated.has(mat)) return mat;
  treated.add(mat);
  const prev = mat.onBeforeCompile;
  const key = mat.customProgramCacheKey();
  mat.customProgramCacheKey = () => key + ':song-courtyard-v2';
  mat.onBeforeCompile = function (shader, r) {
    prev.call(this, shader, r);
    shader.uniforms.uInk = inkUniform;
    shader.fragmentShader = 'uniform float uInk;\n' + shader.fragmentShader.replace(
      '#include <opaque_fragment>',
      `float lum = dot(outgoingLight, vec3(.2126,.7152,.0722));
       float val = pow(max(lum, .001), .88);
       float grain = fract(52.982 * fract(dot(gl_FragCoord.xy, vec2(.06711,.00584)))) - .5;
       vec3 gongbi = mix(vec3(.045,.075,.072), vec3(.95,.90,.78), val) + .012 * grain;
       outgoingLight = mix(outgoingLight, gongbi, uInk * .68);
       #include <opaque_fragment>`
    );
  };
  mat.needsUpdate = true;
  return mat;
}

// 4-Layer Song Gongbi Mountain Panorama
function createMountainTex() {
  const c = document.createElement('canvas');
  c.width = 4096; c.height = 768;
  const ctx = c.getContext('2d');
  const skyGrad = ctx.createLinearGradient(0, 0, 0, 768);
  skyGrad.addColorStop(0, '#9cb8b5');
  skyGrad.addColorStop(0.55, '#d6e0d2');
  skyGrad.addColorStop(1, '#e8e4d3');
  ctx.fillStyle = skyGrad;
  ctx.fillRect(0, 0, 4096, 768);

  const layers = [
    { y: 420, amp: 88, col: '#6e949199' },
    { y: 468, amp: 66, col: '#4c7b74b0' },
    { y: 515, amp: 44, col: '#496f5ec8' },
    { y: 560, amp: 24, col: '#556c54e0' },
  ];
  layers.forEach((L, idx) => {
    ctx.beginPath();
    ctx.moveTo(0, 768);
    for (let x = 0; x <= 4096; x += 8) {
      const a = x / 4096 * Math.PI * 2;
      const h = Math.sin(a * 4 + idx) * L.amp + Math.sin(a * 9 + idx * 2) * (L.amp * 0.42) + Math.cos(a * 17 + idx) * (L.amp * 0.18);
      ctx.lineTo(x, L.y + h);
    }
    ctx.lineTo(4096, 768);
    ctx.closePath();
    ctx.fillStyle = L.col;
    ctx.fill();
  });
  const mist = ctx.createLinearGradient(0, 520, 0, 620);
  mist.addColorStop(0, 'rgba(220,226,214,0)');
  mist.addColorStop(1, 'rgba(220,226,214,0.88)');
  ctx.fillStyle = mist;
  ctx.fillRect(0, 520, 4096, 248);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  return tex;
}

const skyTex = createMountainTex();
const skyDome = new THREE.Mesh(
  new THREE.SphereGeometry(145, 48, 24, 0, Math.PI * 2, 0, Math.PI * 0.62),
  new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide, depthWrite: false, fog: false })
);
scene.add(skyDome);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromEquirectangular(skyTex).texture;
scene.environmentIntensity = 0.55;

scene.fog = new THREE.FogExp2(0xd8e0d4, 0.016);
const hemi = new THREE.HemisphereLight(0xf6f3e4, 0x6e735c, 1.35);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffe9c2, 2.2);
sun.position.set(-18, 22, -14);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 80 });
sun.shadow.bias = -0.0003;
scene.add(sun);

const lanternLights = [-1.6, 1.6].map(lx => {
  const pl = new THREE.PointLight(0xffb85c, 2.8, 12, 1.5);
  pl.position.set(4.5 + lx, 2.35, -1.5 - 2.42);
  scene.add(pl);
  return pl;
});

// Continuous undulating terrain with procedural grass/earth/moss texture
function channelX(z) { return -2.2 + 0.9 * Math.sin(z * 0.14); }
function terrainY(x, z) {
  const d = Math.abs(x - channelX(z));
  const bank = THREE.MathUtils.smoothstep(d, 2.2, 4.2);
  const hills = (0.35 * Math.sin(x * 0.18 + z * 0.15) + 0.22 * Math.cos(z * 0.24)) * THREE.MathUtils.smoothstep(d, 5.0, 14.0);
  return -0.95 + (0.95 + hills) * bank;
}

function createGroundTex() {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#6f7e52';
  ctx.fillRect(0, 0, 512, 512);
  let s = 1337;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  for (let i = 0; i < 6000; i++) {
    ctx.fillStyle = i % 3 === 0 ? 'rgba(92,110,64,0.28)' : (i % 3 === 1 ? 'rgba(138,142,88,0.24)' : 'rgba(116,96,68,0.18)');
    ctx.beginPath();
    ctx.ellipse(rnd() * 512, rnd() * 512, 2 + rnd() * 8, 1 + rnd() * 4, rnd() * 3, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(14, 14);
  return tex;
}

const tGeo = new THREE.PlaneGeometry(64, 64, 128, 128).rotateX(-Math.PI / 2);
const pos = tGeo.attributes.position;
for (let i = 0; i < pos.count; i++) pos.setY(i, terrainY(pos.getX(i), pos.getZ(i)));
tGeo.computeVertexNormals();
const terrain = new THREE.Mesh(tGeo, applySongShader(new THREE.MeshStandardMaterial({ map: createGroundTex(), roughness: 0.94 })));
terrain.receiveShadow = true;
scene.add(terrain);

// Bluestone Embankments along both curved stream banks
const stoneMat = applySongShader(new THREE.MeshStandardMaterial({ color: 0x6f7674, roughness: 0.88 }));
for (let z = -16; z <= 16; z += 1.6) {
  const cx = channelX(z);
  for (const side of [-1, 1]) {
    if (Math.abs(z - 2.2) < 1.3) continue; // bridge opening
    const bx = cx + side * 2.85;
    const block = new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.55, 1.52), stoneMat);
    block.position.set(bx, -0.18, z);
    block.rotation.y = Math.cos(z * 0.14) * 0.12;
    block.castShadow = true; block.receiveShadow = true;
    scene.add(block);
  }
}

// True Planar Mirror Reflective Water (WebGLRenderTarget)
const mirrorRT = new THREE.WebGLRenderTarget(1024, 768, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const mirrorCam = new THREE.PerspectiveCamera();
const waterUniforms = {
  uTime: { value: 0 },
  uMirror: { value: mirrorRT.texture },
  uPV: { value: new THREE.Matrix4() },
  uFogColor: { value: new THREE.Color(0xd8e0d4) },
};
const waterLevel = -0.12;
const water = new THREE.Mesh(
  new THREE.PlaneGeometry(64, 64).rotateX(-Math.PI / 2),
  new THREE.ShaderMaterial({
    uniforms: waterUniforms,
    vertexShader: `
      varying vec3 vWorld;
      varying vec4 vProj;
      uniform mat4 uPV;
      void main() {
        vec4 w = modelMatrix * vec4(position, 1.0);
        vWorld = w.xyz;
        vProj = uPV * w;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: `
      varying vec3 vWorld;
      varying vec4 vProj;
      uniform float uTime;
      uniform sampler2D uMirror;
      uniform vec3 uFogColor;
      void main() {
        vec3 eye = normalize(cameraPosition - vWorld);
        float w1 = sin(vWorld.x * 3.1 + uTime * 1.4 + cos(vWorld.z * 2.2));
        float w2 = cos(vWorld.z * 3.8 - uTime * 1.7 + sin(vWorld.x * 2.5));
        vec2 uv = 0.5 + 0.5 * vProj.xy / max(0.001, vProj.w) + vec2(w1 + w2, w1 - w2) * 0.006;
        vec3 refl = texture2D(uMirror, clamp(uv, 0.01, 0.99)).rgb;
        float fresnel = pow(1.0 - max(eye.y, 0.0), 2.8);
        vec3 deep = vec3(0.07, 0.16, 0.14);
        vec3 col = mix(deep, refl, 0.35 + 0.55 * fresnel);
        float dist = length(cameraPosition - vWorld);
        col = mix(col, uFogColor, smoothstep(16.0, 56.0, dist));
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  })
);
water.position.y = waterLevel;
scene.add(water);

const fwd = new THREE.Vector3(), upV = new THREE.Vector3();
water.onBeforeRender = (r, scn, cam) => {
  if (cam === mirrorCam || !cam.isPerspectiveCamera) return;
  mirrorCam.fov = cam.fov; mirrorCam.aspect = cam.aspect; mirrorCam.near = cam.near; mirrorCam.far = cam.far;
  mirrorCam.updateProjectionMatrix();
  mirrorCam.position.copy(cam.position);
  mirrorCam.position.y = 2 * waterLevel - cam.position.y;
  cam.getWorldDirection(fwd); fwd.y *= -1;
  upV.set(0, 1, 0).applyQuaternion(cam.quaternion);
  mirrorCam.up.set(upV.x, -upV.y, upV.z);
  mirrorCam.lookAt(fwd.add(mirrorCam.position));
  mirrorCam.updateMatrixWorld();
  waterUniforms.uPV.value.multiplyMatrices(mirrorCam.projectionMatrix, mirrorCam.matrixWorldInverse);
  const prevT = r.getRenderTarget(), prevSh = r.shadowMap.autoUpdate;
  water.visible = false; r.shadowMap.autoUpdate = false;
  r.setRenderTarget(mirrorRT);
  r.render(scn, mirrorCam);
  r.setRenderTarget(prevT); r.shadowMap.autoUpdate = prevSh;
  water.visible = true;
};

// Load Blender & Poly Haven Assets
const loader = new GLTFLoader();
const cache = new Map();
const solids = [];
async function loadModel(file) {
  if (!cache.has(file)) {
    cache.set(file, loader.loadAsync('./models/' + file + '?v=20261224_sc2').then(g => {
      g.scene.traverse(o => {
        if (!o.isMesh) return;
        o.castShadow = !file.startsWith('Foliage');
        o.receiveShadow = true;
        if (/^(Tree_|Foliage_)/.test(file)) {
          Object.assign(o.material, { transparent: false, depthWrite: true, alphaTest: 0.35, alphaToCoverage: true, side: THREE.DoubleSide });
        }
        applySongShader(o.material);
      });
      return g.scene;
    }));
  }
  return (await cache.get(file)).clone();
}

async function spawn(file, x, y, z, ry = 0, sc = 1, collide = false) {
  const root = await loadModel(file);
  root.position.set(x, y, z);
  root.rotation.y = ry;
  root.scale.setScalar(sc);
  scene.add(root);
  if (collide) {
    const b = new THREE.Box3().setFromObject(root, true);
    solids.push([b.min.x - 0.35, b.max.x + 0.35, b.min.z - 0.35, b.max.z + 0.35]);
  }
  return root;
}

const tasks = [
  spawn('Pavilion_WaterTeaHouse.glb', 4.5, 0, -1.5, 0, 1, true),
  spawn('Bridge_SongArch.glb', -2.2, 0, 2.2, 0, 1, false),
  // 6 Broadleaf Trees framing left & right banks + visible foreground
  spawn('Tree_Broadleaf_01.glb', 8.2, terrainY(8.2, -3.5) - 0.7, -3.5, 0.8, 0.82, true),
  spawn('Tree_Broadleaf_01.glb', 8.5, terrainY(8.5, 4.5) - 0.7, 4.5, -1.2, 0.75, true),
  spawn('Tree_Broadleaf_01.glb', -6.8, terrainY(-6.8, -4.2) - 0.7, -4.2, 2.1, 0.84, true),
  spawn('Tree_Broadleaf_01.glb', -9.5, terrainY(-9.5, 5.2) - 0.7, 5.2, 0.4, 0.78, true),
  spawn('Tree_Broadleaf_01.glb', -11.5, terrainY(-11.5, -9.5) - 0.7, -9.5, 1.4, 0.88, true),
  spawn('Tree_Broadleaf_01.glb', 11.2, terrainY(11.2, -9.8) - 0.7, -9.8, -0.6, 0.85, true),
  // 4 Boulders well clear of bridge & pavilion
  spawn('Rock_Boulder_01.glb', 1.8, terrainY(1.8, 4.4) - 0.1, 4.4, 0.4, 0.60, true),
  spawn('Rock_Boulder_01.glb', -7.8, terrainY(-7.8, -1.8) - 0.1, -1.8, 1.8, 0.65, true),
  spawn('Rock_Boulder_01.glb', 7.4, terrainY(7.4, -7.2) - 0.1, -7.2, 0.9, 0.55, true),
  spawn('Rock_Boulder_01.glb', -6.8, terrainY(-6.8, 6.5) - 0.1, 6.5, 2.4, 0.58, true),
];

// 68 Grass & Fern clusters along banks & foreground
let seed = 4201;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
for (let i = 0; i < 68; i++) {
  const z = -12 + rnd() * 22;
  const side = i % 2 === 0 ? 1 : -1;
  const x = channelX(z) + side * (3.2 + rnd() * 6.5);
  if (x > 1.0 && x < 8.0 && z > -4.8 && z < 1.8) continue; // skip pavilion footprint
  const f = i % 3 === 0 ? 'Foliage_Fern_01.glb' : 'Foliage_Grass_01.glb';
  tasks.push(spawn(f, x, terrainY(x, z) - 0.04, z, rnd() * 6.28, 0.55 + rnd() * 0.45, false));
}
await Promise.all(tasks);

const MODES = {
  gongbi: { ink: 0.42, fog: 0.016, fogCol: 0xd8e0d4, sunInt: 2.2, sunCol: 0xffe9c2, hemiInt: 1.35, lan: 2.8, bloom: 0.26 },
  pbr:    { ink: 0.06, fog: 0.012, fogCol: 0xdce4e0, sunInt: 2.5, sunCol: 0xfff2dc, hemiInt: 1.25, lan: 2.2, bloom: 0.20 },
  dusk:   { ink: 0.22, fog: 0.020, fogCol: 0x4b5862, sunInt: 1.1, sunCol: 0xff9b54, hemiInt: 0.65, lan: 4.8, bloom: 0.42 },
};
function applyMode(name) {
  const m = MODES[name]; if (!m) return;
  inkUniform.value = m.ink;
  scene.fog.density = m.fog;
  scene.fog.color.setHex(m.fogCol);
  waterUniforms.uFogColor.value.setHex(m.fogCol);
  sun.intensity = m.sunInt; sun.color.setHex(m.sunCol);
  hemi.intensity = m.hemiInt;
  lanternLights.forEach(l => l.intensity = m.lan);
  bloomPass.strength = m.bloom;
  document.getElementById('d-ink').value = Math.round(m.ink * 100);
  document.getElementById('d-ink-v').textContent = Math.round(m.ink * 100) + '%';
  document.getElementById('d-fog').value = Math.round(m.fog * 1000);
  document.getElementById('d-fog-v').textContent = m.fog.toFixed(3);
  document.getElementById('d-lan').value = Math.round(m.lan * 10);
  document.getElementById('d-lan-v').textContent = m.lan.toFixed(1);
  document.getElementById('d-blm').value = Math.round(m.bloom * 100);
  document.getElementById('d-blm-v').textContent = m.bloom.toFixed(2);
}
applyMode('gongbi');

let freeRoam = false, yaw = 0.65, pitch = -0.12, drag = null;
const keys = new Set();
const playerPos = new THREE.Vector3(-7.5, 1.65, 2.2);

function groundY(x, z) {
  const bx = x + 2.2, bz = z - 2.2;
  if (Math.abs(bx) <= 4.2 && Math.abs(bz) <= 1.15) return 1.05 * Math.cos((bx / 8.4) * Math.PI);
  return Math.max(0, terrainY(x, z));
}
function isBlocked(x, z) {
  if (x < -14 || x > 14 || Math.abs(z) > 14) return true;
  const onBridge = Math.abs(x + 2.2) <= 4.2 && Math.abs(z - 2.2) <= 1.05;
  if (!onBridge && Math.abs(x - channelX(z)) < 2.6) return true;
  return solids.some(([x0, x1, z0, z1]) => x > x0 && x < x1 && z > z0 && z < z1);
}

document.getElementById('styles').onclick = e => {
  const m = e.target.dataset.mode; if (!m) return;
  document.querySelector('#styles .active')?.classList.remove('active');
  e.target.classList.add('active');
  applyMode(m);
};
const camBtn = document.getElementById('cam-btn'), hint = document.getElementById('hint');
camBtn.onclick = () => {
  freeRoam = !freeRoam;
  camBtn.classList.toggle('active', freeRoam);
  camBtn.textContent = freeRoam ? '返回赏景' : '自由漫游';
  hint.textContent = freeRoam ? 'WASD 移动 · 鼠标拖拽环顾 · F2 调参' : '电影赏景中 · 点击右上角「自由漫游」可用 WASD 与鼠标环顾';
  if (freeRoam) { camera.position.copy(playerPos); camera.rotation.set(pitch, yaw, 0, 'YXZ'); }
};
const dbgPanel = document.getElementById('debug-panel'), dbgBtn = document.getElementById('dbg-btn');
const toggleDbg = () => { dbgPanel.hidden = !dbgPanel.hidden; dbgBtn.classList.toggle('active', !dbgPanel.hidden); };
dbgBtn.onclick = toggleDbg;
window.addEventListener('keydown', e => {
  if (e.code === 'F2') { e.preventDefault(); toggleDbg(); }
  keys.add(e.code);
});
window.addEventListener('keyup', e => keys.delete(e.code));

document.getElementById('d-ink').oninput = e => { inkUniform.value = +e.target.value / 100; document.getElementById('d-ink-v').textContent = e.target.value + '%'; };
document.getElementById('d-fog').oninput = e => { scene.fog.density = +e.target.value / 1000; document.getElementById('d-fog-v').textContent = scene.fog.density.toFixed(3); };
document.getElementById('d-lan').oninput = e => { const v = +e.target.value / 10; lanternLights.forEach(l => l.intensity = v); document.getElementById('d-lan-v').textContent = v.toFixed(1); };
document.getElementById('d-blm').oninput = e => { bloomPass.strength = +e.target.value / 100; document.getElementById('d-blm-v').textContent = bloomPass.strength.toFixed(2); };
document.getElementById('dbg-reset').onclick = () => applyMode(document.querySelector('#styles .active')?.dataset.mode || 'gongbi');

canvas.addEventListener('pointerdown', e => { if (freeRoam) drag = { x: e.clientX, y: e.clientY }; });
window.addEventListener('pointermove', e => {
  if (!freeRoam || !drag) return;
  yaw -= (e.clientX - drag.x) * 0.003;
  pitch = THREE.MathUtils.clamp(pitch - (e.clientY - drag.y) * 0.003, -1.2, 1.2);
  drag = { x: e.clientX, y: e.clientY };
});
window.addEventListener('pointerup', () => drag = null);
window.addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight);
});

let last = performance.now();
function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  waterUniforms.uTime.value = now / 1000;

  if (freeRoam) {
    const f = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
    const r = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
    const spd = 3.6 * dt;
    const dx = (-Math.sin(yaw) * f + Math.cos(yaw) * r) * spd;
    const dz = (-Math.cos(yaw) * f - Math.sin(yaw) * r) * spd;
    if (!isBlocked(playerPos.x + dx, playerPos.z)) playerPos.x += dx;
    if (!isBlocked(playerPos.x, playerPos.z + dz)) playerPos.z += dz;
    playerPos.y = groundY(playerPos.x, playerPos.z) + 1.65;
    camera.position.copy(playerPos); camera.rotation.set(pitch, yaw, 0, 'YXZ');
  } else {
    const t = now * 0.00014;
    camera.position.set(-5.8 + Math.sin(t) * 3.2, 3.3 + Math.cos(t * 0.7) * 0.3, -10.5 + Math.cos(t) * 1.6);
    camera.lookAt(1.4, 1.4, -0.2);
  }
  skyDome.position.set(camera.position.x, 0, camera.position.z);
  composer.render();
}
requestAnimationFrame(animate);
