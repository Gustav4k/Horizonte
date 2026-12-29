// Planeta em tiles: imagem Sentinel-2 + relevo Terrarium, com reserva offline embutida.
import { uTc } from "./tex.js";
import * as THREE from 'three';
import { local, R, RAD, clamp, lerp, smooth, ecef, basis, mercX, mercY, invMercY, hash, distance, despike } from './geo.js';
import { patch, U } from './atmosphere.js';
import { G, GROUND_GLSL } from './ground.js';

export const SAT = (z, x, y) => `https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/${z}/${y}/${x}.jpg`;
const ELV = (z, x, y) => `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${z}/${x}/${y}.png`;
const N = 32, ROW = N + 1, ZMAX = 15, ZMIN = 2;

const INDEX = (() => {
  const a = []; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const p = j * ROW + i; a.push(p, p + ROW, p + 1, p + 1, p + ROW, p + ROW + 1); }
  const base = ROW * ROW; // saia contra frestas
  const edge = (k, f, flip) => { for (let i = 0; i < N; i++) { const p = f(i), q = f(i + 1), s = base + k * ROW + i; flip ? a.push(p, q, s, q, s + 1, s) : a.push(p, s, q, q, s, s + 1); } };
  edge(0, i => i, true); edge(1, i => N * ROW + i, false); edge(2, i => i * ROW, false); edge(3, i => i * ROW + N, true);
  return new THREE.BufferAttribute(new Uint16Array(a), 1);
})();

// Linha d'água tirada da própria imagem: distância com sinal (m, + em terra, - no mar) e fração de areia em volta
export function coastField(px, hAt, cell, ponte) { // ponte(x, y): vetor em pixels até fora do tabuleiro, ou nada
  const n = 65536, w = new Uint8Array(n), q = [], azul = (x, y) => { const i = (y << 8) + x; return x >= 0 && y >= 0 && x < 256 && y < 256 && px[i * 4 + 2] > px[i * 4] * 1.1 + 2 && px[i * 4 + 2] > px[i * 4 + 1] * .78; };
  for (let i = 0; i < n; i++) { const v = ponte?.(i & 255, i >> 8); if (v && azul((i & 255) + v[0], (i >> 8) + v[1]) && azul((i & 255) - v[0], (i >> 8) - v[1])) { w[i] = 2; q.push(i); continue; } // tabuleiro com mar dos dois lados é mar embaixo
    const r = px[i * 4], g = px[i * 4 + 1], b = px[i * 4 + 2]; if (b > r * 1.1 + 2 && b > g * .78 && r + g + b < 460) { w[i] = 1; if (b > g * 1.06) { const h = hAt(i & 255, i >> 8); if (h <= 3) { w[i] = 2; q.push(i); } } } }
  if (q.length < 60) return null; while (q.length) { const i = q.pop(), x = i & 255; for (const j of [x ? i - 1 : -1, x < 255 ? i + 1 : -1, i - 256, i + 256]) if (j >= 0 && j < n && w[j] === 1 && hAt(j & 255, j >> 8) < 25) { w[j] = 2; q.push(j); } }
  const sd = new Float32Array(n), CAP = 24; for (const s of [1, -1]) { const d = new Float32Array(n); for (let i = 0; i < n; i++) d[i] = (w[i] === 2) === (s > 0) ? 0 : CAP;
    const r = (i, j, k) => { if (d[j] + k < d[i]) d[i] = d[j] + k; }; for (let i = 0; i < n; i++) { const x = i & 255; if (x) r(i, i - 1, 1); if (i > 255) { r(i, i - 256, 1); if (x) r(i, i - 257, 1.41); if (x < 255) r(i, i - 255, 1.41); } }
    for (let i = n - 1; i >= 0; i--) { const x = i & 255; if (x < 255) r(i, i + 1, 1); if (i < n - 256) { r(i, i + 256, 1); if (x) r(i, i + 255, 1.41); if (x < 255) r(i, i + 257, 1.41); } }
    for (let i = 0; i < n; i++) if (d[i]) sd[i] = s * (d[i] >= CAP ? CAP * cell : (d[i] - .5) * cell); }
  const I = new Float32Array(257 * 257), sand = new Float32Array(n); for (let y = 0; y < 256; y++) for (let x = 0, t = 0; x < 256; x++) { const i = y * 256 + x; t += sd[i] > 0 && sd[i] < 320 && px[i * 4] > 165 && px[i * 4 + 1] > 150 && px[i * 4] > px[i * 4 + 2] * 1.12 ? 1 : 0; I[(y + 1) * 257 + x + 1] = I[y * 257 + x + 1] + t; }
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) { const a = Math.max(0, x - 9), b = Math.min(256, x + 10), c = Math.max(0, y - 9) * 257, d = Math.min(256, y + 10) * 257; sand[y * 256 + x] = Math.min(1, (I[d + b] - I[c + b] - I[d + a] + I[c + a]) / ((b - a) * (d - c) / 257) * 9); }
  return { sd, sand };
}
const canvas2d = (w, h) => new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true });

