import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createTextures } from './textures.js';

const PI = Math.PI, TAU = 2 * PI;
const { sin, cos } = Math;
const sides = [-1, 1];
const sphere = new THREE.SphereGeometry(1, 20, 14);
const cube = new THREE.BoxGeometry();
const material = (color, roughness = .65, metalness = 0, map = null, extra = {}) =>
  new THREE.MeshStandardMaterial({ color, roughness, metalness, map, ...extra });
const luminous = (color, strength) =>
  new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(strength) });

function place(parent, object, x = 0, y = 0, z = 0) {
  parent.add(object);
  object.position.set(x, y, z);
  return object;
}
const group = (parent, ...xyz) => place(parent, new THREE.Group(), ...xyz);
const mesh = (parent, geometry, mat, ...xyz) => place(parent, new THREE.Mesh(geometry, mat), ...xyz);
function scaled(parent, geometry, mat, x, y, z, w, h, d) {
  const obj = mesh(parent, geometry, mat, x, y, z);
  obj.scale.set(w, h, d);
  return obj;
}
const oval = (parent, mat, ...args) => scaled(parent, sphere, mat, ...args);
const box = (parent, mat, ...args) => scaled(parent, cube, mat, ...args);
const drum = (parent, mat, x, y, z, r, h, bottom = r) =>
  mesh(parent, new THREE.CylinderGeometry(r, bottom, h, 48), mat, x, y, z);
const ring = (parent, mat, r, tube, ...xyz) =>
  mesh(parent, new THREE.TorusGeometry(r, tube, 8, 56), mat, ...xyz);
function line(parent, mat, radius, points) {
  const path = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)));
  return mesh(parent, new THREE.TubeGeometry(path, 24, radius, 7), mat);
}

