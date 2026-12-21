// Fuso horário real por país/longitude, fase do dia e Lua.
import { RAD, DEG, sunDir, wrapPi, clamp, smooth } from './geo.js';
const A = 'America/', E = 'Europe/';
const MULTI = { // [longitude leste máxima, zona], de oeste para leste
  US: [[-154.5, 'Pacific/Honolulu', 0, 30], [-130, A + 'Anchorage'], [-114.5, A + 'Los_Angeles'], [-102, A + 'Denver'], [-86, A + 'Chicago'], [180, A + 'New_York']],
  CA: [[-120, A + 'Vancouver'], [-110, A + 'Edmonton'], [-102, A + 'Regina'], [-90, A + 'Winnipeg'], [-68, A + 'Toronto'], [-59.5, A + 'Halifax'], [180, A + 'St_Johns']],
  BR: [[-66.5, A + 'Rio_Branco'], [-53, A + 'Manaus'], [-34, A + 'Sao_Paulo'], [180, A + 'Noronha']],
  MX: [[-114, A + 'Tijuana'], [-105.5, A + 'Hermosillo'], [-87.6, A + 'Mexico_City'], [180, A + 'Cancun']],
  RU: [[-100, 'Asia/Anadyr'], [23, E + 'Kaliningrad'], [47, E + 'Moscow'], [53, E + 'Samara'], [67, 'Asia/Yekaterinburg'], [76, 'Asia/Omsk'], [98, 'Asia/Krasnoyarsk'], [115, 'Asia/Irkutsk'], [130, 'Asia/Yakutsk'], [141, 'Asia/Vladivostok'], [155, 'Asia/Magadan'], [180, 'Asia/Kamchatka']],
  AU: [[129, 'Australia/Perth'], [138, 'Australia/Darwin', -26], [141, 'Australia/Adelaide'], [180, 'Australia/Brisbane', -29], [180, 'Australia/Sydney']],
  ID: [[114.5, 'Asia/Jakarta'], [125, 'Asia/Makassar'], [180, 'Asia/Jayapura']], CD: [[24, 'Africa/Kinshasa'], [180, 'Africa/Lubumbashi']], CL: [[-100, 'Pacific/Easter'], [180, A + 'Santiago']], EC: [[-85, 'Pacific/Galapagos'], [180, A + 'Guayaquil']],
  PT: [[-20, 'Atlantic/Azores'], [180, E + 'Lisbon']], ES: [[-12, 'Atlantic/Canary'], [180, E + 'Madrid']], AR: [[180, A + 'Argentina/Buenos_Aires']], CN: [[180, 'Asia/Shanghai']], DE: [[180, E + 'Berlin']], NZ: [[180, 'Pacific/Auckland']], GL: [[180, A + 'Nuuk']], KZ: [[180, 'Asia/Almaty']], MN: [[180, 'Asia/Ulaanbaatar']], MY: [[180, 'Asia/Kuala_Lumpur']], UA: [[180, E + 'Kyiv']], UZ: [[180, 'Asia/Tashkent']]
};
export function zoneOf(cc, lat, lon) { // radianos; sem país = fuso náutico
  const n = lat * DEG, m = MULTI[cc]; let d = lon * DEG; if (cc === 'US' && d > 165) d = -179;
  if (m) return m.find(z => d <= z[0] && (z[2] === undefined || (z[2] >= 0 ? n < z[3] : n > z[2])))?.[1] || m[m.length - 1][1];
  if (cc) try { const z = new Intl.Locale('und-' + cc).getTimeZones(); if (z?.length) return z[0]; } catch { }
  const o = Math.round(d / 15); return o ? `Etc/GMT${o > 0 ? '-' : '+'}${Math.abs(o)}` : 'Etc/GMT';
}
const fm = {};
export function offsetOf(zone, ms) { // horas em relação ao UTC, com horário de verão
  const f = fm[zone] ||= new Intl.DateTimeFormat('en-US', { timeZone: zone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' });
  const p = {}; for (const x of f.formatToParts(ms)) p[x.type] = +x.value; return Math.round((Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - ms) / 9e5) / 4;
}
export const utcHours = ms => (ms / 36e5) % 24, dayOf = ms => (ms - Date.UTC(new Date(ms).getUTCFullYear(), 0, 1)) / 864e5 + 1;
export const sunAt = (lat, lon, ms) => sunDir(lat, lon, utcHours(ms), dayOf(ms));
export const clock = (ms, zone) => { const o = offsetOf(zone, ms), d = new Date(ms + o * 36e5); return { h: d.getUTCHours(), m: d.getUTCMinutes(), text: String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0'), utc: 'UTC' + (o ? (o > 0 ? '+' : '−') + Math.floor(Math.abs(o)) + (o % 1 ? ':' + String(Math.abs(o % 1) * 60).padStart(2, '0') : '') : '') }; };
export function phaseOf(lat, lon, ms) {
  const e = Math.asin(clamp(sunAt(lat, lon, ms)[1], -1, 1)) * DEG, up = sunAt(lat, lon, ms + 3e5)[1] > sunAt(lat, lon, ms)[1];
  return e < -18 ? 'Noite' : e < -12 ? 'Crepúsculo astronômico' : e < -6 ? 'Crepúsculo náutico' : e < -.8 ? (up ? 'Aurora' : 'Crepúsculo') : e < 2 ? (up ? 'Nascer do sol' : 'Pôr do sol') : e < 10 ? (up ? 'Início da manhã' : 'Hora dourada') : 'Dia';
}
export function timeFor(lat, lon, ms, elev, rising) { // próximo instante em que o sol passa por essa elevação
  let best = ms, bd = 1e9; for (let i = 0; i < 1440; i += 2) { const t = ms + i * 6e4, e = Math.asin(clamp(sunAt(lat, lon, t)[1], -1, 1)) * DEG, up = sunAt(lat, lon, t + 12e4)[1] > sunAt(lat, lon, t)[1], d = Math.abs(e - elev) + (up === rising ? 0 : 60); if (d < bd - .3) { bd = d; best = t; } } return best;
}
export function moonAt(lat, lon, ms) { // aproximação por fase média: basta para o céu
  const ph = (((ms - Date.UTC(2026, 0, 18, 19, 52)) / 864e5 / 29.530588) % 1 + 1) % 1, ec = (dayOf(ms) - 80) / 365.25 * 2 * Math.PI + ph * 2 * Math.PI, dec = Math.asin(Math.sin(23.44 * RAD) * Math.sin(ec)), ha = wrapPi((utcHours(ms) - 12) * 15 * RAD + lon - ph * 2 * Math.PI);
  const sl = Math.sin(lat), cl = Math.cos(lat), cd = Math.cos(dec), sd = Math.sin(dec), ch = Math.cos(ha); return { d: [-cd * Math.sin(ha), sl * sd + cl * cd * ch, -(cl * sd - sl * cd * ch)], light: (1 - Math.cos(ph * 2 * Math.PI)) / 2, phase: ph };
}
// 0 = cidade acesa, 1 = madrugada: apaga das 22h às 2h, reacende das 4h30 às 6h30
export const lateAt = h => { const t = (h + 12) % 24; return smooth(10, 14, t) * (1 - smooth(16.5, 18.5, t)); };
