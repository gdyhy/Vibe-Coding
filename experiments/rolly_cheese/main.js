import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { COURSE_PLATFORMS, DEFAULT_PHYSICS, EDITOR_CATALOG, STAGES, WHEEL_PRESETS, WORLDS } from './levels.js';
import { RollyPhysics } from './physics.js';
import { createRollyMouse, createWheelMesh, createWorldView } from './models.js';
import { WorldEditor } from './editor.js';
import { sound } from './audio.js';

const byId = id => document.getElementById(id);
const canvas = byId('canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const goldenHour = {
  fog: new THREE.Color(0xd6e4f0), density: .0014, key: new THREE.Color(0xffe1a8), intensity: 2.35,
  sky: new THREE.Color(0xd9ecff), ground: new THREE.Color(0xf2cfa8), fill: .95, reflections: .65
};
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9bc4e8);
scene.fog = new THREE.FogExp2(goldenHour.fog, goldenHour.density);
const camera = new THREE.PerspectiveCamera(53, innerWidth / innerHeight, 0.08, 700);
const composer = new EffectComposer(renderer);
// The scene pass renders offscreen, so canvas antialiasing alone misses its edges.
for (const target of [composer.renderTarget1, composer.renderTarget2]) {
  target.samples = Math.min(2, renderer.capabilities.maxSamples);
}
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.32, 0.5, 0.80));
composer.addPass(new OutputPass());

// Bake a warm ceiling softbox, a window and cool fill into one reflection map.
function studioLighting() {
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x737992);
  const shape = new THREE.PlaneGeometry();
  function panel(x, y, z, width, height, color, intensity) {
    const mat = new THREE.MeshBasicMaterial({ color });
    mat.color.multiplyScalar(intensity);
    const mesh = new THREE.Mesh(shape, mat);
    mesh.position.set(x, y, z);
    mesh.scale.set(width, height, 1);
    mesh.lookAt(0, 0, 0);
    room.add(mesh);
  }
  panel(0, 6, 0, 11, 10, 0xffe7bb, 2.5);
  panel(-6, 2, 2, 5, 8, 0xffc185, 4);
  panel(6, 1, -4, 7, 6, 0xbadfff, 3);
  panel(0, -5, 0, 18, 18, 0x4d3642, 1);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, 0.05).texture;
  scene.environmentIntensity = goldenHour.reflections;
  pmrem.dispose();
  shape.dispose();
  for (const mesh of room.children) mesh.material.dispose();
}
studioLighting();
const sun = new THREE.DirectionalLight(goldenHour.key, goldenHour.intensity);
const hemisphere = new THREE.HemisphereLight(goldenHour.sky, goldenHour.ground, goldenHour.fill);
sun.castShadow = true;
sun.shadow.mapSize.set(1536, 1536);
Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 60 });
sun.shadow.normalBias = 0.018;
sun.shadow.camera.updateProjectionMatrix();
scene.add(sun, sun.target, hemisphere);

function updateLighting() {
  // Golden-Hour sky & lighting stay consistent across all 5 sky-cloud stages.
}

const physics = new RollyPhysics(WORLDS.sewer.platforms, DEFAULT_PHYSICS);
const cfg = physics.config;
let currentWorldKey = 'sewer';
let env = createWorldView(scene, currentWorldKey, physics.platforms);

function applyWorldTheme(theme, mist = 0.18) {
  if (theme === 'dark') {
    scene.background = new THREE.Color(0x161210);
    scene.fog = new THREE.FogExp2(0x1e1612, 0.012 * (0.4 + mist));
    sun.intensity = 1.25;
    hemisphere.intensity = 0.55;
  } else if (theme === 'soft') {
    scene.background = new THREE.Color(0x4c5869);
    scene.fog = new THREE.FogExp2(0x647082, 0.005 * (0.4 + mist));
    sun.intensity = 1.7;
    hemisphere.intensity = 0.85;
  } else {
    scene.background = new THREE.Color(0x9bc4e8);
    scene.fog = new THREE.FogExp2(0xd6e4f0, 0.0014 * (0.5 + mist * 2));
    sun.intensity = 2.35;
    hemisphere.intensity = 0.95;
  }
}

