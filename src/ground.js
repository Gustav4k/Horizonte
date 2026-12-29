// Chão de perto: texturas geradas (grama, mata, cidade, solo) e grama 3D que reage ao vento e ao sopro do avião.
import * as THREE from 'three';
import { R, RAD, hash, distance, mercX, mercY, clamp } from './geo.js';
import { patch, U } from './atmosphere.js';
import { TC_GLSL, uTc } from './tex.js';

export const G = { uGround: { value: null }, uWind: { value: new THREE.Vector3() }, uWash: { value: new THREE.Vector4(0, 0, 0, 0) }, uWashDir: { value: new THREE.Vector3() } };
const S = 512;
export function groundTextures() { // canal RGB = fator sobre a cor do satélite (128 = neutro); camadas 0 grama 1 mata 2 cidade 3 solo
  const all = new Uint8Array(S * S * 4 * 4);
  const layer = (k, draw) => { const g = new OffscreenCanvas(S, S).getContext('2d', { willReadFrequently: true }); draw(g); all.set(g.getImageData(0, 0, S, S).data, k * S * S * 4); };
  const wrap = (g, x, y, r, f) => { for (const a of [0, -S, S]) for (const b of [0, -S, S]) if (x + a > -r && x + a < S + r && y + b > -r && y + b < S + r) { g.save(); g.translate(x + a, y + b); f(); g.restore(); } };
  layer(0, g => { g.fillStyle = 'rgb(112,118,100)'; g.fillRect(0, 0, S, S); for (let i = 0; i < 260; i++) { const r = 12 + hash(i, 4) * 40, d = hash(i, 5) > .5; wrap(g, hash(i, 1) * S, hash(i, 2) * S, r, () => { const q = g.createRadialGradient(0, 0, 0, 0, 0, r); q.addColorStop(0, d ? 'rgba(150,146,104,.30)' : 'rgba(70,92,60,.34)'); q.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = q; g.fillRect(-r, -r, 2 * r, 2 * r); }); }
    for (let i = 0; i < 15000; i++) { const v = hash(i, 7); g.strokeStyle = `rgba(${70 + v * 130},${90 + v * 125},${50 + v * 80},.5)`; const x = hash(i, 8) * S, y = hash(i, 9) * S, a = hash(i, 10) * 6.28; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 6, y + Math.sin(a) * 6); g.stroke(); } });
  layer(1, g => { g.fillStyle = 'rgb(48,54,44)'; g.fillRect(0, 0, S, S); const L = []; for (let i = 0; i < 720; i++) L.push([hash(i, 1) * S, hash(i, 2) * S, 9 + hash(i, 3) * 15, hash(i, 4)]); L.sort((a, b) => a[2] - b[2]);
    for (const [x, y, r, v] of L) wrap(g, x, y, r * 1.5, () => { g.fillStyle = 'rgba(14,18,12,.5)'; g.beginPath(); g.arc(r * .28, r * .28, r, 0, 7); g.fill(); const q = g.createRadialGradient(-r * .35, -r * .35, r * .1, 0, 0, r); const b = 105 + v * 75; q.addColorStop(0, `rgb(${b * 1.12},${b * 1.25},${b * .85})`); q.addColorStop(.6, `rgb(${b * .75},${b * .86},${b * .62})`); q.addColorStop(1, 'rgb(44,52,38)'); g.fillStyle = q; g.beginPath(); for (let k = 0; k < 12; k++) { const a = k / 12 * 6.28, m = r * (.82 + hash(k, v * 99) * .3); g[k ? 'lineTo' : 'moveTo'](Math.cos(a) * m, Math.sin(a) * m); } g.fill(); }); });
  layer(2, g => { // 4 x 4 lotes, rua a cada 2 lotes
    g.fillStyle = 'rgb(104,112,92)'; g.fillRect(0, 0, S, S); for (let i = 0; i < 5000; i++) { const v = 80 + hash(i) * 70; g.fillStyle = `rgba(${v},${v * 1.05},${v * .85},.5)`; g.fillRect(hash(i, 1) * S, hash(i, 2) * S, 3, 3); }
    const st = 17; for (let i = 0; i <= 2; i++) { const p = i * S / 2; g.fillStyle = 'rgb(168,166,160)'; g.fillRect(p - st - 6, 0, 2 * st + 12, S); g.fillRect(0, p - st - 6, S, 2 * st + 12); } for (let i = 0; i <= 2; i++) { const p = i * S / 2; g.fillStyle = 'rgb(82,83,86)'; g.fillRect(p - st, 0, 2 * st, S); g.fillRect(0, p - st, S, 2 * st); }
    g.strokeStyle = 'rgba(225,222,205,.75)'; g.lineWidth = 1.6; g.setLineDash([11, 11]); for (let i = 0; i <= 2; i++) { const p = i * S / 2; g.beginPath(); g.moveTo(p, 0); g.lineTo(p, S); g.moveTo(0, p); g.lineTo(S, p); g.stroke(); } g.setLineDash([]);
    const L = S / 4; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) { const x = i * L + (k & 1 ? L * .54 : L * .12) + (i % 2 ? -6 : 8), y = j * L + (k & 2 ? L * .55 : L * .12) + (j % 2 ? -6 : 8), w = L * (.26 + hash(i, j, k) * .07), h = L * (.25 + hash(j, i, k) * .08), t = hash(i * 4 + j, k, 3), b = 110 + t * 60; g.fillStyle = 'rgba(20,20,22,.5)'; g.fillRect(x + 5, y + 5, w, h); const C = t < .6 ? [b * 1.35, b * .86, b * .68] : [b * 1.2, b * 1.2, b * 1.22]; g.fillStyle = `rgb(${C})`; g.fillRect(x, y, w, h); g.fillStyle = 'rgba(0,0,0,.2)'; g.fillRect(x, y + h / 2, w, h / 2); g.strokeStyle = 'rgba(255,255,255,.25)'; g.lineWidth = 1; g.strokeRect(x, y, w, h); }
    for (let i = 0; i < 110; i++) { const x = hash(i, 21) * S, y = hash(i, 22) * S; if ([0, S / 2, S].some(p => Math.abs(x - p) < st + 4 || Math.abs(y - p) < st + 4)) continue; g.fillStyle = `rgb(${52 + hash(i, 3) * 25},${80 + hash(i, 4) * 35},46)`; g.beginPath(); g.arc(x, y, 5 + hash(i, 5) * 6, 0, 7); g.fill(); }
    for (let i = 0; i < 26; i++) { const p = [0, S / 2][i % 2], q = hash(i, 31) * S, c = ['#c9ccd0', '#7d2a26', '#2b3340', '#e6e4dc'][i % 4]; g.fillStyle = c; i % 4 < 2 ? g.fillRect(p + (i % 3 ? 6 : -12), q, 6, 14) : g.fillRect(q, p + (i % 3 ? 6 : -12), 14, 6); } });
  layer(3, g => { g.fillStyle = 'rgb(124,121,116)'; g.fillRect(0, 0, S, S); for (let i = 0; i < 9000; i++) { const v = 70 + hash(i) * 120, s = 1 + hash(i, 3) ** 4 * 9; g.fillStyle = `rgba(${v},${v * .96},${v * .9},.45)`; g.beginPath(); g.ellipse(hash(i, 1) * S, hash(i, 2) * S, s, s * .7, hash(i, 5) * 3, 0, 7); g.fill(); } g.strokeStyle = 'rgba(40,36,32,.25)'; for (let i = 0; i < 60; i++) { let x = hash(i, 11) * S, y = hash(i, 12) * S; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 6; k++) g.lineTo(x += (hash(i, k) - .5) * 60, y += (hash(k, i) - .5) * 60); g.stroke(); } });
  const t = new THREE.DataArrayTexture(all, S, S, 4); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; G.uGround.value = t;
}

