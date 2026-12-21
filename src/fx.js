// Partículas (fumaça, esteira, poeira, borrifo, fogo) e luzes do avião. Tudo num único Points que anda com o referencial local.
import * as THREE from 'three';
import { U, OCCL, ADD, late } from './atmosphere.js';
const N = 2600;
export class Fx {
  constructor(scene) {
    const g = this.g = new THREE.BufferGeometry(); this.p = new Float32Array(N * 3); this.c = new Float32Array(N * 4); this.s = new Float32Array(N * 2); // tamanho, brilho próprio
    g.setAttribute('position', new THREE.BufferAttribute(this.p, 3)); g.setAttribute('aC', new THREE.BufferAttribute(this.c, 4)); g.setAttribute('aS', new THREE.BufferAttribute(this.s, 2));
    this.v = new Float32Array(N * 3); this.l = new Float32Array(N * 5); this.i = 0; this.acc = {}; // vida, idade, tam0, tam1, alfa
    this.u = { tZ: U.tZ, uRes: U.uRes, uSunCol: U.uSunCol, uSun: U.uSun, uPx: { value: 800 }, uExp: { value: 1 } };
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.u, vertexShader: 'attribute vec4 aC; attribute vec2 aS; varying vec4 vC; varying float vG; uniform float uPx; void main(){ vC=aC; vG=aS.y; vec4 m=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; gl_PointSize=clamp(aS.x*uPx/max(.5,-m.z),0.,700.); if(aC.a<.002) gl_Position=vec4(2.,2.,2.,1.); }', fragmentShader: OCCL + 'varying vec4 vC; varying float vG; uniform vec3 uSunCol,uSun; uniform float uExp; void main(){ occl(); vec2 q=gl_PointCoord*2.-1.; float d=dot(q,q); if(d>1.) discard; float a=(1.-d)*(1.-d)*vC.a; vec3 L=uSunCol*max(uSun.y+.12,0.)*.1+vec3(.02,.025,.035); gl_FragColor=vec4(vG>.5?vC.rgb*vG/uExp:vC.rgb*L*(.75+.25*-q.y),a); }' });
    this.o = new THREE.Points(g, m); this.o.frustumCulled = false; this.o.renderOrder = 60; scene.add(late(this.o));
  }
  add(x, y, z, vx, vy, vz, life, s0, s1, r, g, b, a, glow = 0) { const i = this.i = (this.i + 1) % N; this.p.set([x, y, z], i * 3); this.v.set([vx, vy, vz], i * 3); this.l.set([life, 0, s0, s1, a], i * 5); this.c.set([r, g, b, 0], i * 4); this.s[i * 2 + 1] = glow; }
  // emite proporcional à distância/tempo, sem depender do FPS
  every(key, rate, dt, fn) { let n = (this.acc[key] || 0) + rate * dt; const k = Math.min(40, n | 0); this.acc[key] = n - (n | 0); for (let i = 0; i < k; i++) fn((i + Math.random()) / Math.max(1, k)); }
  update(dt, dx, dy, dz, wind, px, exposure) { // dx,dy,dz: quanto o avião andou neste quadro
    this.u.uPx.value = px; this.u.uExp.value = exposure; const { p, v, l, c, s } = this, f = Math.exp(-dt * 1.6);
    for (let i = 0; i < N; i++) { const q = i * 5; if (l[q] <= 0) continue; const t = (l[q + 1] += dt) / l[q], j = i * 3; if (t >= 1) { l[q] = 0; c[i * 4 + 3] = 0; continue; }
      v[j] = wind[0] + (v[j] - wind[0]) * f; v[j + 1] *= f; v[j + 2] = wind[2] + (v[j + 2] - wind[2]) * f; p[j] += v[j] * dt - dx; p[j + 1] += v[j + 1] * dt - dy; p[j + 2] += v[j + 2] * dt - dz; s[i * 2] = l[q + 2] + (l[q + 3] - l[q + 2]) * Math.sqrt(t); c[i * 4 + 3] = l[q + 4] * Math.min(1, t * 12) * (1 - t) ** 1.4; }
    for (const k of ['position', 'aC', 'aS']) this.g.attributes[k].needsUpdate = true;
  }
  clear() { this.l.fill(0); this.c.fill(0); }
}

