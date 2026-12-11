/**
 * 《清明上河图》北宋绢本工笔界画 PBR 材质管理器
 * - 加载 assets/textures/qm_* 套件 (Diffuse + Normal + Roughness + Alpha 工笔叶簇 + 古绢天空)
 * - 为所有 Mat_Face_<id> 自动贴附对应的宋代工笔白描面部五官贴图
 * - 为古建/桥船注入轻微的淡墨掠射角工笔勾韵（无现代硬黑描边），保留绢本古画神韵
 * - 为垂柳与古树叶面片注入微风摇曳顶点着色器
 */
import * as THREE from 'three';
import {
  createSongFabricTexture,
  createSongFaceTexture,
  createSongTimberTexture,
  createWindowPaperTexture,
} from './textures.js';

export class PbrMaterialManager {
  constructor() {
    this.loader = new THREE.TextureLoader();
    this.sets = {};
    this.willowTex = null;
    this.broadleafTex = null;
    this.skyTex = null;
    this.timberTex = null;
    this.fabricTex = null;
    this.windowPaperTex = null;
    this.windUniforms = [];
    this.lanternMaterials = [];
  }

  _loadTex(url, { srgb = false, repeat = [1, 1], wrap = THREE.RepeatWrapping } = {}) {
    return new Promise((resolve) => {
      this.loader.load(
        url,
        (tex) => {
          tex.wrapS = wrap;
          tex.wrapT = wrap;
          tex.repeat.set(repeat[0], repeat[1]);
          tex.anisotropy = 8;
          tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
          tex.needsUpdate = true;
          resolve(tex);
        },
        undefined,
        () => resolve(null)
      );
    });
  }

  async loadAll() {
    const names = [
      'qm_roof_tiles',
      'qm_plaster_timber',
      'qm_thatch_bamboo',
      'qm_brick_citywall',
      'qm_road_ground',
      'qm_grass_meadow',
      'qm_dirt_earth',
      'qm_tree_bark',
    ];
    await Promise.all(
      names.map(async (name) => {
        const [map, normalMap, roughnessMap] = await Promise.all([
          this._loadTex(`./assets/textures/${name}_diffuse.jpg`, { srgb: true }),
          this._loadTex(`./assets/textures/${name}_normal.png`, { srgb: false }),
          this._loadTex(`./assets/textures/${name}_roughness.png`, { srgb: false }),
        ]);
        this.sets[name] = { map, normalMap, roughnessMap };
      })
    );

    const [willowTex, broadleafTex, skyTex] = await Promise.all([
      this._loadTex('./assets/textures/qm_willow_dense.png', {
        srgb: true,
        wrap: THREE.ClampToEdgeWrapping,
      }),
      this._loadTex('./assets/textures/qm_broadleaf_dense.png', {
        srgb: true,
        wrap: THREE.ClampToEdgeWrapping,
      }),
      this._loadTex('./assets/textures/qm_silk_sky.jpg', {
        srgb: true,
        wrap: THREE.RepeatWrapping,
      }),
    ]);
    this.willowTex = willowTex;
    this.broadleafTex = broadleafTex;
    this.skyTex = skyTex;
    this.timberTex = createSongTimberTexture();
    this.fabricTex = createSongFabricTexture();
    this.windowPaperTex = createWindowPaperTexture();
  }

  getTextureSet(name) {
    return this.sets[name] || {};
  }

