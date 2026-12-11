/**
 * 13 位《清明上河图》历史人物交互系统与 20+ 市井动态行人管理器
 * 双轨动画支持:
 *  1. 外部混元 3D / Tripo / Mixamo 骨骼高模热替换: 自动检测 gltf.animations 并使用 THREE.AnimationMixer 播放
 *  2. 本机 Blender 分节关节模型 (Part_Head, Part_ArmL, Part_ArmR, Part_LegL, Part_LegR): 实时驱动摆臂、迈腿与呼吸交谈微动作
 */
import * as THREE from 'three';
import { getWalkableHeight } from './terrain.js';
import { HISTORICAL_NPCS, WALKING_CITIZEN_PATHS } from './worldData.js';

function createNameplateTexture(name, title) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 148;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = 'rgba(248, 240, 222, 0.92)';
  ctx.beginPath();
  ctx.roundRect(14, 14, 484, 120, 18);
  ctx.fill();

  ctx.strokeStyle = '#9e793e';
  ctx.lineWidth = 4;
  ctx.stroke();

  ctx.fillStyle = '#332418';
  ctx.font = 'bold 38px "KaiTi", "STKaiti", "SimSun", serif';
  ctx.textAlign = 'center';
  ctx.fillText(name, 256, 66);

  ctx.fillStyle = '#7b522c';
  ctx.font = '26px "KaiTi", "STKaiti", "SimSun", serif';
  ctx.fillText(title, 256, 108);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function extractJoints(node) {
  return {
    head: node.getObjectByName('Part_Head'),
    armL: node.getObjectByName('Part_ArmL'),
    armR: node.getObjectByName('Part_ArmR'),
    legL: node.getObjectByName('Part_LegL'),
    legR: node.getObjectByName('Part_LegR'),
  };
}

export class NpcManager {
  constructor(scene, sceneBuilder) {
    this.scene = scene;
    this.sceneBuilder = sceneBuilder;
    this.npcs = [];
    this.walkers = [];
    this.mixers = [];
    this.nearestNpc = null;
  }

  async _instantiateCharacter(modelName, preferredClip = 'Idle') {
    const anims = this.sceneBuilder.getModelAnimations(modelName);
    if (anims.length > 0) {
      // 若已热替换为带骨骼动画的高模，单独实例化并绑定 AnimationMixer
      const inst = await this.sceneBuilder.loadFreshSkeletalInstance(modelName);
      const mixer = new THREE.AnimationMixer(inst.scene);
      const clip =
        inst.animations.find((c) => c.name.toLowerCase().includes(preferredClip.toLowerCase())) ||
        inst.animations[0];
      if (clip) {
        mixer.clipAction(clip).play();
      }
      this.mixers.push(mixer);
      return { node: inst.scene, isSkeletal: true, joints: null };
    }
    const node = this.sceneBuilder.cloneModel(modelName);
    return { node, isSkeletal: false, joints: extractJoints(node) };
  }

  async spawnAll() {
    for (const def of HISTORICAL_NPCS) {
      // 每位命名 NPC 优先使用其专属独立建模文件 (npc_painter.glb .. npc_tavern_owner.glb)
      const modelName = `${def.id}.glb`;
      const { node, isSkeletal, joints } = await this._instantiateCharacter(modelName, 'Idle');
      const y = getWalkableHeight(def.x, def.z);
      node.position.set(def.x, y, def.z);
      node.rotation.y = def.rotY || 0;
      this.scene.add(node);

      const badgeTex = createNameplateTexture(def.name, def.title);
      const badgeMat = new THREE.SpriteMaterial({
        map: badgeTex,
        transparent: true,
        opacity: 0.0,
        depthWrite: false,
      });
      const badge = new THREE.Sprite(badgeMat);
      badge.position.set(0, 2.30, 0);
      badge.scale.set(1.75, 0.51, 1);
      node.add(badge);

      this.npcs.push({
        ...def,
        baseY: y,
        baseRotY: def.rotY || 0,
        targetRotY: def.rotY || 0,
        node,
        badge,
        isSkeletal,
        joints,
      });
    }

    for (const path of WALKING_CITIZEN_PATHS) {
      const modelName = path.model || `npc_${path.role}.glb`;
      const { node, isSkeletal, joints } = await this._instantiateCharacter(modelName, 'Walk');
      const axis = path.axis || 'x';
      const initPos =
        axis === 'x' ? (path.minX + path.maxX) * 0.5 : (path.minZ + path.maxZ) * 0.5;
      const x = axis === 'x' ? initPos : path.x;
      const z = axis === 'x' ? path.z : initPos;
      node.position.set(x, getWalkableHeight(x, z), z);
      this.scene.add(node);
      this.walkers.push({
        node,
        isSkeletal,
        joints,
        axis,
        fixedCoord: axis === 'x' ? path.z : path.x,
        min: axis === 'x' ? path.minX : path.minZ,
        max: axis === 'x' ? path.maxX : path.maxZ,
        speed: path.speed,
        phase: path.phase,
      });
    }
  }

