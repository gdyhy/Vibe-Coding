/**
 * 零不自觉晃动的第一人称漫游控制器
 * 核心设计原则:
 *  1. 彻底关闭 Head-Bob (恒定眼高 1.65m，camera.rotation.z 恒为 0)
 *  2. 默认采用免指针锁定的画布平滑拖拽环视 + Q/E 与方向键转向
 *  3. 支持 V 键切换 PointerLock 沉浸模式，并硬性丢弃 |movementX|>120 || |movementY|>120 跳变帧
 *  4. 指数平滑接地 (groundY) 贴合虹桥与斜坡，绝无台阶跳变感
 */
import * as THREE from 'three';
import { getWalkableHeight, getGroundMaterial } from './terrain.js';

export const EYE_HEIGHT = 1.65;
const WALK_SPEED = 4.4;
const RUN_SPEED = 7.6;
const KEY_TURN_SPEED = 1.65;
const DRAG_SENSITIVITY = 0.0032;
const LOCK_SENSITIVITY = 0.0020;
const PITCH_LIMIT = Math.PI * 0.42; // 约 ±75.6° 防止万向锁翻转

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

export class FirstPersonController {
  constructor(camera, domElement, collisionWorld, options = {}) {
    this.camera = camera;
    this.domElement = domElement;
    this.collisionWorld = collisionWorld;
    this.onStep = options.onStep || null;
    this.onPointerLockChange = options.onPointerLockChange || null;

    this.camera.rotation.order = 'YXZ';
    this.camera.rotation.z = 0;

    this.x = 136.0;
    this.z = 1.5;
    this.groundY = getWalkableHeight(this.x, this.z);
    this.yaw = Math.PI / 2;
    this.pitch = -0.02;

    this.velX = 0;
    this.velZ = 0;
    this.stepDistance = 0;

    this.pointerLockMode = false;
    this.isDragging = false;
    this.lastMouseX = 0;
    this.lastMouseY = 0;
    this.enabled = true;
    this.dialogueFrozen = false;

    // 用于锁鼠模式下的微抖抑制目标角
    this._targetYaw = this.yaw;
    this._targetPitch = this.pitch;

    this.keys = new Set();
    this._bindEvents();
    this.syncCamera();
  }

  _bindEvents() {
    this._onKeyDown = (e) => {
      if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) {
        if (this.enabled) e.preventDefault();
      }
      this.keys.add(e.code);
    };

    this._onKeyUp = (e) => {
      this.keys.delete(e.code);
    };

    this._onMouseDown = (e) => {
      if (!this.enabled || this.dialogueFrozen) return;
      if (this.pointerLockMode) {
        if (document.pointerLockElement !== this.domElement) {
          this.domElement.requestPointerLock?.();
        }
        return;
      }
      if (e.button === 0 || e.button === 2) {
        this.isDragging = true;
        this.lastMouseX = e.clientX;
        this.lastMouseY = e.clientY;
        this.domElement.style.cursor = 'grabbing';
      }
    };

    this._onMouseMove = (e) => {
      if (!this.enabled || this.dialogueFrozen) return;

      if (document.pointerLockElement === this.domElement) {
        // 丢弃浏览器重聚焦时偶发的超大跳变帧
        if (Math.abs(e.movementX) > 120 || Math.abs(e.movementY) > 120) {
          return;
        }
        this._targetYaw -= e.movementX * LOCK_SENSITIVITY;
        this._targetPitch = clamp(
          this._targetPitch - e.movementY * LOCK_SENSITIVITY,
          -PITCH_LIMIT,
          PITCH_LIMIT
        );
        return;
      }

      if (!this.isDragging) return;
      const dx = e.clientX - this.lastMouseX;
      const dy = e.clientY - this.lastMouseY;
      this.lastMouseX = e.clientX;
      this.lastMouseY = e.clientY;

      if (Math.abs(dx) > 140 || Math.abs(dy) > 140) return;

      this._targetYaw -= dx * DRAG_SENSITIVITY;
      this._targetPitch = clamp(
        this._targetPitch - dy * DRAG_SENSITIVITY,
        -PITCH_LIMIT,
        PITCH_LIMIT
      );
      this.yaw = this._targetYaw;
      this.pitch = this._targetPitch;
    };

    this._onMouseUp = () => {
      this.isDragging = false;
      this.domElement.style.cursor = this.pointerLockMode ? 'crosshair' : 'grab';
    };

    this._onLockChange = () => {
      const locked = document.pointerLockElement === this.domElement;
      if (this.onPointerLockChange) {
        this.onPointerLockChange(this.pointerLockMode, locked);
      }
    };

    this._onBlur = () => {
      this.keys.clear();
      this.isDragging = false;
    };

