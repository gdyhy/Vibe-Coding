/**
 * 《清明上河图》高度感知复合滑动碰撞引擎 + F3 调试线框叠加层
 * 特性:
 *  - 子步进 (maxStep = 0.15m) + 4 次 MTV 迭代防卡死与穿模
 *  - 高度区间 [minY, maxY] 判定: 城门洞/牌楼横梁上方不阻挡底部通行
 *  - 虹桥/平桥/栈桥仅注册可见栏杆，桥面自动豁免水体阻挡
 */
import * as THREE from 'three';
import {
  DOCK_PIERS,
  MOAT_BRIDGE_BOUNDS,
  WORLD_BOUNDS,
  getWaterSignedDistance,
  getWalkableHeight,
  isBlockedByWater,
  isOnBridgeOrPier,
} from './terrain.js';

export const PLAYER_RADIUS = 0.45;
export const PLAYER_HEIGHT = 1.75;

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

export class CollisionWorld {
  constructor() {
    this.boxes = [];
    this.circles = [];
    this.debugGroup = null;
  }

  addBox(cx, cz, hx, hz, rotY = 0, minY = -0.5, maxY = 10.0, tag = 'wall') {
    this.boxes.push({ type: 'box', cx, cz, hx, hz, rotY, minY, maxY, tag });
  }

  addCircle(cx, cz, radius, minY = -0.5, maxY = 10.0, tag = 'prop') {
    this.circles.push({ type: 'circle', cx, cz, radius, minY, maxY, tag });
  }

