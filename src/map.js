// Mapa 2D (Mercator) com as mesmas imagens de satélite: escolha de aeroportos, rota e minimapa.
import { RAD, clamp, mercX, mercY, invMercY, wrapPi } from './geo.js';
import { greatCircle } from './route.js';
import { SAT } from './world.js';
const FONT = '"Bahnschrift","Segoe UI",sans-serif';
export class WorldMap {
  constructor(blue) { this.blue = blue; this.t = new Map(); this.busy = 0; this.onload = null; }
  tile(z, x, y) {
    const n = 1 << z, k = z + '/' + (x = ((x % n) + n) % n) + '/' + y; let t = this.t.get(k); if (t) { this.t.delete(k); this.t.set(k, t); return t.b; } if (this.busy > 5) return null;
    this.t.set(k, t = { b: null }); this.busy++; fetch(SAT(z, x, y)).then(r => r.ok ? r.blob() : Promise.reject()).then(createImageBitmap).then(b => { t.b = b; this.onload?.(); }).catch(() => setTimeout(() => this.t.delete(k), 9000)).finally(() => this.busy--);
    if (this.t.size > 320) for (const [q, o] of this.t) { if (this.t.size <= 260) break; o.b?.close(); this.t.delete(q); } return null;
  }
  // v: {lat, lon, s: pixels por volta da Terra}
  draw(g, w, h, v) {
    const cx = mercX(v.lon), cy = mercY(v.lat), z = clamp(Math.round(Math.log2(v.s / 256)), 0, 14); g.fillStyle = '#0a1a26'; g.fillRect(0, 0, w, h); g.imageSmoothingQuality = 'high';
    const put = (z, ask) => { const n = 1 << z, T = v.s / n, x0 = Math.floor((cx - w / 2 / v.s) * n), x1 = Math.floor((cx + w / 2 / v.s) * n), y0 = Math.max(0, Math.floor((cy - h / 2 / v.s) * n)), y1 = Math.min(n - 1, Math.floor((cy + h / 2 / v.s) * n)); for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) { const X = (x / n - cx) * v.s + w / 2, Y = (y / n - cy) * v.s + h / 2, k = z + '/' + (((x % n) + n) % n) + '/' + y, b = ask ? this.tile(z, x, y) : this.t.get(k)?.b; if (b) g.drawImage(b, X, Y, T + .6, T + .6); } };
    { const b = this.blue, H = 8, m = v.s / 2; for (let y = 0; y < h; y += H) { const a = (y - h / 2) / v.s + cy, c = (y + H - h / 2) / v.s + cy; if (c < 0 || a > 1) continue; const sy = (.5 - invMercY(a) / Math.PI) * b.height, ey = (.5 - invMercY(c) / Math.PI) * b.height; for (let k = -2; k <= 2; k++) { const X = (k - cx) * v.s + w / 2; if (X > w || X + v.s < 0) continue; g.drawImage(b, 0, sy, b.width, Math.max(.5, ey - sy), X, y, v.s, H + .5); } } } // reserva offline
    for (let q = Math.max(0, z - 3); q < z; q++) put(q, q === z - 2); put(z, true);
  }
  at(v, w, h, la, lo) { let dx = mercX(lo) - mercX(v.lon); dx -= Math.round(dx); return [w / 2 + dx * v.s, h / 2 + (mercY(la) - mercY(v.lat)) * v.s]; }
  inv(v, w, h, x, y) { return [invMercY(clamp(mercY(v.lat) + (y - h / 2) / v.s, .001, .999)), wrapPi(v.lon + (x - w / 2) / v.s * 2 * Math.PI)]; }
  route(g, w, h, v, a, b, col = '#ff9a4d', done = 0) { const P = greatCircle(a.lat, a.lon, b.lat, b.lon, 96); g.lineWidth = Math.max(2, w / 500); g.lineJoin = 'round'; g.strokeStyle = col; g.beginPath(); let px = null; for (const [la, lo] of P) { const [x, y] = this.at(v, w, h, la, lo); if (px === null || Math.abs(x - px) > v.s * .5) g.moveTo(x, y); else g.lineTo(x, y); px = x; } g.stroke(); }
  // pontos de aeroporto com rótulos que nunca se encostam
  airports(g, w, h, v, list, sel, big = 1) {
    const z = Math.log2(v.s / 256), min = z < 3.2 ? 4 : z < 6 ? 3 : z < 7.6 ? 2 : 1, boxes = [], hit = []; g.font = `600 ${12 * big}px ${FONT}`; g.textBaseline = 'middle';
    const order = list.filter(a => a.size >= min || sel.includes(a)).map(a => [a, ...this.at(v, w, h, a.lat, a.lon)]).filter(q => q[1] > -5 && q[2] > -5 && q[1] < w + 5 && q[2] < h + 5).sort((p, q) => (sel.includes(q[0]) - sel.includes(p[0])) || q[0].size - p[0].size || q[0].runs[0].len - p[0].runs[0].len);
    for (const [a, x, y] of order) { const s = sel.includes(a), r = (s ? 6 : a.size === 3 ? 3.4 : 2.4) * big; g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = s ? '#ff9a4d' : '#eaf4f5'; g.fill(); g.lineWidth = 1.2; g.strokeStyle = 'rgba(4,16,24,.85)'; g.stroke(); hit.push([a, x, y]);
      const t = s ? `${a.iata || a.id}  ${a.city || a.name}` : a.iata || a.id, W = g.measureText(t).width + 8, H = 17 * big; let X = x + r + 2, Y = y - H / 2; if (X + W > w) X = x - r - 2 - W; const B = [X, Y, X + W, Y + H]; if (boxes.length > 130 || boxes.some(b => b[0] < B[2] && b[2] > B[0] && b[1] < B[3] && b[3] > B[1])) continue; boxes.push(B); if (s) { g.fillStyle = 'rgba(8,24,33,.9)'; g.beginPath(); g.roundRect(X, Y, W, H, 3); g.fill(); } else { g.lineWidth = 3; g.strokeStyle = 'rgba(4,16,24,.75)'; g.strokeText(t, X + 4, y); } g.fillStyle = s ? '#ffd9bd' : '#eaf4f5'; g.textAlign = 'left'; g.fillText(t, X + 4, y); }
    return hit;
  }
}
