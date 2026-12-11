/**
 * 《清明上河图》1:1 第一人称三维漫游主入口
 * 集成电影级 PBR + IBL + GLSL 水面 + EffectComposer (UnrealBloomPass) 后处理
 */
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { SongSoundscape } from './audio.js';
import { CollisionWorld } from './collision.js';
import { GrassSystem } from './grassSystem.js';
import { NpcManager } from './npcs.js';
import { FirstPersonController } from './playerController.js';
import { LIGHTING_PRESETS, SceneBuilder } from './sceneBuilder.js';
import { getZoneName } from './terrain.js';
import {
  HISTORICAL_NPCS,
  SEALS,
  TOUR_BOOKMARKS,
  buildWorldPlacements,
} from './worldData.js';

const canvas = document.getElementById('canvas3d');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.04;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();

// 严格保证 camera.near (0.08) << PLAYER_RADIUS (0.45)，同时设 far=650 防止全景天穹被远裁面切出半圆
const camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.08, 650);

// 后处理管线: 场景渲染 -> 柔和电影 Bloom -> 色调映射输出
let composer = null;
let bloomPass = null;
try {
  composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  bloomPass = new UnrealBloomPass(
    new THREE.Vector2(window.innerWidth, window.innerHeight),
    0.16,
    0.45,
    0.90
  );
  composer.addPass(bloomPass);
  composer.addPass(new OutputPass());
} catch (err) {
  console.warn('EffectComposer 初始化回退基础渲染:', err);
  composer = null;
}

const sceneBuilder = new SceneBuilder(scene, renderer);
const collisionWorld = new CollisionWorld();
const grassSystem = new GrassSystem(scene);
const soundscape = new SongSoundscape();
const npcManager = new NpcManager(scene, sceneBuilder);
const controller = new FirstPersonController(camera, canvas, collisionWorld, {
  onStep: (material) => soundscape.playFootstep(material),
  onPointerLockChange: (modeEnabled, isLocked) => {
    lookModeLabel.textContent = modeEnabled ? (isLocked ? '锁鼠沉浸' : '点击锁定') : '自由拖拽';
    crosshairEl.classList.toggle('hidden', !modeEnabled);
  },
});

// UI DOM 引用
const introOverlay = document.getElementById('intro-overlay');
const loadingStatus = document.getElementById('loading-status');
const btnEnter = document.getElementById('btn-enter');
const hudTop = document.getElementById('hud-top');
const controlsHint = document.getElementById('controls-hint');
const zoneIndicator = document.getElementById('zone-indicator');
const minimapStrip = document.getElementById('minimap-strip');
const minimapPlayer = document.getElementById('minimap-player');
const lightingLabel = document.getElementById('lighting-label');
const lookModeLabel = document.getElementById('lookmode-label');
const audioLabel = document.getElementById('audio-label');
const crosshairEl = document.getElementById('crosshair');
const interactPrompt = document.getElementById('interact-prompt');
const interactText = document.getElementById('interact-text');
const dialogueBox = document.getElementById('dialogue-box');
const dialogueName = document.getElementById('dialogue-name');
const dialogueTitle = document.getElementById('dialogue-title');
const dialogueText = document.getElementById('dialogue-text');
const dialogueOptions = document.getElementById('dialogue-options');
const sealCountEl = document.getElementById('seal-count');
const sealToast = document.getElementById('seal-toast');
const sealModal = document.getElementById('seal-modal');
const sealGrid = document.getElementById('seal-grid');
const btnDebug = document.getElementById('btn-debug');

const unlockedSeals = new Set();
const LIGHTING_ORDER = ['noon', 'morning', 'dusk'];
let lightingIdx = 0;
let debugCollidersVisible = false;
let activeDialogueNpc = null;
let entered = false;

// 构建顶部五段长卷书签节点 (按古画传统自右向左展开: 东郊在右, 孙羊正店在左)
const bookmarkButtons = [];
for (const bm of [...TOUR_BOOKMARKS].reverse()) {
  const btn = document.createElement('button');
  btn.className = 'minimap-node';
  btn.textContent = bm.name;
  btn.title = bm.subtitle;
  btn.addEventListener('click', () => {
    closeDialogue();
    controller.teleport(bm.x, bm.z, bm.yaw);
    soundscape.unlock();
  });
  minimapStrip.appendChild(btn);
  bookmarkButtons.push({ bm, btn });
}

function showSealToast(title) {
  sealToast.textContent = `已集得风物印章：「${title}」`;
  sealToast.classList.remove('hidden');
  clearTimeout(showSealToast._timer);
  showSealToast._timer = setTimeout(() => {
    sealToast.classList.add('hidden');
  }, 3200);
}

function unlockSeal(sealId) {
  if (!sealId || unlockedSeals.has(sealId)) return;
  const def = SEALS.find((s) => s.id === sealId);
  if (!def) return;
  unlockedSeals.add(sealId);
  sealCountEl.textContent = String(unlockedSeals.size);
  showSealToast(def.title);
  renderSealModal();
}

