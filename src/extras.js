// Vida em volta: aviões parados e em voo, térmicas com urubus, anéis e alvos dos desafios.
import * as THREE from 'three';
import { Model } from './model.js';
import { byId } from './fleet.js';
import { R, hash, smooth, clamp, destination } from './geo.js';
const rel = (k, lat, lon, alt, out) => { const x = (lon - k.lon) * Math.cos(k.lat) * R, z = -(lat - k.lat) * R; return out.set(x, alt - k.alt - (x * x + z * z) / (2 * R), z); };
export { rel };

export class Traffic {
  constructor(scene, world) { this.w = world; this.scene = scene; this.lib = new Map(); this.fly = []; }
  get(id) { let m = this.lib.get(id); if (!m) { const s = byId(id); m = new Model(s, s.liv, { low: true }); m.animate({ ail: 0, elev: 0, rud: 0, flap: 0, gear: 1, spl: 0, rpm: 0, ab: 0, steer: 0, roll: 0, sweep: 0 }, 0); m.root.traverse(o => o.userData.shared = true); this.lib.set(id, m); } return m; }
  // pátio: uma instância por peça, para dezenas de aviões custarem poucos desenhos. list: [{big, seed, x, y, z, yaw}]
  parked(list) {
    const by = new Map(), out = [], M = new THREE.Matrix4(), N = new THREE.Matrix4(); for (const p of list) { if (hash(p.seed, 5) > .78) continue; const L = p.big ? ['a320', 'b777', 'e195', 'b787', 'a320'] : ['kingair', 'phenom', 'c172', 'atr'], id = L[hash(p.seed, 2) * L.length | 0]; if (!by.has(id)) by.set(id, []); by.get(id).push(p); }
    for (const [id, ps] of by) { const m = this.get(id), lift = -Math.min(...m.gears.map(q => q.p[1])); m.root.updateMatrixWorld(true); const inv = m.root.matrixWorld.clone().invert(); m.root.traverseVisible(o => { if (!o.isMesh || o.isInstancedMesh) return; const I = new THREE.InstancedMesh(o.geometry, o.material, ps.length); N.multiplyMatrices(inv, o.matrixWorld); ps.forEach((p, i) => I.setMatrixAt(i, M.makeRotationY(p.yaw).setPosition(p.x, p.y + lift, p.z).multiply(N))); I.castShadow = false; I.receiveShadow = true; I.renderOrder = o.renderOrder; I.userData.shared = true; I.matrixAutoUpdate = false; out.push(I); }); }
    return out;
  }
  // três aviões de linha cruzando a região
  update(dt, k, on) {
    if (!this.fly.length) for (const id of ['a320', 'e195', 'atr']) { const m = this.get(id), o = m.root.clone(); o.traverse(q => { q.userData = {}; }); o.visible = false; this.scene.add(o); this.fly.push({ o, id, r: 1e9 }); }
    this.fly.forEach((p, i) => { if (!on) { p.o.visible = false; p.r = 1e9; return; }
      if (p.r > 42000) { const a = Math.random() * 6.283, d = destination(k.lat, k.lon, a, 9000 + i * 8000 + Math.random() * 6000); p.lat = d[0]; p.lon = d[1]; p.hdg = a + Math.PI + (Math.random() - .5) * 1.6; p.alt = Math.max(1400, this.w.terrain(d[0], d[1]) + 1200) + 900 * i + Math.random() * 500; p.v = p.id === 'atr' ? 130 : 190; p.o.rotation.set(0, -p.hdg, 0, 'YXZ'); p.o.visible = true; }
      p.lat += Math.cos(p.hdg) * p.v * dt / R; p.lon += Math.sin(p.hdg) * p.v * dt / R / Math.cos(p.lat); rel(k, p.lat, p.lon, p.alt, p.o.position); p.r = p.o.position.length(); });
  }
}

