import * as THREE from 'three';
import { EDITOR_CATALOG } from './levels.js';

export class WorldEditor {
  constructor({ scene, camera, canvas, onRebuild, onThemeChange, onRideFromHere, onExit }) {
    this.scene = scene;
    this.camera = camera;
    this.canvas = canvas;
    this.onRebuild = onRebuild;
    this.onThemeChange = onThemeChange;
    this.onRideFromHere = onRideFromHere;
    this.onExit = onExit;

    this.active = false;
    this.worldId = 'sewer';
    this.platforms = [];
    this.selectedId = null;
    this.snap = true;
    this.showGrid = true;
    this.undoStack = [];
    this.redoStack = [];
    this.keys = new Set();
    this.yaw = 0;
    this.pitch = -0.35;
    this.draggingObj = false;
    this.looking = false;

    this.grid = new THREE.GridHelper(120, 120, 0xffe066, 0x4b5568);
    this.grid.visible = false;
    this.scene.add(this.grid);

    this.boxHelper = new THREE.Box3Helper(new THREE.Box3(), 0xffe066);
    this.boxHelper.visible = false;
    this.scene.add(this.boxHelper);

    this.raycaster = new THREE.Raycaster();
    this.dragPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    this.dragOffset = new THREE.Vector3();
    this._bindEvents();
  }

  _bindEvents() {
    this.canvas.addEventListener('contextmenu', e => {
      if (this.active) e.preventDefault();
    });
    this.canvas.addEventListener('pointerdown', e => {
      if (!this.active) return;
      if (e.button === 2) {
        this.looking = true;
        this.canvas.setPointerCapture(e.pointerId);
        return;
      }
      if (e.button === 0) {
        this._pickOrStartDrag(e);
      }
    });
    this.canvas.addEventListener('pointermove', e => {
      if (!this.active) return;
      if (this.looking) {
        this.yaw -= e.movementX * 0.004;
        this.pitch = THREE.MathUtils.clamp(this.pitch - e.movementY * 0.004, -1.4, 1.4);
        return;
      }
      if (this.draggingObj && this.selectedId) {
        const p = this.platforms.find(x => x.id === this.selectedId);
        if (!p) return;
        const ndc = this._ndc(e);
        this.raycaster.setFromCamera(ndc, this.camera);
        const hit = new THREE.Vector3();
        if (this.raycaster.ray.intersectPlane(this.dragPlane, hit)) {
          let nx = hit.x + this.dragOffset.x;
          let nz = hit.z + this.dragOffset.z;
          if (this.snap) {
            nx = Math.round(nx * 2) / 2;
            nz = Math.round(nz * 2) / 2;
          }
          p.pos[0] = nx;
          p.pos[2] = nz;
          this.onRebuild(this.platforms);
          this._updateHelper();
        }
      }
    });
    this.canvas.addEventListener('pointerup', e => {
      if (!this.active) return;
      if (e.button === 2) this.looking = false;
      if (this.draggingObj) {
        this.draggingObj = false;
        this._saveLocal();
      }
    });
    this.canvas.addEventListener('wheel', e => {
      if (!this.active) return;
      const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(this.camera.quaternion);
      this.camera.position.addScaledVector(forward, -e.deltaY * 0.015);
    });
  }

  _ndc(e) {
    const rect = this.canvas.getBoundingClientRect();
    return new THREE.Vector2(
      ((e.clientX - rect.left) / rect.width) * 2 - 1,
      -((e.clientY - rect.top) / rect.height) * 2 + 1
    );
  }