const editor = new WorldEditor({
  scene,
  camera,
  canvas,
  onRebuild(platforms) {
    physics.setPlatforms(platforms);
    env.dispose();
    env = createWorldView(scene, currentWorldKey, physics.platforms);
    editor.surfaces = env.surfaces;
    editor.platformMeshes = env.platformMeshes;
    collectCheckpointColors();
    syncFlags();
    byId('ed-count').textContent = platforms.length;
  },
  onThemeChange(theme, mist) { applyWorldTheme(theme, mist); },
  onRideFromHere(pos) {
    toggleBuildMode(false);
    physics.pos.x = pos[0];
    physics.pos.y = pos[1] + physics.wheel.radius;
    physics.pos.z = pos[2];
    physics.vel.x = physics.vel.y = physics.vel.z = 0;
    recenter();
  },
  onExit() { toggleBuildMode(false); }
});
// The environment API can light flags but cannot clear them. Remember each
// checkpoint's original colors for restarts and backward warps.
const checkpointColors = new Map();
function collectCheckpointColors() {
  checkpointColors.clear();
  for (const platform of physics.platforms) {
    if (!platform.checkpoint) continue;
    scene.getObjectByName(platform.id)?.traverse(({ material }) => {
      if (material?.emissive && !checkpointColors.has(material)) {
        checkpointColors.set(material, { color: material.color.clone(), glow: material.emissive.clone() });
      }
    });
  }
}
collectCheckpointColors();
function syncFlags() {
  for (const [material, initial] of checkpointColors) {
    material.color.copy(initial.color);
    material.emissive.copy(initial.glow);
  }
  for (const id of physics.activatedCheckpoints) env.activateCheckpoint(id);
}
const player = new THREE.Group();
const wheelMesh = new THREE.Group(); // Compress in player coordinates, independent of roll.
const rolly = createRollyMouse();
player.add(wheelMesh, rolly.root);
scene.add(player);

function createContactShadow() {
  const texture = document.createElement('canvas');
  texture.width = texture.height = 128;
  const ctx = texture.getContext('2d');
  const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  gradient.addColorStop(0, 'rgba(0,0,0,1)');
  gradient.addColorStop(.45, 'rgba(0,0,0,.5)');
  gradient.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 128, 128);
  const disc = new THREE.Mesh(new THREE.CircleGeometry(1, 40), new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(texture), transparent: true, depthWrite: false
  }));
  scene.add(disc);
  const ray = new THREE.Raycaster();
  ray.ray.direction.set(0, -1, 0);
  ray.far = 6;
  const hits = [];
  return ({ x, y, z }, radius) => {
    // Only test solid course surfaces, excluding flags, steam and trim.
    const bottom = y - radius;
    ray.ray.origin.set(x, bottom + .05, z);
    hits.length = 0;
    ray.intersectObjects(env.surfaces, false, hits);
    // Face normals are local, so even on rotated ramps only the top is +Y.
    const hit = hits.find(h => h.face.normal.y > .99);
    disc.visible = !!hit;
    if (!hit) return;
    const height = Math.max(0, bottom - hit.point.y);
    disc.position.copy(hit.point);
    disc.position.y += .008;
    disc.rotation.x = hit.object.parent.rotation.x - Math.PI / 2;
    const size = radius * (1 + .23 * height);
    disc.scale.set(size, size * 1.18, 1);
    disc.material.opacity = .62 * Math.exp(-.88 * height);
  };
}
const updateContactShadow = createContactShadow();
const wheelCache = new Map();
const wheelButtons = [...document.querySelectorAll('.wheel-btn')];

function getWheel(key) {
  if (wheelCache.has(key)) return wheelCache.get(key);
  const model = createWheelMesh(key);
  const bounds = new THREE.Box3().setFromObject(model);
  const height = bounds.max.y - bounds.min.y;
  if (height > 0) model.scale.multiplyScalar(2 * WHEEL_PRESETS[key].radius / height);
  wheelCache.set(key, model);
  return model;
}

