import { COURSE_PLATFORMS, DEFAULT_PHYSICS, STAGES, WHEEL_PRESETS, WORLDS } from './levels.js';

const COYOTE_TIME = 0.15;
const AIM_SPEED = 0.55;
const clamp = (v, min, max) => Math.max(min, Math.min(max, v));

function spawnPoint(stage) {
  const [x, y, z] = stage.warpPos;
  return { x, y, z, stage: stage.id, heading: 0 };
}

// Platforms use center coordinates. A ramp is a box rotated about its X axis,
// so its upper face is both shorter in Z and shifted toward positive Z.
function surfaceAt(p, x, z, margin = 0) {
  const dx = x - p.curPos[0];
  const dz = z - p.curPos[2];
  const [width, height, depth] = p.size;
  const halfWidth = width / 2 + margin;
  if (Math.abs(dx) > halfWidth) return null;
  if (p.type === 'ramp') {
    const slope = p.slopeX ?? 0.35;
    const factor = Math.hypot(1, slope);
    const localZ = dz * factor - height / 2 * slope;
    if (Math.abs(localZ) > depth / 2 + margin) return null;
    return p.curPos[1] + (height / 2 - slope * clamp(localZ, -depth / 2, depth / 2)) / factor;
  }
  if (p.type === 'cylinder') {
    if (dx * dx + dz * dz > halfWidth * halfWidth) return null;
  } else if (Math.abs(dz) > depth / 2 + margin) {
    return null;
  }
  return p.curPos[1] + height / 2;
}

export class RollyPhysics {
  constructor(platforms = COURSE_PLATFORMS, config = DEFAULT_PHYSICS) {
    this.worldId = 'sky';
    this.worldFloorY = -4;
    this.spawnOrigin = [0, 0.5, 0];
    this.config = { ...DEFAULT_PHYSICS, ...config };
    this.wheelKey = 'cheese';
    this.wheel = WHEEL_PRESETS.cheese;
    this.pos = { x: 0, y: 0, z: 0 };
    this.vel = { x: 0, y: 0, z: 0 };
    this.activatedCheckpoints = new Set();
    this.sliding = false;
    this.slideVisual = 0;
    this.setPlatforms(platforms);
    this.fullRestart();
  }

  setPlatforms(platforms) {
    this.platforms = platforms.map(p => ({
      ...p, curPos: [...p.pos], prevPos: [...p.pos], delta: [0, 0, 0]
    }));
  }

  loadWorld(world) {
    if (!world) return;
    this.worldId = world.id;
    this.worldFloorY = world.floorY ?? -4;
    this.spawnOrigin = world.spawnPos ?? [0, 0.5, 0];
    this.setPlatforms(world.platforms);
    if (world.defaultWheel && WHEEL_PRESETS[world.defaultWheel]) {
      this.wheelKey = world.defaultWheel;
      this.wheel = WHEEL_PRESETS[world.defaultWheel];
    }
    this.fullRestart();
  }

  setWheel(key) {
    if (!Object.hasOwn(WHEEL_PRESETS, key)) return;
    const next = WHEEL_PRESETS[key];
    const delta = next.radius - this.wheel.radius;
    if (this.grounded || delta > 0) this.pos.y += delta;
    this.wheelKey = key;
    this.wheel = next;
  }

  cancelCharge() {
    this.isCharging = false;
    this.chargeRatio = 0;
  }

  _spawn(cp) {
    this.currentStage = cp.stage;
    Object.assign(this.pos, { x: cp.x, y: cp.y + this.wheel.radius, z: cp.z });
    Object.assign(this.vel, { x: 0, y: 0, z: 0 });
    this.heading = cp.heading;
    this.rollAngle = 0;
    this.tiltX = this.tiltZ = this.tiltVelX = this.tiltVelZ = 0;
    this.sliding = false;
    this.slideVisual = 0;
    this.cancelCharge();
    this.squash = 0;
    this.groundPlatform = this.platforms.find(p => {
      const y = surfaceAt(p, cp.x, cp.z);
      return y !== null && Math.abs(y - cp.y) < 0.001;
    }) ?? null;
    this.grounded = !!this.groundPlatform;
    this.coyoteTimer = this.grounded ? COYOTE_TIME : 0;
  }

  resetToCheckpoint(forceStart = false) {
    const start = forceStart || this.config.noCheckpointMode;
    const [sx, sy, sz] = this.spawnOrigin ?? [0, 0.5, 0];
    const originCp = { x: sx, y: sy, z: sz, stage: 1, heading: 0 };
    this._spawn(start ? originCp : (this.activeCheckpoint ?? originCp));
  }