export const GROUND_GLSL = /* glsl */`
${TC_GLSL}
uniform sampler2DArray uGround; vec4 tc(vec2 uv,float l){ return texture(uTc,vec3(uv,l)); }
vec3 bicubic(sampler2D t, vec2 uv){ // suaviza os quadrados da imagem ampliada
  vec2 s=vec2(textureSize(t,0)), p=uv*s-.5, f=fract(p); p-=f; vec2 a=f*f, b=a*f;
  vec2 w0=(1.-3.*f+3.*a-b)/6., w1=(4.-6.*a+3.*b)/6., w3=b/6., w2=1.-w0-w1-w3; vec2 g0=w0+w1, g1=w2+w3;
  vec2 h0=(p-.5+w1/g0)/s, h1=(p+1.5+w3/g1)/s;
  return (texture2D(t,vec2(h0.x,h0.y)).rgb*g0.x+texture2D(t,vec2(h1.x,h0.y)).rgb*g1.x)*g0.y+(texture2D(t,vec2(h0.x,h1.y)).rgb*g0.x+texture2D(t,vec2(h1.x,h1.y)).rgb*g1.x)*g1.y; }
vec3 gtx(vec2 uv,float l){ return texture(uGround,vec3(uv,l)).rgb*2.; }`;

const BLADES = 7;
export class Grass {
  constructor(scene, count = 28000) {
    const p = [], u = [], ix = []; for (let b = 0; b < BLADES; b++) { const a = b / BLADES * 6.28, ox = Math.cos(a * 2.1) * .13, oz = Math.sin(a * 1.7) * .13, w = .045, h = .7 + hash(b) * .5, dx = Math.cos(a) * w, dz = Math.sin(a) * w, o = p.length / 3, lx = Math.sin(a) * .16, lz = -Math.cos(a) * .16; p.push(ox - dx, 0, oz - dz, ox + dx, 0, oz + dz, ox - dx * .7 + lx * .4, h * .55, oz - dz * .7 + lz * .4, ox + dx * .7 + lx * .4, h * .55, oz + dz * .7 + lz * .4, ox + lx, h, oz + lz); u.push(0, 0, .55, .55, 1); ix.push(o, o + 1, o + 2, o + 1, o + 3, o + 2, o + 2, o + 3, o + 4); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(p.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setAttribute('aT', new THREE.Float32BufferAttribute(u, 1)); g.setIndex(ix);
    const m = patch(new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }), function grass(s) {
      Object.assign(s.uniforms, G); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aT; varying float vT; uniform vec3 uWind; uniform vec4 uWash; uniform float uTime;')
        .replace('#include <project_vertex>', `vT=aT; { vec3 b=(modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.)).xyz; vec3 ws=vec3(instanceMatrix[3].xz,0.);
          float W=length(uWind.xz); vec2 wd=W>.1?uWind.xz/W:vec2(1.,0.); float ph=dot(ws.xy,wd)*.16-uTime*(1.2+W*.28);
          float gust=.55+.45*sin(ph)+.25*sin(ph*2.7+ws.x*.3); float fl=sin(uTime*(5.+W*.4)+ws.x*3.1+ws.y*2.3)*.06;
          vec2 bend=wd*min(1.15,W*.075)*gust+fl*(.3+min(1.,W*.1));
          vec2 d=b.xz-uWash.xy; float dl=length(d); float k=uWash.z*exp(-dl*dl/(uWash.w*uWash.w)); bend+=d/max(dl,.5)*k*(1.1+.35*sin(uTime*23.+dl*1.4));
          float bl=length(bend); bend*=min(1.,1.35/max(bl,.001)); bl=min(bl,1.35); float H=aT*aT*length(instanceMatrix[1].xyz);
          vec3 wp=vec3(bend.x*sin(min(bl,1.4))/max(bl,.01)*H, -(1.-cos(min(bl,1.4)))*H, bend.y*sin(min(bl,1.4))/max(bl,.01)*H); transformed+=(transpose(mat3(instanceMatrix))*wp)/dot(instanceMatrix[1].xyz,instanceMatrix[1].xyz); }
          #include <project_vertex>`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vT;').replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb*=.45+vT*.95;');
    });
    this.mesh = new THREE.InstancedMesh(g, m, count); this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.matrixAutoUpdate = this.mesh.matrixWorldAutoUpdate = false; this.mesh.count = 0; scene.add(this.mesh); this.max = count; this.a = null;
  }
  // ao redor da câmera; refaz quando ela anda 12 m
  update(world, lat, lon, agl, B, ecefFn, on) {
    if (!on || agl > 90) { this.mesh.count = 0; this.a = null; return; }
    const k = Math.cos(lat) * R; if (this.a) { const dx = (lon - this.a.lon) * k, dz = (lat - this.a.lat) * R; const key = world.detailReady(lat, lon) + (world.ap?.mask ? world.ap.id : ''); if (dx * dx + dz * dz < 144 && this.key === key && (this.mesh.count || ++this.idle % 45)) return this.place(world, ecefFn); }
    this.idle = 0; this.key = world.detailReady(lat, lon) + (world.ap?.mask ? world.ap.id : ''); const cell = .8, N = Math.floor(Math.sqrt(this.max * 1.25)), gy = Math.round(lat * R / cell), gx = Math.round(lon * k / cell); const la0 = gy * cell / R, lo0 = gx * cell / k; this.a = { lat: la0, lon: lo0, B: B(la0, lo0), c: ecefFn(la0, lo0, 0) };
    const M = new THREE.Matrix4(), C = new THREE.Color(), e = M.elements; let n = 0; const ap = world.ap, rad = N / 2;
    for (let j = -rad; j < rad && n < this.max; j++) for (let i = -rad; i < rad && n < this.max; i++) { const r2 = (i * i + j * j) / (rad * rad); if (r2 > 1) continue; const h1 = hash(gx + i, gy + j), h2 = hash(gy + j, gx + i, 3); if (h1 < r2 * .5) continue;
      const x = (i + h1 - .5) * cell, z = (j + h2 - .5) * cell, la = la0 + z / R, lo = lo0 + x / k; const s = world.surface(la, lo); if (!s.g) continue; const h = world.height(la, lo), sc = (.42 + h2 * .5) * s.g, ro = h1 * 40, c = Math.cos(ro), q = Math.sin(ro);
      e[0] = c * sc * 1.5; e[1] = 0; e[2] = -q * sc * 1.5; e[3] = 0; e[4] = 0; e[5] = sc; e[6] = 0; e[7] = 0; e[8] = q * sc * 1.5; e[9] = 0; e[10] = c * sc * 1.5; e[11] = 0; e[12] = x; e[13] = h - (x * x + z * z) / (2 * R) - .02; e[14] = -z; e[15] = 1; this.mesh.setMatrixAt(n, M); const v = .8 + h1 * .45; C.setRGB(s.c[0] * v, s.c[1] * v, s.c[2] * v); this.mesh.setColorAt(n, C); n++; }
    this.mesh.count = n; this.mesh.instanceMatrix.needsUpdate = true; if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true; this.place(world, ecefFn);
  }
  place(world) { world.place(this.mesh, this.a.c, this.a.B); }
}