export function createRollyMouse() {
  const root = new THREE.Group();
  // Share the scene's sphere geometry while the detailed model is in flight.
  const fallback = group(root);
  const fur = material(0x997567), pink = material(0xff9999), red = material(0xe32632);
  oval(fallback, fur, 0, .22, .06, .19, .22, .23);
  oval(fallback, fur, 0, .5, -.1, .23, .2, .24);
  oval(fallback, red, 0, .35, 0, .2, .065, .22);
  oval(fallback, pink, 0, .48, -.34, .04, .03, .03);
  for (const s of sides) oval(fallback, pink, s*.19, .63, -.04, .13, .14, .05);

  let rig;
  new GLTFLoader().load('./assets/rolly_mouse.glb?v=12', ({ scene }) => {
    const boneNames = ['Hips', 'Chest', 'Head', 'EarL', 'EarR', 'ArmL', 'ArmR', 'LegL', 'LegR', 'Tail'];
    const bones = Object.fromEntries(boneNames.map(n => [n, scene.getObjectByName(n)]));
    scene.traverse(o => {
      if (o.isMesh) {
        o.castShadow = true;
        o.frustumCulled = false;
      }
    });
    if (boneNames.every(n => bones[n]?.isBone)) {
      const restQ = Object.fromEntries(boneNames.map(n => [n, bones[n].quaternion.clone()]));
      const restP = Object.fromEntries(boneNames.map(n => [n, bones[n].position.clone()]));
      rig = { skinned: true, bones, restQ, restP };
      root.add(scene);
      root.remove(fallback);
      fur.dispose(); pink.dispose(); red.dispose();
      return;
    }
    const names = ['Body', 'Head', 'EarL', 'EarR', 'ArmL', 'ArmR', 'LegL', 'LegR',
      'Tail', 'Scarf', 'ScarfTailL', 'ScarfTailR'];
    const parts = Object.fromEntries(names.map(name => [name, scene.getObjectByName(name)]));
    if (names.some(name => !parts[name])) {
      const box = new THREE.Box3().setFromObject(scene);
      const size = box.getSize(new THREE.Vector3());
      const scale = size.y > 0 ? 0.78 / size.y : 1;
      scene.scale.multiplyScalar(scale);
      scene.rotation.y = PI;
      const box2 = new THREE.Box3().setFromObject(scene);
      const center = box2.getCenter(new THREE.Vector3());
      scene.position.set(-center.x, -box2.min.y, -center.z);
      const single = new THREE.Group();
      single.add(scene);
      rig = { single };
      root.add(single);
      root.remove(fallback);
      fur.dispose(); pink.dispose(); red.dispose();
      return;
    }
    // The GLB exports sibling pivots. Preserve their bind positions while
    // making the ear cups and ribbons follow their respective attachment points.
    parts.Head.attach(parts.EarL);
    parts.Head.attach(parts.EarR);
    parts.Scarf.attach(parts.ScarfTailL);
    parts.Scarf.attach(parts.ScarfTailR);
    parts.Body.attach(parts.Tail);
    const rest = Object.fromEntries(names.map(name => [name, parts[name].position.clone()]));
    scene.traverse(o => { if (o.isMesh) o.castShadow = true; });
    rig = { parts, rest, sides: [
      { sign: -1, ear: parts.EarL, arm: parts.ArmL, leg: parts.LegL, ribbon: parts.ScarfTailL },
      { sign: 1, ear: parts.EarR, arm: parts.ArmR, leg: parts.LegR, ribbon: parts.ScarfTailR }
    ] };
    root.add(scene);
    root.remove(fallback);
    fur.dispose();
    pink.dispose();
    red.dispose();
  }, undefined, error => console.warn('Could not load Rolly mouse. Keeping the fallback.', error));

  let clock = 0, stride = 0, air = 0, flightTime = 0, crouch = 0;
  return { root, update(dt, speed, steer, tiltX, tiltZ, grounded, chargeRatio = 0, sliding = false, leftFoot = false, rightFoot = false) {
    clock += dt;
    const charge = THREE.MathUtils.clamp(chargeRatio, 0, 1);
    // Follow the gauge exactly on the way down, then spring out of the pose.
    crouch = Math.max(charge, crouch * Math.exp(-32 * dt));
    const q = sliding ? Math.max(crouch, 0.55) : crouch;
    flightTime = grounded ? 0 : flightTime + dt;
    air = THREE.MathUtils.damp(air, grounded ? 0 : 1, 21, dt);
    const stretch = air * (.08 + .22 * Math.exp(-7 * flightTime));
    const run = Math.min(1, Math.abs(speed) / 6) * (1 - q) * (1 - air);
    stride += dt * (6 + 17 * run);
    const bob = .023 * run * Math.abs(sin(stride)) + .004 * sin(clock * 3) * (1 - q);
    const lean = (tiltZ * .32 + steer * .1) * (1 - .75 * q);
    const pitch = (tiltX * .22 - .1 * run) * (1 - q);
    if (!rig) {
      fallback.scale.y = 1 - .43 * q + stretch;
      fallback.rotation.set(pitch - .38 * q, steer * .1, lean);
      fallback.position.y = bob;
      return;
    }
    if (rig.skinned) {
      const { bones, restQ, restP } = rig;
      const tmpE = new THREE.Euler(0, 0, 0, 'YXZ');
      const tmpQ = new THREE.Quaternion();
      const setBone = (name, rx, ry, rz) => {
        tmpE.set(rx, ry, rz, 'YXZ');
        tmpQ.setFromEuler(tmpE);
        bones[name].quaternion.copy(restQ[name]).multiply(tmpQ);
      };
      bones.Hips.position.y = restP.Hips.y + bob - .11 * q;
      setBone('Hips', pitch - .55 * q, steer * .08, lean);
      setBone('Chest', -.68 * q + .05 * run * Math.abs(sin(stride)), .12 * run * sin(stride), lean * .35);
      setBone('Head', .82 * q + .12 * air + .03 * sin(clock * 3) * (1 - q), .25 * steer, lean * .4);
      setBone('EarL', .65 * q - .2 * air + .08 * run * sin(stride), 0, -.22 * q + .12 * air);
      setBone('EarR', .65 * q - .2 * air - .08 * run * sin(stride), 0, .22 * q - .12 * air);
      const footL = (leftFoot && !rightFoot ? .35 : 0) + .75 * run * sin(stride);
      const footR = (rightFoot && !leftFoot ? .35 : 0) - .75 * run * sin(stride);
      setBone('LegL', -.95 * q - .35 * air + footL, 0, .22 * q + .12 * air);
      setBone('LegR', -.95 * q - .35 * air + footR, 0, -.22 * q - .12 * air);
      const armBal = (leftFoot && !rightFoot ? -.45 : 0) + (rightFoot && !leftFoot ? .45 : 0);
      setBone('ArmL', .65 * q + .55 * run * cos(stride) - .4 * air, 0, .15 - .12 * q + .45 * air + armBal);
      setBone('ArmR', .65 * q - .55 * run * cos(stride) - .4 * air, 0, -.15 + .12 * q - .45 * air + armBal);
      const tremor = THREE.MathUtils.smoothstep(charge, .85, 1) * .06 * sin(clock * 81);
      setBone('Tail', -1.35 * q - .25 * air, .25 * sin(clock * 5) * (1 - q) + tremor, 0);
      return;
    }
    if (rig.single) {
      const s = rig.single;
      s.position.y = bob - .06 * q;
      s.rotation.set(pitch - .85 * q, steer * .12, lean + .08 * run * sin(stride));
      s.scale.set(1 + .06 * q - .14 * stretch, 1 - .16 * q + .22 * stretch, 1 + .12 * q - .08 * stretch);
      return;
    }

    const { parts: { Body, Head, Tail, Scarf }, rest } = rig;
    // Forward is -Z. During charge, Rolly drapes belly-down over the top arc of the wheel,
    // head peering ahead, arms gripping front-upper rim, hind legs splayed outward/backward.
    Body.position.y = rest.Body.y + bob - .12 * q + .16 * stretch;
    Body.position.z = rest.Body.z - .03 * q;
    Body.rotation.set(pitch - 1.05 * q, steer * .1, lean);
    Body.scale.set(1 + .05 * q - .3 * stretch, 1 + stretch, 1 - .08 * q);
    Head.position.set(-.18 * lean, rest.Head.y + bob - .24 * q + .34 * stretch,
      rest.Head.z - .20 * q + .18 * pitch);
    Head.rotation.set(-.06 * q + .13 * air + .4 * pitch + .025 * sin(clock * 3) * (1 - q),
      .29 * steer, .65 * lean);
    Scarf.position.set(-.13 * lean, rest.Scarf.y + bob - .20 * q + .27 * stretch,
      rest.Scarf.z - .14 * q + .12 * pitch);
    Scarf.rotation.set(pitch - .90 * q, .1 * steer, lean);

    for (const { sign, ear, arm, leg, ribbon } of rig.sides) {
      const step = sign * run * sin(stride);
      const swing = sign * run * cos(stride);
      ear.rotation.set(.22 * q - .26 * air + .1 * step, sign * .12 * q,
        sign * (.18 * air - .18 * q + .04 * swing));
      arm.position.x = rest[arm.name].x - sign * .015 * q;
      arm.position.y = rest[arm.name].y + bob - .16 * q + .22 * stretch + .043 * Math.max(0, step);
      arm.position.z = rest[arm.name].z - .15 * q + .08 * pitch;
      arm.rotation.set(.35 * q + .4 * swing - .15 * air, -sign * .18 * q, sign * (1.32 * air - .38 * q));
      leg.position.x = rest[leg.name].x + sign * .03 * q;
      leg.position.y = rest[leg.name].y + bob - .02 * q + .13 * stretch + .043 * Math.max(0, -step);
      leg.position.z = rest[leg.name].z + .08 * q;
      leg.rotation.set(-.95 * q - .45 * swing - .48 * air, 0, sign * (.23 * air + .22 * q));
      const flutter = sin(clock * 15 + sign * .8) * (.045 + .22 * run + .16 * air);
      ribbon.rotation.set(-.48 * run - .57 * air + .25 * q + flutter, -.28 * steer, sign * flutter);
    }
    const tremor = THREE.MathUtils.smoothstep(charge, .85, 1) * .045 * sin(clock * 81);
    Tail.rotation.set(.45 * q - .32 * air - .19 * run * cos(stride) + tremor,
      (.24 * sin(clock * 4) - .49 * steer) * (1 - q) + tremor, -.18 * lean);
  }};
}