    window.addEventListener('keydown', this._onKeyDown);
    window.addEventListener('keyup', this._onKeyUp);
    window.addEventListener('mouseup', this._onMouseUp);
    window.addEventListener('blur', this._onBlur);
    document.addEventListener('pointerlockchange', this._onLockChange);
    this.domElement.addEventListener('mousedown', this._onMouseDown);
    window.addEventListener('mousemove', this._onMouseMove);
    this.domElement.addEventListener('contextmenu', (e) => e.preventDefault());
    this.domElement.style.cursor = 'grab';
  }

  setPointerLockMode(enabled) {
    this.pointerLockMode = !!enabled;
    this.isDragging = false;
    if (this.pointerLockMode) {
      this.domElement.style.cursor = 'crosshair';
      if (this.enabled && !this.dialogueFrozen) {
        this.domElement.requestPointerLock?.();
      }
    } else {
      if (document.pointerLockElement === this.domElement) {
        document.exitPointerLock?.();
      }
      this.domElement.style.cursor = 'grab';
    }
    if (this.onPointerLockChange) {
      this.onPointerLockChange(
        this.pointerLockMode,
        document.pointerLockElement === this.domElement
      );
    }
  }

  togglePointerLockMode() {
    this.setPointerLockMode(!this.pointerLockMode);
    return this.pointerLockMode;
  }

  setDialogueFrozen(frozen) {
    this.dialogueFrozen = !!frozen;
    this.isDragging = false;
    if (frozen) {
      this.velX = 0;
      this.velZ = 0;
      if (document.pointerLockElement === this.domElement) {
        document.exitPointerLock?.();
      }
    }
  }

  teleport(x, z, yaw = null, pitch = -0.02) {
    const safe = this.collisionWorld.resolvePlayerMovement(
      x,
      z,
      x,
      z,
      getWalkableHeight(x, z)
    );
    this.x = safe.x;
    this.z = safe.z;
    this.groundY = getWalkableHeight(this.x, this.z);
    this.velX = 0;
    this.velZ = 0;
    if (yaw !== null && yaw !== undefined) {
      this.yaw = yaw;
      this._targetYaw = yaw;
    }
    if (pitch !== null && pitch !== undefined) {
      this.pitch = clamp(pitch, -PITCH_LIMIT, PITCH_LIMIT);
      this._targetPitch = this.pitch;
    }
    this.syncCamera();
  }

  syncCamera() {
    this.camera.position.set(this.x, this.groundY + EYE_HEIGHT, this.z);
    this.camera.rotation.y = this.yaw;
    this.camera.rotation.x = this.pitch;
    this.camera.rotation.z = 0; // 严格锁定横滚角为 0，永不歪斜晃动
  }

  /**
   * 获取当前水平前向向量
   */
  getForwardVector(out = new THREE.Vector3()) {
    return out.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)).normalize();
  }

  update(rawDt) {
    const dt = Math.min(rawDt, 0.05);
    if (!this.enabled || this.dialogueFrozen) {
      this.syncCamera();
      return;
    }

    // 左右方向键平滑转向 (保留 E 键专用于人物交谈，绝不触发意外镜头转动)
    let turnInput = 0;
    if (this.keys.has('ArrowLeft')) turnInput += 1;
    if (this.keys.has('ArrowRight')) turnInput -= 1;
    if (turnInput !== 0) {
      this._targetYaw += turnInput * KEY_TURN_SPEED * dt;
      this.yaw = this._targetYaw;
    } else if (document.pointerLockElement === this.domElement) {
      // 锁鼠模式下高响应平滑阻尼 (tau ≈ 0.025s)，彻底消除高频微抖且无拖尾感
      const alpha = 1 - Math.exp(-42 * dt);
      this.yaw += (this._targetYaw - this.yaw) * alpha;
      this.pitch += (this._targetPitch - this.pitch) * alpha;
    }

    // WASD + 上下方向键移动
    let forward = 0;
    let strafe = 0;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) forward += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) forward -= 1;
    if (this.keys.has('KeyA')) strafe -= 1;
    if (this.keys.has('KeyD')) strafe += 1;

    const len = Math.hypot(forward, strafe);
    const sprinting = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
    const speed = sprinting ? RUN_SPEED : WALK_SPEED;

    let targetVX = 0;
    let targetVZ = 0;
    if (len > 0) {
      const nf = forward / len;
      const ns = strafe / len;
      const fx = -Math.sin(this.yaw);
      const fz = -Math.cos(this.yaw);
      const rx = Math.cos(this.yaw);
      const rz = -Math.sin(this.yaw);
      targetVX = (fx * nf + rx * ns) * speed;
      targetVZ = (fz * nf + rz * ns) * speed;
    }

    const accelAlpha = 1 - Math.exp(-16 * dt);
    this.velX += (targetVX - this.velX) * accelAlpha;
    this.velZ += (targetVZ - this.velZ) * accelAlpha;

    if (Math.abs(this.velX) < 0.005) this.velX = 0;
    if (Math.abs(this.velZ) < 0.005) this.velZ = 0;

    if (this.velX !== 0 || this.velZ !== 0) {
      const nextX = this.x + this.velX * dt;
      const nextZ = this.z + this.velZ * dt;
      const resolved = this.collisionWorld.resolvePlayerMovement(
        this.x,
        this.z,
        nextX,
        nextZ,
        this.groundY
      );
      const moved = Math.hypot(resolved.x - this.x, resolved.z - this.z);
      this.x = resolved.x;
      this.z = resolved.z;

      this.stepDistance += moved;
      if (this.stepDistance >= 1.55) {
        this.stepDistance = 0;
        if (this.onStep) {
          this.onStep(getGroundMaterial(this.x, this.z));
        }
      }
    }

    // 平滑垂直高度跟随 (严格无 Head-Bob，仅随地形与桥面平滑升降)
    const targetGroundY = getWalkableHeight(this.x, this.z);
    const yAlpha = 1 - Math.exp(-18 * dt);
    this.groundY += (targetGroundY - this.groundY) * yAlpha;
    if (Math.abs(targetGroundY - this.groundY) < 0.001) {
      this.groundY = targetGroundY;
    }

    this.syncCamera();
  }

  /**
   * 供测试与自检使用的确定性单步移动方法
   */
  simulateWalk(dx, dz, steps = 20) {
    const stepX = dx / steps;
    const stepZ = dz / steps;
    for (let i = 0; i < steps; i++) {
      const res = this.collisionWorld.resolvePlayerMovement(
        this.x,
        this.z,
        this.x + stepX,
        this.z + stepZ,
        this.groundY
      );
      this.x = res.x;
      this.z = res.z;
      this.groundY = getWalkableHeight(this.x, this.z);
    }
    this.syncCamera();
    return { x: this.x, y: this.groundY, z: this.z };
  }
}
