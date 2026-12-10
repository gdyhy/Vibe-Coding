/**
 * 《清明上河图》统一地形高度场、汴河水系与桥梁可通行区域模块
 * 作为地形渲染、角色站立高度、水面边界与脚步声材质的唯一数学数据源。
 */

export const WATER_Y = -1.8;
export const RIVERBED_Y = -3.4;

export const WORLD_BOUNDS = {
  minX: -148,
  maxX: 150,
  minZ: -44,
  maxZ: 44,
};

export const HONGQIAO_BOUNDS = {
  minX: -16.0,
  maxX: 16.0,
  halfWidthZ: 3.12, // 内部通行净宽 (-2.92..+2.92), 栏杆中心在 ±3.07
  archHeight: 3.2,
};

export const MOAT_BRIDGE_BOUNDS = {
  centerX: -56.0,
  minX: -62.0,
  maxX: -50.0,
  halfWidthZ: 4.35, // 栏杆中心在 ±4.45
};

// 汴河码头 3 座伸向河面的实木栈桥 (从北岸 z=-6.2 延伸至停泊漕船旁 z=-11.6)
export const DOCK_PIERS = [
  { id: 'pier_east', minX: 74.5, maxX: 78.5, minZ: -11.6, maxZ: -5.8 },
  { id: 'pier_mid', minX: 57.5, maxX: 61.5, minZ: -11.4, maxZ: -5.8 },
  { id: 'pier_west', minX: 41.0, maxX: 45.0, minZ: -11.2, maxZ: -5.8 },
];

// 汴河中心线 C1 连续分段 Hermite 控制点 (自西向东)
const RIVER_KNOTS = [
  { x: -56.0, z: 29.0, m: -0.25 },
  { x: -32.0, z: 21.5, m: -0.52 },
  { x: -16.0, z: 12.2, m: -0.78 },
  { x: 0.0, z: 0.0, m: -0.82 },
  { x: 16.0, z: -12.0, m: -0.58 },
  { x: 35.0, z: -15.6, m: -0.06 },
  { x: 65.0, z: -16.2, m: -0.05 },
  { x: 110.0, z: -20.5, m: -0.12 },
  { x: 158.0, z: -26.5, m: -0.12 },
];

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function hermite(p0, m0, p1, m1, t, dx) {
  const t2 = t * t;
  const t3 = t2 * t;
  const h00 = 2 * t3 - 3 * t2 + 1;
  const h10 = t3 - 2 * t2 + t;
  const h01 = -2 * t3 + 3 * t2;
  const h11 = t3 - t2;
  return h00 * p0 + h10 * dx * m0 + h01 * p1 + h11 * dx * m1;
}

/**
 * 汴河中心线 Z 坐标 (C1 平滑连续)
 */
export function getRiverCenterZ(x) {
  if (x <= RIVER_KNOTS[0].x) {
    return RIVER_KNOTS[0].z + RIVER_KNOTS[0].m * (x - RIVER_KNOTS[0].x);
  }
  const last = RIVER_KNOTS[RIVER_KNOTS.length - 1];
  if (x >= last.x) {
    return last.z + last.m * (x - last.x);
  }
  for (let i = 0; i < RIVER_KNOTS.length - 1; i++) {
    const a = RIVER_KNOTS[i];
    const b = RIVER_KNOTS[i + 1];
    if (x >= a.x && x <= b.x) {
      const dx = b.x - a.x;
      const t = (x - a.x) / dx;
      return hermite(a.z, a.m, b.z, b.m, t, dx);
    }
  }
  return 0;
}

/**
 * 汴河中心线斜率 dz/dx (用于船只与驳岸切向对齐)
 */
export function getRiverTangentAngle(x) {
  const eps = 0.25;
  const dz = getRiverCenterZ(x + eps) - getRiverCenterZ(x - eps);
  return Math.atan2(dz, 2 * eps);
}

/**
 * 汴河半宽 (虹桥处略窄收束，码头处微宽)
 */
export function getRiverHalfWidth(x) {
  if (x >= 32 && x <= 86) {
    return 8.8;
  }
  if (Math.abs(x) < 20) {
    return 7.8;
  }
  return 8.2;
}

export function isOnHongqiao(x, z) {
  return (
    x >= HONGQIAO_BOUNDS.minX - 0.15 &&
    x <= HONGQIAO_BOUNDS.maxX + 0.15 &&
    Math.abs(z) <= HONGQIAO_BOUNDS.halfWidthZ
  );
}

export function isOnMoatBridge(x, z) {
  return (
    x >= MOAT_BRIDGE_BOUNDS.minX - 0.15 &&
    x <= MOAT_BRIDGE_BOUNDS.maxX + 0.15 &&
    Math.abs(z) <= MOAT_BRIDGE_BOUNDS.halfWidthZ
  );
}

