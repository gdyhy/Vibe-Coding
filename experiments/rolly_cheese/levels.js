// 3-Part xQc Rolly Worlds (Small Sewer, Sky Course, Sunny Park) + 5 Wheel Presets + Editor Catalog

export const WHEEL_PRESETS = {
  cap: {
    id: 'cap',
    name: '红星瓶盖',
    radius: 0.62,
    halfWidth: 0.14,
    accel: 30,
    maxSpeed: 14.0,
    grip: 4.4,
    minJump: 6.9,
    maxJump: 12.8,
    chargeTime: 0.62,
    bounce: 0.18,
    turnRate: 3.3,
    stability: 0.82,
    desc: '1号位：极速红星瓶盖，转向灵活'
  },
  pblid: {
    id: 'pblid',
    name: '花生酱瓶盖',
    radius: 0.64,
    halfWidth: 0.21,
    accel: 27,
    maxSpeed: 12.0,
    grip: 9.0,
    minJump: 6.1,
    maxJump: 11.8,
    chargeTime: 0.54,
    bounce: 0.08,
    turnRate: 3.1,
    stability: 1.1,
    desc: '2号位：蓄力快，抓地强，适合窄桥转向'
  },
  donut: {
    id: 'donut',
    name: '糖霜甜甜圈',
    radius: 0.68,
    halfWidth: 0.23,
    accel: 24,
    maxSpeed: 11.5,
    grip: 8.5,
    minJump: 7.1,
    maxJump: 13.2,
    chargeTime: 0.8,
    bounce: 0.42,
    turnRate: 2.6,
    stability: 1.15,
    desc: '3号位：高弹力高抓地，落地自带弹跳'
  },
  tin: {
    id: 'tin',
    name: '曲奇铁盒盖',
    radius: 0.70,
    halfWidth: 0.215,
    accel: 21,
    maxSpeed: 13.5,
    grip: 5.5,
    minJump: 6.0,
    maxJump: 11.5,
    chargeTime: 0.86,
    bounce: 0.05,
    turnRate: 2.2,
    stability: 1.3,
    desc: '4号位：沉稳大惯性，抗晃动能力强'
  },
  cheese: {
    id: 'cheese',
    name: '大号瑞士奶酪轮',
    radius: 0.65,
    halfWidth: 0.22,
    accel: 26,
    maxSpeed: 12.5,
    grip: 6.5,
    minJump: 6.5,
    maxJump: 12.4,
    chargeTime: 0.72,
    bounce: 0.12,
    turnRate: 2.8,
    stability: 1.0,
    desc: '5号位：均衡手感，经典 Rolly 标配'
  }
};

export const DEFAULT_PHYSICS = {
  gravity: 26,
  minJumpScale: 1.0,
  maxJumpScale: 1.0,
  chargeTimeScale: 1.0,
  accelScale: 1.0,
  maxSpeedScale: 1.0,
  gripScale: 1.0,
  turnScale: 1.0,
  balanceSensitivity: 1.0,
  hardcoreBalance: false,
  noCheckpointMode: false,
  camDistance: 8.6,
  camHeight: 3.6,
  camFollowSpeed: 10.5
};

export const STAGES = [
  { id: 1, name: 'Stage 1 · 云海木栈道', floorY: -4, warpPos: [0, 0.5, 0] },
  { id: 2, name: 'Stage 2 · 黄色平衡木与跨栏', floorY: 0, warpPos: [0, 3.3, -21.2] },
  { id: 3, name: 'Stage 3 · 高空斜坡跳台', floorY: 3, warpPos: [-2.2, 8.2, -50.2] },
  { id: 4, name: 'Stage 4 · 保龄球瓶窄木道', floorY: 12, warpPos: [1.2, 17.8, -76.2] },
  { id: 5, name: 'Stage 5 · 红白格终点拱门', floorY: 19, warpPos: [0.5, 24.4, -106.8] }
];

