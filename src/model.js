// Construtor procedural de aeronaves. Coordenadas das fichas: z a partir do nariz, x direita, y cima (metros).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { clamp, lerp, hash } from './geo.js';
import { paintLivery } from './livery.js';
import { patch, U, OCCL, ADD, late } from './atmosphere.js';
import { sheath } from './sonic.js';
import { TC, TC_GLSL, uTc } from './tex.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
function orient(g) { // normais sempre para fora
  const p = g.attributes.position, ix = g.index.array; let v = 0; g.computeBoundingBox(); const c = g.boundingBox.getCenter(V());
  const a = V(), b = V(), d = V(); for (let i = 0; i < ix.length; i += 3) { a.fromBufferAttribute(p, ix[i]).sub(c); b.fromBufferAttribute(p, ix[i + 1]).sub(c); d.fromBufferAttribute(p, ix[i + 2]).sub(c); v += a.dot(b.cross(d)); }
  if (v < 0) for (let i = 0; i < ix.length; i += 3) { const t = ix[i]; ix[i] = ix[i + 1]; ix[i + 1] = t; } g.computeVertexNormals(); return g;
}
const geo = (p, ix) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); return g; };

export function loft(secs, seg = 24, sub = 5) {
  const S = secs.map(s => [s[0], s[1], s[2], s[3] || 0, s[4] || 2, s[5] || 0, s[6] || s[2]]), R = []; // [z, meia largura, meia altura, centro y, expoente, centro x, meia altura de cima (casco em ovo)]
  for (let i = 0; i < S.length - 1; i++) { const a = S[Math.max(0, i - 1)], b = S[i], c = S[i + 1], d = S[Math.min(S.length - 1, i + 2)], n = sub;
    for (let k = 0; k < n; k++) { const t = k / n; R.push(b.map((_, j) => { const h = c[0] - b[0] || 1e-6, m0 = (c[j] - a[j]) / Math.max(1e-6, c[0] - a[0]) * h, m1 = (d[j] - b[j]) / Math.max(1e-6, d[0] - b[0]) * h; if (j === 0) return lerp(b[0], c[0], t); const lim = (m, e) => e === 0 ? 0 : m; const M0 = i === 0 ? c[j] - b[j] : lim(m0, 1), M1 = i === S.length - 2 ? c[j] - b[j] : m1; const t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * b[j] + (t3 - 2 * t2 + t) * M0 + (-2 * t3 + 3 * t2) * c[j] + (t3 - t2) * M1; })); } }
  R.push(S[S.length - 1]); const p = [], ix = [];
  for (const r of R) for (let k = 0; k < seg; k++) { const a = k / seg * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a), e = 2 / r[4]; p.push(r[5] + Math.max(.001, r[1]) * Math.sign(c) * Math.abs(c) ** e, r[3] + Math.max(.001, s > 0 ? r[6] : r[2]) * Math.sign(s) * Math.abs(s) ** e, r[0]); }
  for (let i = 0; i < R.length - 1; i++) for (let k = 0; k < seg; k++) { const a = i * seg + k, b = i * seg + (k + 1) % seg; ix.push(a, b, a + seg, b, b + seg, a + seg); }
  for (const [r, o] of [[R[0], 0], [R[R.length - 1], (R.length - 1) * seg]]) { const c = p.length / 3; p.push(r[5], r[3], r[0]); for (let k = 0; k < seg; k++) o ? ix.push(c, o + k, o + (k + 1) % seg) : ix.push(c, (k + 1) % seg, k); }
  const g = orient(geo(p, ix)); g.userData.rings = R; return g;
}
// perfil NACA de 4 dígitos, denso no bordo de ataque
const naca = t => [t, Math.max(t ? .02 : 0, 10 * (.2969 * Math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1036 * t ** 4))];
let PROF = [0, .004, .015, .035, .07, .13, .21, .31, .43, .56, .7, .85, 1].map(naca), FINO = false;
export const perfilFino = () => { FINO = true; PROF = Array.from({ length: 65 }, (_, i) => naca((i / 64) ** 2)); }; // só para exportar à Unreal
const thickAt = t => { for (let i = 1; i < PROF.length; i++) if (t <= PROF[i][0]) { const a = PROF[i - 1], b = PROF[i]; return lerp(a[1], b[1], (t - a[0]) / (b[0] - a[0])); } return .03; };
function wingPiece(A, B, n, t0, t1) { // sólido entre duas estações, fração de corda t0..t1
  const ts = PROF.map(p => p[0]).filter(t => t > t0 + .01 && t < t1 - .01); ts.unshift(t0); ts.push(t1); const p = [], ix = [], m = ts.length;
  for (const s of [A, B]) for (const up of [1, -1]) for (const t of ts) { const h = thickAt(t) * s[4] * s[3] / 2 * up * (up > 0 ? 1.15 : .85); p.push(s[0] + n.x * h, s[1] + n.y * h, s[2] + t * s[3] + n.z * h); }
  const q = (a, b, c, d) => ix.push(a, b, c, b, d, c);
  for (let i = 0; i < m - 1; i++) { q(i, i + 1, 2 * m + i, 2 * m + i + 1); q(m + i + 1, m + i, 3 * m + i + 1, 3 * m + i); }
  q(m - 1, 2 * m - 1, 3 * m - 1, 4 * m - 1); if (t0 > 0) q(m, 0, 3 * m, 2 * m);
  for (let i = 0; i < m - 1; i++) { q(i, m + i, i + 1, m + i + 1); q(2 * m + i + 1, 3 * m + i + 1, 2 * m + i, 3 * m + i); }
  return orient(geo(p, ix));
}

