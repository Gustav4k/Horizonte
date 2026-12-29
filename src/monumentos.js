// Monumentos do mundo: 101 modelos comprimidos (tools/monumentos.mjs), carregados ao chegar perto e soltos ao se afastar.
import * as THREE from 'three';
import { MeshoptDecoder } from '../node_modules/meshoptimizer/meshopt_decoder_reference.js';
import { local, R, RAD, ecef, basis, distance, invMercY } from './geo.js';
import { patch } from './atmosphere.js';

const PERTO = 30000, SOLTA = 40000;
// no meio da natureza, sobre a água ou com terreno próprio: sem praça desenhada em volta
const SEM_PRACA = new Set('cristo bondinho pontern mac amanha penha ilhafiscal pracinhas santacruz fortecopa pontejk estaiada barra pampulha encantado stonehenge liberdade towerbridge brooklyn goldengate portosydney lincoln hollywood chichen teotihuacan moai partenon gize burjarab itsukushima angkor opera belem londoneye sambodromo lapa bigben'.split(' '));
const PONTES = new Set(['pontern', 'pontejk', 'towerbridge', 'brooklyn', 'goldengate', 'portosydney']);
const TOPO = { cristo: 704 }; // o relevo da internet perde o pico fino
export const material = () => patch(new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }), function monumento(s) {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aC; varying vec4 vC;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vC=vec4(aC.rgb*aC.rgb,aC.a);');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vC;').replace('#include <map_fragment>', 'diffuseColor.rgb=vC.rgb;')
    .replace('#include <opaque_fragment>', `
      if(vC.a>.9) outgoingLight=vC.rgb*(.12+uNight*1.5*(1.-uLate*.5));
      else { float liso=smoothstep(.3,.06,vC.a); if(liso>0.){ vec3 wn=normalize(inverseTransformDirection(normal,viewMatrix)), vd=normalize(vRel), rf=reflect(vd,wn); rf.y=abs(rf.y)+.02; outgoingLight=mix(outgoingLight,skyLut(normalize(rf)).rgb,liso*(.12+.7*pow(1.-clamp(-dot(vd,wn),0.,1.),4.))); }
        outgoingLight+=vC.rgb*uNight*(1.-uLate*.7)*vec3(1.,.72,.42)*.10; }
      #include <opaque_fragment>`);
});
export function abre(buf) { // arquivo -> [geometria próxima, geometria distante]
  const n = new DataView(buf).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))); let o = 4 + n;
  const [q, nn, c, a, b] = h.s.map(([k, s, m, len]) => { const t = new Uint8Array(k * s); MeshoptDecoder.decodeGltfBuffer(t, k, s, new Uint8Array(buf, o, len), m); o += len; return t; });
  const u = new Uint16Array(q.buffer), k = u.length / 4, p = new Float32Array(k * 3); for (let i = 0; i < k; i++) for (let j = 0; j < 3; j++) p[i * 3 + j] = h.lo[j] + u[i * 4 + j] / 65535 * (h.hi[j] - h.lo[j]);
  const P = new THREE.BufferAttribute(p, 3), N = new THREE.BufferAttribute(new Int8Array(nn.buffer), 4, true), C = new THREE.BufferAttribute(c, 4, true);
  return [a, b].map(i => { const g = new THREE.BufferGeometry(); g.setAttribute('position', P); g.setAttribute('normal', N); g.setAttribute('aC', C); g.setIndex(new THREE.BufferAttribute(new Uint32Array(i.buffer), 1)); return g; });
}
export class Monumentos {
  constructor(root, world) { this.root = root; this.w = world; this.L = []; this.troca = 5000; this.m = material(); this.ray = new THREE.Raycaster(); }
  async init() {
    await MeshoptDecoder.ready;
    this.L = (await (await local('data/monumentos/lista.json')).json()).map(([id, nome, la, lo, rumo, x0, x1, z0, z1, h]) => {
      const lat = la * RAD, lon = lo * RAD, t = (90 - rumo) * RAD, c = Math.cos(t), s = Math.sin(t), E = basis(lat, lon), B = E.slice(); // gira o leste até o rumo da frente
      for (let i = 0; i < 3; i++) { B[i] = E[i] * c - E[6 + i] * s; B[6 + i] = E[i] * s + E[6 + i] * c; }
      return { id, nome, lat, lon, c, s, B, x0, x1, z0, z1, h };
    });
    this.P = []; this.w.praca = (la, lo) => this.P.some(m => { const [x, z] = this.local(m, la, lo); return this.dentro(m, x, z) < 62; });
    this.w.ponte = n => this.ponte(n);
  }
  ponte(n) { // para o tile n: função que diz se o pixel está sob uma ponte
    const L = this.L.filter(m => PONTES.has(m.id) && distance(m.lat, m.lon, n.lat, n.lon) < n.size + 8000); if (!L.length) return;
    return (x, y) => { const lat = invMercY((n.y + (y + .5) / 256) * n.s), lon = (n.x + (x + .5) / 256) * n.s * 2 * Math.PI - Math.PI;
      for (const m of L) { const [a, b] = this.local(m, lat, lon), g = m.x1 - m.x0 > m.z1 - m.z0, f = 25; if (a < m.x0 - f || a > m.x1 + f || b < m.z0 - f || b > m.z1 + f) continue; const k = Math.ceil((((g ? m.z1 - m.z0 : m.x1 - m.x0) / 2 + 70) / n.size) * 256); return g ? [Math.round(m.s * k), Math.round(m.c * k)] : [Math.round(m.c * k), Math.round(-m.s * k)]; } };
  }
  local(m, lat, lon) { const e = (lon - m.lon) * Math.cos(m.lat) * R, z = -(lat - m.lat) * R; return [e * m.c - z * m.s, e * m.s + z * m.c]; }
  dentro(m, x, z) { return Math.hypot(Math.max(Math.abs(x - (m.x0 + m.x1) / 2) - (m.x1 - m.x0) / 2, 0), Math.max(Math.abs(z - (m.z0 + m.z1) / 2) - (m.z1 - m.z0) / 2, 0)); } // distância até a caixa
  canteiro(lat, lon) { for (const m of this.L) { if (Math.abs(m.lat - lat) > .002 || SEM_PRACA.has(m.id)) continue; const [x, z] = this.local(m, lat, lon), d = this.dentro(m, x, z), a = Math.abs(x - (m.x0 + m.x1) / 2), b = Math.abs(z - (m.z0 + m.z1) / 2); if (d > 24 && d < 40 && a > 6 && b > 6) return true; } return false; }
  ocupa(lat, lon, f = 74) { for (const m of this.L) { if (Math.abs(m.lat - lat) > .002) continue; const [x, z] = this.local(m, lat, lon); if (x > m.x0 - f && x < m.x1 + f && z > m.z0 - f && z < m.z1 + f) return true; } return false; }
  chao(m) { // no plano assenta no ponto mais baixo; no alto de um morro vale o topo
    if (TOPO[m.id]) return TOPO[m.id]; const k = Math.cos(m.lat), H = [[0, 0], [m.x0, m.z0], [m.x1, m.z0], [m.x0, m.z1], [m.x1, m.z1]].map(([x, z]) => { const e = x * m.c + z * m.s, s = -x * m.s + z * m.c; return this.w.terrain(m.lat - s / R, m.lon + e / R / k); }), b = Math.min(...H);
    return Math.max(0, H[0] - b > 12 || m.x1 - m.x0 > 600 || m.z1 - m.z0 > 600 ? H[0] : b);
  }
  async carrega(m) {
    m.st = 1;
    try { m.g = abre(await (await fetch(`data/monumentos/${m.id}.bin`)).arrayBuffer()); m.o = new THREE.Mesh(m.g[1], this.m); m.o.matrixAutoUpdate = m.o.matrixWorldAutoUpdate = false; m.o.castShadow = m.o.receiveShadow = true; this.root.add(m.o); m.st = 2; }
    catch (e) { console.warn('monumento', m.id, e); m.st = 3; }
  }
  update(lat, lon) {
    this.P.length = 0; const pr = this.w.constructor.pracas.value;
    for (const m of this.L) {
      const d = distance(lat, lon, m.lat, m.lon);
      if (d > SOLTA && m.st === 2) { this.root.remove(m.o); m.g.forEach(g => g.dispose()); m.o = m.g = null; m.st = 0; }
      if (d < PERTO && !m.st) this.carrega(m);
      if (m.st !== 2) continue;
      m.o.geometry = m.g[d < this.troca ? 0 : 1]; const z = this.w.detailReady(m.lat, m.lon); if (z !== m.z) { m.z = z; m.y = this.chao(m); } this.w.place(m.o, ecef(m.lat, m.lon, m.y), m.B);
      if (d < 9000 && !SEM_PRACA.has(m.id)) { m.d = d; this.P.push(m); }
    }
    this.P.sort((a, b) => a.d - b.d).splice(8); for (let i = 0; i < 8; i++) { const m = this.P[i]; if (!m) { pr[i * 2 + 1].z = 0; continue; } const e = m.o.matrixWorld.elements; pr[i * 2].set(e[12], e[14], m.c, m.s); pr[i * 2 + 1].set((m.x0 + m.x1) / 2, (m.z0 + m.z1) / 2, (m.x1 - m.x0) / 2, (m.z1 - m.z0) / 2); }
  }
  bate(lat, lon, alt) { // o avião atravessou alguma parede desde o último quadro?
    let r = false;
    for (const m of this.L) { if (m.st !== 2) continue; const [x, z] = this.local(m, lat, lon), p = new THREE.Vector3(x, alt - m.y, z), a = m.p; m.p = p;
      if (!a || x < m.x0 - 9 || x > m.x1 + 9 || z < m.z0 - 9 || z > m.z1 + 9 || p.y > m.h + 9) continue; const d = p.clone().sub(a), l = d.length(); if (l < .01 || l > 400) continue;
      this.ray.set(a, d.divideScalar(l)); this.ray.far = l; const o = this.raio ||= new THREE.Mesh(undefined, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); o.geometry = m.g[1]; if (this.ray.intersectObject(o).length) r = true; }
    return r;
  }
}
