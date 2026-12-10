/**
 * 《清明上河图》3D 场景构建器
 * 负责加载 Blender 导出的 GLB 资产、生成河道地形与石板路、
 * 搭建护城河石平桥/码头栈桥/条石驳岸、挂设书法牌匾，并控制三时段光影。
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import {
  DOCK_PIERS,
  MOAT_BRIDGE_BOUNDS,
  WATER_Y,
  getMoatBridgeDeckHeight,
  getRiverCenterZ,
  getRiverHalfWidth,
  getRiverTangentAngle,
  getTerrainFloorHeight,
  getWalkableHeight,
  getWaterSignedDistance,
} from './terrain.js';
import {
  createDirtRoadTexture,
  createGrassGroundTexture,
  createPlaqueTexture,
  createStoneStreetTexture,
  createWaterTexture,
} from './textures.js';

export const LIGHTING_PRESETS = {
  noon: {
    label: '午后暖阳',
    sky: 0xd8cdb4,
    fog: 0xd6cab0,
    fogDensity: 0.0052,
    hemiSky: 0xf4ecd8,
    hemiGround: 0x70634d,
    hemiIntensity: 1.05,
    sunColor: 0xfff0d4,
    sunIntensity: 1.85,
    sunPos: [75, 95, 48],
    lanternGlow: 0.35,
    pointLightIntensity: 0.0,
    exposure: 1.05,
  },
  morning: {
    label: '清晨薄雾',
    sky: 0xc2ccd0,
    fog: 0xc0cacf,
    fogDensity: 0.0085,
    hemiSky: 0xdce8ee,
    hemiGround: 0x5d6459,
    hemiIntensity: 1.15,
    sunColor: 0xffdfc2,
    sunIntensity: 1.35,
    sunPos: [110, 42, 32],
    lanternGlow: 0.75,
    pointLightIntensity: 0.4,
    exposure: 1.0,
  },
  dusk: {
    label: '汴京暮灯',
    sky: 0x3b3348,
    fog: 0x45394f,
    fogDensity: 0.0072,
    hemiSky: 0x7b6a8d,
    hemiGround: 0x2c2420,
    hemiIntensity: 0.65,
    sunColor: 0xff9359,
    sunIntensity: 0.95,
    sunPos: [-95, 28, -36],
    lanternGlow: 2.8,
    pointLightIntensity: 2.6,
    exposure: 1.15,
  },
};

export class SceneBuilder {
  constructor(scene, renderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.loader = new GLTFLoader();
    this.modelCache = new Map();
    this.manifest = {};
    this.loadedGlbCount = 0;
    this.failedGlbCount = 0;

    this.lanternMaterials = [];
    this.duskLights = [];
    this.boatNodes = [];
    this.waterTex = null;
    this.pollenPoints = null;

    this.hemiLight = null;
    this.sunLight = null;
    this.fillLight = null;
    this.currentPreset = 'noon';
  }

  async loadAssetsAndManifest(onProgress) {
    const res = await fetch('./assets/models/manifest.json');
    if (!res.ok) {
      throw new Error(`无法读取 manifest.json (${res.status})`);
    }
    this.manifest = await res.json();
    const names = Object.keys(this.manifest);
    let done = 0;

    await Promise.all(
      names.map(async (name) => {
        try {
          const gltf = await this.loader.loadAsync(`./assets/models/${name}`);
          gltf.scene.traverse((obj) => {
            if (obj.isMesh) {
              obj.castShadow = true;
              obj.receiveShadow = true;
              const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
              for (const mat of mats) {
                if (mat && mat.name && mat.name.includes('SongLantern')) {
                  if (!this.lanternMaterials.includes(mat)) {
                    this.lanternMaterials.push(mat);
                  }
                }
              }
            }
          });
          this.modelCache.set(name, gltf.scene);
          this.loadedGlbCount++;
        } catch (err) {
          console.warn(`GLB 加载回退 (${name}):`, err);
          this.failedGlbCount++;
          const fallback = new THREE.Mesh(
            new THREE.BoxGeometry(2, 2, 2),
            new THREE.MeshStandardMaterial({ color: 0x8b6f4e, roughness: 0.85 })
          );
          fallback.position.y = 1;
          const g = new THREE.Group();
          g.add(fallback);
          this.modelCache.set(name, g);
        } finally {
          done++;
          if (onProgress) onProgress(done, names.length, name);
        }
      })
    );

    return this.manifest;
  }

  cloneModel(name) {
    const template = this.modelCache.get(name);
    if (!template) return new THREE.Group();
    return template.clone(true);
  }

  setupLighting() {
    this.hemiLight = new THREE.HemisphereLight(0xf4ecd8, 0x70634d, 1.05);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff0d4, 1.85);
    this.sunLight.position.set(75, 95, 48);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    this.sunLight.shadow.camera.near = 10;
    this.sunLight.shadow.camera.far = 280;
    this.sunLight.shadow.camera.left = -135;
    this.sunLight.shadow.camera.right = 135;
    this.sunLight.shadow.camera.top = 75;
    this.sunLight.shadow.camera.bottom = -75;
    this.sunLight.shadow.bias = -0.0004;
    this.scene.add(this.sunLight);

    this.fillLight = new THREE.DirectionalLight(0xb9d0e8, 0.35);
    this.fillLight.position.set(-60, 45, -50);
    this.scene.add(this.fillLight);

    // 暮灯时段城市/酒楼/虹桥暖光点光源
    const lightSpots = [
      [-120, 4.6, -7.2],
      [-102, 4.2, -7.2],
      [-88, 3.8, -7.2],
      [-70, 5.2, 0.0],
      [0, 5.0, 0.0],
      [24, 4.2, 7.0],
      [66, 4.2, 7.0],
    ];
    for (const [lx, ly, lz] of lightSpots) {
      const pt = new THREE.PointLight(0xff9c42, 0, 22, 1.6);
      pt.position.set(lx, ly, lz);
      this.scene.add(pt);
      this.duskLights.push(pt);
    }

    this.applyLightingPreset('noon');
  }

  applyLightingPreset(presetKey) {
    const p = LIGHTING_PRESETS[presetKey] || LIGHTING_PRESETS.noon;
    this.currentPreset = presetKey in LIGHTING_PRESETS ? presetKey : 'noon';

    this.scene.background = new THREE.Color(p.sky);
    this.scene.fog = new THREE.FogExp2(p.fog, p.fogDensity);
    this.hemiLight.color.setHex(p.hemiSky);
    this.hemiLight.groundColor.setHex(p.hemiGround);
    this.hemiLight.intensity = p.hemiIntensity;
    this.sunLight.color.setHex(p.sunColor);
    this.sunLight.intensity = p.sunIntensity;
    this.sunLight.position.set(p.sunPos[0], p.sunPos[1], p.sunPos[2]);
    this.renderer.toneMappingExposure = p.exposure;

    for (const mat of this.lanternMaterials) {
      mat.emissiveIntensity = p.lanternGlow;
    }
    for (const pt of this.duskLights) {
      pt.intensity = p.pointLightIntensity;
    }
    return p;
  }

  buildTerrainAndWater() {
    // 1. 顶点着色高度场地形 (316m x 96m)
    const geo = new THREE.PlaneGeometry(316, 96, 220, 72);
    geo.rotateX(-Math.PI / 2);

    const pos = geo.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const cGrass = new THREE.Color(0x6e7b52);
    const cDirt = new THREE.Color(0xa68f68);
    const cStone = new THREE.Color(0x747068);
    const cBed = new THREE.Color(0x3a3529);
    const tmp = new THREE.Color();

    for (let i = 0; i < pos.count; i++) {
      const vx = pos.getX(i);
      const vz = pos.getZ(i);
      const vy = getTerrainFloorHeight(vx, vz);
      pos.setY(i, vy);

      const dWater = getWaterSignedDistance(vx, vz);
      if (dWater < 0.2) {
        tmp.copy(cBed).lerp(cDirt, Math.max(0, (dWater + 2.0) / 2.2));
      } else if (vx < -50 && Math.abs(vz) < 22) {
        tmp.copy(cStone);
      } else if (Math.abs(vz) < 6.5) {
        tmp.copy(cDirt);
      } else {
        tmp.copy(cGrass);
      }

      colors[i * 3] = tmp.r;
      colors[i * 3 + 1] = tmp.g;
      colors[i * 3 + 2] = tmp.b;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();

    const groundTex = createGrassGroundTexture();
    const groundMat = new THREE.MeshStandardMaterial({
      vertexColors: true,
      map: groundTex,
      roughness: 0.94,
      metalness: 0.0,
    });
    const terrainMesh = new THREE.Mesh(geo, groundMat);
    terrainMesh.receiveShadow = true;
    this.scene.add(terrainMesh);

    // 2. 分段铺装道路条带 (严格避开虹桥与护城河水域)
    const dirtTex = createDirtRoadTexture();
    const dirtMat = new THREE.MeshStandardMaterial({
      map: dirtTex,
      roughness: 0.92,
    });
    const stoneTex = createStoneStreetTexture();
    const stoneMat = new THREE.MeshStandardMaterial({
      map: stoneTex,
      roughness: 0.82,
    });

    // 东郊与码头土路 (x: 16..145)
    const eastRoad = new THREE.Mesh(new THREE.PlaneGeometry(129, 7.6), dirtMat);
    eastRoad.rotation.x = -Math.PI / 2;
    eastRoad.position.set(80.5, 0.015, 0.0);
    eastRoad.receiveShadow = true;
    this.scene.add(eastRoad);

    // 虹桥西端至护城河东岸道路 (x: -50..-16)
    const midRoad = new THREE.Mesh(new THREE.PlaneGeometry(34, 7.6), dirtMat);
    midRoad.rotation.x = -Math.PI / 2;
    midRoad.position.set(-33.0, 0.015, 0.0);
    midRoad.receiveShadow = true;
    this.scene.add(midRoad);

    // 汴京城内青石大街 (x: -144..-62)
    const cityStreet = new THREE.Mesh(new THREE.PlaneGeometry(82, 10.6), stoneMat);
    cityStreet.rotation.x = -Math.PI / 2;
    cityStreet.position.set(-103.0, 0.018, 0.0);
    cityStreet.receiveShadow = true;
    this.scene.add(cityStreet);

    // 3. 汴河与护城河连续流动水面 (WATER_Y = -1.8)
    this.waterTex = createWaterTexture();
    const waterMat = new THREE.MeshStandardMaterial({
      map: this.waterTex,
      roughness: 0.25,
      metalness: 0.12,
      transparent: true,
      opacity: 0.88,
    });
    const waterGeo = new THREE.PlaneGeometry(235, 94, 48, 24);
    waterGeo.rotateX(-Math.PI / 2);
    const waterMesh = new THREE.Mesh(waterGeo, waterMat);
    waterMesh.position.set(42, WATER_Y, 0);
    waterMesh.receiveShadow = true;
    this.scene.add(waterMesh);
  }

  buildMoatBridgeAndPiers() {
    const stoneMat = new THREE.MeshStandardMaterial({ color: 0x8a857c, roughness: 0.8 });
    const railMat = new THREE.MeshStandardMaterial({ color: 0x9c968c, roughness: 0.78 });
    const woodMat = new THREE.MeshStandardMaterial({ color: 0x6b4a2b, roughness: 0.82 });
    const postMat = new THREE.MeshStandardMaterial({ color: 0x52361e, roughness: 0.85 });

    // 1. 护城河石平桥 (x in [-62, -50], z in [-4.35, +4.35])
    const segs = 24;
    const widthZ = MOAT_BRIDGE_BOUNDS.halfWidthZ * 2;
    for (let i = 0; i < segs; i++) {
      const x0 = MOAT_BRIDGE_BOUNDS.minX + (12.0 * i) / segs;
      const x1 = MOAT_BRIDGE_BOUNDS.minX + (12.0 * (i + 1)) / segs;
      const xm = (x0 + x1) * 0.5;
      const ym = getMoatBridgeDeckHeight(xm);
      const slope = Math.atan2(
        getMoatBridgeDeckHeight(x1) - getMoatBridgeDeckHeight(x0),
        x1 - x0
      );
      const seg = new THREE.Mesh(new THREE.BoxGeometry(12.0 / segs + 0.04, 0.36, widthZ), stoneMat);
      seg.position.set(xm, ym - 0.18, 0);
      seg.rotation.z = slope;
      seg.castShadow = true;
      seg.receiveShadow = true;
      this.scene.add(seg);
    }
    // 桥下石墩 (位于护城河边缘，不挡桥中水道)
    for (const px of [-61.2, -50.8]) {
      const pier = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.4, widthZ + 0.4), stoneMat);
      pier.position.set(px, -1.1, 0);
      pier.castShadow = true;
      pier.receiveShadow = true;
      this.scene.add(pier);
    }
    // 护城河平桥两侧石栏杆 (z = ±4.45)
    for (const side of [-1, 1]) {
      const rz = side * 4.45;
      const rail = new THREE.Mesh(new THREE.BoxGeometry(12.0, 0.88, 0.22), railMat);
      rail.position.set(MOAT_BRIDGE_BOUNDS.centerX, 0.55, rz);
      rail.castShadow = true;
      this.scene.add(rail);
    }

    // 2. 三座汴河码头实木栈桥
    for (const p of DOCK_PIERS) {
      const w = p.maxX - p.minX;
      const l = p.maxZ - p.minZ;
      const cx = (p.minX + p.maxX) * 0.5;
      const cz = (p.minZ + p.maxZ) * 0.5;

      // 桥面分段木板
      const planks = 10;
      for (let i = 0; i < planks; i++) {
        const pz = p.minZ + (l * (i + 0.5)) / planks;
        const py = getWalkableHeight(cx, pz);
        const plank = new THREE.Mesh(new THREE.BoxGeometry(w, 0.16, l / planks - 0.04), woodMat);
        plank.position.set(cx, py - 0.08, pz);
        plank.castShadow = true;
        plank.receiveShadow = true;
        this.scene.add(plank);
      }

      // 栈桥水中支撑木桩
      for (const px of [p.minX + 0.25, p.maxX - 0.25]) {
        for (const pz of [p.minZ + 0.4, (p.minZ + p.maxZ) * 0.5, p.maxZ - 1.2]) {
          const piling = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.12, 3.6, 8), postMat);
          piling.position.set(px, -1.65, pz);
          piling.castShadow = true;
          this.scene.add(piling);
        }
      }

      // 栈桥两侧与末端护栏 (北端 maxZ 留空迎客)
      const railH = 0.86;
      for (const rx of [p.minX + 0.08, p.maxX - 0.08]) {
        const sideRail = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.09, l - 0.8), postMat);
        sideRail.position.set(rx, 0.16 + railH, cz - 0.35);
        this.scene.add(sideRail);
      }
      const endRail = new THREE.Mesh(new THREE.BoxGeometry(w, 0.09, 0.1), postMat);
      endRail.position.set(cx, 0.16 + railH, p.minZ + 0.08);
      this.scene.add(endRail);
    }
  }

  /**
   * 沿着汴河水岸与世界边缘生成实体条石驳岸与宋代竹木篱笆 (根治空气墙)
   */
  buildEmbankmentsAndNaturalEnclosures() {
    const stoneMat = new THREE.MeshStandardMaterial({ color: 0x6f6b62, roughness: 0.86 });
    const postMat = new THREE.MeshStandardMaterial({ color: 0x4b331e, roughness: 0.88 });

    // 1. 汴河北岸与南岸条石驳岸矮墙 (x: -44 .. +142, 每 4m 一段)
    for (let x = -44; x <= 142; x += 4.2) {
      const cz = getRiverCenterZ(x);
      const hw = getRiverHalfWidth(x);
      const ang = getRiverTangentAngle(x);

      for (const side of [-1, 1]) {
        const bz = cz + side * (hw + 0.35);
        // 跳过虹桥两端与三座码头栈桥入口
        if (Math.abs(x) < 17.5 && Math.abs(bz) < 4.8) continue;
        const onPierGate = DOCK_PIERS.some(
          (p) => x >= p.minX - 0.6 && x <= p.maxX + 0.6 && bz > -9.5 && bz < -5.2
        );
        if (onPierGate) continue;

        const curb = new THREE.Mesh(new THREE.BoxGeometry(4.3, 1.9, 0.65), stoneMat);
        curb.position.set(x, -0.55, bz);
        curb.rotation.y = -ang;
        curb.receiveShadow = true;
        curb.castShadow = true;
        this.scene.add(curb);

        if (Math.round(x) % 8 === 0) {
          const stake = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.12, 1.15, 7), postMat);
          stake.position.set(x, 0.38, bz + side * 0.15);
          stake.castShadow = true;
          this.scene.add(stake);
        }
      }
    }

    // 2. 护城河两岸条石驳岸 (避开平桥 z in [-4.6, +4.6])
    for (let z = -42; z <= 42; z += 4.5) {
      if (Math.abs(z) < 5.0) continue;
      for (const bx of [-60.7, -51.3]) {
        const curb = new THREE.Mesh(new THREE.BoxGeometry(0.65, 1.9, 4.6), stoneMat);
        curb.position.set(bx, -0.55, z);
        curb.receiveShadow = true;
        this.scene.add(curb);
      }
    }

    // 3. 东西南北外围实体竹木栅栏围合 (防止视觉尽头突兀空气墙)
    const addFenceSegment = (x, z, rotY) => {
      const fence = this.cloneModel('props_fence.glb');
      const gy = getTerrainFloorHeight(x, z);
      fence.position.set(x, gy, z);
      fence.rotation.y = rotY;
      this.scene.add(fence);
    };

    for (let x = -140; x <= 140; x += 4.0) {
      // 南北边界篱笆 (z = ±37)
      for (const fz of [-37.0, 37.0]) {
        if (getWaterSignedDistance(x, fz) > 1.5 && Math.abs(x - (-70)) > 6) {
          addFenceSegment(x, fz, 0);
        }
      }
    }
    for (let z = -34; z <= 34; z += 4.0) {
      if (getWaterSignedDistance(144, z) > 1.5 && Math.abs(z) > 4.5) {
        addFenceSegment(144, z, Math.PI / 2);
      }
    }
  }

  instantiateWorld(placements) {
    const plinthMat = new THREE.MeshStandardMaterial({ color: 0x6b675f, roughness: 0.88 });

    // 1. 建筑与核心地标
    for (const b of placements.buildings) {
      const obj = this.cloneModel(b.model);
      const y = b.y !== undefined ? b.y : getTerrainFloorHeight(b.x, b.z);
      obj.position.set(b.x, y, b.z);
      obj.rotation.y = b.rotY || 0;
      if (b.scale) obj.scale.setScalar(b.scale);
      this.scene.add(obj);

      // 实体建筑增加向下延伸 0.6m 青石基础裙边，确保绝不悬空
      if (b.colliderMode === 'solid' && this.manifest[b.model]) {
        const m = this.manifest[b.model];
        const plinth = new THREE.Mesh(
          new THREE.BoxGeometry(m.size[0] * 0.88, 0.62, m.size[2] * 0.88),
          plinthMat
        );
        plinth.position.set(b.x, y - 0.29, b.z);
        plinth.rotation.y = b.rotY || 0;
        plinth.receiveShadow = true;
        this.scene.add(plinth);
      }
    }

    // 2. 摊位与车马道具
    for (const p of placements.props) {
      const obj = this.cloneModel(p.model);
      const y = getWalkableHeight(p.x, p.z);
      obj.position.set(p.x, y, p.z);
      obj.rotation.y = p.rotY || 0;
      if (p.scale) obj.scale.setScalar(p.scale);
      this.scene.add(obj);
    }

    // 3. 汴河舟船 (记录引用供动态摇曳)
    for (const bt of placements.boats) {
      const obj = this.cloneModel(bt.model);
      obj.position.set(bt.x, bt.y, bt.z);
      obj.rotation.y = bt.rotY || 0;
      this.scene.add(obj);
      this.boatNodes.push({
        node: obj,
        baseY: bt.y,
        amp: bt.bobAmp || 0.04,
        phase: bt.bobPhase || 0,
      });
    }

    // 4. 古垂柳与郊野古树
    for (const t of placements.trees) {
      const obj = this.cloneModel(t.model);
      const y = getTerrainFloorHeight(t.x, t.z);
      obj.position.set(t.x, y - 0.04, t.z);
      obj.rotation.y = t.rotY || 0;
      if (t.scale) obj.scale.setScalar(t.scale);
      this.scene.add(obj);
    }

    // 5. 书法木匾与酒旗
    for (const pl of placements.plaques) {
      const tex = createPlaqueTexture(pl.text, {
        bg: pl.bg,
        fg: pl.fg,
        vertical: !!pl.vertical,
      });
      const mat = new THREE.MeshStandardMaterial({
        map: tex,
        roughness: 0.65,
      });
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(pl.w, pl.h, 0.08), mat);
      mesh.position.set(pl.x, pl.y, pl.z);
      mesh.rotation.y = pl.rotY || 0;
      mesh.castShadow = true;
      this.scene.add(mesh);
    }
  }

  buildSpringPollen() {
    const count = 320;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 290;
      positions[i * 3 + 1] = 1.0 + Math.random() * 9.0;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 65;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const mat = new THREE.PointsMaterial({
      color: 0xf6eed4,
      size: 0.14,
      transparent: true,
      opacity: 0.65,
    });
    this.pollenPoints = new THREE.Points(geo, mat);
    this.scene.add(this.pollenPoints);
  }

  updateEnvironment(time, dt) {
    if (this.waterTex) {
      this.waterTex.offset.x = (this.waterTex.offset.x + dt * 0.04) % 1.0;
      this.waterTex.offset.y = (this.waterTex.offset.y + dt * 0.01) % 1.0;
    }

    for (const b of this.boatNodes) {
      b.node.position.y = b.baseY + Math.sin(time * 1.15 + b.phase) * b.amp;
      b.node.rotation.z = Math.sin(time * 0.9 + b.phase) * 0.018;
    }

    if (this.pollenPoints) {
      const pos = this.pollenPoints.geometry.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        let px = pos.getX(i) - dt * 0.65;
        let py = pos.getY(i) - dt * 0.22;
        if (py < 0.4) py = 8.5 + Math.random() * 2.0;
        if (px < -148) px = 148;
        pos.setXY(i, px, py);
      }
      pos.needsUpdate = true;
    }
  }
}
