/**
 * 13 位《清明上河图》历史人物交互系统与 20+ 市井动态行人管理器
 * - 每位命名 NPC 拥有头顶淡雅玉牌 (仅在近距 < 6.5m 时柔缓浮现)
 * - 对话时 NPC 面向玩家，绝不强行抢夺或晃动玩家镜头
 * - 支持游走市民沿安全路径折返漫步，自动贴合虹桥拱面与码头栈桥高度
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

export class NpcManager {
  constructor(scene, sceneBuilder) {
    this.scene = scene;
    this.sceneBuilder = sceneBuilder;
    this.npcs = [];
    this.walkers = [];
    this.nearestNpc = null;
  }

  spawnAll() {
    // 1. 13 位命名可交互历史人物
    for (const def of HISTORICAL_NPCS) {
      const modelName = `npc_${def.role}.glb`;
      const mesh = this.sceneBuilder.cloneModel(modelName);
      const y = getWalkableHeight(def.x, def.z);
      mesh.position.set(def.x, y, def.z);
      mesh.rotation.y = def.rotY || 0;
      this.scene.add(mesh);

      const badgeTex = createNameplateTexture(def.name, def.title);
      const badgeMat = new THREE.SpriteMaterial({
        map: badgeTex,
        transparent: true,
        opacity: 0.0,
        depthWrite: false,
      });
      const badge = new THREE.Sprite(badgeMat);
      badge.position.set(0, 2.28, 0);
      badge.scale.set(1.75, 0.51, 1);
      mesh.add(badge);

      this.npcs.push({
        ...def,
        baseY: y,
        baseRotY: def.rotY || 0,
        targetRotY: def.rotY || 0,
        node: mesh,
        badge,
      });
    }

    // 2. 市井动态漫步人群
    for (const path of WALKING_CITIZEN_PATHS) {
      const mesh = this.sceneBuilder.cloneModel(`npc_${path.role}.glb`);
      const axis = path.axis || 'x';
      const initPos =
        axis === 'x'
          ? (path.minX + path.maxX) * 0.5
          : (path.minZ + path.maxZ) * 0.5;
      const x = axis === 'x' ? initPos : path.x;
      const z = axis === 'x' ? path.z : initPos;
      mesh.position.set(x, getWalkableHeight(x, z), z);
      this.scene.add(mesh);
      this.walkers.push({
        node: mesh,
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
    let closest = null;
    let minDist = Infinity;

    for (const npc of this.npcs) {
      const dist = Math.hypot(npc.x - playerX, npc.z - playerZ);
      if (dist < 4.2 && dist < minDist) {
        minDist = dist;
        closest = npc;
      }

      // 头顶玉牌柔缓显示 (距离 < 8.5m 渐显)
      const desiredOpacity =
        dist < 6.0 ? 1.0 : dist < 9.0 ? (9.0 - dist) / 3.0 : 0.0;
      npc.badge.material.opacity +=
        (desiredOpacity - npc.badge.material.opacity) * Math.min(1, dt * 8);

      // 对话时转向玩家 (Blender +Y -> Three.js -Z, 故朝向向量 (dx, dz) 对应 atan2(-dx, -dz))
      if (activeNpcId === npc.id || dist < 3.6) {
        const dx = playerX - npc.x;
        const dz = playerZ - npc.z;
        npc.targetRotY = Math.atan2(-dx, -dz);
      } else {
        npc.targetRotY = npc.baseRotY;
      }

      // 最短角差平滑旋转
      let diff = npc.targetRotY - npc.node.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      npc.node.rotation.y += diff * Math.min(1, dt * 5.0);

      // 轻微站立呼吸感 (仅模型微幅起伏，绝不影响玩家视角)
      npc.node.position.y = npc.baseY + Math.sin(time * 1.8 + npc.x) * 0.012;
    }

    this.nearestNpc = closest;

    // 更新游走市民位置与朝向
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

      w.node.position.set(x, y + Math.abs(Math.sin(time * 7 + w.phase)) * 0.035, z);
      if (w.axis === 'x') {
        w.node.rotation.y = forward ? -Math.PI / 2 : Math.PI / 2;
      } else {
        w.node.rotation.y = forward ? Math.PI : 0;
      }
    }

    return closest;
  }
}