// Wheel details are built in the XY plane. The axle group maps local Z to world X.
function swiss(wheel, t) {
  const wax = material(0xffffff, .18, .04, t.redWax);
  const cheese = material(0xffffff, .72, 0, t.cheeseSide);
  const recess = material(0xe5aa53, .85, 0, t.cheeseRind, { side: THREE.DoubleSide });
  mesh(wheel, new THREE.CylinderGeometry(.65,.65,.44,64,1,true), wax).rotation.x = PI/2;
  const holes = [[-.29,.23,.105],[.04,.38,.068],[.31,.16,.132],[-.08,.025,.14],
    [-.4,-.09,.057],[-.24,-.31,.092],[.12,-.32,.114],[.39,-.14,.058]];
  const disk = new THREE.Shape();
  disk.absarc(0,0,.584,0,TAU,false);
  for (const [x,y,r] of holes) {
    const hole = new THREE.Path();
    hole.absarc(x,y,r,0,TAU,true);
    disk.holes.push(hole);
  }
  const face = new THREE.ShapeGeometry(disk, 32);
  const bowl = new THREE.SphereGeometry(1, 32, 12, 0, TAU, PI/2, PI/2);
  for (const s of sides) {
    const side = group(wheel, 0, 0, s*.22);
    side.rotation.y = s < 0 ? PI : 0;
    mesh(side, face, cheese);
    ring(side, wax, .61, .04);
    for (const [x,y,r] of holes) {
      const cup = mesh(side, bowl, recess, x,y,0);
      cup.rotation.x = PI/2;
      cup.scale.set(r, r*.78, r);
    }
  }
}

function pastry(wheel, t) {
  const dough = material(0xcd793d, .78, 0, t.cheeseRind);
  const glaze = material(0xffffff, .26, 0, t.donutIcing);
  mesh(wheel, new THREE.TorusGeometry(.445,.226,32,72), dough);
  const icing = new THREE.TorusGeometry(.445,.236,32,72);
  const pos = icing.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const u = i % 73 / 72 * TAU, v = Math.floor(i/73) / 32;
    const drip = .24 + .37*Math.pow(.5+.5*sin(11*u+sin(7*u)), 3);
    const a = -drip + v*(PI + drip + .16);
    pos.setXYZ(i, (.445+.236*cos(a))*cos(u), (.445+.236*cos(a))*sin(u), .236*sin(a));
  }
  icing.computeVertexNormals();
  mesh(wheel, icing, glaze);
  const colors = [0xfff3c9,0xffcc37,0x44dbdb,0xb83867,0x8751bc];
  const candy = new THREE.InstancedMesh(new THREE.CapsuleGeometry(.014,.054,3,6), material(0xffffff,.38), 64);
  const temp = new THREE.Object3D();
  for (let i = 0; i < candy.count; i++) {
    const u = i*2.4, a = .04 + (i*.618 % 1)*3.02, radius = .445+.244*cos(a);
    temp.position.set(radius*cos(u),radius*sin(u),.244*sin(a));
    temp.rotation.set(0, PI/2-a, u, 'ZYX');
    temp.rotateZ(i*1.72);
    temp.updateMatrix();
    candy.setMatrixAt(i,temp.matrix);
    candy.setColorAt(i,new THREE.Color(colors[i%colors.length]));
  }
  wheel.add(candy);
}

export function createWheelMesh(type) {
  const root = new THREE.Group(), wheel = group(root), t = createTextures();
  wheel.rotation.y = PI/2;
  if (type === 'donut') pastry(wheel,t);
  else if (type === 'cap') {
    const steel = material(0xffffff,.26,.84,t.metalBrushed);
    const enamel = material(0xffffff,.24,.44,t.capStar);
    const skirt = new THREE.CylinderGeometry(.55,.59,.24,120,3,true);
    const p = skirt.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const angle = Math.atan2(p.getX(i),p.getZ(i));
      const k = 1 + .051*(1+cos(20*angle))*(.5-p.getY(i)/.24);
      p.setXYZ(i,p.getX(i)*k,p.getY(i),p.getZ(i)*k);
    }
    skirt.computeVertexNormals();
    steel.side = THREE.DoubleSide;
    mesh(wheel, skirt, steel).rotation.x = PI/2;
    drum(wheel,material(0xd92128,.24,.44),0,0,.106,.555,.065).rotation.x = PI/2;
    mesh(wheel, new THREE.CircleGeometry(.555, 48), enamel, 0, 0, .14);
    const backDisc = mesh(wheel, new THREE.CircleGeometry(.54, 48), steel, 0, 0, -.02);
    backDisc.rotation.y = PI;
    ring(wheel,steel,.475,.014,0,0,.142);
    ring(wheel,material(0xd92128,.24,.44), .54,.024,0,0,.112);
  } else if (type === 'pblid' || type === 'tin') {
    const tin = type === 'tin', r = tin ? .70 : .632, half = tin ? .215 : .21;
    const paint = tin ? material(0x1b459c,.28,.58,t.metalBrushed) : material(0xd6361c,.42,0,t.pbLid);
    const trim = tin ? material(0xffcf65,.22,.82) : material(0xfff0d4,.38);
    const face = tin ? material(0xffffff,.31,.42,t.cookieTin) : material(0xf45d22,.44);
    const innerMat = tin ? material(0xd2dce6,.24,.88,t.metalBrushed,{side:THREE.DoubleSide}) : material(0xf3ece0,.55,0,null,{side:THREE.DoubleSide});
    // Open outer skirt (asymmetric lid: closed top on +half, hollow open cup on -half)
    mesh(wheel, new THREE.CylinderGeometry(r,r,half*2,56,1,true), paint).rotation.x = PI/2;
    mesh(wheel, new THREE.CircleGeometry(r,56), face, 0,0,half);
    ring(wheel, trim, r-.005,.02,0,0,half+.004);
    ring(wheel, trim, r*.78,.012,0,0,half+.003);
    // Hollow interior wall, inner ceiling, and lip/threads on -half
    mesh(wheel, new THREE.CylinderGeometry(r-.036,r-.036,half*1.92,48,1,true), innerMat, 0,0,-.01).rotation.x = PI/2;
    const ceiling = mesh(wheel, new THREE.CircleGeometry(r-.036,48), innerMat, 0,0,half-.035);
    ceiling.rotation.y = PI;
    ring(wheel, tin ? innerMat : paint, r-.018,.02,0,0,-half);
    if (tin) {
      ring(wheel, trim, r-.005,.016,0,0,-half+.012);
    } else {
      ring(wheel, innerMat, r-.042,.015,0,0,-half*.15);
      ring(wheel, innerMat, r-.042,.015,0,0,-half*.65);
      const ribs = new THREE.InstancedMesh(cube,material(0xe84a27,.4),48);
      for (let i=0; i<ribs.count; i++) {
        const a = i*TAU/ribs.count;
        ribs.setMatrixAt(i,new THREE.Matrix4().makeRotationZ(a)
          .scale(new THREE.Vector3(.024,.024,half*1.82)).setPosition((r+.006)*cos(a),(r+.006)*sin(a),0));
      }
      wheel.add(ribs);
    }
  } else swiss(wheel,t);
  root.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return root;
}