  warpToStage(stageId) {
    if (this.worldId === 'sky') {
      const stage = STAGES.find(s => s.id === stageId);
      if (!stage) return false;
      this.won = false;
      this.activatedCheckpoints.clear();
      for (const p of this.platforms) {
        if (p.checkpoint && p.stage < stage.id) this.activatedCheckpoints.add(p.checkpoint);
      }
      this.activeCheckpoint = spawnPoint(stage);
      this._spawn(this.activeCheckpoint);
      return true;
    }
    this.won = false;
    this.activatedCheckpoints.clear();
    const [sx, sy, sz] = this.spawnOrigin ?? [0, 0.5, 0];
    this.activeCheckpoint = { x: sx, y: sy, z: sz, stage: 1, heading: 0 };
    this._spawn(this.activeCheckpoint);
    return true;
  }

  fullRestart() {
    this.time = 0;
    this.falls = 0;
    this.updatePlatforms(0);
    this.warpToStage(1);
  }

  updatePlatforms(simTime) {
    for (const p of this.platforms) {
      if (p.type !== 'moving') continue;
      const axis = 'xyz'.indexOf(p.moveAxis);
      p.prevPos[axis] = p.curPos[axis];
      const phase = simTime * (p.moveSpeed ?? 1.4) + (p.movePhase ?? 0);
      p.curPos[axis] = p.pos[axis] + Math.sin(phase) * (p.moveAmp ?? 2);
      p.delta[axis] = p.curPos[axis] - p.prevPos[axis];
    }
  }

  _drive(dt, input, throttle, fx, fz) {
    const { vel, wheel, config: cfg } = this;
    const factor = this.isCharging ? AIM_SPEED : 1;
    const accel = wheel.accel * cfg.accelScale * factor;
    const limit = wheel.maxSpeed * cfg.maxSpeedScale * factor;
    if (this.grounded) {
      // Dampen across the axle independently so slippery wheels can drift.
      const sideDrag = this.sliding ? 0.6 : wheel.grip * cfg.gripScale;
      const side = (-vel.x * fz + vel.z * fx) * Math.exp(-sideDrag * dt);
      let along = vel.x * fx + vel.z * fz + (this.sliding ? 0 : accel * throttle * dt);
      const mudDrag = (!this.sliding && this.groundPlatform?.sludge) ? 5.5 : 0;
      const forwardDrag = this.sliding ? 0.55 : (input.brake ? 13 : throttle ? mudDrag : (2.2 + mudDrag));
      along *= Math.exp(-forwardDrag * dt);
      along = clamp(along, -limit, limit);
      vel.x = fx * along - fz * side;
      vel.z = fz * along + fx * side;
      const slope = this.groundPlatform?.slopeX ?? 0;
      if (!input.brake) vel.z += cfg.gravity * slope / (1 + slope * slope) * dt * factor;
    } else {
      // Air steering and a light brake let the player correct the landing.
      vel.x += fx * throttle * accel * 0.42 * dt;
      vel.z += fz * throttle * accel * 0.42 * dt;
      const speed = Math.hypot(vel.x, vel.z);
      const drag = input.brake ? Math.exp(-2.8 * dt) : 1;
      const scale = speed > limit * 1.15 ? Math.min(drag, limit * 1.15 / speed) : drag;
      vel.x *= scale;
      vel.z *= scale;
    }
  }

  _jump(fx, fz, callbacks) {
    const { wheel, config: cfg } = this;
    // A press and release within a few simulation ticks is a clean tap.
    const ratio = this.chargeRatio * wheel.chargeTime * cfg.chargeTimeScale <= 0.05
      ? 0 : this.chargeRatio;
    const minJump = wheel.minJump * cfg.minJumpScale;
    const sludgeScale = (!this.sliding && this.groundPlatform?.sludge) ? 0.72 : 1.0;
    this.vel.y = (minJump + (wheel.maxJump - minJump) * Math.pow(ratio, 0.85)) * cfg.maxJumpScale * sludgeScale;
    this.vel.x += fx * (1.8 * ratio);
    this.vel.z += fz * (1.8 * ratio);
    this.grounded = false;
    this.groundPlatform = null;
    this.coyoteTimer = 0;
    this.cancelCharge();
    callbacks.onJump?.(ratio);
  }

