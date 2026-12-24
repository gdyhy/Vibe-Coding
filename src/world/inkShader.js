import * as THREE from 'three';

const ink = { value: 0.36 };
const treated = new WeakSet();
const periods = {
  morning: { air: 0xe6e6d7, zenith: 0x9abdc0, sun: 0xffe3b3, strength: 2.05, fill: 1.96, density: .028, elevation: .29 },
  noon:    { air: 0xe8eddf, zenith: 0x75b9cf, sun: 0xfff3dc, strength: 2.48, fill: 1.88, density: .015, elevation: .88 },
  dusk:    { air: 0xecd0b0, zenith: 0x758999, sun: 0xffa366, strength: 1.95, fill: 1.46, density: .024, elevation: .16 }
};
let sky, period = 'morning';

export function updateInkAmount(amount) {
  ink.value = THREE.MathUtils.clamp(Number(amount), 0, 1);
}

// One live uniform across all GLTF materials. Leave the alpha discard and
// the original normal / skinning pipeline untouched.
export function applyInkWash(material, inkAmount) {
  if (inkAmount !== undefined) updateInkAmount(inkAmount);
  if (treated.has(material)) return material;
  treated.add(material);
  const previous = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => key + ':qming-wash';
  material.onBeforeCompile = function (shader, renderer) {
    previous.call(this, shader, renderer);
    shader.uniforms.qmInk = ink;
    shader.fragmentShader = 'uniform float qmInk;\n' + shader.fragmentShader.replace(
      '#include <opaque_fragment>', `
      float lumin = dot(outgoingLight,vec3(.2126,.7152,.0722));
      float value = pow(max(lumin,.001),.86);
      float paper = fract(52.982 * fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))))-.5;
      vec3 wash = mix(vec3(.042,.068,.062),vec3(.95,.90,.78),value);
      wash += .015 * paper + .012 * sin(value*34.);
      outgoingLight = mix(outgoingLight, wash, qmInk*.78);
      #include <opaque_fragment>`);
  };
  material.needsUpdate = true;
  return material;
}

export function setTimeOfDay(name) {
  if (!Object.hasOwn(periods, name)) return;
  period = name;
  if (!sky) return;
  const p = periods[name], { scene, sun, fill, uniforms } = sky;
  scene.fog.color.setHex(p.air);
  scene.fog.density = p.density;
  uniforms.air.value.copy(scene.fog.color);
  uniforms.zenith.value.setHex(p.zenith);
  uniforms.glow.value.setHex(p.sun);
  uniforms.direction.value.set(-.93, p.elevation, -.37).normalize();
  sun.position.copy(uniforms.direction.value).multiplyScalar(90).add(sun.target.position);
  sun.color.setHex(p.sun);
  sun.intensity = p.strength;
  fill.color.setHex(p.air);
  fill.intensity = p.fill;
  sun.shadow.needsUpdate = true;
}

export function setDebugLighting({ fogDensity, sunElevation } = {}) {
  if (!sky) return;
  const { scene, sun, uniforms } = sky;
  if (typeof fogDensity === 'number') scene.fog.density = fogDensity;
  if (typeof sunElevation === 'number') {
    uniforms.direction.value.set(-.93, sunElevation, -.37).normalize();
    sun.position.copy(uniforms.direction.value).multiplyScalar(90).add(sun.target.position);
    sun.shadow.needsUpdate = true;
  }
}

