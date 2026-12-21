// Barreira do som: cone de vapor, onda de choque, estrondo duplo (onda N) e aquecimento do casco.
import * as THREE from 'three';
import { U, OCCL, ADD, late } from './atmosphere.js';
import { smooth } from './geo.js';

// Temperatura da pele (K) na borda de ataque: calor de estagnação (Sutton-Graves) contra o que a pele irradia.
export function skinTemp(A, V, M) {
  const Tr = A.T * (1 + .18 * M * M), q = 1.74e-4 * Math.sqrt(A.rho / .05) * V ** 3; let lo = A.T, hi = Tr;
  for (let i = 0; i < 24; i++) { const t = (lo + hi) / 2; if (q * (1 - t / Tr) > 4.8e-8 * (t ** 4 - A.T ** 4)) lo = t; else hi = t; } return lo;
}
// O cone de Mach já passou por quem está parado em p (posição relativa ao avião)?
export function insideCone(p, v, M) { if (M <= 1) return true; const V = Math.hypot(v.x, v.y, v.z), b = -(p.x * v.x + p.y * v.y + p.z * v.z) / V, l2 = p.x * p.x + p.y * p.y + p.z * p.z - b * b; return b > 0 && b * b > l2 * (M * M - 1); }

const FOG = OCCL + `varying vec2 q; varying vec3 vN,vP,vO; uniform float uA,uT; uniform vec3 uSunCol,uSun;
float h1(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y); }
vec3 lit(){ float l=dot(uSunCol,vec3(.33)); return mix(uSunCol,vec3(l),.55)*max(uSun.y+.2,0.)*.2+vec3(.03,.035,.045); }
float fb(vec2 p){ return ns(p)*.55+ns(p*2.3+7.)*.3+ns(p*5.1+3.)*.15; }`;
const VS = 'varying vec2 q; varying vec3 vN,vP,vO; void main(){ q=uv; vO=position; vec4 m=modelViewMatrix*vec4(position,1.); vN=normalize(normalMatrix*normal); vP=m.xyz; gl_Position=projectionMatrix*m; }';
const mat = (u, fs) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { tZ: U.tZ, uRes: U.uRes, uA: { value: 0 }, uT: U.uTime, uSunCol: U.uSunCol, uSun: U.uSun, ...u }, vertexShader: VS, fragmentShader: FOG + fs });