function swapWheel(key) {
  physics.setWheel(key);
  wheelMesh.clear();
  wheelMesh.add(getWheel(key));
  for (const button of wheelButtons) {
    const selected = button.dataset.wheel === key;
    button.classList.toggle('active', selected);
    button.setAttribute('aria-pressed', selected);
  }
}

for (const button of wheelButtons) {
  const key = button.dataset.wheel;
  button.title = WHEEL_PRESETS[key].name + ' · ' + WHEEL_PRESETS[key].desc;
  button.onclick = () => swapWheel(key);
}
swapWheel('cheese');

// Fixed particle pool keeps rapid retries and steam launches allocation-free.
const crumbShape = new THREE.IcosahedronGeometry(0.066, 0);
const particles = Array.from({ length: 36 }, () => {
  const mesh = new THREE.Mesh(crumbShape, new THREE.MeshBasicMaterial());
  mesh.visible = false;
  scene.add(mesh);
  return { mesh, velocity: new THREE.Vector3(), life: 0 };
});
let nextParticle = 0;
function burst(count, color, spread) {
  const { x, y, z } = physics.pos;
  for (let i = 0; i < count; ++i) {
    const p = particles[nextParticle++ % particles.length];
    p.mesh.visible = true;
    p.mesh.material.color.setHex(color);
    p.mesh.position.set(x, y - physics.wheel.radius, z);
    p.velocity.set(Math.random() - 0.5, Math.random() + 0.28, Math.random() - 0.5).multiplyScalar(spread);
    p.life = 0.32 + Math.random() * 0.19;
  }
}

const debug = byId('debug-panel');
const toast = byId('toast');
let toastTimer;
function notify(message) {
  toast.textContent = message;
  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 1700);
}

function toggleDebug(open = debug.hidden) {
  debug.hidden = !open;
  byId('btn-debug').setAttribute('aria-expanded', open);
}

function toggleMute() {
  sound.setMuted(!sound.muted);
  byId('btn-mute').textContent = sound.muted ? '音效关' : '音效开';
  byId('btn-mute').setAttribute('aria-pressed', sound.muted);
}

let running = false;
let snapCamera = true;
let yaw = 0;
let pitch = 0;
let accumulator = 0;
let lastTime = 0;
const keys = new Set();
let jumpPressed = false;
let jumpReleased = false;
let spinClick = false;
let pointerDownPos = null;
function clearInput() {
  keys.clear();
  jumpPressed = jumpReleased = spinClick = false;
  physics.cancelCharge();
  sound.updateChargeLoop(0, false);
  sound.updateRollLoop(0, false);
}

function recenter() {
  clearInput();
  snapCamera = true;
  yaw = pitch = 0;
  for (const p of particles) p.mesh.visible = false;
}

function switchWorld(key) {
  const base = WORLDS[key];
  if (!base) return;
  currentWorldKey = key;
  const saved = editor.loadLocal(key);
  const worldCopy = { ...base, platforms: saved ?? JSON.parse(JSON.stringify(base.platforms)) };
  physics.loadWorld(worldCopy);
  env.dispose();
  env = createWorldView(scene, key, physics.platforms);
  applyWorldTheme(base.theme, base.mist);
  swapWheel(physics.wheelKey);
  collectCheckpointColors();
  syncFlags();
  recenter();
  for (const btn of document.querySelectorAll('.world-btn')) {
    btn.classList.toggle('active', btn.dataset.world === key);
  }
  byId('ed-world-name').textContent = base.name;
  byId('ed-count').textContent = physics.platforms.length;
  byId('ed-mist').value = base.mist;
  if (editor.active) editor.setWorld(key, physics.platforms, env.surfaces, env.platformMeshes);
}