  /**
   * 从 worldData + manifest.json 注册建筑、桥梁栏杆、城门、牌楼、摊位、树木与 NPC 碰撞体
   */
  registerFromWorld(placements, manifest, npcs) {
    this.boxes = [];
    this.circles = [];

    // 1. 建筑与地标
    for (const b of placements.buildings) {
      const m = manifest[b.model];
      const rotY = b.rotY || 0;
      const baseY = b.y || 0;

      if (b.colliderMode === 'hongqiao') {
        // 虹桥仅注册南北两条可见木栏杆 (中心在 z = ±3.07)
        this.addBox(b.x, b.z - 3.07, 16.0, 0.15, 0, 0.0, 6.0, 'railing');
        this.addBox(b.x, b.z + 3.07, 16.0, 0.15, 0, 0.0, 6.0, 'railing');
        continue;
      }

      if (b.colliderMode === 'city_gate') {
        // 汴京城门: 拆分为南墙体、北墙体与上方门楼，中央 7.2m (z in [-3.6, +3.6]) 完全敞通!
        this.addBox(b.x, b.z - 8.8, 5.0, 5.2, 0, 0.0, 10.0, 'gate_wall');
        this.addBox(b.x, b.z + 8.8, 5.0, 5.2, 0, 0.0, 10.0, 'gate_wall');
        this.addBox(b.x, b.z, 5.0, 3.6, 0, 5.0, 17.0, 'gate_overhead');
        continue;
      }

      if (b.colliderMode === 'paifang') {
        // 坊门牌楼: 仅注册 4 根落地石墩木柱，中间 5.4m 道路完全畅通
        const c = Math.cos(rotY);
        const s = Math.sin(rotY);
        for (const px of [-5.2, -2.9, 2.9, 5.2]) {
          const wx = b.x + px * c;
          const wz = b.z - px * s;
          this.addCircle(wx, wz, 0.36, 0.0, 6.0, 'paifang_pillar');
        }
        continue;
      }

      if (b.model === 'sunyang_tavern.glb') {
        // 孙羊正店主体 (不含前出欢门柱，允许玩家走入彩楼欢门下交谈)
        const c = Math.cos(rotY);
        const s = Math.sin(rotY);
        // 主体中心在 Blender Y = -0.3 -> Three.js Z = +0.3, 尺寸 16.0 x 10.2
        const lz = 0.3;
        const wx = b.x + lz * s;
        const wz = b.z + lz * c;
        this.addBox(wx, wz, 8.0, 5.1, rotY, baseY, baseY + 12.0, 'building');
        // 彩楼欢门四根立柱 (Blender Y = 5.9 -> Three.js Z = -5.9)
        for (const px of [-3.35, -2.5, 2.5, 3.35]) {
          const pwx = b.x + px * c + -5.9 * s;
          const pwz = b.z - px * s + -5.9 * c;
          this.addCircle(pwx, pwz, 0.28, baseY, baseY + 7.0, 'huanmen_pillar');
        }
        continue;
      }

      // 常规实体建筑: 取 GLB 底座占用范围，略微内收檐口 (0.45m) 防屋檐空气墙
      if (m) {
        const minX = m.min[0];
        const maxX = m.max[0];
        const minZ = m.min[2];
        const maxZ = m.max[2];
        const pad = b.boxPadding !== undefined ? b.boxPadding : -0.45;
        const hx = Math.max(0.8, (maxX - minX) * 0.5 + pad);
        const hz = Math.max(0.8, (maxZ - minZ) * 0.5 + pad);
        const lcx = (minX + maxX) * 0.5;
        const lcz = (minZ + maxZ) * 0.5;
        const c = Math.cos(rotY);
        const s = Math.sin(rotY);
        const wcx = b.x + lcx * c + lcz * s;
        const wcz = b.z - lcx * s + lcz * c;
        this.addBox(wcx, wcz, hx, hz, rotY, baseY, baseY + m.size[1], 'building');
      } else {
        this.addBox(b.x, b.z, 3.5, 3.0, rotY, baseY, baseY + 5.0, 'building');
      }
    }

    // 2. 护城河平桥南北石栏杆
    this.addBox(
      MOAT_BRIDGE_BOUNDS.centerX,
      -4.48,
      6.0,
      0.18,
      0,
      0.0,
      3.0,
      'railing'
    );
    this.addBox(
      MOAT_BRIDGE_BOUNDS.centerX,
      4.48,
      6.0,
      0.18,
      0,
      0.0,
      3.0,
      'railing'
    );

    // 3. 码头栈桥两侧木护栏 (北岸入口 z = maxZ 留空畅通)
    for (const p of DOCK_PIERS) {
      const cx = (p.minX + p.maxX) * 0.5;
      const cz = (p.minZ + p.maxZ) * 0.5;
      const hz = (p.maxZ - p.minZ) * 0.5;
      this.addBox(p.minX + 0.08, cz, 0.1, hz, 0, -0.2, 2.0, 'railing');
      this.addBox(p.maxX - 0.08, cz, 0.1, hz, 0, -0.2, 2.0, 'railing');
      this.addBox(cx, p.minZ + 0.08, (p.maxX - p.minX) * 0.5, 0.1, 0, -0.2, 2.0, 'railing');
    }

    // 4. 道具摊位车马
    for (const p of placements.props) {
      const bounds = manifest[p.model];
      if (p.onBridge && bounds) {
        const scale = p.scale || 1.0;
        const hx = bounds.size[0] * scale * 0.5 - 0.08;
        const hz = bounds.size[2] * scale * 0.5 - 0.08;
        const yBase = getWalkableHeight(p.x, p.z) - 0.02;
        this.addBox(p.x, p.z, hx, hz, p.rotY || 0, yBase, yBase + 3.0, 'prop');
      } else {
        this.addCircle(p.x, p.z, p.radius || 0.9, -0.2, 5.0, 'prop');
      }
    }

    // 5. 古树仅以树干半径碰撞 (树冠高于地面 2.2m 不挡视野与走动)
    for (const t of placements.trees) {
      this.addCircle(t.x, t.z, t.radius || 0.34, -0.5, 5.0, 'tree');
    }

    // 6. 13 位历史人物软实体防穿模碰撞圈
    for (const npc of npcs) {
      this.addCircle(npc.x, npc.z, 0.36, -0.2, 5.0, 'npc');
    }
  }