function renderSealModal() {
  sealGrid.innerHTML = '';
  for (const s of SEALS) {
    const ok = unlockedSeals.has(s.id);
    const card = document.createElement('div');
    card.className = `seal-card ${ok ? 'unlocked' : ''}`;
    card.innerHTML = `
      <div class="seal-square">${ok ? s.title.slice(0, 2) + '<br/>' + s.title.slice(2) : '未印'}</div>
      <div><strong>${s.title}</strong></div>
      <div style="font-size:12px;color:#6b563e;margin-top:4px;">${s.zone}</div>
    `;
    sealGrid.appendChild(card);
  }
}
renderSealModal();

function renderDialogueNode(npc, nodeKey) {
  const node = npc.nodes[nodeKey];
  if (!node) {
    closeDialogue();
    return;
  }
  activeDialogueNpc = npc;
  dialogueName.textContent = npc.name;
  dialogueTitle.textContent = npc.title;
  dialogueText.textContent = node.text;
  dialogueOptions.innerHTML = '';

  node.options.forEach((opt, idx) => {
    const btn = document.createElement('button');
    btn.className = 'dialogue-opt-btn';
    btn.textContent = `${idx + 1}. ${opt.label}`;
    btn.addEventListener('click', () => {
      if (opt.unlockSeal) unlockSeal(opt.unlockSeal);
      if (opt.next) {
        renderDialogueNode(npc, opt.next);
      } else {
        closeDialogue();
      }
    });
    dialogueOptions.appendChild(btn);
  });
}

function openDialogue(npc) {
  if (!npc) return;
  soundscape.unlock();
  controller.setDialogueFrozen(true);
  interactPrompt.classList.add('hidden');
  dialogueBox.classList.remove('hidden');
  renderDialogueNode(npc, 'start');
}

function closeDialogue() {
  activeDialogueNpc = null;
  dialogueBox.classList.add('hidden');
  controller.setDialogueFrozen(false);
}

function applyPresetAndBloom(key) {
  const preset = sceneBuilder.applyLightingPreset(key);
  grassSystem.applyLighting(preset);
  lightingLabel.textContent = preset.label;
  if (bloomPass) {
    bloomPass.strength = preset.bloomStrength;
    bloomPass.threshold = preset.bloomThreshold;
  }
  return preset;
}

function cycleLighting() {
  lightingIdx = (lightingIdx + 1) % LIGHTING_ORDER.length;
  applyPresetAndBloom(LIGHTING_ORDER[lightingIdx]);
}

function toggleDebugColliders() {
  debugCollidersVisible = !debugCollidersVisible;
  collisionWorld.setDebugVisible(debugCollidersVisible);
  btnDebug.classList.toggle('active', debugCollidersVisible);
}

document.getElementById('btn-lighting').addEventListener('click', cycleLighting);
document.getElementById('btn-lookmode').addEventListener('click', () => {
  controller.togglePointerLockMode();
});
document.getElementById('btn-audio').addEventListener('click', () => {
  soundscape.unlock();
  const muted = soundscape.toggleMute();
  audioLabel.textContent = muted ? '关' : '开';
});
btnDebug.addEventListener('click', toggleDebugColliders);
document.getElementById('btn-seals').addEventListener('click', () => {
  sealModal.classList.toggle('hidden');
});
document.getElementById('seal-modal-close').addEventListener('click', () => {
  sealModal.classList.add('hidden');
});
document.getElementById('dialogue-close').addEventListener('click', closeDialogue);
interactPrompt.addEventListener('click', () => {
  if (npcManager.nearestNpc && !activeDialogueNpc) {
    openDialogue(npcManager.nearestNpc);
  }
});

window.addEventListener('keydown', (e) => {
  if (!entered) return;

  if (activeDialogueNpc) {
    if (e.code === 'Escape') {
      closeDialogue();
      return;
    }
    if (['Digit1', 'Digit2', 'Digit3'].includes(e.code)) {
      const idx = Number(e.code.replace('Digit', '')) - 1;
      const btns = dialogueOptions.querySelectorAll('.dialogue-opt-btn');
      if (btns[idx]) btns[idx].click();
    }
    return;
  }

  if (e.code === 'KeyE' && npcManager.nearestNpc) {
    openDialogue(npcManager.nearestNpc);
  } else if (e.code === 'KeyF') {
    cycleLighting();
  } else if (e.code === 'KeyV') {
    controller.togglePointerLockMode();
  } else if (e.code === 'F3') {
    e.preventDefault();
    toggleDebugColliders();
  }
});

window.addEventListener('resize', () => {
  const w = window.innerWidth;
  const h = window.innerHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
  if (composer) {
    composer.setSize(w, h);
  }
  if (bloomPass) {
    bloomPass.resolution.set(w, h);
  }
});

