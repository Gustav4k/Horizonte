// Camadas de material feitas no TextureCraft (tools/texturas.sh): RG relevo, B rugosidade, A tom; 0,5 = neutro.
import * as THREE from 'three';
import { local } from './geo.js';
export const TC = { metal: 0, manchas: 1, grao: 2, couro: 3, trama: 4, asfalto: 5, concreto: 6, areia: 7, cascalho: 8, pedra: 9, argila: 10 };
const arr = (d, s, n) => { const t = new THREE.DataArrayTexture(d, s, s, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; };
export const uTc = { value: arr(new Uint8Array([128, 128, 128, 128]), 1, 1) };
export async function loadTex() {
  const S = 512, b = await createImageBitmap(await (await local('data/texturas.webp')).blob()), n = b.height / S, g = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true }); g.drawImage(b, 0, 0); b.close();
  const s = g.getImageData(0, 0, 2 * S, S * n).data, d = new Uint8Array(S * S * n * 4); for (let y = 0, q = 0; y < S * n; y++) for (let x = 0; x < S; x++, q += 4) { const p = (y * 2 * S + x) * 4; d[q] = s[p]; d[q + 1] = s[p + 1]; d[q + 2] = s[p + 2]; d[q + 3] = s[p + S * 4]; }
  uTc.value.dispose(); uTc.value = arr(d, S, n);
}
// projeção pelo eixo dominante; devolve a camada e deixa em tcT/tcB as tangentes usadas
export const TC_GLSL = /* glsl */`
precision highp sampler2DArray; uniform sampler2DArray uTc; vec3 tcT, tcB;
vec4 tcBox(vec3 p, vec3 n, float l){ vec3 a=abs(n), dx=dFdx(p), dy=dFdy(p); vec2 q,x,y;
  if(a.x>a.y&&a.x>a.z){ q=p.zy; x=dx.zy; y=dy.zy; tcT=vec3(0.,0.,1.); tcB=vec3(0.,1.,0.); } else if(a.y>a.z){ q=p.zx; x=dx.zx; y=dy.zx; tcT=vec3(0.,0.,1.); tcB=vec3(1.,0.,0.); } else { q=p.xy; x=dx.xy; y=dy.xy; tcT=vec3(1.,0.,0.); tcB=vec3(0.,1.,0.); }
  return textureGrad(uTc,vec3(q,l),x,y); }`;