  _wheelRadiusAlong(nx, ny, nz) {
    const fx = -Math.sin(this.heading);
    const fz = -Math.cos(this.heading);
    const ax = Math.cos(this.heading);
    const az = -Math.sin(this.heading);
    const R = this.wheel.radius;
    const T = this.wheel.halfWidth ?? 0.22;
    const alongF = nx * fx + nz * fz;
    const alongA = nx * ax + nz * az;
    return Math.hypot(alongF * R, alongA * T, ny * R);
  }

  _land(previousBottom, previousZ, callbacks) {
    const { pos, vel, wheel } = this;
    const wasGrounded = this.grounded;
    this.grounded = false;
    this.groundPlatform = null;
    if (vel.y > 0) return;

    // Sweep the wheel's bottom through the highest reachable surface.
    // Steam pads sit on a base; only one contact may win per simulation tick.
    let surface = -Infinity;
    let hit = null;
    let hitClearance = wheel.radius;
    for (const p of this.platforms) {
      const top = surfaceAt(p, pos.x, pos.z, 0.02);
      if (top === null || top <= surface) continue;
      const clearance = p.type === 'ramp' ? wheel.radius * Math.hypot(1, p.slopeX ?? 0.35) : wheel.radius;
      const stepUp = wasGrounded ? (p.type === 'boost' ? 0.27 : 0.09) : 0.001;
      const stepDown = wasGrounded ? 0.09 : 0;
      // Test the old foot against the old surface. An uphill crossing can
      // otherwise miss the ramp if it rises above the foot during this tick.
      const previousTop = p.type === 'ramp'
        ? surfaceAt(p, pos.x, previousZ, 0.02) ?? top
        : top - (wasGrounded ? 0 : p.delta[1]);
      if (previousBottom + stepUp >= previousTop && pos.y - clearance <= top + stepDown) {
        surface = top;
        hit = p;
        hitClearance = clearance;
      }
    }
    if (!hit) return;
    pos.y = surface + hitClearance;
    this.currentStage = Math.max(this.currentStage, hit.stage ?? 1);
    if (hit.type === 'boost') {
      this.cancelCharge();
      this.coyoteTimer = 0;
      this.squash = 0.8;
      vel.y = hit.boostY ?? 16.5;
      callbacks.onBoost?.(hit);
      return;
    }

    const impact = -vel.y;
    if (!wasGrounded && impact > 3.5) {
      const intensity = Math.min(1, impact / 18);
      this.squash = intensity;
      callbacks.onLand?.(intensity);
    }
    if (hit.checkpoint) {
      this.currentStage = Math.max(this.currentStage, hit.stage + 1);
      if (!this.config.noCheckpointMode && !this.activatedCheckpoints.has(hit.checkpoint)) {
        this.activatedCheckpoints.add(hit.checkpoint);
        this.activeCheckpoint = {
          x: hit.curPos[0], y: surface, z: hit.curPos[2], heading: 0, stage: hit.stage + 1
        };
        callbacks.onCheckpoint?.(hit.checkpoint, hit);
      }
    }
    // Only springy wheels bounce. Keep the finish and checkpoint landings stable.
    if (impact > 7 && wheel.bounce > 0.2 && !hit.goal && !hit.checkpoint) {
      vel.y = impact * wheel.bounce;
      this.coyoteTimer = 0;
      return;
    }
    vel.y = 0;
    this.grounded = true;
    this.groundPlatform = hit;
    this.coyoteTimer = COYOTE_TIME;
    if (hit.goal) {
      this.won = true;
      this.cancelCharge();
      vel.x = vel.z = 0;
      callbacks.onVictory?.();
    }
  }