btnEnter.addEventListener('click', () => {
  if (btnEnter.disabled) return;
  entered = true;
  introOverlay.classList.add('hidden');
  hudTop.classList.remove('hidden');
  controlsHint.classList.remove('hidden');
  soundscape.unlock();
});

async function bootstrap() {
  const placements = buildWorldPlacements();
  sceneBuilder.setupLighting();

  const manifest = await sceneBuilder.loadAssetsAndManifest((done, total, name) => {
    loadingStatus.textContent = `正在载入国风贴图与三维文物 (${done}/${total})：${name}`;
  });

  sceneBuilder.setupSkyAndIBL();
  sceneBuilder.buildTerrainAndWater();
  sceneBuilder.buildMoatBridgeAndPiers();
  sceneBuilder.buildSpringPollen();
  sceneBuilder.instantiateWorld(placements);
  sceneBuilder.buildEmbankmentsAndNaturalEnclosures();
  await npcManager.spawnAll();

  collisionWorld.registerFromWorld(placements, manifest, HISTORICAL_NPCS);
  collisionWorld.buildDebugOverlay(scene);
  grassSystem.build(collisionWorld);
  applyPresetAndBloom('noon');

  const startBm = TOUR_BOOKMARKS[0];
  controller.teleport(startBm.x, startBm.z, startBm.yaw);

  loadingStatus.textContent = `已就绪（共载入 ${sceneBuilder.loadedGlbCount} 件精细 PBR 三维文物与全景天空）`;
  btnEnter.disabled = false;
  btnEnter.textContent = '入画漫游';

  window.__QINGMING_DEBUG__ = {
    getState: () => ({
      entered,
      x: Number(controller.x.toFixed(3)),
      groundY: Number(controller.groundY.toFixed(3)),
      eyeY: Number(camera.position.y.toFixed(3)),
      z: Number(controller.z.toFixed(3)),
      yaw: Number(controller.yaw.toFixed(4)),
      pitch: Number(controller.pitch.toFixed(4)),
      roll: Number(camera.rotation.z.toFixed(6)),
      zone: getZoneName(controller.x),
      loadedGlbs: sceneBuilder.loadedGlbCount,
      failedGlbs: sceneBuilder.failedGlbCount,
      lighting: sceneBuilder.currentPreset,
      bloomActive: !!composer,
      unlockedSeals: Array.from(unlockedSeals),
      nearestNpc: npcManager.nearestNpc ? npcManager.nearestNpc.name : null,
      activeDialogue: activeDialogueNpc ? activeDialogueNpc.name : null,
      colliderStats: collisionWorld.getStats(),
    }),
    teleportToBookmark: (id) => {
      const bm = TOUR_BOOKMARKS.find((b) => b.id === id);
      if (!bm) return false;
      closeDialogue();
      controller.teleport(bm.x, bm.z, bm.yaw);
      return true;
    },
    teleport: (x, z, yaw = Math.PI / 2) => {
      closeDialogue();
      controller.teleport(x, z, yaw);
    },
    simulateWalk: (dx, dz, steps = 40) => controller.simulateWalk(dx, dz, steps),
    setLighting: (preset) => applyPresetAndBloom(preset).label,
    enterExperience: () => {
      if (!btnEnter.disabled) btnEnter.click();
    },
  };
}

let lastTime = performance.now();
function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min((now - lastTime) * 0.001, 0.05);
  lastTime = now;
  const elapsed = now * 0.001;

  if (entered) {
    controller.update(dt);
    soundscape.updateSpatial(controller.x, controller.z);
  }

  sceneBuilder.updateEnvironment(elapsed, dt, camera.position);
  grassSystem.update(elapsed, camera.position);
  const nearest = npcManager.update(
    elapsed,
    dt,
    controller.x,
    controller.z,
    activeDialogueNpc ? activeDialogueNpc.id : null
  );

  if (entered && !activeDialogueNpc && nearest) {
    interactText.textContent = `按 E 与【${nearest.name}】交谈`;
    interactPrompt.classList.remove('hidden');
  } else {
    interactPrompt.classList.add('hidden');
  }

  const zoneName = getZoneName(controller.x);
  zoneIndicator.textContent = `当前所在：${zoneName}`;
  const ratio = Math.min(0.96, Math.max(0.04, (145 - controller.x) / 290));
  minimapPlayer.style.left = `${(1 - ratio) * 100}%`;
  for (const { bm, btn } of bookmarkButtons) {
    btn.classList.toggle('active', bm.name === zoneName);
  }

  if (composer) {
    composer.render();
  } else {
    renderer.render(scene, camera);
  }
}

bootstrap().catch((err) => {
  console.error('场景初始化失败:', err);
  loadingStatus.textContent = `载入失败：${err.message}`;
});
requestAnimationFrame(animate);
