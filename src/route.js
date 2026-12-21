// Rotas: tempo real 1:1 ou encurtado. No encurtado o chão, o relógio e o combustível correm W vezes mais rápido
// longe dos aeroportos; decolagem, aproximação e pouso ficam sempre em tempo real.
import { R, clamp, distance, bearing, air, smooth } from './geo.js';
const KT = .514444;
export const ends = a => a.runs.flatMap(r => [{ r, name: r.a, lat: r.lat1, lon: r.lon1, hdg: bearing(r.lat1, r.lon1, r.lat2, r.lon2), len: r.len, elev: a.elev }, { r, name: r.b, lat: r.lat2, lon: r.lon2, hdg: bearing(r.lat2, r.lon2, r.lat1, r.lon1), len: r.len, elev: a.elev }]);
// melhor cabeceira: vento de frente, pista longa e, se houver relevo carregado, rampa livre
// rampa em graus; Paro tem morros na rampa normal de 3
export const slopeOf = a => a.id === 'VQPR' ? 4.5 : 3;
export function bestEnd(a, wind = [0, 0, 0], terrain, landing) {
  let b = null, bs = -1e9; for (const e of ends(a)) { let s = -(wind[0] * Math.sin(e.hdg) - wind[2] * Math.cos(e.hdg)) * 60 + Math.min(e.len, 3200) + (e.r.paved ? 600 : 0);
    if (terrain) for (let d = 1500; d < 14000; d += 900) { const g = (landing ? -1 : 1) * d, la = e.lat + Math.cos(e.hdg) * g / R, lo = e.lon + Math.sin(e.hdg) * g / R / Math.cos(e.lat), h = terrain(la, lo) - e.elev, room = d * (landing ? .052 : .06) - h; if (room < 60) s -= (60 - room) * 12; }
    if (s > bs) { bs = s; b = e; } } return b;
}
const over = (s, E) => s.mach > 5 ? 600 + 840 * Math.min(1, E / 15e5) : s.cruise[0] > 900 ? 240 + 1300 * Math.min(1, E / 12e5) : 240; // subida, frenagem e pouso; o hipersônico gasta muito mais para acelerar e frear
export const realTime = (spec, d) => { const v = spec.cruise[0] * KT, climb = Math.min(d * .3, v * 600); return (d + climb * .45) / v + over(spec, d); }; // s
export function plan(spec, D, targetSec) { // D: distância real (m)
  const v = spec.cruise[0] * KT, real = realTime(spec, D), z0 = Math.min(12000, D * .2), z1 = Math.min(v > 300 ? 90000 : 45000, D * .45), N = 600, rot = spec.kind === 'heli' || spec.kind === 'hover';
  const shape = x => smooth(0, 1, (D - x - z0) / Math.max(z1, 20000)) * smooth(0, 1, (x - z1) / Math.max(z1 * 2, 30000)); // x = distância até o destino
  const table = W => { const t = new Float64Array(N + 1); for (let i = 1; i <= N; i++) { const x = (i - .5) / N; t[i] = t[i - 1] + D / N / W ** shape(x * D); } return t; };
  const time = t => { const E = t[N], c = cruiseFor(spec, E), vc = speedAt(spec, c); return (E + Math.min(E * .5, vc * 500) * .5) / vc + over(spec, E); };
  let W = 1; if (targetSec && targetSec < real * .97) { let a = 0, b = Math.log(400); for (let i = 0; i < 40; i++) { const m = (a + b) / 2; time(table(Math.exp(m))) > targetSec ? a = m : b = m; } W = Math.exp(b); }
  const t = table(W), E = t[N]; return { D, W, real, time: W > 1 ? time(t) : real, cruise: cruiseFor(spec, E), warp: x => W ** shape(clamp(x, 0, D)), eff: x => { const u = clamp(x / D, 0, 1) * N, i = Math.min(N - 1, u | 0); return t[i] + (t[i + 1] - t[i]) * (u - i) + Math.max(0, x - D); }, rot };
}
export const cruiseFor = (s, E) => s.kind === 'heli' || s.kind === 'hover' ? Math.min(s.cruise[1] * .3048, 120 + E * .04) : Math.max(350, Math.min(s.cruise[1] * .3048, E * .032));
const speedAt = (s, h) => { const v = s.cruise[0] * KT, hc = s.cruise[1] * .3048, q = Math.sqrt(air(hc).rho / air(Math.min(h, hc)).rho); return Math.max(v * q * 1.12 > v ? v : v * q * 1.12, v * .35); };
export function greatCircle(a, o, b, p, n = 64) { const d = distance(a, o, b, p) / R, out = []; if (d < 1e-6) return [[a, o], [b, p]]; for (let i = 0; i <= n; i++) { const f = i / n, A = Math.sin((1 - f) * d) / Math.sin(d), B = Math.sin(f * d) / Math.sin(d), x = A * Math.cos(a) * Math.cos(o) + B * Math.cos(b) * Math.cos(p), y = A * Math.cos(a) * Math.sin(o) + B * Math.cos(b) * Math.sin(p), z = A * Math.sin(a) + B * Math.sin(b); out.push([Math.atan2(z, Math.hypot(x, y)), Math.atan2(y, x)]); } return out; }
