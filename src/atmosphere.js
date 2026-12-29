// Céu físico (Rayleigh+Mie), perspectiva aérea, nuvens volumétricas e pós-processamento.
import * as THREE from 'three';
import { R, clamp, hash } from './geo.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
export const U = {
  uSky: { value: null }, uSun: { value: V3(0, 1, 0) }, uSunCol: { value: V3(1, 1, 1) }, uAlt: { value: 100 }, uDip: { value: 0 },
  uHaze: { value: 1 }, uTime: { value: 0 }, uNight: { value: 0 }, uCover: { value: .4 }, uBase: { value: 1500 }, uTop: { value: 3600 },
  uCloudOff: { value: new THREE.Vector2() }, uCov: { value: null }, uN3: { value: null }, uDetail: { value: null }, uWet: { value: 0 }, uFlash: { value: 0 },
  uLampP: { value: V3(0, 0, 0) }, uLampD: { value: V3(0, 0, -1) }, uLamp: { value: 0 }, uMoon: { value: V3(0, -1, 0) }, uMoonK: { value: 0 }, uLate: { value: 0 }, tZ: { value: null }, uRes: { value: new THREE.Vector2(1, 1) }
};

export const SKY_GLSL = /* glsl */`
uniform sampler2D uSky; uniform vec3 uSun, uSunCol; uniform float uAlt, uDip, uHaze, uTime, uNight, uFlash, uLate;
vec4 skyLut(vec3 d){
  float e=asin(clamp(d.y,-1.,1.)), eh=-uDip;
  float v = e>eh ? .5+.5*sqrt((e-eh)/(1.5708-eh)) : .5-.5*sqrt((eh-e)/(1.5708+eh));
  return texture2D(uSky, vec2(atan(d.x,-d.z)*.1591549+.5, v));
}
vec3 skyAmb(vec3 n){ // luz ambiente: céu em cima, chão embaixo
  vec3 z=skyLut(vec3(.3,.85,.1)).rgb, h=skyLut(normalize(vec3(uSun.x,.22,uSun.z))).rgb, o=skyLut(normalize(vec3(-uSun.x,.22,-uSun.z))).rgb;
  vec3 up=z*1.5+h*.45+o*.5; up=mix(up,vec3(dot(up,vec3(.3,.5,.2))),.42); vec3 dn=uSunCol*max(uSun.y,0.)*vec3(.075,.07,.055)+up*.16;
  return mix(dn,up,n.y*.5+.5)+vec3(.003,.0042,.0075)*(.6+.4*n.y);
}
vec3 aerial(vec3 col, vec3 rel){
  float d=length(rel); vec3 dir=rel/max(d,1e-3);
  float h1=max(0.,uAlt+rel.y+dot(rel.xz,rel.xz)*7.848e-8), dh=h1-uAlt;
  float a0=exp(-uAlt/8000.), a1=exp(-h1/8000.), m0=exp(-uAlt/1200.), m1=exp(-h1/1200.);
  float rr=abs(dh)>30. ? (a0-a1)*8000./dh : a0, mm=abs(dh)>30. ? (m0-m1)*1200./dh : m0;
  vec3 T=exp(-d*(vec3(5.8e-6,13.5e-6,33.1e-6)*rr+vec3(4.4e-6)*uHaze*mm));
  vec4 s=skyLut(dir);
  return col*T + s.rgb*clamp((1.-T.g)/max(1.-s.a,.004),0.,1.);
}`;
// Transparentes (chama, fumaça, vapor, luzes, hélice) vão para uma camada própria: sem isso as nuvens, compostas no fim, passariam por cima deles.
export const OCCL = 'uniform highp sampler2D tZ; uniform vec2 uRes; void occl(){ if(texture2D(tZ,gl_FragCoord.xy/uRes).r>gl_FragCoord.z) discard; }\n';
export const ADD = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
export const late = o => { o.traverse(q => q.layers.set(1)); return o; };
const FS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';