function terrainExtra(s) {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aH, aA, aC; varying float vC; varying float vA; varying float vH; varying float vS; varying vec2 vT; varying vec2 vG; attribute vec2 aG;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvH=aH; vC=aC; vA=aA; vS=normalize((modelMatrix*vec4(normal,0.)).xyz).y; vT=uv; vG=aG;');
  s.uniforms.uPr = World.pracas; s.uniforms.uTile = this.userData.uTile; s.uniforms.uNightMap = World.nightMap; s.uniforms.uGround = G.uGround; s.uniforms.uTc = uTc;
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying float vC; uniform vec4 uPr[16]; float hash21(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
    uniform sampler2D uDetail, uNightMap, uCov; uniform vec4 uTile; uniform float uCover,uBase,uTop,uWet; uniform vec2 uCloudOff; varying float vH, vS, vA; varying vec2 vT, vG; float gWater; vec2 gB=vec2(0.);
${GROUND_GLSL}`)
    .replace('#include <map_fragment>', `
    float dist=length(vRel); vec3 tx=dist<14000.?bicubic(map,vT):texture2D(map,vT).rgb;
    float lum=dot(tx,vec3(.3,.55,.15)), flat_=smoothstep(.9975,.9995,vS+dot(vRel.xz,vRel.xz)*1.3e-14);
    float sea=smoothstep(1.5,-.5,vH)*smoothstep(-.004,.004,tx.b-tx.r*1.05)*(1.-smoothstep(.18,.35,lum));
    float lake=flat_*smoothstep(.002,.009,tx.b-max(tx.g*.97,tx.r*1.2))*(1.-smoothstep(.05,.14,lum))*step(12.,uTile.w);
    if(uTile.w>12.5&&abs(vC)<399.) sea=smoothstep(2.5,-2.5,vC); gWater=max(sea,lake*step(0.,vC));
    vec3 g=tx*1.9/(1.+tx*2.4)+.004; g.b*=mix(.66,1.,smoothstep(.02,.14,lum)); g.r*=mix(1.12,1.,smoothstep(.02,.1,lum));
    g=mix(g, mix(vec3(.085,.105,.038),g*vec3(.75,.85,.5),.3), vA*(1.-gWater)*.85);
    float near=1.-smoothstep(2500.,9000.,dist), shoal=0., foam=0.;
    if(near>0.&&uTile.x>.5){
      vec2 q=vT*uTile.y; float mx=max(tx.r,max(tx.g,tx.b)), mn=min(tx.r,min(tx.g,tx.b)), sat=(mx-mn)/max(mx,.01);
      float green=smoothstep(-.01,.12,(tx.g-max(tx.r*.97,tx.b))/max(mx,.01)), dk=1.-smoothstep(.035,.075,lum);
      float wF=max(green,1.-smoothstep(.02,.04,lum))*dk, wG=green*(1.-dk), wU=(1.-green)*smoothstep(.028,.05,lum)*(1.-smoothstep(.3,.45,lum))*smoothstep(.9,.985,vS)*smoothstep(.52,.3,sat), wS=max(0.,1.-wF-wG-wU);
      float ak=vA*(1.-gWater); wG=mix(wG,1.,ak); wU*=1.-ak; wF*=1.-ak; wS*=1.-ak; float rock=1.-smoothstep(.72,.86,vS); wS+=rock*2.; float sw=wF+wG+wU+wS;
      float m1=texture2D(uDetail,q*3.).b-.5; vec3 d=vec3(0.);
      float f1=1.-smoothstep(120.,900.,dist);
      if(wG>.01) d+=wG*mix(gtx(q*36.,0.), gtx(q*150.,0.), f1*.6);
      if(wF>.01) d+=wF*mix(gtx(q*9.,1.), gtx(q*23.,1.), f1*.45)*1.25;
      if(wU>.01){ float lg=smoothstep(2600.,4600.,dist); vec3 qt=mix(gtx(q*41.,3.)*vec3(.92,.88,.80),gtx(q*36.,0.)*vec3(.62,.80,.45),smoothstep(.42,.58,texture2D(uDetail,q*61.).r)); d+=wU*mix(qt,gtx(q*8.,2.)*1.06,lg); } // de perto há casas em 3D: quintal no chão, telhado pintado só ao longe
      vec2 qs=mix(q,vec2(q.x+q.y,vH/1200.),smoothstep(.12,.4,1.-vS)); if(wS>.01){ vec4 k1=tc(qs*420.,8.), k2=tc(qs*47.,9.); d+=wS*mix(gtx(qs*14.,3.), gtx(qs*90.,3.), f1*.6)*(1.+(k1.a-.5)*1.1*f1+(k2.a-.5)*.7); gB+=wS/sw*((k1.rg-.5)*f1+(k2.rg-.5)*.8)*1.1; }
      d/=sw; float u=wU/sw; vec3 gb=mix(g,vec3(dot(g,vec3(.33))*1.1+.035),u*.55); g=mix(g, gb*d*(1.+m1*.35), near*(1.-gWater));
      float pr=0.; vec2 pp=vec2(0.), pc=vec2(0.); float pd=1e3; // praça em volta dos monumentos
      for(int i=0;i<8;i++){ vec4 A=uPr[i*2], Z=uPr[i*2+1]; if(Z.z<=0.) continue; vec2 w=(vRel+cameraPosition).xz-A.xy, l=vec2(w.x*A.z-w.y*A.w,w.x*A.w+w.y*A.z)-Z.xy; float k=length(max(abs(l)-Z.zw,0.)); if(k<pd){ pd=k; pp=l; pc=Z.zw; } }
      pr=(1.-smoothstep(60.,62.,pd))*(1.-gWater); 
      if(pr>.01){ float e=max(fwidth(pp.x),fwidth(pp.y))+1e-3, fn=1.-smoothstep(60.,420.,dist); 
        vec4 n2=texture2D(uDetail,pp/37.), n3=texture2D(uDetail,pp/140.), tk=tc(pp/2.6,6.), ta=tc(pp/3.1,5.);
        vec2 j=abs(fract(pp/1.5)-.5)*1.5, J=abs(fract(pp/9.)-.5)*9.; float ju=(1.-smoothstep(.02,.02+e,min(.75-j.x,.75-j.y)))*fn, fx=1.-smoothstep(.45-e*.5,.45+e*.5,min(4.5-J.x,4.5-J.y)); // lajes de 1,5 m e faixas escuras a cada 9 m
        float lj=hash21(floor(pp/1.5)); vec3 pd_=vec3(.30,.275,.235)*(.88+.2*n2.r+(lj-.5)*.16*fn)*(1.+(tk.a-.5)*.7*fn)*(1.-.4*ju); pd_=mix(pd_,vec3(.19,.17,.15),fx*.75);
        vec3 gr=vec3(.062,.098,.030)*(.75+.5*n3.r)*mix(gtx(pp/11.,0.),gtx(pp/2.7,0.),.5*fn); 
        vec2 ca=min(abs(pp),abs(abs(pp)-pc*.5-vec2(30.))); float cm=smoothstep(2.6+e,2.6,min(ca.x,ca.y)), fo=smoothstep(19.-e*.5,19.+e*.5,pd); // canteiros a partir de 19 m, cortados por caminhos
        vec3 c=mix(pd_,gr,fo*(1.-cm)); float mf=max(1.-smoothstep(.16,.16+e,abs(pd-19.)),0.)*(1.-cm); 
        c=mix(c,pd_,smoothstep(43.-e*.5,43.+e*.5,pd)); float ro=smoothstep(47.-e*.5,47.+e*.5,pd)*(1.-smoothstep(57.-e*.5,57.+e*.5,pd));
        vec3 as=vec3(.060,.060,.062)*(.85+.3*n3.r)*(1.+(ta.a-.5)*.9*fn); float ang=pp.x+pp.y; as=mix(as,vec3(.46,.45,.4),(1.-smoothstep(.09,.09+e,abs(pd-52.)))*step(fract(ang/8.),.5)*.6); c=mix(c,as,ro);
        mf=max(mf,1.-smoothstep(.14,.14+e,min(abs(pd-47.),abs(pd-57.)))); c=mix(c,vec3(.36,.35,.33),mf*.8);
        gB=mix(gB,mix(tk.rg-.5,vec2(0.),fo*(1.-cm))*fn*.7,pr); g=mix(g,c,pr); }
      float ru=(1.-pr)*smoothstep(.3,.6,u)*(1.-smoothstep(1800.,4200.,dist))*(1.-gWater);
      if(ru>.01){ // asfalto, calçada e sinalização desenhados em alta resolução
        vec2 c=q*16., a=c-floor(c+.5), b=abs(a), w=fwidth(c)+1e-5; float e=max(w.x,w.y), rd=min(b.x,b.y); bool alongX=b.y<b.x; float s=alongX?b.y:b.x, t=alongX?b.x:b.y, l=alongX?c.x:c.y; float cross_=step(t,.07);
        vec4 n1=texture2D(uDetail,q*2400.), n2=texture2D(uDetail,q*130.), n3=texture2D(uDetail,q*19.); float fg=1.-smoothstep(60.,420.,dist);
        vec3 as=vec3(.058,.058,.060)*(.82+.36*n3.r)*(1.+(n1.r-.5)*.12*fg); as*=1.+.22*exp(-pow((abs(s-.033)-.011)*190.,2.))-.16*exp(-pow((s-.033)*210.,2.))*n2.r; // trilha dos pneus e óleo
        vec4 ta=tc(q*430.,5.)*.5+tc(mat2(.8,.6,-.6,.8)*q*171.,5.)*.5; as*=vec3(1.1,1.04,.95)*(1.+(ta.a-.5)*1.3*fg); as*=1.-.45*fg*smoothstep(.018,.004,abs(n2.g-.5)); as*=mix(1.,.62,smoothstep(.66,.68,n3.b)); // rachaduras e remendos
        #define FX(x,h) (1.-smoothstep(h-e*.6,h+e*.6,abs(x)))
        float mk=FX(s,.0016)*step(fract(l*13.),.5)+FX(s-.0585,.0011); mk*=1.-cross_; mk*=step(.112,t); mk=max(mk,step(.076,t)*step(t,.098)*step(s,.056)*step(fract(s*62.),.5)*step(.07,t)); mk=max(mk,step(.104,t)*step(t,.108)*step(s,.056));
        float far=smoothstep(.0015,.02,e); as=mix(as,vec3(.46,.45,.4),mk*(.55+.4*n2.b)*(1.-far));
        float jt=1.-.35*fg*max(FX(fract(c.x*38.)-.5,.03),FX(fract(c.y*38.)-.5,.03)); vec4 tk=tc(q*340.,6.); vec3 sw2=vec3(.21,.205,.195)*(.85+.3*n2.r)*(1.+(tk.a-.5)*.9*fg)*jt;
        float ro=1.-smoothstep(.066-e*.5,.066+e*.5,rd), sd=1.-smoothstep(.092-e*.5,.092+e*.5,rd); float curb=FX(rd-.0672,.0013)*(1.-far);
        vec3 st=mix(sw2,as,ro); st=mix(st,vec3(.34,.335,.32),curb); gB=mix(gB,mix(tk.rg-.5,(ta.rg-.5)*.8,ro)*fg,ru*sd); g=mix(g,st,ru*sd); }
      float cn=texture2D(uDetail,q*1.7).r, ds=vC+(texture2D(uDetail,q*23.).g-.5)*7.; // orla: areia, areia molhada, espuma e água rasa
      if(vC>-160.&&vC<399.&&vA<.5){
        float br=smoothstep(.3,.42,lum)*smoothstep(1.12,1.4,tx.r/max(tx.b,.01)), fl=smoothstep(.9,.97,vS)*(1.-smoothstep(9.,14.,vH));
        float sand=max(br*(1.-smoothstep(130.,190.,ds)),(1.-smoothstep(42.,66.,ds))*smoothstep(.05,.1,lum))*fl*(1.-gWater);
        vec4 s1=texture2D(uDetail,q*1900.), s2=texture2D(uDetail,q*210.); float nf=1.-smoothstep(80.,500.,dist);
        vec3 sc=mix(vec3(.60,.46,.27),g,.22)*(.9+.2*s2.r)*(1.+(s1.r-.5)*.07*nf); vec4 ts=tc(q*640.,7.)*.5+tc(mat2(.6,-.8,.8,.6)*q*233.,7.)*.5; sc*=1.+(ts.a-.5)*.8*nf; sc*=1.-.12*nf*smoothstep(.5,.62,s2.b); gB=mix(gB,((ts.rg-.5)*.45+(texture2D(uDetail,mat2(.8,-.6,.6,.8)*q*83.).rg-.5)*.5)*nf,sand); // pegadas
        float wet=1.-smoothstep(3.,15.+6.*sin(uTime*.35+cn*9.),ds); sc=mix(sc,sc*vec3(.5,.47,.45),wet); g=mix(g,sc,sand);
        vec3 rk=vec3(.16,.145,.125)*gtx(q*30.,3.); g=mix(g,rk,(1.-sand)*(1.-smoothstep(5.,14.,ds))*(1.-gWater)*.7);
        shoal=gWater*smoothstep(-150.,-4.,vC); float ph=vC*.115+uTime*.42+cn*7.+s2.g*1.2, cr=pow(.5+.5*sin(ph),14.);
        float fn=(texture2D(uDetail,mat2(.8,.6,-.6,.8)*q*260.+uTime*.003).r+texture2D(uDetail,mat2(.96,-.28,.28,.96)*q*97.-uTime*.002).g)*.3+texture2D(uDetail,mat2(.6,-.8,.8,.6)*q*730.-uTime*.004).b*.2+texture2D(uDetail,mat2(.28,.96,-.96,.28)*q*31.).r*.2; 
        foam=gWater*smoothstep(-58.,-10.,vC)*cr*smoothstep(.36,.6,fn)*1.2+(1.-smoothstep(1.,5.5,abs(ds-1.-3.*sin(uTime*.35+cn*9.))))*smoothstep(.35,.58,fn); foam=clamp(foam,0.,1.)*(1.-smoothstep(1500.,5000.,dist)*.5); }
    }
    g=mix(g, vec3(.006,.022,.034)+tx*.35+shoal*near*vec3(.035,.15,.135), gWater); g=mix(g,vec3(.78,.82,.82),foam*near); gWater*=1.-foam*near*.85;
    g*=1.-uWet*.3*(1.-gWater);
    diffuseColor.rgb=g;`)
    .replace('#include <normal_fragment_maps>', `
    gB*=1.-gWater; normal=normalize(normal-(viewMatrix*vec4(gB.x,0.,gB.y,0.)).xyz);
    vec2 wv=vec2(0.);
    if(gWater>.01){ float tq=uTime; vec2 q=vT*uTile.y; 
      float k1=1.-smoothstep(1500.,9000.,dist), k2=1.-smoothstep(150.,900.,dist);
      vec4 a=texture2D(uDetail,mat2(.8,.6,-.6,.8)*q*9.+vec2(tq*.004,tq*.0027)), a2=texture2D(uDetail,mat2(.28,-.96,.96,.28)*q*5.3-vec2(tq*.003,tq*.002)), b=texture2D(uDetail,mat2(.6,-.8,.8,.6)*q*31.-vec2(tq*.011,-tq*.007)); a=mix(a,a2,.25+.5*smoothstep(.35,.65,texture2D(uDetail,mat2(.96,.28,-.28,.96)*q*1.37).r)); vec4 c=texture2D(uDetail,q*170.+vec2(-tq*.05,tq*.04));
      wv=((a.rg-.5)*.10+(b.ba-.5)*.16*(1.-smoothstep(500.,2600.,dist)))*k1+(c.gb-.5)*.2*k2; if(uTile.x<.5) wv*=0.;
      normal=normalize(normal+ (viewMatrix*vec4(wv.x,0.,wv.y,0.)).xyz*gWater); }`)
    .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      vec2 cp=vRel.xz+cameraPosition.xz+uCloudOff+uSun.xz/max(uSun.y,.12)*(uBase-max(0.,uAlt+vRel.y));
      float cs=texture2D(uCov,cp/48000.).r*.75+texture2D(uCov,cp/12000.+.37).g*.25; cs=clamp((cs-(1.-uCover))/max(.12,uCover*.55),0.,1.);
      float sh=1.-smoothstep(.05,.7,cs)*.72; reflectedLight.directDiffuse*=sh;`)
    .replace('#include <opaque_fragment>', `
      if(gWater>.01){ vec3 wn=normalize(inverseTransformDirection(normal,viewMatrix)); vec3 vd=normalize(vRel), rf=reflect(vd,wn); rf.y=abs(rf.y)+.015; rf=normalize(rf);
        float fr=.02+.98*pow(1.-clamp(-dot(vd,wn),0.,1.),5.); fr=min(fr,.75);
        vec3 sk=skyLut(rf).rgb; sk=mix(sk,vec3(dot(sk,vec3(.33)))*1.1,uCover*.4); float gl=pow(max(dot(normalize(rf),uSun),0.),mix(180.,60.,smoothstep(500.,9000.,dist)));
        outgoingLight=mix(outgoingLight, outgoingLight*(1.-fr)+sk*fr+uSunCol*gl*.55*sh*step(0.,uSun.y), gWater); }
      if(uNight>0.){ float ci=texture2D(uNightMap,vG).r; ci=smoothstep(.03,.6,ci)*(1.-gWater)*(1.-vA); 
        float grid=texture2D(uDetail,vT*uTile.y*90.).b; float sp=uTile.x>.5?mix(1.,smoothstep(.62,.8,grid)*3.6,1.-smoothstep(9000.,30000.,dist)):1.;
        if(uTile.x>.5){ vec2 k=vT*uTile.y*16., a=k-floor(k+.5), l=k*2.-floor(k*2.+.5); float pl=exp(-l.x*l.x*9.-a.y*a.y*110.)+exp(-l.y*l.y*9.-a.x*a.x*110.); sp=mix(pl*3.2+.12,sp,smoothstep(500.,2200.,dist)); }
        outgoingLight+=uNight*(1.-uLate*.68)*ci*mix(vec3(.12+lum*3.),diffuseColor.rgb*5.5+.02,uTile.x*(1.-smoothstep(700.,2600.,dist)))*sp*mix(mix(vec3(1.,.6,.28),vec3(1.,.8,.56),1.-smoothstep(800.,5000.,dist)),vec3(.92,.95,1.),smoothstep(.4,.6,texture2D(uDetail,vT*uTile.y*7.).r))*.5; }
      #include <opaque_fragment>`);
}