  update(time, dt, playerX, playerZ, activeNpcId = null) {
    for (const m of this.mixers) {
      m.update(dt);
    }

    let closest = null;
    let minDist = Infinity;

    for (const npc of this.npcs) {
      const dist = Math.hypot(npc.x - playerX, npc.z - playerZ);
      if (dist < 4.2 && dist < minDist) {
        minDist = dist;
        closest = npc;
      }

      const desiredOpacity =
        dist < 6.0 ? 1.0 : dist < 9.0 ? (9.0 - dist) / 3.0 : 0.0;
      npc.badge.material.opacity +=
        (desiredOpacity - npc.badge.material.opacity) * Math.min(1, dt * 8);

      const talking = activeNpcId === npc.id;
      if (talking || dist < 3.6) {
        const dx = playerX - npc.x;
        const dz = playerZ - npc.z;
        npc.targetRotY = Math.atan2(-dx, -dz);
      } else {
        npc.targetRotY = npc.baseRotY;
      }

      let diff = npc.targetRotY - npc.node.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      npc.node.rotation.y += diff * Math.min(1, dt * 5.0);

      // 分节关节待机呼吸与交谈手势 (绝不影响玩家镜头)
      if (!npc.isSkeletal && npc.joints) {
        const j = npc.joints;
        const breath = Math.sin(time * 2.1 + npc.x) * 0.035;
        if (j.armL) j.armL.rotation.x = talking ? -0.35 + Math.sin(time * 4.2) * 0.16 : breath;
        if (j.armR) j.armR.rotation.x = talking ? -0.22 + Math.cos(time * 3.8) * 0.14 : -breath;
        if (j.head) j.head.rotation.x = Math.sin(time * 1.4 + npc.z) * 0.04;
      }
      npc.node.position.y = npc.baseY + Math.sin(time * 1.8 + npc.x) * 0.008;
    }

    this.nearestNpc = closest;

    for (const w of this.walkers) {
      const span = w.max - w.min;
      const t = (time * w.speed) / Math.max(span, 1) + w.phase;
      const cycle = t % 2;
      const forward = cycle < 1;
      const u = forward ? cycle : 2 - cycle;
      const pos = w.min + u * span;

      const x = w.axis === 'x' ? pos : w.fixedCoord;
      const z = w.axis === 'x' ? w.fixedCoord : pos;
      const y = getWalkableHeight(x, z);

      const stridePhase = time * w.speed * 5.2 + w.phase * 3.0;
      const stepLift = Math.abs(Math.sin(stridePhase)) * 0.025;
      w.node.position.set(x, y + stepLift, z);

      if (w.axis === 'x') {
        w.node.rotation.y = forward ? -Math.PI / 2 : Math.PI / 2;
      } else {
        w.node.rotation.y = forward ? Math.PI : 0;
      }

      if (!w.isSkeletal && w.joints) {
        const swing = Math.sin(stridePhase) * 0.45;
        if (w.joints.legL) w.joints.legL.rotation.x = swing;
        if (w.joints.legR) w.joints.legR.rotation.x = -swing;
        if (w.joints.armL) w.joints.armL.rotation.x = -swing * 0.72;
        if (w.joints.armR) w.joints.armR.rotation.x = swing * 0.72;
        if (w.joints.head) w.joints.head.rotation.y = Math.sin(time * 0.8 + w.phase) * 0.08;
      }
    }

    return closest;
  }
}
