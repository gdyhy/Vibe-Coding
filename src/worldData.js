/**
 * 《清明上河图》1:1 长卷单一数据源 (Single Source of Truth)
 * 同步驱动 3D 模型实例化、书法牌匾、碰撞体注册、自然边界合围与 13 位历史人物坐标。
 *
 * 朝向约定 (Blender +Y -> Three.js -Z):
 *   0           -> 面向 -Z (北)
 *   Math.PI     -> 面向 +Z (南)
 *   Math.PI / 2 -> 面向 -X (西/进城方向)
 *  -Math.PI / 2 -> 面向 +X (东/出城方向)
 */

import { getHongqiaoDeckHeight, getRiverCenterZ, getRiverTangentAngle, WATER_Y } from './terrain.js';

export const TOUR_BOOKMARKS = [
  {
    id: 'east_suburbs',
    name: '东郊春景',
    subtitle: '柳堤踏青 · 汴水初源',
    x: 136.0,
    z: 1.5,
    yaw: Math.PI / 2,
    mapRatio: 0.94,
  },
  {
    id: 'bianhe_dock',
    name: '汴河码头',
    subtitle: '千帆竞泊 · 漕运繁忙',
    x: 68.0,
    z: 1.8,
    yaw: Math.PI / 2,
    mapRatio: 0.72,
  },
  {
    id: 'hongqiao',
    name: '虹桥飞渡',
    subtitle: '贯木飞虹 · 船过惊险',
    x: 22.0,
    z: 0.0,
    yaw: Math.PI / 2,
    mapRatio: 0.50,
  },
  {
    id: 'city_gate',
    name: '汴京城门',
    subtitle: '护城平桥 · 驼队入城',
    x: -44.0,
    z: 0.0,
    yaw: Math.PI / 2,
    mapRatio: 0.30,
  },
  {
    id: 'sunyang_tavern',
    name: '孙羊正店',
    subtitle: '彩楼欢门 · 汴京繁华',
    x: -98.0,
    z: 0.0,
    yaw: Math.PI / 2,
    mapRatio: 0.11,
  },
];

export const SEALS = [
  { id: 'seal_east', title: '东郊春柳', zone: '东郊春景' },
  { id: 'seal_dock', title: '汴河漕运', zone: '汴河码头' },
  { id: 'seal_bridge', title: '虹桥飞渡', zone: '虹桥飞渡' },
  { id: 'seal_gate', title: '汴京城阙', zone: '汴京城门' },
  { id: 'seal_tavern', title: '孙羊正店', zone: '孙羊正店' },
];

/**
 * 构建场景静态与半静态实体清单
 */