export const COURSE_PLATFORMS = [
  { id: 's1_start', stage: 1, type: 'box', pos: [0, 0, 0], size: [5.5, 1.0, 6.5], material: 'wood_yellow_trim', ropes: true, label: '高空起点栈道' },
  { id: 's1_plank1', stage: 1, type: 'box', pos: [0, 0.3, -6.2], size: [2.8, 0.5, 4.2], material: 'wood_yellow_trim' },
  { id: 's1_cap_bridge', stage: 1, type: 'cylinder', pos: [0, 0.8, -11.2], size: [3.2, 0.6, 3.2], material: 'wood_yellow_trim' },
  { id: 's1_ramp1', stage: 1, type: 'ramp', pos: [0, 1.9, -16.2], size: [3.2, 0.6, 5.2], slopeX: 0.36, material: 'ramp_yellow' },
  { id: 's1_cp1', stage: 1, type: 'box', pos: [0, 2.9, -21.2], size: [4.8, 0.8, 4.8], material: 'wood_yellow_trim', ropes: true, pins: true, checkpoint: 1 },

  { id: 's2_board1', stage: 2, type: 'box', pos: [0, 3.6, -26.5], size: [4.2, 0.6, 4.2], material: 'wood_yellow_trim', pins: true },
  { id: 's2_donut1', stage: 2, type: 'cylinder', pos: [2.8, 4.5, -31.0], size: [3.4, 0.7, 3.4], material: 'hurdle_red' },
  { id: 's2_tin1', stage: 2, type: 'cylinder', pos: [2.8, 5.5, -35.8], size: [3.2, 0.8, 3.2], material: 'hurdle_blue' },
  { id: 's2_move1', stage: 2, type: 'moving', pos: [0, 6.2, -40.5], size: [3.0, 0.5, 3.0], moveAxis: 'x', moveAmp: 1.6, moveSpeed: 1.4, movePhase: 0, material: 'beam_yellow' },
  { id: 's2_move2', stage: 2, type: 'moving', pos: [-2.2, 7.0, -45.2], size: [3.0, 0.5, 3.0], moveAxis: 'x', moveAmp: 1.4, moveSpeed: 1.6, movePhase: 1.8, material: 'beam_yellow' },
  { id: 's2_cp2', stage: 2, type: 'box', pos: [-2.2, 7.8, -50.2], size: [5.0, 0.8, 5.0], material: 'wood_yellow_trim', ropes: true, checkpoint: 2 },

  { id: 's3_pot1', stage: 3, type: 'cylinder', pos: [-2.2, 8.8, -55.5], size: [3.6, 1.0, 3.6], material: 'crate_mouse' },
  { id: 's3_boost1', stage: 3, type: 'boost', pos: [-2.2, 9.4, -55.5], size: [1.8, 0.25, 1.8], boostY: 16.5, material: 'steam' },
  { id: 's3_pot_high1', stage: 3, type: 'cylinder', pos: [-2.2, 12.6, -60.2], size: [4.2, 0.9, 4.2], material: 'wood_yellow_trim', pins: true },
  { id: 's3_pan_ramp', stage: 3, type: 'ramp', pos: [1.2, 13.7, -64.8], size: [3.0, 0.5, 5.0], slopeX: 0.38, material: 'ramp_yellow' },
  { id: 's3_ladle_bridge', stage: 3, type: 'box', pos: [1.2, 14.8, -70.0], size: [1.9, 0.45, 4.6], material: 'beam_yellow' },
  { id: 's3_boost2', stage: 3, type: 'boost', pos: [1.2, 15.1, -71.5], size: [1.6, 0.25, 1.6], boostY: 16.2, material: 'steam' },
  { id: 's3_cp3', stage: 3, type: 'box', pos: [1.2, 17.4, -76.2], size: [5.0, 0.8, 5.0], material: 'wood_yellow_trim', ropes: true, checkpoint: 3 },

  { id: 's4_plank1', stage: 4, type: 'box', pos: [1.2, 18.2, -81.8], size: [1.7, 0.45, 5.0], material: 'beam_yellow' },
  { id: 's4_spice_move1', stage: 4, type: 'moving', pos: [1.2, 19.2, -87.0], size: [2.8, 0.5, 2.8], moveAxis: 'z', moveAmp: 0.9, moveSpeed: 1.5, movePhase: 0.5, material: 'crate_mouse' },
  { id: 's4_plank2', stage: 4, type: 'box', pos: [-2.0, 20.2, -91.5], size: [2.2, 0.45, 4.2], material: 'wood_yellow_trim', pins: true },
  { id: 's4_grater_ramp', stage: 4, type: 'ramp', pos: [-2.0, 21.6, -96.8], size: [2.8, 0.5, 5.4], slopeX: 0.42, material: 'ramp_yellow' },
  { id: 's4_spice_move2', stage: 4, type: 'moving', pos: [0.5, 23.0, -102.0], size: [3.0, 0.5, 3.0], moveAxis: 'x', moveAmp: 1.65, moveSpeed: 1.7, movePhase: 0, material: 'hurdle_red' },
  { id: 's4_cp4', stage: 4, type: 'box', pos: [0.5, 24.0, -106.8], size: [5.0, 0.8, 5.0], material: 'wood_yellow_trim', ropes: true, checkpoint: 4 },

  { id: 's5_step1', stage: 5, type: 'box', pos: [0.5, 25.0, -112.0], size: [3.2, 0.6, 3.5], material: 'wood_yellow_trim', pins: true },
  { id: 's5_step2', stage: 5, type: 'box', pos: [3.2, 26.2, -115.8], size: [3.0, 0.6, 3.2], material: 'hurdle_blue' },
  { id: 's5_step3', stage: 5, type: 'box', pos: [0.5, 27.4, -119.6], size: [3.0, 0.6, 3.2], material: 'beam_yellow' },
  { id: 's5_boost_final', stage: 5, type: 'boost', pos: [0.5, 27.8, -120.2], size: [1.8, 0.25, 1.8], boostY: 20.5, material: 'steam' },
  { id: 's5_altar', stage: 5, type: 'box', pos: [0.5, 31.2, -125.5], size: [7.0, 1.0, 7.0], material: 'wood_yellow_trim', ropes: true, goal: true, label: '高空终点拱门' }
];

