/**
 * 全立体 3D 地被生态系统（《清明上河图》宋画设色风格）
 * 彻底取代地面平面草花贴图，由 4 层独立立体 3D 植被网格构成（共 28,400+ 立体植物体）：
 *  1. 22,000 簇超密 3D 弯曲草叶地毯（18,000 近中景密集区 + 4,000 外延草野宽簇）
 *  2. 2,000 簇 3D 高挺弧形河畔芦苇
 *  3. 3,200 簇 3D 多瓣立体春野花（绿茎 + 5 瓣花冠 + 金黄花蕊，鹅黄/素白/淡粉聚落分布）
 *  4. 1,200 簇 3D 立体阔叶野草/蕨草丛（穿插树干根部与篱笆脚下）
 */
import * as THREE from 'three';
import {
  DOCK_PIERS,
  getRiverCenterZ,
  getRiverHalfWidth,
  getTerrainFloorHeight,
  getWaterSignedDistance,
} from './terrain.js';

function createSeededRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

/**
 * 构造一簇真实弧形弯折的 3D 草叶几何体
 */
function buildGrassClumpGeometry(bladesPerClump = 7, baseWidth = 0.055, baseHeight = 0.40, spread = 0.28) {
  const segs = 3;
  const positions = [];
  const normals = [];
  const bladeHeightAttr = [];
  const bladeShadeAttr = [];
  const indices = [];

  const rng = createSeededRandom(5201);
  let vertOffset = 0;

  for (let b = 0; b < bladesPerClump; b++) {
    const ox = (rng() - 0.5) * spread * 2;
    const oz = (rng() - 0.5) * spread * 2;
    const yaw = rng() * Math.PI * 2;
    const cosY = Math.cos(yaw);
    const sinY = Math.sin(yaw);

    const h = baseHeight * (0.72 + rng() * 0.65);
    const w = baseWidth * (0.85 + rng() * 0.45);
    const bend = 0.11 + rng() * 0.16;
    const shade = rng();

    for (let s = 0; s < segs; s++) {
      const t = s / segs;
      const halfW = w * 0.5 * (1.0 - t * 0.80);
      const py = h * t;
      const forward = bend * t * t;

      const lx0 = -halfW;
      const lx1 = halfW;
      positions.push(
        ox + lx0 * cosY + forward * sinY, py, oz - lx0 * sinY + forward * cosY,
        ox + lx1 * cosY + forward * sinY, py, oz - lx1 * sinY + forward * cosY
      );
      normals.push(sinY * 0.25, 0.94, cosY * 0.25, sinY * 0.25, 0.94, cosY * 0.25);
      bladeHeightAttr.push(t, t);
      bladeShadeAttr.push(shade, shade);
    }

    positions.push(ox + bend * sinY, h, oz + bend * cosY);
    normals.push(sinY * 0.35, 0.90, cosY * 0.35);
    bladeHeightAttr.push(1.0);
    bladeShadeAttr.push(shade);

    for (let s = 0; s < segs - 1; s++) {
      const i0 = vertOffset + s * 2;
      indices.push(i0, i0 + 1, i0 + 2, i0 + 1, i0 + 3, i0 + 2);
    }
    const topBase = vertOffset + (segs - 1) * 2;
    indices.push(topBase, topBase + 1, topBase + 2);
    vertOffset += segs * 2 + 1;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('aBladeHeight', new THREE.Float32BufferAttribute(bladeHeightAttr, 1));
  geo.setAttribute('aBladeShade', new THREE.Float32BufferAttribute(bladeShadeAttr, 1));
  geo.setIndex(indices);
  return geo;
}

/**
 * 构造 3D 多瓣春野花簇几何体 (2 枝分叉绿茎 + 2 朵 5 瓣立体花冠 + 2 枚金黄花蕊)
 * 附带 vertex color 区分绿茎与花瓣，搭配 instanceColor 实现鹅黄/素白/淡粉三色野花
 */
function buildFlowerClumpGeometry() {
  const positions = [];
  const normals = [];
  const colors = [];
  const heightAttr = [];
  const indices = [];
  let vo = 0;

  const stems = [
    { x: -0.05, z: 0.02, h: 0.36, tiltX: -0.04, tiltZ: 0.03, scale: 1.0 },
    { x: 0.06, z: -0.03, h: 0.28, tiltX: 0.05, tiltZ: -0.03, scale: 0.85 },
  ];

  for (const st of stems) {
    // 1. 立体三棱柱绿茎
    const sw = 0.014;
    const basePts = [
      [st.x - sw, 0, st.z - sw],
      [st.x + sw, 0, st.z - sw],
      [st.x, 0, st.z + sw],
      [st.x + st.tiltX - sw * 0.5, st.h, st.z + st.tiltZ - sw * 0.5],
      [st.x + st.tiltX + sw * 0.5, st.h, st.z + st.tiltZ - sw * 0.5],
      [st.x + st.tiltX, st.h, st.z + st.tiltZ + sw * 0.5],
    ];
    for (let i = 0; i < 6; i++) {
      positions.push(...basePts[i]);
      normals.push(0, 1, 0);
      colors.push(0.28, 0.44, 0.22); // 深绿茎叶色 (与 instanceColor 相乘保持偏绿)
      heightAttr.push(i < 3 ? 0.0 : 0.85);
    }
    for (let k = 0; k < 3; k++) {
      const nk = (k + 1) % 3;
      indices.push(vo + k, vo + nk, vo + 3 + nk, vo + k, vo + 3 + nk, vo + 3 + k);
    }
    vo += 6;

    // 2. 五瓣立体展开花冠 (颜色为纯白 1,1,1 以便 instanceColor 染色为鹅黄/素白/淡粉)
    const fx = st.x + st.tiltX;
    const fz = st.z + st.tiltZ;
    const fy = st.h;
    const centerIdx = vo;
    positions.push(fx, fy - 0.01, fz);
    normals.push(0, 1, 0);
    colors.push(0.95, 0.78, 0.25); // 暖金花蕊
    heightAttr.push(1.0);
    vo++;

    const petalR = 0.068 * st.scale;
    for (let p = 0; p < 5; p++) {
      const a0 = (p / 5) * Math.PI * 2;
      const a1 = a0 - 0.38;
      const a2 = a0 + 0.38;
      const tipX = fx + Math.cos(a0) * petalR;
      const tipZ = fz + Math.sin(a0) * petalR;
      const lX = fx + Math.cos(a1) * petalR * 0.62;
      const lZ = fz + Math.sin(a1) * petalR * 0.62;
      const rX = fx + Math.cos(a2) * petalR * 0.62;
      const rZ = fz + Math.sin(a2) * petalR * 0.62;
      positions.push(lX, fy + 0.012, lZ, tipX, fy + 0.024, tipZ, rX, fy + 0.012, rZ);
      normals.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
      colors.push(1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0);
      heightAttr.push(1.0, 1.0, 1.0);
      indices.push(centerIdx, vo, vo + 1, centerIdx, vo + 1, vo + 2);
      vo += 3;
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geo.setAttribute('aBladeHeight', new THREE.Float32BufferAttribute(heightAttr, 1));
  geo.setIndex(indices);
  return geo;
}

function createGrassShaderMaterial(uniforms, palette) {
  const vertexShader = /* glsl */ `
    attribute float aBladeHeight;
    attribute float aBladeShade;

    varying float vHeight;
    varying float vShade;
    varying vec3 vWorldPos;
    varying vec3 vNormalDir;

    uniform float uTime;
    uniform vec3 uPlayerPos;
    uniform float uWindStrength;

    void main() {
      vHeight = aBladeHeight;
      vShade = aBladeShade;

      vec4 instWorld = modelMatrix * instanceMatrix * vec4(position, 1.0);

      float waveA = sin(instWorld.x * 0.16 + instWorld.z * 0.11 - uTime * 1.85);
      float waveB = cos(instWorld.x * 0.31 - instWorld.z * 0.23 - uTime * 2.4);
      float gust = 0.55 + 0.45 * sin(instWorld.x * 0.05 + uTime * 0.6);
      float bendFactor = aBladeHeight * aBladeHeight * uWindStrength;

      instWorld.x += (waveA * 0.16 + waveB * 0.08) * gust * bendFactor;
      instWorld.z += (waveB * 0.12 - waveA * 0.06) * gust * bendFactor;

      vec2 toBlade = instWorld.xz - uPlayerPos.xz;
      float pDist = length(toBlade);
      if (pDist < 1.15 && pDist > 0.001) {
        float push = (1.0 - pDist / 1.15);
        push = push * push * aBladeHeight;
        vec2 dir = toBlade / pDist;
        instWorld.xz += dir * push * 0.40;
        instWorld.y -= push * 0.22;
      }

      vWorldPos = instWorld.xyz;
      vNormalDir = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal);
      gl_Position = projectionMatrix * viewMatrix * instWorld;
    }
  `;

  const fragmentShader = /* glsl */ `
    varying float vHeight;
    varying float vShade;
    varying vec3 vWorldPos;
    varying vec3 vNormalDir;

    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform vec3 uSkyColor;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    uniform float uAmbientScale;

    void main() {
      vec3 rootCol = vec3(${palette.root[0]}, ${palette.root[1]}, ${palette.root[2]});
      vec3 midA = vec3(${palette.midA[0]}, ${palette.midA[1]}, ${palette.midA[2]});
      vec3 midB = vec3(${palette.midB[0]}, ${palette.midB[1]}, ${palette.midB[2]});
      vec3 tipCol = vec3(${palette.tip[0]}, ${palette.tip[1]}, ${palette.tip[2]});

      vec3 midCol = mix(midA, midB, vShade);
      vec3 albedo = mix(rootCol, midCol, smoothstep(0.0, 0.50, vHeight));
      albedo = mix(albedo, tipCol, smoothstep(0.55, 1.0, vHeight));

      float ao = mix(0.45, 1.0, smoothstep(0.0, 0.65, vHeight));
      float ndl = dot(normalize(vNormalDir), uSunDir) * 0.5 + 0.5;
      vec3 light = (uSkyColor * 0.52 + uSunColor * ndl * 0.72) * uAmbientScale;

      vec3 viewDir = normalize(cameraPosition - vWorldPos);
      float backLight = pow(clamp(dot(viewDir, -uSunDir), 0.0, 1.0), 2.8);
      vec3 sss = uSunColor * backLight * vHeight * 0.45 * uAmbientScale;

      vec3 col = albedo * ao * light + sss;
      float dist = length(cameraPosition - vWorldPos);
      float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
      col = mix(col, uFogColor, clamp(fogFactor, 0.0, 1.0));

      gl_FragColor = vec4(col, 1.0);
    }
  `;

  return new THREE.ShaderMaterial({
    uniforms,
    vertexShader,
    fragmentShader,
    side: THREE.DoubleSide,
  });
}

function createFlowerShaderMaterial(uniforms) {
  const vertexShader = /* glsl */ `
    attribute float aBladeHeight;
    varying vec3 vColor;
    varying float vHeight;
    varying vec3 vWorldPos;

    uniform float uTime;
    uniform vec3 uPlayerPos;

    void main() {
      vHeight = aBladeHeight;
      // 绿茎保留原色，花冠乘上 instanceColor (鹅黄/素白/淡粉)
      #ifdef USE_INSTANCING_COLOR
        vColor = mix(color, color * instanceColor, smoothstep(0.86, 0.98, aBladeHeight));
      #else
        vColor = color;
      #endif

      vec4 instWorld = modelMatrix * instanceMatrix * vec4(position, 1.0);
      float wave = sin(instWorld.x * 0.16 + instWorld.z * 0.11 - uTime * 1.85);
      instWorld.x += wave * 0.12 * aBladeHeight;

      vec2 toPlayer = instWorld.xz - uPlayerPos.xz;
      float pDist = length(toPlayer);
      if (pDist < 1.15 && pDist > 0.001) {
        float push = (1.0 - pDist / 1.15);
        push = push * push * aBladeHeight;
        instWorld.xz += (toPlayer / pDist) * push * 0.34;
        instWorld.y -= push * 0.18;
      }

      vWorldPos = instWorld.xyz;
      gl_Position = projectionMatrix * viewMatrix * instWorld;
    }
  `;

  const fragmentShader = /* glsl */ `
    varying vec3 vColor;
    varying float vHeight;
    varying vec3 vWorldPos;

    uniform vec3 uSunColor;
    uniform vec3 uSkyColor;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    uniform float uAmbientScale;

    void main() {
      float ao = mix(0.55, 1.0, vHeight);
      vec3 light = (uSkyColor * 0.62 + uSunColor * 0.55) * uAmbientScale;
      vec3 col = vColor * ao * light;

      float dist = length(cameraPosition - vWorldPos);
      float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
      col = mix(col, uFogColor, clamp(fogFactor, 0.0, 1.0));
      gl_FragColor = vec4(col, 1.0);
    }
  `;

  return new THREE.ShaderMaterial({
    uniforms,
    vertexShader,
    fragmentShader,
    vertexColors: true,
    side: THREE.DoubleSide,
  });
}

function isInsideBuildingBox(x, z, boxes) {
  for (const b of boxes) {
    if (b.tag !== 'building' && b.tag !== 'gate_wall' && b.tag !== 'paifang_pillar' && b.hx < 1.0) continue;
    const dx = x - b.cx;
    const dz = z - b.cz;
    const c = Math.cos(b.rotY);
    const s = Math.sin(b.rotY);
    const lx = dx * c - dz * s;
    const lz = dx * s + dz * c;
    const margin = b.tag === 'building' || b.tag === 'gate_wall' ? 1.35 : 0.75;
    if (Math.abs(lx) < b.hx + margin && Math.abs(lz) < b.hz + margin) {
      return true;
    }
  }
  return false;
}

export class GrassSystem {
  constructor(scene) {
    this.scene = scene;
    this.grassMesh = null;
    this.reedMesh = null;
    this.broadGrassMesh = null;
    this.flowerMesh = null;
    this.sharedUniforms = {
      uTime: { value: 0 },
      uPlayerPos: { value: new THREE.Vector3(136, 0, 1.5) },
      uWindStrength: { value: 1.0 },
      uSunDir: { value: new THREE.Vector3(0.55, 0.72, 0.38).normalize() },
      uSunColor: { value: new THREE.Color(0xfff0d0) },
      uSkyColor: { value: new THREE.Color(0xf7eed8) },
      uFogColor: { value: new THREE.Color(0xddd0b2) },
      uFogDensity: { value: 0.0026 },
      uAmbientScale: { value: 1.0 },
    };
  }

  build(collisionWorld) {
    const rng = createSeededRandom(202612);
    const boxes = collisionWorld ? collisionWorld.boxes : [];
    const dummy = new THREE.Object3D();

    // =========================================================
    // 1. 22,000 簇超密 3D 弯曲草叶地毯 (近中景 18,000 + 外延远景 4,000)
    // =========================================================
    const grassCount = 22000;
    const grassGeo = buildGrassClumpGeometry(7, 0.056, 0.38, 0.28);
    const grassMat = createGrassShaderMaterial(this.sharedUniforms, {
      root: ['0.22', '0.26', '0.14'],
      midA: ['0.36', '0.49', '0.24'],
      midB: ['0.52', '0.54', '0.28'],
      tip: ['0.68', '0.68', '0.38'],
    });
    this.grassMesh = new THREE.InstancedMesh(grassGeo, grassMat, grassCount);
    this.grassMesh.frustumCulled = false;

    let placed = 0;
    let attempts = 0;
    while (placed < grassCount && attempts < grassCount * 6) {
      attempts++;
      const isOuter = placed >= 18000;
      const x = isOuter ? -160 + rng() * 320 : -146 + rng() * 294;
      const z = isOuter ? -64 + rng() * 128 : -44 + rng() * 88;

      if (isOuter && Math.abs(x) < 146 && Math.abs(z) < 42) continue;
      if (getWaterSignedDistance(x, z) < 0.70) continue;
      if (x < -48.0 && Math.abs(z) < 5.8) continue;

      const absZ = Math.abs(z);
      if (x >= -48.0 && absZ < 3.4) continue;
      if (x >= -48.0 && absZ < 4.7 && rng() < 0.58) continue;
      if (Math.abs(x) < 17.5 && absZ < 4.0) continue;
      if (DOCK_PIERS.some((p) => x >= p.minX - 0.8 && x <= p.maxX + 0.8 && z < -4.2 && z > -12.2)) continue;
      if (isInsideBuildingBox(x, z, boxes)) continue;

      const y = Math.abs(x) <= 156 && Math.abs(z) <= 46 ? getTerrainFloorHeight(x, z) : -0.05;
      dummy.position.set(x, y - 0.03, z);
      dummy.rotation.set(0, rng() * Math.PI * 2, 0);
      const sx = (isOuter ? 1.45 : 0.85) + rng() * 0.70;
      const sy = (absZ < 4.8 ? 0.64 : isOuter ? 1.15 : 0.90) + rng() * 0.78;
      dummy.scale.set(sx, sy, sx);
      dummy.updateMatrix();
      this.grassMesh.setMatrixAt(placed++, dummy.matrix);
    }
    this.grassMesh.count = placed;
    this.grassMesh.instanceMatrix.needsUpdate = true;
    this.scene.add(this.grassMesh);

    // =========================================================
    // 2. 2,000 簇 3D 河畔高挺芦苇群
    // =========================================================
    const reedCount = 2000;
    const reedGeo = buildGrassClumpGeometry(7, 0.054, 0.96, 0.25);
    const reedMat = createGrassShaderMaterial(this.sharedUniforms, {
      root: ['0.20', '0.24', '0.14'],
      midA: ['0.36', '0.47', '0.24'],
      midB: ['0.52', '0.52', '0.31'],
      tip: ['0.74', '0.68', '0.44'],
    });
    this.reedMesh = new THREE.InstancedMesh(reedGeo, reedMat, reedCount);
    this.reedMesh.frustumCulled = false;

    let rPlaced = 0;
    let rAttempts = 0;
    while (rPlaced < reedCount && rAttempts < reedCount * 8) {
      rAttempts++;
      let x, z;
      if (rng() < 0.82) {
        x = -46 + rng() * 190;
        const cz = getRiverCenterZ(x);
        const hw = getRiverHalfWidth(x);
        const side = rng() < 0.5 ? -1 : 1;
        z = cz + side * (hw + 0.55 + rng() * 2.4);
      } else {
        z = -43 + rng() * 86;
        if (Math.abs(z) < 5.5) continue;
        x = -56 + (rng() < 0.5 ? -1 : 1) * (4.9 + rng() * 1.8);
      }
      if (Math.abs(x) < 17.5 && Math.abs(z) < 4.8) continue;
      if (DOCK_PIERS.some((p) => x >= p.minX - 0.8 && x <= p.maxX + 0.8 && z < -4.5 && z > -12.2)) continue;
      if (isInsideBuildingBox(x, z, boxes)) continue;

      const y = getTerrainFloorHeight(x, z);
      if (y < -0.6) continue;
      dummy.position.set(x, y - 0.04, z);
      dummy.rotation.set(0, rng() * Math.PI * 2, 0);
      const sc = 0.82 + rng() * 0.68;
      dummy.scale.set(sc, sc * (0.85 + rng() * 0.45), sc);
      dummy.updateMatrix();
      this.reedMesh.setMatrixAt(rPlaced++, dummy.matrix);
    }
    this.reedMesh.count = rPlaced;
    this.reedMesh.instanceMatrix.needsUpdate = true;
    this.scene.add(this.reedMesh);

    // =========================================================
    // 3. 1,200 簇 3D 立体阔叶野草/蕨草丛 (丰富地被层次)
    // =========================================================
    const broadCount = 1200;
    const broadGeo = buildGrassClumpGeometry(5, 0.14, 0.52, 0.34);
    const broadMat = createGrassShaderMaterial(this.sharedUniforms, {
      root: ['0.18', '0.24', '0.14'],
      midA: ['0.30', '0.44', '0.22'],
      midB: ['0.42', '0.50', '0.26'],
      tip: ['0.56', '0.62', '0.32'],
    });
    this.broadGrassMesh = new THREE.InstancedMesh(broadGeo, broadMat, broadCount);
    this.broadGrassMesh.frustumCulled = false;

    let bPlaced = 0;
    let bAttempts = 0;
    while (bPlaced < broadCount && bAttempts < broadCount * 8) {
      bAttempts++;
      const x = -142 + rng() * 286;
      const z = -42 + rng() * 84;
      if (getWaterSignedDistance(x, z) < 0.85) continue;
      if (x < -48.0 && Math.abs(z) < 6.0) continue;
      if (x >= -48.0 && Math.abs(z) < 4.5) continue;
      if (Math.abs(x) < 18 && Math.abs(z) < 4.5) continue;
      if (isInsideBuildingBox(x, z, boxes)) continue;

      const y = getTerrainFloorHeight(x, z);
      dummy.position.set(x, y - 0.03, z);
      dummy.rotation.set(0, rng() * Math.PI * 2, 0);
      const sc = 0.85 + rng() * 0.75;
      dummy.scale.setScalar(sc);
      dummy.updateMatrix();
      this.broadGrassMesh.setMatrixAt(bPlaced++, dummy.matrix);
    }
    this.broadGrassMesh.count = bPlaced;
    this.broadGrassMesh.instanceMatrix.needsUpdate = true;
    this.scene.add(this.broadGrassMesh);

    // =========================================================
    // 4. 3,200 簇 3D 多瓣春野花簇 (迎春鹅黄 / 素白野菊 / 淡粉桃杏)
    // =========================================================
    const flowerCount = 3200;
    const flowerGeo = buildFlowerClumpGeometry();
    const flowerMat = createFlowerShaderMaterial(this.sharedUniforms);
    this.flowerMesh = new THREE.InstancedMesh(flowerGeo, flowerMat, flowerCount);
    this.flowerMesh.frustumCulled = false;

    const fColors = [
      new THREE.Color(0xf6df74), // 迎春鹅黄
      new THREE.Color(0xf8f3e4), // 素白野菊
      new THREE.Color(0xf0b8b6), // 淡粉春花
    ];
    let fPlaced = 0;
    let fAttempts = 0;
    // 以自然花丛聚落形式散布
    while (fPlaced < flowerCount && fAttempts < flowerCount * 4) {
      fAttempts++;
      const cx = -138 + rng() * 280;
      const cz = -40 + rng() * 80;
      if (getWaterSignedDistance(cx, cz) < 1.1) continue;
      if (cx < -48.0 && Math.abs(cz) < 6.2) continue;
      if (cx >= -48.0 && Math.abs(cz) < 4.2) continue;
      if (isInsideBuildingBox(cx, cz, boxes)) continue;

      const patchColor = fColors[Math.floor(rng() * fColors.length)];
      const clusterSize = 4 + Math.floor(rng() * 7);
      for (let k = 0; k < clusterSize && fPlaced < flowerCount; k++) {
        const fx = cx + (rng() - 0.5) * 2.2;
        const fz = cz + (rng() - 0.5) * 2.2;
        if (getWaterSignedDistance(fx, fz) < 0.85 || Math.abs(fz) < 3.9 || isInsideBuildingBox(fx, fz, boxes)) continue;
        const fy = getTerrainFloorHeight(fx, fz);
        dummy.position.set(fx, fy - 0.02, fz);
        dummy.rotation.set(0, rng() * Math.PI * 2, 0);
        dummy.scale.setScalar(0.85 + rng() * 0.65);
        dummy.updateMatrix();
        this.flowerMesh.setMatrixAt(fPlaced, dummy.matrix);
        this.flowerMesh.setColorAt(fPlaced, patchColor);
        fPlaced++;
      }
    }
    this.flowerMesh.count = fPlaced;
    this.flowerMesh.instanceMatrix.needsUpdate = true;
    if (this.flowerMesh.instanceColor) {
      this.flowerMesh.instanceColor.needsUpdate = true;
    }
    this.scene.add(this.flowerMesh);

    console.log(
      `[GrassSystem] Placed ${placed} 3D grass + ${rPlaced} reeds + ${bPlaced} broadleaf + ${fPlaced} 3D flowers`
    );
  }

  applyLighting(preset) {
    this.sharedUniforms.uSunDir.value
      .set(preset.sunPos[0], preset.sunPos[1], preset.sunPos[2])
      .normalize();
    this.sharedUniforms.uSunColor.value.setHex(preset.sunColor);
    this.sharedUniforms.uSkyColor.value.setHex(preset.hemiSky);
    this.sharedUniforms.uFogColor.value.setHex(preset.fog);
    this.sharedUniforms.uFogDensity.value = preset.fogDensity;
    this.sharedUniforms.uAmbientScale.value =
      preset.label === '汴京暮灯' ? 0.52 : preset.label === '清晨薄雾' ? 0.90 : 1.0;
  }

  update(time, playerPos) {
    this.sharedUniforms.uTime.value = time;
    if (playerPos) {
      this.sharedUniforms.uPlayerPos.value.copy(playerPos);
    }
  }
}
