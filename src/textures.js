/**
 * 纯本地 Canvas 2D 程序化 PBR 纹理与北宋书法牌匾/酒旗工厂
 * 零外部图片依赖，杜绝 404 与跨域污染。
 */
import * as THREE from 'three';

function createSeededRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

/**
 * 东郊与河岸黄土路面纹理
 */
export function createDirtRoadTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(1103);

  ctx.fillStyle = '#a8926d';
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 4500; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const r = 1 + rng() * 3.5;
    const shade = rng();
    ctx.fillStyle =
      shade < 0.45
        ? 'rgba(130, 108, 76, 0.28)'
        : shade < 0.85
          ? 'rgba(196, 174, 134, 0.25)'
          : 'rgba(98, 83, 60, 0.24)';
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }

  // 隐约宋代车辙压痕
  ctx.strokeStyle = 'rgba(118, 98, 68, 0.16)';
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

/**
 * 汴京青石板大街纹理
 */
export function createStoneStreetTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(2049);

  ctx.fillStyle = '#73706a';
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
      const v = Math.floor(126 + (rng() - 0.5) * 26);
      const warm = Math.floor(rng() * 8);
      ctx.fillStyle = `rgb(${v + warm}, ${v + 2}, ${v - 4})`;
      ctx.fillRect(x, y, w, h);

      ctx.strokeStyle = 'rgba(65, 62, 58, 0.45)';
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

/**
 * 青绿草地纹理
 */
export function createGrassGroundTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(773);

  ctx.fillStyle = '#6c7a52';
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 6000; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const l = 4 + rng() * 6;
    ctx.strokeStyle =
      rng() > 0.5 ? 'rgba(90, 108, 66, 0.35)' : 'rgba(132, 138, 88, 0.30)';
    ctx.lineWidth = 1.5;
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

/**
 * 汴河流动水纹贴图
 */
export function createWaterTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  const rng = createSeededRandom(8848);

  const grad = ctx.createLinearGradient(0, 0, 0, 512);
  grad.addColorStop(0, '#3e5d59');
  grad.addColorStop(0.5, '#486a64');
  grad.addColorStop(1, '#3b5854');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 420; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const w = 18 + rng() * 54;
    ctx.strokeStyle =
      rng() > 0.45 ? 'rgba(165, 198, 186, 0.22)' : 'rgba(32, 52, 48, 0.25)';
    ctx.lineWidth = 1.4 + rng() * 1.5;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.quadraticCurveTo(x + w * 0.5, y + (rng() - 0.5) * 6, x + w, y);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.repeat.set(22, 4);
  return tex;
}

/**
 * 宋代木质牌匾/竖招幌书法贴图
 */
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