export function buildWorldPlacements() {
  const buildings = [];
  const props = [];
  const boats = [];
  const trees = [];
  const shrubs = [];
  const plaques = [];

  // =========================================================
  // 一、核心地标桥梁与城垣 (精准坐标锁定，非普通碰撞箱)
  // =========================================================
  buildings.push({
    id: 'hongqiao_main',
    model: 'hongqiao_bridge.glb',
    x: 0.0,
    y: 0.0,
    z: 0.0,
    rotY: 0.0,
    colliderMode: 'hongqiao',
  });

  buildings.push({
    id: 'bianjing_city_gate',
    model: 'city_gate.glb',
    x: -70.0,
    y: 0.0,
    z: 0.0,
    rotY: 0.0,
    colliderMode: 'city_gate',
  });

  // 南北延展城墙，自然闭合城防边界 (避免空气墙)
  for (const wz of [-22, -38, 22, 38]) {
    buildings.push({
      id: `city_wall_${wz}`,
      model: 'city_wall_segment.glb',
      x: -70.0,
      y: 0.0,
      z: wz,
      rotY: 0.0,
      colliderMode: 'solid',
      boxPadding: -0.1,
    });
  }

  // 东西两端与街市坊门牌楼 (西端自然收口于宣德坊)
  buildings.push({
    id: 'paifang_west_end',
    model: 'archway_paifang.glb',
    x: -138.0,
    y: 0.0,
    z: 0.0,
    rotY: Math.PI / 2,
    colliderMode: 'paifang',
  });
  buildings.push({
    id: 'paifang_east_entry',
    model: 'archway_paifang.glb',
    x: 92.0,
    y: 0.0,
    z: 0.0,
    rotY: Math.PI / 2,
    colliderMode: 'paifang',
  });

  // =========================================================
  // 二、东郊春景段 (X: +98 .. +146)
  // =========================================================
  const cottages = [
    { id: 'cottage_e1', x: 132, z: 12.0, rotY: 0.05 },
    { id: 'cottage_e2', x: 116, z: 13.5, rotY: -0.08 },
    { id: 'cottage_e3', x: 102, z: 12.2, rotY: 0.0 },
    { id: 'cottage_e4', x: 125, z: -9.5, rotY: Math.PI },
  ];
  for (const c of cottages) {
    buildings.push({
      id: c.id,
      model: 'thatched_cottage.glb',
      x: c.x,
      z: c.z,
      rotY: c.rotY,
      colliderMode: 'solid',
    });
  }

  // 东郊牛车、运炭毛驴队与清明花轿 (置于路侧，保留 >= 5m 宽畅通主道)
  props.push({
    id: 'ox_cart_east',
    model: 'ox_cart.glb',
    x: 133.5,
    z: -4.8,
    rotY: Math.PI / 2,
    radius: 1.5,
  });
  for (const [idx, dx, dz, drot] of [
    [1, 126.5, -4.2, Math.PI / 2],
    [2, 124.2, -3.5, Math.PI / 2 - 0.14],
    [3, 121.8, -4.2, Math.PI / 2 + 0.1],
  ]) {
    props.push({
      id: `donkey_east_${idx}`,
      model: 'donkey_charcoal.glb',
      x: dx,
      z: dz,
      rotY: drot,
      radius: 0.72,
    });
  }
  props.push({
    id: 'sedan_east',
    model: 'sedan_chair.glb',
    x: 109.0,
    z: 4.5,
    rotY: Math.PI / 2,
    radius: 1.2,
  });

  // =========================================================
  // 三、汴河码头段 (X: +32 .. +90)
  // =========================================================
  const dockBuildings = [
    { id: 'dock_shop_1', model: 'song_cottage_shop.glb', x: 80.0, z: 11.2, rotY: 0.0 },
    { id: 'dock_shop_2', model: 'song_shop_house.glb', x: 66.0, z: 11.8, rotY: 0.0 },
    { id: 'dock_shop_3', model: 'song_cottage_shop.glb', x: 51.0, z: 11.2, rotY: 0.0 },
    { id: 'dock_shop_4', model: 'song_cottage_shop.glb', x: 38.0, z: 11.5, rotY: 0.0 },
  ];
  for (const b of dockBuildings) {
    buildings.push({ ...b, colliderMode: 'solid' });
  }

  // 码头市井茶棚摊位 (路南侧 z=5.4，不挡主道亦不贴墙)
  for (const sx of [72.0, 56.5, 43.0]) {
    props.push({
      id: `dock_stall_${sx}`,
      model: 'market_stall.glb',
      x: sx,
      z: 5.4,
      rotY: 0.0,
      scale: 0.78,
      radius: 1.15,
    });
  }

  // 汴河漕船与渡船 (严格处于水面中心线附近)
  const dockBoats = [
    { id: 'boat_dock_1', model: 'canal_cargo_boat.glb', x: 76.0, offsetZ: 2.2, bobAmp: 0.05 },
    { id: 'boat_dock_2', model: 'canal_cargo_boat.glb', x: 58.5, offsetZ: 2.3, bobAmp: 0.04 },
    { id: 'boat_dock_3', model: 'canal_small_boat.glb', x: 43.0, offsetZ: 2.4, bobAmp: 0.07 },
    { id: 'boat_dock_4', model: 'canal_cargo_boat.glb', x: 28.0, offsetZ: -1.5, bobAmp: 0.05 },
    { id: 'boat_east_sub', model: 'canal_small_boat.glb', x: 116.0, offsetZ: 0.5, bobAmp: 0.06 },
  ];
  for (const bt of dockBoats) {
    const cz = getRiverCenterZ(bt.x) + bt.offsetZ;
    const ang = getRiverTangentAngle(bt.x);
    boats.push({
      id: bt.id,
      model: bt.model,
      x: bt.x,
      y: WATER_Y - 0.15,
      z: cz,
      rotY: Math.PI / 2 - ang,
      bobAmp: bt.bobAmp,
      bobPhase: bt.x * 0.2,
    });
  }

  // =========================================================
  // 四、虹桥飞渡段 (X: -32 .. +30)
  // =========================================================
  // 桥下放倒桅杆惊险过桥大漕船 (居于虹桥拱顶正下方 x=0，净空充裕绝不蹭梁)
  {
    const bx = 0.0;
    const bz = getRiverCenterZ(bx);
    const ang = getRiverTangentAngle(bx);
    boats.push({
      id: 'boat_hongqiao_hero',
      model: 'canal_bridge_boat.glb',
      x: bx,
      y: WATER_Y - 0.22,
      z: bz,
      rotY: Math.PI / 2 - ang,
      bobAmp: 0.025,
      bobPhase: 0.4,
    });
  }
  // 虹桥西侧下游小渡船
  {
    const bx = -24.0;
    const bz = getRiverCenterZ(bx) - 1.0;
    const ang = getRiverTangentAngle(bx);
    boats.push({
      id: 'boat_west_canal',
      model: 'canal_small_boat.glb',
      x: bx,
      y: WATER_Y - 0.15,
      z: bz,
      rotY: Math.PI / 2 - ang,
      bobAmp: 0.06,
      bobPhase: 1.7,
    });
  }

  // 虹桥东头「十千脚店」与茶摊
  buildings.push({
    id: 'shiqian_tavern',
    model: 'song_shop_house.glb',
    x: 24.0,
    z: 10.6,
    rotY: 0.0,
    colliderMode: 'solid',
  });
  props.push({
    id: 'hongqiao_east_stall',
    model: 'market_stall.glb',
    x: 17.2,
    z: 4.3,
    rotY: 0.0,
    scale: 0.72,
    radius: 1.05,
  });

  // 虹桥桥面上两侧小摊 + 文武官员轿马争道名场面 (严格避开 ±2.94 栏杆并随桥拱坡度贴地，保留中央 2.2m+ 畅通步行道)
  props.push({
    id: 'bridge_scissors_stall',
    model: 'market_stall.glb',
    x: -2.2,
    z: -1.75,
    rotY: Math.PI,
    scale: 0.48,
    onBridge: true,
    radius: 0.58,
  });
  props.push({
    id: 'bridge_clash_sedan',
    model: 'sedan_chair.glb',
    x: 2.4,
    z: 1.90,
    rotY: Math.PI / 2,
    scale: 0.68,
    onBridge: true,
    radius: 0.68,
  });
  props.push({
    id: 'bridge_clash_horse',
    model: 'horse_official.glb',
    x: -1.8,
    z: 1.90,
    rotY: -Math.PI / 2,
    scale: 0.82,
    onBridge: true,
    radius: 0.65,
  });

  // 虹桥西桥头商铺
  buildings.push({
    id: 'bridge_west_shop',
    model: 'song_cottage_shop.glb',
    x: -25.0,
    z: -10.5,
    rotY: Math.PI,
    colliderMode: 'solid',
  });
  buildings.push({
    id: 'bridge_west_house',
    model: 'song_shop_house.glb',
    x: -38.0,
    z: -11.2,
    rotY: Math.PI,
    colliderMode: 'solid',
  });

  // =========================================================
  // 五、汴京城门与护城河段 (X: -82 .. -36)
  // =========================================================
  // 城外税亭 / 茶铺
  buildings.push({
    id: 'gate_east_tax_house',
    model: 'song_cottage_shop.glb',
    x: -43.0,
    z: 11.2,
    rotY: 0.0,
    colliderMode: 'solid',
  });

  // 穿城门西域双峰驼队 (偏置 z = -2.2 靠北侧，留足南侧通道)
  props.push({
    id: 'camel_1',
    model: 'camel_figure.glb',
    x: -77.5,
    z: -1.8,
    rotY: Math.PI / 2,
    radius: 0.85,
  });
  props.push({
    id: 'camel_2',
    model: 'camel_figure.glb',
    x: -74.0,
    z: -2.1,
    rotY: Math.PI / 2,
    radius: 0.85,
  });

  // =========================================================
  // 六、汴京城内大街与孙羊正店段 (X: -144 .. -80)
  // =========================================================
  const cityBuildings = [
    // 北侧街面 (z < 0, rotY = Math.PI 朝南面向大街)
    { id: 'zhao_clinic', model: 'song_cottage_shop.glb', x: -88.0, z: -11.0, rotY: Math.PI },
    { id: 'wang_inn', model: 'song_shop_house.glb', x: -102.0, z: -11.8, rotY: Math.PI },
    { id: 'sunyang_tavern', model: 'sunyang_tavern.glb', x: -120.0, z: -13.4, rotY: Math.PI },
    { id: 'west_north_shop', model: 'song_cottage_shop.glb', x: -134.0, z: -11.2, rotY: Math.PI },
    // 南侧街面 (z > 0, rotY = 0 朝北面向大街)
    { id: 'spice_shop', model: 'song_cottage_shop.glb', x: -88.0, z: 11.0, rotY: 0.0 },
    { id: 'silk_shop', model: 'song_shop_house.glb', x: -102.0, z: 11.8, rotY: 0.0 },
    { id: 'book_shop', model: 'song_shop_house.glb', x: -117.0, z: 11.8, rotY: 0.0 },
    { id: 'west_south_shop', model: 'song_cottage_shop.glb', x: -131.0, z: 11.2, rotY: 0.0 },
    // 西端大街尽头自然围合宅院 (位于牌楼后方 X=-144，视觉闭合不挡通道)
    { id: 'west_end_cap_center', model: 'song_shop_house.glb', x: -145.5, z: 0.0, rotY: -Math.PI / 2 },
    { id: 'west_end_cap_n', model: 'song_cottage_shop.glb', x: -145.0, z: -11.5, rotY: -Math.PI / 2 },
    { id: 'west_end_cap_s', model: 'song_cottage_shop.glb', x: -145.0, z: 11.5, rotY: -Math.PI / 2 },
  ];
  for (const b of cityBuildings) {
    buildings.push({ ...b, colliderMode: 'solid' });
  }

  // 城内青石水井与街头摊位
  props.push({
    id: 'city_well',
    model: 'props_well.glb',
    x: -109.5,
    z: 6.8,
    rotY: 0.0,
    radius: 0.85,
  });
  for (const sx of [-94.0, -104.0, -125.0]) {
    props.push({
      id: `city_stall_${sx}`,
      model: 'market_stall.glb',
      x: sx,
      z: 5.2,
      rotY: 0.0,
      scale: 0.78,
      radius: 1.15,
    });
  }

  // 东端自然合围农舍与篱笆 (x = +147 封住东端视野)
  buildings.push({
    id: 'east_end_cap_cottage',
    model: 'thatched_cottage.glb',
    x: 147.0,
    z: 1.5,
    rotY: Math.PI / 2,
    colliderMode: 'solid',
  });

  // =========================================================
  // 七、宋代书法牌匾与招幌 (精准贴挂在对应店铺前方)
  // =========================================================
  const stallSlope = Math.atan2(getHongqiaoDeckHeight(-2.1) - getHongqiaoDeckHeight(-2.3), 0.2);
  const stallApronY = 0.60 * 0.48;
  const stallPlaqueX = -2.2 - Math.sin(stallSlope) * stallApronY;
  const stallPlaqueY = getHongqiaoDeckHeight(-2.2) - 0.02 + Math.cos(stallSlope) * stallApronY;

  plaques.push(
    {
      text: '孫羊正店', x: -120.0, y: 5.85, z: -6.995, rotY: 0.0,
      mount: 'wall', anchorX: -120.0, anchorY: 5.85, anchorZ: -7.065,
      w: 3.5, h: 1.0, bg: '#26170e', fg: '#f6df96',
    },
    {
      text: '新酒', x: -112.15, y: 6.45, z: -6.5, rotY: Math.PI / 2,
      mount: 'pole', anchorX: -113.3, anchorY: 5.30, anchorZ: -9.30,
      w: 0.9, h: 2.1, vertical: true, bg: '#7f1f19', fg: '#f5e6bf',
    },
    // Cottage purlins sit 3.4525 m out from each origin, above the awning.
    {
      text: '趙太丞家', x: -88.0, y: 2.20, z: -7.55, rotY: 0.0,
      mount: 'eave_hang', anchorX: -88.0, anchorY: 2.48, anchorZ: -8.32, eaveY: 3.20,
      w: 2.4, h: 0.72, bg: '#2c1e14', fg: '#efd796',
    },
    // Keep the street-edge sign and its cross-arm below the clinic rafters.
    {
      text: '治酒所傷真方集香丸', x: -84.6, y: 2.25, z: -7.45, rotY: 0.0,
      mount: 'post', anchorX: -84.20, anchorZ: -7.31,
      w: 0.65, h: 1.52, vertical: true, bg: '#e5d4b2', fg: '#2b1e16',
    },
    {
      text: '香藥鋪', x: -88.0, y: 2.20, z: 7.55, rotY: Math.PI,
      mount: 'eave_hang', anchorX: -88.0, anchorY: 2.48, anchorZ: 8.32, eaveY: 3.20,
      w: 2.1, h: 0.70, bg: '#2c1e14', fg: '#efd796',
    },
    // The two-story shops have their front purlins 4.51 m out.
    {
      text: '久住王員外家', x: -102.0, y: 2.30, z: -7.29, rotY: 0.0,
      mount: 'eave_hang', anchorX: -102.0, anchorY: 2.60, anchorZ: -8.42, eaveY: 3.39,
      w: 2.8, h: 0.75, bg: '#2c1e14', fg: '#efd796',
    },
    {
      text: '十千脚店', x: 24.0, y: 2.30, z: 6.09, rotY: Math.PI,
      mount: 'eave_hang', anchorX: 24.0, anchorY: 2.60, anchorZ: 7.22, eaveY: 3.39,
      w: 2.6, h: 0.75, bg: '#2b1b12', fg: '#f4dc95',
    },
    {
      text: '王家刀剪',
      x: stallPlaqueX,
      y: stallPlaqueY,
      z: -1.405,
      rotY: 0.0,
      rotZ: stallSlope,
      mount: 'counter', anchorX: stallPlaqueX, anchorY: stallPlaqueY, anchorZ: -1.47,
      w: 1.08,
      h: 0.30,
      bg: '#302016',
      fg: '#f1da9a',
    },
    {
      text: '汴京城', x: -64.92, y: 7.25, z: 0.0, rotY: Math.PI / 2,
      mount: 'wall', anchorX: -65.015, anchorY: 7.25, anchorZ: 0.0,
      w: 2.8, h: 0.95, thickness: 0.045, bg: '#2e1e15', fg: '#f7df91',
    },
    {
      text: '宣德坊', x: -137.83, y: 5.95, z: 0.0, rotY: Math.PI / 2,
      mount: 'wall', anchorX: -137.9, anchorY: 5.95, anchorZ: 0.0,
      w: 2.7, h: 0.88, bg: '#26170e', fg: '#f7df91',
    },
  );

  // =========================================================
  // 八、古垂柳与郊野古树 (避开道路 |z|<6、避开河道、严禁与房屋/摊位/人物重叠)
  // =========================================================
  const BUILDING_FOOTPRINTS = {
    'thatched_cottage.glb': { hx: 4.45, hz: 3.62, lcz: 0.0 },
    'song_cottage_shop.glb': { hx: 4.65, hz: 4.00, lcz: -0.16 },
    'song_shop_house.glb': { hx: 5.80, hz: 4.84, lcz: -0.15 },
    'sunyang_tavern.glb': { hx: 8.55, hz: 6.80, lcz: -0.78 },
    'city_gate.glb': { hx: 5.42, hz: 14.0, lcz: 0.0 },
    'city_wall_segment.glb': { hx: 5.25, hz: 8.0, lcz: 0.0 },
    'archway_paifang.glb': { hx: 5.70, hz: 1.20, lcz: 0.0 },
    'hongqiao_bridge.glb': { hx: 16.50, hz: 3.50, lcz: 0.0 },
  };

  const overlapsBuilding = (x, z, margin) => {
    for (const b of buildings) {
      const fp = BUILDING_FOOTPRINTS[b.model];
      if (!fp) continue;
      const sc = b.scale || 1.0;
      const rot = b.rotY || 0;
      const c = Math.cos(rot);
      const s = Math.sin(rot);
      const cx = b.x + fp.lcz * sc * s;
      const cz = b.z + fp.lcz * sc * c;
      const dx = x - cx;
      const dz = z - cz;
      const lx = dx * c - dz * s;
      const lz = dx * s + dz * c;
      if (Math.abs(lx) < fp.hx * sc + margin && Math.abs(lz) < fp.hz * sc + margin) {
        return true;
      }
    }
    return false;
  };

  const overlapsPropOrNpc = (x, z, minDist) => {
    const d2 = minDist * minDist;
    for (const p of props) {
      const dx = x - p.x;
      const dz = z - p.z;
      if (dx * dx + dz * dz < d2) return true;
    }
    for (const n of HISTORICAL_NPCS) {
      const dx = x - n.x;
      const dz = z - n.z;
      if (dx * dx + dz * dz < d2) return true;
    }
    return false;
  };

  const treeCandidates = [
    // 东郊柳林与古树 (精确避让四座农舍檐口)
    { model: 'song_willow_tree.glb', x: 140.5, z: 9.2, s: 1.05 },
    { model: 'song_cypress_tree.glb', x: 141.5, z: -9.5, s: 1.1 },
    { model: 'song_willow_tree.glb', x: 135.5, z: -11.5, s: 1.0 },
    { model: 'song_willow_tree.glb', x: 124.5, z: 14.5, s: 1.05 },
    { model: 'song_pine_tree.glb', x: 112.0, z: -9.5, s: 1.0 },
    { model: 'song_cypress_tree.glb', x: 102.5, z: -10.5, s: 1.05 },
    { model: 'song_willow_tree.glb', x: 89.5, z: 11.8, s: 1.0 },
    // 汴河岸畔垂柳与古树 (紧邻驳岸但不挡栈桥，避开商铺与摊位)
    { model: 'song_willow_tree.glb', x: 84.0, z: -5.8, s: 1.05 },
    { model: 'song_cypress_tree.glb', x: 67.0, z: -5.6, s: 1.0 },
    { model: 'song_willow_tree.glb', x: 50.0, z: -5.6, s: 1.1 },
    { model: 'song_willow_tree.glb', x: 34.0, z: -5.8, s: 1.05 },
    { model: 'song_pine_tree.glb', x: 31.8, z: 16.5, s: 1.0 },
    { model: 'song_willow_tree.glb', x: -16.5, z: -13.2, s: 1.05 },
    { model: 'song_cypress_tree.glb', x: -34.0, z: 9.5, s: 1.1 },
    // 护城河外岸柳树
    { model: 'song_willow_tree.glb', x: -49.5, z: 15.5, s: 1.0 },
    { model: 'song_willow_tree.glb', x: -48.0, z: -10.5, s: 1.05 },
    // 南北远景森林线 (多层次林带：混植垂柳、古槐与古树)
    ...Array.from({ length: 24 }, (_, i) => ({
      model: i % 3 === 0 ? 'song_pine_tree.glb' : i % 3 === 1 ? 'song_willow_tree.glb' : 'song_cypress_tree.glb',
      x: -54 + i * 8.6,
      z: 22 + (i % 4) * 3.4,
      s: 1.05 + (i % 3) * 0.18,
    })),
    ...Array.from({ length: 20 }, (_, i) => ({
      model: i % 3 === 0 ? 'song_willow_tree.glb' : i % 3 === 1 ? 'song_pine_tree.glb' : 'song_cypress_tree.glb',
      x: -44 + i * 9.5,
      z: -30 - (i % 3) * 3.2,
      s: 1.05 + (i % 3) * 0.16,
    })),
  ];

  for (let i = 0; i < treeCandidates.length; i++) {
    const t = treeCandidates[i];
    const rcz = getRiverCenterZ(t.x);
    if (Math.abs(t.z - rcz) < 9.5) continue; // 严防树木落入汴河水中
    if (overlapsBuilding(t.x, t.z, 3.2 * t.s)) continue; // 严防树冠穿房
    if (overlapsPropOrNpc(t.x, t.z, 2.5)) continue;
    trees.push({
      id: `tree_${i}`,
      model: t.model,
      x: t.x,
      z: t.z,
      rotY: (i * 1.37) % (Math.PI * 2),
      scale: t.s,
      radius: 0.34,
    });
  }

  // 郊野路缘、农舍篱笆与河岸加密低矮立体灌木花丛 (song_shrub_cluster.glb, 严格避开全部建筑、摊位、人物、行道与水体)
  for (let x = -46; x <= 144; x += 4.2) {
    const rcz = getRiverCenterZ(x);
    for (const side of [-1, 1]) {
      const sz = side * (6.2 + ((Math.abs(x) * 1.7) % 6.5));
      if (Math.abs(sz) < 5.6) continue;
      if (Math.abs(sz - rcz) < 9.6) continue;
      if (Math.abs(x) < 20 && Math.abs(sz) < 7.0) continue;
      const sc = 0.85 + ((Math.abs(Math.round(x)) * 7) % 5) * 0.12;
      if (overlapsBuilding(x, sz, 1.55 * sc)) continue;
      if (overlapsPropOrNpc(x, sz, 1.8)) continue;
      shrubs.push({
        id: `shrub_${x.toFixed(1)}_${side}`,
        model: 'song_shrub_cluster.glb',
        x,
        z: sz,
        rotY: (x * 0.9 + side) % (Math.PI * 2),
        scale: sc,
      });
    }
  }

  return { buildings, props, boats, trees, shrubs, plaques };
}

