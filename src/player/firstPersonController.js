import * as THREE from 'three';
import { createExpressionController } from '../npc/expressions.js';

const { clamp, lerp, smoothstep } = THREE.MathUtils;

export async function createController(camera,canvas,world) {
  const {ground:heightAt,blocked}=world;
  const playerAvatar=new THREE.Group();
  playerAvatar.name='playerAvatar';
  playerAvatar.rotation.order='YXZ';
  playerAvatar.visible=false;
const avatar = await world.spawn('Player_ModernMale', 0, 0, 1.76);
if (!playerAvatar.parent) avatar.parent.add(playerAvatar);
playerAvatar.add(avatar);
avatar.position.set(0, 0, 0);
avatar.visible = true;
const expr = createExpressionController(avatar);
const animRoot = avatar.animations?.length ? avatar : (avatar.children[0] || avatar);
let playerMixer = null, playerActions = {}, currentPlayerAction = null;
if (animRoot.animations?.length) {
  playerMixer = new THREE.AnimationMixer(animRoot);
  for (const clip of animRoot.animations) {
    const key = clip.name.toLowerCase();
    playerActions[key] = playerMixer.clipAction(clip);
  }
  const idleAct = playerActions.idle || Object.values(playerActions)[0];
  if (idleAct) {
    idleAct.play();
    currentPlayerAction = idleAct;
  }
}
function playPlayerAnim(name) {
  if (!playerMixer) return;
  const next = playerActions[name] || playerActions.idle;
  if (!next || next === currentPlayerAction) return;
  currentPlayerAction?.fadeOut(0.28);
  next.reset().fadeIn(0.28).play();
  currentPlayerAction = next;
}

  // Keep walking coordinates independent of the cinematic camera.
  const home=new THREE.Vector3(), homeRotation=new THREE.Quaternion();
  const start=new THREE.Vector3(), startRotation=new THREE.Quaternion();
  const target=new THREE.Camera(), focus=new THREE.Vector3();
  let npc, transition=1, returning=false;
  function transitionTo(position,rotation){
    start.copy(camera.position);
    startRotation.copy(camera.quaternion);
    target.position.copy(position);
    target.quaternion.copy(rotation);
    transition=0;
  }
  function dialogue(actor){
    if(!npc && !returning){
      home.copy(camera.position);
      homeRotation.copy(camera.quaternion);
    }
    release();
    npc=actor;
    returning=!npc;
    if(returning){
      transitionTo(home,homeRotation);
      return;
    }
    frameDialogue();
  }
  function frameDialogue(){
    if(!npc)return;
    const {x,y,z}=npc.root.position;
    const angle=Math.atan2(home.x-x,home.z-z);
    const dx=Math.sin(angle), dz=Math.cos(angle);
    const a=playerAvatar.position;
    a.set(x+1.6*dx,0,z+1.6*dz);
    a.y=heightAt(a.x,a.z);
    playerAvatar.rotation.y=angle+Math.PI;
    const back=1.12+Math.max(0,1/camera.aspect-1)*.85;
    const side=blocked(a.x+back*dx+dz,a.z+back*dz-dx)?-1:1;
    target.position.set(a.x+back*dx+side*dz,a.y+1.67,a.z+back*dz-side*dx);
    focus.set(x+1.06*dx,y+1.23,z+1.06*dz);
    target.lookAt(focus);
    transitionTo(target.position,target.quaternion);
  }
  function updateView(dt){
    transition=Math.min(1,transition+dt/.68);
    const t=smoothstep(transition,0,1);
    camera.position.lerpVectors(start,target.position,t);
    camera.quaternion.slerpQuaternions(startRotation,target.quaternion,t);
    playerAvatar.visible=npc ? playerAvatar.visible || t>.42 : playerAvatar.visible && t<.45;
    if(returning && transition===1){
      returning=false;
      return;
    }

    elapsed+=dt;
    const dip=smoothstep(elapsed,.36,1.04)*(1-smoothstep(elapsed,1.2,1.85));
    playerMixer?.update(dt);
    playPlayerAnim(action === 'reply' ? 'talk' : (action === 'farewell' ? 'bow' : 'idle'));
    expr.update(dt, {
      talking: !!npc && action === 'reply',
      mood: action === 'farewell' ? 'farewell' : (npc ? 'smile' : 'calm'),
    });
  }
  const keys = new Set(), speed = new THREE.Vector2();
  let active = false, drag = null, yaw = Math.PI/2, pitch = -.075, moveSpeed = 3.45;
  let action = 'idle', elapsed = 3;
  const movement = /^(Key[WASD]|Arrow(Left|Right|Up|Down)|Shift(Left|Right))$/;
  window.addEventListener('keydown',e => {
    if (!active || !movement.test(e.code) || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target.matches?.('input,select,textarea') && e.code.startsWith('Arrow')) return;
    e.preventDefault();
    keys.add(e.code);
  });
  window.addEventListener('keyup',e => keys.delete(e.code));
  function release() {
    keys.clear();
    speed.set(0,0);
    drag = null;
    if (document.pointerLockElement === canvas) document.exitPointerLock();
  }
  window.addEventListener('blur',release);
  canvas.style.touchAction = 'none';
  canvas.addEventListener('pointerdown',e => {
    if (!active || e.button !== 0 || document.pointerLockElement || drag) return;
    canvas.setPointerCapture(e.pointerId);
    drag = {id:e.pointerId,x:e.clientX,y:e.clientY,moved:0};
  });
  function look(dx,dy) {
    yaw -= dx*.00245;
    pitch = clamp(pitch-dy*.00245,-1.42,1.42);
  }
  document.addEventListener('mousemove',e => {
    if (active && document.pointerLockElement === canvas) look(e.movementX,e.movementY);
  });
  canvas.addEventListener('pointermove',e => {
    if (!active || drag?.id !== e.pointerId || document.pointerLockElement) return;
    const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
    drag.moved += Math.abs(dx)+Math.abs(dy);
    drag.x = e.clientX;
    drag.y = e.clientY;
    look(dx,dy);
  });
  canvas.addEventListener('pointerup',e => {
    if (drag?.id !== e.pointerId) return;
    const click = drag.moved < 4 && e.pointerType === 'mouse';
    drag = null;
    if (active && click) canvas.requestPointerLock?.()?.catch?.(() => {});
  });
  canvas.addEventListener('lostpointercapture',() => { drag = null; });
  function teleport(x,z,angle = Math.PI/2,tilt = -.075) {
    npc=null;
    returning=playerAvatar.visible=false;
    speed.set(0,0);
yaw = angle;
pitch = tilt;
camera.position.set(x, heightAt(x, z) + 1.61, z);
camera.rotation.set(pitch, yaw, 0, 'YXZ');
  }
  function gesture(name) {
    if (!['bow','reply','farewell'].includes(name)) return;
    action = name;
    elapsed = 0;
  }
  function update(dt,enabled) {
    if (active && !enabled) release();
    active = enabled && !npc && !returning;
    if(npc || returning)return updateView(dt);
    if (!active) return;
    dt = Math.min(dt,.1);
    const down = (a,b) => Number(keys.has(a)||keys.has(b));
    const f = down('KeyW','ArrowUp') - down('KeyS','ArrowDown');
    const r = down('KeyD','ArrowRight') - down('KeyA','ArrowLeft');
    const v = (down('ShiftLeft','ShiftRight') ? moveSpeed * 1.85 : moveSpeed) / Math.max(1,Math.hypot(f,r));
    const sin = Math.sin(yaw), cos = Math.cos(yaw), k = 1-Math.exp(-16*dt);
    speed.x = lerp(speed.x,(r*cos-f*sin)*v,k);
    speed.y = lerp(speed.y,(-r*sin-f*cos)*v,k);
    const p = camera.position;
    const steps = Math.max(1,Math.ceil(speed.length()*dt/.09));
    for (let i=0;i<steps;i++) {
      const x = p.x + speed.x*dt/steps, z = p.z + speed.y*dt/steps;
      if (!blocked(x,p.z)) p.x = x;
      if (!blocked(p.x,z)) p.z = z;
    }
    p.y = heightAt(p.x,p.z) + 1.61;
    camera.rotation.set(pitch,yaw,0,'YXZ');
  }
  return {update,teleport,gesture,release,dialogue,frameDialogue,
    setMoveSpeed(v){moveSpeed=clamp(Number(v)||3.45,1.5,8.0)},
    get position(){return npc || returning ? home : camera.position},
    get yaw(){return yaw},
    get returning(){return returning}
  };
}