  _pickOrStartDrag(e) {
    const ndc = this._ndc(e);
    this.raycaster.setFromCamera(ndc, this.camera);
    const hits = this.raycaster.intersectObjects(this.surfaces || [], false);
    if (hits.length) {
      const pid = hits[0].object.userData.platformId;
      if (pid) {
        this.selectedId = pid;
        const p = this.platforms.find(x => x.id === pid);
        if (p) {
          this._pushUndo();
          this.dragPlane.set(new THREE.Vector3(0, 1, 0), -p.pos[1]);
          const hit = new THREE.Vector3();
          this.raycaster.ray.intersectPlane(this.dragPlane, hit);
          this.dragOffset.set(p.pos[0] - hit.x, 0, p.pos[2] - hit.z);
          this.draggingObj = true;
        }
        this._updateHelper();
        return;
      }
    }
    this.selectedId = null;
    this._updateHelper();
  }

  _pushUndo() {
    this.undoStack.push(JSON.stringify(this.platforms));
    if (this.undoStack.length > 30) this.undoStack.shift();
    this.redoStack.length = 0;
  }

  undo() {
    if (!this.undoStack.length) return;
    this.redoStack.push(JSON.stringify(this.platforms));
    this.platforms = JSON.parse(this.undoStack.pop());
    this.onRebuild(this.platforms);
    this._updateHelper();
    this._saveLocal();
  }

  redo() {
    if (!this.redoStack.length) return;
    this.undoStack.push(JSON.stringify(this.platforms));
    this.platforms = JSON.parse(this.redoStack.pop());
    this.onRebuild(this.platforms);
    this._updateHelper();
    this._saveLocal();
  }

  setWorld(worldId, platforms, surfaces, platformMeshes) {
    this.worldId = worldId;
    this.platforms = platforms;
    this.surfaces = surfaces;
    this.platformMeshes = platformMeshes;
    this._updateHelper();
  }

  enter(platforms, surfaces, platformMeshes) {
    this.active = true;
    this.platforms = platforms;
    this.surfaces = surfaces;
    this.platformMeshes = platformMeshes;
    this.grid.visible = this.showGrid;
    const euler = new THREE.Euler().setFromQuaternion(this.camera.quaternion, 'YXZ');
    this.yaw = euler.y;
    this.pitch = euler.x;
    this._updateHelper();
  }

  exit() {
    this.active = false;
    this.looking = false;
    this.draggingObj = false;
    this.keys.clear();
    this.grid.visible = false;
    this.boxHelper.visible = false;
  }

  spawnProp(key) {
    const tpl = EDITOR_CATALOG.find(c => c.key === key);
    if (!tpl) return;
    this._pushUndo();
    const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(this.camera.quaternion);
    const pos = this.camera.position.clone().addScaledVector(forward, 7);
    if (this.snap) {
      pos.x = Math.round(pos.x * 2) / 2;
      pos.y = Math.round(pos.y * 2) / 2;
      pos.z = Math.round(pos.z * 2) / 2;
    }
    const id = `${key}_${Date.now().toString(36)}`;
    const item = {
      id,
      stage: 1,
      type: tpl.type,
      pos: [pos.x, pos.y, pos.z],
      size: [...tpl.size],
      material: tpl.material
    };
    if (tpl.slopeX !== undefined) item.slopeX = tpl.slopeX;
    if (tpl.boostY !== undefined) item.boostY = tpl.boostY;
    if (tpl.sludge) item.sludge = true;
    if (tpl.leaf) item.leaf = true;
    if (tpl.goal) item.goal = true;
    this.platforms.push(item);
    this.selectedId = id;
    this.onRebuild(this.platforms);
    this._updateHelper();
    this._saveLocal();
  }