function toggleBuildMode(open = !editor.active) {
  if (open) {
    clearInput();
    byId('hud').hidden = true;
    byId('editor-ui').hidden = false;
    editor.enter(physics.platforms, env.surfaces, env.platformMeshes);
    byId('ed-count').textContent = physics.platforms.length;
  } else {
    editor.exit();
    byId('editor-ui').hidden = true;
    byId('hud').hidden = false;
    recenter();
  }
}

for (const btn of document.querySelectorAll('.world-btn')) {
  btn.onclick = () => switchWorld(btn.dataset.world);
}
for (const item of EDITOR_CATALOG) {
  const b = document.createElement('button');
  b.textContent = '+ ' + item.name;
  b.onclick = () => editor.spawnProp(item.key);
  byId('ed-catalog').append(b);
}
byId('btn-build').onclick = () => toggleBuildMode(true);
byId('ed-ride').onclick = () => toggleBuildMode(false);
byId('ed-undo').onclick = () => editor.undo();
byId('ed-redo').onclick = () => editor.redo();
byId('ed-snap').onclick = () => { editor.snap = !editor.snap; byId('ed-snap').classList.toggle('active', editor.snap); };
byId('ed-grid').onclick = () => { editor.showGrid = !editor.showGrid; editor.grid.visible = editor.showGrid; byId('ed-grid').classList.toggle('active', editor.showGrid); };
byId('ed-reset').onclick = () => { editor.clearLocal(currentWorldKey); switchWorld(currentWorldKey); notify('已重置当前地图'); };
byId('ed-ride-here').onclick = () => editor.handleKeyDown({ code: 'KeyN' });
for (const b of document.querySelectorAll('.ed-themes button')) {
  b.onclick = () => applyWorldTheme(b.dataset.theme, Number(byId('ed-mist').value));
}
byId('ed-mist').oninput = e => applyWorldTheme(WORLDS[currentWorldKey].theme, Number(e.target.value));

function start() {
  if (running) return;
  sound.ensureCtx();
  switchWorld(currentWorldKey);
  byId('intro-modal').hidden = byId('victory-modal').hidden = true;
  byId('hud').hidden = false;
  toast.classList.remove('show');
  running = true;
  lastTime = performance.now();
  accumulator = 0;
  requestAnimationFrame(animate);
}

byId('btn-start').onclick = start;
byId('btn-restart').onclick = start;
byId('btn-debug').onclick = () => toggleDebug();
byId('close-debug').onclick = () => toggleDebug(false);
byId('btn-mute').onclick = toggleMute;
byId('btn-respawn').onclick = () => {
  physics.resetToCheckpoint();
  recenter();
  notify(cfg.noCheckpointMode ? '已回到起点' : '已回到存档点');
};

const callbacks = {
  onJump(ratio) {
    sound.playJump(ratio);
    burst(5 + Math.round(6 * ratio), 0xffcb4c, 2.4 + ratio);
  },
  onLand(intensity) {
    sound.playLand(intensity);
    burst(5, 0xffdf93, 2.1);
  },
  onBoost() {
    sound.playBoost();
    burst(16, 0x87edff, 4.5);
    notify('蒸汽喷射！');
  },
  onCheckpoint(id) {
    env.activateCheckpoint(id);
    sound.playCheckpoint();
    notify('已激活存档点 ' + id);
  },
  onFall(reason) {
    sound.playFall();
    recenter();
    notify(reason === 'balance' ? '失去平衡！按 Shift 稳住' : '掉下去了，再试一次！');
  },
  onVictory() {
    running = false;
    clearInput();
    sound.playVictory();
    toggleDebug(false);
    byId('hud').hidden = true;
    byId('vic-time').textContent = physics.time.toFixed(1) + ' s';
    byId('vic-falls').textContent = physics.falls;
    byId('victory-modal').hidden = false;
  }
};