function tiled(map, u, v) {
  const copy = map.clone();
  copy.repeat.set(u,v);
  return copy;
}

function finishes(t) {
  return {
    stone: material(0xabbec8,.89,0,t.brick,{ bumpMap:t.brickBump, bumpScale:.085 }),
    wood: material(0xffffff,.67,0,t.wood,{ bumpMap:t.woodBump, bumpScale:.05 }),
    wood_yellow_trim: material(0xffffff,.67,0,t.wood,{ bumpMap:t.woodBump, bumpScale:.05 }),
    beam_yellow: material(0xf4c430,.42,0,t.wood,{ bumpMap:t.woodBump, bumpScale:.03 }),
    ramp_yellow: material(0xf4c430,.42,0,t.wood,{ bumpMap:t.woodBump, bumpScale:.03 }),
    hurdle_red: material(0xffffff,.45,0,t.hurdleRed),
    hurdle_blue: material(0xffffff,.45,0,t.hurdleBlue),
    crate_mouse: material(0xffffff,.72,0,t.crateMouse),
    finish_check: material(0xffffff,.45,0,t.finishCheck),
    rope: material(0xd2a86e,.82,0,t.wood),
    tire_puddle: material(0x2a241f,.22,.1),
    leaf: material(0xb56629,.65,0,t.wood),
    paint_can: material(0xffffff,.35,.4,t.paintCan),
    matchbox_pipe: material(0x9b4d32,.62,.45,t.copperBrushed),
    coin_stack: material(0xffffff,.25,.82,t.coinFace),
    hazard_ramp: material(0xffffff,.48,.42,t.hazardRamp),
    spoon_basin: material(0x3a6fa8,.35,.2,t.metalBrushed),
    manhole_goal: material(0x4b5158,.55,.65,t.metalBrushed),
    barrel_hazard: material(0xffffff,.42,.2,t.barrelHazard),
    squeak_bottle: material(0x2e8c4e,.28,.1,t.metalBrushed),
    molaro_ramp: material(0xffffff,.36,0,t.molaroRamp),
    grass_lawn: material(0xffffff,.88,0,t.grassLawn),
    soda_can: material(0xd83232,.26,.72,t.metalBrushed),
    cap_red: material(0xff3835,.26,.47,t.metalBrushed),
    donut_pink: material(0xffffff,.32,0,t.donutIcing),
    tin_blue: material(0xffffff,.32,.48,t.cookieTin),
    butter: material(0xffec9b,.44,0,t.cheeseSide),
    copper: material(0xffffff,.3,.72,t.copperBrushed),
    steel: material(0xffffff,.35,.76,t.metalBrushed),
    gold: material(0xffc451,.24,.68,t.metalBrushed,{ emissive:0x472000 }),
    steam: material(0xb3ffff,.3,.38,t.grate,{ emissive:0x087888 }),
    enamel: material(0x77cff5,.22,.24,t.metalBrushed),
    iron: material(0x41404a,.48,.69,t.metalBrushed),
    bulb: luminous(0xffbd59,4)
  };
}