export class World {
  static nightMap = { value: null };
  static pracas = { value: Array.from({ length: 16 }, () => new THREE.Vector4()) }; // 8 monumentos: (x, z, cos, sen) e (centro, meia largura)
  constructor(scene, opts) {
    this.group = new THREE.Group(); this.group.matrixAutoUpdate = false; this.group.matrixWorldAutoUpdate = false; scene.add(this.group);
    this.M = new Array(9); this.A = [0, 0, 0]; this.lat = this.lon = this.alt = 0;
    this.elev = new Map(); this.queue = []; this.active = 0; this.frame = 0; this.quality = opts.lod || 1.9; this.fails = 0; this.offline = false; this.online = 0;
    this.ready = []; this.tiles = 0; this.bytes = 0; this.onTile = null; this.onDispose = null;
  }
  async init(progress) {
    const img = async f => createImageBitmap(await (await local(f)).blob());
    const [bm, night, topo] = await Promise.all(['data/earth-blue-marble.jpg', 'data/earth-night.jpg', 'data/earth-topology.png'].map(img));
    this.blue = bm; const nc = canvas2d(2048, 1024); nc.drawImage(night, 0, 0, 2048, 1024); night.close();
    const t = new THREE.CanvasTexture(nc.canvas); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 4; World.nightMap.value = t;
    const tc = canvas2d(2048, 1024); tc.drawImage(topo, 0, 0); const d = tc.getImageData(0, 0, 2048, 1024).data; this.topo = new Uint8Array(2048 * 1024); for (let i = 0; i < this.topo.length; i++) this.topo[i] = d[i * 4];
    this.airports = (await (await local('data/airports.json')).json()).map(a => ({ id: a[0], iata: a[1], name: a[2], city: a[3], cc: a[4], lat: a[5] * RAD, lon: a[6] * RAD, elev: a[7], size: a[8], runs: a[9].map(r => {
      const o = { a: r[0], b: r[1], lat1: r[2] * RAD, lon1: r[3] * RAD, lat2: r[4] * RAD, lon2: r[5] * RAD, w: r[6], paved: r[7], lit: r[8] }; o.len = distance(o.lat1, o.lon1, o.lat2, o.lon2); return o; }) }));
    this.cells = new Map(); for (const a of this.airports) { const k = this.cell(a.lat, a.lon); (this.cells.get(k) || this.cells.set(k, []).get(k)).push(a); }
    this.roots = []; for (let x = 0; x < 4; x++) for (let y = 0; y < 4; y++) this.roots.push(this.node(2, x, y));
    // calotas polares, fora do alcance do Mercator
    const wt = new THREE.DataTexture(new Uint8Array([175, 182, 190, 255]), 1, 1); wt.colorSpace = THREE.SRGBColorSpace; wt.needsUpdate = true;
    this.caps = [1, -1].map(s => { const g = new THREE.BufferGeometry(), p = [], n = [], ix = [], K = 48, J = 6, c = [0, 0, s * R]; for (let j = 0; j <= J; j++) for (let i = 0; i <= K; i++) { const la = s * (90 - 5.05 * j / J) * RAD, q = ecef(la, i / K * 2 * Math.PI, -5); p.push(q[0] - c[0], q[1] - c[1], q[2] - c[2]); const l = Math.hypot(...q); n.push(q[0] / l, q[1] / l, q[2] / l); if (i < K && j < J) { const v = j * (K + 1) + i; ix.push(v, v + K + 1, v + 1, v + 1, v + K + 1, v + K + 2); } }
      g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setIndex(ix); const m = new THREE.Mesh(g, patch(new THREE.MeshLambertMaterial({ color: 0xdfe8f0, side: THREE.DoubleSide }))); m.userData.c = c; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.frustumCulled = false; this.group.add(m); return m; });
  }
  cell(lat, lon) { return Math.floor(lat / RAD) * 1000 + Math.floor(lon / RAD); }
  near(lat, lon, deg = 1) { // aeroportos em volta
    const o = [], a = Math.floor(lat / RAD), b = Math.floor(lon / RAD), w = Math.min(20, Math.ceil(deg / Math.max(.1, Math.cos(lat))));
    for (let i = -Math.ceil(deg); i <= Math.ceil(deg); i++) for (let j = -w; j <= w; j++) { const c = this.cells.get((a + i) * 1000 + ((b + j + 540) % 360 - 180)); if (c) o.push(...c); }
    return o;
  }
  // distância até o eixo da pista (m), coordenadas planas locais
  runDist(r, lat, lon) {
    const k = Math.cos(r.lat1), x = (lon - r.lon1) * k * R, y = (lat - r.lat1) * R, X = (r.lon2 - r.lon1) * k * R, Y = (r.lat2 - r.lat1) * R, t = clamp((x * X + y * Y) / (X * X + Y * Y), 0, 1);
    return Math.hypot(x - X * t, y - Y * t);
  }
  flatten(list, lat, lon, h) {
    for (const a of list) { if (Math.abs(a.lat - lat) > .0011) continue;
      let d = 1e9; for (const r of a.runs) d = Math.min(d, this.runDist(r, lat, lon));
      if (d > 1500) continue; const w = h <= 0 ? 1 - smooth(90, 220, d) : 1 - smooth(350, 1500, d); h = lerp(h, a.elev, w); }
    return h;
  }
  frameAt(lat, lon, alt) { this.lat = lat; this.lon = lon; this.alt = alt; basis(lat, lon, this.M); ecef(lat, lon, alt, this.A); }
  place(obj, c, B) { // B: base local da âncora; sem B o objeto já está em ECEF
    const M = this.M, e = obj.matrixWorld.elements, dx = c[0] - this.A[0], dy = c[1] - this.A[1], dz = c[2] - this.A[2];
    for (let r = 0; r < 3; r++) { const a = M[r * 3], b = M[r * 3 + 1], d = M[r * 3 + 2];
      for (let k = 0; k < 3; k++) e[k * 4 + r] = B ? a * B[k * 3] + b * B[k * 3 + 1] + d * B[k * 3 + 2] : (k === 0 ? a : k === 1 ? b : d);
      e[12 + r] = a * dx + b * dy + d * dz; }
    e[3] = e[7] = e[11] = 0; e[15] = 1; 
  }
  node(z, x, y) {
    const s = 1 / (1 << z), lat = invMercY((y + .5) * s), lon = (x + .5) * s * 2 * Math.PI - Math.PI;
    return { z, x, y, s, lat, lon, size: 2 * Math.PI * R * Math.cos(lat) * s, c: ecef(lat, lon, 0), st: 0, used: 0, kids: null, mesh: null };
  }
  async elevation(z, x, y) {
    const k = z + '/' + x + '/' + y; let e = this.elev.get(k);
    if (e) { this.elev.delete(k); this.elev.set(k, e); return e; }
    e = (async () => {
      const b = await (await this.get(ELV(z, x, y))).blob(), bmp = await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
      const c = this.ec || (this.ec = canvas2d(256, 256)); c.drawImage(bmp, 0, 0); bmp.close(); const d = c.getImageData(0, 0, 256, 256).data, o = new Float32Array(65536);
      for (let i = 0; i < 65536; i++) o[i] = d[i * 4] * 256 + d[i * 4 + 1] + d[i * 4 + 2] / 256 - 32768; despike(o, 256, 156543 * Math.cos(Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + .5) / 2 ** z)))) / 2 ** z); return o;
    })();
    this.elev.set(k, e); e.catch(() => this.elev.delete(k)); if (this.elev.size > 90) this.elev.delete(this.elev.keys().next().value); return e;
  }
  async get(url) { const c = new AbortController(), t = setTimeout(() => c.abort(), 12000); try { const r = await fetch(url, { signal: c.signal }); if (!r.ok) throw Error(r.status); return r; } finally { clearTimeout(t); } }
  offHeight(lat, lon) { // relevo reserva: topografia global + fractal
    const u = (lon / (2 * Math.PI) + .5) * 2048 - .5, v = (.5 - lat / Math.PI) * 1024 - .5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, T = (p, q) => this.topo[clamp(q, 0, 1023) * 2048 + ((p + 2048) & 2047)];
    const g = (T(i, j) * (1 - a) + T(i + 1, j) * a) * (1 - b) + (T(i, j + 1) * (1 - a) + T(i + 1, j + 1) * a) * b; if (g < 1.5) return -20;
    let n = 0, am = 1, f = 40; const vn = (x, y) => { const p = Math.floor(x), q = Math.floor(y), s = x - p, t = y - q, m = s * s * (3 - 2 * s), w = t * t * (3 - 2 * t); return (hash(p, q) * (1 - m) + hash(p + 1, q) * m) * (1 - w) + (hash(p, q + 1) * (1 - m) + hash(p + 1, q + 1) * m) * w; };
    for (let o = 0; o < 8; o++) { n += am * (vn(lat * f * 2 + 99, lon * f * 2) - .5); am *= .5; f *= 2.1; }
    return Math.max(1, g * 24 + n * (40 + g * 11));
  }
  async load(n) {
    let bmp, el = null, ez, ex, ey, off = this.offline;
    if (!off) try {
      ez = Math.min(12, Math.max(0, n.z - 3)); const sh = n.z - ez; ex = n.x >> sh; ey = n.y >> sh;
      const [r, e] = await Promise.all([this.get(SAT(n.z, n.x, n.y)).then(r => r.blob()).then(b => createImageBitmap(b, { colorSpaceConversion: 'none' })), this.elevation(ez, ex, ey)]);
      bmp = r; el = e; this.fails = 0; this.online++;
    } catch (e) { if (++this.fails > 8) { this.offline = true; this.offT = performance.now(); this.onOffline?.(true); } else { n.st = 0; n.retry = performance.now() + 1500 + 1500 * this.fails; return; } off = true; }
    if (off) { const c = new OffscreenCanvas(256, 256), g = c.getContext('2d'), y0 = (.5 - invMercY(n.y * n.s) / Math.PI) * 2048, y1 = (.5 - invMercY((n.y + 1) * n.s) / Math.PI) * 2048; g.imageSmoothingQuality = 'high'; g.drawImage(this.blue, n.x * n.s * 4096, y0, 4096 * n.s, Math.max(.05, y1 - y0), 0, 0, 256, 256); bmp = c.transferToImageBitmap(); n.off = true; }
    this.ready.push({ n, bmp, el, ez });
  }
  build({ n, bmp, el, ez }) {
    const cnt = ROW * ROW + 4 * ROW, P = new Float32Array(cnt * 3), Nn = new Float32Array(cnt * 3), UV = new Float32Array(cnt * 2), G = new Float32Array(cnt * 2), H = new Float32Array(cnt), AA = new Float32Array(cnt), CC = new Float32Array(cnt).fill(400), E = ROW + 2, hs = new Float32Array(E * E), raw = new Float32Array(E * E);
    const ap = n.z >= 9 ? this.near(n.lat, n.lon, 1).filter(a => Math.abs(a.lat - n.lat) * R < n.size + 6000 && Math.abs(a.lon - n.lon) * R * Math.cos(n.lat) < n.size + 6000) : [];
    const sh = el ? n.z - ez : 0, k = 1 << sh, ox = n.x - ((n.x >> sh) << sh), oy = n.y - ((n.y >> sh) << sh);
    if (n.z === 13 && el && bmp) { const c = this.cc ||= canvas2d(256, 256); c.drawImage(bmp, 0, 0, 256, 256); n.coast = coastField(c.getImageData(0, 0, 256, 256).data, (x, y) => el[Math.min(255, ((oy + y / 256) / k * 256) | 0) * 256 + Math.min(255, ((ox + x / 256) / k * 256) | 0)], n.size / 256, this.ponte?.(n)); }
    let cn = n; while (cn && cn.z > 13) cn = cn.up; const co = cn?.coast, ck = 1 << (n.z - 13), cox = cn?.x, coy = cn?.y;
    for (let j = -1; j <= N + 1; j++) { const la = invMercY((n.y + j / N) * n.s);
      for (let i = -1; i <= N + 1; i++) { const lo = (n.x + i / N) * n.s * 2 * Math.PI - Math.PI; let h;
        if (el) { const u = clamp((ox + i / N) / k * 256 - .5, 0, 254.999), v = clamp((oy + j / N) / k * 256 - .5, 0, 254.999), a = u | 0, b = v | 0, p = u - a, q = v - b, o = b * 256 + a; h = (el[o] * (1 - p) + el[o + 1] * p) * (1 - q) + (el[o + 256] * (1 - p) + el[o + 257] * p) * q; } else h = this.offHeight(la, lo);
        const id = (j + 1) * E + i + 1; raw[id] = h; if (co) { const u = clamp((n.x + i / N) / ck - cox, 0, 1) * 255, v = clamp((n.y + j / N) / ck - coy, 0, 1) * 255, a = Math.min(u | 0, 254), b = Math.min(v | 0, 254), p = u - a, q = v - b, o = b * 256 + a, S = D => (D[o] * (1 - p) + D[o + 1] * p) * (1 - q) + (D[o + 256] * (1 - p) + D[o + 257] * p) * q, sd = S(co.sd);
          if (sd < 0) h = raw[id] = -.05 - Math.min(3, -sd * .08) * (1 - smooth(150, 400, -sd)); /* só a beirada afunda: longe da costa o mar fica no zero, igual aos tiles vizinhos */ else { h = raw[id] = Math.max(h, .35 + Math.min(2, sd * .03)); const w = S(co.sand); if (w > 0) h = raw[id] = lerp(h, Math.min(h, .35 + sd * .03 + Math.max(0, sd - 260) * .3), w); } if (i >= 0 && j >= 0 && i <= N && j <= N) CC[j * ROW + i] = sd; }
        h = Math.max(0, h); hs[id] = ap.length ? this.flatten(ap, la, lo, raw[id] <= 0 ? 0 : h) : h; } }
    const ht = new Float32Array(ROW * ROW), st = n.size / N, t = [0, 0, 0]; let mx = 0;
    for (let j = 0; j <= N; j++) { const la = invMercY((n.y + j / N) * n.s), cl = Math.cos(la), sl = Math.sin(la);
      for (let i = 0; i <= N; i++) { const lo = (n.x + i / N) * n.s * 2 * Math.PI - Math.PI, id = (j + 1) * E + i + 1, v = j * ROW + i, h = hs[id]; ht[v] = h; mx = Math.max(mx, h);
        ecef(la, lo, h, t); P[v * 3] = t[0] - n.c[0]; P[v * 3 + 1] = t[1] - n.c[1]; P[v * 3 + 2] = t[2] - n.c[2];
        let e = (hs[id - 1] - hs[id + 1]) / (2 * st), s = (hs[id + E] - hs[id - E]) / (2 * st), l = 1 / Math.hypot(e, s, 1); e *= l; s *= l; const c = Math.cos(lo), q = Math.sin(lo);
        Nn[v * 3] = -q * e - sl * c * s + cl * c * l; Nn[v * 3 + 1] = c * e - sl * q * s + cl * q * l; Nn[v * 3 + 2] = cl * s + sl * l;
        UV[v * 2] = i / N; UV[v * 2 + 1] = j / N; G[v * 2] = lo / (2 * Math.PI) + .5; G[v * 2 + 1] = .5 - la / Math.PI; H[v] = raw[id] <= 0 && h > 1 ? 5 : raw[id]; if (raw[id] <= 0 && h > 1) CC[v] = 400; if (ap.length) { let d = 1e9; for (const a of ap) for (const r of a.runs) d = Math.min(d, this.runDist(r, la, lo) / (a.size > 1 ? 1 : .55)); AA[v] = 1 - smooth(190, 330, d); } } }
    const skirt = n.size * .03 + 20; const f = [i => i, i => N * ROW + i, i => i * ROW, i => i * ROW + N];
    for (let e = 0; e < 4; e++) for (let i = 0; i <= N; i++) { const s = f[e](i), d = ROW * ROW + e * ROW + i; for (let c = 0; c < 3; c++) { P[d * 3 + c] = P[s * 3 + c] - n.c[c] / R * skirt; Nn[d * 3 + c] = Nn[s * 3 + c]; } UV[d * 2] = UV[s * 2]; UV[d * 2 + 1] = UV[s * 2 + 1]; G[d * 2] = G[s * 2]; G[d * 2 + 1] = G[s * 2 + 1]; H[d] = H[s]; CC[d] = CC[s]; AA[d] = AA[s]; }
    const g = new THREE.BufferGeometry(); g.setIndex(INDEX); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Nn, 3)); g.setAttribute('uv', new THREE.BufferAttribute(UV, 2)); g.setAttribute('aG', new THREE.BufferAttribute(G, 2)); g.setAttribute('aH', new THREE.BufferAttribute(H, 1)); g.setAttribute('aC', new THREE.BufferAttribute(CC, 1)); g.setAttribute('aA', new THREE.BufferAttribute(AA, 1));
    g.computeBoundingSphere();
    const tx = new THREE.Texture(bmp); tx.colorSpace = THREE.SRGBColorSpace; tx.flipY = false; tx.anisotropy = 4; tx.generateMipmaps = true; tx.minFilter = THREE.LinearMipmapLinearFilter; tx.needsUpdate = true;
    const m = new THREE.MeshLambertMaterial({ map: tx }); m.userData.uTile = { value: new THREE.Vector4(n.z >= 11 ? 1 : 0, Math.pow(2, 15 - n.z), 0, n.z) }; patch(m, terrainExtra.bind(m)); m.customProgramCacheKey = () => 'terrain';
    const mesh = new THREE.Mesh(g, m); mesh.matrixAutoUpdate = false; mesh.matrixWorldAutoUpdate = false; mesh.receiveShadow = true; mesh.visible = false;
    n.mesh = mesh; n.h = ht; n.sd = CC; n.max = mx; n.bmp = bmp; n.st = 2; this.group.add(mesh); this.tiles++;
    if (n.z < ZMAX) tx.onUpdate = () => { bmp.close?.(); n.bmp = null; tx.onUpdate = null; };
  }
  free(n) { if (n.kids) { n.kids.forEach(k => this.free(k)); n.kids = null; } if (n.mesh) { this.onDispose?.(n); this.group.remove(n.mesh); n.mesh.geometry.dispose(); n.mesh.material.map.dispose(); n.mesh.material.dispose(); n.bmp?.close?.(); n.mesh = null; this.tiles--; } n.st = -1; }
  visit(n) {
    n.used = this.frame; const ux = Math.abs(this.cx - (n.x + .5) * n.s), dx = Math.max(0, Math.min(ux, 1 - ux) - .5 * n.s) / n.s * n.size, dy = Math.max(0, Math.abs(this.cy - (n.y + .5) * n.s) - .5 * n.s) / n.s * n.size, d = Math.hypot(dx, dy, this.agl); n.d = d;
    if (n.st === 0 && !(n.retry > this.now)) { n.st = 1; this.queue.push(n); }
    if (n.st !== 2) return false;
    if (n.z < this.zCap && d < this.quality * n.size) {
      if (!n.kids) n.kids = [0, 1, 2, 3].map(i => this.node(n.z + 1, n.x * 2 + (i & 1), n.y * 2 + (i >> 1))), n.kids.forEach(k => k.up = n);
      let all = true; for (const k of n.kids) { if (k.st !== 2) all = false; }
      if (all) { for (const k of n.kids) this.visit(k); return true; }
      for (const k of n.kids) { k.used = this.frame; k.d = d; if (k.st === 0 && !(k.retry > this.now)) { k.st = 1; this.queue.push(k); } }
    } else if (n.kids && n.kids.every(k => this.frame - k.used > 240 && k.st !== 1)) { n.kids.forEach(k => this.free(k)); n.kids = null; }
    const gd = Math.hypot(dx, dy); if (gd < this.horizon + Math.sqrt(2 * R * (n.max || 0))) { this.draw.push(n); } return true;
  }
  update(lat, lon, alt, speed = 0) { // chamar depois de frameAt
    this.frame++; this.now = performance.now(); this.cx = mercX(lon); this.cy = mercY(lat); this.agl = Math.max(1, alt - this.height(lat, lon)); this.horizon = Math.sqrt(2 * R * Math.max(alt, 2)) + 3000; this.draw = [];
    this.zCap = speed > 60000 ? 8 : speed > 20000 ? 9 : speed > 6000 ? 10 : speed > 2500 ? 11 : speed > 900 ? 12 : ZMAX;
    if (this.offline && this.now - this.offT > 45000) this.tenta();
    for (const r of this.roots) this.visit(r);
    const b0 = performance.now(); while (this.ready.length && performance.now() - b0 < 3.5) { const r = this.ready.shift(); if (r.n.st === 1) this.build(r); else r.bmp.close?.(); }
    if (this.queue.length) { this.queue = this.queue.filter(n => { if (this.frame - n.used > 40) { n.st = 0; return false; } return true; }); this.queue.sort((a, b) => a.z * 2e4 + a.d - b.z * 2e4 - b.d); while (this.active < 12 && this.queue.length) { const n = this.queue.shift(); this.active++; this.load(n).finally(() => this.active--); } }
    for (const m of this.group.children) m.visible = false;
    for (const n of this.draw) { n.mesh.visible = true; this.place(n.mesh, n.c); }
    for (const c of this.caps) { if (Math.abs(lat) > 1.2 || alt > 2e5) { c.visible = true; this.place(c, c.userData.c); } }
  }
  tenta() { // o servidor de mapas voltou? resolve com sim ou não
    this.offT = performance.now(); return this.get(SAT(2, 1, 1) + '?r=' + (this.offT | 0)).then(() => { if (this.offline) { this.offline = false; this.fails = 0; this.onOffline?.(false); this.dropOffline(this.roots); } return true; }, () => false);
  }
  dropOffline(list) { for (const n of list) { if (n.kids) this.dropOffline(n.kids); if (n.off && !n.kids) { this.free(n); n.st = 0; n.off = false; } } }
  find(lat, lon) { const x = mercX(lon), y = mercY(lat); let n = this.roots[clamp(x * 4 | 0, 0, 3) * 4 + clamp(y * 4 | 0, 0, 3)]; while (n.kids) { const k = n.kids[(x >= (n.x + .5) * n.s ? 1 : 0) + (y >= (n.y + .5) * n.s ? 2 : 0)]; if (k.st !== 2) break; n = k; } return n.st === 2 ? n : null; }
  terrain(lat, lon) { const n = this.roots && this.find(lat, lon); if (!n) return 0; const u = clamp((mercX(lon) / n.s - n.x) * N, 0, N - 1e-4), v = clamp((mercY(lat) / n.s - n.y) * N, 0, N - 1e-4), i = u | 0, j = v | 0, a = u - i, b = v - j, o = j * ROW + i, h = n.h; return a + b < 1 ? h[o] + (h[o + 1] - h[o]) * a + (h[o + ROW] - h[o]) * b : h[o + ROW + 1] + (h[o + ROW] - h[o + ROW + 1]) * (1 - a) + (h[o + 1] - h[o + ROW + 1]) * (1 - b); }
  height(lat, lon) { // chão para a física: pista exata quando houver
    if (this.ap) for (const r of this.ap.runs) if (this.runDist(r, lat, lon) < 340) return this.ap.elev;
    return this.terrain(lat, lon);
  }
  shore(lat, lon) { const n = this.find(lat, lon); if (!n) return 400; const i = clamp(Math.round((mercX(lon) / n.s - n.x) * N), 0, N), j = clamp(Math.round((mercY(lat) / n.s - n.y) * N), 0, N); return n.sd[j * ROW + i]; }
  surface(lat, lon) { // grama possível aqui? (cor e altura relativa)
    const n = this.find(lat, lon), out = this.sf ||= { g: 0, c: [0, 0, 0] }; out.g = 0; if (!n || n.z < 12 || this.praca?.(lat, lon)) return out;
    if (n !== this.sn) { if (!n.bmp) return out; const c = this.sctx ||= canvas2d(64, 64); c.drawImage(n.bmp, 0, 0, 64, 64); this.spx = c.getImageData(0, 0, 64, 64).data; this.sn = n; }
    const u = clamp((mercX(lon) / n.s - n.x) * 64 | 0, 0, 63), v = clamp((mercY(lat) / n.s - n.y) * 64 | 0, 0, 63), o = (v * 64 + u) * 4, d = this.spx, r = d[o], g = d[o + 1], b = d[o + 2]; let field = false; if (this.shore(lat, lon) < 18) return out;
    if (this.ap) { const p = this.ap; if (p.mask) { const x = (lon - p.lon) * Math.cos(p.lat) * R, z = -(lat - p.lat) * R; for (const m of p.mask) { const X = x - m[0], Z = z - m[1], a = X * m[2] + Z * m[3], c = Math.abs(-X * m[3] + Z * m[2]); if (a > m[4] && a < m[5] && c < m[6]) return out; if (m[7] && a > -100 && a < m[5] + 100 && c < 190) field = true; } } }
    if (!field && (g - b) < g * .4) { const c = mercX(lon) * 524288, e = mercY(lat) * 524288; if (Math.min(Math.abs(c - Math.round(c)), Math.abs(e - Math.round(e))) < .11) return out; }
    if (!field && r > 150) return out;
    if (!field && !(g >= r * .98 && g > b && g > 22)) return out; if (!field && b > g * .97) return out;
    const L = v => { v /= 255; v = v ** 2.2; return v * 1.9 / (1 + v * 1.5); }; out.g = field ? .55 : 1; out.c[0] = L(r) * .95 + .012; out.c[1] = L(Math.max(g, r * .95)) * 1.1 + .02; out.c[2] = L(b) * .6; return out; }
  isWater(lat, lon) { const n = this.find(lat, lon); if (!n) return false; if (this.ap && this.ap.runs.some(r => this.runDist(r, lat, lon) < 90)) return false; const g = n.mesh.geometry.attributes.aH.array, u = Math.round((mercX(lon) / n.s - n.x) * N), v = Math.round((mercY(lat) / n.s - n.y) * N); return g[clamp(v, 0, N) * ROW + clamp(u, 0, N)] <= 0; }
  setActiveAirport(lat, lon) { let b = null, bd = 12000; for (const a of this.near(lat, lon, 1)) { let d = distance(lat, lon, a.lat, a.lon); if (d < bd) { bd = d; b = a; } } this.ap = b; return b; }
  detailReady(lat, lon) { const n = this.find(lat, lon); return n ? n.z : 0; }
}