// Inputs stay latched until a physics tick consumes them, including a tap between frames.
window.addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (!running) {
    if (e.code === 'Enter' && !e.repeat) {
      e.preventDefault();
      start();
    }
    return;
  }
  if (editor.active) {
    if (editor.handleKeyDown(e)) e.preventDefault();
    return;
  }
  if (e.target instanceof HTMLInputElement &&
      (e.code.startsWith('Arrow') || (e.code === 'Space' && e.target.type === 'checkbox'))) return;
  if (e.code === 'Space' || e.code === 'Tab' || e.code === 'F2' || e.code.startsWith('Arrow')) e.preventDefault();
  if (e.repeat) return;
  keys.add(e.code);
  if (e.code === 'Space') jumpPressed = true;
  if (e.code === 'KeyB') toggleBuildMode(true);
  if (e.code === 'KeyR') byId('btn-respawn').click();
  if (e.code === 'KeyM') toggleMute();
  if (e.code === 'Tab' || e.code === 'F2') toggleDebug();
  if (e.code === 'Escape') toggleDebug(false);
  if (/^Digit[1-5]$/.test(e.code)) swapWheel(wheelButtons[Number(e.code.at(-1)) - 1].dataset.wheel);
});
window.addEventListener('keyup', e => {
  if (editor.active) { editor.handleKeyUp(e); return; }
  if (keys.delete(e.code) && e.code === 'Space') jumpReleased = true;
});
window.addEventListener('blur', clearInput);
document.addEventListener('visibilitychange', () => {
  clearInput();
  lastTime = performance.now();
});

canvas.onpointerdown = e => {
  if (editor.active) return;
  pointerDownPos = { x: e.clientX, y: e.clientY };
  canvas.setPointerCapture(e.pointerId);
};
canvas.onpointermove = e => {
  if (editor.active || !canvas.hasPointerCapture(e.pointerId)) return;
  yaw -= e.movementX * 0.005;
  pitch = THREE.MathUtils.clamp(pitch + e.movementY * 0.015, -2, 6);
};
canvas.onpointerup = e => {
  if (editor.active || !pointerDownPos) return;
  const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
  pointerDownPos = null;
  if (dist < 6 && !physics.grounded) spinClick = true;
};
canvas.onwheel = e => {
  if (editor.active) return;
  cfg.camDistance = THREE.MathUtils.clamp(cfg.camDistance + e.deltaY * 0.005, 4, 16);
  syncSettings();
};

// The panel derives its values from the exact same config used by the simulation.
const sliders = [];
function addSlider(tab, id, name, key, min, max, step) {
  const label = document.createElement('label');
  const range = document.createElement('input');
  const output = document.createElement('output');
  Object.assign(range, { id: 'cfg-' + id, type: 'range', min, max, step });
  output.id = range.id + '-v';
  output.htmlFor.add(range.id);
  label.append(name, range, output);
  byId('pane-' + tab).append(label);
  range.oninput = () => {
    cfg[key] = range.valueAsNumber;
    syncSettings();
  };
  sliders.push({ range, output, key });
}
addSlider('physics', 'gravity', '重力', 'gravity', 12, 40, 0.5);
addSlider('physics', 'accel', '加速度', 'accelScale', 0.5, 2, 0.05);
addSlider('physics', 'speed', '极速', 'maxSpeedScale', 0.5, 2, 0.05);
addSlider('physics', 'grip', '抓地力', 'gripScale', 0.3, 2, 0.05);
addSlider('physics', 'turn', '转向', 'turnScale', 0.3, 2, 0.05);
addSlider('balance', 'minjump', '轻跳力度', 'minJumpScale', 0.5, 1.5, 0.05);
addSlider('balance', 'maxjump', '跳跃倍率', 'maxJumpScale', 0.6, 1.6, 0.05);
addSlider('balance', 'charge', '蓄力时间', 'chargeTimeScale', 0.3, 2, 0.05);
addSlider('balance', 'balance', '失衡灵敏度', 'balanceSensitivity', 0.2, 2.5, 0.1);
addSlider('camera', 'camdist', '视距', 'camDistance', 4, 16, 0.1);
addSlider('camera', 'camheight', '高度', 'camHeight', 1, 9, 0.1);
addSlider('camera', 'camfollow', '跟随速度', 'camFollowSpeed', 1, 15, 0.1);
const hardcore = byId('cfg-hardcore');
const noCheckpoint = byId('cfg-nocp');
hardcore.onchange = () => { cfg.hardcoreBalance = hardcore.checked; };
noCheckpoint.onchange = () => { cfg.noCheckpointMode = noCheckpoint.checked; };
function syncSettings() {
  for (const { range, output, key } of sliders) {
    range.value = cfg[key];
    output.value = DEFAULT_PHYSICS[key] === 1 ? cfg[key].toFixed(2) + '×' : cfg[key].toFixed(1);
  }
  hardcore.checked = cfg.hardcoreBalance;
  noCheckpoint.checked = cfg.noCheckpointMode;
}
syncSettings();
byId('cfg-reset-all').onclick = () => {
  Object.assign(cfg, DEFAULT_PHYSICS);
  yaw = pitch = 0;
  syncSettings();
  notify('已恢复默认参数');
};
const tabs = document.querySelectorAll('.dbg-tab');
for (const tab of tabs) {
  tab.onclick = () => {
    for (const t of tabs) {
      t.classList.toggle('active', t === tab);
      byId('pane-' + t.dataset.tab).hidden = t !== tab;
    }
  };
}
for (const stage of STAGES) {
  const button = document.createElement('button');
  button.textContent = stage.name;
  button.onclick = () => {
    physics.warpToStage(stage.id);
    recenter();
    syncFlags();
    notify(stage.name);
  };
  byId('warps').append(button);
}