  handleKeyDown(e) {
    if (!this.active) return false;
    if (e.code === 'KeyB') {
      this.onExit();
      return true;
    }
    if (e.code === 'KeyN') {
      const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(this.camera.quaternion);
      const target = this.camera.position.clone().addScaledVector(forward, 5);
      this.onRideFromHere([target.x, Math.max(0, target.y), target.z]);
      return true;
    }
    if (e.ctrlKey && e.code === 'KeyZ') { this.undo(); return true; }
    if (e.ctrlKey && e.code === 'KeyY') { this.redo(); return true; }
    if (e.code === 'KeyG') { this.showGrid = !this.showGrid; this.grid.visible = this.showGrid; return true; }
    if (e.code === 'KeyH') { this.snap = !this.snap; return true; }

    this.keys.add(e.code);
    const p = this.selectedId ? this.platforms.find(x => x.id === this.selectedId) : null;
    if (!p) return false;

    if (e.code === 'Delete' || e.code === 'Backspace') {
      this._pushUndo();
      this.platforms = this.platforms.filter(x => x.id !== p.id);
      this.selectedId = null;
      this.onRebuild(this.platforms);
      this._updateHelper();
      this._saveLocal();
      return true;
    }
    if (e.code === 'KeyC') {
      this._pushUndo();
      const copy = JSON.parse(JSON.stringify(p));
      copy.id = `${p.id}_copy_${Date.now().toString(36)}`;
      copy.pos[0] += 1.5;
      this.platforms.push(copy);
      this.selectedId = copy.id;
      this.onRebuild(this.platforms);
      this._updateHelper();
      this._saveLocal();
      return true;
    }
    if (e.code === 'PageUp' || e.code === 'PageDown') {
      this._pushUndo();
      p.pos[1] += e.code === 'PageUp' ? 0.5 : -0.5;
      this.onRebuild(this.platforms);
      this._updateHelper();
      this._saveLocal();
      return true;
    }
    if (e.code === 'KeyR') {
      this._pushUndo();
      const [w, h, d] = p.size;
      p.size = [d, h, w];
      this.onRebuild(this.platforms);
      this._updateHelper();
      this._saveLocal();
      return true;
    }
    if (e.code === 'KeyT' && p.type === 'ramp') {
      this._pushUndo();
      p.slopeX = THREE.MathUtils.clamp((p.slopeX ?? 0.36) + 0.06, 0.15, 0.7);
      this.onRebuild(this.platforms);
      this._updateHelper();
      this._saveLocal();
      return true;
    }
    if (e.code === 'Equal' || e.code === 'Minus') {
      this._pushUndo();
      const s = e.code === 'Equal' ? 1.15 : 0.87;
      p.size = p.size.map(v => Math.max(0.2, +(v * s).toFixed(2)));
      this.onRebuild(this.platforms);
      this._updateHelper();
      this._saveLocal();
      return true;
    }
    return false;
  }

  handleKeyUp(e) {
    this.keys.delete(e.code);
  }

  update(dt) {
    if (!this.active) return;
    this.camera.quaternion.setFromEuler(new THREE.Euler(this.pitch, this.yaw, 0, 'YXZ'));
    const speed = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') ? 22 : 10) * dt;
    const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(this.camera.quaternion);
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(this.camera.quaternion);
    if (this.keys.has('KeyW')) this.camera.position.addScaledVector(forward, speed);
    if (this.keys.has('KeyS')) this.camera.position.addScaledVector(forward, -speed);
    if (this.keys.has('KeyD')) this.camera.position.addScaledVector(right, speed);
    if (this.keys.has('KeyA')) this.camera.position.addScaledVector(right, -speed);
    if (this.keys.has('KeyE')) this.camera.position.y += speed;
    if (this.keys.has('KeyQ')) this.camera.position.y -= speed;
  }

  _updateHelper() {
    if (!this.active || !this.selectedId || !this.platformMeshes?.has(this.selectedId)) {
      this.boxHelper.visible = false;
      return;
    }
    const obj = this.platformMeshes.get(this.selectedId);
    this.boxHelper.box.setFromObject(obj);
    this.boxHelper.visible = true;
  }

  _saveLocal() {
    try {
      localStorage.setItem(`rolly_world_${this.worldId}`, JSON.stringify(this.platforms));
    } catch {}
  }

  loadLocal(worldId) {
    try {
      const raw = localStorage.getItem(`rolly_world_${worldId}`);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  clearLocal(worldId) {
    try {
      localStorage.removeItem(`rolly_world_${worldId}`);
    } catch {}
  }
}