function course(scene, platforms, m) {
  const moving = [], flags = new Map(), steam = [], surfaces = [], platformMeshes = new Map();
  for (const p of platforms) {
    const [w,h,d] = p.size;
    const base = group(scene, ...(p.curPos ?? p.pos));
    base.name = p.id;
    const mat = m[p.material] ?? m.wood;
    const round = p.type === 'cylinder';
    const top = round ? drum(base,mat,0,0,0,w/2,h) : box(base,mat,0,0,0,w,h,d);
    top.castShadow = top.receiveShadow = true;
    top.userData.platformId = p.id;
    platformMeshes.set(p.id, base);
    if (p.material === 'tire_puddle') {
      const rubber = material(0x1a1c20, .82);
      ring(base, rubber, w/2 - .14, .32, 0, h/2 + .02, 0).rotation.x = PI/2;
      for (let i = 0; i < 16; i++) {
        const a = i * TAU / 16;
        const tread = box(base, rubber, Math.cos(a)*(w/2+.16), h/2+.02, Math.sin(a)*(w/2+.16), .12, .24, .32);
        tread.rotation.y = -a;
      }
      ring(base, m.steel, w/2 - .42, .05, 0, h/2 + .02, 0).rotation.x = PI/2;
    } else if (p.material === 'leaf') {
      const leafShape = new THREE.Shape();
      leafShape.moveTo(0, -w*.48);
      leafShape.bezierCurveTo(w*.45, -w*.25, w*.48, w*.22, 0, w*.52);
      leafShape.bezierCurveTo(-w*.48, w*.22, -w*.45, -w*.25, 0, -w*.48);
      const leafGeo = new THREE.ExtrudeGeometry(leafShape, { depth: .06, bevelEnabled: false });
      const leafMesh = mesh(base, leafGeo, material(0xc97b36, .62), 0, h/2 + .07, 0);
      leafMesh.rotation.x = -PI/2;
      leafMesh.castShadow = true;
      box(base, material(0x7a4218, .7), 0, h/2 + .08, 0, .05, .03, w*.88);
    } else if (p.material === 'paint_can') {
      ring(base, m.steel, w/2 + .02, .045, 0, h/2, 0).rotation.x = PI/2;
      ring(base, m.steel, w/2 + .02, .045, 0, -h/2, 0).rotation.x = PI/2;
      ring(base, m.steel, w*.38, .025, 0, h/2 + .02, 0).rotation.x = PI/2;
      mesh(base, new THREE.TorusGeometry(w/2 + .06, .025, 8, 32, PI), m.steel, 0, h*.22, 0);
      oval(base, material(0x2f6e6d, .25), w*.45, h/2 - .05, 0, .08, .12, .08);
    } else if (p.material === 'matchbox_pipe') {
      for (const s of sides) ring(base, m.iron, w*.54, .08, 0, 0, s*(d/2 - .12));
      box(base, material(0xc92a2a, .55), 0, -.38, d*.22, w + .2, .4, 1.6);
      for (let i = -2; i <= 2; i++) {
        box(base, m.wood, i*.28, -.16, d*.22 + .95, .08, .08, .7);
        oval(base, material(0xd92424, .4), i*.28, -.16, d*.22 + 1.32, .06, .06, .08);
      }
    } else if (p.material === 'coin_stack') {
      for (let i = 0; i < 4; i++) {
        const off = (i % 2 ? .08 : -.06);
        drum(base, m.steel, off, -h/2 + .12 + i*(h/4), off*.5, w/2 + .02, h/4 - .02);
        ring(base, m.steel, w/2 + .02, .025, off, -h/2 + .12 + i*(h/4), off*.5).rotation.x = PI/2;
      }
    } else if (p.material === 'spoon_basin') {
      ring(base, m.spoon_basin, w/2 + .03, .08, 0, h/2, 0).rotation.x = PI/2;
      drum(base, material(0x523c2a, .22), 0, h/2 + .01, 0, w/2 - .18, .03);
      oval(base, m.steel, 0, h/2 + .08, .1, .35, .1, .52);
      box(base, m.steel, 0, h/2 + .65, -d*.18, .22, 1.3, .08).rotation.x = .38;
    } else if (p.material === 'manhole_goal') {
      ring(base, m.iron, w/2 + .06, .12, 0, h/2, 0).rotation.x = PI/2;
      ring(base, m.steel, w*.36, .05, 0, h/2 + .02, 0).rotation.x = PI/2;
      const shaft = new THREE.MeshBasicMaterial({ color: 0xffe49e, transparent: true, opacity: .14, depthWrite: false, blending: THREE.AdditiveBlending });
      drum(base, shaft, 0, h/2 + 4.5, 0, w*.32, 9.0, w*.48);
    } else if (p.material === 'barrel_hazard') {
      ring(base, m.iron, w/2 + .03, .05, 0, h*.18, 0).rotation.x = PI/2;
      ring(base, m.iron, w/2 + .03, .05, 0, -h*.18, 0).rotation.x = PI/2;
      ring(base, m.iron, w/2 + .02, .04, 0, h/2, 0).rotation.x = PI/2;
      drum(base, m.steel, w*.22, h/2 + .04, 0, .14, .08);
      drum(base, m.steel, -w*.22, h/2 + .04, 0, .1, .08);
    } else if (p.material === 'squeak_bottle') {
      drum(base, m.squeak_bottle, 0, h/2 + .22, 0, w*.28, .44, w*.46);
      drum(base, m.cap_red, 0, h/2 + .52, 0, w*.3, .16);
    } else if (p.material === 'soda_can') {
      drum(base, m.steel, 0, h/2 + .08, 0, w*.42, .16, w/2);
      ring(base, m.steel, w*.42, .035, 0, h/2 + .16, 0).rotation.x = PI/2;
      ring(base, m.steel, .14, .02, .12, h/2 + .17, 0).rotation.x = PI/2;
    } else if (round) {
      const trim = p.material === 'tin_blue' ? m.gold : mat;
      ring(base,trim,w/2-.035,.045,0,h/2-.04,0).rotation.x = PI/2;
      if (p.material === 'donut_pink') {
        drum(base,m.butter,0,-h*.17,0,w/2+.01,h*.62);
      }
    } else if (p.material === 'wood_yellow_trim' || p.material === 'wood') {
      for (const s of sides) {
        const curb = box(base,m.beam_yellow,s*(w/2-.07),h/2-.02,0,.14,.14,d);
        curb.castShadow = curb.receiveShadow = true;
      }
    } else if (p.material === 'gold' || p.type === 'moving') {
      box(base,m.gold,0,-h*.24,0,w+.025,.065,d+.025);
    }
    if (p.ropes) {
      for (const s of sides) {
        const rx = s*(w/2-.08), posts = Math.max(2, Math.round(d/2.5)+1);
        for (let i=0; i<posts; i++) {
          const rz = -d/2 + (d*i)/(posts-1);
          const post = drum(base,m.gold,rx,h/2+.36,rz,.045,.72);
          post.castShadow = true;
          oval(base,m.gold,rx,h/2+.74,rz,.07,.07,.07);
          if (i < posts-1) {
            const nz = -d/2 + (d*(i+1))/(posts-1);
            const sag = line(base,m.rope,.028,[[rx,h/2+.62,rz],[rx,h/2+.48,(rz+nz)/2],[rx,h/2+.62,nz]]);
            sag.castShadow = true;
          }
        }
      }
    }
    if (p.pins) {
      for (const [px,pz] of [[-w*.28,-d*.18],[-w*.18,-d*.25],[-w*.32,-d*.28],[w*.28,d*.18],[w*.22,d*.26]]) {
        const pin = drum(base,m.hurdle_red,px,h/2+.26,pz,.08,.52,.11);
        pin.castShadow = true;
        oval(base,m.hurdle_red,px,h/2+.55,pz,.07,.07,.07);
      }
    }
    if (p.goal) {
      for (const s of sides) {
        const pillar = box(base,m.hurdle_red,s*(w/2-.3),h/2+2.2,0,.45,4.4,.45);
        pillar.castShadow = true;
      }
      const banner = box(base,m.finish_check,0,h/2+4.2,0,w-.2,.85,.48);
      banner.castShadow = true;
      const trophy = place(base,createWheelMesh('cheese'),0,h/2+1.6,0);
      trophy.scale.setScalar(1.65);
    }
    // Match the physics surface, which rises along -Z.
    if (p.type === 'ramp') base.rotation.x = Math.atan(p.slopeX ?? .35);
    top.updateWorldMatrix(true, false);
    surfaces.push(top);
    if (p.type === 'moving') moving.push({base,p,top});
    if (p.checkpoint) {
      const pole = group(base,w*.39,h/2,0);
      drum(pole,m.gold,0,1,0,.044,2);
      oval(pole,m.gold,0,2,0,.09,.09,.09);
      const cloth = material(0xf5393b,.7,0,null,{emissive:0x701208});
      box(pole,cloth,.4,1.63,0,.78,.48,.046);
      box(pole,m.bulb,.36,1.63,.026,.18,.18,.01).rotation.z = PI/4;
      flags.set(p.checkpoint,cloth);
    }
    if (p.type === 'boost') {
      const vent = luminous(0x55edff,2);
      ring(base,vent,w*.43,.046,0,h/2,0).rotation.x = PI/2;
      for (let i=0; i<4; i++) {
        const mist = new THREE.MeshBasicMaterial({color:0xbbfaff,transparent:true,depthWrite:false});
        const puff = ring(base,mist,.53,.035);
        puff.rotation.x = PI/2;
        steam.push({puff,phase:i/4});
      }
    }
  }
  return {
    surfaces,
    platformMeshes,
    activateCheckpoint(id) {
      const flag = flags.get(id);
      if (flag) {
        flag.color.setHex(0x36ed94);
        flag.emissive.setHex(0x087248);
      }
    },
    update(time) {
      for (const {base,p,top} of moving) {
        base.position.fromArray(p.curPos ?? p.pos);
        top.updateWorldMatrix(true, false);
      }
      for (const {puff,phase} of steam) {
        const u = (time*.67 + phase)%1;
        puff.position.set(.16*sin(6*u)*u,.16+2.65*u,0);
        puff.scale.setScalar(.68+u*.94);
        puff.material.opacity = .62*(1-u)**2;
      }
    }
  };
}