  _applyWindSway(mat, amp = 0.08, addBacklight = false) {
    const uTime = { value: 0 };
    this.windUniforms.push(uTime);
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.uWindTime = uTime;
      shader.vertexShader =
        `uniform float uWindTime;\n` +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          `
          #include <begin_vertex>
          float heightMask = clamp((position.y - 1.2) * 0.35, 0.0, 1.0);
          // 双频微风：大枝低频柔摆 + 细梢高频轻颤
          float slowSway = sin(uWindTime * 1.15 + position.x * 0.7 + position.z * 0.6) * ${amp.toFixed(3)};
          float tipFlutter = cos(uWindTime * 3.1 + position.y * 2.2 + position.x * 1.9) * ${(amp * 0.42).toFixed(3)};
          transformed.x += (slowSway + tipFlutter) * heightMask;
          transformed.z += (cos(uWindTime * 1.05 + position.y * 0.8) * ${(amp * 0.65).toFixed(3)} + tipFlutter * 0.6) * heightMask;
          `
        );
      if (addBacklight) {
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <dithering_fragment>',
          `
          float leafRim = pow(1.0 - clamp(abs(dot(normalize(vNormal), normalize(vViewPosition))), 0.0, 1.0), 1.8);
          gl_FragColor.rgb += vec3(0.14, 0.15, 0.07) * leafRim;
          #include <dithering_fragment>
          `
        );
      }
    };
  }

  /**
   * 极细微的工笔淡墨掠射角润边 (仅在边缘微微沉淀古画墨韵，绝不出现生硬卡通黑框)
   */
  _applyGongbiEdgeRim(mat, strength = 0.20) {
    mat.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <dithering_fragment>',
        `
        float ndv = clamp(abs(dot(normalize(vNormal), normalize(vViewPosition))), 0.0, 1.0);
        float inkRim = pow(1.0 - ndv, 3.8) * ${strength.toFixed(2)};
        gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(0.20, 0.16, 0.12), inkRim);
        #include <dithering_fragment>
        `
      );
    };
  }

  upgradeMeshMaterial(mesh) {
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    const upgraded = mats.map((orig) => {
      if (!orig) return orig;
      const name = orig.name || '';

      if (name.includes('Mat_Lantern')) {
        if (!this.lanternMaterials.includes(orig)) {
          this.lanternMaterials.push(orig);
        }
        return orig;
      }

      if (name.startsWith('Mat_Face_')) {
        const faceId = name.replace('Mat_Face_', '');
        const faceTex = createSongFaceTexture(faceId);
        return new THREE.MeshStandardMaterial({
          name,
          map: faceTex,
          transparent: true,
          alphaTest: 0.04,
          depthWrite: false,
          polygonOffset: true,
          polygonOffsetFactor: -2,
          side: THREE.FrontSide,
          roughness: 0.74,
          metalness: 0.0,
        });
      }

      if (name.includes('Mat_WindowPaper')) {
        return new THREE.MeshStandardMaterial({
          name,
          map: this.windowPaperTex,
          color: 0xf4e3be,
          emissive: 0x3b240c,
          emissiveIntensity: 0.24,
          roughness: 0.88,
          metalness: 0.0,
        });
      }

      if (name.includes('Mat_WillowLeaf') || name.includes('Mat_PineLeaf')) {
        const isPine = name.includes('Mat_PineLeaf');
        const hasVCols = Boolean(mesh.geometry && mesh.geometry.attributes && mesh.geometry.attributes.color);
        const mat = new THREE.MeshStandardMaterial({
          name,
          vertexColors: hasVCols,
          color: hasVCols ? 0xffffff : (isPine ? 0x6f8752 : 0x8ea668),
          side: THREE.DoubleSide,
          roughness: 0.82,
          metalness: 0.0,
        });
        this._applyWindSway(mat, isPine ? 0.045 : 0.09, true);
        return mat;
      }

      if (name.includes('Mat_WoodLight') || name.includes('Mat_TimberDark') || name.includes('Mat_Wood') || name.includes('Mat_RedLacquer')) {
        const timberMap = this.timberTex;
        let tint = 0x9c7248;
        let rough = 0.78;
        let bumpScale = 0.024;
        if (name.includes('Mat_WoodLight')) {
          tint = 0xba9060;
          rough = 0.74;
          bumpScale = 0.020;
        } else if (name.includes('Mat_TimberDark')) {
          tint = 0x593d26;
          rough = 0.82;
          bumpScale = 0.025;
        } else if (name.includes('Mat_RedLacquer')) {
          tint = 0x7d291d;
          rough = 0.52;
          bumpScale = 0.012;
        }
        const woodMat = orig.clone();
        woodMat.map = timberMap;
        woodMat.bumpMap = timberMap;
        woodMat.bumpScale = bumpScale;
        woodMat.color = new THREE.Color(tint);
        woodMat.roughness = rough;
        this._applyGongbiEdgeRim(woodMat, 0.14);
        woodMat.needsUpdate = true;
        return woodMat;
      }

      let texKey = null;
      let normalScale = 0.85;
      let tint = null;

      if (name.includes('Mat_Bark')) {
        texKey = 'qm_tree_bark';
        tint = 0xd6c7b2;
        normalScale = 1.25;
      } else if (name.includes('Mat_RoofTileDark')) {
        texKey = 'qm_roof_tiles';
        tint = 0x7a766d;
        normalScale = 0.90;
      } else if (name.includes('Mat_RoofTile')) {
        texKey = 'qm_roof_tiles';
        tint = 0xd9d2c2;
        normalScale = 1.05;
      } else if (name.includes('Mat_Plaster')) {
        texKey = 'qm_plaster_timber';
        tint = 0xf4ead4;
        normalScale = 0.42;
      } else if (name.includes('Mat_Thatch') || name.includes('Mat_Bamboo')) {
        texKey = 'qm_thatch_bamboo';
        tint = name.includes('Mat_Thatch') ? 0xdec89c : 0xd5ba8a;
        normalScale = 0.85;
      } else if (name.includes('Mat_Brick')) {
        texKey = 'qm_brick_citywall';
        tint = 0xdfd0b4;
        normalScale = 0.95;
      } else if (name.includes('Mat_Stone')) {
        texKey = 'qm_road_ground';
        tint = 0xd5ccb8;
        normalScale = 0.80;
      }

      if (!texKey) {
        const clone = orig.clone();
        if (name.startsWith('Mat_Cloth') && this.fabricTex) {
          clone.map = this.fabricTex;
          clone.bumpMap = this.fabricTex;
          clone.bumpScale = 0.012;
          clone.roughness = 0.88;
        }
        this._applyGongbiEdgeRim(clone, 0.18);
        clone.needsUpdate = true;
        return clone;
      }

      const set = this.getTextureSet(texKey);
      if (!set.map) return orig;

      const newMat = orig.clone();
      newMat.map = set.map;
      if (set.normalMap) {
        newMat.normalMap = set.normalMap;
        newMat.normalScale = new THREE.Vector2(normalScale, normalScale);
      }
      if (set.roughnessMap) {
        newMat.roughnessMap = set.roughnessMap;
      }
      if (tint !== null) {
        newMat.color = new THREE.Color(tint);
      }
      this._applyGongbiEdgeRim(newMat, 0.16);
      newMat.needsUpdate = true;
      return newMat;
    });

    mesh.material = Array.isArray(mesh.material) ? upgraded : upgraded[0];
  }

  update(time) {
    for (const u of this.windUniforms) {
      u.value = time;
    }
  }
}
