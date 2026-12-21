// Gera app/data/airports.json a partir dos CSV do OurAirports (domínio público).
// uso: node tools/airports.mjs <pasta com airports.csv e runways.csv>
import fs from 'fs';
const dir = process.argv[2];
function csv(f) {
  const t = fs.readFileSync(`${dir}/${f}`, 'utf8'), rows = []; let row = [], c = '', q = false;
  for (let i = 0; i < t.length; i++) {
    const ch = t[i];
    if (q) { if (ch === '"') { if (t[i + 1] === '"') { c += '"'; i++; } else q = false; } else c += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { row.push(c); c = ''; }
    else if (ch === '\n') { row.push(c); rows.push(row); row = []; c = ''; }
    else if (ch !== '\r') c += ch;
  }
  const h = rows.shift(); return rows.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]])));
}
const R = 6371000, rad = Math.PI / 180, r5 = v => Math.round(v * 1e5) / 1e5;
const rw = new Map();
for (const r of csv('runways.csv')) {
  if (r.closed === '1' || /water|H\d/i.test(r.surface + r.le_ident)) continue;
  const [a, b, c, d] = [r.le_latitude_deg, r.le_longitude_deg, r.he_latitude_deg, r.he_longitude_deg].map(v => v === '' ? NaN : +v);
  if ([a, b, c, d].some(isNaN)) continue;
  const len = Math.hypot((c - a) * rad * R, (d - b) * rad * R * Math.cos(a * rad));
  const listed = r.length_ft * 0.3048;
  if (len < 550 || len > 6500 || (listed && Math.abs(len - listed) > Math.max(250, listed * .2))) continue;
  const paved = /asp|con|pem|bit|tar|pav|mac/i.test(r.surface) ? 1 : 0;
  const w = Math.min(75, Math.max(18, (r.width_ft || 98) * 0.3048));
  if (!rw.has(r.airport_ident)) rw.set(r.airport_ident, []);
  rw.get(r.airport_ident).push([r.le_ident || '?', r.he_ident || '?', r5(a), r5(b), r5(c), r5(d), Math.round(w), paved, +r.lighted || 0]);
}
const out = [];
for (const a of csv('airports.csv')) {
  const size = { large_airport: 3, medium_airport: 2, small_airport: 1 }[a.type], runs = rw.get(a.ident);
  if (!size || !runs) continue;
  if (size === 1 && !runs.some(r => r[7])) continue;
  runs.sort((p, q) => q[7] - p[7] || Math.hypot(q[2] - q[4], q[3] - q[5]) - Math.hypot(p[2] - p[4], p[3] - p[5]));
  out.push([a.ident, a.iata_code, a.name, a.municipality, a.iso_country, r5(+a.latitude_deg), r5(+a.longitude_deg), Math.round(a.elevation_ft * 0.3048), size, runs]);
}
out.sort((a, b) => b[8] - a[8]);
fs.writeFileSync('app/data/airports.json', JSON.stringify(out));
console.log(out.length, 'aeroportos;', out.filter(a => a[8] === 3).length, 'grandes');
