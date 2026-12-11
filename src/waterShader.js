/**
 * 《清明上河图》宋代古绢淡彩 GLSL 汴河水面着色器
 * 融合真实流水波纹、Fresnel 绢空倒影、细腻墨韵水波纹线与微光
 */
import * as THREE from 'three';

export function createBianheWaterMaterial() {
  const uniforms = {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.55, 0.72, 0.38).normalize() },
    uSunColor: { value: new THREE.Color(0xfaecc6) },
    uSkyColor: { value: new THREE.Color(0xded2b4) },
    uDeepColor: { value: new THREE.Color(0x526152) },
    uShallowColor: { value: new THREE.Color(0x7c866b) },
    uFogColor: { value: new THREE.Color(0xdccda9) },
    uFogDensity: { value: 0.0028 },
  };

  const vertexShader = /* glsl */ `
    varying vec3 vWorldPos;
    uniform float uTime;

    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      float wave = sin(wp.x * 0.45 + uTime * 1.35) * 0.024
                 + cos(wp.z * 0.65 - uTime * 1.05) * 0.018;
      wp.y += wave;
      vWorldPos = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `;

  const fragmentShader = /* glsl */ `
    varying vec3 vWorldPos;

    uniform float uTime;
    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform vec3 uSkyColor;
    uniform vec3 uDeepColor;
    uniform vec3 uShallowColor;
    uniform vec3 uFogColor;
    uniform float uFogDensity;

    float waveHeight(vec2 p) {
      float h = 0.0;
      h += sin(p.x * 1.2 + uTime * 1.4 + cos(p.y * 0.8 + uTime * 0.7)) * 0.35;
      h += cos(p.y * 1.7 - uTime * 1.15 + sin(p.x * 0.9 - uTime * 0.6)) * 0.25;
      h += sin((p.x + p.y) * 3.1 + uTime * 2.0) * 0.14;
      return h;
    }

    void main() {
      vec2 p = vWorldPos.xz * 0.55;
      float eps = 0.08;
      float h0 = waveHeight(p);
      float hx = waveHeight(p + vec2(eps, 0.0));
      float hz = waveHeight(p + vec2(0.0, eps));
      vec3 normal = normalize(vec3((h0 - hx) * 0.38, 1.0, (h0 - hz) * 0.38));

      vec3 viewDir = normalize(cameraPosition - vWorldPos);
      float fresnel = pow(1.0 - clamp(dot(viewDir, normal), 0.0, 1.0), 3.4);
      fresnel = clamp(0.16 + fresnel * 0.72, 0.0, 0.88);

      // 宋画淡墨水纹轻线
      float rippleLine = smoothstep(0.55, 0.68, abs(sin(p.x * 2.8 + p.y * 1.4 + h0 * 1.2)));
      vec3 baseWater = mix(uDeepColor, uShallowColor, clamp(h0 * 0.35 + 0.5, 0.0, 1.0));
      baseWater = mix(baseWater, baseWater * 0.82, rippleLine * 0.28);

      vec3 col = mix(baseWater, uSkyColor, fresnel * 0.68);

      vec3 halfVec = normalize(uSunDir + viewDir);
      float spec = pow(max(dot(normal, halfVec), 0.0), 84.0);
      col += uSunColor * spec * 0.85;

      float dist = length(cameraPosition - vWorldPos);
      float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
      col = mix(col, uFogColor, clamp(fogFactor, 0.0, 1.0));

      gl_FragColor = vec4(col, 0.90);
    }
  `;

  return new THREE.ShaderMaterial({
    uniforms,
    vertexShader,
    fragmentShader,
    transparent: true,
    depthWrite: false,
  });
}
