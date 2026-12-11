/**
 * 纯本地 Canvas 2D 程序化 PBR 纹理、宋代书法牌匾与千人千面工笔白描脸谱工厂
 */
import * as THREE from 'three';

function createSeededRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function createDirtRoadTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(1103);

  ctx.fillStyle = '#c4ae86';
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 4500; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const r = 1 + rng() * 3.5;
    const shade = rng();
    ctx.fillStyle =
      shade < 0.45
        ? 'rgba(148, 122, 84, 0.24)'
        : shade < 0.85
          ? 'rgba(216, 196, 158, 0.22)'
          : 'rgba(112, 92, 64, 0.18)';
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.strokeStyle = 'rgba(128, 106, 74, 0.16)';
  ctx.lineWidth = 10;
  for (const ry of [185, 325]) {
    ctx.beginPath();
    ctx.moveTo(0, ry);
    ctx.lineTo(512, ry);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.repeat.set(32, 6);
  return tex;
}

export function createStoneStreetTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(2049);

  ctx.fillStyle = '#928876';
  ctx.fillRect(0, 0, 512, 512);

  const rows = 8;
  const cols = 4;
  const rh = 512 / rows;
  const cw = 512 / cols;

  for (let r = 0; r < rows; r++) {
    const offset = (r % 2) * (cw * 0.5);
    for (let c = -1; c <= cols; c++) {
      const x = c * cw + offset + 3;
      const y = r * rh + 3;
      const w = cw - 6;
      const h = rh - 6;
      const v = Math.floor(146 + (rng() - 0.5) * 20);
      ctx.fillStyle = `rgb(${v + 8}, ${v + 2}, ${v - 10})`;
      ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = 'rgba(78, 68, 56, 0.38)';
      ctx.lineWidth = 2;
      ctx.strokeRect(x, y, w, h);
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.repeat.set(16, 4);
  return tex;
}

export function createGrassGroundTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(773);

  ctx.fillStyle = '#9b966e';
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 6000; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const l = 4 + rng() * 6;
    ctx.strokeStyle =
      rng() > 0.5 ? 'rgba(116, 124, 82, 0.30)' : 'rgba(164, 152, 108, 0.28)';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + (rng() - 0.5) * 3, y - l);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.repeat.set(36, 14);
  return tex;
}

