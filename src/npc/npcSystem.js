import {PART1_NPCS} from '../story/part1Dialogues.js';
import * as T from 'three';
import { createExpressionController } from './expressions.js';

export async function createNPCSystem(world){
  const actors=await Promise.all(PART1_NPCS.map(async (data,index)=>{
    const {model,x,z}=data;
    const root=await world.spawn(model,x,z,model.includes('Elder')?1.73:1.68,Math.PI/2);
    root.rotation.order='YXZ';
    world.obstacle(x,z,.28);
    return {data,root,homeYaw:root.rotation.y,baseY:root.position.y,phase:index*2.4,gesture:'idle',age:0};
  }));
  // The Hanfu export is a garment. Fit a separate Song Lady head at its collar.
  for (const id of ['hanfu_lady', 'tavern_keeper']) {
    const costume = actors.find(a => a.data.id === id)?.root;
    if (!costume) continue;
    const head = await world.spawn('NPC_HanfuHead', 0, 0, .335);
    head.position.set(0, 1.586, 0);
    costume.add(head);
    costume.scale.multiplyScalar(.88);
  }
for (const a of actors) {
  a.base = a.root.scale.y;
  const model = a.root.children[0];
  if (model.animations.length) {
    a.mixer = new T.AnimationMixer(model);
    a.mixer.timeScale = 1.0;
    a.actions = model.animations.map(clip => {
      const action = a.mixer.clipAction(clip);
      if (!clip.duration) {
        action.setLoop(T.LoopOnce, 1);
        action.clampWhenFinished = true;
      }
      return action;
    });
    play(a, 'idle');
    if (a.current && a.current.getClip().duration) {
      a.current.time = Math.random() * a.current.getClip().duration;
    }
  }
  a.expr = createExpressionController(a.root);
}
  function play(a,gesture){
    if(!a.mixer)return;
    const action=a.actions.find(item=>item.getClip().name.toLowerCase().includes(gesture)) || a.actions[0];
    if(action===a.current)return;
    a.current?.fadeOut(.25);
    a.current=action.reset();
    if(action.getClip().duration)action.fadeIn(.25);
    action.play();
  }
  let time=0;
  function update(dt,p,speaker){
    time+=dt;
    let nearest=null,range=3.7;
    for(const a of actors){
      const {root,gesture}=a;
      const dx=p.x-a.data.x,dz=p.z-a.data.z,d=Math.hypot(dx,dz);
      root.visible=d<40;
      if(!root.visible)continue;
      if(d<range){range=d;nearest=a}
a.age += dt;
if (a.mixer) {
  a.mixer.update(dt);
  if (a.age > 2.2) play(a, 'idle');
}

// Update expressions every frame
a.expr?.update(dt, {
  talking: a === speaker,
  mood: a === speaker ? (a.gesture === 'farewell' ? 'farewell' : 'greet') : 'calm',
});

      // Face player smoothly during dialogue; skeletal AnimationMixer drives Idle/Talk/Bow.
      const talking = a === speaker;
      const targetYaw = talking ? Math.atan2(dx, dz) : a.homeYaw;
      const delta = targetYaw - root.rotation.y;
      root.rotation.y += Math.atan2(Math.sin(delta), Math.cos(delta)) * (1 - Math.exp(-dt * (talking ? 8 : 3)));
    }
    return nearest;
  }
  return {update,act(a,gesture){a.gesture=gesture;a.age=0;play(a,gesture)}};
}