// injeta a perspectiva aérea em qualquer material do three
export function patch(mat, extra) {
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRel;')
      .replace('#include <project_vertex>', `#include <project_vertex>
      { vec4 wp=vec4(transformed,1.);
      #ifdef USE_INSTANCING
      wp=instanceMatrix*wp;
      #endif
      vRel=(modelMatrix*wp).xyz-cameraPosition; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vRel; uniform vec3 uLampP,uLampD; uniform float uLamp;\n' + SKY_GLSL)
      .replace('#include <opaque_fragment>', `#include <opaque_fragment>
        if(uLamp>0.){ vec3 l=vRel+cameraPosition-uLampP; float ld=length(l); float k=smoothstep(.86,.985,dot(l/max(ld,.1),uLampD)); gl_FragColor.rgb+=diffuseColor.rgb*k*uLamp/(1.+ld*ld*.0009)*step(1.5,ld); }
        gl_FragColor.rgb=aerial(gl_FragColor.rgb, vRel);`);
    if (mat.isMeshLambertMaterial) s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.indirectDiffuse+=skyAmb(inverseTransformDirection(normal,viewMatrix))*diffuseColor.rgb*.95;');
    if (extra) extra(s);
  };
  mat.customProgramCacheKey = () => 'a' + (extra ? extra.name + extra.toString().length : '');
  return mat;
}

const skyLutFrag = /* glsl */`
varying vec2 vUv; uniform vec3 uSun; uniform float uAlt, uDip, uHaze;
const float RG=6371000., RT=6471000.;
float top(float r,float h,float mu,float Rs,float dh){ float b=r*mu, c=(h-dh)*(r+Rs); return -b+sqrt(max(0.,b*b-c)); }
float hAt(float h0,float r,float mu,float t){ float k=2.*r*mu*t+t*t+h0*(2.*RG+h0); return k/(sqrt(RG*RG+k)+RG); }
vec3 dens(float h){ h=max(h,0.); return vec3(exp(-h/8000.), exp(-h/1200.), max(0.,1.-abs(h-25000.)/15000.)); }
const vec3 BR=vec3(5.8e-6,13.5e-6,33.1e-6), BO=vec3(.65e-6,1.88e-6,.085e-6);
void main(){
  float v=vUv.y*2.-1., eh=-uDip, e = v>0. ? eh+v*v*(1.5708-eh) : eh-v*v*(1.5708+eh);
  float az=(vUv.x-.5)*6.2831853; vec3 d=vec3(sin(az)*cos(e), sin(e), -cos(az)*cos(e));
  float r=RG+uAlt, mu=d.y, tMax=top(r,uAlt,mu,RT,100000.);
  if(v<0.){ float b=r*mu, c=uAlt*(r+RG), D=b*b-c; if(D>0.) tMax=min(tMax, c/(-b+sqrt(D))); else tMax=min(tMax,-b); }
  float start=0.; 
  vec3 od=vec3(0.), L=vec3(0.); float c=dot(d,uSun), g=.76;
  float pR=.0596831*(1.+c*c), pM=.1193662*((1.-g*g)*(1.+c*c))/((2.+g*g)*pow(1.+g*g-2.*g*c,1.5));
  float BM=3.996e-6*uHaze; const int N=26; float prev=0.;
  for(int i=0;i<N;i++){
    float f=(float(i)+1.)/float(N), t=tMax*f*f, dt=t-prev, tm=prev+dt*.5; prev=t;
    float h=hAt(uAlt,r,mu,tm); vec3 dn=dens(h)*dt; od+=dn;
    float rh=RG+max(h,0.); vec3 p=vec3(0.,r,0.)+d*tm; float ms=dot(normalize(p),uSun);
    float hor=-sqrt(max(0.,1.-(RG/rh)*(RG/rh))); float vis=smoothstep(hor-.012,hor+.012,ms);
    vec3 so=vec3(0.); float tt=top(rh,max(h,0.),ms,RT,100000.), pp=0.;
    for(int j=0;j<6;j++){ float q=(float(j)+1.)/6., u=tt*q*q, du=u-pp; so+=dens(hAt(max(h,0.),rh,ms,pp+du*.5))*du; pp=u; }
    vec3 tv=BR*od.x+BM*1.11*od.y+BO*od.z;
    vec3 T=exp(-(tv+BR*so.x+BM*1.11*so.y+BO*so.z))*vis;
    float amb=.055*smoothstep(-.12,.25,uSun.y);
    L+=T*(dn.x*BR*pR+dn.y*BM*pM)+exp(-tv)*(dn.x*BR+dn.y*BM*.9)*amb*vec3(.75,.88,1.);
  }
  vec3 tv=BR*od.x+BM*1.11*od.y+BO*od.z;
  gl_FragColor=vec4(L*20.+vec3(.0012,.0021,.0046)*(1.-exp(-tv*3.)), exp(-tv.g));
}`;

const skyFrag = /* glsl */`
varying vec3 vDir; ${SKY_GLSL} uniform mat3 uStar; uniform vec3 uMoon; uniform float uMoonK;
float h3(vec3 p){ return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453); }
void main(){
  vec3 d=normalize(vDir); vec4 s=skyLut(d); vec3 col=s.rgb;
  if(asin(d.y)>-uDip){
    float c=dot(d,uSun); col+=uSunCol*(smoothstep(.999955,.99997,c)*28.+pow(max(c,0.),1800.)*.25);
    float dark=1.-smoothstep(.002,.09,max(s.g,s.b));
    if(dark>0.){
      vec3 q=uStar*d, a=abs(q); 
      for(int k=0;k<2;k++){ float sc=k==0?90.:210.; vec3 g=q*sc, id=floor(g); float r=h3(id);
        vec3 o=fract(g)-.5-(vec3(h3(id+3.),h3(id+7.),h3(id+11.))-.5)*.6;
        float st=smoothstep(k==0?.13:.22,0.,length(o))*step(k==0?.985:.972,r);
        col+=dark*st*mix(vec3(1.,.8,.6),vec3(.7,.85,1.),h3(id+5.))*(k==0?1.1:.3)*s.a; }
      float band=exp(-pow(dot(q,normalize(vec3(.4,.8,.3)))*4.5,2.)), n=h3(floor(q*60.))*.15+.85;
      col+=dark*band*n*vec3(.010,.0098,.013)*s.a;
    }
  }
  float mc=dot(d,uMoon); if(mc>.999&&asin(d.y)>-uDip){ // Lua com fase: ilumina o lado voltado ao Sol
    vec3 mx=normalize(cross(vec3(0.,1.,.01),uMoon)), my=cross(uMoon,mx); vec2 q=vec2(dot(d,mx),dot(d,my))/.0085; float r2=dot(q,q);
    if(r2<1.){ vec3 n=normalize(mx*q.x+my*q.y-uMoon*sqrt(1.-r2)); float l=smoothstep(-.05,.35,dot(n,uSun)); float mar=.72+.28*sin(q.x*5.+sin(q.y*6.))*sin(q.y*4.3+1.); col+=vec3(.95,.93,.86)*l*mar*s.a*(.35+col.g*.6)*smoothstep(1.,.92,r2); } }
  if(mc>0.) col+=vec3(.5,.6,.8)*pow(mc,700.)*.03*uMoonK*s.a*smoothstep(.2,.0,max(s.g,s.b));
  gl_FragColor=vec4(col+uFlash*vec3(.5,.55,.7),1.);
}`;

const CLOUD_DENS = /* glsl */`
uniform sampler2D uCov; uniform highp sampler3D uN3; uniform float uCover,uBase,uTop; uniform vec2 uCloudOff;
float cov(vec2 p){ float a=texture2D(uCov,p/48000.).r, b=texture2D(uCov,p/12000.+.37).g; return clamp((a*.75+b*.25-(1.-uCover))/max(.12,uCover*.55),0.,1.); }
float dens(vec3 p,float h,bool fine){
  float c=cov(p.xz); if(c<=0.) return 0.;
  float prof=smoothstep(0.,.12,h)*(1.-smoothstep(.25+.7*c,.35+.75*c,h));
  vec4 n=texture(uN3,p/vec3(4800.,3200.,4800.));
  float d=n.r*prof-(1.-c)*.62-.12; if(d<=0.) return 0.;
  if(fine){ float f=texture(uN3,p/800.).g; d-=f*.22*(1.-h*.4); }
  return max(d,0.)*(.6+h*1.2);
}`;

const cloudFrag = /* glsl */`
precision highp float; varying vec2 vUv; ${SKY_GLSL} ${CLOUD_DENS}
uniform sampler2D tDepth,tPrev; uniform mat4 uInvProj,uInvView,uPrevVP; uniform vec2 uZ; uniform float uFrame,uReset; uniform vec3 uAmbC; uniform vec4 uObj;
const float RG=6371000.;
float shell(float h0,float mu,float H,bool far){ float r=RG+h0, b=r*mu, c=(h0-H)*(r+RG+H), D=b*b-c; if(D<0.) return -1.; D=sqrt(D); return far? (b>0.? -c/(b+D): -b+D) : (b<0.? c/(-b+D) : -b-D); }
void main(){
  vec4 v=uInvProj*vec4(vUv*2.-1.,1.,1.); vec3 vd=v.xyz/v.w; vec3 dv=normalize(vd); vec3 d=normalize((uInvView*vec4(dv,0.)).xyz);
  float z=texture2D(tDepth,vUv).r; float dist= z<=0. ? 1e9 : (uZ.y/(z+uZ.x))/max(1e-3,-dv.z);
  if(dist<300.) dist=1e9;
  float h0=uAlt, a,b; 
  if(h0<uBase){ a=shell(h0,d.y,uBase,true); b=shell(h0,d.y,uTop,true); float g=shell(h0,d.y,0.,false); if(d.y<0.&&g>0.) a=-1.; }
  else if(h0>uTop){ a=shell(h0,d.y,uTop,false); float lo=shell(h0,d.y,uBase,false); b=lo>0.?lo:shell(h0,d.y,uTop,true); if(d.y>0.) a=-1.; }
  else { a=0.; float lo=shell(h0,d.y,uBase,false); b=(d.y<0.&&lo>0.)?lo:shell(h0,d.y,uTop,true); }
  vec3 L=vec3(0.); float T=1., wd=0., ws=0.;
  b=min(b,min(dist,a+30000.));
  if(a>=0.&&b>a&&a<190000.&&uCover>.02){
    float n=fract(52.9829189*fract(dot(gl_FragCoord.xy+5.588238*mod(uFrame,16.),vec2(.06711056,.00583715))));
    const int N=STEPS; float c=dot(d,uSun); 
    float ph=mix(.0796*(1.-.36)/pow(1.36-1.2*c,1.5), .0796*(1.-.04)/pow(1.04+.4*c,1.5), .45)*12.566;
    vec3 sun=uSunCol*.32*ph; float len=b-a;
    for(int i=0;i<N;i++){
      float f0=float(i)/float(N), f1=float(i+1)/float(N); float t0=a+len*f0*(.35+.65*f0), t1=a+len*f1*(.35+.65*f1), t=mix(t0,t1,n), ds=t1-t0;
      vec3 q=d*t; float alt=h0+q.y+dot(q.xz,q.xz)*7.848e-8; float h=(alt-uBase)/(uTop-uBase);
      vec3 p=vec3(q.x+uCloudOff.x, alt, q.z+uCloudOff.y);
      float dn=dens(p,h,t<25000.); 
      if(dn>0.){
        vec3 sd=uSun*vec3(1.,1.,1.)*240.; float l=0.; 
        for(int j=1;j<=3;j++){ float k=float(j)*float(j)*.6; l+=dens(p+sd*k, h+sd.y*k/(uTop-uBase), false)*k; }
        float bt=exp(-l*3.2)*.8+.2*exp(-l*.7); float pw=1.-.6*exp(-dn*9.);
        vec3 li=sun*bt*pw+uAmbC*(.35+.65*h)+uFlash*vec3(2.,2.2,2.8);
        float ab=exp(-dn*ds*.011); L+=T*(1.-ab)*li; wd+=T*(1.-ab)*t; ws+=T*(1.-ab); T*=ab; if(T<.02) break;
      }
    }
    if(ws>0.){ T = T<.02?0.:T; float md=wd/ws; vec3 fogd=aerial(L/ws, d*md); L=fogd*(1.-T); }
  }
  // cirros
  if(h0<9800.&&d.y>.01){ float t=shell(h0,d.y,10000.,true); if(t<dist){ vec2 p=(d*t).xz+uCloudOff; p+=(texture2D(uCov,p/96000.).rg-.5)*26000.; float ci=texture2D(uCov,p/192000.).r*.55+texture2D(uCov,p/vec2(48000.,24000.)).g*.3+texture2D(uCov,p/vec2(16000.,9600.)).b*.15; ci=smoothstep(.5,.82,ci)*.4*smoothstep(.02,.2,d.y); L+=T*ci*(uSunCol*.1+uAmbC*.8); T*=1.-ci*.7; } }
  vec4 cur=vec4(L,1.-T);
  vec4 pc=uPrevVP*vec4(d*1e5,0.); vec2 pu=pc.xy/pc.w*.5+.5;
  float to=dot(uObj.xyz,d); bool obj=to>0.&&length(uObj.xyz)+uObj.w>300.&&length(uObj.xyz-d*to)<uObj.w; // em volta do avião distante não usa o histórico: com a câmera parada a nuvem do quadro anterior ficaria por cima dele (a menos de 300 m a composição já o protege)
  if(!obj&&uReset<.5&&pc.w>0.&&all(greaterThan(pu,vec2(0.)))&&all(lessThan(pu,vec2(1.)))) cur=mix(texture2D(tPrev,pu),cur,.14);
  gl_FragColor=cur;
}`;

const compFrag = /* glsl */`
varying vec2 vUv; uniform sampler2D tScene,tDepth,tCloud,tLate; uniform vec2 uZ,uLow; uniform float uExp,uGrey,uTime,uFlash; uniform vec3 uSunS; uniform vec3 uSunTint;
float lin(vec2 u){ float z=texture2D(tDepth,u).r; return z<=0.?1e6:min(1e6,uZ.y/(z+uZ.x)); }
vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
float h2(vec2 p){ return fract(sin(dot(p,vec2(12.99,78.23)))*43758.5); }
void main(){
  vec3 c=texture2D(tScene,vUv).rgb; float d=lin(vUv);
  if(d>300.){
    vec2 g=vUv*uLow-.5, f=fract(g), b=(floor(g)+.5)/uLow; vec4 s=vec4(0.); float w=0.;
    for(int i=0;i<4;i++){ vec2 o=vec2(float(i&1),float(i>>1)); vec2 u=b+o/uLow; float di=lin(u); if(di<300.) di=1e6;
      float k=mix(1.-f.x,f.x,o.x)*mix(1.-f.y,f.y,o.y)*(1./(.02+abs(log(di/d))))+1e-5; s+=texture2D(tCloud,u)*k; w+=k; }
    s/=w; c=c*(1.-s.a)+s.rgb;
  }
  vec4 lt=texture2D(tLate,vUv); c=c*(1.-clamp(lt.a,0.,1.))+lt.rgb;
  if(uSunS.z>0.){ vec2 q=(vUv-uSunS.xy)*vec2(uLow.x/uLow.y,1.); float r=length(q); c+=uSunTint*uSunS.z*(.018/(r*r*22.+.05)+.05*exp(-r*5.)); }
  c=aces(c*uExp); c=mix(c,vec3(dot(c,vec3(.3,.59,.11))),uGrey);
  vec2 vq=vUv-.5; float vg=dot(vq,vq); c*=1.-vg*.35-uGrey*smoothstep(.05,.3,vg);
  c=pow(c,vec3(.45454)); c+=(h2(gl_FragCoord.xy+uTime)-.5)/200.;
  gl_FragColor=vec4(c,dot(c,vec3(.299,.587,.114)));
}`;
const fxaaFrag = /* glsl */`
varying vec2 vUv; uniform sampler2D tMap; uniform vec2 uPx;
void main(){
  vec4 m=texture2D(tMap,vUv); float a=texture2D(tMap,vUv+vec2(-.5,-.5)*uPx).a,b=texture2D(tMap,vUv+vec2(.5,-.5)*uPx).a,c=texture2D(tMap,vUv+vec2(-.5,.5)*uPx).a,d=texture2D(tMap,vUv+vec2(.5,.5)*uPx).a;
  float mn=min(m.a,min(min(a,b),min(c,d))), mx=max(m.a,max(max(a,b),max(c,d)));
  vec3 col=m.rgb;
  if(mx-mn>max(.04,mx*.11)){
    vec2 dir=vec2(-((a+b)-(c+d)),((a+c)-(b+d))); float rd=max((a+b+c+d)*.03125,.0078); float k=1./(min(abs(dir.x),abs(dir.y))+rd); dir=clamp(dir*k,-8.,8.)*uPx;
    vec3 A=.5*(texture2D(tMap,vUv+dir*(1./3.-.5)).rgb+texture2D(tMap,vUv+dir*(2./3.-.5)).rgb);
    vec3 B=A*.5+.25*(texture2D(tMap,vUv-dir*.5).rgb+texture2D(tMap,vUv+dir*.5).rgb); float l=dot(B,vec3(.299,.587,.114)); col=(l<mn||l>mx)?A:B;
  } else { vec3 s=texture2D(tMap,vUv+vec2(uPx.x,0.)).rgb+texture2D(tMap,vUv-vec2(uPx.x,0.)).rgb+texture2D(tMap,vUv+vec2(0.,uPx.y)).rgb+texture2D(tMap,vUv-vec2(0.,uPx.y)).rgb; col=clamp(m.rgb+(m.rgb*4.-s)*.11,0.,1.); }
  gl_FragColor=vec4(col,1.);
}`;

function noise2D(n) { // fbm periódico, 2 canais
  const val = (x, y, f, s) => { const X = x * f, Y = y * f, i = Math.floor(X), j = Math.floor(Y), u = X - i, v = Y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), h = (p, q) => hash((p % f + f) % f + s, (q % f + f) % f, f); return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b; };
  const d = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) for (let c = 0; c < 4; c++) {
    let s = 0, a = .5, f = [5, 7, 16, 32][c]; for (let o = 0; o < 4; o++) { s += a * val(x / n, y / n, f, c * 17); a *= .5; f *= 2; }
    d[(y * n + x) * 4 + c] = clamp((s / .9375 - .5) * 1.7 + .5, 0, 1) * 255;
  }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
function noise3D(n) {
  const layer = (f, seed) => { const pts = new Float32Array(f * f * f * 3); for (let i = 0; i < pts.length; i++) pts[i] = hash(i, seed, f); return { f, pts }; };
  const wor = (L, x, y, z) => { const f = L.f, X = x * f, Y = y * f, Z = z * f, i = X | 0, j = Y | 0, k = Z | 0; let m = 9; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) { const p = i + a, q = j + b, r = k + c, o = (((p + f) % f) + ((q + f) % f) * f + ((r + f) % f) * f * f) * 3, dx = p + L.pts[o] - X, dy = q + L.pts[o + 1] - Y, dz = r + L.pts[o + 2] - Z, e = dx * dx + dy * dy + dz * dz; if (e < m) m = e; } return 1 - Math.min(1, Math.sqrt(m)); };
  const A = layer(3, 1), B = layer(6, 2), C = layer(12, 3), D = layer(5, 4), E = layer(10, 5), d = new Uint8Array(n * n * n * 2); let o = 0;
  for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const u = x / n, v = y / n, w = z / n;
    d[o++] = clamp((wor(A, u, v, w) * .6 + wor(B, u, v, w) * .28 + wor(C, u, v, w) * .12 - .2) * 1.65, 0, 1) * 255;
    d[o++] = (wor(D, u, v, w) * .6 + wor(E, u, v, w) * .4) * 255;
  }
  const t = new THREE.Data3DTexture(d, n, n, n); t.format = THREE.RGFormat; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}

export class Atmosphere {
  constructor(renderer, scene) {
    this.r = renderer; this.scene = scene;
    const RT = (w, h, type = THREE.HalfFloatType, filter = THREE.LinearFilter) => new THREE.WebGLRenderTarget(w, h, { type, minFilter: filter, magFilter: filter, depthBuffer: false });
    this.lut = RT(256, 128); this.lut.texture.wrapS = THREE.RepeatWrapping; U.uSky.value = this.lut.texture;
    U.uCov.value = U.uDetail.value = noise2D(256); U.uN3.value = noise3D(48);
    this.quad = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)).setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2)));
    this.quad.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.quad); this.qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const M = (frag, uniforms, defines) => new THREE.ShaderMaterial({ vertexShader: FS, fragmentShader: frag, uniforms, defines: defines || {}, depthTest: false, depthWrite: false, toneMapped: false });
    this.mLut = M(skyLutFrag, U);
    this.mCloud = M(cloudFrag, { ...U, tDepth: { value: null }, tPrev: { value: null }, uInvProj: { value: new THREE.Matrix4() }, uInvView: { value: new THREE.Matrix4() }, uPrevVP: { value: new THREE.Matrix4() }, uObj: { value: new THREE.Vector4() }, uZ: { value: new THREE.Vector2() }, uFrame: { value: 0 }, uReset: { value: 1 }, uAmbC: { value: V3(0, 0, 0) } }, { STEPS: 26 });
    this.mComp = M(compFrag, { uTime: U.uTime, uFlash: U.uFlash, tScene: { value: null }, tDepth: { value: null }, tCloud: { value: null }, tLate: { value: null }, uZ: this.mCloud.uniforms.uZ, uLow: { value: new THREE.Vector2(1, 1) }, uExp: { value: 1 }, uGrey: { value: 0 }, uSunS: { value: V3(0, 0, 0) }, uSunTint: { value: V3(1, 1, 1) } });
    this.mFx = M(fxaaFrag, { tMap: { value: null }, uPx: { value: new THREE.Vector2() } });
    this.uStar = { value: new THREE.Matrix3() };
    const skyVert = 'varying vec3 vDir; uniform mat4 uIP,uIV; void main(){ vec4 v=uIP*vec4(position.xy,1.,1.); vDir=(uIV*vec4(v.xyz/v.w,0.)).xyz; gl_Position=vec4(position.xy,0.,1.); }';
    this.sky = new THREE.Mesh(this.quad.geometry, new THREE.ShaderMaterial({ vertexShader: skyVert, fragmentShader: skyFrag, uniforms: { ...U, uStar: this.uStar, uIP: this.mCloud.uniforms.uInvProj, uIV: this.mCloud.uniforms.uInvView }, depthWrite: false, toneMapped: false }));
    this.sky.frustumCulled = false; this.sky.renderOrder = 50; scene.add(this.sky);
    this.sun = new THREE.DirectionalLight(0xffffff, 1); this.sun.castShadow = true; this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -.0003; this.sun.shadow.normalBias = .15;
    scene.add(this.sun, this.sun.target); this.sun.layers.enable(1); this.black = new THREE.Color(0);
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0); this.hemi.layers.enable(1); scene.add(this.hemi);
    // ambiente para reflexos
    this.pm = new THREE.PMREMGenerator(renderer); this.envScene = new THREE.Scene();
    this.envScene.add(new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: U, vertexShader: 'varying vec3 vDir; void main(){ vDir=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 vDir;' + SKY_GLSL + 'uniform float uCover; void main(){ vec3 d=normalize(vDir); vec4 s=skyLut(d); s.rgb=mix(s.rgb,vec3(dot(s.rgb,vec3(.33))),.38); vec3 g=vec3(.125,.125,.112)*uSunCol*max(uSun.y,0.)*.35*s.a; float o=uCover*smoothstep(0.,.3,d.y)*.5; gl_FragColor=vec4(mix(min(s.rgb,vec3(6.)),vec3(dot(s.rgb,vec3(.33)))*1.3,o)+(d.y<-uDip?g:vec3(0.))+vec3(.0012,.0016,.0028),1.); }' })));
    this.envKey = null; this.frame = 0; this.ping = 0; this.ready = false;
  }
  qualidade(passos, sombra) { if (this.mCloud.defines.STEPS !== passos) { this.mCloud.defines.STEPS = passos; this.mCloud.needsUpdate = true; } const s = this.sun.shadow; if (s.mapSize.x !== sombra) { s.mapSize.set(sombra, sombra); s.map?.dispose(); s.map = null; } }
  resize(w, h, scale, cloudDiv) {
    const W = Math.max(2, Math.round(w * scale)), H = Math.max(2, Math.round(h * scale)), cw = Math.ceil(W / cloudDiv), ch = Math.ceil(H / cloudDiv);
    if (this.W === W && this.H === H && this.cw === cw) return;
    this.W = W; this.H = H; this.cw = cw;
    this.main?.depthTexture.dispose(); this.main?.dispose(); this.lt?.dispose(); this.ldr?.dispose(); const old = this.cl?.[this.ping]; this.cl?.forEach(t => t !== old && t.dispose());
    this.main = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthTexture: new THREE.DepthTexture(W, H, THREE.FloatType) });
    this.main.depthTexture.minFilter = this.main.depthTexture.magFilter = THREE.NearestFilter;
    const o = { type: THREE.HalfFloatType, depthBuffer: false }; this.lt = new THREE.WebGLRenderTarget(W, H, o); U.tZ.value = this.main.depthTexture; U.uRes.value.set(W, H);
    this.mk = () => new THREE.WebGLRenderTarget(this.cw, Math.ceil(this.H / cloudDiv), o); this.cl = [this.mk(), this.mk()]; if (old) { this.cl[this.ping].dispose(); this.cl[this.ping] = old; } // guarda o histórico: sem ele as nuvens ficam pontilhadas a cada troca de nitidez
    this.ldr = new THREE.WebGLRenderTarget(W, H, { depthBuffer: false });
    this.mComp.uniforms.uLow.value.set(cw, ch); this.mFx.uniforms.uPx.value.set(1 / W, 1 / H); if (!old) this.mCloud.uniforms.uReset.value = 1;
  }
  pass(mat, target) { this.quad.material = mat; this.r.setRenderTarget(target); this.r.render(this.qs, this.qc); }
  transmittance(h, sy) { // luz do sol que chega à altitude h
    let x = 0, r0 = R + h, o = [0, 0, 0], mu = sy; const b = r0 * mu, D = b * b - (r0 * r0 - (R + 1e5) ** 2), hor = -Math.sqrt(Math.max(0, 1 - (R / r0) ** 2));
    const L = -b + Math.sqrt(Math.max(0, D)); let pv = 0;
    for (let i = 1; i <= 24; i++) { const t = L * (i / 24) ** 2, dt = t - pv, m = pv + dt / 2; pv = t; const q = Math.max(0, Math.sqrt(r0 * r0 + 2 * r0 * mu * m + m * m) - R); o[0] += Math.exp(-q / 8000) * dt; o[1] += Math.exp(-q / 1200) * dt; o[2] += Math.max(0, 1 - Math.abs(q - 25000) / 15000) * dt; }
    const vis = clamp((mu - hor + .01) / .02, 0, 1), M = 4.4e-6 * U.uHaze.value;
    return [[5.8e-6, .65e-6], [13.5e-6, 1.88e-6], [33.1e-6, .085e-6]].map(([a, z]) => Math.exp(-(a * o[0] + M * o[1] + z * o[2])) * vis);
  }
  update(dt, alt, sun, weather, moon) { // alt = altitude da câmera
    U.uTime.value = (U.uTime.value + dt) % 3600; const h = Math.max(2, alt);
    U.uAlt.value = h; U.uDip.value = Math.acos(R / (R + h)); U.uSun.value.set(...sun); U.uHaze.value = weather.haze; U.uCover.value = weather.cover; U.uBase.value = weather.base; U.uTop.value = weather.top; U.uWet.value = weather.rain;
    const T = this.transmittance(h, sun[1]); U.uSunCol.value.set(T[0] * 20, T[1] * 20, T[2] * 20);
    U.uNight.value = 1 - clamp((sun[1] + .1) / .16, 0, 1);
    const below = h < weather.base ? 1 : clamp((weather.top - h) / (weather.top - weather.base), 0, 1), shade = 1 - below * clamp((weather.cover - .55) * 2.2, 0, .93);
    this.sun.color.setRGB(T[0], T[1], T[2]); this.sun.intensity = 6.4 * shade; this.sunShade = shade;
    const s = this.sun; let L = sun; if (moon) { U.uMoon.value.set(...moon.d); U.uMoonK.value = moon.light; if (sun[1] < -.09) { const k = moon.light * clamp(moon.d[1] * 4, 0, 1) * clamp((-.09 - sun[1]) * 12, 0, 1); L = moon.d; this.sun.color.setRGB(.55, .68, 1); this.sun.intensity = .055 * k * shade; } }
    s.target.position.copy(this.shadowAt || s.target.position.set(0, 0, 0)); s.position.set(L[0], Math.max(L[1], .06), L[2]).normalize().multiplyScalar(1500).add(s.target.position); s.target.updateMatrixWorld();
    const E = this.shadowR || 160, C = s.shadow.camera; if (Math.abs(C.right - E) > E * .03) { C.left = C.bottom = -E; C.right = C.top = E; C.near = 200; C.far = 3200; C.updateProjectionMatrix(); s.shadow.normalBias = E * .0011; }
    const day = clamp((sun[1] + .14) / .4, 0, 1), a = this.mCloud.uniforms.uAmbC.value; a.set(.75, 1, 1.45).multiplyScalar(.02 + 2.3 * day * day).add(V3(.004, .005, .009));
    a.x += T[0] * .35; a.y += T[1] * .28; a.z += T[2] * .2;
    U.uFlash.value *= Math.exp(-dt * 9);
    if (weather.storm && Math.random() < dt * .12) U.uFlash.value = .4 + Math.random() * .6, this.onThunder?.();
    const ev = clamp((sun[1] + .16) / .34, 0, 1); this.exposure = .185 + (1 - ev) ** 3 * 2.4 + (1 - ev) * .12; 
    const key = [Math.round(Math.asin(sun[1]) * 90), Math.round(Math.log2(h + 200) * 2), weather.cover, weather.haze].join();
    if (key !== this.envKey && (!this.envT || performance.now() - this.envT > 2500)) { this.envKey = key; this.envT = performance.now(); this.pass(this.mLut, this.lut); this.env?.dispose(); this.env = this.pm.fromScene(this.envScene, 0, .1, 100); this.scene.environment = this.env.texture; this.scene.environmentIntensity = 1; this.r.setRenderTarget(null); }
  }
  render(camera, opt = {}) {
    const u = this.mCloud.uniforms, r = this.r; this.frame++;
    camera.updateMatrixWorld(); u.uObj.value.set(-camera.position.x, -camera.position.y, -camera.position.z, (opt.obj || 0) * 1.6); u.uInvProj.value.copy(camera.projectionMatrixInverse); u.uInvView.value.copy(camera.matrixWorld);
    if (this.frame % 2 || !this.ready) this.pass(this.mLut, this.lut); this.ready = true;
    r.setRenderTarget(this.main); r.clear(); r.render(this.scene, camera);
    { const sh = r.shadowMap.autoUpdate, au = this.scene.matrixWorldAutoUpdate, m = camera.layers.mask, ca = r.getClearAlpha(), cc = r.getClearColor(new THREE.Color()); r.shadowMap.autoUpdate = false; this.scene.matrixWorldAutoUpdate = false; camera.layers.set(1); r.setRenderTarget(this.lt); r.setClearColor(this.black, 0); r.clear(); r.render(this.scene, camera); r.setClearColor(cc, ca); camera.layers.mask = m; r.shadowMap.autoUpdate = sh; this.scene.matrixWorldAutoUpdate = au; }
    const P = camera.projectionMatrix.elements; u.uZ.value.set(P[10], P[14]); this.Pz = [P[10], P[14]];
    const prev = this.cl[this.ping], cur = this.cl[this.ping ^= 1];
    u.tDepth.value = this.main.depthTexture; u.tPrev.value = prev.texture; u.uFrame.value = this.frame;
    this.pass(this.mCloud, cur); if (prev.width !== this.cw) { prev.dispose(); this.cl[this.ping ^ 1] = this.mk(); } u.uReset.value = opt.reset ? 1 : 0;
    u.uPrevVP.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    const c = this.mComp.uniforms; c.tScene.value = this.main.texture; c.tDepth.value = this.main.depthTexture; c.tCloud.value = cur.texture; c.tLate.value = this.lt.texture;
    c.uExp.value = this.exposure * (opt.exposure || 1); c.uGrey.value = opt.grey || 0;
    const s = U.uSun.value.clone().transformDirection(camera.matrixWorldInverse); // brilho do sol na lente
    if (s.z < 0 && U.uSun.value.y > -U.uDip.value - .01) { const p = s.applyMatrix4(camera.projectionMatrix); const inb = Math.max(Math.abs(p.x), Math.abs(p.y)); c.uSunS.value.set(p.x * .5 + .5, p.y * .5 + .5, opt.sunHidden ? 0 : clamp(1.6 - inb, 0, 1) * this.sunShade); } else c.uSunS.value.z = 0;
    c.uSunTint.value.copy(U.uSunCol.value).multiplyScalar(.22);
    this.pass(this.mComp, this.ldr); this.mFx.uniforms.tMap.value = this.ldr.texture; this.pass(this.mFx, null);
  }
}