  _resolveSolidCollisions() {
    const { pos, vel, wheel } = this;
    const r = wheel.radius;
    for (const p of this.platforms) {
      if (p.type === 'boost') continue;
      const [px, py, pz] = p.curPos;
      const [w, h, d] = p.size;
      const top = py + h / 2;
      const bottom = py - h / 2;

      if (p.ropes && pos.y + r > top && pos.y - r < top + 0.85 && Math.abs(pos.z - pz) <= d / 2) {
        const railX = w / 2 - 0.08;
        const rSide = this._wheelRadiusAlong(1, 0, 0);
        const minX = px - railX + rSide;
        const maxX = px + railX - rSide;
        if (pos.x < minX) {
          pos.x = minX;
          if (vel.x < 0) vel.x = 0;
        } else if (pos.x > maxX) {
          pos.x = maxX;
          if (vel.x > 0) vel.x = 0;
        }
      }

      if (p === this.groundPlatform) continue;

      if (p.type === 'ramp') {
        const angle = Math.atan(p.slopeX ?? 0.35);
        const c = Math.cos(angle);
        const s = Math.sin(angle);
        const lx = pos.x - px;
        const dy = pos.y - py;
        const dz = pos.z - pz;
        const ly = dy * c + dz * s;
        const lz = -dy * s + dz * c;
        const cx = clamp(lx, -w / 2, w / 2);
        const cy = clamp(ly, -h / 2, h / 2);
        const cz = clamp(lz, -d / 2, d / 2);
        const dlx = lx - cx;
        const dly = ly - cy;
        const dlz = lz - cz;
        if (dly > 0 && Math.abs(lx) <= w / 2 && Math.abs(lz) <= d / 2) continue;
        const dist = Math.hypot(dlx, dly, dlz);
        if (dist < 1e-6) continue;
        const lnx = dlx / dist;
        const lny = dly / dist;
        const lnz = dlz / dist;
        const nx = lnx;
        const ny = lny * c - lnz * s;
        const nz = lny * s + lnz * c;
        const effR = this._wheelRadiusAlong(nx, ny, nz);
        if (dist < effR) {
          const pen = effR - dist;
          pos.x += nx * pen;
          pos.y += ny * pen;
          pos.z += nz * pen;
          const vn = vel.x * nx + vel.y * ny + vel.z * nz;
          if (vn < 0) {
            vel.x -= vn * nx;
            vel.y -= vn * ny;
            vel.z -= vn * nz;
          }
        }
        continue;
      }

      if (pos.y - r >= top - 0.08 || pos.y + r <= bottom) continue;

      if (p.type === 'cylinder') {
        const dx = pos.x - px;
        const dz = pos.z - pz;
        const xzDist = Math.hypot(dx, dz);
        const rad = w / 2;
        const cx = xzDist > rad && xzDist > 1e-6 ? px + dx * (rad / xzDist) : pos.x;
        const cz = xzDist > rad && xzDist > 1e-6 ? pz + dz * (rad / xzDist) : pos.z;
        const cy = clamp(pos.y, bottom, top);
        const vx = pos.x - cx;
        const vy = pos.y - cy;
        const vz = pos.z - cz;
        const dist = Math.hypot(vx, vy, vz);
        if (dist < 1e-6) continue;
        const nx = vx / dist;
        const ny = vy / dist;
        const nz = vz / dist;
        const effR = this._wheelRadiusAlong(nx, ny, nz);
        if (dist < effR) {
          const pen = effR - dist;
          pos.x += nx * pen;
          pos.y += ny * pen;
          pos.z += nz * pen;
          const vn = vel.x * nx + vel.y * ny + vel.z * nz;
          if (vn < 0) {
            vel.x -= vn * nx;
            vel.y -= vn * ny;
            vel.z -= vn * nz;
          }
        }
        continue;
      }

      const hw = w / 2;
      const hd = d / 2;
      const cx = clamp(pos.x, px - hw, px + hw);
      const cy = clamp(pos.y, bottom, top);
      const cz = clamp(pos.z, pz - hd, pz + hd);
      const dx = pos.x - cx;
      const dy = pos.y - cy;
      const dz = pos.z - cz;
      const dist = Math.hypot(dx, dy, dz);
      if (dist < 1e-6) continue;
      const nx = dx / dist;
      const ny = dy / dist;
      const nz = dz / dist;
      const effR = this._wheelRadiusAlong(nx, ny, nz);
      if (dist < effR) {
        const pen = effR - dist;
        pos.x += nx * pen;
        pos.y += ny * pen;
        pos.z += nz * pen;
        const vn = vel.x * nx + vel.y * ny + vel.z * nz;
        if (vn < 0) {
          vel.x -= vn * nx;
          vel.y -= vn * ny;
          vel.z -= vn * nz;
        }
      }
    }
  }

