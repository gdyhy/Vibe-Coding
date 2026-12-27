import * as THREE from 'three';

const SIZE = 512;
const TAU = Math.PI * 2;
let cached;

// All maps share one deterministic seed. Keep gameplay randomness independent.
export function createTextures() {
  if (cached) return cached;
  let seed = 4723;
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  const maps = {};

  function paint(name, base, draw, grain = 0) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = SIZE;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = base;
    ctx.fillRect(0, 0, SIZE, SIZE);
    draw(ctx);
    if (grain) {
      const pixels = ctx.getImageData(0, 0, SIZE, SIZE);
      const data = pixels.data;
      for (let i = 0; i < data.length; i += 4) {
        const offset = (random() - 0.5) * grain;
        data[i] += offset;
        data[i + 1] += offset;
        data[i + 2] += offset;
      }
      ctx.putImageData(pixels, 0, 0);
    }
    const map = new THREE.CanvasTexture(canvas);
    map.name = name;
    if (!name.endsWith('Bump')) map.colorSpace = THREE.SRGBColorSpace;
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    maps[name] = map;
  }

  function rect(ctx, x, y, w, h, r, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.fill();
  }

  function fade(ctx, x, y, dx, dy, colors) {
    const gradient = ctx.createLinearGradient(x, y, x + dx, y + dy);
    colors.forEach((color, i) => gradient.addColorStop(i / (colors.length - 1), color));
    return gradient;
  }

  // Staggered rows wrap across both side edges. Reuse each brick's chipped
  // silhouette and the oak knots in the corresponding linear height maps.
  const bricks = Array.from({ length: 32 }, () => ({
    radius: 5 + random() * 6,
    color: ['#995548', '#ad6549', '#925347', '#b46d55', '#784744'][Math.floor(random() * 5)]
  }));
  const knots = [91, 373, 221, 122];
  for (const bump of [false, true]) {
    paint(bump ? 'brickBump' : 'brick', bump ? '#303030' : '#564e49', ctx => {
      for (let row = 0; row < 8; row++) {
        for (let col = 0; col < 4 + row % 2; col++) {
          const { radius, color } = bricks[row * 4 + col % 4];
          const x = col * 128 - (row % 2) * 64, y = row * 64;
          rect(ctx, x + 2, y + 2, 124, 60, radius, bump ? '#878787' : '#673c35');
          rect(ctx, x + 3, y + 2, 121, 56, radius, bump ? '#bcbcbc' : '#da9170');
          rect(ctx, x + 5, y + 5, 118, 53, radius, bump ? '#dedede' : color);
        }
      }
      for (let i = 0; i < 5500; i++) {
        ctx.fillStyle = random() < 0.5 ? '#ffffff13' : '#0000001a';
        ctx.fillRect(random() * SIZE, random() * SIZE, 1 + random() * 5, 1 + random() * 2);
      }
    }, 23);

    paint(bump ? 'woodBump' : 'wood', bump ? '#353535' : '#60351e', ctx => {
      knots.forEach((knot, board) => {
        const start = board * 128;
        ctx.fillStyle = bump ? '#bcbcbc' : ['#bd7640', '#cc874b', '#b97440', '#d59356'][board];
        ctx.fillRect(start + 2, 0, 124, SIZE);
        ctx.fillStyle = '#fffada66';
        ctx.fillRect(start + 2, 0, 3, SIZE);
        for (let i = 0; i < 62; i++) {
          const u = (i - 31) * 1.85;
          ctx.strokeStyle = i % 3 ? '#16040028' : '#ffffff30';
          ctx.lineWidth = 0.5 + (i % 5) * 0.34;
          ctx.beginPath();
          for (let y = 0; y <= SIZE; y += 4) {
            const wave = Math.sin(y * TAU / SIZE * 3 + board + u / 18) * 3;
            const bend = Math.sign(u) * 13 * Math.exp(-((y - knot) ** 2 / 1600 + u * u / 650));
            ctx.lineTo(start + 64 + u + wave + bend, y);
          }
          ctx.stroke();
        }
        ctx.fillStyle = bump ? '#787878' : '#7e411fc9';
        ctx.beginPath();
        ctx.ellipse(start + 64, knot, 6, 14, 0.12, 0, TAU);
        ctx.fill();
      });
    }, 13);
  }

  for (const checker of [true, false]) {
    paint(checker ? 'checkerTile' : 'kitchenTile', '#aa9984', ctx => {
      for (let y = 0; y < SIZE; y += 128) {
        for (let x = 0; x < SIZE; x += 128) {
          const dark = checker && (x + y) % 256;
          rect(ctx, x + 2, y + 2, 124, 124, 6, fade(ctx, x, y, 30, 105,
            dark ? ['#567281', '#284454'] : ['#fff9df', '#f1d9ac']));
          rect(ctx, x + 6, y + 5, 115, 3, 1, '#ffffff70');
          if (!checker) {
            ctx.save();
            ctx.translate(x + 64, y + 64);
            ctx.rotate(Math.PI / 4);
            rect(ctx, -13, -13, 26, 26, 3, '#619caf');
            rect(ctx, -8, -8, 16, 16, 2, '#f9ebc7');
            rect(ctx, -5, -5, 10, 10, 1, '#48829c');
            ctx.restore();
          }
        }
      }
    }, 7);
  }

  for (const [name, base] of Object.entries({
    cheeseSide: '#ffd859', cheeseRind: '#efaa36', donutIcing: '#ff88b3'
  })) {
    paint(name, base, ctx => {
      // Small flecks only. Swiss cavities and sugar sprinkles are modeled in 3D.
      for (let i = 0; i < 1800; i++) {
        ctx.fillStyle = i % 2 ? '#ffffff20' : '#9d300f12';
        ctx.beginPath();
        ctx.arc(random() * SIZE, random() * SIZE, 0.5 + random() * 2, 0, TAU);
        ctx.fill();
      }
    }, 8);
  }

  paint('redWax', '#5a1c19', ctx => {
    for (let i = 0; i < 1400; i++) {
      ctx.fillStyle = i % 2 ? '#7b2a2433' : '#320b0933';
      ctx.beginPath();
      ctx.arc(random() * SIZE, random() * SIZE, 1 + random() * 2.5, 0, TAU);
      ctx.fill();
    }
    ctx.strokeStyle = '#ffd447';
    ctx.fillStyle = '#ffd447';
    ctx.lineWidth = 4;
    ctx.font = '900 44px "Arial Black", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (let i = 0; i < 2; i++) {
      const cx = 128 + i * 256;
      ctx.fillText('ROLLY', cx - 36, 256);
      ctx.beginPath();
      ctx.arc(cx + 68, 256, 28, 0, TAU);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx + 52, 232, 11, 0, TAU);
      ctx.arc(cx + 84, 232, 11, 0, TAU);
      ctx.fill();
    }
  }, 6);

  for (const copper of [false, true]) {
    paint(copper ? 'copperBrushed' : 'metalBrushed', copper ? '#d58252' : '#c2cdd4', ctx => {
      if (copper) {
        for (let y = -1; y <= 32; y++) {
          for (let x = -1; x <= 32; x++) {
            const u = x * 16 + (y % 2) * 8, v = y * 16;
            ctx.fillStyle = fade(ctx, u, v - 8, 2, 16, ['#63270335', '#ffdfab44']);
            ctx.beginPath();
            ctx.arc(u, v, 7 + random() * 2, 0, TAU);
            ctx.fill();
          }
        }
      }
      for (let i = 0; i < 4200; i++) {
        ctx.fillStyle = i % 2 ? '#ffffff1a' : '#33151011';
        const x = random() * SIZE, y = random() * SIZE, length = 15 + random() * 115;
        ctx.fillRect(x, y, length, 0.8);
        if (x + length > SIZE) ctx.fillRect(x - SIZE, y, length, 0.8);
      }
    }, 10);
  }

  paint('cookieTin', '#183788', ctx => {
    ctx.translate(256, 256);
    ctx.strokeStyle = '#ffda81';
    for (const radius of [125, 132, 208, 231, 240]) {
      ctx.lineWidth = radius === 231 ? 7 : 2;
      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, TAU);
      ctx.stroke();
    }
    for (let i = 0; i < 24; i++) {
      ctx.rotate(TAU / 24);
      ctx.beginPath();
      ctx.ellipse(0, 170, 11, 25, 0.45, 0, TAU);
      ctx.stroke();
      rect(ctx, -3, 216, 6, 6, 3, '#ffda81');
      if (i % 3 === 0) {
        ctx.beginPath();
        ctx.ellipse(0, 58, 17, 49, 0, 0, TAU);
        ctx.stroke();
      }
    }
  }, 6);

  paint('pbLid', '#bb331c', ctx => {
    for (let x = 0; x < SIZE; x += 8) {
      ctx.fillStyle = fade(ctx, x, 0, 8, 0, ['#b32b13', '#ff7540', '#e2441f', '#b32b13']);
      ctx.fillRect(x, 0, 8, SIZE);
    }
  }, 6);

  paint('grate', '#89a6ad', ctx => {
    for (let y = 0; y < SIZE; y += 64) {
      for (let x = 0; x < SIZE; x += 128) {
        rect(ctx, x + 8, y + 12, 112, 44, 22, '#ddf9ff');
        rect(ctx, x + 8, y + 8, 112, 44, 22, '#264554');
        rect(ctx, x + 12, y + 16, 104, 34, 17, '#102937');
      }
    }
  }, 14);

  paint('water', '#0c4246', ctx => {
    for (let i = 0; i < 320; i++) {
      const x = random() * SIZE, y = random() * SIZE, w = 5 + random() * 53;
      ctx.fillStyle = i % 3 ? '#45d7c22b' : '#031b2c55';
      for (const u of [x - SIZE, x, x + SIZE]) {
        ctx.beginPath();
        ctx.ellipse(u, y, w, 1 + i % 4, 0.06, 0, TAU);
        ctx.fill();
      }
    }
  }, 4);

  for (const [name, col] of [['hurdleRed', '#d92828'], ['hurdleBlue', '#2468c8']]) {
    paint(name, '#f5f6f8', ctx => {
      ctx.fillStyle = col;
      for (let x = -SIZE; x < SIZE * 2; x += 96) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x + 48, 0);
        ctx.lineTo(x - 16, SIZE);
        ctx.lineTo(x - 64, SIZE);
        ctx.closePath();
        ctx.fill();
      }
    }, 6);
  }

  paint('crateMouse', '#b97e46', ctx => {
    ctx.strokeStyle = '#6e431c';
    ctx.lineWidth = 22;
    ctx.strokeRect(11, 11, SIZE - 22, SIZE - 22);
    ctx.beginPath();
    ctx.moveTo(22, 22);
    ctx.lineTo(SIZE - 22, SIZE - 22);
    ctx.moveTo(SIZE - 22, 22);
    ctx.lineTo(22, SIZE - 22);
    ctx.stroke();
    ctx.fillStyle = '#cf2424';
    ctx.beginPath();
    ctx.arc(256, 268, 66, 0, TAU);
    ctx.arc(204, 206, 36, 0, TAU);
    ctx.arc(308, 206, 36, 0, TAU);
    ctx.fill();
  }, 10);

  paint('finishCheck', '#ffffff', ctx => {
    ctx.fillStyle = '#d92424';
    for (let y = 0; y < 8; y++) {
      for (let x = 0; x < 8; x++) {
        if ((x + y) % 2 === 0) ctx.fillRect(x * 64, y * 64, 64, 64);
      }
    }
  }, 4);

  paint('capStar', '#d6242b', ctx => {
    ctx.strokeStyle = '#e7edf3';
    ctx.lineWidth = 22;
    ctx.beginPath();
    ctx.arc(256, 256, 224, 0, TAU);
    ctx.stroke();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    for (let i = 0; i < 10; i++) {
      const r = i % 2 === 0 ? 128 : 54;
      const a = -Math.PI / 2 + i * Math.PI / 5;
      const px = 256 + Math.cos(a) * r, py = 256 + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fill();
  }, 4);

  paint('hazardRamp', '#333b44', ctx => {
    ctx.fillStyle = '#48525e';
    for (let y = 16; y < SIZE; y += 32) {
      for (let x = 16; x < SIZE; x += 32) {
        ctx.fillRect(x - 6, y - 3, 12, 6);
      }
    }
    ctx.fillStyle = '#f2b824';
    ctx.fillRect(0, 0, 44, SIZE);
    ctx.fillRect(SIZE - 44, 0, 44, SIZE);
    ctx.fillStyle = '#191c20';
    for (let y = -44; y < SIZE + 44; y += 44) {
      ctx.fillRect(0, y, 44, 22);
      ctx.fillRect(SIZE - 44, y + 22, 44, 22);
    }
  }, 6);

  paint('paintCan', '#2f6e6d', ctx => {
    ctx.fillStyle = '#dce5e2';
    ctx.fillRect(0, 120, SIZE, 272);
    ctx.fillStyle = '#1f4e4d';
    ctx.fillRect(0, 120, SIZE, 34);
    ctx.fillStyle = '#182423';
    ctx.font = 'bold 64px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('DRABBO', 256, 232);
    ctx.font = 'bold 28px sans-serif';
    ctx.fillText('Swamp Teal No. 5', 256, 290);
  }, 8);

  paint('coinFace', '#bfc6ce', ctx => {
    ctx.strokeStyle = '#7e8690';
    ctx.lineWidth = 18;
    ctx.beginPath();
    ctx.arc(256, 256, 224, 0, TAU);
    ctx.stroke();
    ctx.fillStyle = '#5c646e';
    ctx.beginPath();
    ctx.arc(256, 268, 62, 0, TAU);
    ctx.arc(208, 210, 32, 0, TAU);
    ctx.arc(304, 210, 32, 0, TAU);
    ctx.fill();
    ctx.font = 'bold 34px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('ONE RIND · 1971', 256, 404);
  }, 6);

  paint('barrelHazard', '#eab31a', ctx => {
    ctx.fillStyle = '#1e2022';
    ctx.fillRect(0, 150, SIZE, 180);
    ctx.fillStyle = '#eab31a';
    ctx.font = 'bold 46px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('IT IS NOT MUD', 256, 256);
  }, 6);

  paint('molaroRamp', '#2095a8', ctx => {
    ctx.fillStyle = '#f2f7fa';
    ctx.fillRect(0, 0, 36, SIZE);
    ctx.fillRect(SIZE - 36, 0, 36, SIZE);
    for (let y = 360; y >= 90; y -= 120) {
      ctx.beginPath();
      ctx.moveTo(150, y + 60);
      ctx.lineTo(256, y);
      ctx.lineTo(362, y + 60);
      ctx.lineTo(334, y + 86);
      ctx.lineTo(256, y + 40);
      ctx.lineTo(178, y + 86);
      ctx.closePath();
      ctx.fill();
    }
  }, 6);

  paint('grassLawn', '#589e47', ctx => {
    for (let i = 0; i < 900; i++) {
      ctx.fillStyle = i % 2 ? '#6ab654' : '#4a893b';
      ctx.fillRect(Math.random() * SIZE, Math.random() * SIZE, 4 + Math.random() * 5, 10 + Math.random() * 14);
    }
  }, 16);

  cached = maps;
  return maps;
}
