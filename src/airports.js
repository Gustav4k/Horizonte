// Aeroportos 3D nas coordenadas reais: pistas, luzes, PAPI, terminais; cidade e mata a partir da imagem de satélite; marcos.
import * as THREE from 'three';
import { TC, TC_GLSL, uTc } from './tex.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { R, RAD, clamp, ecef, basis, hash, distance, invMercY } from './geo.js';
import { patch, U } from './atmosphere.js';
import { treeTexture, treeGeo, tree3D, palmGeo, beachGeo, G } from './ground.js';

const paint = (g, c) => { const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([k.r, k.g, k.b], i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
const box = (w, h, d, x, y, z, c, ry = 0) => { const g = new THREE.BoxGeometry(w, h, d); g.deleteAttribute('uv'); g.rotateY(ry); g.translate(x, y, z); return paint(g, c); };
const cyl = (r1, r2, h, x, y, z, c, s = 12) => { const g = new THREE.CylinderGeometry(r1, r2, h, s); g.deleteAttribute('uv'); g.translate(x, y, z); return paint(g, c); };

// Faixa retangular colada ao chão, acompanhando a curvatura
function strip(x0, x1, z0, z1, y, M, uvS = 8, seg = 1) {
  const p = [], n = [], u = [], ix = [];
  for (let i = 0; i <= seg; i++) { const z = z0 + (z1 - z0) * i / seg; for (const x of [x0, x1]) { const X = M[0] * x + M[1] * z + M[2], Z = M[3] * x + M[4] * z + M[5]; p.push(X, y - (X * X + Z * Z) / (2 * R), Z); n.push(0, 1, 0); u.push(x / uvS, z / uvS); } if (i < seg) { const k = i * 2; ix.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); } }
  const det = M[0] * M[4] - M[1] * M[3]; if ((x1 - x0) * (z1 - z0) * det < 0) for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]];
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix); return g;
}
const DIG = { 0: '111101101101111', 1: '010110010010111', 2: '111001111100111', 3: '111001111001111', 4: '101101111001001', 5: '111100111001111', 6: '111100111101111', 7: '111001001001001', 8: '111101111101111', 9: '111101111001111', L: '100100100100111', R: '110101110101101', C: '111100100100111' };

