import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import {heightAt} from './terrain.js';
import {applyInkWash} from './inkShader.js';

const boxOf=o=>new T.Box3().setFromObject(o,true);
const sizeOf=o=>boxOf(o).getSize(new T.Vector3());
function skinnedBoxOf(root){
  const box=new T.Box3().makeEmpty(), v=new T.Vector3();
  root.traverse(c=>{
    if(!c.isSkinnedMesh)return;
    if(c.skeleton)c.skeleton.update();
    const pos=c.geometry.attributes.position;
    for(let i=0;i<pos.count;i++){
      v.fromBufferAttribute(pos,i);
      if(typeof c.getVertexPosition==='function')c.getVertexPosition(i,v);
      else if(typeof c.boneTransform==='function')c.boneTransform(i,v);
      c.localToWorld(v);
      box.expandByPoint(v);
    }
  });
  return box.isEmpty()?boxOf(root):box;
}
export async function createPart1Scene(scene,renderer){
  const manifest=await (await fetch('./models/manifest.json')).json();
  const cache=new Map(), solids=[], scenery=[], animalMixers=[];
  const loader=new GLTFLoader();
  // Poly Haven collections contain multiple independent specimens.
  loader.register(parser=>({name:'Specimen',beforeRoot(){
    const j=parser.json, root=j.nodes[j.scenes[j.scene||0].nodes[0]];
    if(root.children && /grass_medium_01|fern_02/.test(j.nodes[root.children[0]].name)){
      root.children=root.children.slice(0,1);
    }
  }}));
  // The pine collection is 561 MB. Keep the binary as a browser-backed blob
  // and materialize only the selected tree's attributes and embedded images.
  async function pine(url){
    const file=await (await fetch(url)).blob();
    const length=new DataView(await file.slice(0,20).arrayBuffer()).getUint32(12,true);
    const json=JSON.parse(await file.slice(20,20+length).text());
    const start=28+length;
    json.nodes[json.scenes[0].nodes[0]].children=[json.nodes.findIndex(n=>n.name==='fir_tree_01_c_LOD0')];
    return new GLTFLoader().register(()=>({
      name:'PineViews',
      loadBufferView(index){
        const view=json.bufferViews[index], offset=start+(view.byteOffset||0);
        return file.slice(offset,offset+view.byteLength).arrayBuffer();
      }
    })).parseAsync(json,'');
  }
  const ASSET_VER='20261224_v9';
  async function load(key){
    if(!manifest[key]) throw Error(key);
    const url='./models/'+manifest[key].file+'?v='+ASSET_VER;
    const {scene:model,animations}=await (key==='Tree_Pine_01'?pine(url):loader.loadAsync(url));
    model.animations=animations;
    model.traverse(m=>{
      if(!m.isMesh)return;
      m.receiveShadow=true;
      m.castShadow=!key.startsWith('Foliage');
      const mat=m.material;
      if(/^(Tree_|Foliage_)/.test(key) &&
          (mat.alphaMap || mat.alphaTest>0 || mat.transparent || /leaves|twig|fern|grass/i.test(mat.name))){
        Object.assign(mat,{transparent:false,depthWrite:true,alphaTest:.35,alphaToCoverage:true,side:T.DoubleSide});
      }
      applyInkWash(mat);
    });
    return model;
  }
  async function spawn(key,x,z,height,angle=0,y=heightAt(x,z)){
    const isUniqueRig = key !== 'NPC_HanfuHead' && (key.startsWith('NPC_') || key.startsWith('Player_Modern'));
    if(!cache.has(key) || key.startsWith('Animal_'))cache.set(key,load(key));
    const source=await cache.get(key);
    let hasSkinned=false;
    source.traverse(o=>{if(o.isSkinnedMesh)hasSkinned=true;});
    const model=(hasSkinned && !isUniqueRig)?SkeletonUtils.clone(source):(isUniqueRig?source:source.clone());
    model.animations=source.animations;
    const root=new T.Group();
    root.name=key;
    root.add(model);
    let animBox=null;
    if(key.startsWith('Animal_') && model.animations?.length){
      const mixer=new T.AnimationMixer(model);
      const idleClip=model.animations.find(c=>/idle|ilde|stand/i.test(c.name)) || model.animations[0];
      const act=mixer.clipAction(idleClip);
      if(!/idle|ilde|stand/i.test(idleClip.name)) act.timeScale=0.25;
      act.play();
      mixer.update(0);
      model.updateWorldMatrix(true,true);
      animBox=skinnedBoxOf(model);
      act.time=Math.random()*idleClip.duration;
      animalMixers.push(mixer);
    }
    const box=animBox || boxOf(model),center=box.getCenter(new T.Vector3());
    model.position.sub(new T.Vector3(center.x,box.min.y,center.z));
    let sc=height?height/Math.max(.1,box.max.y-box.min.y):1;
    if(key.startsWith('Animal_') && height){
      const maxLen=height*1.65;
      sc=Math.min(sc, maxLen/Math.max(.1,box.max.x-box.min.x,box.max.z-box.min.z));
    }
    root.scale.setScalar(sc);
    root.position.set(x,y,z);
    root.rotation.y=angle;
    scene.add(root);
    return root;
  }
  function obstacle(x,z,w,d=w){solids.push([x,z,w+.35,d+.35])}
  function ground(x,z){
    const dx=Math.abs(x-115);
    return dx<4.25&&Math.abs(z)<1.05?.97*(1-(dx/4.25)**2):heightAt(x,z);
  }
  function blocked(x,z){
    if(x<85||x>184||Math.abs(z)>25)return true;
    if(Math.abs(x-115)<4.25&&Math.abs(z)>.76&&Math.abs(z)<1.32)return true;
    if(heightAt(x,z)<-.21&&Math.abs(z)>.76&&Math.abs(x-115)<6)return true;
    if(Math.abs(x-115)>4.25&&heightAt(x,z)<-.21&&Math.abs(x-115)<6)return true;
    return solids.some(([a,b,w,d])=>Math.abs(a-x)<w&&Math.abs(b-z)<d);
  }
  async function place(...args){
    const obj=await spawn(...args), [key,x,z]=args, s=sizeOf(obj);
    scenery.push(obj);
    if(key==='Arch_WoodenFootbridge')return;
    if(key==='Arch_VillageGate'){
      for(const sign of [-1,1])obstacle(x,sign*2.25,.45,.45);
    }else if(key==='Prop_StallUmbrella')obstacle(x,z,.15);
    else obstacle(x,z,s.x*.5,s.z*.5);
  }
  // Use a transparent render of the actual specimen beyond the near field.
  function distantTree(root){
    const art=new T.Scene(), specimen=root.clone();
    specimen.position.set(0,0,0);
    art.add(specimen,new T.HemisphereLight(0xffffee,0x92865d,2.3));
    const sun=new T.DirectionalLight(0xfff5dc,1.9);
    sun.position.set(8,14,6);art.add(sun);
    const s=sizeOf(specimen), w=Math.max(s.x,s.y,s.z)*1.08;
    const lens=new T.OrthographicCamera(-w/2,w/2,w/2,-w/2,.1,100);
    lens.position.set(0,s.y/2,42);
    const target=new T.WebGLRenderTarget(1024,1024);
    renderer.setRenderTarget(target);renderer.setClearAlpha(0);renderer.render(art,lens);
    renderer.setRenderTarget(null);renderer.setClearAlpha(1);
    const sprite=new T.Sprite(new T.SpriteMaterial({map:target.texture,alphaTest:.35,alphaToCoverage:true,side:T.DoubleSide,transparent:false}));
    sprite.scale.set(w,w,1);sprite.position.y=s.y/2;
    return sprite;
  }
  async function grove(key,points,h){
    const base=await spawn(key,0,0,h);
    const sprite=distantTree(base);
    base.removeFromParent();
    for(const [x,z,k=1] of points){
      const tree=new T.LOD(),near=base.clone();
      near.position.set(0,0,0);near.rotation.y=x*2;
      tree.addLevel(near,0);tree.addLevel(sprite.clone(),38,.1);
      tree.position.set(x,heightAt(x,z)-(key.includes('Broadleaf')?.95:.24),z);
      tree.scale.setScalar(k);scene.add(tree);
      obstacle(x,z,.34*k);
    }
    renderer.shadowMap.needsUpdate=true;
  }
  async function scatter(key,height){
    const plant=await spawn(key,0,0,height);
    plant.removeFromParent();
    let seed=key.length*2345;
    const rand=()=> (seed=seed*16807%2147483647)/2147483647;
    for(let i=0;i<310;i++){
      const x=81+rand()*108,z=(i%2?1:-1)*(2.35+rand()**2*12);
      if(heightAt(x,z)<-.13)continue;
      const p=plant.clone();p.position.set(x,heightAt(x,z)-.04,z);
      p.rotation.y=rand()*6.28;p.scale.multiplyScalar(.5+rand());
      scene.add(p);scenery.push(p);
    }
  }
  const layout=[
    ['Arch_WoodenFootbridge',115,0,0,0,-.38],
    ['Arch_VillageGate',103,0,5.4,Math.PI/2,0],
    ['Arch_SongCottage',77,-1,5.4,Math.PI/2,-.22],
    ['Arch_SongCottage',141,-7,4.7],['Arch_SongCottage',132,8,4.4,Math.PI],
    ['Arch_SongCottage',151,13,4.1,2.7],['Arch_SongCottage',89,9,4.5,Math.PI],
    ['Arch_VillageShop',94,-8,6],['Arch_VillageShop',84,-9,5.6,.2],
    ['Prop_StoneWell',137,4,2.2],['Prop_Table',95,-3.4,.8],
    ['Prop_StallUmbrella',92,3.8,3.3],['Prop_WineJar',96.6,-3.4,.73],
    ['Prop_WineJar',97.5,-3.6,.6],['Prop_GrainSack',91,3.2,.66],
    ['Animal_Donkey_01',122.4,2.3,1.05,-1.55],['Animal_Donkey_01',125.0,2.5,1.00,-1.65],
    ['Animal_Ox_01',147.8,3.8,.95,-2.1],['Animal_Dog_01',135.8,2.8,.48,.6],
    ['Animal_Cat_01',96.6,-2.2,.28,2.2],['Animal_Goose_01',171.2,3.1,.46,-2.2],
    ['Animal_Goose_01',169.8,3.6,.42,-1.5],
    ...[[179,4],[174,-3],[164,3],[119,3],[111,-3],[120,-4],[110,5],[159,-6]].map(([x,z],i)=>['Rock_Boulder_01',x,z,.65+i%3*.34,i])
  ];
  const ready=Promise.all([...layout.map(a=>place(...a)),scatter('Foliage_Grass_01',.34),scatter('Foliage_Fern_01',.57),
    grove('Tree_Broadleaf_01',[[174,5],[162,-6],[157,9],[148,-9],[133,-6],[108,7],[99,-12],[88,5],[181,-10],[153,-19],[129,17],[120,-19],[109,17]],9)]);
  async function background(){
    await grove('Tree_Broadleaf_02',[[171,-7],[165,6],[153,-5],[143,6],[128,-10],[123,7],[109,-6],[98,8],[87,-14],[181,9]],8);
    await grove('Tree_Pine_01',[[162,14],[155,-13],[150,-14],[126,-14],[107,12],[89,16]],12);
  }
  function update(p,dt=0){
    for(const obj of scenery)obj.visible=obj.position.distanceToSquared(p)<(obj.name.startsWith('Foliage')?22:63)**2;
    for(const m of animalMixers)m.update(dt);
  }
  return {spawn,ready,blocked,ground,obstacle,background,update,get animalMixerCount(){return animalMixers.length}};
}