function updateHud(speed) {
  const stage = STAGES[Math.min(STAGES.length - 1, Math.max(0, physics.currentStage - 1))];
  byId('stage-id').textContent = String(physics.currentStage).padStart(2, '0');
  byId('hud-stage').textContent = physics.worldId === 'sky' ? stage.name.split(' · ').at(-1) : WORLDS[physics.worldId].name.split(' · ').at(-1);
  const goalPlat = physics.platforms.find(p => p.goal);
  const gZ = goalPlat ? goalPlat.pos[2] : -46;
  byId('hud-prog').textContent = THREE.MathUtils.clamp(Math.round(physics.pos.z / gZ * 100), 0, 100) + '%';
  byId('hud-speed').textContent = speed.toFixed(1) + ' m/s';
  byId('hud-falls').textContent = physics.falls;
  byId('hud-time').textContent = physics.time.toFixed(1) + ' s';
  const tiltScale = 19 / Math.max(1, Math.hypot(physics.tiltX, physics.tiltZ));
  byId('tilt-dot').style.transform = `translate(${-physics.tiltZ * tiltScale}px, ${physics.tiltX * tiltScale}px)`;
  if (!debug.hidden) {
    byId('tel-speed').textContent = Math.round(speed * 100) + ' cm/s';
    byId('tel-tilt').textContent = Math.round(Math.hypot(physics.tiltX, physics.tiltZ) * 35) + '°';
    byId('tel-charge').textContent = Math.round(physics.chargeRatio * 100) + '%';
    for (const button of byId('warps').children) button.classList.toggle('active', button.textContent === stage.name);
  }
}