export function isOnDockPier(x, z) {
  for (const p of DOCK_PIERS) {
    if (x >= p.minX && x <= p.maxX && z >= p.minZ && z <= p.maxZ) {
      return true;
    }
  }
  return false;
}

export function isOnBridgeOrPier(x, z) {
  return isOnHongqiao(x, z) || isOnMoatBridge(x, z) || isOnDockPier(x, z);
}

/**
 * 虹桥拱面高度公式 (与 Blender hongqiao_bridge.glb 完全同源)
 */
export function getHongqiaoDeckHeight(x) {
  const cx = clamp(x, -16.0, 16.0);
  return HONGQIAO_BOUNDS.archHeight * 0.5 * (1.0 + Math.cos((Math.PI * cx) / 16.0));
}

export function getMoatBridgeDeckHeight(x) {
  const cx = clamp(x - MOAT_BRIDGE_BOUNDS.centerX, -6.0, 6.0);
  return 0.36 * 0.5 * (1.0 + Math.cos((Math.PI * cx) / 6.0));
}

/**
 * 判断世界坐标 (x, z) 到最近水体边缘的带符号距离:
 * < 0 表示在水中 (不含桥面/码头豁免); > 0 表示在干地上。
 */
export function getWaterSignedDistance(x, z) {
  // 汴河主体 (x >= -56)
  let dBianhe = Infinity;
  if (x >= -58) {
    const cz = getRiverCenterZ(x);
    const hw = getRiverHalfWidth(x);
    dBianhe = Math.abs(z - cz) - hw;
  }

  // 护城河 (x around -56, z in [-52, +52])
  let dMoat = Infinity;
  if (Math.abs(z) <= 52) {
    dMoat = Math.abs(x - MOAT_BRIDGE_BOUNDS.centerX) - 4.6;
  }

  return Math.min(dBianhe, dMoat);
}

/**
 * 真实地面河床网格高度 (不包含桥梁本身，用于在桥下正常显示河水与河床)
 */
export function getTerrainFloorHeight(x, z) {
  const dWater = getWaterSignedDistance(x, z);
  const bankSlope = 2.0;
  if (dWater < 0) {
    const t = clamp(-dWater / bankSlope, 0, 1);
    const s = t * t * (3 - 2 * t);
    return RIVERBED_Y * s;
  }

  // 远离主路与建筑区的东郊缓丘起伏 (确保主干道 |z|<=15 绝对平坦)
  if (x > 25 && Math.abs(z) > 20 && dWater > 3.5) {
    const hillFactor = clamp((Math.abs(z) - 20) / 18, 0, 1);
    const eastFactor = clamp((x - 25) / 60, 0, 1);
    return (
      hillFactor *
      eastFactor *
      (0.85 * Math.sin(x * 0.05) * Math.cos(z * 0.08) + 0.55)
    );
  }
  return 0.0;
}

/**
 * 玩家与角色/桥面物件可站立高度 (包含虹桥、护城河桥与码头栈桥)
 */
export function getWalkableHeight(x, z) {
  if (isOnHongqiao(x, z)) {
    return getHongqiaoDeckHeight(x);
  }
  if (isOnMoatBridge(x, z)) {
    return getMoatBridgeDeckHeight(x);
  }
  if (isOnDockPier(x, z)) {
    // 北端 z=-5.8..-7.0 平滑斜坡衔接地面 0 -> 0.16
    const ramp = clamp((-5.8 - z) / 1.2, 0, 1);
    return 0.16 * ramp;
  }
  return getTerrainFloorHeight(x, z);
}

/**
 * 是否处于不可步入的深水区 (在桥面或码头栈桥上自动豁免)
 */
export function isBlockedByWater(x, z) {
  if (isOnBridgeOrPier(x, z)) {
    return false;
  }
  return getWaterSignedDistance(x, z) < 0.38;
}

/**
 * 返回脚下材质类型: 'wood' | 'stone' | 'dirt' (供脚步声与地面渲染一致性使用)
 */
export function getGroundMaterial(x, z) {
  if (isOnHongqiao(x, z) || isOnDockPier(x, z)) {
    return 'wood';
  }
  if (isOnMoatBridge(x, z) || x <= -48.0) {
    return 'stone';
  }
  return 'dirt';
}

/**
 * 判断坐标属于《清明上河图》五大段落中的哪一区
 */
export function getZoneName(x) {
  if (x >= 98) return '东郊春景';
  if (x >= 30) return '汴河码头';
  if (x >= -34) return '虹桥飞渡';
  if (x >= -90) return '汴京城门';
  return '孙羊正店';
}