// normais suaves só onde a superfície é mesmo curva; acima do ângulo a quina fica viva
function crease(g, ang = .62) {
  const p = g.attributes.position.array, n = p.length / 3, F = new Float32Array(p.length), N = new Float32Array(p.length), H = 1 << Math.ceil(Math.log2(n + 1)), head = new Int32Array(H).fill(-1), next = new Int32Array(n), q = new Int32Array(p.length), cs = Math.cos(ang);
  for (let i = 0; i < p.length; i++) q[i] = Math.round(p[i] * 5000);
  for (let i = 0; i < n; i += 3) { const a = i * 3, ux = p[a + 3] - p[a], uy = p[a + 4] - p[a + 1], uz = p[a + 5] - p[a + 2], vx = p[a + 6] - p[a], vy = p[a + 7] - p[a + 1], vz = p[a + 8] - p[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (let k = 0; k < 9; k += 3) { F[a + k] = x; F[a + k + 1] = y; F[a + k + 2] = z; } }
  for (let i = 0; i < n; i++) { const a = i * 3, h = (Math.imul(q[a], 73856093) ^ Math.imul(q[a + 1], 19349663) ^ Math.imul(q[a + 2], 83492791)) & (H - 1); next[i] = head[h]; head[h] = i; N[a] = h; }
  const O = new Float32Array(p.length);
  for (let i = 0; i < n; i++) { const a = i * 3, fx = F[a], fy = F[a + 1], fz = F[a + 2], fl = Math.hypot(fx, fy, fz); let x = 0, y = 0, z = 0; for (let j = head[N[a]]; j >= 0; j = next[j]) { const b = j * 3; if (q[b] !== q[a] || q[b + 1] !== q[a + 1] || q[b + 2] !== q[a + 2]) continue; const gx = F[b], gy = F[b + 1], gz = F[b + 2], gl = Math.hypot(gx, gy, gz); if (gl > 0 && (fl === 0 || fx * gx + fy * gy + fz * gz >= cs * fl * gl)) { x += gx; y += gy; z += gz; } } const l = Math.hypot(x, y, z) || 1; O[a] = x / l; O[a + 1] = y / l; O[a + 2] = z / l; }
  g.setAttribute('normal', new THREE.BufferAttribute(O, 3)); return g;
}
// sombra de contato: voxeliza a aeronave e mede quanto de céu cada vértice enxerga
const DIRS = [...Array(18).keys()].map(i => { const y = 1 - (i + .5) / 9, r = Math.sqrt(1 - y * y), a = i * 2.39996; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
// oclusão assada no Blender (tools/ao_blender.py), um byte por vértice; sem o arquivo, o jogo calcula a sua
export const AOB = new Map();
export const loadAO = ids => Promise.all(ids.map(id => fetch(`data/ao/${id}.bin`).then(r => r.ok ? r.arrayBuffer() : null).then(b => b && AOB.set(id, new Uint8Array(b))).catch(() => { })));
function bakeAO(parts, box) { // parts: {g, o, occ}
  const s = box.getSize(V()), K = Math.max(s.x, s.y, s.z) / 88, M = 3, nx = Math.ceil(s.x / K) + 2 * M, ny = Math.ceil(s.y / K) + 2 * M, nz = Math.ceil(s.z / K) + 2 * M, vox = new Uint8Array(nx * ny * nz), X0 = box.min.x - M * K, Y0 = box.min.y - M * K, Z0 = box.min.z - M * K;
  const id = (x, y, z) => { const i = (x - X0) / K | 0, j = (y - Y0) / K | 0, k = (z - Z0) / K | 0; return i < 0 || j < 0 || k < 0 || i >= nx || j >= ny || k >= nz ? -1 : (k * ny + j) * nx + i; };
  for (const { g, o, occ } of parts) { if (!occ) continue; const p = g.attributes.position.array; for (let a = 0; a < p.length; a += 9) { const e = Math.max(Math.hypot(p[a + 3] - p[a], p[a + 4] - p[a + 1], p[a + 5] - p[a + 2]), Math.hypot(p[a + 6] - p[a], p[a + 7] - p[a + 1], p[a + 8] - p[a + 2])), n = Math.min(90, Math.ceil(e / K * 1.4)), ux = p[a + 3] - p[a], uy = p[a + 4] - p[a + 1], uz = p[a + 5] - p[a + 2], vx = p[a + 6] - p[a], vy = p[a + 7] - p[a + 1], vz = p[a + 8] - p[a + 2]; if (Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) < e * K * .18) continue; /* tubo fino não escurece o casco */ for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) { const u = i / n, v = j / n, w = 1 - u - v, q = id(p[a] * w + p[a + 3] * u + p[a + 6] * v + o[0], p[a + 1] * w + p[a + 4] * u + p[a + 7] * v + o[1], p[a + 2] * w + p[a + 5] * u + p[a + 8] * v + o[2]); if (q >= 0) vox[q] = 1; } } }
  for (const { g, o } of parts) { const p = g.attributes.position.array, n = g.attributes.normal.array, A = new Float32Array(p.length / 3); for (let i = 0; i < A.length; i++) { const a = i * 3, x = p[a] + o[0] + n[a] * K * 2.1, y = p[a + 1] + o[1] + n[a + 1] * K * 2.1, z = p[a + 2] + o[2] + n[a + 2] * K * 2.1; let oc = 0, W = 0; for (const d of DIRS) { const c = d[0] * n[a] + d[1] * n[a + 1] + d[2] * n[a + 2]; if (c < .12) continue; W += c; for (let t = 0; t < 11; t++) { const q = id(x + d[0] * K * t, y + d[1] * K * t, z + d[2] * K * t); if (q >= 0 && vox[q]) { oc += c * (1 - t / 14); break; } } } A[i] = 1 - .8 * Math.max(0, (W ? oc / W : 0) - .12); } g.setAttribute('aAO', new THREE.BufferAttribute(A, 1)); }
}
// distância (m) de cada vértice à borda de ataque: le = [A,B] na asa; corpos contam da própria ponta; 99 = peça fria
function leadEdge(g, hot, le) {
  const p = g.attributes.position.array, A = new Float32Array(p.length / 3).fill(99); g.setAttribute('aLE', new THREE.BufferAttribute(A, 1)); if (!hot) return g;
  if (!le) { let z = 1e9; for (let i = 2; i < p.length; i += 3) z = Math.min(z, p[i]); for (let i = 0; i < A.length; i++) A[i] = (p[i * 3 + 2] - z) * .6; return g; }
  const [a, b] = le, dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, dz = b[2] - a[2], k = 1 / Math.hypot(1, dz / l);
  for (let i = 0; i < A.length; i++) { const t = ((p[i * 3] - a[0]) * dx + (p[i * 3 + 1] - a[1]) * dy) / (l * l); A[i] = Math.max(0, p[i * 3 + 2] - a[2] - dz * t) * k; } return g;
}
// v = (camada, metros por repetição, força do relevo, variação da rugosidade)
const COLD = { value: new THREE.Vector4(288, 1, 0, 0) };
const detail = (v, heat = COLD) => function det(s) {
  s.uniforms.uTc = uTc; s.uniforms.uDet = { value: v }; s.uniforms.uHeat = heat;
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aAO,aLE; varying float vAO,vLE; varying vec3 vOb, vOn;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vAO=aAO; vLE=aLE; vOb=position; vOn=normal;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vAO,vLE; varying vec3 vOb, vOn; uniform vec4 uDet,uHeat; uniform mat3 normalMatrix; vec4 dt=vec4(.5);' + TC_GLSL)
    .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n if(uDet.z+uDet.w>0.){ dt=tcBox(vOb/uDet.y,vOn,uDet.x); normal=normalize(normal+normalMatrix*(tcT*(dt.r-.5)+tcB*(dt.g-.5))*uDet.z*(gl_FrontFacing?1.:-1.)); diffuseColor.rgb*=1.+(dt.a-.5)*uDet.w*.5; }')
    .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n material.roughness=clamp(material.roughness+(dt.b-.5)*uDet.w,.04,1.);\n#ifdef USE_CLEARCOAT\n material.clearcoatRoughness=clamp(material.clearcoatRoughness+max(0.,dt.b-.5)*uDet.w*.7,.03,1.);\n#endif')
    // brasa: bordas de ataque e nariz na temperatura cheia, o resto do casco mais frio; visível acima de ~780 K
    .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n if(uHeat.x>760.){ float lv=clamp((uHeat.x-760.)/1440.,0.,1.), nz=clamp((vOb.z-uHeat.z)*uHeat.w,0.,1.); vec4 hd=tcBox(vOb*vec3(1.,1.,.35)/1.7,vOn,uDet.x); float d=max(vLE,0.)*(1.+(hd.a-.5)*1.5+(dt.a-.5)*.6), wd=mix(.34,.12,smoothstep(0.,.55,nz)); float e=exp(-d/wd)+.3*exp(-d/(wd*4.))+.35*exp(-nz/.05)*step(vLE,90.)+.05*(hd.a-.35)*step(vLE,90.); float t=clamp(e*(.35+.65*lv),0.,1.2)*lv; vec3 c=mix(vec3(1.,.05,.008),vec3(1.,.3,.05),smoothstep(.12,.6,t)); c=mix(c,vec3(1.,.66,.3),smoothstep(.65,1.1,t)); totalEmissiveRadiance+=c*(t*.12+pow(t,1.9)*2.6)*uHeat.y; }')
    .replace('#include <aomap_fragment>', '#include <aomap_fragment>\n reflectedLight.indirectDiffuse*=vAO; reflectedLight.indirectSpecular*=mix(.25,1.,vAO); reflectedLight.directDiffuse*=mix(.72,1.,vAO);');
};
const D = (l, m, n, r) => new THREE.Vector4(l, m, n, r), NONE = D(0, 1, 0, 0), aoPatch = detail(NONE);
// vidro: transparente de frente, espelho de lado
const glassPatch = function glassP(s) { aoPatch(s); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', '{ float f=pow(1.-clamp(abs(dot(normal,normalize(vViewPosition))),0.,1.),3.); float L=dot(reflectedLight.directSpecular+reflectedLight.indirectSpecular,vec3(.33)); diffuseColor.a=clamp(mix(opacity,.92,f)+L*.35,0.,1.); }\n#include <opaque_fragment>'); };
const lateDisc = function lateD(s) { s.fragmentShader = OCCL + s.fragmentShader.replace('void main() {', 'void main() { occl();'); };
const discTex = () => { const c = new OffscreenCanvas(256, 256).getContext('2d'), g = c.createRadialGradient(128, 128, 10, 128, 128, 127); g.addColorStop(0, 'rgba(70,73,78,.7)'); g.addColorStop(.75, 'rgba(120,124,130,.42)'); g.addColorStop(.93, 'rgba(140,143,148,.34)'); g.addColorStop(.94, 'rgba(245,215,110,.6)'); g.addColorStop(.985, 'rgba(245,215,110,.5)'); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.beginPath(); c.arc(128, 128, 128, 0, 7); c.fill(); c.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 40; i++) { c.fillStyle = `rgba(0,0,0,${hash(i) * .4})`; c.beginPath(); c.moveTo(128, 128); c.arc(128, 128, 128, hash(i, 2) * 6.3, hash(i, 2) * 6.3 + .12); c.fill(); } return new THREE.CanvasTexture(c.canvas); };
let shared;
export function sharedMats() {
  if (shared) return shared; const M = (o, d = NONE) => patch(new THREE.MeshStandardMaterial(o), o.transparent ? glassPatch : detail(d));
  const flame = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, ...ADD, side: THREE.DoubleSide, uniforms: { tZ: U.tZ, uRes: U.uRes, uT: U.uTime, uA: { value: 0 }, uE: { value: 1 }, uC: { value: new THREE.Color(1, .55, .22) } }, vertexShader: 'varying vec2 q; varying float vF; void main(){ q=uv; vec4 m=modelViewMatrix*vec4(position,1.); vF=abs(dot(normalize(normalMatrix*normal),normalize(-m.xyz))); gl_Position=projectionMatrix*m; }', fragmentShader: OCCL + `varying vec2 q; varying float vF; uniform float uT,uA,uE; uniform vec3 uC; void main(){ occl(); float z=q.y, dia=.66+.34*cos(z*44.)*(1.-z), n=.9+.1*sin(uT*90.-z*40.), fall=pow(1.-z,1.7), a;
    if(q.x>1.5){ float r=q.x-2.; a=(exp(-r*r*5.)-.0067)*vF*(z<.01?1.5:.75); } else a=pow(vF,1.4)*.8;
    vec3 hot=mix(uC,vec3(dot(uC,vec3(.4)))+uC*.6+.35,exp(-z*7.)*.75); gl_FragColor=vec4(hot*a*fall*dia*n*uA*uE,1.); }` });
  return shared = {
    metal: M({ color: 0x80868a, metalness: .92, roughness: .38 }, D(TC.metal, .9, .5, .5)), dark: M({ color: 0x17191c, metalness: .2, roughness: .6 }, D(TC.grao, .22, .35, .3)), rubber: M({ color: 0x141415, roughness: .94 }, D(TC.grao, .16, .6, .25)), seat: M({ color: 0x2b2723, roughness: .62 }, D(TC.couro, .3, .9, .4)), tip: M({ color: 0xc99a14, roughness: .5 }), black: M({ color: 0x050506, roughness: 1 }), pit: M({ color: 0x1b1f22, roughness: .8 }, D(TC.grao, .2, .6, .3)), steel: M({ color: 0xc9ced2, metalness: .95, roughness: .2 }, D(TC.metal, .4, .3, .3)),
    glass: M({ color: 0x0b1418, metalness: 0, roughness: .03, transparent: true, opacity: .16, depthWrite: false }), gold: M({ color: 0x4a3714, metalness: .75, roughness: .07, transparent: true, opacity: .34, depthWrite: false }), tint: M({ color: 0x3a4a55, metalness: .9, roughness: .05 }), skin: M({ color: 0xd8dadc, roughness: .4 }), suit: M({ color: 0x3c4a35, roughness: .9 }, D(TC.trama, .12, .8, .3)), bamboo: M({ color: 0xc09a58, roughness: .8 }), silk: M({ color: 0xe9e2cf, roughness: .85, side: THREE.DoubleSide }, D(TC.trama, .2, .5, .5)),
    lamp: new THREE.MeshBasicMaterial({ color: new THREE.Color(14, 13, 11) }), nozzle: M({ color: 0x1a1817, metalness: .5, roughness: .7, side: THREE.DoubleSide }, D(TC.metal, .3, .4, .4)), hot: M({ color: 0x221a16, roughness: .7, emissive: 0xff5a18, emissiveIntensity: 0 }), blue: new THREE.MeshBasicMaterial({ color: new THREE.Color(.8, 4, 9) }), redglow: new THREE.MeshBasicMaterial({ color: new THREE.Color(10, 1.6, .8) }),
    disc: patch(new THREE.MeshStandardMaterial({ map: typeof OffscreenCanvas !== 'undefined' ? discTex() : null, transparent: true, depthWrite: false, side: THREE.DoubleSide, opacity: .0, roughness: .8 })), flame
  };
}

