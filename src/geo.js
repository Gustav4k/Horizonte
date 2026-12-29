// Terra esférica em escala 1:1. Cena = plano local do avião: x leste, y cima, z sul.
// dado público de relevo traz agulhas isoladas: ponto muito acima (ou abaixo) de todo o anel ao redor volta à média do anel
export function despike(h, N, px) {
  const D = [[1, 0], [-1, 0], [0, 1], [0, -1], [.7, .7], [-.7, .7], [.7, -.7], [-.7, -.7]]; let n = 0;
  for (const r of [10, 5, 2]) { const lim = r * px * 2.2 + 60, o = h.slice(); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const c = o[y * N + x]; let lo = 1e9, hi = -1e9, m = 0, k = 0; for (const [a, b] of D) { const X = Math.round(x + a * r), Y = Math.round(y + b * r); if (X < 0 || Y < 0 || X >= N || Y >= N) continue; const v = o[Y * N + X]; m += v; k++; if (v < lo) lo = v; if (v > hi) hi = v; if (c - hi <= lim && lo - c <= lim) break; } if (c - hi > lim || lo - c > lim) { h[y * N + x] = m / k; n++; } } }
  return n;
}
export const R = 6371000, RAD = Math.PI / 180, DEG = 180 / Math.PI;
export const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const wrapPi = a => a - 2 * Math.PI * Math.round(a / (2 * Math.PI));
export const wrap360 = d => ((d % 360) + 360) % 360;

export function ecef(lat, lon, h, out = [0, 0, 0]) {
  const c = Math.cos(lat), r = R + h;
  out[0] = r * c * Math.cos(lon); out[1] = r * c * Math.sin(lon); out[2] = r * Math.sin(lat);
  return out;
}
// Linhas: leste, cima, sul (matriz 3x3 ECEF -> local)
export function basis(lat, lon, m = new Array(9)) {
  const sl = Math.sin(lat), cl = Math.cos(lat), so = Math.sin(lon), co = Math.cos(lon);
  m[0] = -so; m[1] = co; m[2] = 0;
  m[3] = cl * co; m[4] = cl * so; m[5] = sl;
  m[6] = sl * co; m[7] = sl * so; m[8] = -cl;
  return m;
}
export function distance(a, o, b, p) {
  const s = Math.sin((b - a) / 2) ** 2 + Math.cos(a) * Math.cos(b) * Math.sin((p - o) / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(s)));
}
export function bearing(a, o, b, p) {
  return Math.atan2(Math.sin(p - o) * Math.cos(b), Math.cos(a) * Math.sin(b) - Math.sin(a) * Math.cos(b) * Math.cos(p - o));
}
export function destination(lat, lon, brg, d) {
  const s = d / R, a = Math.asin(Math.sin(lat) * Math.cos(s) + Math.cos(lat) * Math.sin(s) * Math.cos(brg));
  return [a, wrapPi(lon + Math.atan2(Math.sin(brg) * Math.sin(s) * Math.cos(lat), Math.cos(s) - Math.sin(lat) * Math.sin(a)))];
}
export const mercX = lon => (lon + Math.PI) / (2 * Math.PI);
export const mercY = lat => (1 - Math.asinh(Math.tan(clamp(lat, -1.4844, 1.4844))) / Math.PI) / 2;
export const invMercY = y => Math.atan(Math.sinh(Math.PI * (1 - 2 * y)));

// Atmosfera padrão
export function air(h) {
  let T, p;
  if (h < 11000) { T = 288.15 - 0.0065 * h; p = 101325 * Math.pow(T / 288.15, 5.2559); }
  else if (h < 20000) { T = 216.65; p = 22632 * Math.exp(-(h - 11000) / 6341.6); }
  else if (h < 32000) { T = 216.65 + 0.001 * (h - 20000); p = 5474.9 * Math.pow(T / 216.65, -34.163); }
  else { T = Math.min(270, 228.65 + 0.0028 * (h - 32000)); p = 868 * Math.pow(T / 228.65, -12.2); }
  return { T, p, rho: p / (287.05 * T), a: Math.sqrt(1.4 * 287.05 * T) };
}
export const sunDir = (lat, lon, utcHours, day) => { // vetor local para o sol
  const dec = -23.44 * RAD * Math.cos(2 * Math.PI * (day + 10) / 365), ha = (utcHours - 12) * 15 * RAD + lon;
  const sl = Math.sin(lat), cl = Math.cos(lat), cd = Math.cos(dec), sd = Math.sin(dec), ch = Math.cos(ha);
  return [-cd * Math.sin(ha), sl * sd + cl * cd * ch, -(cl * sd - sl * cd * ch)];
};
export const hash = (a, b = 0, c = 0) => { const s = Math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453; return s - Math.floor(s); };
// arquivo que vem com o jogo: se faltar, a instalação está incompleta
export async function local(f) { const r = await fetch(f); if (!r.ok) throw Error(`Falta o arquivo ${f}. Instale o jogo de novo.`); return r; }