export const WORLDS = {
  sewer: {
    id: 'sewer',
    name: 'Small Sewer · 下水道',
    theme: 'dark',
    mist: 0.45,
    floorY: -5.5,
    spawnPos: [0, 0.5, 0],
    defaultWheel: 'cap',
    platforms: [
      { id: 'sw_start', stage: 1, type: 'box', pos: [0, 0, 0], size: [5.2, 1.0, 5.6], material: 'stone', label: '下水道起点' },
      { id: 'sw_tire', stage: 1, type: 'cylinder', pos: [0, 0.15, -6.4], size: [5.8, 0.6, 5.8], material: 'tire_puddle', sludge: true },
      { id: 'sw_leaf1', stage: 1, type: 'cylinder', pos: [-1.1, 0.52, -4.8], size: [1.6, 0.14, 1.6], material: 'leaf', leaf: true },
      { id: 'sw_leaf2', stage: 1, type: 'cylinder', pos: [0.9, 0.54, -6.4], size: [1.7, 0.14, 1.7], material: 'leaf', leaf: true },
      { id: 'sw_leaf3', stage: 1, type: 'cylinder', pos: [-0.3, 0.54, -8.1], size: [1.6, 0.14, 1.6], material: 'leaf', leaf: true },
      { id: 'sw_paint', stage: 1, type: 'cylinder', pos: [0, 1.1, -12.2], size: [3.0, 1.2, 3.0], material: 'paint_can' },
      { id: 'sw_pipe_ramp', stage: 1, type: 'ramp', pos: [0, 2.5, -17.5], size: [2.4, 0.6, 5.4], slopeX: 0.36, material: 'matchbox_pipe' },
      { id: 'sw_coins', stage: 1, type: 'cylinder', pos: [0, 3.55, -22.2], size: [3.2, 0.9, 3.2], material: 'coin_stack', checkpoint: 1 },
      { id: 'sw_hazard_ramp', stage: 2, type: 'ramp', pos: [0, 4.9, -27.6], size: [2.8, 0.5, 5.2], slopeX: 0.38, material: 'hazard_ramp' },
      { id: 'sw_spoon', stage: 2, type: 'cylinder', pos: [0, 5.9, -32.8], size: [3.8, 0.8, 3.8], material: 'spoon_basin' },
      { id: 'sw_beam', stage: 2, type: 'box', pos: [0, 6.6, -38.6], size: [1.5, 0.45, 5.6], material: 'beam_yellow' },
      { id: 'sw_boost', stage: 2, type: 'boost', pos: [0, 6.9, -40.8], size: [1.6, 0.25, 1.6], boostY: 16.5, material: 'steam' },
      { id: 'sw_goal', stage: 3, type: 'cylinder', pos: [0, 9.8, -46.2], size: [5.4, 0.9, 5.4], material: 'manhole_goal', goal: true, label: '下水道井盖终点' }
    ]
  },
  sky: {
    id: 'sky',
    name: 'Sky Course · 高空云海',
    theme: 'day',
    mist: 0.15,
    floorY: -4,
    spawnPos: [0, 0.5, 0],
    defaultWheel: 'cheese',
    platforms: COURSE_PLATFORMS
  },
  park: {
    id: 'park',
    name: 'Sunny Park · 阳光公园',
    theme: 'day',
    mist: 0.12,
    floorY: -4.5,
    spawnPos: [0, 0.5, 0],
    defaultWheel: 'donut',
    platforms: [
      { id: 'pk_start', stage: 1, type: 'box', pos: [0, 0, 0], size: [6.0, 1.0, 6.2], material: 'grass_lawn', label: '阳光草坪起点' },
      { id: 'pk_plank1', stage: 1, type: 'box', pos: [0, 0.5, -6.2], size: [2.6, 0.45, 4.6], material: 'wood_yellow_trim' },
      { id: 'pk_barrel', stage: 1, type: 'cylinder', pos: [0, 1.3, -11.4], size: [3.2, 1.4, 3.2], material: 'barrel_hazard' },
      { id: 'pk_molaro', stage: 1, type: 'ramp', pos: [0, 2.8, -17.2], size: [3.4, 0.6, 6.0], slopeX: 0.40, material: 'molaro_ramp' },
      { id: 'pk_squeak', stage: 2, type: 'cylinder', pos: [0, 4.1, -22.8], size: [3.4, 0.9, 3.4], material: 'squeak_bottle', checkpoint: 1 },
      { id: 'pk_move1', stage: 2, type: 'moving', pos: [0, 4.9, -28.2], size: [2.8, 0.5, 2.8], moveAxis: 'x', moveAmp: 2.0, moveSpeed: 1.5, movePhase: 0, material: 'beam_yellow' },
      { id: 'pk_soda', stage: 2, type: 'cylinder', pos: [0, 5.7, -33.6], size: [3.0, 1.0, 3.0], material: 'soda_can' },
      { id: 'pk_goal', stage: 3, type: 'box', pos: [0, 6.6, -40.0], size: [6.5, 1.0, 6.5], material: 'grass_lawn', goal: true, label: '公园终点拱门' }
    ]
  }
};