export class Sonic {
  constructor(scene) {
    // nuvem de vapor em disco (foto do F-22): larga e achatada na altura das asas, passa bem além das pontas
    const hull = [new THREE.Vector2(0, -.06), new THREE.Vector2(1.1, -.06), new THREE.Vector2(1.1, 1.06), new THREE.Vector2(0, 1.06)]; // caixa fechada: todo raio sai por uma face de trás
    const hg = new THREE.LatheGeometry(hull, 40).rotateX(Math.PI / 2); // eixo da lateral vira o z do avião: 0 na frente, 1 no choque
    this.cm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: THREE.BackSide, uniforms: { tZ: U.tZ, uRes: U.uRes, uA: { value: 0 }, uT: U.uTime, uSunCol: U.uSunCol, uSun: U.uSun, uInv: { value: new THREE.Matrix4() }, uLen: { value: 1 }, uNight: U.uNight },
      vertexShader: 'varying vec3 vW,vV; varying vec2 vPj; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vec4 v=viewMatrix*w; vV=v.xyz; vPj=vec2(projectionMatrix[2][2],projectionMatrix[3][2]); gl_Position=projectionMatrix*v; }',
      fragmentShader: FOG + `varying vec3 vW,vV; varying vec2 vPj; uniform mat4 uInv; uniform float uLen,uNight;
float n3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); float a=h1(i.xy+i.z*17.),b=h1(i.xy+vec2(1,0)+i.z*17.),c=h1(i.xy+vec2(0,1)+i.z*17.),d=h1(i.xy+vec2(1,1)+i.z*17.),e=h1(i.xy+(i.z+1.)*17.),g=h1(i.xy+vec2(1,0)+(i.z+1.)*17.),h=h1(i.xy+vec2(0,1)+(i.z+1.)*17.),k=h1(i.xy+vec2(1,1)+(i.z+1.)*17.);
  return mix(mix(mix(a,b,f.x),mix(c,d,f.x),f.y),mix(mix(e,g,f.x),mix(h,k,f.x),f.y),f.z); }
float gY; float dens(vec3 w){ vec3 p=(uInv*vec4(w,1.)).xyz; gY=p.y; float k=length(p.xy), z=p.z; if(k>1.05||z<-.06||z>1.05) return 0.;
  float a=atan(p.y,p.x); float n=n3(vec3(cos(a)*2.4,sin(a)*2.4,z*2.-uT*3.))*.5+n3(p*5.+vec3(0.,0.,-uT*6.))*.32+n3(p*13.)*.18, m=n-.5;
  float z0=.18*k*k+.03*m, D=max(.95*sqrt(max(1.-k*k,0.)),.02), q=(z-z0)/D; // disco (foto do F-22): frente nítida, traseira esfumada, borda rasgada
  return smoothstep(-.06,.1,z-z0)*(1.-smoothstep(.3,1.15,q+.3*m))*(1.-smoothstep(.62,1.,k+.26*m))*(.2+.8*smoothstep(.3,.75,n))*1.7; }
void main(){ vec3 e=vW-cameraPosition; float t1=length(e); vec3 rd=e/t1; vec3 dv=normalize(vV);
  float zs=texture2D(tZ,gl_FragCoord.xy/uRes).r; if(zs>0.) t1=min(t1,(vPj.y/(zs+vPj.x))/max(-dv.z,1e-3)); // para no avião ou no chão
  float t0=max(0.,t1-uLen), ds=(t1-t0)/20., T=1.; vec3 C=vec3(0.); float ph=1.+2.6*pow(max(dot(rd,uSun),0.),6.); vec3 L=lit()*1.35*ph*(1.-.8*uNight);
  for(int i=0;i<20;i++){ float t=t0+ds*(float(i)+fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))))); float d=dens(cameraPosition+rd*t)*smoothstep(1.5,9.,t); if(d>.001){ float a=1.-exp(-d*ds*.6); C+=T*a*L*(.72+.28*clamp(gY*1.2+.5,0.,1.)); T*=1.-a; } }
  float A=(1.-T)*uA; if(A<.003) discard; gl_FragColor=vec4(C/max(1.-T,1e-3),A); }` });
    this.cone = new THREE.Mesh(hg, this.cm); this.cone.renderOrder = 58; this.dm = this.cm;
    const disc = r => { const g = new THREE.RingGeometry(r, 1, 72, 1), p = g.attributes.position, u = g.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, Math.atan2(p.getY(i), p.getX(i)) / 6.2832 + .5, (Math.hypot(p.getX(i), p.getY(i)) - r) / (1 - r)); return g; };
    this.rm = mat({}, 'void main(){ occl(); float n=fb(vO.xy*9.+uT*3.); float e=smoothstep(0.,.85,q.y)*(1.-smoothstep(.85,1.,q.y)); gl_FragColor=vec4(lit()*1.3,e*(.5+.5*n)*uA); }');
    this.ring = new THREE.Mesh(disc(.72), this.rm); this.ring.renderOrder = 59; this.p = new THREE.Vector3(); this.t = 9; this.M = 0; this.in = true; this.skin = 288; this.shake = 0; this.amt = 0;
    for (const o of [this.cone, this.ring]) { o.visible = false; o.traverse(x => x.frustumCulled = false); scene.add(late(o)); }
  }
  reset(k) { this.M = k.mach || 0; this.t = 9; this.in = true; this.shake = 0; this.amt = 0; this.skin = 288; }
  // fixed: posição (relativa ao avião) de quem assiste parado, ou null. Devolve 'mach1' | 'sub' | 'boom' | undefined
  update(dt, k, m, A, wet, fixed, moved) {
    const M = k.mach || 0, L = m.size.z, b = Math.min(m.size.x * .5, L * .42), hum = (1 - smooth(7000, 12500, k.alt)) * (.55 + .45 * wet); let ev;
    if (M >= 1 && this.M < 1) { this.M = M; this.t = 0; this.p.set(0, 0, 0); this.shake = 1; ev = 'mach1'; } else if (M < .97 && this.M >= 1) { this.M = M; ev = 'sub'; } else if (this.M < 1) this.M = Math.min(M, .999);
    // o vapor aparece antes de Mach 1 e some logo depois: depende da umidade, não do estrondo
    const a = (M < 1 ? smooth(.925, .985, M) : 1 - smooth(1.03, 1.13, M)) * hum; this.amt += (a - this.amt) * (1 - Math.exp(-dt * 5)); this.cone.visible = this.amt > .01;
    if (this.cone.visible) { const pul = 1 + Math.sin(U.uTime.value * 23) * .02; this.cm.uniforms.uA.value = this.amt; this.cone.quaternion.copy(k.q); const cr = b * 2.3 * pul, cl = cr * .25; this.cone.position.set(0, 0, L * (-.02 + .08 * smooth(.95, 1.1, M))).applyQuaternion(k.q); this.cone.scale.set(cr, cr, cl); this.cone.updateMatrixWorld(); this.cm.uniforms.uInv.value.copy(this.cone.matrixWorld).invert(); this.cm.uniforms.uLen.value = Math.hypot(cr * 2.2, cl * 1.15); }
    this.t += dt; const on = this.t < .9; this.ring.visible = on; if (on) { this.p.sub(moved); this.ring.position.copy(this.p); this.ring.quaternion.copy(k.q); this.ring.scale.setScalar(b + this.t * 150); this.rm.uniforms.uA.value = (1 - this.t / .9) ** 2 * (.25 + .5 * hum); }
    this.shake *= Math.exp(-dt * 3.2);
    if (fixed) { const now = insideCone(fixed, k.v, M); if (now && !this.in && fixed.length() < 9000) { ev = 'boom'; this.shake = Math.min(1, 260 / Math.max(90, fixed.length())); } this.in = now; } else this.in = true;
    const T = skinTemp(A, k.tas || 0, M), f = 1 - Math.exp(-dt * k.warp / (T > this.skin ? 5 : 11)); this.skin += (T - this.skin) * f;
    return ev;
  }
}