function sewer(scene, m, t) {
  const brick = material(0xffffff,.93,0,tiled(t.brick,6,3),{
    bumpMap:tiled(t.brickBump,6,3), bumpScale:.12
  });
  const rust = material(0xad7152,.55,.54,t.copperBrushed);
  const lights = [];
  const cone = new THREE.MeshBasicMaterial({
    color:0xffaf48,transparent:true,opacity:.066,depthWrite:false,blending:THREE.AdditiveBlending
  });
  // Open passage through the upper half of the barrel vault, including the spawn camera.
  const vault = mesh(scene,new THREE.CylinderGeometry(8,8,31,48,1,true,0,PI),brick,0,6,-8.5);
  vault.rotation.set(PI/2,0,PI/2,'ZXY');
  brick.side = THREE.DoubleSide;
  for (const s of sides) {
    box(scene,brick,8.35*s,1.2,-8.5,.7,10,31);
    box(scene,m.stone,s*6.93,-2.8,-8.5,2.15,2.3,31);
    drum(scene,rust,s*7.54,.12,-8.5,.36,31).rotation.x = PI/2;
    for (let i=0; i<4; i++) {
      const z = 3-i*7.55, y = 2.65+i*.58;
      ring(scene,m.iron,.381,.069,s*7.54,.12,z);
      const lamp = group(scene,s*6.86,y,z);
      box(lamp,m.iron,s*.55,.68,0,1.18,.095,.1);
      drum(lamp,m.iron,0,.39,0,.14,.48,.39);
      drum(lamp,m.bulb,0,-.14,0,.28,.64,.235);
      drum(lamp,m.iron,0,-.5,0,.305,.11);
      drum(lamp,cone,0,-2.64,0,.22,4.25,1.55);
      if (i%2 === (s>0?1:0)) {
        lights.push(place(lamp,new THREE.PointLight(0xffa039,19,11),-s*.38,-.25,0));
      }
    }
  }
  mesh(scene,new THREE.TorusGeometry(7.5,.48,12,64,PI),m.stone,0,5.8,6.5);
  for (const s of sides) box(scene,m.stone,s*7.5,2.05,6.5,.94,7.5,.94);
  const flow = tiled(t.water,3,7);
  const water = mesh(scene,new THREE.PlaneGeometry(16,32,40,72),
    material(0xffffff,.19,.24,flow,{bumpMap:flow,bumpScale:.09,emissive:0x032b2a}),0,-3.2,-8);
  water.rotation.x = -PI/2;
  const points = water.geometry.attributes.position;
  return time => {
    lights.forEach((light,i) => {
      light.intensity = 23 + 1.6*sin(time*9+i) + .9*sin(time*21+i*3);
    });
    flow.offset.y = time*.095;
    for (let i=0; i<points.count; i++) {
      const x = points.getX(i), y = points.getY(i);
      points.setZ(i,.046*sin(2*x+y+time*2)+.029*sin(y*2.5-time*3));
    }
    points.needsUpdate = true;
    water.geometry.computeVertexNormals();
  };
}

function kitchen(scene,m,t) {
  const tiles = material(0xffffff,.31,0,tiled(t.kitchenTile,12,6));
  const checker = material(0xffffff,.42,0,tiled(t.checkerTile,4,14));
  box(scene,checker,0,-5,-66,26,.5,84);
  for (const s of sides) {
    box(scene,tiles,s*12.5,16,-66,1,42,84);
    for (let i=0; i<7; i++) {
      const z = -30-i*12, y = 1+i*3.35;
      const cabinet = group(scene,s*10,y-6,z);
      box(cabinet,m.wood,0,0,0,4,12,11.9);
      box(cabinet,m.enamel,0,6,0,4.65,.35,12);
      for (const offset of [-2.9,2.9]) {
        box(cabinet,m.wood,-s*2.12,.3,offset,.25,9.9,5.56);
        box(cabinet,m.gold,-s*2.37,4,offset*.43,.22,.29,1.05);
      }
      const lamp = group(scene,s*7,y+8,z);
      drum(lamp,m.iron,0,5,0,.046,10);
      drum(lamp,m.enamel,0,.33,0,.36,1.22,1.5);
      drum(lamp,m.bulb,0,-.31,0,1.42,.086);
      oval(lamp,m.bulb,0,-.32,0,.45,.41,.45);
      if (i>=2 && i<=5) {
        const pan = group(scene,s*8.68,y+4,z+3);
        pan.rotation.y = -s*1.05;
        drum(pan,m.copper,0,0,0,1.54,.62,1.26).rotation.x = PI/2;
        ring(pan,m.gold,1.5,.06,0,0,.31);
        box(pan,m.iron,0,2.74,0,.36,3,.22);
        ring(pan,m.gold,.24,.056,0,4.38,0);
        drum(pan,m.iron,0,6.9,0,.04,4.68);
      }
    }
  }
  const jar = group(scene,-8.55,1.18,-30);
  const peanut = material(0xc97a36,.47,0,t.wood);
  drum(jar,peanut,0,2.53,0,2.06,5.06);
  drum(jar,m.butter,0,2.47,0,2.08,3);
  drum(jar,m.cap_red,0,2.55,0,2.1,1.55);
  drum(jar,peanut,0,5.36,0,1.68,.61,2.06);
  drum(jar,material(0xffffff,.39,0,t.pbLid),0,5.98,0,1.85,.72);
  const bakery = group(scene,8.74,4.53,-42);
  const carton = material(0xff92ac,.71);
  box(bakery,carton,0,.88,0,5.5,1.76,7);
  box(bakery,m.donut_pink,0,1.91,0,5.72,.4,7.24);
  box(bakery,m.butter,0,1.07,0,5.77,2.16,.6);
  const donut = place(bakery,createWheelMesh('donut'),0,2.72,0);
  donut.rotation.z = PI/2;
  donut.scale.setScalar(2.6);
  for (const [x,y,z] of [[-9,4.53,-41],[9,17.93,-91],[-9,21.28,-102]]) {
    for (let i=0; i<3; i++) {
      const tin = place(scene,createWheelMesh('tin'),x+.15*sin(i),y+.59+i*1.16,z);
      tin.rotation.z = PI/2;
      tin.scale.set(3.56,3.1,3.1);
    }
  }
}