  step(dt, input = {}, simTime = this.time + dt, callbacks = {}) {
    if (this.won) return;
    this.time += dt;
    this.updatePlatforms(simTime);
    const { pos, vel, config: cfg, wheel } = this;
    if (this.grounded && this.groundPlatform?.type === 'moving') {
      const [dx, dy, dz] = this.groundPlatform.delta;
      pos.x += dx;
      pos.y += dy;
      pos.z += dz;
    }

    const leftFoot = !!(input.leftFoot || input.left);
    const rightFoot = !!(input.rightFoot || input.right);
    const bothFeet = leftFoot && rightFoot;
    const steering = bothFeet ? 0 : (leftFoot ? 1 : 0) - (rightFoot ? 1 : 0);
    const throttle = (bothFeet || input.forward) ? 1 : (input.backward ? -1 : ((leftFoot || rightFoot) ? 0.28 : 0));

    const speed = Math.hypot(vel.x, vel.z);
    const slowFactor = speed < 4.0 ? 1.45 : 0.72;
    const chargeTurnScale = this.isCharging ? 0.6 : 1.0;
    this.heading += steering * wheel.turnRate * cfg.turnScale * slowFactor * chargeTurnScale * (input.brake ? 0.65 : 1) * dt;
    const fx = -Math.sin(this.heading);
    const fz = -Math.cos(this.heading);

    if (!this.grounded && input.spinClick && !this.sliding) {
      this.sliding = true;
      this.cancelCharge();
      callbacks.onSpinSlide?.();
    }
    if (this.sliding && this.grounded && input.jumpPressed) {
      this.sliding = false;
      this.vel.y = 4.5;
      this.grounded = false;
      this.groundPlatform = null;
      callbacks.onJump?.(0.15);
    }
    this.slideVisual += ((this.sliding ? 1 : 0) - this.slideVisual) * (1 - Math.exp(-16 * dt));

    const held = input.jumpHeld ?? input.jump ?? input.jumpPressed;
    const released = input.jumpReleased || (!held && this.isCharging);
    const canCharge = (this.grounded || this.coyoteTimer > 0) && !this.sliding;
    if (!canCharge) this.cancelCharge();
    if (canCharge && !this.isCharging && (held || input.jumpPressed)) {
      this.isCharging = true;
      vel.x *= AIM_SPEED;
      vel.z *= AIM_SPEED;
    }
    if (this.isCharging && !released) {
      this.chargeRatio = Math.min(1, this.chargeRatio + dt / (wheel.chargeTime * cfg.chargeTimeScale));
    }
    const autoJump = this.isCharging && this.chargeRatio >= 1;
    this.squash += ((this.isCharging ? this.chargeRatio : 0) - this.squash) * (1 - Math.exp(-20 * dt));
    this._drive(dt, input, throttle, fx, fz);
    if (this.isCharging && (released || autoJump)) {
      this._jump(fx, fz, callbacks);
    } else {
      vel.y -= cfg.gravity * dt;
    }

    const previousBottom = pos.y - wheel.radius;
    const previousZ = pos.z;
    pos.x += vel.x * dt;
    pos.y += vel.y * dt;
    pos.z += vel.z * dt;
    this.rollAngle -= (vel.x * fx + vel.z * fz) * dt / wheel.radius;
    this._land(previousBottom, previousZ, callbacks);
    this._resolveSolidCollisions();
    if (this.won) return;
    if (!this.grounded) {
      this.coyoteTimer = Math.max(0, this.coyoteTimer - dt);
      if (this.coyoteTimer < 1e-8) {
        this.coyoteTimer = 0;
        this.cancelCharge();
      }
    }

    const sensitivity = cfg.balanceSensitivity / wheel.stability;
    const lean = steering * (0.5 + 0.55 * Math.hypot(vel.x, vel.z) / wheel.maxSpeed);
    // The mouse pitches about its axle (X) and leans into turns about Z.
    const targetX = input.brake ? 0 : -throttle * 0.42 * sensitivity;
    const targetZ = input.brake ? 0 : lean * sensitivity;
    const spring = input.brake ? 28 : 14;
    this.tiltVelX += ((targetX - this.tiltX) * spring - this.tiltVelX * 5) * dt;
    this.tiltVelZ += ((targetZ - this.tiltZ) * spring - this.tiltVelZ * 5) * dt;
    this.tiltX = clamp(this.tiltX + this.tiltVelX * dt, -1.2, 1.2);
    this.tiltZ = clamp(this.tiltZ + this.tiltVelZ * dt, -1.2, 1.2);

    const unbalanced = cfg.hardcoreBalance && this.grounded && Math.hypot(this.tiltX, this.tiltZ) > 1.05;
    const floorLimit = this.worldId === 'sky' ? STAGES[this.currentStage - 1].floorY : this.worldFloorY;
    if (unbalanced || pos.y < floorLimit) {
      this.falls++;
      this.resetToCheckpoint();
      callbacks.onFall?.(unbalanced ? 'balance' : 'void');
    }
  }
}