export class Model {
  constructor(spec, livery, opt = {}) {
    this.spec = spec; this.low = opt.low; this.seg = opt.low ? 12 : 26; this.sub = opt.low ? 2 : 5; this.cg = spec.cg; // [y, z]
    this.root = new THREE.Group(); this.groups = [{ g: this.root, b: {}, o: [0, 0, 0] }]; this.cur = this.groups[0];
    this.ctl = []; this.props = []; this.rotors = []; this.gears = []; this.flames = []; this.lights = []; this.hard = []; this.fans = []; this.special = {}; this.tips = []; this.exh = []; this.surfs = []; this.bodies = [];
    spec.build(this); if (spec.shield) this.shield(spec.shield); this.finish(livery, opt);
  }
  add(mat, g, mode) { g.userData = { mode, o: this.cur.o }; if (!g.index) { const n = g.attributes.position.count; g.setIndex([...Array(n).keys()]); } for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k); if (this.cur.o !== this.groups[0].o) g.translate(-this.cur.o[0], -this.cur.o[1], -this.cur.o[2]); (this.cur.b[mat] ||= []).push(g); return this; }
  group(o, fn) { const prev = this.cur, g = new THREE.Group(); g.position.set(o[0] - prev.o[0], o[1] - prev.o[1], o[2] - prev.o[2]); prev.g.add(g); this.cur = { g, b: {}, o }; this.groups.push(this.cur); fn(); this.cur = prev; return g; }
  both(fn) { fn(-1); fn(1); return this; }
  // bico arredondado: sem isto o primeiro anel vira um corte reto
  bico(S) { // troca a ponta reta por uma parábola que passa pelas duas primeiras seções
    const [a, b] = S, sp = this.spec; if (this.low || a[5] || a[1] > .6 || b[1] < a[1] * 1.15 || !(sp.kind === 'heli' || sp.cat === 'ficcao')) return S;
    const L = b[0] - a[0], q = (a[1] / b[1]) ** 2, d = Math.min(L * q / (1 - q), a[1] * .8), T = L + d, e = k => Math.log(Math.min(a[k] / b[k], .95)) / Math.log(d / T), pw = e(1), ph = e(2);
    return [...[.002, .02, .07, .16, .3, .5, .75].map(u => [b[0] - T * (1 - u), b[1] * u ** pw, b[2] * u ** ph, a[3] + (b[3] - a[3]) * Math.max(0, (u * T - d) / L), (a[4] || 2) + ((b[4] || 2) - (a[4] || 2)) * u]), ...S.slice(1)]; }
  body(secs, mat = 'paint', mode = 'side', seg) { if (mat === 'paint') secs = this.bico(secs); const g = loft(secs, seg || this.seg, this.sub); if (mat === 'paint' && this.cur === this.groups[0]) this.bodies.push(g.userData.rings); return this.add(mat, g, mode); }
  ball(x, y, z, rx, ry, rz, mat = 'metal', mode = 'side') { const g = new THREE.SphereGeometry(1, this.low ? 8 : 18, this.low ? 6 : 12); g.scale(rx, ry, rz); g.translate(x, y, z); return this.add(mat, g, mode); }
  box(x, y, z, w, h, d, mat = 'dark', r = [0, 0, 0], mode = 'side') { const g = new THREE.BoxGeometry(w, h, d); g.rotateX(r[0]); g.rotateY(r[1]); g.rotateZ(r[2]); g.translate(x, y, z); return this.add(mat, g, mode); }
  rod(a, b, r, mat = 'metal', r2 = r, mode = 'side') { const A = V(...a), B = V(...b), d = B.clone().sub(A), g = new THREE.CylinderGeometry(r2, r, d.length(), this.low ? 6 : r > .5 ? 32 : 12); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize())); g.translate((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); return this.add(mat, g, mode); }
  lathe(pts, x, y, z, mat, mode = 'side', seg = this.seg) { const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(Math.max(.0001, p[1]), p[0])), seg); g.rotateX(Math.PI / 2); g.translate(x, y, z); return this.add(mat, g, mode); }
  // superfície (asa, estabilizador, deriva). st: [x,y,z(bordo de ataque),corda,espessura]
  // peça girada em torno da vertical, perfil [raio, y] de baixo para cima; quina viva em cada ponto; arco parcial (a0, a) a partir da cauda ganha tampas
  disco(pts, x, y, z, mat = 'paint', a0 = 0, a = Math.PI * 2, mode = 'top') {
    const sg = Math.max(2, Math.ceil(a / 6.2832 * (this.low ? 20 : Math.max(...pts.map(p => p[0])) > 3 ? 128 : 36)));
    for (let i = 1; i < pts.length; i++) this.add(mat, new THREE.LatheGeometry(pts.slice(i - 1, i + 1).map(p => new THREE.Vector2(Math.max(.0001, p[0]), p[1])), sg, a0, a).translate(x, y, z), mode);
    if (a < 6.28) for (const e of [0, 1]) { const g = new THREE.ShapeGeometry(new THREE.Shape(pts.map(p => new THREE.Vector2(...p)))); if (e) { const I = g.index.array; for (let i = 0; i < I.length; i += 3) [I[i], I[i + 1]] = [I[i + 1], I[i]]; g.computeVertexNormals(); } this.add(mat, g.rotateY(a0 + e * a - Math.PI / 2).translate(x, y, z), mode); }
    return this; }
  surf(st, o = {}) {
    const mat = o.mat || 'paint', mode = o.mode || 'top', D = [0]; for (let i = 1; i < st.length; i++) D.push(D[i - 1] + Math.hypot(st[i][0] - st[i - 1][0], st[i][1] - st[i - 1][1])); const tot = D[D.length - 1];
    const at = s => { const d = s * tot; let i = 1; while (i < st.length - 1 && d > D[i]) i++; const t = (d - D[i - 1]) / (D[i] - D[i - 1] || 1); return st[i].map((v, k) => lerp(st[i - 1][k], v, t)); };
    if (mat === 'paint') this.surfs.push({ st, mode, ctl: o.ctl || [] });
    for (const s of o.mirror === false ? [1] : [1, -1]) {
      const m = p => [p[0] * s, p[1], p[2], p[3], p[4]], cs = o.ctl || [], cuts = [...new Set([0, 1, ...(this.low ? [] : [.04, .1, .2, .32, .46, .6, .74, .88]), ...(FINO ? Array.from({ length: Math.ceil(tot / .3) }, (_, i) => i / Math.ceil(tot / .3)) : []), ...D.map(d => d / tot), ...cs.flatMap(c => [c.a, c.b])])].sort((a, b) => a - b);
      for (let i = 0; i < cuts.length - 1; i++) { if (cuts[i + 1] - cuts[i] < 1e-4) continue; const A = m(at(cuts[i])), B = m(at(cuts[i + 1])), n = V(-(B[1] - A[1]), B[0] - A[0], 0).normalize().multiplyScalar(s), mid = (cuts[i] + cuts[i + 1]) / 2, c = cs.find(q => mid > q.a && mid < q.b); const w = wingPiece(A, B, n, 0, c ? c.h || .74 : 1); this.add(mat, w, mode); w.userData.le = [A, B]; }
      for (const c of cs) { const A = m(at(c.a + .0015)), B = m(at(c.b - .0015)), h = c.h || .74, n = V(-(B[1] - A[1]), B[0] - A[0], 0).normalize().multiplyScalar(s), P = [A[0], A[1], A[2] + h * A[3]], Q = [B[0], B[1], B[2] + h * B[3]];
        const g = this.group(P, () => this.add(mat, wingPiece(A, B, n, h, 1), mode)); const ax = V(Q[0] - P[0], Q[1] - P[1], Q[2] - P[2]).normalize().multiplyScalar(o.mirror === false ? 1 : s); this.ctl.push({ g, k: c.k, s: o.mirror === false ? 0 : s, ax, p: g.position.clone(), c: A[3] * (1 - h), mul: c.mul || 1 });
        if (c.spl && !this.low) { const a = m(at(c.a + .02)), b = m(at(c.b - .02)), f = h - .12, y = q => thickAt(f) * q[4] * q[3] / 2 * 1.15 + .012, P2 = [a[0], a[1] + y(a), a[2] + f * a[3]], w = b[0] - a[0]; const g2 = this.group(P2, () => { const p = [], d = q => q[3] * .11; for (const q of [a, b]) p.push(q[0], q[1] + y(q), q[2] + f * q[3], q[0], q[1] + y(q) - .008, q[2] + f * q[3] + d(q)); const gg = geo([...p, ...p.map((v, i) => i % 3 === 1 ? v - .02 : v)], [0, 1, 2, 1, 3, 2, 4, 6, 5, 5, 6, 7, 1, 5, 3, 5, 7, 3]); this.add(mat, orient(gg), mode); }); this.ctl.push({ g: g2, k: 'spl', s, ax: V(w * s, b[1] - a[1], (b[2] + f * b[3] - a[2] - f * a[3]) * s).normalize(), p: g2.position.clone(), c: 0, mul: 1 }); } }
      if (o.tip) { const t = m(st[st.length - 1]); this.tips.push([t[0], t[1], t[2] + t[3] * .7]); if (o.nav !== false) this.lights.push({ p: [t[0] + s * .05, t[1], t[2] + t[3] * .25], k: s < 0 ? 'red' : 'green' }, { p: [t[0] + s * .05, t[1], t[2] + t[3] * .4], k: 'strobe' }); }
    } return this;
  }
  fin(st, o = {}) { return this.surf(st, { mirror: false, mode: 'fin', ...o }); }
  nacelle(x, y, z, len, r, o = {}) { // turbofan
    this.lathe([[0, r * .86], [-.02 * len, r * .93], [.02 * len, r * 1], [.25 * len, r * 1.08], [.55 * len, r * 1.04], [.82 * len, r * .84], [.82 * len, r * .8]], x, y, z, o.mat || 'paint2'); this.lathe([[.28 * len, r * .86], [.2 * len, r * .85], [.03 * len, r * .83], [0, r * .86]], x, y, z, 'metal');
    this.lathe([[-.02 * len, r * .93], [0, r * .86], [.02 * len, r * .84]], x, y, z - .004, 'steel'); this.lathe([[.6 * len, r * .62], [.84 * len, r * .58], [1.0 * len, r * .4], [1.0 * len, r * .36]], x, y, z, 'metal'); this.lathe([[.9 * len, r * .3], [1.12 * len, .02]], x, y, z, 'dark'); this.lathe([[.8 * len, r * .82], [.8 * len, r * .5]], x, y, z, 'dark');
    const g = this.group([x, y, z + .18 * len], () => { const n = this.low ? 10 : 22; this.ball(x, y, z + .16 * len, r * .24, r * .24, r * .36, 'metal'); for (let i = 0; i < n; i++) { const b = new THREE.BoxGeometry(r * .13, r * .72, .02); b.rotateY(.75); b.translate(0, r * .5, 0); b.rotateZ(i / n * 2 * Math.PI); b.translate(x, y, z + .2 * len); this.add('metal', b); } }); this.fans.push(g); this.add('dark', new THREE.CircleGeometry(r * .86, 20).rotateY(Math.PI).translate(x, y, z + .27 * len)); this.exh.push([x, y, z + len]);
    if (o.py !== undefined) this.fin([[x, y + r * .8, z + len * .25, len * .8, .1], [x, o.py, z + len * .55, len * .9, .08]], { mode: 'side' }); return this;
  }
  prop(x, y, z, R, n, o = {}) {
    const d = o.push ? 1 : -1, sr = o.sr || R * .13; const g = this.group([x, y, z], () => { if (o.spin !== 0) this.body([[z + (d < 0 ? -sr * 1.7 : 0), d < 0 ? .01 : sr, d < 0 ? .01 : sr, y, 2, x], [z + (d < 0 ? -sr * .9 : sr * .9), sr * .75, sr * .75, y, 2, x], [z + (d < 0 ? .06 : sr * 1.7), d < 0 ? sr : .01, d < 0 ? sr : .01, y, 2, x]], o.smat || 'paint', 'side', 14); });
    const blades = new THREE.Group(); g.add(blades); const prev = this.cur; this.cur = { g: blades, b: {}, o: [x, y, z] }; this.groups.push(this.cur);
    for (let i = 0; i < n; i++) { const p = [], ix = [], N = 10; for (let k = 0; k <= N; k++) { const t = k / N, r = lerp(sr * .7, R, t), c = R * (o.c || .13) * (t < .15 ? .55 + t * 3 : 1 - .55 * Math.max(0, t - .7) / .3) , a = lerp(1.15, .32, t), th = c * .07; for (const [u, v] of [[-.5, 0], [0, th], [.5, 0], [0, -th]]) p.push(u * c * Math.cos(a) - v * Math.sin(a), r, u * c * Math.sin(a) * d * -1 + v); } const quad = k => { for (let j = 0; j < 4; j++) { const a = k * 4 + j, b = k * 4 + (j + 1) % 4; ix.push(a, b, a + 4, b, b + 4, a + 4); } }, put = (g, m) => { g.rotateZ(i / n * 2 * Math.PI); g.translate(x, y, z - sr * .3); this.add(m, g); }; for (let k = 0; k < N - 1; k++) quad(k); put(orient(geo(p, ix.slice())), o.mat || 'dark'); ix.length = 0; quad(N - 1); const e = N * 4; ix.push(e, e + 1, e + 2, e, e + 2, e + 3); put(orient(geo(p.slice(), ix)), o.mat || 'tip'); } this.cur = prev;
    const disc = new THREE.Mesh(new THREE.CircleGeometry(R, 40), null); disc.position.z = -sr * .3; disc.userData.disc = 1; g.add(disc); this.props.push({ g, blades, disc, dir: o.rev ? -1 : 1, R }); return this;
  }
  rotor(x, y, z, R, n, c, o = {}) {
    const g = this.group([x, y, z], () => { const t = !!o.tail; if (!t) { this.rod([x, y - (o.mast || .9), z], [x, y + .15, z], R * .016, 'metal'); this.ball(x, y, z, R * .045, R * .02, R * .045, 'dark'); this.rod([x, y - .35, z], [x, y - .25, z], R * .04, 'metal'); } else this.ball(x, y, z, .1, .12, .12, 'metal'); });
    const blades = new THREE.Group(); g.add(blades); const prev = this.cur; this.cur = { g: blades, b: {}, o: [x, y, z] }; this.groups.push(this.cur);
    for (let i = 0; i < n; i++) { const gg = new THREE.BoxGeometry(R * .95, Math.max(.015, c * .09), c, 8, 1, 1), p = gg.attributes.position; gg.translate(R * .525, 0, 0); for (let k = 0; k < p.count; k++) { const r = p.getX(k) / R; p.setY(k, p.getY(k) + (o.tail ? 0 : -r * r * R * .035)); } gg.computeVertexNormals(); if (o.tail) gg.rotateX(Math.PI / 2 - .2); gg.rotateY(i / n * 2 * Math.PI); if (o.tail) gg.rotateZ(Math.PI / 2); gg.translate(x, y, z); this.add('dark', gg); } this.cur = prev;
    const disc = new THREE.Mesh(new THREE.CircleGeometry(R, 48), null); disc.userData.disc = 1; if (o.tail) disc.rotation.y = Math.PI / 2; else disc.rotation.x = -Math.PI / 2; g.add(disc); this.rotors.push({ g, blades, disc, tail: !!o.tail, dir: o.rev ? -1 : 1, R, fix: o.fix }); return this;
  }
  jet(x, y, z, r, o = {}) { // bocal fechado: pétalas por fora, parede interna e fundo opacos; só a chama sai dele
    const n = 18, petals = this.low || o.rect ? 0 : n, sg = this.low ? 14 : n * 4, M = o.mat || 'metal', W = o.w || 1, H = o.h || 1;
    if (o.rect) { // bocal retangular chanfrado, com a chapa de cima mais comprida que a de baixo
      const duto = (pts, mat) => { const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[1], p[0])), 8), q = g.attributes.position; g.rotateY(Math.PI / 8); g.rotateX(Math.PI / 2); for (let i = 0; i < q.count; i++) q.setXYZ(i, q.getX(i) * W, q.getY(i) * H, q.getZ(i) + q.getY(i) * .55 * Math.min(1, Math.max(0, 1 + q.getZ(i) / r))); g.translate(x, y, z); this.add(mat, g); };
      duto([[-r * 2.4, r * .9], [-r * 1.5, r * .97], [-r * .1, r * .97], [0, r * .95], [0, r * .86]], 'paint2'); duto([[0, r * .86], [-r * 1.5, r * .72], [-r * 1.55, .001]], 'nozzle');
      if (!this.low) for (const k of [.75]) duto([[-r * k, r * .96], [-r * k, r * .982], [-r * k + .03, r * .982], [-r * k + .03, r * .96]], 'dark');
    } else { this.lathe([[-r * 1.6, r * 1.04], [-r * .75, r * 1.05], [-r * .7, r * 1.0], [0, r * .86], [.01, r * .8]], x, y, z, M, 'side', sg);
    this.lathe([[.01, r * .8], [-r * .42, r * .7], [-r * .46, .001]], x, y, z, 'nozzle', 'side', sg); } // interior e fundo
    for (let i = 0; i < petals; i++) { const a = (i + .5) / n * 6.2832, c = Math.cos(a), q = Math.sin(a); this.rod([x + c * r * 1.005, y + q * r * 1.005, z - r * .7], [x + c * r * .865, y + q * r * .865, z - .01], r * .035, 'dark', r * .025); }
    if (petals) { for (const k of [.28, .5]) { const g = new THREE.TorusGeometry(r * k, r * .022, 6, 36); g.translate(x, y, z - r * .4); this.add('dark', g); } }
    if (o.ab !== 0) { const L = r * (o.fl || 9), P = [], Q = [], I = [], S = 24, put = (R, zz, u, v) => { const b = P.length / 3; for (let i = 0; i <= S; i++) { const a = i / S * 6.2832; P.push(Math.cos(a) * R * W, Math.sin(a) * R * H, zz); Q.push(u, v); } return b; }, join = (a, b) => { for (let i = 0; i < S; i++) I.push(a + i, a + i + 1, b + i, a + i + 1, b + i + 1, b + i); };
      let pv = -1; for (let k = 0; k <= 10; k++) { const t = k / 10, b = put(r * (.76 - .56 * t), -r * .3 + t * L, 0, t); if (pv >= 0) join(pv, b); pv = b; } // manto
      for (let k = 0; k < 7; k++) { const t = [0, .02, .1, .2, .31, .43, .56][k], c = put(.0001, -r * .3 + t * L, 2, t), b = put(r * (.78 - .56 * t), -r * .3 + t * L, 3, t); join(c, b); } // seções: dão corpo à chama vista de trás
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(Q, 2)); g.setIndex(I); g.computeVertexNormals();
      const m = new THREE.Mesh(g, null); m.position.set(x - this.cur.o[0], y - this.cur.o[1], z - this.cur.o[2]); m.userData.flame = 1; this.cur.g.add(m); this.flames.push(m); } this.exh.push([x, y, z]); return this;
  }
  missil(x, y, z, L = 3, r = .064, k = 1) { // corpo com ogiva, aletas em X e o cabeçote escuro
    this.lathe([[0, 0], [r * .5, r * .5], [r * 2, r * .9], [r * 4, r], [L, r], [L + .01, r * .6]], x, y, z, 'skin', 'side', 24); this.ball(x, y, z + r * .55, r * .56, r * .56, r * .62, 'black'); this.rod([x, y, z + L * .3], [x, y, z + L * .3 + .05], r * 1.02, 'tip'); this.rod([x, y, z + L * .55], [x, y, z + L * .55 + .04], r * 1.02, 'dark');
    for (const [q, c, h] of [[L * .13, L * .07, r * 2.6], [L * .84, L * .15, r * 3.4]]) for (let i = 0; i < 4; i++) { const a = (i + .5) * Math.PI / 2, X = Math.cos(a), Y = Math.sin(a); this.surf([[x + X * r * .8, y + Y * r * .8, z + q, c, .04], [x + X * h * k, y + Y * h * k, z + q + c * .55, c * .45, .04]], { mirror: false, mode: 'side', mat: q < L / 2 ? 'dark' : 'skin' }); } return this;
  }
  pilone(x, y0, y1, z, c) { return this.surf([[x, y0, z, c, .07], [x, y1, z + c * .12, c * .8, .07]], { mirror: false, mode: 'side', mat: 'paint2' }); }
  tanque(x, y, z, L, r, y0) { this.body([[z, .02, .02], [z + L * .06, r * .5, r * .5], [z + L * .2, r * .88, r * .88], [z + L * .36, r, r], [z + L * .62, r, r], [z + L * .85, r * .6, r * .6], [z + L, .03, .03]].map(s => [...s, y, 2, x]), 'paint2'); return this.pilone(x, y0, y + r * .8, z + L * .34, L * .36); }
  gear(x, y, z, len, r, o = {}) {
    const n = o.n || 1, w = o.w || r * .55, fold = o.fold || 'b', rows = o.rows || 1, fix = fold === 'fix'; const G = { x, z, r, y: y - len, len, steer: !!o.steer, fix, main: !o.steer };
    G.g = this.group([x, y, z], () => {
      G.strut = this.group([x, y - len * .55, z], () => { G.wheels = []; this.rod([x, y - len * .5, z], [x, y - len + r, z], r * .13, 'steel'); if (n > 1 || rows > 1) this.box(x, y - len + r, z, (n > 1 ? w * 2.6 : w * .8), r * .25, rows > 1 ? r * 2.15 * (rows - 1) + r * .3 : r * .25, 'metal');
        for (let k = 0; k < rows; k++) for (let i = 0; i < n; i++) { const X = x + (n > 1 ? (i ? 1 : -1) * w * .95 : (o.side || 0)), Z = z + (k - (rows - 1) / 2) * r * 2.15; G.wheels.push(this.group([X, y - len + r, Z], () => { const t = new THREE.TorusGeometry(r * .7, r * .3, this.low ? 6 : 10, this.low ? 12 : 22); t.scale(1, 1, w / (r * .62)); t.rotateY(Math.PI / 2); t.translate(X, y - len + r, Z); this.add('rubber', t); const c = new THREE.CylinderGeometry(r * .55, r * .55, w * .6, 12); c.rotateZ(Math.PI / 2); c.translate(X, y - len + r, Z); this.add('steel', c); for (let q = 0; q < 5; q++) { const a = q / 5 * 6.283; this.box(X, y - len + r + Math.cos(a) * r * .34, Z + Math.sin(a) * r * .34, w * .64, r * .16, r * .16, 'dark'); } })); } });
      if (o.strut !== 0) { this.rod([x, y, z], [x, y - len * .62, z], r * .2, o.smat || 'metal'); if (!fix) this.rod([x, y - .05, z + (fold === 'f' ? -1 : 1) * len * .4], [x, y - len * .5, z], r * .07, 'metal'); }
      if (!this.low && o.strut !== 0) { const b = y - len + r, k = len * .2; this.rod([x, b + k * .15, z + r * .15], [x, b + k * .7, z + r * .75], r * .05, 'metal'); this.rod([x, b + k * .7, z + r * .75], [x, b + k * 1.5, z + r * .2], r * .05, 'metal'); this.rod([x + r * .14, y, z + r * .16], [x + r * .14, b, z + r * .16], r * .025, 'rubber'); if (!fix) { const sx = fold === 'i' ? Math.sign(x || 1) : 0; if (sx) this.box(x + sx * r * .42, y - len * .3, z, .025, len * .56, r * 1.5, 'paint2'); else for (const q of [-1, 1]) this.box(x + q * (n > 1 ? w * 1.1 : r * .5), y - len * .17, z, .02, len * .3, r * 1.9, 'paint2', [0, 0, q * .12]); } }
      if (o.pant) this.body([[z - r * 1.7, .03, .03, y - len + r * 1.05], [z - r * .9, w * .75, r * .8, y - len + r * 1.12], [z + r * .4, w * .7, r * .75, y - len + r * 1.15], [z + r * 2.3, .02, .04, y - len + r * 1.3]].map(s => [...s, 2, x]), 'paint');
    }); G.fold = fold; this.gears.push(G); if (o.steer && !this.low) this.lights.push({ p: [x, y - len * .35, z - r * .4], k: 'land', gear: 1 }); return this;
  }
  // para-brisa de avião grande: dois vidros na frente e dois de cada lado, recortados sobre a curva real do casco
  // y: [peitoril, topo]; x: [meia largura da frente embaixo, em cima]; z: [divisão lateral, fim]; hull: qual corpo
  glazing(hull = 0) {
    const H = this.bodies[hull], z0 = H[0][0], z9 = H[H.length - 1][0], N = this.low ? 2 : 7;
    const F = (x, y, z) => { let i = 0; while (i < H.length - 2 && H[i + 1][0] < z) i++; const a = H[i], b = H[i + 1], t = Math.min(1, Math.max(0, (z - a[0]) / (b[0] - a[0]))), l = k => a[k] + (b[k] - a[k]) * t; return Math.abs(x / l(1)) ** l(4) + Math.abs((y - l(3)) / l(y > l(3) ? 6 : 2)) ** l(4); };
    const zAt = (x, y) => { let a = z0, b = z0; while (b < z9 && F(x, y, b) > 1) b += .05; a = b - .05; for (let i = 0; i < 18; i++) { const m = (a + b) / 2; F(x, y, m) > 1 ? a = m : b = m; } return b; };
    const xAt = (z, y) => { let a = 0, b = 6; for (let i = 0; i < 22; i++) { const m = (a + b) / 2; F(m, y, z) > 1 ? b = m : a = m; } return a; };
    const grow = (q, d) => q.map((p, i) => { const a = q[(i + q.length - 1) % q.length], b = q[(i + 1) % q.length], n = (u, v) => { const l = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1; return [(v[1] - u[1]) / l, -(v[0] - u[0]) / l]; }, A = n(a, p), B = n(p, b), k = d / Math.max(.35, 1 + A[0] * B[0] + A[1] * B[1]); return [p[0] + (A[0] + B[0]) * k, p[1] + (A[1] + B[1]) * k]; });
    const round = q => q.flatMap((p, i) => [q[(i + q.length - 1) % q.length], q[(i + 1) % q.length]].map(o => { const l = Math.hypot(o[0] - p[0], o[1] - p[1]), t = Math.min(.3, .05 / l); return [p[0] + (o[0] - p[0]) * t, p[1] + (o[1] - p[1]) * t]; }));
    const pane = (q, front, s, off, mat) => { const area = q.reduce((v, p, i) => { const n = q[(i + 1) % q.length]; return v + p[0] * n[1] - n[0] * p[1]; }, 0); if (area < 0) q = [...q].reverse(); q = mat === 'tint' ? round(q) : grow(q, .022); const E = q.flatMap((p, i) => { const n = q[(i + 1) % q.length]; const c = Math.ceil(Math.hypot(n[0] - p[0], n[1] - p[1]) / (this.low ? .5 : .09)); return Array.from({ length: c }, (_, k) => [p[0] + (n[0] - p[0]) * k / c, p[1] + (n[1] - p[1]) * k / c]); }), c = [0, 1].map(k => q.reduce((v, p) => v + p[k], 0) / q.length), M = E.length, p = [], ix = [];
      const put = (u, y) => { const x = front ? u : xAt(u, y), z = front ? zAt(u, y) : u, e = .004, g = V(F(x + e, y, z) - F(Math.max(0, x - e), y, z), F(x, y + e, z) - F(x, y - e, z), F(x, y, z + e) - F(x, y, z - e)).normalize(); p.push((x + g.x * off) * s, y + g.y * off, z + g.z * off); };
      put(...c); for (let r = 1; r <= N; r++) for (const v of E) put(c[0] + (v[0] - c[0]) * r / N, c[1] + (v[1] - c[1]) * r / N);
      for (let k = 0; k < M; k++) { const n = (k + 1) % M; ix.push(0, 1 + k, 1 + n); for (let r = 0; r < N - 1; r++) { const a = 1 + r * M + k, b = 1 + r * M + n; ix.push(a, a + M, b, b, a + M, b + M); } } if (s > 0) for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]];
      const g = geo(p, ix); g.computeVertexNormals(); this.add(mat, g); };
    return { zAt, pane: (q, front, s) => { pane(q, front, s, .016, 'dark'); pane(q, front, s, .026, 'tint'); } };
  }
  port(z0, z1, y0, y1, hull) { const { pane } = this.glazing(hull); return this.both(s => pane([[z0, y0], [z1, y0], [z1, y1], [z0, y1]], 0, s)); }
  shield({ y: [yb, yt], x: [xb, xt], z: [za, zb], hull = 0, post = .04, dip = 0 }) {
    const { zAt, pane } = this.glazing(hull), g = post, h = yt - yb; // a lateral começa na mesma curva em que a da frente termina
    const A = [[g / 2, yb], [xb, yb], [xt, yt], [g / 2, yt]], B = [[za, yb - dip * .6], [za + h * .1, yt], ...[0, 1, 2, 3, 4, 5, 6].map(k => [zAt(xt + (xb - xt) * k / 6, yt - h * k / 6) + g, yt - h * k / 6])], C = [[za + g, yb - dip * .6], [zb - h * .06, yb - dip], [zb, yb - dip + h * .3], [zb - h * .5, yt], [za + g + h * .1, yt]];
    for (const s of [-1, 1]) { for (const [q, f] of [[A, 1], [B, 0], [C, 0]]) pane(q, f, s);
      if (!this.low) { const w = (x, y) => [x * s, y + .03, zAt(x, y) - .03]; this.rod(w(xb * .8, yb - .05), w(xb * .3, yb + h * .12), .012, 'black'); } }
  }
  canopy(secs, o = {}) {
    if (this.spec.kind === 'heli') secs = this.bico(secs);
    const shell = loft(secs, this.seg, this.sub), dome = shell.userData.rings; this.add(o.mat || 'glass', shell, 'side'); const crew = o.crew || [];
    const up = (S, z, x) => { if (z < S[0][0] || z > S[S.length - 1][0]) return -9; let i = 1; while (S[i][0] < z) i++; const a = S[i - 1], b = S[i], t = (z - a[0]) / (b[0] - a[0] || 1), f = (k, d = 0) => lerp(a[k] || d, b[k] || d, t), q = Math.abs(x - f(5)) / Math.max(.001, f(1)), n = f(4, 2); return q >= 1 ? -9 : f(3) + f(2) * (1 - q ** n) ** (1 / n); }, hull = (z, x) => Math.max(...this.bodies.map(S => up(S, z, x)));
    if (o.pit !== 0 && !this.low && this.bodies.length) { // forro que acompanha a fuselagem, moldura, painel
      const z0 = secs[0][0], z1 = secs[secs.length - 1][0], cx = secs[0][5] || 0, N = 22, K = 8, p = [], ix = [], rim = [[], []]; let rows = 0;
      for (let i = 0; i <= N; i++) { const z = lerp(z0, z1, i / N); let w = 0; for (let q = 0; q < 40; q++) { const x = q / 40 * 1.1; if (up(dome, z, cx + x) > hull(z, cx + x) + .015) w = x; } if (w < .03) { if (rows) break; continue; } for (let j = 0; j <= K; j++) { const x = cx + (j / K * 2 - 1) * w; p.push(x, Math.max(hull(z, x), up(dome, z, x) - .5) + .028, z); } rim[0].push(p.slice(-3)); rim[1].push(p.slice(-3 * (K + 1), -3 * K)); rows++; }
      for (let i = 0; i < rows - 1; i++) for (let j = 0; j < K; j++) { const a = i * (K + 1) + j; ix.push(a, a + K + 1, a + 1, a + 1, a + K + 1, a + K + 2); }
      if (rows > 1) { const g = geo(p, ix); g.computeVertexNormals(); this.add('pit', g); for (const r of rim) for (let i = 1; i < r.length; i++) this.rod(r[i - 1], r[i], .017, 'dark'); }
      for (const [x, , z, s = 1] of crew) { const Z = z - .6 * s, h = hull(Z, cx), t = up(dome, Z, cx); if (t > h + .08) this.ball(cx, h + .01, Z, Math.min(.42, secs[1][1] * .75), Math.min(.16, (t - h) * .55), .17, 'dark'); }
    } else if (o.pit !== 0) this.body(secs.map(s => [s[0] + (s[0] < secs[1][0] ? .15 : -.02), s[1] * .8, s[2] * .3, s[3] - s[2] * .02, 2.6, s[5] || 0]), 'pit');
    for (const [x, y, z, s = 1] of crew) this.pilot(x, Math.min(y, Math.max(up(dome, z, x), up(dome, z, 0) - .1) - .21 * s), z, s);
    for (const f of o.frames || []) { const g = new THREE.TorusGeometry(1, .03, 5, 24); const i = secs.findIndex(s => s[0] > f), a = secs[Math.max(0, i - 1)], b = secs[i], t = (f - a[0]) / (b[0] - a[0]); g.scale(lerp(a[1], b[1], t), lerp(a[2], b[2], t), 1); g.translate(0, lerp(a[3], b[3], t), f); this.add('dark', g); } return this;
  }
  pilot(x, y, z, s = 1) { if (this.low) return this; this.ball(x, y, z, .135 * s, .15 * s, .15 * s, 'skin'); this.ball(x, y + .01 * s, z - .05 * s, .12 * s, .075 * s, .12 * s, 'tint'); this.ball(x, y - .36 * s, z + .04 * s, .24 * s, .26 * s, .16 * s, 'suit'); this.box(x, y - .3 * s, z + .22 * s, .4 * s, .72 * s, .1 * s, 'seat', [-.12, 0, 0]); this.box(x, y, z + .2 * s, .22 * s, .2 * s, .08 * s, 'seat'); return this; }
  // peças pequenas que dão escala: antenas, pitots, descarregadores de estática, escape da APU, limpadores
  details() {
    const L = this.bodies.length && this.bodies.reduce((a, b) => b[b.length - 1][0] - b[0][0] > a[a.length - 1][0] - a[0][0] ? b : a), sp = this.spec; if (!L || sp.id === 'bis14') return; const z0 = L[0][0], len = L[L.length - 1][0] - z0;
    const at = z => { let i = 1; while (i < L.length - 1 && L[i][0] < z) i++; const a = L[i - 1], b = L[i], t = clamp((z - a[0]) / (b[0] - a[0]), 0, 1); return [0, 1, 2, 3, 6].map(k => lerp(a[k] || 0, b[k] || 0, t)); };
    const blade = (f, up, h) => { const z = z0 + len * f, s = at(z), y = s[3] + up * (s[up > 0 ? 4 : 2] - .03); this.surf([[0, y, z, h * .75, .12], [0, y + up * h, z + h * .4, h * .4, .1]], { mirror: false, mode: 'side', mat: 'dark' }); };
    const big = sp.role === 'heavy', fic = sp.cat === 'ficcao', k = clamp(len / 45, .16, .42);
    if (!sp.glide && !fic) { blade(big ? .24 : .58, 1, k); if (big) { blade(.42, 1, k); blade(.6, 1, k * .8); blade(.33, -1, k); blade(.55, -1, k); } else if (sp.kind === 'plane') blade(.5, -1, k * .8); }
    if (big) { for (const q of [-1, 1]) for (const dy of [-.12, -.3]) { const z = z0 + len * .052, s = at(z), y = s[3] + dy * s[2], x = q * s[1] * Math.sqrt(1 - dy * dy); this.rod([x, y, z], [x + q * .14, y, z - .02], .016, 'steel'); this.rod([x + q * .14, y, z + .05], [x + q * .14, y, z - .24], .013, 'steel', .007); } const e = L[L.length - 1]; this.lathe([[-.25, .17], [.06, .13], [.05, .09], [-.2, .08]], 0, e[3], e[0], 'metal'); }
    else if (sp.kind === 'plane' && !sp.ab && !sp.ram && !fic) { const w = this.surfs.find(s => s.mode === 'top'); if (w) { const a = w.st[0], b = w.st[w.st.length - 1], p = [0, 1, 2, 3].map(i => lerp(a[i], b[i], .62)); this.rod([-p[0], p[1] - .04, p[2] + p[3] * .2], [-p[0], p[1] - .17, p[2] + p[3] * .17], .011, 'metal'); this.rod([-p[0], p[1] - .17, p[2] + p[3] * .2], [-p[0], p[1] - .17, p[2] - .12], .01, 'steel', .006); } }
    if (!sp.glide && !fic && sp.kind !== 'heli' && len > 12) for (const w of this.surfs) { if (w.mode === 'side' || w.st.length < 2) continue; const b = w.st[w.st.length - 1], a = w.st[w.st.length - 2]; for (const t of [.97, .9, .83]) { const p = [0, 1, 2, 3].map(i => lerp(a[i], b[i], t)); for (const q of w.mode === 'top' ? [-1, 1] : [1]) this.rod([p[0] * q, p[1], p[2] + p[3] * .985], [p[0] * q, p[1] - .015, p[2] + p[3] + k * .55], .006, 'dark', .003); } }
  }
  light(k, x, y, z) { this.lights.push({ k, p: [x, y, z] }); return this; }

  finish(livery, opt) {
    if (!this.low && !opt.bare) this.details();
    const box = {}; for (const G of this.groups) for (const g of G.b.paint || []) { const m = g.userData.mode || 'side', o = g.userData.o; g.computeBoundingBox(); const b = box[m] ||= new THREE.Box3(); const c = g.boundingBox.clone(); if (o !== this.groups[0].o) c.translate(V(...o)); b.union(c); }
    this.box = box; const X = this.box.all = new THREE.Box3(); for (const k of ['side', 'top', 'fin']) if (box[k]) X.union(box[k]);
    if (X.isEmpty()) for (const G of this.groups) for (const k of ['silk', 'bamboo']) for (const g of G.b[k] || []) { g.computeBoundingBox(); X.union(G === this.groups[0] ? g.boundingBox : g.boundingBox.clone().translate(V(...g.userData.o))); }
    if (!this.gears.length) for (const g of this.groups[0].b.dark || []) { g.computeBoundingBox(); X.min.y = Math.min(X.min.y, g.boundingBox.min.y); } // esquis
    const [cy, cz] = this.cg;
    if (!opt.bare) {
      const sm = sharedMats(), parts = [], mov = new Set([...this.gears, ...this.props, ...this.rotors].map(q => q.g)), moves = g => { for (; g; g = g.parent) if (mov.has(g)) return true; return false; }; this.setLivery(livery, opt.paint);
      for (const G of this.groups) for (const [k, list] of Object.entries(G.b)) {
        if (k === 'paint') for (const g of list) this.uv(g); const g = crease(mergeGeometries(list.map(x => { const le = x.userData.le; x.userData = {}; return leadEdge(x.index ? x.toNonIndexed() : x, G === this.groups[0] && k === 'paint', le); }))); parts.push({ g, o: G === this.groups[0] ? [0, 0, 0] : G.o, occ: !moves(G.g) && !['glass', 'gold', 'steel'].includes(k) });
        const m = new THREE.Mesh(g, k === 'paint' ? this.paint : k === 'paint2' ? this.paint2 : sm[k]); if (k === 'hot' && !this.low) m.material = this.hot ||= patch(sm.hot.clone(), aoPatch); m.castShadow = !['glass', 'gold'].includes(k); m.receiveShadow = !this.low; if (!m.castShadow) m.renderOrder = 20; G.g.add(m);
      }
      if (this.low) for (const q of parts) q.g.setAttribute('aAO', new THREE.BufferAttribute(new Float32Array(q.g.attributes.position.count).fill(1), 1)); else { globalThis.HZ_PARTS?.(parts); const b = AOB.get(this.spec.id); let n = 0; for (const q of parts) n += q.g.attributes.position.count; if (b && b.length === n && !globalThis.HZ_JSAO) { let o = 0; for (const q of parts) { const c = q.g.attributes.position.count, A = new Float32Array(c); for (let i = 0; i < c; i++) A[i] = 1 - .8 * Math.max(0, .88 - b[o + i] / 255); o += c; q.g.setAttribute('aAO', new THREE.BufferAttribute(A, 1)); } } else bakeAO(parts, X); }
      this.disc = sm.disc.clone(); patch(this.disc, this.low ? undefined : lateDisc); this.flame = sm.flame.clone(); Object.assign(this.flame.uniforms, { uT: U.uTime, tZ: U.tZ, uRes: U.uRes }); if (this.spec.mach >= 5 && !this.low) { this.sheath = sheath(this.surfs.filter(q => q.mode === 'top').map(q => q.st)); this.root.add(this.sheath); } if (this.spec.flame) this.flame.uniforms.uC.value.set(...this.spec.flame);
      this.root.traverse(o => { if (o.userData.disc) { o.material = this.disc; o.renderOrder = 22; if (!this.low) late(o); } if (o.userData.flame) { o.material = this.flame; o.renderOrder = 23; late(o); o.frustumCulled = false; } });
    }
    for (const c of this.root.children) { c.position.y -= cy; c.position.z -= cz; } const inner = new THREE.Group(); inner.add(...this.root.children); this.root.add(inner); this.inner = inner;
    for (const c of this.ctl) c.p.copy(c.g.position); for (const g of this.gears) { g.p = [g.x, g.y - cy, g.z - cz]; g.base = g.strut.position.y; }
    const sh = p => [p[0], p[1] - cy, p[2] - cz]; this.tips = this.tips.map(sh); this.exh = this.exh.map(sh); this.lights.forEach(l => l.p = sh(l.p)); this.size = X.getSize(V()); this.bmin = X.min.clone().sub(V(0, cy, cz)); this.bmax = X.max.clone().sub(V(0, cy, cz));
    this.radius = this.size.length() / 2; this.rpm = 0; this.spin = 0; this.groups.forEach(G => G.b = null);
  }
  uv(g) { // atlas: lado esq/dir, deriva, asa
    const m = g.userData.mode || 'side', o = g.userData.o === this.groups[0].o ? [0, 0, 0] : g.userData.o, B = this.box[m], s = B.max.clone().sub(B.min), p = g.attributes.position, src = g.index ? g.toNonIndexed() : g; if (src !== g) { for (const k of Object.keys(g.attributes)) g.setAttribute(k, src.attributes[k]); g.setIndex(null); } const q = g.attributes.position, uv = new Float32Array(q.count * 2), e = .006;
    for (let i = 0; i < q.count; i += 3) { const cx = (q.getX(i) + q.getX(i + 1) + q.getX(i + 2)) / 3 + o[0] - (m === 'fin' ? 0 : 0), nx = g.attributes.normal.getX(i) + g.attributes.normal.getX(i + 1) + g.attributes.normal.getX(i + 2), R = m === 'side' ? (Math.abs(cx) > .02 ? cx > 0 : nx > 0) : nx > 0;
      for (let k = i; k < i + 3; k++) { const X = q.getX(k) + o[0], Y = (q.getY(k) + o[1] - B.min.y) / s.y, Z = (q.getZ(k) + o[2] - B.min.z) / s.z; let u, v;
        if (m === 'top') { u = Math.abs(X) / Math.max(B.max.x, .01); v = .75 + e + Z * (.25 - 2 * e); u = e + u * (1 - 2 * e); } else if (m === 'fin') { u = (R ? .5 + e + (1 - Z) * (.5 - 2 * e) : e + Z * (.5 - 2 * e)); v = .5 + e + (1 - Y) * (.25 - 2 * e); } else { u = e + (R ? 1 - Z : Z) * (1 - 2 * e); v = (R ? .25 : 0) + e + (1 - Y) * (.25 - 2 * e); }
        uv[k * 2] = u; uv[k * 2 + 1] = v; } }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex([...Array(q.count).keys()]);
  }
  setLivery(l, shareMat) {
    if (shareMat) { [this.paint, this.paint2] = shareMat; return; }
    // [metal, rugosidade da tinta, verniz, rugosidade do verniz]
    const f = { brilho: [.0, .42, 1, .05], fosco: [0, .74, 0, .5], metal: [.92, .3, 0, .2], cromo: [1, .06, 0, .05], seda: [.05, .46, .35, .3] }[l.finish] || [0, .42, 1, .05];
    this.heatU ||= { value: this.heat = new THREE.Vector4(288, 1, 0, 0) }; this.det ||= D(0, 1, 0, 0); this.det.set(...(l.lona || this.spec.lona ? [TC.trama, .3, .35, .35] : { brilho: [TC.manchas, 2.4, .025, .22], fosco: [TC.manchas, 1.3, .12, .3], metal: [TC.metal, 1.4, .3, .4], cromo: [TC.manchas, 2, .01, .12], seda: [TC.manchas, 1.6, .05, .25] }[l.finish || 'brilho']));
    const mk = () => patch(this.low ? new THREE.MeshStandardMaterial() : new THREE.MeshPhysicalMaterial(), detail(this.det, this.heatU)), px = paintLivery(this, l, this.low ? 512 : 2048, f); this.paint ||= mk(); this.paint2 ||= mk(); this.paint.map?.dispose(); this.paint.bumpMap?.dispose();
    const tex = (c, srgb) => { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }; this.paint.map = tex(px.c, 1); this.paint2.color.set(l.engine || l.base);
    for (const m of [this.paint, this.paint2]) { m.metalness = f[0]; m.roughness = f[1]; if (!this.low) { m.clearcoat = f[2]; m.clearcoatRoughness = f[3]; } m.needsUpdate = true; }
    if (px.d) { const t = tex(px.d), p = this.paint; p.bumpMap = p.roughnessMap = p.metalnessMap = t; p.bumpScale = 1.6; p.roughness = p.metalness = 1; } // R relevo, G rugosidade, B metal
  }
  dispose() { this.root.traverse(o => o.geometry?.dispose()); this.paint?.map?.dispose(); this.paint?.bumpMap?.dispose(); this.paint?.dispose(); this.paint2?.dispose(); this.disc?.dispose(); this.flame?.dispose(); this.sheath?.material.dispose(); }
  // s: ail, elev, rud, flap, gear, spl, thr, rpm(0..1), ab, steer, roll(m), comp[], sweep
  animate(s, dt) {
    const q = new THREE.Quaternion(); for (const c of this.ctl) { let a = 0; switch (c.k) { case 'ail': a = -s.ail * .4 * c.s; break; case 'elev': a = -s.elev * .42; break; case 'flap': a = s.flap * .62; break; case 'flaperon': a = -s.ail * .35 * c.s + s.flap * .35; break; case 'elevon': a = -s.ail * .3 * c.s - s.elev * .35; break; case 'taileron': a = -s.elev * .32 - s.ail * .12 * c.s; break; case 'rud': a = s.rud * .42; break; case 'spl': a = -Math.max(s.spl * .9, Math.max(0, s.ail * c.s) * .35); break; case 'canard': a = s.elev * .35; break; case 'vtail': a = -s.elev * .3 + s.rud * .3 * c.s; break; }
      c.g.quaternion.setFromAxisAngle(c.ax, a * c.mul); if (c.k === 'flap') c.g.position.set(c.p.x, c.p.y - s.flap * c.c * .12, c.p.z + s.flap * c.c * .35); }
    for (const g of this.gears) { const t = g.fix ? 1 : s.gear, e = t * t * (3 - 2 * t), a = (1 - e) * 1.62; g.g.visible = t > .03; if (g.fold === 'f') g.g.rotation.set(a, 0, 0); else if (g.fold === 'b') g.g.rotation.set(-a, 0, 0); else if (g.fold === 'i') g.g.rotation.set(0, 0, g.x < 0 ? a : -a); g.strut.position.y = g.base + (g.comp || 0); if (g.steer) g.strut.rotation.y = -(s.steer || 0) * .6; for (const w of g.wheels) w.rotation.x = -(s.roll / g.r) % 6.2832; }
    this.rpm += (s.rpm - this.rpm) * Math.min(1, dt * .9); this.spin = (this.spin + dt * this.rpm * 60) % 6283; const slow = this.rpm < .28, op = clamp((this.rpm - .12) * 2, 0, .85);
    for (const p of this.props) { p.g.rotation.z = -this.spin * p.dir * (slow ? 1 : .63); p.blades.visible = this.rpm < .3; p.disc.visible = this.rpm > .12; }
    for (const p of this.rotors) { const a = this.spin * p.dir * (p.tail ? .9 : .5); if (p.tail) p.g.rotation.x = a; else { p.g.rotation.order = 'ZXY'; p.g.rotation.set(p.fix ? 0 : -s.elev * .05, a, p.fix ? 0 : -s.ail * .05); } p.blades.visible = true; p.disc.visible = this.rpm > .12; }
    if (this.disc) this.disc.opacity = op * (this.rotors.length ? .5 : .95); for (const f of this.fans) f.rotation.z = this.spin * .7;
    if (this.flame) { const ab = s.ab; this.flame.uniforms.uA.value = ab; this.flame.uniforms.uE.value = .62 / Math.max(.15, this.exposure || .185); for (const f of this.flames) { f.visible = ab > .02; f.scale.set(1, 1, .35 + ab * .65 + Math.sin(U.uTime.value * 70) * .02); } if (this.hot) this.hot.emissiveIntensity = .15 * s.rpm + ab * 6; }
    this.spec.animate?.(this, s, dt);
  }
}