const WALLS = `vec3 wallC(float r){ float k=floor(r*7.); return k<1.?vec3(.78,.76,.7):k<2.?vec3(.72,.6,.38):k<3.?vec3(.45,.58,.66):k<4.?vec3(.7,.44,.33):k<5.?vec3(.5,.6,.45):k<6.?vec3(.74,.68,.55):vec3(.62,.61,.6); }
vec3 roofC(float r){ float k=fract(r*13.7); return (k<.62?vec3(.42,.15,.075):k<.82?vec3(.27,.1,.06):vec3(.17,.175,.19))*(.8+.4*fract(r*31.)); }`;
const ROOM = /* glsl */`
// janela com cômodo em profundidade (interior mapping): p = ponto na fachada (m), v = direção do olhar no espaço da casa, n = normal
float hw(vec3 p){ return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453); }
vec3 skyline(vec3 rf){ // o vidro reflete o céu e a silhueta da vizinhança
  float az=atan(rf.x,rf.z)*14., h=.05+.16*fract(sin(floor(az)*91.7)*437.5); vec3 c=skyLut(normalize(vec3(rf.x,max(rf.y,.015),rf.z))).rgb; return rf.y<h?mix(c*.28,uSunCol*max(uSun.y,0.)*vec3(.09,.085,.075)+c*.14,.5):c; }
void janela(vec3 p, vec3 v, vec3 n, float sd, out vec3 alb, out vec3 emi){
  bool fx=abs(n.x)>.5; vec3 q=fx?vec3(p.z,p.y,0.):vec3(p.x,p.y,0.), d=fx?vec3(v.z,v.y,-v.x*sign(n.x)):vec3(v.x,v.y,-v.z*sign(n.z)); d.z=max(d.z,.04); // z para dentro
  vec3 S=vec3(3.2,3.,3.6); vec2 id=floor(q.xy/S.xy); vec2 f=q.xy-id*S.xy; float r=hw(vec3(id,sd*50.+n.x*3.+n.z)), r2=fract(r*17.3), r3=fract(r*91.7), r4=fract(r*311.1);
  vec3 o=vec3(f,0.), tt=vec3((d.x>0.?S.x-o.x:-o.x)/(abs(d.x)<1e-4?1e-4:d.x), (d.y>0.?S.y-o.y:-o.y)/(abs(d.y)<1e-4?1e-4:d.y), S.z/d.z); float t=min(tt.x,min(tt.y,tt.z)); vec3 h=o+d*t; // parede, piso ou teto atingido
  vec3 pw=r2<.3?vec3(.62,.55,.44):r2<.55?vec3(.55,.6,.58):r2<.8?vec3(.66,.62,.58):vec3(.58,.45,.4); alb=pw;
  if(t==tt.y) alb=d.y>0.?vec3(.7):mix(vec3(.3,.17,.09),vec3(.4,.25,.14),step(.5,fract(h.x*2.5)))*(abs(h.x-1.6)<1.&&abs(h.z-1.9)<.9?vec3(1.5,.6,.5):vec3(1.));
  else if(t==tt.z){ // fundo: quadro, porta, estante ou sofá
    if(r3<.45){ if(abs(h.x-1.1)<.45&&h.y<2.1) alb=vec3(.28,.17,.1); } else if(h.x>1.6&&h.y<2.2){ alb=vec3(.25,.15,.08); if(fract(h.y*2.2)>.18) alb=mix(vec3(.5,.15,.1),vec3(.1,.25,.4),hw(vec3(floor(h.x*9.),floor(h.y*2.2),r)))*.8; }
    if(abs(h.x-2.1+r3)<.5&&abs(h.y-1.75)<.33&&r3<.45) alb=abs(h.x-2.1+r3)>.44||abs(h.y-1.75)>.27?vec3(.1):mix(vec3(.2,.4,.5),vec3(.7,.5,.25),smoothstep(1.5,1.9,h.y+sin(h.x*9.)*.07)); }
  float zs=1.5+r4*1.2, ts=zs/d.z; vec3 hs=o+d*ts; if(ts<t&&abs(hs.x-1.6)<.95&&hs.y<(abs(hs.x-1.6)>.75?.75:.95)&&hs.y>.1){ alb=mix(vec3(.2,.25,.32),vec3(.45,.3,.2),r3)*(hs.y<.45?.7:1.); h=hs; } // sofá
  float lt=step(mix(.48,.96,uLate),r); vec3 lc=r3>.85?vec3(.45,.65,1.)*(.75+.25*sin(uTime*7.+sin(uTime*3.1)*4.+r*40.)):mix(vec3(1.,.62,.3),vec3(1.,.85,.65),r4); // TV ligada, lâmpada quente ou fria
  float lp=1./(.6+dot(h-vec3(1.6,2.6,1.7),h-vec3(1.6,2.6,1.7))*.42); emi=alb*lc*lp*lt*1.25; if(t==tt.y&&d.y>0.&&length(h.xz-vec2(1.6,1.7))<.28) emi=lc*2.2*lt;
  float dayl=exp(-h.z*.75); alb*=.1+.38*dayl;
  float cw=r4<.35?.34+r3*.5:r4<.7?.22:0., cx=min(f.x,S.x-f.x); // cortina, persiana ou janela livre
  if(cx<cw){ vec3 cc=mix(vec3(.75,.7,.6),r2<.5?vec3(.5,.22,.18):vec3(.35,.45,.5),step(.5,r3))*(.75+.25*sin(f.x*38.)); alb=cc*.5; emi=cc*lc*lt*.3; }
  else if(r4>.82&&f.y>1.35-r3*.8){ float s=step(.3,fract(f.y*14.)); alb=mix(alb,vec3(.62),s*.85); emi=mix(emi,lc*lt*.35,s*.8); }
  else if(r4>.7&&f.y<1.5&&f.y>1.05&&abs(f.x-1.6+r3)<.16+.12*sin(f.y*19.)) { alb=vec3(.06,.2,.05); emi*=.2; } // planta no parapeito
}
vec3 vidro(vec3 col, vec3 vd, vec3 wn, float sd, float sh){ // reflexo do céu, vizinhança e sol, com o vidro levemente ondulado
  vec3 rf=reflect(vd,normalize(wn+(vec3(hw(vec3(sd,1.,2.)),hw(vec3(sd,3.,4.)),hw(vec3(sd,5.,6.)))-.5)*.035)); float fr=.07+.93*pow(1.-clamp(-dot(vd,wn),0.,1.),5.); float g=max(dot(rf,uSun),0.);
  return mix(col,skyline(rf),min(fr,.85))+uSunCol*(pow(g,900.)*3.+pow(g,60.)*.05)*sh*step(0.,uSun.y); }
`;
const VLOC = '\n vVl=transpose(mat3(modelMatrix)*mat3(instanceMatrix))*((modelMatrix*instanceMatrix*vec4(position,1.)).xyz-cameraPosition);';
const NEAR = { uNearC: { value: new THREE.Vector4(0, 0, 0, 0) }, uNearT: { value: 0 } };
const HIDE = (r) => `{ vec3 ic=(modelMatrix*vec4(instanceMatrix[3].xyz,1.)).xyz-uNearC.xyz; if(dot(ic.xz,ic.xz)<${r}*${r}) transformed*=0.; }`;
let tTree, tAsphalt, tFacade, mats;
function materials() {
  if (mats) return mats;
  const c = new OffscreenCanvas(256, 256).getContext('2d'); c.fillStyle = '#7c7873'; c.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 9000; i++) { const v = 90 + hash(i) * 70; c.fillStyle = `rgba(${v},${v - 1},${v - 4},.35)`; c.fillRect(hash(i, 1) * 256, hash(i, 2) * 256, 1 + hash(i, 3) * 2, 1 + hash(i, 4) * 2); }
  tAsphalt = new THREE.CanvasTexture(c.canvas); tAsphalt.wrapS = tAsphalt.wrapT = THREE.RepeatWrapping; tAsphalt.colorSpace = THREE.SRGBColorSpace; tAsphalt.anisotropy = 8;
  // piso com material do TextureCraft: camada, metros por repetição, contraste, relevo
  const P = (o, l, m, k, b) => patch(new THREE.MeshLambertMaterial(o), function piso(s) { s.uniforms.uTc = uTc; s.uniforms.uDet = { value: new THREE.Vector4(l, m, k, b) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vQ;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vQ=position.xz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vQ; uniform vec4 uDet; vec4 dt;' + TC_GLSL).replace('#include <map_fragment>', '#include <map_fragment>\n dt=texture(uTc,vec3(vQ/uDet.y,uDet.x)); diffuseColor.rgb*=(1.+(dt.a-.5)*uDet.z)*(1.+(texture(uTc,vec3(vQ/uDet.y/11.3,uDet.x)).b-.5)*uDet.z*.35);')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n normal=normalize(normal-(viewMatrix*vec4(dt.r-.5,0.,dt.g-.5,0.)).xyz*uDet.w);'); });
  const L = o => patch(new THREE.MeshLambertMaterial(o));
  const pt = new THREE.ShaderMaterial({
    uniforms: { ...U, uScale: { value: 600 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
    vertexShader: `attribute vec4 aL; varying vec3 vC; varying float vK; uniform float uScale,uNight,uTime; void main(){ vec4 m=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; float d=max(1.,-m.z);
      float dir=1.; if(aL.z>.5){ vec3 w=normalize((modelMatrix*vec4(aL.x,0.,aL.y,0.)).xyz); vec3 v=normalize(cameraPosition-(modelMatrix*vec4(position,1.)).xyz); dir=smoothstep(.02,.3,dot(w,v)); }
      float fl=1.; if(aL.w>=0.) fl=smoothstep(.06,.0,abs(fract(uTime*1.6)-aL.w))*3.; 
      float s=uScale*.55/d; gl_PointSize=clamp(s,2.,11.); vK=dir*fl*mix(aL.z>.5?.07:.003,1.6,uNight)*clamp(1.6-d/22000.,0.,1.)*min(1.,s/2.2+.16); vC=color; if(vK<.004) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader: 'varying vec3 vC; varying float vK; void main(){ float r=length(gl_PointCoord-.5)*2.; float a=exp(-r*r*7.)+.25*exp(-r*r*2.)*(1.-r); if(r>1.) discard; gl_FragColor=vec4(vC*a*vK*3.,1.); }'
  });
  const build = new THREE.MeshLambertMaterial({ vertexColors: true });
  patch(build, function facade(s) {
    Object.assign(s.uniforms, NEAR); s.uniforms.uTc = uTc;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP; varying vec3 vNn; uniform vec4 uNearC;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vNn=normal; vP=position;\n#ifdef USE_INSTANCING\n vP*=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz)); vP.xz+=instanceMatrix[3].xz*.37;\n' + HIDE('uNearC.w') + '\n#endif');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP; varying vec3 vNn; float wn, wr;' + WALLS + TC_GLSL).replace('void main() {', ROOM + 'void main() {').replace('#include <color_fragment>', `
#ifdef FACADE_INST
 diffuseColor.rgb=wallC(vColor.r);
#else
 diffuseColor.rgb*=vColor.rgb;
#endif
      float side=step(abs(vNn.y),.5); vec2 q=vec2(abs(vNn.x)>.5?vP.z:vP.x, vP.y)/vec2(3.2,3.3); vec2 f=fract(q); float fade=1.-smoothstep(500.,2200.,length(vRel));
      wn=side*step(.2,f.x)*step(f.x,.8)*step(.28,f.y)*step(f.y,.78)*step(.9,vP.y); float rr=fract(sin(dot(floor(q),vec2(12.9898,78.233)))*43758.5);
      diffuseColor.rgb*=1.+(tcBox(vP/3.2,vNn,6.).a-.5)*.9*fade*side; wr=rr; vec3 gc=mix(vec3(.05,.06,.07),vec3(.34,.3,.25),step(.6,rr)*step(f.x,.2+rr*.5)); diffuseColor.rgb=mix(diffuseColor.rgb*.82,mix(diffuseColor.rgb*1.08,gc,wn),fade);`)
      .replace('#include <opaque_fragment>', 'if(wn*fade>.01) outgoingLight=mix(outgoingLight,vidro(outgoingLight,normalize(vRel),inverseTransformDirection(normal,viewMatrix),wr,1.),wn*fade);\n#include <opaque_fragment>')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=uNight*mix(side*(1.-uLate*.85)*mix(step(mix(.6,.93,uLate),fract(sin(dot(floor(q/vec2(2.,1.)),vec2(41.3,17.9)))*4375.5))*step(.28,f.y)*step(f.y,.78),.06,smoothstep(.35,.9,fwidth(q.y)))*pow(fract(vColor.r*91.7),2.)*1.3, wn*step(mix(.55,.965,uLate),rr), fade)*mix(vec3(1.,.66,.32),vec3(.85,.92,1.),step(.85,rr))*.42;');
  });
  const buildI = build.clone(); buildI.onBeforeCompile = build.onBeforeCompile; buildI.vertexColors = false; buildI.defines = { FACADE_INST: 1 }; buildI.customProgramCacheKey = () => 'facadei';
  return mats = { lights: pt, road: P({ map: tAsphalt, color: 0x97918a }, TC.asfalto, 2.6, 1.3, .7), apron: P({ map: tAsphalt, color: 0xb9b9b4 }, TC.concreto, 4, .9, .7), grass: L({ color: 0x69773f }), dirt: P({ color: 0x9b8562 }, TC.cascalho, 2.2, 1.2, .9), white: L({ color: 0xe4e4dd }), yellow: L({ color: 0xd9a520 }), dark: patch(new THREE.MeshLambertMaterial({ color: 0x101113, transparent: true, opacity: .42, depthWrite: false })), plain: L({ vertexColors: true }), build, buildI, house: patch(new THREE.MeshLambertMaterial(), function house(s) {
    Object.assign(s.uniforms, NEAR); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 color; varying float vW; varying vec3 vL; uniform vec4 uNearC; uniform float uNearT;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vW=color.r; vL=position*vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));' + HIDE('uNearC.w'));
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vW; varying vec3 vL; float wn;' + WALLS).replace('#include <color_fragment>', `float fd=1.-smoothstep(500.,1600.,length(vRel)); vec2 w=abs(fract(vec2(vL.x+vL.z,vL.y)/vec2(2.9,2.9))-.5); wn=vW*step(w.x,.2)*step(w.y,.2);
      diffuseColor.rgb=mix(roofC(vColor.r), wallC(vColor.r)*mix(1.,.2,wn*fd), vW);`).replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=uNight*wn*step(mix(.35,.95,uLate),fract(vColor.r*7.3))*vec3(1.,.66,.32)*.5;'); }),
  model: patch(new THREE.MeshLambertMaterial(), function model(s) {
    s.uniforms.uTc = uTc;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aR; varying float vRole; varying vec3 vL, vVl, vNl;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vRole=aR; vL=position; vNl=normal;' + VLOC);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vRole; varying vec3 vL, vVl, vNl; vec3 emi;' + WALLS + TC_GLSL).replace('void main() {', ROOM + 'void main() {').replace('#include <color_fragment>', `float R=floor(vRole+.5), sd=vColor.r; vec3 c=wallC(sd)*(.93+.07*fract(sin(dot(floor(vL.xy*3.),vec2(12.9,78.2)))*437.)); emi=vec3(0.);
      if(R==1.) c=roofC(sd)*(.8+.2*sin(vL.x*22.))*(.9+.1*step(.12,fract(vL.y*4.5))); else if(R==2.) janela(vL+vec3(1.6,0.,1.6),normalize(vVl),vNl,sd,c,emi);
      else if(R==3.) c=vec3(.8,.79,.75); else if(R==4.) c=mix(vec3(.16,.075,.035),wallC(fract(sd*3.))*.4,step(.6,fract(sd*5.))); else if(R==5.) c=vec3(.2,.22,.24); else if(R==6.) c=vec3(.4,.39,.36); else if(R==7.) c=vec3(.28,.29,.3); else if(R==8.) c=vec3(.06,.13,.03)*(.7+.6*fract(sin(dot(floor(vL*9.),vec3(3.,7.,5.)))*91.)); else if(R==9.) c=vec3(.05,.36,.5);
      if(R<1.5||R==3.||R==6.||R==7.) c*=1.+(tcBox(vL/(R==1.?1.3:2.4),vNl,R==1.?10.:6.).a-.5)*(R==1.?1.4:.6);
      diffuseColor.rgb=c;`).replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=emi*mix(.03,.62,uNight);')
      .replace('#include <opaque_fragment>', 'if(R==2.||R==9.){ vec3 wi=floor(vL/vec3(1.6,3.,1.6)); outgoingLight=vidro(outgoingLight,normalize(vRel),inverseTransformDirection(normal,viewMatrix),hw(wi)+sd,R==9.?.3:1.); }\n#include <opaque_fragment>'); }),
  palm: patch(new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }), function palm(s) { s.uniforms.uWind = G.uWind; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 uWind; uniform float uTime;').replace('#include <begin_vertex>', '#include <begin_vertex>\n { float w=length(uWind.xz), p=instanceMatrix[3].x*.21+instanceMatrix[3].z*.13, k=position.y*position.y*min(.12,.009*w+.004); transformed.x+=k*(.6+.4*sin(uTime*1.3+p)); transformed.y+=step(.95,position.y+length(position.xz)*.4)*sin(uTime*3.1+p+position.x*9.+position.z*7.)*.012*min(2.,w*.2+.3); }'); }),
  beach: patch(new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide })),
  car: patch(new THREE.MeshLambertMaterial({ vertexColors: true }), function car(s) { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', 'if(vColor.r>3.) totalEmissiveRadiance+=vColor.rgb*mix(.02,.35,uNight);'); }),
  tree: patch(new THREE.MeshLambertMaterial({ map: tTree = treeTexture(), alphaTest: .42, side: THREE.DoubleSide }), function tree(s) { // as copas também balançam
    Object.assign(s.uniforms, NEAR);    s.uniforms.uWind = G.uWind; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 uWind; uniform vec4 uNearC; uniform float uNearT; uniform float uTime;').replace('#include <begin_vertex>', '#include <begin_vertex>\n { float w=length(uWind.xz), p=instanceMatrix[3].x*.13+instanceMatrix[3].z*.09; transformed.xz+=vec2(sin(uTime*(1.1+w*.07)+p),cos(uTime*(.9+w*.06)+p*1.3))*position.y*position.y*min(.07,.006*w); } \n#ifdef FAR\n'+HIDE('uNearT')+'\n#endif').replace('#include <beginnormal_vertex>', 'vec3 objectNormal=normal;').replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal=normalMatrix*normalize(mat3(instanceMatrix)*normal);');
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'vec3 normal=normalize(vNormal); vec3 nonPerturbedNormal=normal;'); }) };
}

const PAINTS = [0xb9bcc0, 0x22262b, 0x8c2420, 0x2c4a78, 0xe8e6e0, 0x5c6166, 0xb08a2e];
const RED = [1, .06, .03], GREEN = [.05, 1, .3], WHITE = [1, .9, .72], BLUE = [.12, .3, 1], AMBER = [1, .6, .1];

export class Airports {
  constructor(scene, world) {
    this.w = world; this.live = new Map(); this.root = new THREE.Group(); this.root.matrixWorldAutoUpdate = false; scene.add(this.root); this.m = materials(); this.tick = 0; this.parked = null;
    this.scenery = new Map(); this.sceneryOn = true; this.density = 1; this.marks = landmarks(this.m); this.m.tree.defines = { FAR: 1 };
    this.boxG = new THREE.BoxGeometry(1, 1, 1); this.boxG.deleteAttribute('uv'); this.boxG.translate(0, .5, 0); paint(this.boxG, 0xffffff);
    const hb = new THREE.BoxGeometry(.9, 1, .9).toNonIndexed(), hr = new THREE.BufferGeometry(); hb.deleteAttribute('uv'); hb.translate(0, .5, 0); const A = [-.52, .96, -.52], Bq = [.52, .96, -.52], Cq = [.52, .96, .52], D = [-.52, .96, .52], E = [-.52, 1.55, 0], Fq = [.52, 1.55, 0];
    hr.setAttribute('position', new THREE.Float32BufferAttribute([D, Cq, Fq, D, Fq, E, Bq, A, E, Bq, E, Fq, A, D, E, Cq, Bq, Fq].flat(), 3)); hr.computeVertexNormals(); this.houseG = mergeGeometries([paint(hb, 0xffffff), paint(hr, 0x000000)]);
    this.boxH = 0; this.near = null; this.cars = []; const nt = this.m.tree.clone(); nt.onBeforeCompile = this.m.tree.onBeforeCompile; nt.defines = {}; nt.customProgramCacheKey = () => 'treenear';
    const inst = (g, m, n) => { const o = new THREE.InstancedMesh(g, m, n); o.count = 0; o.frustumCulled = false; o.receiveShadow = o.castShadow = true; o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false; o.setColorAt(0, new THREE.Color()); this.root.add(o); return o; }; this.inst = inst;
    this.nt = [tree3D(1), tree3D(2), tree3D(3), tree3D(4, true)].map(g => inst(g, nt, 420));
    const cb = [box(1.8, .62, 4.2, 0, .62, 0, 0xffffff), box(1.55, .55, 2.2, 0, 1.18, .15, 0x0b0f13)]; for (const x of [-.85, .85]) for (const z of [-1.3, 1.3]) cb.push(box(.22, .6, .6, x, .32, z, 0x08080a)); for (const x of [-.6, .6]) { const a = box(.4, .18, .06, x, .7, -2.12, 0xffffff), b = box(.4, .18, .06, x, .7, 2.12, 0xffffff); a.attributes.color.array.fill(9); b.attributes.color.array.forEach((_, i, r) => r[i] = i % 3 ? .2 : 6); cb.push(a, b); } this.carM = inst(mergeGeometries(cb), this.m.car, 160);
    this.palmG = mergeGeometries(palmGeo()); this.beachG = mergeGeometries(beachGeo()); this.treeG = treeGeo(0); this.coneG = treeGeo(1);
  }
  build(a) {
    const g = new THREE.Group(); g.matrixWorldAutoUpdate = false; const B = basis(a.lat, a.lon), c = ecef(a.lat, a.lon, a.elev);
    const loc = (la, lo) => [(lo - a.lon) * Math.cos(a.lat) * R, -(la - a.lat) * R];
    const G = { road: [], apron: [], white: [], yellow: [], dark: [], dirt: [], grass: [], build: [], plain: [] }, L = { p: [], c: [], a: [] };
    const light = (x, y, z, col, dx = 0, dz = 0, fl = -1) => { L.p.push(x, y - (x * x + z * z) / (2 * R), z); L.c.push(...col); L.a.push(dx, dz, dx || dz ? 1 : 0, fl); };
    a.papi = []; a.mask = []; const rws = a.runs.map(r => { const [x1, z1] = loc(r.lat1, r.lon1), [x2, z2] = loc(r.lat2, r.lon2), len = Math.hypot(x2 - x1, z2 - z1), fx = (x2 - x1) / len, fz = (z2 - z1) / len; return { r, x1, z1, x2, z2, len, fx, fz, cx: (x1 + x2) / 2, cz: (z1 + z2) / 2 }; });
    const away = (x, z) => Math.min(...rws.map(q => { const t = clamp(((x - q.x1) * q.fx + (z - q.z1) * q.fz), 0, q.len); return Math.hypot(x - q.x1 - q.fx * t, z - q.z1 - q.fz * t); }));
    rws.forEach((q, k) => {
      // eixo local: z para frente (da cabeceira 1 à 2), x para a direita
      const M = [-q.fz, q.fx, q.x1, q.fx, q.fz, q.z1], w = q.r.w / 2, len = q.len, seg = Math.ceil(len / 90), y = .10 + k * .025, at = (x, z) => [M[0] * x + M[1] * z + M[2], M[3] * x + M[4] * z + M[5]];
      if (!q.r.paved) { G[k % 2 ? 'dirt' : 'grass'].push(strip(-w, w, 0, len, y, M, 8, seg)); }
      else {
        G.road.push(strip(-w - 4, w + 4, -60, len + 60, y, M, 9, seg)); const W = (x0, x1, z0, z1, s = 1) => G.white.push(strip(x0, x1, z0, z1, y + .06, M, 8, s));
        W(-w + .6, -w + 1.5, 0, len, seg); W(w - 1.5, w - .6, 0, len, seg); for (let z = 90; z < len - 90; z += 60) W(-.45, .45, z, z + 30);
        for (const [end, name] of [[0, q.r.a], [1, q.r.b]]) {
          const Z = z => end ? len - z : z, X = x => end ? -x : x, S = (x0, x1, z0, z1) => W(Math.min(X(x0), X(x1)), Math.max(X(x0), X(x1)), Math.min(Z(z0), Z(z1)), Math.max(Z(z0), Z(z1)));
          const bars = w > 20 ? 4 : w > 12 ? 3 : 2, st = (w - 3) / bars; for (let i = 0; i < bars; i++) { S(2 + i * st, 2 + i * st + st * .55, 6, 36); S(-2 - i * st - st * .55, -2 - i * st, 6, 36); }
          const ds = name.replace(/[^0-9LRC]/g, ''), num = ds.replace(/\D/g, ''), let_ = ds.replace(/\d/g, ''), px = w > 18 ? 1.5 : 1.0, draw = (str, z0) => [...str].forEach((ch, i) => { const m = DIG[ch]; if (!m) return; const ox = (i - (str.length - 1) / 2) * px * 4.4; for (let b = 0; b < 15; b++) if (m[b] === '1') { const cx = ox + (b % 3 - 1) * px, cz = z0 + (4 - (b / 3 | 0)) * px * 2; S(cx - px / 2, cx + px / 2, cz, cz + px * 2); } });
          if (let_) draw(let_, 44); draw(num, let_ ? 44 + px * 13 : 46);
          if (len > 1400) { S(w * .28, w * .28 + 3.5, 300, 345); S(-w * .28 - 3.5, -w * .28, 300, 345); for (const d of [150, 450, 600]) if (d < len / 2 - 100) { S(w * .3, w * .3 + 1.6, d, d + 22); S(-w * .3 - 1.6, -w * .3, d, d + 22); } }
          const tz = Math.min(350, len * .2); for (let i = 0; i < 9; i++) { const x = (hash(i, k, end) - .5) * 9, z0 = tz - 130 + hash(i, 3) * 120, s0 = Math.min(Z(z0), Z(z0 + 260)), s1 = Math.max(Z(z0), Z(z0 + 260)); G.dark.push(strip(x - .6, x + .6, s0, s1, y + .09, M, 8, 3)); }
          if (q.r.lit || a.size > 1) {
            const sgn = end ? 1 : -1, dx = q.fx * sgn, dz = q.fz * sgn; // para quem chega
            for (let x = -w; x <= w; x += 3) { light(...ins(at(X(x), Z(0)), .4), GREEN, dx, dz); light(...ins(at(X(x), Z(len)), .4), RED, dx, dz); }
            if (a.size > 1) for (let i = 1; i <= 14; i++) { const n = i === 10 ? 7 : 2; for (let x = -n; x <= n; x += 1.5) light(...ins(at(X(x), Z(-i * 30)), .6), WHITE, dx, dz); if (a.size > 2) light(...ins(at(0, Z(-i * 30)), .8), [1, 1, 1], dx, dz, 1 - i / 15); }
            const P = [0, 1, 2, 3].map(i => at(X(-w - 12 - i * 6), Z(tz - 20))); P.forEach(p => { light(p[0], .9, p[1], WHITE, dx, dz); G.plain.push(box(1.6, .7, 1, p[0], .5, p[1], 0xd8721e)); }); a.papi.push({ i: L.c.length / 3 - 4, p: P[1], dx, dz });
          }
        }
        if (q.r.lit || a.size > 1) for (let z = 0; z <= len; z += 60) for (const s of [-1, 1]) light(...ins(at(s * (w + 1.5), z), .4), z < 600 || z > len - 600 ? WHITE : WHITE);
        if (a.size === 3) for (let z = 15; z < len; z += 30) light(...ins(at(0, z), .12), [1, 1, 1]);
      }
      q.at = at; a.mask.push([q.x1, q.z1, q.fx, q.fz, -62, len + 62, w + 5, 1]);
    });
    // pátio, taxiway e prédios do lado do ponto de referência do aeroporto
    const q = rws[0], w = q.r.w / 2, big = a.size, side0 = ((-q.cx) * -q.fz + (-q.cz) * q.fx) >= 0 ? 1 : -1; let best = null;
    for (const s of [side0, -side0]) for (const z of [.5, .35, .65, .22, .78]) { const off = big === 3 ? 330 : big === 2 ? 210 : 120, p = q.at(s * off, q.len * z), span = big === 3 ? 200 : big === 2 ? 90 : 40, ok = Math.min(away(...p), away(...q.at(s * off, q.len * z - span)), away(...q.at(s * off, q.len * z + span))); const [la, lo] = [a.lat - p[1] / R, a.lon + p[0] / R / Math.cos(a.lat)]; const sc = ok - (this.w.terrain(la, lo) <= 0 ? 400 : 0) - (s !== side0 ? 30 : 0); if (!best || sc > best.sc + 5) best = { s, z, off, sc, p }; }
    a.stands = [];
    if (q.r.paved && best.sc > 60) {
      const s = best.s, z0 = q.len * best.z, M = [-q.fz, q.fx, q.x1, q.fx, q.fz, q.z1], T = (x0, x1, a0, a1, arr, y, n = 1) => arr.push(strip(Math.min(s * x0, s * x1), Math.max(s * x0, s * x1), a0, a1, y, M, 9, n));
      const tx = big === 3 ? 175 : big === 2 ? 105 : 60, tw = big === 3 ? 11 : 7, L2 = big === 3 ? 420 : big === 2 ? 170 : 70, D = big === 3 ? 170 : big === 2 ? 90 : 45, ry = Math.atan2(M[0], M[3]) + Math.PI / 2, ang = Math.atan2(q.fx, q.fz);
      T(tx - tw, tx + tw, 0, q.len, G.road, .07, Math.ceil(q.len / 90)); T(tx - .2, tx + .2, 0, q.len, G.yellow, .13, Math.ceil(q.len / 90));
      for (const c of [tw, q.len * .33, q.len * .66, q.len - tw]) { T(w, tx, c - tw, c + tw, G.road, .065); T(w, tx, c - .2, c + .2, G.yellow, .13); }
      T(tx + tw, tx + tw + D, z0 - L2, z0 + L2, G.apron, .06, Math.ceil(L2 / 45)); if (big > 1) for (let z = 0; z <= q.len; z += 60) for (const e of [tx - tw - 1, tx + tw + 1]) light(...ins(q.at(s * e, z), .4), BLUE);
      const put = (geoms, x, z, rot = 0) => { const [X, Z] = q.at(s * x, z); for (const [k, o] of geoms) { o.rotateY(ang + (s > 0 ? Math.PI : 0) + rot); o.translate(X, -(X * X + Z * Z) / (2 * R), Z); G[k].push(o); } };
      const xT = tx + tw + D;
      if (big === 3) {
        put([['build', box(46, 17, 620, 24, 8.5, 0, 0xc9d0d4)], ['plain', box(54, 1.6, 640, 22, 17.6, 0, 0xeef1f2)], ['build', box(70, 26, 170, 36, 13, 0, 0xb4c2cb)], ['plain', box(84, 2, 186, 34, 27, 0, 0xf3f5f5)]], xT, z0);
        for (let i = -4; i <= 4; i++) { put([['plain', box(30, 3.6, 3.4, -15, 5.6, 0, 0xa9b4bb)], ['plain', cyl(1.2, 1.2, 5, -24, 2.5, 0, 0x7a848a)]], xT, z0 + i * 66); if (i % 2 === 0 || hash(a.lat * 99, i) > .45) a.stands.push({ p: q.at(s * (xT - 52), z0 + i * 66 + 8), yaw: Math.atan2(s * q.fz, -s * q.fx), big: 1 }); }
      } else if (big === 2) { put([['build', box(26, 10, 120, 13, 5, 0, 0xd6d2c6)], ['plain', box(32, 1, 126, 11, 10.5, 0, 0x55707f)]], xT, z0); for (let i = -1; i <= 1; i++) a.stands.push({ p: q.at(s * (xT - 38), z0 + i * 48), yaw: Math.atan2(s * q.fz, -s * q.fx), big: 0 }); }
      const hang = (n, x) => { for (let i = 0; i < n; i++) { const h = big > 1 ? 1 : .55; const roof = new THREE.CylinderGeometry(19 * h, 19 * h, 46 * h, 16, 1, false, 0, Math.PI); roof.deleteAttribute('uv'); roof.rotateZ(Math.PI / 2); roof.rotateY(Math.PI / 2); roof.rotateX(0); const gg = new THREE.CylinderGeometry(20 * h, 20 * h, 44 * h, 18, 1, false, -Math.PI / 2, Math.PI); gg.deleteAttribute('uv'); gg.rotateX(Math.PI / 2); gg.rotateY(Math.PI / 2); gg.scale(1, .62, 1); put([['plain', paint(gg, [0xa8b3b8, 0x8fa1a8, 0xb9b2a2][i % 3])], ['plain', box(.6, 10 * h, 30 * h, -22.2 * h, 5 * h, 0, 0x4d5a61)]], x, z0 + (big > 1 ? (big === 3 ? 400 : 130) : 0) + (i + .5) * 48 * h - (big > 1 ? 0 : n * 24 * h)); } };
      hang(big === 3 ? 3 : 3, xT + 25);
      const th = [0, 14, 28, 62][big]; if (big > 1) { put([['plain', cyl(3.4, 4.6, th, 0, th / 2, 0, 0xd9dcdc)], ['plain', cyl(8, 5, 4, 0, th + 2, 0, 0xe9ecec)], ['build', cyl(8.6, 7.6, 4.4, 0, th + 6, 0, 0x2d4450)], ['plain', cyl(9, 9, .8, 0, th + 8.6, 0, 0xe9ecec)], ['plain', cyl(.2, .3, 9, 0, th + 13, 0, 0xcc3322)]], xT + 95, z0 - (big === 3 ? 160 : 100)); const t = q.at(s * (xT + 95), z0 - (big === 3 ? 160 : 100)); light(t[0], th + 18, t[1], RED); }
      for (let i = -3; i <= 3; i++) { const p = q.at(s * (xT - 6), z0 + i * L2 / 3.4); light(p[0], 16, p[1], AMBER); G.plain.push(cyl(.15, .25, 16, p[0], 8, p[1], 0x8b9296, 6)); }
      a.mask.push([...q.at(s * tx, 0), q.fx, q.fz, -2, q.len + 2, tw + 1, 0], [...q.at(s * (tx + tw + D / 2 + 30), z0), q.fx, q.fz, -L2 - 5, L2 + 5, D / 2 + 62, 0]); for (const c of [tw, q.len * .33, q.len * .66, q.len - tw]) a.mask.push([...q.at(s * tx / 2, c), q.fx, q.fz, -tw - 1, tw + 1, tx / 2 + 4, 0]);
      a.apron = { x: s * (tx + tw + D * .45), z: z0 };
    }
    { const p = q.at((w + 45) * -(best?.s || 1), Math.min(300, q.len * .3)); G.plain.push(cyl(.08, .12, 7, p[0], 3.5, p[1], 0xdddddd, 6)); const sock = new THREE.CylinderGeometry(.5, .22, 3.6, 8, 1, true); sock.deleteAttribute('uv'); sock.rotateX(Math.PI / 2); sock.translate(0, 0, 1.8); const m = new THREE.Mesh(paint(sock, 0xff6a1f), patch(new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }))); m.position.set(p[0], 6.8, p[1]); a.sock = m; }
    for (const k in G) if (G[k].length) { const m = new THREE.Mesh(mergeGeometries(G[k].map(o => o.index ? o.toNonIndexed() : o)), this.m[k]); m.receiveShadow = true; m.castShadow = k === 'build' || k === 'plain'; m.renderOrder = k === 'dark' ? 2 : 0; G[k].forEach(o => o.dispose()); g.add(m); }
    if (L.p.length) { const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(L.p, 3)); o.setAttribute('color', new THREE.Float32BufferAttribute(L.c, 3)); o.setAttribute('aL', new THREE.Float32BufferAttribute(L.a, 4)); const m = new THREE.Points(o, this.m.lights); m.renderOrder = 60; m.frustumCulled = false; g.add(m); a.pts = m; }
    g.add(a.sock); const P = this.parked?.(a.stands.map((s, i) => ({ big: s.big, seed: i + Math.floor(a.lat * 1000), x: s.p[0], y: -(s.p[0] ** 2 + s.p[1] ** 2) / (2 * R), z: s.p[1], yaw: s.yaw }))); if (P?.length) g.add(...P);
    g.matrixAutoUpdate = false; a.g = g; a.c = c; a.B = B; this.root.add(g); return g;
  }
  update(lat, lon, alt, camPos, wind) {
    this.tick++;
    if (this.tick % 30 === 1) {
      const want = new Set(); if (alt < 14000) for (const a of this.w.near(lat, lon, 1)) { const d = distance(lat, lon, a.lat, a.lon); if (d < (a.size === 3 ? 32000 : a.size === 2 ? 18000 : 9000) && !(this.zoomed && d > 12000)) want.add(a); }
      for (const a of this.live.keys()) if (!want.has(a)) { this.root.remove(a.g); a.g.traverse(o => { if (!o.userData.shared) o.geometry?.dispose(); }); a.g = null; this.live.delete(a); }
      for (const a of want) if (!this.live.has(a)) { this.build(a); this.live.set(a, 1); break; }
    }
    for (const a of this.live.keys()) {
      this.w.place(a.g, a.c, a.B); for (const o of a.g.children) { o.updateMatrix(); sub(o, a.g); }
      a.sock.rotation.set(0, Math.atan2(wind[0], wind[2]), 0); a.sock.rotation.order = 'YXZ'; a.sock.rotation.x = .9 - Math.min(.85, Math.hypot(wind[0], wind[2]) / 12) + Math.sin(U.uTime.value * 5) * .04;
      if (this.tick % 10 === 0 && a.papi.length) { const inv = a.g.matrixWorld.clone().invert(), p = camPos.clone().applyMatrix4(inv), col = a.pts.geometry.attributes.color; for (const q of a.papi) { const d = Math.hypot(p.x - q.p[0], p.z - q.p[1]), ang = Math.atan2(p.y + d * d / (2 * R), d) / RAD; for (let i = 0; i < 4; i++) { const r = ang < [3.5, 3.17, 2.83, 2.5][i] * (a.id === 'VQPR' ? 1.5 : 1); col.setXYZ(q.i + i, ...(r ? RED : [1, 1, 1])); } } col.needsUpdate = true; }
    }
    for (const m of this.marks) { const d = distance(lat, lon, m.lat, m.lon); m.o.visible = d < 60000; if (!m.o.visible) continue; if (!m.o.parent) this.root.add(m.o); const z = this.w.detailReady(m.lat, m.lon); if (z !== m.z) { m.z = z; m.h = m.fix ?? this.w.terrain(m.lat, m.lon); } this.w.place(m.o, ecef(m.lat, m.lon, m.h), m.B); }
    this.updateScenery(lat, lon, alt); this.updateNear(lat, lon);
  }
  loadModels(list) { this.hm = list.map((o, i) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(o.p, 3)); g.setAttribute('aR', new THREE.Float32BufferAttribute(o.r.flatMap(r => [r, r, r]), 1)); g.computeVertexNormals(); return this.inst(g, this.m.model, i < 4 ? 130 : 40); }); }
  // modelos completos perto da câmera; os simplificados somem no mesmo raio
  updateNear(lat, lon) {
    const w = this.w, on = this.sceneryOn && w.agl < 900, k = Math.cos(lat) * R; let N = this.near;
    const all = [...this.nt, ...(this.hm || []), this.carM]; if (!on) { if (N) { all.forEach(m => m.count = 0); this.near = null; NEAR.uNearC.value.w = NEAR.uNearT.value = 0; } return; }
    const mv = N ? Math.hypot((lon - N.lon) * k, (lat - N.lat) * R) : 1e9, key = [...this.scenery.keys()].filter(n => n.d < 700).length;
    if (mv > 45 || (N.key !== key && this.tick % 20 === 0)) {
      N = this.near = { lat, lon, key, c: ecef(lat, lon, 0), B: basis(lat, lon) }; const T = [], H = [], S = [];
      for (const [n, sc] of this.scenery) { if (n.d > 900) continue; const ox = (n.lon - lon) * k, oz = -(n.lat - lat) * R; for (const [src, dst, r] of [[sc.trees, T, 300], [sc.homes, H, 520]]) for (const e of src) { const x = e[0] + ox, z = e[2] + oz, d = Math.hypot(x, z); if (d < r) dst.push([d, e, x, e[1] + (e[0] * e[0] + e[2] * e[2] - x * x - z * z) / (2 * R), z]); } for (const t of sc.streets) { const x = t.x + ox, z = t.z + oz; if (Math.hypot(x + t.dx * t.L / 2, z + t.dz * t.L / 2) < 700) S.push({ ...t, n, ox, oz }); } }
      T.sort((a, b) => a[0] - b[0]); H.sort((a, b) => a[0] - b[0]); const cnt = new Map(all.map(m => [m, 0])), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), P = new THREE.Vector3(), V = new THREE.Vector3(), C = new THREE.Color(); let rT = 300, rH = 520;
      const put = (m, x, y, z, a, sx, sy, sz, c) => { const i = cnt.get(m); if (i >= m.instanceMatrix.count) return false; M.compose(P.set(x, y, z), Q.setFromAxisAngle(Y, a), V.set(sx, sy, sz)); m.setMatrixAt(i, M); m.setColorAt(i, c); cnt.set(m, i + 1); return true; };
      for (const [d, e, x, y, z] of T) { const m = e[8] ? this.nt[3] : this.nt[Math.floor(e[6] * 7) % 3]; tcol(C, e[7], e[9] || 0); if (!put(m, x, y, z, e[6], e[4] * .95, e[4], e[4] * .95, C)) { rT = d; break; } }
      if (this.hm) for (const [d, e, x, y, z] of H) { const t = e[8], m = this.hm[t]; C.setRGB(e[7], 0, 0); const sx = t < 4 ? e[3] / 10.6 : e[3] / (t === 4 ? 17 : 20), sy = t < 4 ? sx : e[4] / (t === 4 ? 37 : 71), sz = t < 4 ? sx : e[5] / (t === 4 ? 13 : 18); if (!put(m, x, y + (t < 4 ? .25 : .9), z, e[6] + (e[9] || 0), sx, sy, sz, C)) { rH = d; break; } } else rH = 0;
      NEAR.uNearT.value = rT; NEAR.uNearC.value.w = rH; for (const [m, n] of cnt) { m.count = n; m.instanceMatrix.needsUpdate = true; m.instanceColor.needsUpdate = true; }
      S.sort((a, b) => b.L - a.L); this.cars = []; for (let r = 0; r < 4; r++) for (const t of S) if (this.cars.length < 160 && hash(t.s, r, 5) < .75 && t.L > 60) this.cars.push({ t, u: hash(t.s, r) * t.L, v: 8 + hash(t.s, r, 2) * 8, dir: r % 2 ? 1 : -1, c: PAINTS[Math.floor(hash(t.s, r, 9) * 7)] }); const cc = new THREE.Color(); this.cars.forEach((c, i) => this.carM.setColorAt(i, cc.set(c.c))); this.carM.instanceColor.needsUpdate = true;
    }
    for (const m of all) w.place(m, N.c, N.B); const e = this.nt[0].matrixWorld.elements; NEAR.uNearC.value.set(e[12], e[13], e[14], NEAR.uNearC.value.w);
    const tm = U.uTime.value, M = this._m ||= new THREE.Matrix4(); this.cars.forEach((c, i) => { const t = c.t; let u = (c.u + c.dir * c.v * tm) % t.L; if (u < 0) u += t.L; const sz = Math.min(1, u / 12, (t.L - u) / 12), lx = t.dz * c.dir * -3.1, lz = t.dx * c.dir * 3.1, x = t.x + t.dx * u + lx, z = t.z + t.dz * u + lz, h = w.terrain(t.n.lat - z / R, t.n.lon + x / (Math.cos(t.n.lat) * R)), X = x + t.ox, Z = z + t.oz, a = Math.atan2(-t.dx * c.dir, -t.dz * c.dir), q = Math.cos(a) * sz, s = Math.sin(a) * sz; M.set(q, 0, s, X, 0, sz, 0, h - (X * X + Z * Z) / (2 * R) + .05, -s, 0, q, Z, 0, 0, 0, 1); this.carM.setMatrixAt(i, M); }); this.carM.count = this.cars.length; this.carM.instanceMatrix.needsUpdate = true;
  }
  // prédios e árvores semeados pelas cores da própria imagem de satélite
  updateScenery(lat, lon, alt) {
    const on = this.sceneryOn && this.w.agl < 3500;
    if (this.tick % 8 === 0) { const want = new Set(); if (on) for (const n of this.w.draw) if (n.z === 15 && n.d < 3300 * this.density + 500) want.add(n);
      for (const [n, s] of this.scenery) if (!want.has(n) && (!n.mesh || n.d > 5200 * this.density + 900 || !on)) { s.forEach(m => { this.root.remove(m); m.dispose(); }); this.scenery.delete(n); }
      let pick = null; for (const n of want) if (!this.scenery.has(n) && n.bmp && (!pick || n.d < pick.d)) pick = n; if (pick) this.scenery.set(pick, this.seed(pick)); }
    for (const [n, s] of this.scenery) for (const m of s) { m.visible = !!n.mesh?.visible; if (m.visible) this.w.place(m, n.c, m.userData.B); }
  }
  seed(n) {
    const g = this.sc || (this.sc = new OffscreenCanvas(256, 256).getContext('2d', { willReadFrequently: true })); g.drawImage(n.bmp, 0, 0, 256, 256); const px = g.getImageData(0, 0, 256, 256).data;
    const B = basis(n.lat, n.lon), K = 32, grid = new Uint8Array(1024), streets = [], pm = [], um = [], bl = [], hs = [], tr = [], cn = [], ap = this.w.near(n.lat, n.lon, 1).filter(a => distance(a.lat, a.lon, n.lat, n.lon) < 9000), k = Math.cos(n.lat) * R, cold = Math.abs(n.lat) > 48 * RAD;
    const urb = new Float32Array(64); for (let i = 0; i < 65536; i += 5) { const r = px[i * 4], gg = px[i * 4 + 1], b = px[i * 4 + 2], l = (r + gg + b) / 3, s = Math.max(r, gg, b) - Math.min(r, gg, b); if (l > 52 && l < 190 && s < 46 && gg < r + 6) urb[((i >> 13) << 3) + ((i & 255) >> 5)] += 1 / 205; }
    for (let j = 0; j < K; j++) for (let i = 0; i < K; i++) {
      const s1 = n.x * 4096 + i, s2 = n.y * 4096 + j, u = (i + .5 + (i % 2 ? -.04 : .04)) / K, v = (j + .5 + (j % 2 ? -.04 : .04)) / K, o = ((v * 256 | 0) * 256 + (u * 256 | 0)) * 4, r = px[o], gr = px[o + 1], b = px[o + 2], l = (r + gr + b) / 3, sat = Math.max(r, gr, b) - Math.min(r, gr, b), q = hash(s1, s2, 5);
      const wat = b > gr * .97 && b > r * 1.12 && l < 75; if (wat || l > 215) continue;
      const lat = invMercY((n.y + v) * n.s), lon = (n.x + u) * n.s * 2 * Math.PI - Math.PI; if (ap.some(a => Math.abs(a.lat - lat) < .0008 && a.runs.some(rr => this.w.runDist(rr, lat, lon) < 120) || (a.size > 1 && a.g && a.runs[0] && this.w.runDist(a.runs[0], lat, lon) < (a.size === 3 ? 520 : 330)))) continue;
      const h = this.w.terrain(lat, lon); const sd = this.w.shore(lat, lon), bright = r > 165 && gr > 150 && r > b * 1.12; if (sd < 14 && sd > -400) { if (sd < 0) continue; } if (sd < 14 || (bright && sd < 190)) { // praia: coqueiros atrás, guarda-sóis perto do mar
        const Lx = n.size / K, at = (a, b2) => { const x = (lon - n.lon) * k + a, z = -(lat - n.lat) * R + b2, la = n.lat - z / R, lo = n.lon + x / k, t = this.w.terrain(la, lo); return [x, t - (x * x + z * z) / (2 * R), z, this.w.shore(la, lo), t]; };
        if (Math.abs(n.lat) < 46 * RAD) for (let m = 0; m < 5; m++) { const p = at((hash(s1, s2, m + 40) - .5) * Lx, (hash(s2, s1, m + 41) - .5) * Lx), t = hash(s1, m, s2); if (p[3] < 12) continue; if (p[3] > 48 && Math.abs(n.lat) < 34 * RAD && t > .84) { const H = 8 + t * 7; pm.push([p[0], p[1] - .2, p[2], H, H, H, t * 70, 1]); } else if (p[3] > 14 && p[3] < 75 && t < .6) um.push([p[0], p[1], p[2], 1, 1, 1, t * 50, t]); } continue; }
      if (h <= .3 || sd < 62) continue;
      const ur = urb[((v * 8 | 0) << 3) + (u * 8 | 0)], x = (lon - n.lon) * k, z = -(lat - n.lat) * R, y = h - (x * x + z * z) / (2 * R) - 1.2, c = [r / 255, gr / 255, b / 255];
      const lot = n.size / K, seedC = hash(s1, s2, 77), city = l > 48 && sat < 66 && gr < r + 7 && ur > .22;
      if (city && q < .35 + ur) { const dense = smoothU(ur), tall = hash(s1, 3, s2), slope = Math.abs(this.w.terrain(lat + lot / 2 / R, lon) - h) + Math.abs(this.w.terrain(lat, lon + lot / 2 / k) - h); if (slope > lot * .35) continue; grid[j * K + i] = 1;
        if (tall > .97 && dense > .7) bl.push([x, y, z, lot * .55, 45 + hash(s2, 9) * 75, lot * .5, 0, seedC, 5]); else if (tall > .8 && dense > .45) bl.push([x, y, z, lot * .68, 14 + hash(s2, 4) * 28, lot * .55, 0, seedC, 4]);
        else for (let m = 0; m < 4; m++) { const t = hash(s1, s2, m + 6); if (t > .55 + dense * .45) continue; const ox = ((m & 1) - .5) * lot * .42, oz = ((m >> 1) - .5) * lot * .42; const ty = [0, 1, 0, cold ? 2 : 1, 2, 3][t * 97 % 1 * 6 | 0], W = Math.min(12.5, lot * .36), face = m >> 1 ^ (j & 1) ? 0 : Math.PI; hs.push([x + ox, y + .6, z + oz, W, [2.6, 4.9, 5, 5][ty] * W / 10.6, W * .72, face, hash(t * 999, s1), ty]); } if (hash(s1, s2, 31) > .4) tr.push([x + (i % 2 ? .42 : -.42) * lot, y + .5, z + (hash(s2, 33) - .5) * lot * .8, 3.4, 4.6, 3.4, q * 9, [.22, .33, .14]]); }
      else if (gr >= r * .97 && l < 105) { const thick = l < 62 ? 3 : l < 80 ? 1 : hash(s2, 14) > .72 ? 1 : 0; for (let m = 0; m < thick; m++) { const ju = (hash(s1, s2, m) - .5) * lot, jv = (hash(s2, s1, m) - .5) * lot, H = 4.5 + hash(s1, m, s2) * 6; (cold && hash(s1, m) > .4 ? cn : tr).push([x + ju, this.w.terrain(lat - jv / R, lon + ju / k) - (x * x + z * z) / (2 * R) - .7, z + jv, H * .75, H, H * .75, q * 6 + m, c, cold && hash(s1, m) > .4 ? 1 : 0]); } }
    }
    for (const ax of [0, 1]) for (let a = 0; a < K; a += 2) { let st = -1; for (let b = 0; b <= K; b++) { const on = b < K && (ax ? grid[a * K + b] : grid[b * K + a]); if (on && st < 0) st = b; if (!on && st >= 0) { const l = n.size / K, p = (a / K - .5) * n.size, q0 = (st / K - .5) * n.size; streets.push(ax ? { x: q0, z: p, dx: 1, dz: 0, L: (b - st) * l, s: a * 37 + st + n.x } : { x: p, z: q0, dx: 0, dz: 1, L: (b - st) * l, s: a * 91 + st + n.y }); st = -1; } } }
    const mk = (list, geo, mat, f, cast) => { if (!list.length) return null; const m = new THREE.InstancedMesh(geo, mat, list.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), S = new THREE.Vector3(), P = new THREE.Vector3(), C = new THREE.Color(); list.forEach((e, i) => { M.compose(P.set(e[0], e[1], e[2]), Q.setFromAxisAngle(Y, e[6]), S.set(e[3], e[4], e[5])); m.setMatrixAt(i, M); f(C, e[7], i); m.setColorAt(i, C); }); m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.userData.B = B; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, n.h[544], 0), n.size * .75 + n.max); this.root.add(m); return m; };
    const bc = (C, c) => C.setRGB(c, 0, 0), o = [mk(bl, this.boxG, this.m.buildI, bc), mk(hs, this.houseG, this.m.house, bc), mk(tr, this.treeG, this.m.tree, tcol), mk(cn, this.coneG, this.m.tree, tcol)].filter(Boolean); [[pm, this.palmG, this.m.palm, (C, c, i) => C.setScalar(.8 + hash(i) * .4)], [um, this.beachG, this.m.beach, (C, c) => C.setHSL(c * 7 % 1, .75, .5)]].forEach(a => { const m = mk(...a); if (m) { m.castShadow = m.receiveShadow = true; o.push(m); } }); o.trees = tr.concat(cn); o.homes = hs.concat(bl); o.streets = streets; return o;
  }
  hitsBuilding(lat, lon, alt) { // colisão com prédios semeados
    for (const [n, s] of this.scenery) { const x = (lon - n.lon) * Math.cos(n.lat) * R, z = -(lat - n.lat) * R; if (Math.abs(x) > n.size || Math.abs(z) > n.size) continue; const m = s.find(o => o.material === this.m.buildI); if (!m) continue; const e = m.instanceMatrix.array, y = alt + -(x * x + z * z) / (2 * R); for (let i = 0; i < m.count; i++) { const k = i * 16, dx = x - e[k + 12], dz = z - e[k + 14]; if (dx * dx + dz * dz > 900) continue; const a2 = e[k] * e[k] + e[k + 2] * e[k + 2], c2 = e[k + 8] * e[k + 8] + e[k + 10] * e[k + 10]; if (Math.abs(dx * e[k] + dz * e[k + 2]) < a2 / 2 && Math.abs(dx * e[k + 8] + dz * e[k + 10]) < c2 / 2 && y < e[k + 13] + e[k + 5]) return true; } } return false;
  }
}
const tcol = (C, c, i) => { const l = .8 + hash(i, 3) * .4; C.setRGB(c[0] * l * 1.25, c[1] * l * 1.45, c[2] * l * .8).convertSRGBToLinear(); C.multiplyScalar(1.25); C.g += .028; C.r += .024; C.b += .008; return C; };
const ins = ([x, z], y) => [x, y, z];
const smoothU = u => clamp((u - .3) / .5, 0, 1);
function sub(o, p) { o.matrixWorld.multiplyMatrices(p.matrixWorld, o.matrix); for (const c of o.children) { if (c.matrixAutoUpdate) c.updateMatrix(); sub(c, o); } }

function landmarks(m) {
  const mk = (la, lo, parts, fix) => { const o = new THREE.Mesh(mergeGeometries(parts.map(p => p.index ? p.toNonIndexed() : p)), m.plain); o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false; o.frustumCulled = false; return { lat: la * RAD, lon: lo * RAD, o, B: basis(la * RAD, lo * RAD), h: 0, fix }; };
  const C = 0xcfcabd, iron = 0x6a5138, leg = (x, z, h, b, t) => { const g = new THREE.CylinderGeometry(t, b, h, 4); g.deleteAttribute('uv'); const s = new THREE.Matrix4().set(1, -x / h * .62, 0, x, 0, 1, 0, h / 2, 0, -z / h * .62, 1, z, 0, 0, 0, 1); g.translate(0, 0, 0); g.applyMatrix4(new THREE.Matrix4().makeTranslation(x * .69, h / 2, z * .69).multiply(new THREE.Matrix4().set(1, -x * .62 / h, 0, 0, 0, 1, 0, 0, 0, -z * .62 / h, 1, 0, 0, 0, 0, 1))); return paint(g, iron); };
  const pyr = (w, h, x, z) => { const g = new THREE.ConeGeometry(w / Math.SQRT2, h, 4); g.deleteAttribute('uv'); g.rotateY(Math.PI / 4); g.translate(x, h / 2 - 2, z); return paint(g, 0xcbb184); };
  const burj = []; for (let i = 0; i < 9; i++) burj.push(cyl(34 - i * 3.6, 36 - i * 3.6, 75, 0, 36 + i * 72, 0, i % 2 ? 0x9fb0ba : 0xb4c3cb, 6)); burj.push(cyl(.5, 4, 180, 0, 738, 0, 0xc8d2d6, 6));
  return [
    mk(-22.951916, -43.210487, [box(8, 8, 8, 0, 4, 0, 0x8f8d86), cyl(2.2, 3.3, 24, 0, 20, 0, C), box(27, 2.6, 3, 0, 27.5, 0, C), cyl(1.6, 2.2, 5, 0, 32.5, 0, C), (() => { const g = new THREE.SphereGeometry(1.9, 10, 8); g.deleteAttribute('uv'); g.translate(0, 36.4, 0); return paint(g, C); })()], 704),
    mk(48.85826, 2.2945, [...[[-1, -1], [1, -1], [-1, 1], [1, 1]].flatMap(([a, b]) => [leg(a * 52, b * 52, 60, 13, 10), leg(a * 26, b * 26, 60, 9, 6).translate(0, 58, 0)]), box(72, 5, 72, 0, 58, 0, iron), box(40, 4, 40, 0, 116, 0, iron), cyl(4, 17, 160, 0, 196, 0, iron, 4), box(16, 5, 16, 0, 277, 0, iron), cyl(.6, 3, 48, 0, 302, 0, iron, 6)]),
    mk(29.9792, 31.1342, [pyr(230, 139, 0, 0), pyr(215, 136, -330, 350), pyr(108, 62, -590, 730)]),
    mk(25.197197, 55.274376, burj),
    mk(40.689247, -74.044502, [box(46, 14, 46, 0, 7, 0, 0xa59f8f), box(18, 30, 18, 0, 29, 0, 0xb3ab98), cyl(3.6, 6, 34, 0, 61, 0, 0x6fa896), (() => { const g = new THREE.SphereGeometry(2.6, 10, 8); g.deleteAttribute('uv'); g.translate(0, 80, 0); return paint(g, 0x6fa896); })(), cyl(1, 1.2, 16, 4, 85, 0, 0x6fa896), cyl(1.4, .7, 3, 4, 94, 0, 0xe9b84a)]),
    mk(-22.9489, -43.1563, [box(22, 8, 14, 0, 4, 0, 0xe8e4da)]),
  ];
}