// pontos de luz: navegação, anticolisão e pouso
export class Lamps {
  constructor(root, lights, radius) {
    this.k = lights; const n = lights.length, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(lights.flatMap(l => l.p), 3)); this.c = new Float32Array(n * 4); g.setAttribute('aC', new THREE.BufferAttribute(this.c, 4));
    this.u = { tZ: U.tZ, uRes: U.uRes, uPx: { value: 800 }, uExp: { value: 1 } }; this.r = Math.max(.35, radius * .05);
    this.o = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, ...ADD, uniforms: this.u, vertexShader: `attribute vec4 aC; varying vec4 vC; uniform float uPx; void main(){ vC=aC; vec4 m=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; gl_PointSize=clamp(${this.r.toFixed(2)}*aC.a*uPx/max(.5,-m.z),2.5,160.); gl_Position.z+=.00002*gl_Position.w; if(aC.a<.01) gl_Position=vec4(2.,2.,2.,1.); }`, fragmentShader: OCCL + 'varying vec4 vC; uniform float uExp; void main(){ occl(); float d=length(gl_PointCoord*2.-1.); float a=exp(-d*d*9.)+exp(-d*d*60.)*2.; if(d>1.) discard; gl_FragColor=vec4(vC.rgb*a/uExp,1.); }' }));
    this.o.frustumCulled = false; this.o.renderOrder = 61; root.add(late(this.o));
  }
  update(t, on, land, night, px, exposure) {
    this.u.uPx.value = px; this.u.uExp.value = exposure; const C = { red: [1, .05, .03], green: [.05, 1, .25], tail: [1, 1, 1], strobe: [1, 1, 1], beacon: [1, .08, .04], land: [1, .95, .85] }, st = t % 1.25 < .05 || (t % 1.25 > .12 && t % 1.25 < .17), be = t % 1.1 < .12;
    this.k.forEach((l, i) => { const c = C[l.k] || C.tail, a = !on ? 0 : l.k === 'strobe' ? (st ? 1.6 : 0) : l.k === 'beacon' ? (be ? 1.3 : 0) : l.k === 'land' ? (land ? 2 : 0) : .55; this.c.set([c[0], c[1], c[2], a * (.45 + .55 * night)], i * 4); }); this.o.geometry.attributes.aC.needsUpdate = true;
  }
}

// Chuva de verdade: gotas presas ao ar numa caixa que acompanha a câmera, riscadas pela velocidade relativa (borrão do obturador)
const RN = 9000, RB = 38;
export class Rain {
  constructor(scene) {
    const P = new Float32Array(RN * 4 * 3), W = new Float32Array(RN * 4), Q = new Float32Array(RN * 4 * 2), I = new Uint32Array(RN * 6);
    for (let i = 0; i < RN; i++) { const s = [Math.random(), Math.random(), Math.random()], h = Math.random(); for (let v = 0; v < 4; v++) { P.set(s, (i * 4 + v) * 3); W[i * 4 + v] = h; Q.set([v >> 1, (v & 1) * 2 - 1], (i * 4 + v) * 2); } I.set([0, 1, 2, 1, 3, 2].map(x => i * 4 + x), i * 6); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('aW', new THREE.BufferAttribute(W, 1)); g.setAttribute('aQ', new THREE.BufferAttribute(Q, 2)); g.setIndex(new THREE.BufferAttribute(I, 1));
    this.u = { tZ: U.tZ, uRes: U.uRes, uSunCol: U.uSunCol, uSun: U.uSun, uNight: U.uNight, uOff: { value: new THREE.Vector3() }, uS: { value: new THREE.Vector3(0, -.3, 0) }, uA: { value: 0 } };
    this.o = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.u,
      vertexShader: `attribute vec2 aQ; attribute float aW; uniform vec3 uOff, uS; uniform float uA; varying float vA; varying float vT;
void main(){ vec3 s=position.xyz*${RB}.+uOff; vec3 p=mod(s-cameraPosition+${RB / 2}.,${RB}.)-${RB / 2}.+cameraPosition; // gota mais próxima, em volta da câmera
  vec3 q=p-uS*aQ.x; vec3 e=q-cameraPosition; float d=length(e); vec3 w=normalize(cross(uS,e)+vec3(1e-5,0.,0.));
  q+=w*aQ.y*max(.0016,d*.0009); vT=aQ.y; vA=uA*step(aW,uA)*smoothstep(.4,2.5,d)*(1.-smoothstep(${(RB * .3).toFixed(1)},${(RB * .5).toFixed(1)},d))*mix(.25,1.,aQ.x);
  gl_Position=projectionMatrix*viewMatrix*vec4(q,1.); if(vA<.001) gl_Position=vec4(2.,2.,2.,1.); }`,
      fragmentShader: OCCL + `uniform vec3 uSunCol,uSun; uniform float uNight; varying float vA; varying float vT;
void main(){ occl(); vec3 L=uSunCol*max(uSun.y+.15,0.)*.075+vec3(.03,.034,.042)*(1.+uNight*1.5); gl_FragColor=vec4(L,vA*(1.-vT*vT)*.5); }` }));
    this.o.frustumCulled = false; this.o.renderOrder = 59; this.o.visible = false; scene.add(late(this.o));
  }
  // dx..: quanto o avião andou; v: velocidade do avião (m/s); amt: 0..1
  update(dt, dx, dy, dz, wind, v, amt) {
    this.u.uA.value = amt; this.o.visible = amt > .01; if (!this.o.visible) return; const o = this.u.uOff.value, fall = 8.5 + amt * 1.5, m = x => ((x % RB) + RB) % RB;
    o.set(m(o.x + wind[0] * dt - dx), m(o.y - fall * dt - dy), m(o.z + wind[2] * dt - dz));
    const r = this.u.uS.value.set(wind[0] - v.x, -fall - v.y, wind[2] - v.z).multiplyScalar(.022); if (r.length() > 7) r.setLength(7); // obturador de ~1/45 s
  }
}