// Bainha de plasma: luz violeta colada às bordas de ataque, só acima de ~1.300 °C
export function sheath(surfs) {
  const P = [], Q = [], I = []; for (const S of surfs) for (const s of [1, -1]) for (let i = 1; i < S.length; i++) {
    const a = S[i - 1], b = S[i], dx = b[0] - a[0], dz = b[2] - a[2], l = Math.hypot(dx, dz) || 1, nx = dz / l, nz = -dx / l;
    for (const [ux, uy, uz] of [[nx, 0, nz], [nx * .5, .8, nz * .5], [nx * .5, -.8, nz * .5]]) { const o = P.length / 3; for (const [q, k] of [[a, 0], [b, 0], [a, 1], [b, 1]]) { const w = k * .85 * (q === S[0] ? .25 : q === S[S.length - 1] ? .12 : 1) - .02; P.push((q[0] + ux * w) * s, q[1] + uy * w * .6, q[2] + uz * w); Q.push(q[2], k); } I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(Q, 2)); g.setIndex(I); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, ...ADD, uniforms: { tZ: U.tZ, uRes: U.uRes, uA: { value: 0 }, uT: U.uTime, uSunCol: U.uSunCol, uSun: U.uSun }, vertexShader: VS, fragmentShader: FOG + 'void main(){ occl(); float n=.6+.6*fb(vec2(q.x*1.3-uT*26.,q.y*3.)); float k=1.-q.y; float f=exp(-q.x*.16); vec3 c=mix(vec3(.62,.2,1.),vec3(1.,.42,.75),k*k); gl_FragColor=vec4(c*pow(k,2.4)*n*(.22+f)*uA,1.); }' }));
  m.frustumCulled = false; m.renderOrder = 57; m.visible = false; return late(m);
}