function rooftop(scene,m) {
  const sky = new THREE.MeshBasicMaterial({color:0x101338,side:THREE.BackSide,fog:false});
  const night = sky.color.clone();
  mesh(scene,new THREE.SphereGeometry(104,48,24),sky,0,26,-119);
  const stars = [];
  for (let i=0; i<1800; i++) {
    const a = i*2.39996, y = (i+.5)/900-1, r = Math.sqrt(1-y*y);
    stars.push(98*r*cos(a),26+98*y,-119+98*r*sin(a));
  }
  const field = new THREE.BufferGeometry();
  field.setAttribute('position',new THREE.Float32BufferAttribute(stars,3));
  const skyStars = new THREE.Points(field,new THREE.PointsMaterial({
    color:0xffefcb,size:.29,fog:false,transparent:true,opacity:.91
  }));
  scene.add(skyStars);
  const glass = material(0x355b90,.17,.47,m.steel.map,{emissive:0x172849});
  for (const s of sides) {
    const roof = group(scene,10*s,20,-120);
    roof.rotation.z = -s*.29;
    box(roof,m.iron,0,0,0,10,.6,24);
    box(roof,glass,0,.36,0,7,.17,20);
    for (const x of [-3.5,0,3.5]) box(roof,m.copper,x,.49,0,.15,.21,20.2);
    for (let i=0; i<=5; i++) box(roof,m.copper,0,.49,4*i-10,7.2,.21,.18);
    const x = s*7;
    for (let i=0; i<=3; i++) {
      const z = -108-i*8, y = 30+i*2.7;
      drum(scene,m.iron,x,(y+21)/2,z,.097,y-21);
      oval(scene,m.gold,x,y,z,.2,.2,.2);
      if (i===3) break;
      const wire = [];
      for (let j=0; j<=12; j++) {
        const u = j/12, h = y+2.7*u-1.68*sin(PI*u);
        wire.push([x,h,z-u*8]);
        if (j%2) oval(scene,m.bulb,x,h-.14,z-u*8,.117,.18,.117);
      }
      line(scene,m.iron,.025,wire);
    }
  }
  const altar = group(scene,.5,33.3,-125.5);
  const trophy = place(altar,createWheelMesh('cheese'));
  trophy.scale.setScalar(2.32);
  trophy.traverse(o => {
    if (o.isMesh) {
      o.material.emissive.setHex(o.material.map.name === 'redWax' ? 0x830907 : 0xffa718);
      o.material.emissiveIntensity = .48;
    }
  });
  const halo = ring(altar,m.bulb,2.06,.027,0,0,-1.62);
  const glow = place(altar,new THREE.PointLight(0xffad3d,34,10),0,1,1.95);
  return (time, paris = 0) => {
    sky.color.copy(scene.background).lerp(night, paris);
    skyStars.visible = paris > .001;
    skyStars.material.opacity = .91 * paris;
    trophy.rotation.y = -PI/2 + .48*sin(time*1.3);
    trophy.rotation.x = .11*sin(time*1.5);
    halo.scale.setScalar(1+.04*sin(time*2));
    glow.intensity = 34+5*sin(time*2);
  };
}