const camTarget = new THREE.Vector3();
let rooftopView = 0;
function draw(frameDt, input) {
  const { pos, vel, wheel } = physics;
  const speed = Math.hypot(vel.x, vel.z);
  const steer = Number(input.left) - Number(input.right);
  sound.updateRollLoop(speed, physics.grounded, physics.wheelKey);
  sound.updateChargeLoop(physics.chargeRatio, physics.isCharging);
  env.update(frameDt, physics.time);
  updateContactShadow(pos, wheel.radius);
  player.position.set(pos.x, pos.y, pos.z);
  player.rotation.y = physics.heading;
  wheelMesh.children[0].rotation.x = physics.rollAngle;
  wheelMesh.rotation.z = physics.slideVisual * (Math.PI / 2);
  wheelMesh.scale.set(1, 1, 1);
  const hw = wheel.halfWidth ?? 0.22;
  wheelMesh.position.y = -physics.slideVisual * (wheel.radius - hw);
  rolly.root.position.y = THREE.MathUtils.lerp(wheel.radius, 2 * hw - wheel.radius, physics.slideVisual);
  rolly.update(frameDt, speed, steer, physics.tiltX, physics.tiltZ, physics.grounded, physics.chargeRatio, physics.sliding, input.leftFoot, input.rightFoot);
  for (const p of particles) {
    if (!p.mesh.visible) continue;
    p.life -= frameDt;
    p.mesh.visible = p.life > 0;
    p.velocity.y -= 12 * frameDt;
    p.mesh.position.addScaledVector(p.velocity, frameDt);
    p.mesh.scale.setScalar(Math.max(0, p.life * 2.4));
  }

  sun.position.set(pos.x - 20, pos.y + 16, pos.z + 12);
  sun.target.position.copy(player.position);
  // Ease the view upward and back to fit the halo above the steps while
  // keeping the wheel clear of the charge meter. Preserve manual orbit/zoom.
  rooftopView = THREE.MathUtils.lerp(rooftopView, physics.currentStage === 5 ? 1 : 0,
    snapCamera ? 1 : 1 - Math.exp(-5 * frameDt));
  const far = 700;
  const fov = 53 + 8 * rooftopView;
  if (camera.far !== far || Math.abs(camera.fov - fov) > .001) {
    camera.far = far;
    camera.fov = fov;
    camera.updateProjectionMatrix();
  }
  const angle = physics.heading + yaw + 0.21;
  const distance = cfg.camDistance + 2.3 * rooftopView;
  camTarget.set(pos.x + Math.sin(angle) * distance, pos.y + cfg.camHeight + pitch,
    pos.z + Math.cos(angle) * distance);
  camera.position.lerp(camTarget, snapCamera ? 1 : 1 - Math.exp(-cfg.camFollowSpeed * frameDt));
  camera.lookAt(pos.x - Math.sin(physics.heading) * 1.3, pos.y + .65 + 1.4 * rooftopView,
    pos.z - Math.cos(physics.heading) * 1.3);
  snapCamera = false;
  updateHud(speed);
  composer.render(frameDt);
}

const STEP = 1 / 120;
function animate(now) {
  const frameDt = THREE.MathUtils.clamp((now - lastTime) / 1000, 0, 0.1);
  lastTime = now;
  accumulator += frameDt;
  if (editor.active) {
    editor.update(frameDt);
    env.update(frameDt, physics.time);
    composer.render(frameDt);
    if (running) requestAnimationFrame(animate);
    return;
  }
  const input = {
    leftFoot: keys.has('KeyQ') || keys.has('KeyA') || keys.has('ArrowLeft'),
    rightFoot: keys.has('KeyE') || keys.has('KeyD') || keys.has('ArrowRight'),
    forward: keys.has('KeyW') || keys.has('ArrowUp'),
    backward: keys.has('KeyS') || keys.has('ArrowDown'),
    left: keys.has('KeyQ') || keys.has('KeyA') || keys.has('ArrowLeft'),
    right: keys.has('KeyE') || keys.has('KeyD') || keys.has('ArrowRight'),
    brake: keys.has('KeyS') || keys.has('ShiftLeft') || keys.has('ShiftRight')
  };
  while (accumulator >= STEP && running) {
    input.jumpHeld = keys.has('Space');
    input.jumpPressed = jumpPressed;
    input.jumpReleased = jumpReleased;
    input.spinClick = spinClick;
    jumpPressed = jumpReleased = spinClick = false;
    physics.step(STEP, input, physics.time + STEP, callbacks);
    accumulator -= STEP;
  }
  draw(frameDt, input);
  if (running) requestAnimationFrame(animate);
}

window.addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  composer.setSize(innerWidth, innerHeight);
});
byId('btn-start').textContent = '开始滚动';
byId('btn-start').disabled = false;