// térmicas numa grade fixa da Terra: o mesmo lugar sempre sobe
const CELL = 2600;
export function thermal(lat, lon, agl, sunY, cover) { // m/s para cima
  if (sunY < .15 || agl > 2600) return 0; const c = Math.cos(lat), y = lat * R / CELL, j0 = Math.floor(y); let w = 0;
  for (let j = j0 - 1; j <= j0 + 1; j++) { const cj = Math.cos(j * CELL / R), x = lon * cj * R / CELL, i0 = Math.floor(x); for (let i = i0 - 1; i <= i0 + 1; i++) { const t = spot(i, j); if (!t) continue; const d = Math.hypot((x - t.x) * CELL * c / cj, (y - t.y) * CELL) / t.r; if (d < 2.2) w += t.s * (Math.exp(-d * d * 1.6) * 1.25 - .22 * Math.exp(-((d - 1.5) ** 2) * 5)); } }
  return w * smooth(.15, .6, sunY) * (1 - clamp(cover - .55, 0, .45) * 1.8) * smooth(20, 160, agl) * (1 - smooth(1500, 2600, agl));
}
export const spot = (i, j) => hash(i, j, 31) > .72 ? null : { x: i + .2 + hash(i, j, 32) * .6, y: j + .2 + hash(i, j, 33) * .6, r: 230 + hash(i, j, 34) * 240, s: 2 + hash(i, j, 35) * 3.4 };
export class Birds { // urubus mostram o miolo da térmica
  constructor(scene) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -.35, -1.1, .18, .1, 0, 0, .35, 0, 0, -.35, 0, 0, .35, 1.1, .18, .1], 3)); g.computeVertexNormals(); this.o = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: 0x0b0a09, side: THREE.DoubleSide }), 40); this.o.frustumCulled = false; this.o.count = 0; scene.add(this.o); this.M = new THREE.Matrix4(); this.Q = new THREE.Quaternion(); this.E = new THREE.Euler(0, 0, 0, 'YXZ'); this.p = new THREE.Vector3(); this.S = new THREE.Vector3(1, 1, 1); }
  update(t, k, ground, sunY) {
    if (sunY < .15 || k.agl > 2600) { this.o.count = 0; return; } let n = 0; const y = k.lat * R / CELL, j0 = Math.floor(y);
    for (let j = j0 - 1; j <= j0 + 1; j++) { const cj = Math.cos(j * CELL / R), x = k.lon * cj * R / CELL, i0 = Math.floor(x); for (let i = i0 - 1; i <= i0 + 1; i++) { const s = spot(i, j); if (!s) continue; const la = s.y * CELL / R, lo = s.x * CELL / R / cj; for (let b = 0; b < 4 && n < 40; b++) { const a = t * .32 + b * 1.7 + i, r = 45 + b * 16; rel(k, la, lo, ground(la, lo) + 220 + hash(i, j, 40) * 500 + b * 28 + Math.sin(t * .1 + b) * 20, this.p); this.p.x += Math.cos(a) * r; this.p.z += Math.sin(a) * r; this.M.compose(this.p, this.Q.setFromEuler(this.E.set(0, -a - Math.PI, -.35)), this.S); this.o.setMatrixAt(n++, this.M); } } }
    this.o.count = n; this.o.instanceMatrix.needsUpdate = true;
  }
}

export class Rings { // anéis em sequência; alvo no chão para helicópteros
  constructor(scene) { this.g = new THREE.Group(); scene.add(this.g); this.list = []; this.i = 0; this.p = new THREE.Vector3(); this.prev = new THREE.Vector3(); }
  clear() { for (const r of this.list) { this.g.remove(r.o); r.o.geometry.dispose(); r.o.material.dispose(); } this.list = []; this.i = 0; }
  // pts: [lat, lon, alt, raio] em radianos e metros; ground = alvo plano
  set(pts, ground) { this.clear(); pts.forEach((p, i) => { const n = pts[i + 1] || p, b = pts[i - 1] || p, h = Math.atan2((n[1] - b[1]) * Math.cos(p[0]), n[0] - b[0]), o = new THREE.Mesh(new THREE.TorusGeometry(p[3], Math.max(.4, p[3] * .055), 10, 48), new THREE.MeshBasicMaterial()); if (ground) o.rotation.x = Math.PI / 2; else o.rotation.y = -h; this.g.add(o); this.list.push({ lat: p[0], lon: p[1], alt: p[2], r: p[3], o, h }); }); this.prev.set(0, 0, 0); this.has = false; this.ground = ground; }
  get next() { return this.list[this.i]; }
  update(k, exposure, t) { // devolve true ao atravessar o anel da vez
    let hit = false; this.list.forEach((r, i) => { rel(k, r.lat, r.lon, r.alt, r.o.position); r.o.visible = i >= this.i && i < this.i + 4; const a = i === this.i; r.o.material.color.setRGB(1, a ? .36 : .8, a ? .06 : .62).multiplyScalar((a ? 1.1 + .3 * Math.sin(t * 5) : .35) / exposure); });
    const n = this.next; if (n && !this.ground) { const p = n.o.position, s = Math.sin(n.h), c = Math.cos(n.h), d = p.x * s - p.z * c; if (this.has && this.d0 > 0 && d <= 0 && p.length() < n.r * 1.25 + k.b * .2) hit = true; this.d0 = d; this.has = true; if (hit) { this.i++; this.has = false; } } return hit;
  }
}