export function createPlaqueTexture(text, options = {}) {
  const {
    bg = '#2c1e14',
    border = '#c79b42',
    fg = '#f4df9e',
    vertical = false,
    width = vertical ? 192 : 512,
    height = vertical ? 512 : 192,
  } = options;

  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, width, height);

  ctx.strokeStyle = border;
  ctx.lineWidth = 10;
  ctx.strokeRect(10, 10, width - 20, height - 20);
  ctx.lineWidth = 3;
  ctx.strokeRect(22, 22, width - 44, height - 44);

  ctx.fillStyle = fg;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';

  if (vertical) {
    const chars = [...text];
    const step = (height - 76) / Math.max(chars.length, 1);
    const fontSize = Math.min(72, Math.floor(step * 0.84));
    ctx.font = `bold ${fontSize}px "KaiTi", "STKaiti", "FangSong", "SimSun", serif`;
    chars.forEach((ch, idx) => {
      const cy = 44 + step * (idx + 0.5);
      ctx.fillText(ch, width * 0.5, cy);
    });
  } else {
    const len = Math.max([...text].length, 2);
    const fontSize = Math.min(82, Math.floor((width - 80) / len));
    ctx.font = `bold ${fontSize}px "KaiTi", "STKaiti", "FangSong", "SimSun", serif`;
    ctx.fillText(text, width * 0.5, height * 0.52);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const FACE_PROFILES = {
  painter: { skin: '#e8ccb0', brow: 'wise', eyes: 'gentle', beard: 'three_strands', beardCol: '#241d18', smile: 1 },
  charcoal: { skin: '#b8865c', brow: 'thick', eyes: 'squint', beard: 'grey_stubble', beardCol: '#9a938a', smile: 0, wrinkles: true },
  sedan: { skin: '#cfa078', brow: 'angled', eyes: 'alert', beard: 'none', smile: 0 },
  tally: { skin: '#e3c09e', brow: 'round', eyes: 'narrow', beard: 'handlebar', beardCol: '#2a221c', smile: 1 },
  porter: { skin: '#b47f54', brow: 'thick', eyes: 'round', beard: 'none', smile: -1 },
  boatman: { skin: '#be895c', brow: 'angled', eyes: 'alert', beard: 'stubble', beardCol: '#2c241e', smile: -1 },
  scissors: { skin: '#dcb794', brow: 'arched', eyes: 'happy', beard: 'goatee', beardCol: '#2a221c', smile: 2 },
  storyteller: { skin: '#e2c5a6', brow: 'white_wise', eyes: 'happy', beard: 'long_white', beardCol: '#cfc9be', smile: 2, wrinkles: true },
  waiter: { skin: '#ebd1b6', brow: 'arched', eyes: 'happy', beard: 'none', smile: 2, rosy: true },
  guard: { skin: '#cfa078', brow: 'stern', eyes: 'alert', beard: 'full_heavy', beardCol: '#2c241e', smile: -1 },
  camel_merchant: { skin: '#ebd3bb', brow: 'deep', eyes: 'foreign', beard: 'western_full', beardCol: '#3d281a', smile: 1 },
  doctor: { skin: '#e6cab0', brow: 'white_wise', eyes: 'gentle', beard: 'long_white', beardCol: '#dcd6cb', smile: 1, wrinkles: true },
  tavern_owner: { skin: '#e8c8a8', brow: 'thick', eyes: 'happy', beard: 'handlebar', beardCol: '#261e18', smile: 2, rosy: true },
  lady: { skin: '#f0d8c2', brow: 'willow_leaf', eyes: 'gentle', beard: 'none', smile: 1, rosy: true, huadian: true },
  monk: { skin: '#cfa680', brow: 'wise', eyes: 'serene', beard: 'none', smile: 1 },
  peddler: { skin: '#ba895e', brow: 'arched', eyes: 'happy', beard: 'stubble', beardCol: '#322922', smile: 2 },
  scholar: { skin: '#ebd1b6', brow: 'wise', eyes: 'gentle', beard: 'none', smile: 1 },
  artisan: { skin: '#cca079', brow: 'thick', eyes: 'alert', beard: 'goatee', beardCol: '#2b221c', smile: 0 },
  c_porter: { skin: '#b68459', brow: 'angled', eyes: 'round', beard: 'none', smile: 0 },
};

const faceTexCache = new Map();

/**
 * 为 13 位命名 NPC 与 6 类市民生成独一无二的《清明上河图》宋代工笔白描面部贴图
 */
export function createSongFaceTexture(faceId) {
  if (faceTexCache.has(faceId)) return faceTexCache.get(faceId);
  const p = FACE_PROFILES[faceId] || FACE_PROFILES.scholar;

  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');

  // 肤色底色 + 两侧淡赭晕染增强立体轮廓
  ctx.fillStyle = p.skin;
  ctx.fillRect(0, 0, 256, 256);
  const grad = ctx.createRadialGradient(128, 122, 24, 128, 128, 140);
  grad.addColorStop(0, 'rgba(255,244,230,0.16)');
  grad.addColorStop(1, 'rgba(92,58,34,0.22)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 256, 256);

  if (p.rosy) {
    for (const cx of [74, 182]) {
      const rg = ctx.createRadialGradient(cx, 134, 2, cx, 134, 26);
      rg.addColorStop(0, 'rgba(210, 96, 82, 0.34)');
      rg.addColorStop(1, 'rgba(210, 96, 82, 0)');
      ctx.fillStyle = rg;
      ctx.beginPath();
      ctx.arc(cx, 134, 26, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  if (p.huadian) {
    ctx.fillStyle = '#b83228';
    ctx.beginPath();
    ctx.arc(128, 72, 6, 0, Math.PI * 2);
    ctx.fill();
  }

  // 眉毛
  ctx.strokeStyle = p.brow === 'white_wise' ? '#c8c0b4' : '#2a2018';
  ctx.lineCap = 'round';
  ctx.lineWidth = p.brow === 'thick' || p.brow === 'stern' || p.brow === 'deep' ? 7 : p.brow === 'willow_leaf' ? 4 : 5;
  for (const side of [-1, 1]) {
    ctx.beginPath();
    const x0 = 128 + side * 22;
    const x1 = 128 + side * 68;
    const yBase = 88;
    if (p.brow === 'stern' || p.brow === 'angled') {
      ctx.moveTo(x0, yBase + 6);
      ctx.quadraticCurveTo(128 + side * 46, yBase - 8, x1, yBase - 6);
    } else if (p.brow === 'willow_leaf' || p.brow === 'arched') {
      ctx.moveTo(x0, yBase);
      ctx.quadraticCurveTo(128 + side * 45, yBase - 14, x1, yBase + 4);
    } else {
      ctx.moveTo(x0, yBase + 2);
      ctx.quadraticCurveTo(128 + side * 46, yBase - 6, x1, yBase + 2);
    }
    ctx.stroke();
  }

  // 眼睛 (宋画丹凤/杏眼白描)
  for (const side of [-1, 1]) {
    const ex = 128 + side * 44;
    const ey = 112;
    if (p.eyes === 'happy' || p.eyes === 'squint') {
      ctx.strokeStyle = '#241a14';
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.arc(ex, ey + 6, 16, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();
    } else if (p.eyes === 'serene') {
      ctx.strokeStyle = '#241a14';
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(ex, ey - 4, 16, Math.PI * 0.15, Math.PI * 0.85);
      ctx.stroke();
    } else {
      // 眼白 + 墨瞳 + 上眼睑墨线
      ctx.fillStyle = '#f6efe4';
      ctx.beginPath();
      ctx.ellipse(ex, ey, 16, p.eyes === 'foreign' || p.eyes === 'round' ? 10 : 7.5, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = p.eyes === 'foreign' ? '#4a321e' : '#1e1612';
      ctx.beginPath();
      ctx.arc(ex, ey, 6.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = '#221812';
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.moveTo(ex - 17, ey);
      ctx.quadraticCurveTo(ex, ey - 10, ex + 17, ey);
      ctx.stroke();
    }
  }

  // 眼角/额头皱纹
  if (p.wrinkles) {
    ctx.strokeStyle = 'rgba(110, 76, 52, 0.45)';
    ctx.lineWidth = 2;
    for (const wy of [58, 66]) {
      ctx.beginPath();
      ctx.moveTo(96, wy);
      ctx.quadraticCurveTo(128, wy - 4, 160, wy);
      ctx.stroke();
    }
  }

  // 工笔白描鼻梁与鼻翼 (加浓一分确保中近距清晰辨识)
  ctx.strokeStyle = 'rgba(72, 46, 28, 0.85)';
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  ctx.moveTo(126, 94);
  ctx.lineTo(123, 142);
  ctx.quadraticCurveTo(128, 151, 137, 144);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(118, 144, 5.5, Math.PI * 0.6, Math.PI * 1.4);
  ctx.stroke();

  // 嘴巴
  ctx.strokeStyle = p.huadian ? '#b83c32' : '#5e2b22';
  ctx.lineWidth = p.huadian ? 5.5 : 4.5;
  ctx.beginPath();
  if (p.smile >= 1) {
    ctx.moveTo(106, 172);
    ctx.quadraticCurveTo(128, 184, 150, 172);
  } else if (p.smile < 0) {
    ctx.moveTo(108, 178);
    ctx.quadraticCurveTo(128, 170, 148, 178);
  } else {
    ctx.moveTo(108, 175);
    ctx.lineTo(148, 175);
  }
  ctx.stroke();

  // 各式宋代胡须
  const bc = p.beardCol || '#261e18';
  ctx.strokeStyle = bc;
  ctx.fillStyle = bc;
  if (p.beard === 'three_strands') {
    ctx.lineWidth = 3;
    for (const dx of [-18, 0, 18]) {
      ctx.beginPath();
      ctx.moveTo(128 + dx, 186);
      ctx.quadraticCurveTo(128 + dx * 1.2, 220, 128 + dx * 0.9, 248);
      ctx.stroke();
    }
  } else if (p.beard === 'handlebar') {
    ctx.lineWidth = 5;
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.moveTo(128 + side * 4, 164);
      ctx.quadraticCurveTo(128 + side * 26, 162, 128 + side * 38, 174);
      ctx.stroke();
    }
  } else if (p.beard === 'goatee') {
    ctx.beginPath();
    ctx.moveTo(116, 186);
    ctx.lineTo(140, 186);
    ctx.lineTo(128, 224);
    ctx.closePath();
    ctx.fill();
  } else if (p.beard === 'long_white') {
    ctx.lineWidth = 4;
    for (let dx = -24; dx <= 24; dx += 8) {
      ctx.beginPath();
      ctx.moveTo(128 + dx, 184);
      ctx.lineTo(128 + dx * 0.85, 250);
      ctx.stroke();
    }
  } else if (p.beard === 'full_heavy' || p.beard === 'western_full') {
    ctx.globalAlpha = 0.88;
    ctx.beginPath();
    ctx.arc(128, 188, 56, 0.1 * Math.PI, 0.9 * Math.PI);
    ctx.lineTo(74, 152);
    ctx.lineTo(86, 186);
    ctx.lineTo(170, 186);
    ctx.lineTo(182, 152);
    ctx.closePath();
    ctx.fill();
    ctx.globalAlpha = 1.0;
    // 胡须上留出嘴巴轮廓
    ctx.strokeStyle = '#d49a82';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(114, 174);
    ctx.lineTo(142, 174);
    ctx.stroke();
  } else if (p.beard === 'stubble' || p.beard === 'grey_stubble') {
    ctx.fillStyle = bc;
    for (let i = 0; i < 42; i++) {
      const rx = 92 + ((i * 37) % 72);
      const ry = 186 + ((i * 23) % 44);
      ctx.fillRect(rx, ry, 2.5, 4);
    }
  }

  // 柔和椭圆形边缘羽化蒙版，使人脸贴片与椭球头颅无缝融合、绝不露矩形硬边
  ctx.save();
  ctx.globalCompositeOperation = 'destination-in';
  ctx.translate(128, 128);
  ctx.scale(0.95, 1.04);
  const mask = ctx.createRadialGradient(0, 0, 68, 0, 0, 122);
  mask.addColorStop(0.0, 'rgba(0,0,0,1)');
  mask.addColorStop(0.68, 'rgba(0,0,0,0.96)');
  mask.addColorStop(0.88, 'rgba(0,0,0,0.45)');
  mask.addColorStop(1.0, 'rgba(0,0,0,0)');
  ctx.fillStyle = mask;
  ctx.beginPath();
  ctx.arc(0, 0, 124, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  faceTexCache.set(faceId, tex);
  return tex;
}

/**
 * 泥土官道横向边缘羽化 Alpha 蒙版 (消除道路与草地之间的硬切矩形边界)
 */
export function createRoadEdgeAlphaTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const img = ctx.createImageData(256, 256);
  for (let y = 0; y < 256; y++) {
    const v = y / 255;
    const distEdge = Math.min(v, 1 - v);
    for (let x = 0; x < 256; x++) {
      const u = (x / 256) * Math.PI * 2;
      const wobble = 0.04 * Math.sin(u * 3) + 0.025 * Math.cos(u * 7 + y * 0.06);
      const a = Math.max(0, Math.min(1, (distEdge + wobble - 0.02) / 0.18));
      const val = Math.round(a * 255);
      const idx = (y * 256 + x) * 4;
      img.data[idx] = val;
      img.data[idx + 1] = val;
      img.data[idx + 2] = val;
      img.data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  return tex;
}

/**
 * 工笔春柳细叶与淡粉春花瓣贴图 (告别 1px 像素点飘落微粒)
 */
export function createPetalLeafTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, 128, 128);

  // 优雅弯曲尖柳叶剪影 + 淡墨叶脉
  const grad = ctx.createLinearGradient(64, 10, 64, 118);
  grad.addColorStop(0, '#c6cf96');
  grad.addColorStop(0.55, '#96a86e');
  grad.addColorStop(1, '#6f8252');
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.moveTo(64, 10);
  ctx.bezierCurveTo(96, 36, 92, 92, 64, 118);
  ctx.bezierCurveTo(36, 92, 32, 36, 64, 10);
  ctx.fill();

  ctx.strokeStyle = 'rgba(64, 72, 44, 0.55)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(64, 14);
  ctx.quadraticCurveTo(66, 64, 64, 114);
  ctx.stroke();

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * 柔焦多层绒毛状春日柳絮贴图
 */
export function createSoftCatkinTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, 128, 128);

  const grad = ctx.createRadialGradient(64, 64, 4, 64, 64, 58);
  grad.addColorStop(0, 'rgba(252, 246, 226, 0.92)');
  grad.addColorStop(0.35, 'rgba(246, 236, 206, 0.58)');
  grad.addColorStop(0.7, 'rgba(240, 228, 195, 0.16)');
  grad.addColorStop(1, 'rgba(240, 228, 195, 0.0)');
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.arc(64, 64, 58, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = 'rgba(255, 250, 235, 0.55)';
  ctx.lineWidth = 1.6;
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(64, 64);
    ctx.lineTo(64 + Math.cos(a) * 40, 64 + Math.sin(a) * 40);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * 《清明上河图》工笔淡墨河畔芦苇与路缘野草簇贴图
 */
export function createReedGrassTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, 256, 256);
  const rng = createSeededRandom(319);

  for (let i = 0; i < 18; i++) {
    const bx = 56 + rng() * 144;
    const tx = bx + (rng() - 0.5) * 90;
    const ty = 24 + rng() * 96;
    const lw = 3 + rng() * 3.5;
    ctx.strokeStyle = rng() > 0.4 ? '#6f7c4e' : '#8d8c56';
    ctx.lineWidth = lw;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(bx, 252);
    ctx.quadraticCurveTo((bx + tx) * 0.5 + (rng() - 0.5) * 18, 145, tx, ty);
    ctx.stroke();
    // 淡墨勾边
    ctx.strokeStyle = 'rgba(56, 52, 36, 0.35)';
    ctx.lineWidth = 1.2;
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * 北宋老杉木/松木建筑构件纹理 (清晰木纹年轮与拼接木理，取代原泥墙混用贴图)
 */
export function createSongTimberTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(4409);

  ctx.fillStyle = '#c8baa2';
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 420; i++) {
    const x = rng() * 512;
    const w = 0.8 + rng() * 2.2;
    const dark = rng() < 0.55;
    ctx.strokeStyle = dark ? `rgba(74, 50, 30, ${0.08 + rng() * 0.14})` : `rgba(235, 220, 192, ${0.07 + rng() * 0.11})`;
    ctx.lineWidth = w;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    const sway = (rng() - 0.5) * 14;
    ctx.bezierCurveTo(x + sway, 170, x - sway, 340, x, 512);
    ctx.stroke();
  }

  ctx.strokeStyle = 'rgba(54, 36, 20, 0.22)';
  ctx.lineWidth = 2;
  for (const px of [128, 256, 384]) {
    ctx.beginPath();
    ctx.moveTo(px, 0);
    ctx.lineTo(px, 512);
    ctx.stroke();
  }
  for (let k = 0; k < 6; k++) {
    const kx = 32 + rng() * 448;
    const ky = 32 + rng() * 448;
    const kg = ctx.createRadialGradient(kx, ky, 1, kx, ky, 10 + rng() * 8);
    kg.addColorStop(0, 'rgba(62, 40, 22, 0.34)');
    kg.addColorStop(1, 'rgba(62, 40, 22, 0.0)');
    ctx.fillStyle = kg;
    ctx.beginPath();
    ctx.ellipse(kx, ky, 8, 16, 0, 0, Math.PI * 2);
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * 宋代手织丝麻织物十字经纬纹 (用于人物衣袍、伞棚、布幔与花轿)
 */
export function createSongFabricTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(8821);

  ctx.fillStyle = '#ebe4d6';
  ctx.fillRect(0, 0, 256, 256);

  for (let y = 0; y < 256; y += 4) {
    ctx.fillStyle = y % 8 === 0 ? 'rgba(90, 74, 54, 0.08)' : 'rgba(255, 250, 240, 0.10)';
    ctx.fillRect(0, y, 256, 1.5);
  }
  for (let x = 0; x < 256; x += 4) {
    ctx.fillStyle = x % 8 === 0 ? 'rgba(90, 74, 54, 0.07)' : 'rgba(255, 250, 240, 0.09)';
    ctx.fillRect(x, 0, 1.5, 256);
  }
  for (let i = 0; i < 650; i++) {
    ctx.fillStyle = rng() > 0.5 ? 'rgba(80, 66, 48, 0.06)' : 'rgba(255, 252, 244, 0.08)';
    ctx.fillRect(rng() * 256, rng() * 256, 2, 2);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 4);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * 北宋桑皮窗纸纹 (用于直棂窗内衬，透出温润暖黄纸感)
 */
export function createWindowPaperTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(6153);

  const grad = ctx.createRadialGradient(128, 128, 16, 128, 128, 155);
  grad.addColorStop(0, '#f5e7c4');
  grad.addColorStop(0.75, '#e2cfa4');
  grad.addColorStop(1, '#c6b082');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 256, 256);

  ctx.strokeStyle = 'rgba(138, 114, 78, 0.14)';
  ctx.lineWidth = 1;
  for (let i = 0; i < 240; i++) {
    const x = rng() * 256;
    const y = rng() * 256;
    const a = rng() * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(a) * (8 + rng() * 16), y + Math.sin(a) * (8 + rng() * 16));
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