export function treeTexture() { // 0: copa, 1: pinheiro, 2: copa vista de cima
  const g = new OffscreenCanvas(1280, 256).getContext('2d'); const leaf = (x, y, r, k, v) => { for (let i = 0; i < 26; i++) { const a = hash(k, i) * 6.28, d = Math.sqrt(hash(i, k)) * r, b = v * (.75 + hash(k, i, 2) * .5) * (1.12 - .4 * ((Math.sin(a) * d) / r + .4)); g.fillStyle = `rgb(${b * .88},${b},${b * .62})`; g.beginPath(); g.ellipse(x + Math.cos(a) * d, y + Math.sin(a) * d, 5.5, 3.4, hash(i, k, 4) * 6, 0, 7); g.fill(); } };
  g.strokeStyle = '#6b5a48'; g.lineWidth = 10; g.beginPath(); g.moveTo(128, 256); g.lineTo(128, 120); g.stroke(); g.lineWidth = 5; for (const [x, y] of [[70, 110], [186, 105], [100, 70], [160, 75]]) { g.beginPath(); g.moveTo(128, 190); g.quadraticCurveTo(128, 140, x, y); g.stroke(); }
  for (let i = 0; i < 95; i++) { const t = hash(i, 50), a = hash(i, 51) * 6.28, r = Math.sqrt(hash(i, 52)); leaf(128 + Math.cos(a) * r * 98, 98 + Math.sin(a) * r * 78, 24, i, 120 + t * 95 - (Math.sin(a) * r) * 40); }
  g.fillStyle = '#5d4c3c'; g.fillRect(380, 200, 8, 56); for (let y = 0; y < 46; y++) { const w = 6 + y * 1.75, Y = 14 + y * 4.7; for (let i = 0; i < 9 + y; i++) { const x = (hash(y, i) - .5) * 2 * w, b = 95 + hash(i, y) * 90 - Math.abs(x) / w * 25; g.fillStyle = `rgb(${b * .75},${b},${b * .72})`; g.beginPath(); g.ellipse(384 + x, Y + Math.abs(x) * .2, 7, 3, .5 * Math.sign(x), 0, 7); g.fill(); } }
  for (let i = 0; i < 90; i++) { const a = hash(i, 60) * 6.28, r = Math.sqrt(hash(i, 61)) * 92; leaf(640 + Math.cos(a) * r, 128 + Math.sin(a) * r, 24, i + 200, 130 + hash(i, 62) * 90); }
  for (let i = 0; i < 12; i++) { g.strokeStyle = '#5f4d3b'; g.lineWidth = 3; g.beginPath(); g.moveTo(896, 250); g.quadraticCurveTo(896 + (hash(i, 70) - .5) * 120, 150, 896 + (hash(i, 71) - .5) * 210, 30 + hash(i, 72) * 140); g.stroke(); }
  for (let i = 0; i < 46; i++) { const a = hash(i, 80) * 6.28, r = Math.sqrt(hash(i, 81)); leaf(896 + Math.cos(a) * r * 92, 112 + Math.sin(a) * r * 86, 19, i + 400, 135 + hash(i, 82) * 90); }
  g.fillStyle = '#7a6753'; g.fillRect(1024, 0, 256, 256); for (let i = 0; i < 500; i++) { const v = 60 + hash(i, 90) * 80; g.fillStyle = `rgba(${v},${v * .84},${v * .68},.6)`; g.fillRect(1024 + hash(i, 91) * 250, hash(i, 92) * 256, 3 + hash(i, 93) * 5, 14 + hash(i, 94) * 50); }
  const t = new THREE.CanvasTexture(g.canvas); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
// árvore 3D: tronco e galhos afunilados com tufos de folhas nas pontas
export function tree3D(seed, pine) {
  const p = [], u = [], n = [], tri = (a, b, c, ua, ub, uc, N) => { p.push(...a, ...b, ...c); u.push(...ua, ...ub, ...uc); for (const v of N) n.push(...v); };
  let q = seed * 100; const rnd = () => hash(q++, seed); const tube = (a, b, r1, r2) => { const d = new THREE.Vector3().subVectors(b, a).normalize(), x = new THREE.Vector3(1, .1, .2).cross(d).normalize(), y = x.clone().cross(d), S = 5; for (let i = 0; i < S; i++) { const f = k => { const t = k / S * 6.2832, o = x.clone().multiplyScalar(Math.cos(t)).addScaledVector(y, Math.sin(t)); return o; }, o0 = f(i), o1 = f(i + 1), A = a.clone().addScaledVector(o0, r1).toArray(), B = a.clone().addScaledVector(o1, r1).toArray(), C = b.clone().addScaledVector(o0, r2).toArray(), D = b.clone().addScaledVector(o1, r2).toArray(), N0 = o0.toArray(), N1 = o1.toArray(), U = k => .81 + .18 * k / S; tri(A, B, C, [U(i), 0], [U(i + 1), 0], [U(i), 1], [N0, N1, N0]); tri(B, D, C, [U(i + 1), 0], [U(i + 1), 1], [U(i), 1], [N1, N1, N0]); } };
  const c0 = new THREE.Vector3(0, pine ? .9 : 1.25, 0), card = (c, s, tilt) => { const a = rnd() * 6.28, X = new THREE.Vector3(Math.cos(a), (rnd() - .5) * .5, Math.sin(a)).multiplyScalar(s), Y = new THREE.Vector3(-Math.sin(a) * tilt, 1, Math.cos(a) * tilt).normalize().multiplyScalar(s), P = (i, j) => c.clone().addScaledVector(X, i).addScaledVector(Y, j), q4 = [P(-1, -1), P(1, -1), P(1, 1), P(-1, 1)], N = q4.map(v => v.clone().sub(c0).add(new THREE.Vector3(0, .45, 0)).normalize().toArray()), V = q4.map(v => v.toArray()), UV = [[.603, 0], [.797, 0], [.797, 1], [.603, 1]]; tri(V[0], V[1], V[2], UV[0], UV[1], UV[2], [N[0], N[1], N[2]]); tri(V[0], V[2], V[3], UV[0], UV[2], UV[3], [N[0], N[2], N[3]]); };
  const O = new THREE.Vector3();
  if (pine) { tube(O, new THREE.Vector3(0, 2, 0), .05, .01); for (let l = 0; l < 8; l++) { const y = .35 + l * .2, r = .52 * (1 - l / 8.6), k = 7 - (l >> 1); for (let i = 0; i < k; i++) { const a = i / k * 6.28 + l; card(new THREE.Vector3(Math.cos(a) * r * .6, y, Math.sin(a) * r * .6), .17 + r * .22, .9); } } }
  else { const top = new THREE.Vector3((rnd() - .5) * .12, .78, (rnd() - .5) * .12); tube(O, top, .085, .055); const K = 6; for (let i = 0; i < K; i++) { const a = i / K * 6.28 + rnd() * .7, up = .35 + rnd() * .65, L = .45 + rnd() * .3, e = top.clone().add(new THREE.Vector3(Math.cos(a) * L, up * .75, Math.sin(a) * L)); tube(top, e, .04, .016); for (let k = 0; k < 3; k++) { const b = a + (k - 1) * .9, e2 = e.clone().add(new THREE.Vector3(Math.cos(b) * .28, .08 + rnd() * .26, Math.sin(b) * .28)); tube(e, e2, .016, .006); card(e2, .25 + rnd() * .1, .5); card(e2.clone().lerp(e, .5).add(new THREE.Vector3(0, .1, 0)), .24 + rnd() * .08, 1.1); } card(e.clone().lerp(top, .35).add(new THREE.Vector3(0, .28, 0)), .28, .8); } for (let i = 0; i < 5; i++) card(top.clone().add(new THREE.Vector3((rnd() - .5) * .5, .62 + rnd() * .5, (rnd() - .5) * .5)), .3, .7); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); return g;
}
export function treeGeo(k) {
  const p = [], u = [], n = [], q = (v, u0, u1) => { const [a, b, c, d] = v; p.push(...a, ...b, ...c, ...a, ...c, ...d); u.push(u0, 0, u1, 0, u1, 1, u0, 0, u1, 1, u0, 1); for (const w of [a, b, c, a, c, d]) { const l = Math.hypot(w[0], 1.2, w[2]); n.push(w[0] / l * .7, .75, w[2] / l * .7); } }, s = k ? .62 : 1;
  for (let i = 0; i < 3; i++) { const a = i * Math.PI / 3, x = Math.cos(a) * s, z = Math.sin(a) * s; q([[-x, 0, -z], [x, 0, z], [x, 2, z], [-x, 2, -z]], k / 5 + .003, (k + 1) / 5 - .003); } if (!k) q([[-.95, 1.25, .95], [.95, 1.25, .95], [.95, 1.25, -.95], [-.95, 1.25, -.95]], .403, .597);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); return g;
}

