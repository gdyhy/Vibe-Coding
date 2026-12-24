import * as T from 'three';
import {createHUD} from './ui/hud.js';
import {PART1_ZONES} from './story/part1Dialogues.js';
import {createTerrain} from './world/terrain.js';
import {createSky,updateInkAmount,setTimeOfDay,setDebugLighting} from './world/inkShader.js';
import {createPart1Scene} from './world/part1Scene.js';
import {createController} from './player/firstPersonController.js';
import {createNPCSystem} from './npc/npcSystem.js';

let playing=false, ready, world, player, npcs, nearest, speaker, line, zone;
const hud=createHUD({
  onEnter:enter,onInkChange:setInk,onTimeChange(time){
    setTimeOfDay(time);renderer.shadowMap.needsUpdate=true;
  },
  onDebugChange({fogDensity,sunElevation,fov,moveSpeed}){
    setDebugLighting({fogDensity,sunElevation});
    if(fov && camera.fov!==fov){camera.fov=fov;camera.updateProjectionMatrix();}
    player?.setMoveSpeed(moveSpeed);
  },
  onChapterSelect(i){
    if(i===0)return enter();
    if(i>0)return hud.showToast('此卷尚未开放');
    closeDialogue();playing=false;cancelAnimationFrame(frameId);player.release();hud.cover(true);
  },
  onDialogueChoice:advance,onDialogueClose:closeDialogue
});
const scene=new T.Scene(),camera=new T.PerspectiveCamera(64,1,.035,320);
scene.add(camera);
const renderer=new T.WebGLRenderer({canvas:document.querySelector('#world'),antialias:true});
renderer.shadowMap.enabled=true;
renderer.shadowMap.autoUpdate=false;
function resize(){
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
  renderer.setSize(innerWidth,innerHeight);
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
  player?.frameDialogue();
}
resize();window.addEventListener('resize',resize);
createSky(scene);
let water;
async function init(){
  water=createTerrain(scene);
  world=await createPart1Scene(scene,renderer);
  player=await createController(camera,renderer.domElement,world);
  [npcs]=await Promise.all([createNPCSystem(world),world.ready]);
  teleport(179,0);
  renderer.shadowMap.needsUpdate=true;
}
async function enter(){
  if(playing)return;
  hud.setLoading('正在铺展画卷…');
  hud.previewScroll(0.02);
  try{
    await (ready??=init());
  }catch(e){
    console.error(e);hud.setLoading('画卷加载失败，请刷新重试');return;
  }
  if(playing)return;
  playing=true;hud.setLoading('');hud.cover(false);
  renderer.render(scene,camera);
  await hud.playScrollUnroll(1350);
  hud.showToast('WASD / 方向键 行走　Shift 疾行　拖动环顾　E 交谈',3500);
  last=performance.now();frame(last);
  if(!started){
    started=true;
    setTimeout(()=>world.background().catch(e=>{console.error(e);hud.showToast('部分远景未能载入')}),450);
  }
}
function teleport(x,z=0,yaw=Math.PI/2){
  if(!player)return;
  if(speaker)closeDialogue();
  player.teleport(x,z,yaw);
  nearest=npcs.update(0,camera.position,null);
}
function setInk(amount){
  const n=T.MathUtils.clamp(amount>1?amount/100:amount,0,1);
  updateInkAmount(n);hud.setInk(n);
}
function speak(){
  const turn=speaker.data.lines[line];
  npcs.act(speaker,turn.npcGesture);player.gesture(turn.playerGesture);
  hud.openDialogue(speaker.data.name,turn);
}
function interactNearest(){
  if(!playing||speaker||!nearest||player.returning)return false;
  speaker=nearest;line=0;
  player.dialogue(speaker);
  hud.showToast('',0);hud.showInteractPrompt(null);speak();
  return true;
}
function advance(){
  if(++line===speaker.data.lines.length)closeDialogue();
  else speak();
}
function closeDialogue(){
  if(!speaker)return;
  if(speaker.gesture!=='farewell'){
    npcs.act(speaker,'farewell');player.gesture('farewell');
  }
  player.dialogue(null);
  speaker=null;hud.closeDialogue();
}
window.addEventListener('keydown',e=>{
  if(e.repeat||!playing||e.defaultPrevented)return;
  if(e.code==='Escape')closeDialogue();
  if(e.code==='KeyE')speaker?advance():interactNearest();
  if(e.code==='F2'){e.preventDefault();hud.toggleDebug();}
});
let last,frameId,started=false,previousPrompt;
function frame(now){
  if(!playing)return;
  const dt=Math.min((now-last)/1000,.15);
  last=now;
  player.update(dt,!speaker);
  const p=player.position;
  nearest=npcs.update(dt,p,speaker);
  const prompt=speaker||player.returning?null:nearest?.data.name;
  if(prompt!==previousPrompt)hud.showInteractPrompt(previousPrompt=prompt);
  const current=PART1_ZONES.find(s=>p.x>=s.min)||PART1_ZONES.at(-1);
  if(zone!==current)hud.setZone(zone=current);
  hud.updateMinimap(p,player.yaw);
  world.update(camera.position,dt);water(now/1000);
  renderer.render(scene,camera);
  frameId=requestAnimationFrame(frame);
}
window.__QM_DEBUG__={enter,teleport,interactNearest,setInk,previewScroll:progress => hud.previewScroll(progress),toggleDebug:open=>hud.toggleDebug(open)};