/**
 * 13 位可交互历史人物 (全员配有真实北宋典故与多轮对话分支)
 */
export const HISTORICAL_NPCS = [
  {
    id: 'npc_painter',
    name: '画院侍诏 · 张文仲',
    role: 'scholar',
    title: '汴京画师 · 引路人',
    x: 137.0,
    z: 4.5,
    rotY: Math.PI * 0.15,
    sealId: 'seal_east',
    greeting:
      '阁下终于入画了！眼下正是北宋崇宁年间清明时节，自此东郊一路向西，可直抵汴河码头、虹桥与汴京城内的孙羊正店。',
    nodes: {
      start: {
        text: '阁下终于入画了！眼下正是北宋崇宁年间清明时节，自此东郊一路向西，可直抵汴河码头、虹桥与汴京城内的孙羊正店。',
        options: [
          { label: '这幅画卷究竟画了何处风景？', next: 'scroll_info' },
          { label: '沿途有何值得留意的奇景？', next: 'highlights' },
          { label: '多谢指点，我且沿路西行。', next: null, unlockSeal: 'seal_east' },
        ],
      },
      scroll_info: {
        text: '张翰林择端公耗时多年摹绘京师汴梁清明盛景，画卷自右（东郊）向左（城中）徐徐展开。东郊柳色如烟，正是一天好春光。',
        options: [
          { label: '沿途有何值得留意的奇景？', next: 'highlights' },
          { label: '受教了，就此别过！', next: null, unlockSeal: 'seal_east' },
        ],
      },
      highlights: {
        text: '西行百步便是汴河漕运码头，再前即是飞跨汴水的无柱「虹桥」，那儿正有一艘大船险些撞桥；过了护城河与城门，便是全城最热闹的「孙羊正店」！',
        options: [{ label: '定要细细游览一番！', next: null, unlockSeal: 'seal_east' }],
      },
    },
  },
  {
    id: 'npc_charcoal',
    name: '赶炭老汉 · 张老实',
    role: 'boatman',
    title: '东郊驮炭农人',
    x: 130.5,
    z: -3.0,
    rotY: -Math.PI * 0.2,
    sealId: 'seal_east',
    nodes: {
      start: {
        text: '吁——慢着些！一大清早从城东窑场赶着牛车往城里送石炭与木炭，汴京百万人口烧水做饭全指望这些呢。',
        options: [
          { label: '北宋汴京竟烧石炭（煤）？', next: 'coal' },
          { label: '老人家辛苦，慢行！', next: null, unlockSeal: 'seal_east' },
        ],
      },
      coal: {
        text: '可不是嘛！如今京师附近山林早就砍得少了，城里十家有九家烧石炭取暖炊煮，连酒楼大灶也离不开它。',
        options: [{ label: '长见识了，祝一路顺风！', next: null, unlockSeal: 'seal_east' }],
      },
    },
  },
  {
    id: 'npc_sedan',
    name: '轿夫头 · 李大脚',
    role: 'boatman',
    title: '清明踏青轿班',
    x: 111.5,
    z: 3.4,
    rotY: Math.PI * 0.8,
    sealId: 'seal_east',
    nodes: {
      start: {
        text: '客官瞧见轿顶上插着的新鲜柳枝没？清明上坟踏青归来，家家户户都要折柳戴柳、插在轿檐上辟邪祈福哩！',
        options: [
          { label: '这轿子刚从郊外扫墓回来？', next: 'qingming' },
          { label: '果真春意盎然！', next: null },
        ],
      },
      qingming: {
        text: '正是！城里官宦女眷一早出东门祭扫祖坟，顺道在柳堤游春，这会儿赶着未时前回城呢。',
        options: [{ label: '一路小心稳当！', next: null }],
      },
    },
  },
  {
    id: 'npc_tally',
    name: '码头记筹 · 王筹头',
    role: 'merchant',
    title: '汴河漕运点筹官',
    x: 59.5,
    z: -8.6,
    rotY: Math.PI,
    sealId: 'seal_dock',
    nodes: {
      start: {
        text: '一筹、两筹、三筹！脚夫们把江南运来的香稻米一袋袋扛上栈桥，每人领一根竹筹，傍晚凭筹领工钱！',
        options: [
          { label: '汴河每年能运多少粮食入京？', next: 'grain' },
          { label: '这些漕船为何长得又宽又平？', next: 'boat' },
          { label: '继续忙吧，不打扰记账。', next: null, unlockSeal: 'seal_dock' },
        ],
      },
      grain: {
        text: '朝廷岁漕东南六百万石粮米，全靠这条大汴河贯通淮泗直抵东京！没有汴河，哪养得活京师百余万口人！',
        options: [{ label: '真是帝国的命脉！', next: null, unlockSeal: 'seal_dock' }],
      },
      boat: {
        text: '汴河泥沙重、水浅弯急，江南大船换了平底方梢的汴河浅水漕船才不会搁浅，舱里一次能装好几百石米！',
        options: [{ label: '原是如此精妙。', next: null, unlockSeal: 'seal_dock' }],
      },
    },
  },
  {
    id: 'npc_porter',
    name: '码头脚夫 · 赵铁肩',
    role: 'boatman',
    title: '汴河扛包壮汉',
    x: 76.5,
    z: -7.5,
    rotY: Math.PI * 0.9,
    sealId: 'seal_dock',
    nodes: {
      start: {
        text: '嘿哟！一麻袋一百二十斤，从跳板踩上码头栈桥，腰背可不能松劲儿。官人小心脚下栈桥木板！',
        options: [
          { label: '一日能挣多少贯钱？', next: 'wage' },
          { label: '壮士好气力！', next: null, unlockSeal: 'seal_dock' },
        ],
      },
      wage: {
        text: '手脚勤快的一天能扛三四十趟，挣个二三百文铜钱，够去十千脚店切二斤熟肉、温一壶村醪了！',
        options: [{ label: '劳苦功高，敬你一礼！', next: null, unlockSeal: 'seal_dock' }],
      },
    },
  },
  {
    id: 'npc_boatman',
    name: '大船梢公 · 陈水生',
    role: 'boatman',
    title: '虹桥过桥危船掌舵',
    x: 12.2,
    z: -2.2,
    rotY: Math.PI * 0.35,
    sealId: 'seal_bridge',
    nodes: {
      start: {
        text: '快！把长桅杆再放低些！船头那两位撑住篙子，前面汴河水急，偏了半尺可就要蹭上虹桥大梁了！',
        options: [
          { label: '这大船怎么不早些落帆收桅？', next: 'crisis' },
          { label: '虹桥没有桥墩，船只果然好过？', next: 'arch' },
          { label: '祝你们平安穿过桥洞！', next: null, unlockSeal: 'seal_bridge' },
        ],
      },
      crisis: {
        text: '顺水推船来得太猛，伙计们刚刚七手八脚把高桅放倒！桥上好些人还扔下绳索帮咱们牵引呢，好悬好悬！',
        options: [{ label: '全城齐心化险为夷，真乃奇观！', next: null, unlockSeal: 'seal_bridge' }],
      },
      arch: {
        text: '正是！若是石墩桥，水急浪大早冲垮了。这虹桥全凭圆木横纵穿插架成飞虹，河心一根柱子都没有，再大的漕船也能钻过去！',
        options: [{ label: '古代工匠巧夺天工！', next: null, unlockSeal: 'seal_bridge' }],
      },
    },
  },
  {
    id: 'npc_scissors',
    name: '王家刀剪 · 王二剪',
    role: 'merchant',
    title: '虹桥桥面百货摊主',
    x: -4.0,
    z: -1.70,
    rotY: 0.35,
    sealId: 'seal_bridge',
    nodes: {
      start: {
        text: '瞧一瞧看一看啰！精钢打造的王家剪刀、雕花木梳、清明香囊！站在虹桥顶上摆摊，南来北往的客官都得从我这儿过！',
        options: [
          { label: '桥面本来是行道，官府许你们摆摊？', next: 'market' },
          { label: '听闻桥上有轿马相争？', next: 'clash' },
          { label: '生意兴隆！', next: null, unlockSeal: 'seal_bridge' },
        ],
      },
      market: {
        text: '哈哈，东京自仁宗朝以来早就拆了坊墙，白天黑夜随处成市！只要不把中间通道堵死，城巡官兵也睁一只眼闭一只眼。',
        options: [{ label: '难怪宋代市井这般鲜活！', next: null, unlockSeal: 'seal_bridge' }],
      },
      clash: {
        text: '刚才东头一位骑马的武将撞上西头坐轿的文官，两拨人谁也不肯让道，吵得不可开交，倒把桥下过船的险情衬得更热闹了！',
        options: [{ label: '真是画中妙笔！', next: null, unlockSeal: 'seal_bridge' }],
      },
    },
  },
  {
    id: 'npc_storyteller',
    name: '说书先生 · 刘半仙',
    role: 'scholar',
    title: '虹桥东坡茶摊说书人',
    x: 19.6,
    z: 3.1,
    rotY: Math.PI * 0.85,
    sealId: 'seal_bridge',
    nodes: {
      start: {
        text: '惊堂木一拍，诸位听我道来这虹桥来历——昔年青州兵马都监创飞桥之制，叠木成拱，不假一柱而飞跨汴水！',
        options: [
          { label: '这虹桥究竟为何不用桥墩？', next: 'tech' },
          { label: '先生说得精彩，告辞！', next: null, unlockSeal: 'seal_bridge' },
        ],
      },
      tech: {
        text: '两套木拱肋交错咬合，再以横枋死死箍紧，越是人车重压，木梁彼此顶得越紧实！这便是北宋绝技「贯木拱」！',
        options: [{ label: '佩服佩服！', next: null, unlockSeal: 'seal_bridge' }],
      },
    },
  },
  {
    id: 'npc_waiter',
    name: '脚店伙计 · 小顺子',
    role: 'merchant',
    title: '十千脚店跑堂',
    x: 24.0,
    z: 4.8,
    rotY: Math.PI,
    sealId: 'seal_bridge',
    nodes: {
      start: {
        text: '客官里边请！「十千脚店」虽比不得城里七十二家「正店」能自家酿酒，可咱家从孙羊正店进的头等羊羔酒也是一绝！',
        options: [
          { label: '宋代「正店」与「脚店」有何分别？', next: 'distinction' },
          { label: '一会儿再来讨碗水喝。', next: null },
        ],
      },
      distinction: {
        text: '朝廷行官酒专卖，只有获准挂彩楼欢门的「正店」才许自酿并批发酒曲；咱们「脚店」就得向正店批发美酒零售，绝不敢私酿一滴！',
        options: [{ label: '宋代商制果然考究！', next: null }],
      },
    },
  },
  {
    id: 'npc_guard',
    name: '守城老卒 · 周班头',
    role: 'boatman',
    title: '汴京城门军士',
    x: -63.5,
    z: 2.7,
    rotY: -Math.PI * 0.35,
    sealId: 'seal_gate',
    nodes: {
      start: {
        text: '进城还是出城呀？大门洞七米多宽敞开着呢！只要不是夹带私盐违禁之物，牵驼挑担自管往里走便是。',
        options: [
          { label: '怎么城门连盘查卫兵都这么少？', next: 'defense' },
          { label: '护城河外面还有商税院？', next: 'tax' },
          { label: '多谢班头放行！', next: null, unlockSeal: 'seal_gate' },
        ],
      },
      defense: {
        text: '（压低声音）太平承平太久啦，上头只顾着催收商税，城墙垛口年久失修都没人催修，也就我这老卒还天天站在这儿看门……',
        options: [{ label: '张择端公笔下的忧患深意，竟在于此……', next: null, unlockSeal: 'seal_gate' }],
      },
      tax: {
        text: '城门南头设有税务公房，过往商旅运布匹药材都要报税登记，写好税单盖了朱印才放进城门。',
        options: [{ label: '明白，这便进城一观！', next: null, unlockSeal: 'seal_gate' }],
      },
    },
  },
  {
    id: 'npc_camel_merchant',
    name: '西域胡商 · 康掌柜',
    role: 'merchant',
    title: '入城丝路驼队商贾',
    x: -76.5,
    z: -3.2,
    rotY: Math.PI * 0.1,
    sealId: 'seal_gate',
    nodes: {
      start: {
        text: '胡商行礼了！这几头双峰骆驼从河西一路跋涉数千里，驮着乳香、琥珀与西域地毯赶在清明大市前穿过汴京城门！',
        options: [
          { label: '这些西域香料卖往何处？', next: 'spice' },
          { label: '祝掌柜在汴京赚得盆满钵满！', next: null, unlockSeal: 'seal_gate' },
        ],
      },
      spice: {
        text: '全卖给前面大街上的香药铺与赵太丞医馆啦！东京富贵人家最喜焚香配药，咱们跑这一趟绝不亏！',
        options: [{ label: '丝路驼铃响彻东京，好不气派！', next: null, unlockSeal: 'seal_gate' }],
      },
    },
  },
  {
    id: 'npc_doctor',
    name: '医馆大夫 · 赵太丞',
    role: 'scholar',
    title: '赵太丞家医馆名医',
    x: -88.0,
    z: -5.8,
    rotY: Math.PI,
    sealId: 'seal_tavern',
    nodes: {
      start: {
        text: '医者仁心，本堂专治「治酒所伤真方集香丸」！汴京城里酒楼林立，每逢清明饮宴醉酒积食之人最多，皆来讨一丸醒酒药。',
        options: [
          { label: '敢问「太丞」是何官衔？', next: 'title' },
          { label: '清明时节养生有何讲究？', next: 'health' },
          { label: '拜别赵大夫！', next: null, unlockSeal: 'seal_tavern' },
        ],
      },
      title: {
        text: '太医局下设太医丞，老夫曾供职太医局，如今在城中开馆济世，药柜里备齐了《太平惠民和剂局方》里的丸散膏丹。',
        options: [{ label: '大宋官药局方真是惠及百姓！', next: null, unlockSeal: 'seal_tavern' }],
      },
      health: {
        text: '春季肝木生发，宜踏青舒怀，少贪烈酒厚味；走累了便在街边青石井旁歇脚饮口甘泉。',
        options: [{ label: '谨记大夫金玉良言！', next: null, unlockSeal: 'seal_tavern' }],
      },
    },
  },
  {
    id: 'npc_tavern_owner',
    name: '孙羊正店 · 孙掌柜',
    role: 'merchant',
    title: '东京七十二正店大东家',
    x: -120.0,
    z: -5.4,
    rotY: Math.PI,
    sealId: 'seal_tavern',
    nodes: {
      start: {
        text: '欢迎贵客光临「孙羊正店」！抬头瞧瞧门前这三层高的「彩楼欢门」与高挑酒旗，东京城里最体面的高档酒楼莫过于此！',
        options: [
          { label: '这「彩楼欢门」真气派，作何用途？', next: 'huanmen' },
          { label: '孙羊正店都有哪些招牌名菜美酒？', next: 'menu' },
          { label: '不愧是《清明上河图》压轴名楼！', next: null, unlockSeal: 'seal_tavern' },
        ],
      },
      huanmen: {
        text: '彩楼欢门是用彩绘杉木竹竿搭出的迎宾大门楼，夜里挂上百余盏琉璃纱灯，十里长街外就能一眼望见！凡有彩楼者，必是朝廷敕许的「正店」。',
        options: [{ label: '难怪傍晚点灯后宛如不夜天！', next: null, unlockSeal: 'seal_tavern' }],
      },
      menu: {
        text: '本店自酿「羊羔酒」「眉寿酒」，下酒菜有水晶脍、莲花鸭签、旋炙肥羊！楼上雅座还能俯瞰整条宣德大街与西域驼队呢。',
        options: [{ label: '若得复游汴京，定要登楼痛饮！', next: null, unlockSeal: 'seal_tavern' }],
      },
    },
  },
];