  /**
   * 单步 4 次迭代 MTV 碰撞解析
   */
  _resolveSingleStep(x, z, feetY, radius) {
    let cx = clamp(x, WORLD_BOUNDS.minX + 4.5, WORLD_BOUNDS.maxX - 4.5);
    let cz = clamp(z, WORLD_BOUNDS.minZ + 4.5, WORLD_BOUNDS.maxZ - 4.5);
    const topY = feetY + PLAYER_HEIGHT;

    for (let iter = 0; iter < 4; iter++) {
      // A. OBB 碰撞箱解析
      for (const b of this.boxes) {
        if (feetY >= b.maxY || topY <= b.minY) continue;
        const dx = cx - b.cx;
        const dz = cz - b.cz;
        const c = Math.cos(b.rotY);
        const s = Math.sin(b.rotY);
        // 世界坐标转局部坐标
        const lx = dx * c - dz * s;
        const lz = dx * s + dz * c;

        const qx = clamp(lx, -b.hx, b.hx);
        const qz = clamp(lz, -b.hz, b.hz);
        const vx = lx - qx;
        const vz = lz - qz;
        const distSq = vx * vx + vz * vz;

        if (distSq < radius * radius) {
          let pushLX = 0;
          let pushLZ = 0;
          if (distSq > 1e-8) {
            const dist = Math.sqrt(distSq);
            const pen = radius - dist;
            pushLX = (vx / dist) * pen;
            pushLZ = (vz / dist) * pen;
          } else {
            const penX = b.hx - Math.abs(lx) + radius;
            const penZ = b.hz - Math.abs(lz) + radius;
            if (penX < penZ) {
              pushLX = lx >= 0 ? penX : -penX;
            } else {
              pushLZ = lz >= 0 ? penZ : -penZ;
            }
          }
          cx += pushLX * c + pushLZ * s;
          cz += -pushLX * s + pushLZ * c;
        }
      }

      // B. 圆柱体碰撞解析 (树木、摊位、牌楼立柱、NPC)
      for (const cir of this.circles) {
        if (feetY >= cir.maxY || topY <= cir.minY) continue;
        const dx = cx - cir.cx;
        const dz = cz - cir.cz;
        const minD = radius + cir.radius;
        const distSq = dx * dx + dz * dz;
        if (distSq < minD * minD) {
          if (distSq > 1e-8) {
            const dist = Math.sqrt(distSq);
            const pen = minD - dist;
            cx += (dx / dist) * pen;
            cz += (dz / dist) * pen;
          } else {
            cx += minD;
          }
        }
      }

      // C. 水体驳岸边界排斥 (在虹桥、护城河平桥、码头栈桥上自动豁免)
      if (!isOnBridgeOrPier(cx, cz) && isBlockedByWater(cx, cz)) {
        const d0 = getWaterSignedDistance(cx, cz);
        const eps = 0.2;
        const gx = getWaterSignedDistance(cx + eps, cz) - getWaterSignedDistance(cx - eps, cz);
        const gz = getWaterSignedDistance(cx, cz + eps) - getWaterSignedDistance(cx, cz - eps);
        const gLen = Math.hypot(gx, gz);
        if (gLen > 1e-5) {
          const push = 0.42 - d0;
          if (push > 0) {
            cx += (gx / gLen) * push;
            cz += (gz / gLen) * push;
          }
        }
      }
    }

    return { x: cx, z: cz };
  }

  /**
   * 玩家位移子步进解析: 防止高速穿模并在墙边实现丝滑滑动
   */
  resolvePlayerMovement(prevX, prevZ, targetX, targetZ, feetY, radius = PLAYER_RADIUS) {
    const dx = targetX - prevX;
    const dz = targetZ - prevZ;
    const dist = Math.hypot(dx, dz);
    if (dist < 1e-6) {
      return this._resolveSingleStep(prevX, prevZ, feetY, radius);
    }

    const maxStep = 0.15;
    const steps = Math.max(1, Math.ceil(dist / maxStep));
    let curX = prevX;
    let curZ = prevZ;
    for (let i = 1; i <= steps; i++) {
      const t = i / steps;
      const nx = prevX + dx * t;
      const nz = prevZ + dz * t;
      const res = this._resolveSingleStep(nx, nz, feetY, radius);
      curX = res.x;
      curZ = res.z;
    }
    return { x: curX, z: curZ };
  }

  /**
   * 构建/切换 F3 碰撞体线框调试层
   */
  buildDebugOverlay(scene) {
    if (this.debugGroup) {
      scene.remove(this.debugGroup);
      this.debugGroup = null;
    }
    const group = new THREE.Group();
    group.name = 'CollisionDebugOverlay';
    group.visible = false;

    const matWall = new THREE.LineBasicMaterial({ color: 0xff3b30 });
    const matRail = new THREE.LineBasicMaterial({ color: 0xffcc00 });
    const matEntity = new THREE.LineBasicMaterial({ color: 0x34c759 });

    for (const b of this.boxes) {
      const w = b.hx * 2;
      const h = Math.min(4.5, Math.max(0.8, b.maxY - b.minY));
      const d = b.hz * 2;
      const geo = new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d));
      const mat = b.tag === 'prop' ? matEntity : (b.tag === 'railing' ? matRail : matWall);
      const wire = new THREE.LineSegments(geo, mat);
      wire.position.set(b.cx, b.minY + h * 0.5, b.cz);
      wire.rotation.y = b.rotY;
      group.add(wire);
    }

    for (const c of this.circles) {
      const h = 2.0;
      const geo = new THREE.EdgesGeometry(
        new THREE.CylinderGeometry(c.radius, c.radius, h, 12)
      );
      const wire = new THREE.LineSegments(geo, matEntity);
      wire.position.set(c.cx, Math.max(0, c.minY) + h * 0.5, c.cz);
      group.add(wire);
    }

    scene.add(group);
    this.debugGroup = group;
    return group;
  }

  setDebugVisible(visible) {
    if (this.debugGroup) {
      this.debugGroup.visible = !!visible;
    }
  }

  getStats() {
    return {
      boxCount: this.boxes.length,
      circleCount: this.circles.length,
    };
  }
}