function mountains() {
  const canvas = document.createElement('canvas');
  const w = canvas.width = 4096, h = canvas.height = 768;
  const ctx = canvas.getContext('2d');
  let seed = 4602;
  const rand = () => (seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296;
  const horizon = 570;
  for (let layer = 0; layer < 4; layer++) {
    const line = new Float32Array(w);
    const base = [443, 477, 515, 553][layer];
    const width = [94, 76, 46, 22][layer];
    for (let k = 0; k < 10; ++k) {
      const phase = rand()*Math.PI*2;
      const freq = Math.round((6 + rand()*6) * 1.72**k);
      const a = width * .63**k * .51;
      for (let x=0; x<w; ++x) line[x] += a*Math.sin(phase+freq*x*Math.PI*2/w);
    }
    const crest = x => base + line[(x+w)%w];
    const wash = ctx.createLinearGradient(0,base-width*.75,0,580);
    wash.addColorStop(0, ['#70919599','#477875a8','#497573bb','#566f58d6'][layer]);
    wash.addColorStop(.68, ['#c7c7ada0','#a1b1a2d0','#9c9f7bc0','#849174eb'][layer]);
    wash.addColorStop(1, '#b8c0a3');
    ctx.beginPath();
    ctx.moveTo(0,h);
    for (let x=0; x<=w; x++) ctx.lineTo(x,crest(x));
    ctx.lineTo(w,h);
    ctx.closePath();
    ctx.fillStyle = wash;
    ctx.fill();
    ctx.strokeStyle = '#29474350';
    ctx.lineWidth = .85;
    ctx.stroke();
    ctx.save();
    ctx.clip();
    // Dry brush strokes descend from the crest in short overlapping strata.
    for (let j=0; j<4200; j++) {
      const x = Math.floor(rand()*w), y = crest(x)+rand()**2*width*.65;
      const len = rand()*width*.65;
      ctx.strokeStyle = crest(x+5)<crest(x) ? '#3a5e581a' : '#f3dfaa24';
      ctx.lineWidth = .45+rand()*2;
      ctx.beginPath();
      ctx.moveTo(x,y);
      ctx.quadraticCurveTo(x-4,y+len*.54,x-len*.35,y+len);
      ctx.stroke();
    }
    ctx.restore();
    if (layer >= 2) {
      ctx.fillStyle = layer===2 ? '#48676165' : '#455c4fb5';
      for (let x=0; x<w; x+=1+Math.floor(rand()*3)) {
        const y=crest(x), size=(.15+rand())*(5+4*Math.sin(x*.042+layer));
        ctx.beginPath();
        ctx.moveTo(x-2,y+2);
        ctx.lineTo(x,y-size);
        ctx.lineTo(x+2,y+2);
        ctx.fill();
      }
    }
  }
  const mist=ctx.createLinearGradient(0,horizon-24,0,horizon+42);
  mist.addColorStop(0,'#c9cdc100');
  mist.addColorStop(1,'#c9cdc1');
  ctx.fillStyle=mist;
  ctx.fillRect(0,horizon-24,w,h);
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = THREE.RepeatWrapping;
  map.colorSpace = THREE.SRGBColorSpace;
  return map;
}

export function createSky(scene) {
  const sun = new THREE.DirectionalLight();
  sun.target.position.set(135,0,0);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048,2048);
  Object.assign(sun.shadow.camera,{left:-39,right:39,bottom:-62,top:62,near:1,far:180});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias = .028;
  sun.shadow.bias = -.00015;
  const fill = new THREE.HemisphereLight(0xfff6de,0xb0a282);
  scene.fog = new THREE.FogExp2();
  const uniforms = {
    panorama: { value: mountains() }, air: { value:new THREE.Color() },
    zenith: { value:new THREE.Color() }, glow: { value:new THREE.Color() },
    direction: { value:new THREE.Vector3() }, ink
  };
  const material = new THREE.ShaderMaterial({
    uniforms, side:THREE.BackSide, depthWrite:false,
    vertexShader: `
      varying vec3 ray;
      void main(){
        ray = position;
        gl_Position = (projectionMatrix * vec4(mat3(viewMatrix)*position,1.)).xyww;
      }`,
    fragmentShader: `
      varying vec3 ray;
      uniform sampler2D panorama;
      uniform vec3 air, zenith, glow, direction;
      uniform float ink;
      void main(){
        vec3 d = normalize(ray);
        float alt = asin(clamp(d.y,-1.,1.));
        vec2 coord = vec2(atan(d.z,d.x)/6.2831853, (198.+alt*651.9)/768.);
        // atan jumps by a full turn along its cut. Use the shorter periodic
        // derivatives there, so mip selection does not leave a vertical seam.
        vec2 dx = dFdx(coord), dy = dFdy(coord);
        dx.x -= round(dx.x);
        dy.x -= round(dy.x);
        vec4 ridges = textureGrad(panorama,coord,dx,dy);
        vec3 col = mix(air,zenith,smoothstep(.03,1.14,alt));
        float dist = length(d-direction);
        col += glow*(.36*exp(-dist*6.)+.8*(1.-smoothstep(.032,.034,dist)));
        col = mix(col,ridges.rgb*mix(air,glow,.16)*1.28,ridges.a*.78);
        col = mix(air,col,smoothstep(-.049,.023,alt));
        col = mix(col,vec3(1.04,1.,.88)*dot(col,vec3(.23,.68,.09)),ink*.66);
        gl_FragColor=vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(12,48,32),material);
  dome.frustumCulled=false;
  dome.renderOrder=-100;
  scene.add(dome,sun,sun.target,fill);
  sky = {scene, sun, fill, uniforms};
  setTimeOfDay(period);
  return sky;
}