export const EDITOR_CATALOG = [
  { key: 'wood_plank', name: '木栈道板', type: 'box', size: [3.2, 0.5, 4.8], material: 'wood_yellow_trim' },
  { key: 'ramp_yellow', name: '黄色斜坡', type: 'ramp', size: [3.0, 0.5, 5.2], slopeX: 0.36, material: 'ramp_yellow' },
  { key: 'hazard_ramp', name: '警示斜坡', type: 'ramp', size: [2.8, 0.5, 5.2], slopeX: 0.38, material: 'hazard_ramp' },
  { key: 'beam_yellow', name: '黄色平衡木', type: 'box', size: [1.6, 0.45, 5.0], material: 'beam_yellow' },
  { key: 'tire_puddle', name: '轮胎泥潭', type: 'cylinder', size: [5.4, 0.6, 5.4], material: 'tire_puddle', sludge: true },
  { key: 'leaf', name: '漂浮落叶', type: 'cylinder', size: [1.7, 0.14, 1.7], material: 'leaf', leaf: true },
  { key: 'paint_can', name: '油漆桶', type: 'cylinder', size: [3.0, 1.2, 3.0], material: 'paint_can' },
  { key: 'coin_stack', name: '银币堆', type: 'cylinder', size: [3.2, 0.9, 3.2], material: 'coin_stack' },
  { key: 'soda_can', name: '易拉罐', type: 'cylinder', size: [3.0, 1.0, 3.0], material: 'soda_can' },
  { key: 'barrel_hazard', name: '黄色警示桶', type: 'cylinder', size: [3.2, 1.4, 3.2], material: 'barrel_hazard' },
  { key: 'steam_boost', name: '蒸汽跳台', type: 'boost', size: [1.8, 0.25, 1.8], boostY: 16.5, material: 'steam' },
  { key: 'goal_arch', name: '终点拱门', type: 'box', size: [6.0, 1.0, 6.0], material: 'wood_yellow_trim', goal: true }
];
