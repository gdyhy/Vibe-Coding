/**
 * 《清明上河图》北宋绢本工笔界画风 3D 场景构建器
 * 集成:
 *  - 土地、官道、草地、青石板、城墙与外延草野全量 PBR 贴图（Diffuse + Normal + Roughness + 道路边缘羽化）
 *  - 河畔工笔淡墨芦苇与路缘野草丛 + 天空优雅盘旋春燕
 *  - 立体弧形翻滚飘落柳叶/春花瓣 + 柔焦柳絮（彻底替代 1px 像素方块微粒）
 *  - 360° 古绢全景远山天空穹顶 + PMREM IBL 环境反射 + GLSL 古绢墨韵水面
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { PbrMaterialManager } from './pbrMaterials.js';
import {
  DOCK_PIERS,
  MOAT_BRIDGE_BOUNDS,
  WATER_Y,
  getHongqiaoDeckHeight,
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
  createPetalLeafTexture,
  createPlaqueTexture,
  createRoadEdgeAlphaTexture,
  createSoftCatkinTexture,
  createStoneStreetTexture,
} from './textures.js';
import { createBianheWaterMaterial } from './waterShader.js';

export const LIGHTING_PRESETS = {
  noon: {
    label: '午后暖阳',
    sky: 0xddd0b0,
    skyTint: 0xfff5e0,
    fog: 0xddd0b2,
    fogDensity: 0.0026,
    hemiSky: 0xf7eed8,
    hemiGround: 0x7d6c50,
    hemiIntensity: 1.05,
    envIntensity: 0.52,
    sunColor: 0xfff0d0,
    sunIntensity: 1.88,
    sunPos: [75, 95, 48],
    lanternGlow: 0.30,
    pointLightIntensity: 0.0,
    exposure: 1.03,
    waterSky: 0xded2b4,
    waterDeep: 0x4f5f50,
    waterShallow: 0x7c866b,
    bloomStrength: 0.14,
    bloomThreshold: 0.91,
  },
  morning: {
    label: '清晨薄雾',
    sky: 0xc8d0cc,
    skyTint: 0xdfeae6,
    fog: 0xc9d2ce,
    fogDensity: 0.0046,
    hemiSky: 0xdce8e6,
    hemiGround: 0x62685b,
    hemiIntensity: 1.12,
    envIntensity: 0.44,
    sunColor: 0xffe0c4,
    sunIntensity: 1.38,
    sunPos: [110, 42, 32],
    lanternGlow: 0.70,
    pointLightIntensity: 0.35,
    exposure: 1.0,
    waterSky: 0xcbd8d6,
    waterDeep: 0x465855,
    waterShallow: 0x6f7d72,
    bloomStrength: 0.20,
    bloomThreshold: 0.87,
  },
  dusk: {
    label: '汴京暮灯',
    sky: 0x3b3346,
    skyTint: 0x65506d,
    fog: 0x42364a,
    fogDensity: 0.0044,
    hemiSky: 0x7b6a8d,
    hemiGround: 0x2c2420,
    hemiIntensity: 0.65,
    envIntensity: 0.28,
    sunColor: 0xff9359,
    sunIntensity: 0.95,
    sunPos: [-95, 28, -36],
    lanternGlow: 3.1,
    pointLightIntensity: 2.8,
    exposure: 1.12,
    waterSky: 0x6c5368,
    waterDeep: 0x1d272f,
    waterShallow: 0x39444a,
    bloomStrength: 0.46,
    bloomThreshold: 0.73,
  },
};

export class SceneBuilder {
  constructor(scene, renderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.loader = new GLTFLoader();
    this.pbr = new PbrMaterialManager();
    this.modelCache = new Map();
    this.modelAnimations = new Map();
    this.manifest = {};
    this.loadedGlbCount = 0;
    this.failedGlbCount = 0;

    this.duskLights = [];
    this.boatNodes = [];
    this.waterMat = null;
    this.skyDome = null;
    this.skyDomeMat = null;

    this.leafInstanced = null;
    this.leafData = [];
    this.catkinSprites = [];
    this.swallows = [];
    this.dummyObj = new THREE.Object3D();

    this.hemiLight = null;
    this.sunLight = null;
    this.fillLight = null;
    this.currentPreset = 'noon';
  }

  async loadAssetsAndManifest(onProgress) {
    const [, manifest] = await Promise.all([
      this.pbr.loadAll(),
      fetch('./assets/models/manifest.json').then((res) => {
        if (!res.ok) throw new Error(`无法读取 manifest.json (${res.status})`);
        return res.json();
      }),
    ]);

    this.manifest = manifest;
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
              this.pbr.upgradeMeshMaterial(obj);
            }
          });
          this.modelCache.set(name, gltf.scene);
          this.modelAnimations.set(name, gltf.animations || []);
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
          this.modelAnimations.set(name, []);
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

  getModelAnimations(name) {
    return this.modelAnimations.get(name) || [];
  }

  async loadFreshSkeletalInstance(name) {
    const gltf = await this.loader.loadAsync(`./assets/models/${name}`);
    gltf.scene.traverse((obj) => {
      if (obj.isMesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
        this.pbr.upgradeMeshMaterial(obj);
      }
    });
    return { scene: gltf.scene, animations: gltf.animations || [] };
  }

  setupSkyAndIBL() {
    if (this.pbr.skyTex) {
      const skyGeo = new THREE.SphereGeometry(280, 48, 24, 0, Math.PI * 2, 0, Math.PI * 0.58);
      this.skyDomeMat = new THREE.MeshBasicMaterial({
        map: this.pbr.skyTex,
        side: THREE.BackSide,
        fog: false,
        color: 0xfff5e0,
      });
      this.skyDome = new THREE.Mesh(skyGeo, this.skyDomeMat);
      this.skyDome.position.set(0, 12, 0);
      this.skyDome.rotation.y = Math.PI * 0.45;
      this.scene.add(this.skyDome);

      const pmrem = new THREE.PMREMGenerator(this.renderer);
      pmrem.compileEquirectangularShader();
      const envRT = pmrem.fromEquirectangular(this.pbr.skyTex);
      this.scene.environment = envRT.texture;
      this.scene.environmentIntensity = 0.52;
      pmrem.dispose();
    }
    this.applyLightingPreset(this.currentPreset);
  }

  setupLighting() {
    this.hemiLight = new THREE.HemisphereLight(0xf7eed8, 0x7d6c50, 1.05);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff0d0, 1.88);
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

    this.fillLight = new THREE.DirectionalLight(0xc2d4df, 0.35);
    this.fillLight.position.set(-60, 45, -50);
    this.scene.add(this.fillLight);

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
      const pt = new THREE.PointLight(0xff9c42, 0, 24, 1.5);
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
    if (this.skyDomeMat) {
      this.skyDomeMat.color.setHex(p.skyTint);
    }
    this.scene.environmentIntensity = p.envIntensity;

    this.hemiLight.color.setHex(p.hemiSky);
    this.hemiLight.groundColor.setHex(p.hemiGround);
    this.hemiLight.intensity = p.hemiIntensity;
    this.sunLight.color.setHex(p.sunColor);
    this.sunLight.intensity = p.sunIntensity;
    this.sunLight.position.set(p.sunPos[0], p.sunPos[1], p.sunPos[2]);
    this.renderer.toneMappingExposure = p.exposure;

    for (const mat of this.pbr.lanternMaterials) {
      mat.emissiveIntensity = p.lanternGlow;
    }
    for (const pt of this.duskLights) {
      pt.intensity = p.pointLightIntensity;
    }

    if (this.waterMat) {
      this.waterMat.uniforms.uSunDir.value
        .set(p.sunPos[0], p.sunPos[1], p.sunPos[2])
        .normalize();
      this.waterMat.uniforms.uSunColor.value.setHex(p.sunColor);
      this.waterMat.uniforms.uSkyColor.value.setHex(p.waterSky);
      this.waterMat.uniforms.uDeepColor.value.setHex(p.waterDeep);
      this.waterMat.uniforms.uShallowColor.value.setHex(p.waterShallow);
      this.waterMat.uniforms.uFogColor.value.setHex(p.fog);
      this.waterMat.uniforms.uFogDensity.value = p.fogDensity;
    }

    return p;
  }

  _cloneTexRepeat(tex, rx, ry) {
    if (!tex) return null;
    const t = tex.clone();
    t.repeat.set(rx, ry);
    t.needsUpdate = true;
    return t;
  }

  buildTerrainAndWater() {
    const dirtSet = this.pbr.getTextureSet('qm_dirt_earth');
    const stoneSet = this.pbr.getTextureSet('qm_road_ground');

    // 1. 纯泥土/苔土 PBR 主地形 (彻底去除地面平面假草假花，所有草花皆为真实 3D 立体网格)
    const geo = new THREE.PlaneGeometry(316, 96, 220, 72);
    geo.rotateX(-Math.PI / 2);

    const pos = geo.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const cMossSoil = new THREE.Color(0xc8be98); // 林下微潮苔土底色
    const cEarth = new THREE.Color(0xe6d8b8);    // 路缘与河岸干爽暖黄土
    const cBed = new THREE.Color(0x5a503a);
    const tmp = new THREE.Color();

    for (let i = 0; i < pos.count; i++) {
      const vx = pos.getX(i);
      const vz = pos.getZ(i);
      const vy = getTerrainFloorHeight(vx, vz);
      pos.setY(i, vy);

      const dWater = getWaterSignedDistance(vx, vz);
      if (dWater < 0.0) {
        tmp.copy(cBed).lerp(cEarth, Math.max(0, (dWater + 2.0) / 2.0));
      } else if (dWater < 3.0 || Math.abs(vz) < 6.0) {
        tmp.copy(cEarth);
      } else {
        tmp.copy(cMossSoil);
      }

      colors[i * 3] = tmp.r;
      colors[i * 3 + 1] = tmp.g;
      colors[i * 3 + 2] = tmp.b;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();

    const terrainMat = dirtSet.map
      ? new THREE.MeshStandardMaterial({
          vertexColors: true,
          map: this._cloneTexRepeat(dirtSet.map, 48, 15),
          normalMap: this._cloneTexRepeat(dirtSet.normalMap, 48, 15),
          normalScale: new THREE.Vector2(0.88, 0.88),
          roughnessMap: this._cloneTexRepeat(dirtSet.roughnessMap, 48, 15),
          roughness: 0.94,
          metalness: 0.0,
        })
      : new THREE.MeshStandardMaterial({
          vertexColors: true,
          map: createDirtRoadTexture(),
          roughness: 0.94,
        });
    const terrainMesh = new THREE.Mesh(geo, terrainMat);
    terrainMesh.receiveShadow = true;
    this.scene.add(terrainMesh);

    // 远景四向纯土质衔接带 (告别平面草贴图)
    const apronMat = new THREE.MeshStandardMaterial({
      color: 0xc2b992,
      map: this._cloneTexRepeat(dirtSet.map, 76, 32),
      normalMap: this._cloneTexRepeat(dirtSet.normalMap, 76, 32),
      normalScale: new THREE.Vector2(0.55, 0.55),
      roughness: 0.95,
      metalness: 0.0,
    });
    const apronStrips = [
      [540, 210, 0, -0.05, 153],
      [540, 210, 0, -0.05, -153],
      [160, 96, 238, -0.05, 0],
      [160, 96, -238, -0.05, 0],
    ];
    for (const [w, d, ax, ay, az] of apronStrips) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), apronMat);
      m.rotation.x = -Math.PI / 2;
      m.position.set(ax, ay, az);
      m.receiveShadow = true;
      this.scene.add(m);
    }

    // 2. 分段铺装官道与青石大街 (土路搭载工笔 PBR + 横向羽化边缘 alphaMap，与草地无缝融入)
    const edgeAlpha = createRoadEdgeAlphaTexture();
    const buildDirtRoadMat = (rx) =>
      dirtSet.map
        ? new THREE.MeshStandardMaterial({
            map: this._cloneTexRepeat(dirtSet.map, rx, 1.5),
            normalMap: this._cloneTexRepeat(dirtSet.normalMap, rx, 1.5),
            normalScale: new THREE.Vector2(0.85, 0.85),
            roughnessMap: this._cloneTexRepeat(dirtSet.roughnessMap, rx, 1.5),
            alphaMap: this._cloneTexRepeat(edgeAlpha, Math.max(4, Math.round(rx / 2)), 1),
            transparent: true,
            depthWrite: false,
            roughness: 0.92,
          })
        : new THREE.MeshStandardMaterial({
            map: createDirtRoadTexture(),
            alphaMap: edgeAlpha,
            transparent: true,
            depthWrite: false,
            roughness: 0.92,
          });

    const eastRoad = new THREE.Mesh(new THREE.PlaneGeometry(129, 9.2), buildDirtRoadMat(26));
    eastRoad.rotation.x = -Math.PI / 2;
    eastRoad.position.set(80.5, 0.015, 0.0);
    eastRoad.receiveShadow = true;
    this.scene.add(eastRoad);

    const midRoad = new THREE.Mesh(new THREE.PlaneGeometry(34, 9.2), buildDirtRoadMat(7));
    midRoad.rotation.x = -Math.PI / 2;
    midRoad.position.set(-33.0, 0.015, 0.0);
    midRoad.receiveShadow = true;
    this.scene.add(midRoad);

    const stoneMat = stoneSet.map
      ? new THREE.MeshStandardMaterial({
          map: this._cloneTexRepeat(stoneSet.map, 22, 3),
          normalMap: this._cloneTexRepeat(stoneSet.normalMap, 22, 3),
          normalScale: new THREE.Vector2(0.95, 0.95),
          roughnessMap: this._cloneTexRepeat(stoneSet.roughnessMap, 22, 3),
          roughness: 0.85,
        })
      : new THREE.MeshStandardMaterial({
          map: createStoneStreetTexture(),
          roughness: 0.82,
        });

    const cityStreet = new THREE.Mesh(new THREE.PlaneGeometry(82, 10.6), stoneMat);
    cityStreet.rotation.x = -Math.PI / 2;
    cityStreet.position.set(-103.0, 0.018, 0.0);
    cityStreet.receiveShadow = true;
    this.scene.add(cityStreet);

    // 3. GLSL 古绢淡彩墨韵汴河水面
    this.waterMat = createBianheWaterMaterial();
    const waterGeo = new THREE.PlaneGeometry(235, 94, 96, 42);
    waterGeo.rotateX(-Math.PI / 2);
    const waterMesh = new THREE.Mesh(waterGeo, this.waterMat);
    waterMesh.position.set(42, WATER_Y, 0);
    this.scene.add(waterMesh);
  }

  buildMoatBridgeAndPiers() {
    const stoneSet = this.pbr.getTextureSet('qm_road_ground');
    const woodSet = this.pbr.getTextureSet('qm_plaster_timber');

    const stoneMat = new THREE.MeshStandardMaterial({
      color: 0xd0c6b2,
      map: this._cloneTexRepeat(stoneSet.map, 3, 2),
      normalMap: this._cloneTexRepeat(stoneSet.normalMap, 3, 2),
      roughness: 0.84,
    });
    const railMat = new THREE.MeshStandardMaterial({
      color: 0xc2b7a2,
      map: this._cloneTexRepeat(stoneSet.map, 4, 1),
      normalMap: this._cloneTexRepeat(stoneSet.normalMap, 4, 1),
      roughness: 0.82,
    });
    const woodMat = new THREE.MeshStandardMaterial({
      color: 0xb08658,
      map: this._cloneTexRepeat(woodSet.map, 2, 1),
      normalMap: this._cloneTexRepeat(woodSet.normalMap, 2, 1),
      roughness: 0.82,
    });
    const postMat = new THREE.MeshStandardMaterial({
      color: 0x6f4d2e,
      map: this._cloneTexRepeat(woodSet.map, 1, 2),
      roughness: 0.86,
    });

    const segs = 24;
    const widthZ = MOAT_BRIDGE_BOUNDS.halfWidthZ * 2;
    for (let i = 0; i < segs; i++) {
      const x0 = MOAT_BRIDGE_BOUNDS.minX + (12.0 * i) / segs;
      const x1 = MOAT_BRIDGE_BOUNDS.minX + (12.0 * (i + 1)) / segs;
      const xm = (x0 + x1) * 0.5;
      const ym = getMoatBridgeDeckHeight(xm);
      const slope = Math.atan2(getMoatBridgeDeckHeight(x1) - getMoatBridgeDeckHeight(x0), x1 - x0);
      const seg = new THREE.Mesh(new THREE.BoxGeometry(12.0 / segs + 0.04, 0.36, widthZ), stoneMat);
      seg.position.set(xm, ym - 0.18, 0);
      seg.rotation.z = slope;
      seg.castShadow = true;
      seg.receiveShadow = true;
      this.scene.add(seg);
    }
    for (const px of [-61.2, -50.8]) {
      const pier = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.4, widthZ + 0.4), stoneMat);
      pier.position.set(px, -1.1, 0);
      pier.castShadow = true;
      pier.receiveShadow = true;
      this.scene.add(pier);
    }
    for (const side of [-1, 1]) {
      const rz = side * 4.45;
      const rail = new THREE.Mesh(new THREE.BoxGeometry(12.0, 0.88, 0.22), railMat);
      rail.position.set(MOAT_BRIDGE_BOUNDS.centerX, 0.55, rz);
      rail.castShadow = true;
      this.scene.add(rail);
    }

    for (const p of DOCK_PIERS) {
      const w = p.maxX - p.minX;
      const l = p.maxZ - p.minZ;
      const cx = (p.minX + p.maxX) * 0.5;
      const cz = (p.minZ + p.maxZ) * 0.5;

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

      for (const px of [p.minX + 0.25, p.maxX - 0.25]) {
        for (const pz of [p.minZ + 0.4, (p.minZ + p.maxZ) * 0.5, p.maxZ - 1.2]) {
          const piling = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.12, 3.6, 8), postMat);
          piling.position.set(px, -1.65, pz);
          piling.castShadow = true;
          this.scene.add(piling);
        }
      }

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

  buildEmbankmentsAndNaturalEnclosures() {
    const stoneSet = this.pbr.getTextureSet('qm_brick_citywall');
    const woodSet = this.pbr.getTextureSet('qm_plaster_timber');
    const stoneMat = new THREE.MeshStandardMaterial({
      color: 0xc2b69e,
      map: this._cloneTexRepeat(stoneSet.map, 2, 1),
      normalMap: this._cloneTexRepeat(stoneSet.normalMap, 2, 1),
      roughness: 0.88,
    });
    const postMat = new THREE.MeshStandardMaterial({
      color: 0x6b4b2e,
      map: this._cloneTexRepeat(woodSet.map, 1, 2),
      roughness: 0.88,
    });

    for (let x = -44; x <= 142; x += 4.2) {
      const cz = getRiverCenterZ(x);
      const hw = getRiverHalfWidth(x);
      const ang = getRiverTangentAngle(x);

      for (const side of [-1, 1]) {
        const bz = cz + side * (hw + 0.35);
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

    for (let z = -42; z <= 42; z += 4.5) {
      if (Math.abs(z) < 5.0) continue;
      for (const bx of [-60.7, -51.3]) {
        const curb = new THREE.Mesh(new THREE.BoxGeometry(0.65, 1.9, 4.6), stoneMat);
        curb.position.set(bx, -0.55, z);
        curb.receiveShadow = true;
        this.scene.add(curb);
      }
    }

    const addFenceSegment = (x, z, rotY) => {
      const fence = this.cloneModel('props_fence.glb');
      const gy = getTerrainFloorHeight(x, z);
      fence.position.set(x, gy, z);
      fence.rotation.y = rotY;
      this.scene.add(fence);
    };

    for (let x = -140; x <= 140; x += 4.0) {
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
    const stoneSet = this.pbr.getTextureSet('qm_road_ground');
    const plinthMat = new THREE.MeshStandardMaterial({
      color: 0xb2a896,
      map: this._cloneTexRepeat(stoneSet.map, 2, 1),
      normalMap: this._cloneTexRepeat(stoneSet.normalMap, 2, 1),
      roughness: 0.90,
    });

    for (const b of placements.buildings) {
      const obj = this.cloneModel(b.model);
      const y = b.y !== undefined ? b.y : getTerrainFloorHeight(b.x, b.z);
      obj.position.set(b.x, y, b.z);
      obj.rotation.y = b.rotY || 0;
      if (b.scale) obj.scale.setScalar(b.scale);
      this.scene.add(obj);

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

    for (const p of placements.props) {
      const obj = this.cloneModel(p.model);
      const y = getWalkableHeight(p.x, p.z);
      if (p.onBridge) {
        const slope = Math.atan2(getHongqiaoDeckHeight(p.x + 0.1) - getHongqiaoDeckHeight(p.x - 0.1), 0.2);
        const group = new THREE.Group();
        group.position.set(p.x, y - 0.02, p.z);
        group.rotation.z = slope;
        obj.rotation.y = p.rotY || 0;
        if (p.scale) obj.scale.setScalar(p.scale);
        group.add(obj);
        this.scene.add(group);
      } else {
        obj.position.set(p.x, y, p.z);
        obj.rotation.y = p.rotY || 0;
        if (p.scale) obj.scale.setScalar(p.scale);
        this.scene.add(obj);
      }
    }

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

    for (const t of placements.trees) {
      const obj = this.cloneModel(t.model);
      const y = getTerrainFloorHeight(t.x, t.z);
      obj.position.set(t.x, y - 0.02, t.z);
      obj.rotation.y = t.rotY || 0;
      if (t.scale) obj.scale.setScalar(t.scale);
      this.scene.add(obj);
    }

    for (const sh of (placements.shrubs || [])) {
      const obj = this.cloneModel(sh.model);
      const y = getTerrainFloorHeight(sh.x, sh.z);
      obj.position.set(sh.x, y - 0.02, sh.z);
      obj.rotation.y = sh.rotY || 0;
      if (sh.scale) obj.scale.setScalar(sh.scale);
      this.scene.add(obj);
    }

    const mountTimber = new THREE.MeshStandardMaterial({ color: 0x39251a, roughness: 0.88 });
    const mountIron = new THREE.MeshStandardMaterial({ color: 0x332d25, roughness: 0.72 });
    const mountBamboo = new THREE.MeshStandardMaterial({ color: 0x8c7139, roughness: 0.82 });
    const mountStone = new THREE.MeshStandardMaterial({ color: 0x766c5d, roughness: 0.95 });
    const up = new THREE.Vector3(0, 1, 0);

    const addMountBeam = (start, end, width, material, round = false) => {
      const axis = new THREE.Vector3().subVectors(end, start);
      const length = axis.length();
      const geometry = round
        ? new THREE.CylinderGeometry(width * 0.5, width * 0.5, length, 10)
        : new THREE.BoxGeometry(width, length, width);
      const beam = new THREE.Mesh(geometry, material);
      beam.position.copy(start).lerp(end, 0.5);
      beam.quaternion.setFromUnitVectors(up, axis.normalize());
      beam.castShadow = true;
      this.scene.add(beam);
    };

    for (const pl of placements.plaques) {
      const tex = createPlaqueTexture(pl.text, {
        bg: pl.bg,
        fg: pl.fg,
        vertical: !!pl.vertical,
      });
      const mat = new THREE.MeshStandardMaterial({
        map: tex,
        roughness: 0.64,
      });
      const thickness = pl.thickness ?? 0.08;
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(pl.w, pl.h, thickness), mat);
      mesh.name = pl.text;
      mesh.position.set(pl.x, pl.y, pl.z);
      mesh.rotation.y = pl.rotY || 0;
      if (pl.rotZ) mesh.rotation.z = pl.rotZ;
      mesh.castShadow = true;
      this.scene.add(mesh);

      const point = (x, y, z) => mesh.localToWorld(new THREE.Vector3(x, y, z));
      const top = pl.h * 0.5;

      if (pl.mount === 'post') {
        const groundY = getTerrainFloorHeight(pl.anchorX, pl.anchorZ);
        const base = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.18, 0.34), mountStone);
        base.position.set(pl.anchorX, groundY + 0.07, pl.anchorZ);
        base.castShadow = base.receiveShadow = true;
        this.scene.add(base);

        const armY = top + 0.02;
        addMountBeam(
          new THREE.Vector3(pl.anchorX, groundY - 0.04, pl.anchorZ),
          new THREE.Vector3(pl.anchorX, pl.y + armY, pl.anchorZ),
          0.14, mountTimber
        );
        const armEnd = point(-pl.w * 0.57, armY, thickness * 0.5);
        const armStart = new THREE.Vector3(pl.anchorX, armEnd.y, armEnd.z);
        addMountBeam(armStart, armEnd, 0.12, mountTimber);
      } else if (pl.mount === 'eave_hang') {
        for (const offset of [-pl.w * 0.34, pl.w * 0.34]) {
          const rear = point(offset, pl.anchorY - pl.y, -0.03);
          const eave = new THREE.Vector3(rear.x, pl.eaveY, rear.z);
          const side = point(offset, 0, 0);
          const wall = new THREE.Vector3(pl.anchorX + side.x - pl.x, pl.anchorY, pl.anchorZ + side.z - pl.z);
          addMountBeam(rear, eave, 0.032, mountIron, true);
          addMountBeam(rear, wall, 0.075, mountTimber);
        }
      } else if (pl.mount === 'pole') {
        const anchor = new THREE.Vector3(pl.anchorX, pl.anchorY, pl.anchorZ);
        const poleTop = point(pl.w * 0.5 + 0.05, top + 0.015, 0);
        addMountBeam(anchor, poleTop, 0.12, mountBamboo, true);
        addMountBeam(anchor.clone().lerp(poleTop, 0.08), anchor.clone().lerp(poleTop, 0.11), 0.16, mountIron, true);
        addMountBeam(poleTop, point(-pl.w * 0.5 - 0.04, top + 0.015, 0), 0.064, mountBamboo, true);
        const sideTie = point(pl.w * 0.5 - 0.015, top - 0.20, -0.025);
        const tieAlongPole = (sideTie.y - anchor.y) / (poleTop.y - anchor.y);
        addMountBeam(anchor.clone().lerp(poleTop, tieAlongPole), sideTie, 0.045, mountBamboo, true);
      } else if (pl.mount === 'wall' || pl.mount === 'counter') {
        const anchor = mesh.worldToLocal(new THREE.Vector3(pl.anchorX, pl.anchorY, pl.anchorZ));
        const depth = -anchor.z - thickness * 0.5 + 0.01;
        for (const offset of [-pl.w * 0.30, pl.w * 0.30]) {
          const cleat = new THREE.Mesh(new THREE.BoxGeometry(0.12, pl.h * 0.54, depth), mountTimber);
          cleat.position.set(offset, 0, anchor.z + depth * 0.5);
          cleat.castShadow = true;
          mesh.add(cleat);
        }
      }
    }
  }

  /**
   * 彻底告别 1px 像素点:
   *  - 260 片带弧度、三维翻滚飘落的透明柳叶与淡粉春花瓣 (InstancedMesh)
   *  - 120 团柔焦多层绒毛状春日柳絮精灵 (Sprite)
   *  - 6 只沿 8 字优雅滑翔盘旋的水墨春燕
   */
  buildSpringPollen() {
    // 1. 立体弧形飘落柳叶与花瓣 (InstancedMesh)
    const leafGeo = new THREE.PlaneGeometry(0.18, 0.24, 1, 2);
    const posAttr = leafGeo.attributes.position;
    for (let i = 0; i < posAttr.count; i++) {
      const py = posAttr.getY(i);
      posAttr.setZ(i, Math.cos(py * 12) * 0.025);
    }
    leafGeo.computeVertexNormals();

    const leafTex = createPetalLeafTexture();
    const leafMat = new THREE.MeshStandardMaterial({
      map: leafTex,
      transparent: true,
      alphaTest: 0.22,
      side: THREE.DoubleSide,
      roughness: 0.78,
      metalness: 0.0,
    });

    const count = 260;
    this.leafInstanced = new THREE.InstancedMesh(leafGeo, leafMat, count);
    const petalColor = new THREE.Color(0xf2cfd0);
    const willowColor = new THREE.Color(0xd2deaa);

    for (let i = 0; i < count; i++) {
      this.leafData.push({
        x: (Math.random() - 0.5) * 280,
        y: 0.8 + Math.random() * 10.5,
        z: (Math.random() - 0.5) * 62,
        speedX: 0.45 + Math.random() * 0.55,
        speedY: 0.28 + Math.random() * 0.25,
        phase: Math.random() * Math.PI * 2,
        scale: 0.65 + Math.random() * 0.75,
        spinSpeed: 1.2 + Math.random() * 1.8,
      });
      this.leafInstanced.setColorAt(i, i % 4 === 0 ? petalColor : willowColor);
    }
    if (this.leafInstanced.instanceColor) {
      this.leafInstanced.instanceColor.needsUpdate = true;
    }
    this.scene.add(this.leafInstanced);

    // 2. 柔焦多层柳絮精灵 (Sprite)
    const catkinTex = createSoftCatkinTexture();
    const catkinMat = new THREE.SpriteMaterial({
      map: catkinTex,
      transparent: true,
      opacity: 0.72,
      depthWrite: false,
    });
    for (let i = 0; i < 120; i++) {
      const sp = new THREE.Sprite(catkinMat);
      const sc = 0.16 + Math.random() * 0.22;
      sp.scale.set(sc, sc, 1);
      sp.position.set(
        (Math.random() - 0.5) * 270,
        1.2 + Math.random() * 9.5,
        (Math.random() - 0.5) * 58
      );
      sp.userData = {
        phase: Math.random() * Math.PI * 2,
        speedX: 0.35 + Math.random() * 0.45,
        speedY: 0.16 + Math.random() * 0.16,
      };
      this.scene.add(sp);
      this.catkinSprites.push(sp);
    }

    // 3. 汴河上空盘旋春燕 (6 只双翼拍打水墨春燕)
    const birdMat = new THREE.MeshStandardMaterial({ color: 0x24201c, roughness: 0.85, side: THREE.DoubleSide });
    for (let i = 0; i < 6; i++) {
      const bird = new THREE.Group();
      const body = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.36, 6), birdMat);
      body.rotation.x = Math.PI * 0.5;
      bird.add(body);

      const wingGeo = new THREE.PlaneGeometry(0.32, 0.14);
      wingGeo.translate(0.16, 0, 0);
      const wingR = new THREE.Mesh(wingGeo, birdMat);
      wingR.rotation.x = -Math.PI * 0.5;
      const wingL = new THREE.Mesh(wingGeo, birdMat);
      wingL.rotation.x = -Math.PI * 0.5;
      wingL.scale.x = -1;
      bird.add(wingR, wingL);

      bird.userData = {
        centerX: -30 + i * 28,
        centerZ: getRiverCenterZ(-30 + i * 28),
        baseY: 9.5 + (i % 3) * 2.4,
        radiusX: 14 + (i % 2) * 6,
        radiusZ: 9 + (i % 3) * 3,
        speed: 0.42 + (i % 3) * 0.08,
        phase: i * 1.15,
        wingL,
        wingR,
      };
      this.scene.add(bird);
      this.swallows.push(bird);
    }
  }

  updateEnvironment(time, dt, camPos = null) {
    if (this.skyDome && camPos) {
      this.skyDome.position.x = camPos.x;
      this.skyDome.position.z = camPos.z;
    }
    if (this.waterMat) {
      this.waterMat.uniforms.uTime.value = time;
    }
    this.pbr.update(time);

    for (const b of this.boatNodes) {
      b.node.position.y = b.baseY + Math.sin(time * 1.15 + b.phase) * b.amp;
      b.node.rotation.z = Math.sin(time * 0.9 + b.phase) * 0.018;
    }

    // 更新立体翻滚飘落柳叶与花瓣
    if (this.leafInstanced) {
      const d = this.dummyObj;
      for (let i = 0; i < this.leafData.length; i++) {
        const ld = this.leafData[i];
        ld.x -= dt * ld.speedX;
        ld.y -= dt * ld.speedY;
        ld.z += Math.sin(time * 1.2 + ld.phase) * dt * 0.45;
        if (ld.y < 0.35) {
          ld.y = 10.5 + Math.random() * 2.0;
          ld.x = (Math.random() - 0.5) * 280;
        }
        if (ld.x < -148) ld.x = 148;
        d.position.set(ld.x, ld.y, ld.z);
        d.rotation.set(
          Math.sin(time * ld.spinSpeed + ld.phase) * 1.1,
          time * ld.spinSpeed * 0.7 + ld.phase,
          Math.cos(time * ld.spinSpeed * 0.9 + ld.phase) * 0.9
        );
        d.scale.setScalar(ld.scale);
        d.updateMatrix();
        this.leafInstanced.setMatrixAt(i, d.matrix);
      }
      this.leafInstanced.instanceMatrix.needsUpdate = true;
    }

    // 更新柔焦柳絮
    for (const sp of this.catkinSprites) {
      const u = sp.userData;
      sp.position.x -= dt * u.speedX;
      sp.position.y -= dt * u.speedY;
      sp.position.z += Math.cos(time * 0.9 + u.phase) * dt * 0.35;
      if (sp.position.y < 0.5) sp.position.y = 9.5 + Math.random() * 2.0;
      if (sp.position.x < -145) sp.position.x = 145;
    }

    // 更新水墨春燕飞行与振翅
    for (const bird of this.swallows) {
      const u = bird.userData;
      const a = time * u.speed + u.phase;
      const nx = u.centerX + Math.sin(a) * u.radiusX;
      const nz = u.centerZ + Math.sin(a * 2) * (u.radiusZ * 0.5);
      const ny = u.baseY + Math.cos(a * 2) * 1.1;
      const dx = Math.cos(a) * u.radiusX * u.speed;
      const dz = Math.cos(a * 2) * u.radiusZ * u.speed;
      bird.position.set(nx, ny, nz);
      bird.rotation.y = Math.atan2(dx, dz);
      const flap = Math.sin(time * 11.5 + u.phase) * 0.52;
      u.wingR.rotation.z = flap;
      u.wingL.rotation.z = -flap;
    }
  }
}