/**
 * 20 位沿街漫步的多样化市井行人路径 (6 类独立服饰面貌，绝不千人一面)
 */
export const WALKING_CITIZEN_PATHS = [
  // 东郊路行人
  { model: 'citizen_peddler.glb', z: -0.8, minX: 98, maxX: 138, speed: 1.1, phase: 0.1 },
  { model: 'citizen_lady.glb', z: 1.6, minX: 96, maxX: 135, speed: 0.95, phase: 1.9 },
  { model: 'citizen_monk.glb', z: 0.4, minX: 100, maxX: 130, speed: 0.9, phase: 3.1 },
  // 汴河码头街行人
  { model: 'citizen_porter.glb', z: -1.6, minX: 34, maxX: 84, speed: 1.25, phase: 0.5 },
  { model: 'citizen_artisan.glb', z: 1.4, minX: 36, maxX: 82, speed: 1.1, phase: 2.3 },
  { model: 'citizen_peddler.glb', z: 2.6, minX: 40, maxX: 80, speed: 1.2, phase: 4.1 },
  { model: 'citizen_scholar.glb', z: -0.2, minX: 35, maxX: 78, speed: 0.95, phase: 5.2 },
  // 跨虹桥往来行人走桥面中央，避开两侧摊位和轿马。
  { model: 'citizen_scholar.glb', z: -0.35, minX: -19, maxX: 20, speed: 1.05, phase: 0.8 },
  { model: 'citizen_lady.glb', z: 0.22, minX: -18, maxX: 21, speed: 1.0, phase: 2.7 },
  { model: 'citizen_porter.glb', z: 0.65, minX: -17, maxX: 18, speed: 1.2, phase: 4.6 },
  // 城门内外通行人群
  { model: 'citizen_peddler.glb', z: 1.2, minX: -86, maxX: -38, speed: 1.15, phase: 0.3 },
  { model: 'citizen_monk.glb', z: -0.6, minX: -84, maxX: -40, speed: 1.0, phase: 2.1 },
  { model: 'citizen_scholar.glb', z: 1.8, minX: -82, maxX: -42, speed: 1.0, phase: 3.9 },
  // 汴京城内繁华大街行人
  { model: 'citizen_lady.glb', z: -1.8, minX: -135, maxX: -80, speed: 1.0, phase: 1.2 },
  { model: 'citizen_artisan.glb', z: 2.0, minX: -134, maxX: -82, speed: 1.15, phase: 2.9 },
  { model: 'citizen_peddler.glb', z: 0.3, minX: -132, maxX: -85, speed: 1.2, phase: 4.4 },
  { model: 'citizen_scholar.glb', z: -2.6, minX: -130, maxX: -88, speed: 0.95, phase: 5.5 },
  { model: 'citizen_monk.glb', z: 3.1, minX: -133, maxX: -86, speed: 1.05, phase: 0.7 },
  // 码头栈桥来回扛货脚夫
  { model: 'citizen_porter.glb', x: 59.5, minZ: -10.8, maxZ: -5.2, axis: 'z', speed: 1.0, phase: 1.4 },
  { model: 'citizen_artisan.glb', x: 76.5, minZ: -10.8, maxZ: -5.2, axis: 'z', speed: 0.95, phase: 3.6 },
];