const part = (g, col) => { g = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k); const c = new THREE.Color(col), a = new Float32Array(g.attributes.position.count * 3); for (let i = 0; i < a.length; i += 3) { a[i] = c.r; a[i + 1] = c.g; a[i + 2] = c.b; } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
export function palmGeo() { // coqueiro de 1 unidade de altura
  const L = [], bend = t => .14 * t * t; for (let i = 0; i < 6; i++) { const a = i / 6, b = (i + 1) / 6, g = new THREE.CylinderGeometry(.017 - b * .006, .021 - a * .006, 1 / 6, 6, 1, true); g.applyMatrix4(new THREE.Matrix4().makeShear(0, 0, (bend(b) - bend(a)) * 6, 0, 0, 0)); g.translate((bend(a) + bend(b)) / 2, (a + b) / 2, 0); L.push(part(g, i % 2 ? 0x8a7860 : 0x786750)); }
  for (let f = 0; f < 13; f++) { const a = f / 13 * 6.28 + hash(f) * .3, up = .18 - (f % 3) * .13, p = [], n = 9, len = .4; for (let i = 0; i < n; i++) for (const s of [-1, 1]) { const at = t => [Math.cos(a) * t * len, up * Math.sin(t * 2.4) * .6 - t * t * .24, Math.sin(a) * t * len], A = at(i / n), B = at((i + .8) / n), w = .085 * Math.sin((i + .9) / n * 2.9), t2 = at(Math.min(1, (i + 1.5) / n)), T = [t2[0] - Math.sin(a) * w * s, t2[1] - w * .55, t2[2] + Math.cos(a) * w * s]; p.push(...(s > 0 ? [A, B, T] : [B, A, T]).flat()); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.translate(bend(1), 1, 0); g.setAttribute('normal', new THREE.Float32BufferAttribute(p.map((_, i) => [Math.cos(a) * .3, .9, Math.sin(a) * .3][i % 3]), 3)); L.push(part(g, f % 4 ? 0x3f6b24 : 0x6d8030)); }
  return L;
}
export function beachGeo() { // guarda-sol, cadeira e canga; o branco puro recebe a cor da instância
  const c = new THREE.ConeGeometry(1.25, .55, 10, 1, true); c.translate(0, 2.15, 0); const L = [part(c, 0xffffff)], bx = (x, y, z, w, h, d, r, col) => { const g = new THREE.BoxGeometry(w, h, d); g.rotateX(r); g.translate(x, y, z); L.push(part(g, col)); }; const p = new THREE.CylinderGeometry(.03, .03, 2.2, 5); p.translate(0, 1.1, 0); L.push(part(p, 0xbbbbbb));
  bx(-1.1, .3, .3, .55, .05, .6, 0, 0xe8e8e8); bx(-1.1, .6, .68, .55, .7, .05, .35, 0xe8e8e8); bx(1.2, .03, .2, .9, .03, 1.8, 0, 0xffffff); return L;
}
