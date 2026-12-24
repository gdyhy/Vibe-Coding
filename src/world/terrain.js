import * as THREE from 'three';
import { applyInkWash } from './inkShader.js';

const { sin, cos, abs } = Math;
const smooth = THREE.MathUtils.smoothstep;
const level = -.26;
const channel = z => 115 + 1.55 * sin(.185*z) * smooth(abs(z),2,10);
const bank = (x,z) => abs(x-channel(z)) - .28*sin(.83*z)*smooth(abs(z),2,6);
const roadCenter = x => (.34*sin(x*.29)+.21*cos(x*.53))*smooth(abs(x-115),4,9);
const roadWidth = x => 2.07+.14*sin(x*.86);

export function heightAt(x,z) {
  const hump = (.22*sin(x*.54+z*.26)+.13*cos(z*.83)+.22*sin(x*.13-z*.47)) * smooth(abs(z),3,15);
  const edge = smooth(x,80,86) * (1 - smooth(x,184,190)) * (1 - smooth(abs(z),24,33));
  return (-.84 + (.84+hump)*smooth(bank(x,z),2.13,3.58)) * edge;
}

function surface() {
  const canvas=document.createElement('canvas');
  const w=canvas.width=2048, h=canvas.height=1280, ctx=canvas.getContext('2d');
  let seed=915;
  const random=()=>(seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296;
  // Combine differently scaled pigment clouds before painting the tracks.
  const tile=document.createElement('canvas');
  const tc=tile.getContext('2d');
  ctx.fillStyle='#808080';
  ctx.fillRect(0,0,w,h);
  for (const n of [22,64,190,620,1024]) {
    tile.width=n;
    tile.height=Math.round(n*.625);
    const field=tc.createImageData(tile.width,tile.height);
    for(let i=0; i<field.data.length; i+=4) {
      field.data[i]=field.data[i+1]=field.data[i+2]=random()*255;
      field.data[i+3]=255;
    }
    tc.putImageData(field,0,0);
    ctx.globalAlpha=n<100 ? .43 : .18;
    ctx.drawImage(tile,0,0,w,h);
  }
  ctx.globalAlpha=1;
  const pixels=ctx.getImageData(0,0,w,h), data=pixels.data;
  const tracks=Array.from({length:w},(_,i)=>{
    const x=80+i*110/w;
    return [x,roadCenter(x),roadWidth(x)];
  });
  for(let j=0; j<h; j++) {
    const z=j*70/h-35, offset=channel(z);
    for(let i=0;i<w;i++) {
      const [x,mid,width]=tracks[i], idx=(j*w+i)*4;
      const cloud=data[idx]-128, grain=(random()-.5)*21;
      const d=abs(z-mid);
      const path=1-smooth(d+.012*cloud+.009*grain,width-.52,width+.55);
      const damp=1-smooth(abs(x-offset)+.008*cloud,2.84,4.18);
      const earth=Math.max(path,damp);
      const wheel=(1-smooth(abs(d-.82+cloud*.002),.05,.21))*path;
      const light=grain+cloud*.61-wheel*19-damp*40;
      data[idx]=129+earth*72+light;
      data[idx+1]=145+earth*29+light*.87;
      data[idx+2]=83+earth*43+light*.84;
    }
  }
  ctx.putImageData(pixels,0,0);
  for (let i=0;i<46000;i++) {
    const x=random()*w,y=random()*h;
    if(abs(y-h/2)<38) continue;
    ctx.strokeStyle=i%3===0?'#f0d77268':'#2c45284b';
    ctx.beginPath();
    ctx.moveTo(x,y);
    ctx.lineTo(x+random()*3-1,y-1-random()*4);
    ctx.stroke();
  }
  for (let i=0;i<5100;i++) {
    const x=random()*w, y=h/2+53*(random()*2-1);
    const s=.24+random()**4*1.48;
    ctx.fillStyle=i%2?'#64462d6c':'#8d795465';
    ctx.beginPath();
    ctx.ellipse(x,y,s*1.32,s*.85,random(),0,Math.PI*2);
    ctx.fill();
    ctx.fillStyle='#f8e3b2a6';
    ctx.fillRect(x-s*.75,y-s*.6,s*1.16,s*.66);
  }
  const map=new THREE.CanvasTexture(canvas);
  map.colorSpace=THREE.SRGBColorSpace;
  map.anisotropy=8;
  tile.width=tile.height=512;
  const relief=tc.createImageData(512,512);
  for (let i=0;i<relief.data.length;i+=4) {
    const v=random();
    relief.data[i]=120+v*56;
    relief.data[i+1]=170+v*85;
    relief.data[i+3]=255;
  }
  tc.putImageData(relief,0,0);
  const bump=new THREE.CanvasTexture(tile);
  bump.wrapS=bump.wrapT=THREE.RepeatWrapping;
  bump.repeat.set(26,17);
  bump.anisotropy=4;
  return {map,bump};
}

// A thin broken verge bridges the painted field and the larger GLB tufts.
// All blades share one draw call, with no transparent cards or overdraw.
function verge() {
  let seed=2411;
  const rand=()=>(seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296;
  const pos=[], rgb=[];
  const tip=new THREE.Color(), root=new THREE.Color();
  for (let i=0;i<6600;i++) {
    const x=80+rand()*110, side=rand()>.5 ? 1 : -1;
    const z=roadCenter(x)+side*(roadWidth(x)-.19+rand()**2*5.5);
    if (bank(x,z)<3.4 || sin(x*2.31)+cos(z*3.29)+rand() < -.55) continue;
    const h=(.058+rand()*.14)*smooth(abs(z-roadCenter(x)),1.55,2.58);
    const angle=rand()*Math.PI;
    tip.setHex(rand()<.68 ? 0xaab85c : 0xc2bc72).multiplyScalar(.76+rand()*.35);
    root.setHex(0x777e47).multiplyScalar(.84+rand()*.32);
    for(let j=0;j<5;j++) {
      const px=x+rand()*.14, pz=z+rand()*.14, py=heightAt(px,pz)-.01;
      const dx=.018*cos(angle+j), dz=.018*sin(angle+j);
      pos.push(px-dx,py,pz-dz,px+dx,py,pz+dz,px+dz*6,py+h*(.6+rand()*.54),pz-dx*6);
      rgb.push(root.r,root.g,root.b,root.r,root.g,root.b,tip.r,tip.g,tip.b);
    }
  }
  const mesh=new THREE.BufferGeometry();
  mesh.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  mesh.setAttribute('color',new THREE.Float32BufferAttribute(rgb,3));
  return new THREE.Mesh(mesh,applyInkWash(new THREE.MeshBasicMaterial({
    side:THREE.DoubleSide,vertexColors:true
  })));
}

function stream(scene) {
  const mirror = new THREE.WebGLRenderTarget(384,256);
  const reflected = new THREE.PerspectiveCamera();
  const uniforms = {
    time:{ value:0 }, reflection:{value:mirror.texture},
    pv:{value:new THREE.Matrix4()}, strength:{value:0}, haze:{value:scene.fog?.color ?? new THREE.Color(0xc8ddda)}
  };
  const water = new THREE.Mesh(new THREE.PlaneGeometry(13,70).rotateX(-Math.PI/2),new THREE.ShaderMaterial({
    uniforms,
    vertexShader:`
      varying vec3 pos;
      varying vec4 projected;
      uniform mat4 pv;
      void main(){
        pos=(modelMatrix*vec4(position,1.)).xyz;
        projected=pv*vec4(pos,1.);
        gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
      }`,
    fragmentShader:`
      varying vec4 projected;
      varying vec3 pos;
      uniform float time, strength;
      uniform vec3 haze;
      uniform sampler2D reflection;
      void main(){
        vec3 eye=cameraPosition-pos;
        float x=pos.x, z=pos.z;
        if(abs(x-115.-1.55*sin(.185*z)*smoothstep(2.,10.,abs(z)))>3.85)discard;
        float a=sin(12.*z+2.7*x-time*2.2+sin(11.*x+time));
        float b=sin(23.*z-4.*x-time*2.7+sin(z*3.2+time));
        float c=cos(7.*z+5.*x+time);
        vec2 uv=.5+.5*projected.xy/max(.001,projected.w) + vec2(c+b,a+b)*.007;
        vec3 sheen=mix(haze,texture2D(reflection,uv).rgb,strength);
        float fresnel=pow(1.-abs(normalize(eye).y),3.);
        vec3 river=mix(vec3(.084,.218,.183),sheen,.32+.56*fresnel);
        float glint=sin(16.*x+8.*z+time)*sin(7.*x-12.*z+time);
        river+=.016*(a+b+c)+smoothstep(2.48,3.25,a+b+c+.46*glint)*.42;
        gl_FragColor=vec4(mix(river,haze,smoothstep(8.,43.,length(eye))),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  }));
  water.position.set(115,level,0);
  scene.add(water);
  const forward = new THREE.Vector3(), up = new THREE.Vector3();
  const plane = new THREE.Plane(), clip = new THREE.Vector4(), q = new THREE.Vector4();
  let last=-1;
  water.onBeforeRender=(renderer,world,camera)=>{
    if(!camera.isPerspectiveCamera || camera===reflected) return;
    const dist=abs(camera.position.x-115);
    uniforms.strength.value=1-smooth(dist,9,15);
    if(dist>15 || uniforms.time.value-last<1/20) return;
    last=uniforms.time.value;
    reflected.position.copy(camera.position);
    reflected.position.y=2*level-camera.position.y;
    camera.getWorldDirection(forward);
    forward.y*=-1;
    up.set(0,1,0).applyQuaternion(camera.quaternion);
    reflected.up.set(up.x,-up.y,up.z);
    reflected.lookAt(forward.add(reflected.position));
    reflected.updateMatrixWorld();
    const proj=reflected.projectionMatrix.copy(camera.projectionMatrix);
    // Oblique near plane clips the river bed out of the mirror pass.
    plane.normal.set(0,1,0);
    plane.constant=-level;
    plane.applyMatrix4(reflected.matrixWorldInverse);
    clip.set(...plane.normal,plane.constant);
    q.set(Math.sign(clip.x),Math.sign(clip.y),1,1).applyMatrix4(camera.projectionMatrixInverse);
    clip.multiplyScalar(2/clip.dot(q));
    proj.elements[2]=clip.x;
    proj.elements[6]=clip.y;
    proj.elements[10]=clip.z+1;
    proj.elements[14]=clip.w;
    reflected.projectionMatrixInverse.copy(proj).invert();
    uniforms.pv.value.multiplyMatrices(proj,reflected.matrixWorldInverse);
    const target=renderer.getRenderTarget(), shadows=renderer.shadowMap.autoUpdate, visible=camera.visible;
    water.visible=camera.visible=renderer.shadowMap.autoUpdate=false;
    try {
      renderer.setRenderTarget(mirror);
      renderer.render(world,reflected);
    } finally {
      renderer.setRenderTarget(target);
      renderer.shadowMap.autoUpdate=shadows;
      water.visible=true;
      camera.visible=visible;
    }
  };
  return t=>{ uniforms.time.value=t; };
}

export function createTerrain(scene) {
  const geometry=new THREE.PlaneGeometry(110,70,440,140).rotateX(-Math.PI/2).translate(135,0,0);
  const vertices=geometry.attributes.position;
  for(let i=0; i<vertices.count; i++) vertices.setY(i,heightAt(vertices.getX(i),vertices.getZ(i)));
  geometry.computeVertexNormals();
  const {map,bump}=surface();
  const ground=new THREE.Mesh(geometry,applyInkWash(new THREE.MeshStandardMaterial({
    map, bumpMap:bump, bumpScale:.019, roughnessMap:bump, roughness:.97
  })));
  ground.receiveShadow=true;
  scene.add(ground,verge());
  // Carry the meadow into the haze beyond the playable survey rectangle.
  const fringe=new THREE.Mesh(new THREE.PlaneGeometry(420,340).rotateX(-Math.PI/2),
    applyInkWash(new THREE.MeshLambertMaterial({color:0x8e9e6a})));
  fringe.position.set(135,-.14,0);
  scene.add(fringe);
  return stream(scene);
}