function skyCloudCourse(scene) {
  const skyGeo = new THREE.SphereGeometry(480, 40, 24);
  const pos = skyGeo.attributes.position;
  const cols = [];
  const topCol = new THREE.Color(0x4f8ec9);
  const midCol = new THREE.Color(0xa8d0f0);
  const horCol = new THREE.Color(0xf8caa0);
  const tmp = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const t = THREE.MathUtils.clamp((pos.getY(i) + 60) / 420, 0, 1);
    if (t < 0.35) tmp.copy(horCol).lerp(midCol, t / 0.35);
    else tmp.copy(midCol).lerp(topCol, (t - 0.35) / 0.65);
    cols.push(tmp.r, tmp.g, tmp.b);
  }
  skyGeo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  const sky = new THREE.Mesh(skyGeo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false }));
  sky.position.set(0, 15, -65);
  scene.add(sky);

  const uniforms = { uTime: { value: 0 } };
  const cloudVert = `
    varying vec2 vUv;
    varying float vDist;
    void main() {
      vUv = uv;
      vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
      vDist = length(mvPos.xyz);
      gl_Position = projectionMatrix * mvPos;
    }
  `;
  const cloudFrag = `
    uniform float uTime;
    uniform float uLayer;
    varying vec2 vUv;
    varying float vDist;
    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
    }
    float noise(vec2 p) {
      vec2 i = floor(p), f = fract(p);
      f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
                 mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
    }
    float fbm(vec2 p) {
      float v = 0.0, a = 0.5;
      for (int i = 0; i < 4; i++) {
        v += a * noise(p);
        p = p * 2.03 + vec2(17.1, 31.7);
        a *= 0.5;
      }
      return v;
    }
    void main() {
      vec2 uv = vUv * 18.0 + vec2(uTime * (0.018 + uLayer * 0.006), uTime * 0.005 + uLayer * 3.1);
      float n = fbm(uv);
      float n2 = fbm(uv * 1.8 - vec2(uTime * 0.008, 0.0));
      float d = smoothstep(0.36, 0.68, n * 0.65 + n2 * 0.42);
      float edgeFade = smoothstep(0.0, 0.18, vUv.x) * smoothstep(1.0, 0.82, vUv.x)
                     * smoothstep(0.0, 0.18, vUv.y) * smoothstep(1.0, 0.82, vUv.y);
      float distFade = 1.0 - smoothstep(140.0, 290.0, vDist);
      vec3 sunCol = vec3(1.0, 0.98, 0.94);
      vec3 shadeCol = vec3(0.50, 0.65, 0.84);
      vec3 col = mix(shadeCol, sunCol, smoothstep(0.35, 0.85, n2));
      float alpha = d * edgeFade * distFade * (0.92 - uLayer * 0.14);
      if (alpha < 0.01) discard;
      gl_FragColor = vec4(col, alpha);
    }
  `;
  const geo = new THREE.PlaneGeometry(420, 420, 1, 1);
  [-11.5, -16.0].forEach((yPos, idx) => {
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: uniforms.uTime, uLayer: { value: idx } },
      vertexShader: cloudVert,
      fragmentShader: cloudFrag,
      transparent: true,
      depthWrite: false
    });
    const plane = new THREE.Mesh(geo, mat);
    plane.rotation.x = -PI / 2;
    plane.position.set(0, yPos, -65);
    scene.add(plane);
  });

  // 3D billowing cumulus cloud clusters below and flanking the course
  const cloudGroup = new THREE.Group();
  scene.add(cloudGroup);
  const rand = s => {
    const v = Math.sin(s * 12.9898 + 78.233) * 43758.5453;
    return v - Math.floor(v);
  };
  const clusters = 50;
  const maxPuffs = clusters * 7;
  const puffGeo = new THREE.SphereGeometry(1, 14, 10);
  const puffMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.92, metalness: 0.0, flatShading: false });
  const clouds = new THREE.InstancedMesh(puffGeo, puffMat, maxPuffs);
  const dummy = new THREE.Object3D();
  const topTint = new THREE.Color(0xfff9f0);
  const botTint = new THREE.Color(0xb8cde3);
  const tint = new THREE.Color();
  let count = 0;
  for (let i = 0; i < clusters; i++) {
    const cx = (rand(i * 7 + 1) - 0.5) * 104;
    const cz = 18 - rand(i * 7 + 2) * 173;
    const baseY = -4.2 - rand(i * 7 + 3) * 6.5 + Math.max(0, (-cz - 25) * 0.15);
    const rx = 4.5 + rand(i * 7 + 4) * 3.0;
    const ry = 2.2 + rand(i * 7 + 5) * 1.4;
    const rz = 3.8 + rand(i * 7 + 6) * 2.4;
    dummy.position.set(cx, baseY, cz);
    dummy.scale.set(rx, ry, rz);
    dummy.updateMatrix();
    clouds.setMatrixAt(count, dummy.matrix);
    clouds.setColorAt(count++, topTint);
    const lobes = 4 + Math.floor(rand(i * 11 + 3) * 3);
    for (let j = 0; j < lobes && count < maxPuffs; j++) {
      const a = (j / lobes) * TAU + rand(i * 19 + j) * 0.8;
      const dist = 0.55 + rand(i * 23 + j) * 0.55;
      const dy = (rand(i * 29 + j) - 0.55) * ry * 0.7;
      const s = 0.55 + rand(i * 31 + j) * 0.45;
      dummy.position.set(cx + Math.cos(a) * rx * dist, baseY + dy, cz + Math.sin(a) * rz * dist);
      dummy.scale.set(rx * s, ry * s * 0.9, rz * s);
      dummy.updateMatrix();
      clouds.setMatrixAt(count, dummy.matrix);
      tint.copy(botTint).lerp(topTint, dy >= 0 ? 0.85 : 0.25);
      clouds.setColorAt(count++, tint);
    }
  }
  clouds.count = count;
  clouds.instanceMatrix.needsUpdate = true;
  if (clouds.instanceColor) clouds.instanceColor.needsUpdate = true;
  cloudGroup.add(clouds);
  return time => {
    uniforms.uTime.value = time;
    cloudGroup.position.x = Math.sin(time * 0.04) * 3.5;
  };
}

function parkBackdrop(scene, t) {
  const skyGeo = new THREE.SphereGeometry(420, 32, 16);
  const sky = new THREE.Mesh(skyGeo, new THREE.MeshBasicMaterial({ color: 0x87c6f5, side: THREE.BackSide, fog: false, depthWrite: false }));
  scene.add(sky);
  const lawn = mesh(scene, new THREE.PlaneGeometry(360, 360), material(0xffffff, .9, 0, tiled(t.grassLawn, 24, 24)), 0, -4.6, -20);
  lawn.rotation.x = -PI / 2;
  lawn.receiveShadow = true;
  return () => {};
}

export function createWorldView(scene, worldKey, platforms, themeOverride) {
  const worldGroup = new THREE.Group();
  scene.add(worldGroup);
  const textures = createTextures(), m = finishes(textures);
  const path = course(worldGroup, platforms, m);
  let drift = () => {};
  if (worldKey === 'sewer') drift = sewer(worldGroup, m, textures);
  else if (worldKey === 'park') drift = parkBackdrop(worldGroup, textures);
  else drift = skyCloudCourse(worldGroup);
  let elapsed = 0;
  return {
    worldGroup,
    surfaces: path.surfaces,
    platformMeshes: path.platformMeshes,
    update(dt, simTime) {
      elapsed = simTime ?? elapsed + dt;
      path.update(elapsed);
      drift(elapsed);
    },
    activateCheckpoint(cpId) { path.activateCheckpoint(cpId); },
    dispose() { scene.remove(worldGroup); }
  };
}

export function buildEnvironmentAndProps(scene, physicsPlatforms) {
  return createWorldView(scene, 'sky', physicsPlatforms);
}
