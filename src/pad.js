// Controle (Xbox, PlayStation, Nintendo e genéricos): voo, câmera, menus, teclado virtual e vibração.
import { clamp } from './geo.js';
// nome na tela de cada botão, pela posição padrão
const FACE = { xbox: ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Menu', 'L3', 'R3'], ps: ['✕', '○', '□', '△', 'L1', 'R1', 'L2', 'R2', 'Share', 'Options', 'L3', 'R3'], nin: ['B', 'A', 'Y', 'X', 'L', 'R', 'ZL', 'ZR', '−', '+', 'L3', 'R3'] };
export const kindOf = id => /054c|playstation|dualshock|dualsense|wireless controller/i.test(id) ? 'ps' : /057e|nintendo|switch|pro controller/i.test(id) ? 'nin' : 'xbox';
// tecla do texto -> botão (número) ou nome do direcional
const KEY = { R: 7, F: 6, S: 'o analógico esquerdo', D: 'o analógico esquerdo', A: 'o analógico esquerdo', QE: '4/5', C: 3, V: 'direcional →', M: 8, Esc: 9 };
export const PADKEYS = [['Analógico esquerdo', 'Nariz e inclinação (para trás sobe)'], ['Analógico direito', 'Olhar em volta'], [7, 'Mais potência'], [6, 'Menos potência, reverso no chão'], ['4/5', 'Pedais (leme e direção no chão)'], [0, 'Freios (segure)'], [1, 'Trem de pouso'], [2, 'Freio aerodinâmico'], [3, 'Trocar de câmera'], ['Direcional ↓ ↑', 'Baixar e recolher flaps'], ['Direcional →', 'Copiloto voa e pousa'], ['Direcional ←', 'Piloto automático'], [10, 'Pairar (naves e jatos de filme)'], [11, 'Olhar para a frente'], [8, 'Mapa grande'], [9, 'Pausa'], ['8+0', 'Luzes'], ['8+1', 'Fumaça colorida'], ['8+2', 'Acelerar o tempo'], ['8+3', 'Foto em Imagens/Horizonte'], ['8+10', 'Freio de estacionamento'], ['8+11', 'Ligar e cortar o motor'], ['8+9', 'Esconder a tela de dados'], ['Com piloto automático', '↑ ↓ altitude, #4 #5 proa, #6 #7 velocidade, #2 rota, #10 pouso']];
const DZ = .12, dead = v => Math.abs(v) < DZ ? 0 : (v - Math.sign(v) * DZ) / (1 - DZ);
export const curve = v => { const z = dead(v); return z * Math.abs(z) * .6 + z * .4; };
// lê qualquer controle no formato padrão; os genéricos trazem o direcional no eixo 9 e o analógico direito em 2 e 5
export function read(p) {
  const b = Array.from({ length: 17 }, (_, i) => p.buttons[i]?.value || (p.buttons[i]?.pressed ? 1 : 0)), x = [...p.axes]; if (p.mapping !== 'standard') { const h = x[9]; if (h !== undefined && Math.abs(h) <= 1.01) { const i = Math.round((h + 1) * 3.5); b[12] = +(i === 7 || i < 2); b[15] = +(i > 0 && i < 4); b[13] = +(i > 2 && i < 6); b[14] = +(i > 4 && i < 8); } if (x.length > 5) x[3] = x[5]; }
  return { b, x: [x[0] || 0, x[1] || 0, x[2] || 0, x[3] || 0] };
}
// próximo elemento na direção (dx,dy): pesa a distância à frente e o quanto foge da linha
export function nearest(cur, list, dx, dy) {
  let best = null, bd = 1e9; const gap = (a0, a1, b0, b1) => Math.max(0, b0 - a1, a0 - b1);
  for (const q of list) { if (q === cur) continue; const f = dx ? dx * ((q.l + q.r) / 2 - (cur.l + cur.r) / 2) : dy * ((q.t + q.b) / 2 - (cur.t + cur.b) / 2); if (f < 3) continue; const off = dx ? gap(cur.t, cur.b, q.t, q.b) : gap(cur.l, cur.r, q.l, q.r), side = dx ? Math.abs(q.t + q.b - cur.t - cur.b) : Math.abs(q.l - cur.l); if (dx && off > 60) continue; const d = f + off * 3 + side * .08; if (d < bd) { bd = d; best = q; } } return best;
}
const ROWS = ['1234567890', 'QWERTYUIOP', 'ASDFGHJKLÇ', 'ZXCVBNM-. '];
const COLORS = ['#ffffff', '#c9ced2', '#7d868c', '#22252a', '#050506', '#b8291f', '#e8541c', '#ff8f45', '#ffd21f', '#8cc63f', '#0a8f46', '#1aa6a6', '#2f8fd8', '#12307d', '#5b3fa0', '#d94f8c'];

export class Pad {
  constructor(g, ui) {
    this.g = g; this.ui = ui; this.prev = new Array(17).fill(0); this.act = false; this.kind = 'xbox'; this.rep = 0; this.osk = null; this.shift = false; this.id = null; this.ap = 0;
    addEventListener('keydown', e => { if (e.isTrusted) this.use(false); }); addEventListener('pointerdown', e => { if (e.isTrusted) this.use(false); });
    addEventListener('gamepadconnected', e => { this.kind = kindOf(e.gamepad.id); this.use(true); ui.toast('Controle conectado. Os botões estão em Comandos'); });
    addEventListener('gamepaddisconnected', () => { if (![...navigator.getGamepads()].some(Boolean)) { this.use(false); this.g.pad = null; ui.toast('Controle desconectado'); if (g.mode === 'fly') ui.pause(true); } });
    g.snd.onplay = k => { const R = { touch: [.5, .7, 180], crash: [1, 1, 900], gear: [.25, .1, 260], boom: [1, .6, 520], alarm: [.2, .5, 160] }[k]; if (R) this.rumble(...R); };
  }
  use(v) { if (v === this.act) return; this.act = v; document.body.classList.toggle('pad', v); if (!v) this.keyboard(null); this.ui.labels(); }
  name(i) { return typeof i === 'number' ? FACE[this.kind][i] : String(i).replace(/\d+/g, n => FACE[this.kind][n]).replace(/([+/])/, ' $1 '); }
  keys() { return PADKEYS.map(([a, b]) => [this.name(a), b.replace(/#(\d+)/g, (_, n) => this.name(+n))]); }
  // textos do jogo trazem a tecla entre colchetes: [R]
  text(t) { return String(t ?? '').replace(/\[(\w+)\]/g, (m, k) => this.act && k in KEY ? this.name(KEY[k]) : k === 'QE' ? 'Q e E' : k); }
  rumble(s, w, ms) { if (!this.act || !this.ui.rumble()) return; const p = this.cur; p?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: s, weakMagnitude: w }).catch(() => { }); }
  poll(dt) {
    let p = null; for (const q of navigator.getGamepads()) { if (!q) continue; const on = q.buttons.some(b => b.value > .3) || q.axes.slice(0, 4).some(v => Math.abs(v) > .45 && Math.abs(v) <= 1); if (on || !p) p = q; if (on) break; } const g = this.g; this.cur = p; if (!p) { g.pad = null; return; }
    if (p.id !== this.id) { this.id = p.id; this.kind = kindOf(p.id); this.prev.fill(1); this.ui.labels(); } const s = read(p), b = s.b, hit = i => b[i] > .4 && !this.prev[i], up = i => b[i] <= .4 && this.prev[i];
    if (b.some((v, i) => v > .4 && !this.prev[i]) || s.x.some(v => Math.abs(v) > .45)) this.use(true);
    if (g.mode === 'fly') { if (this.osk) this.keyboard(null); this.fly(s, b, hit, up, dt); } else { g.pad = null; this.wasShift = this.combo = false; this.menu(s, b, hit, dt); }
    this.prev = b.map(v => v > .4 ? 1 : 0);
  }
  fly(s, b, hit, up, dt) {
    const g = this.g, U = this.ui, P = g.pilot, ap = P.on && !P.m.full, sh = b[8] > .4, T = b[7] - b[6];
    g.pad = { a: curve(s.x[0]), e: curve(s.x[1]), r: ap ? 0 : (b[5] > .4) - (b[4] > .4), t: !ap && Math.abs(T) > .06 ? T : 0, br: !sh && b[0] > .4 };
    if (hit(8)) this.combo = false; const C = (i, f) => { if (hit(i)) { if (sh && i !== 8) this.combo = true; f(); } };
    if (sh) { C(0, () => g.cmd('lights')); C(1, () => g.cmd('smoke')); C(2, () => g.cmd('warp')); C(3, U.photo); C(10, () => g.cmd('park')); C(11, () => g.cmd('engine')); C(9, U.hide); }
    else {
      C(1, () => g.cmd('gear')); C(3, () => g.cmd('cam')); C(14, () => g.cmd('ap')); C(15, () => g.cmd('copilot')); C(9, () => U.pause(true)); C(11, () => { g.look.yaw = g.look.pit = 0; g.look.z = 1; });
      if (ap) { // ajuste fino do piloto automático, com repetição ao segurar
        const k = b[12] > .4 ? ['alt', 1] : b[13] > .4 ? ['alt', -1] : b[5] > .4 ? ['hdg', 1] : b[4] > .4 ? ['hdg', -1] : b[7] > .4 ? ['spd', 1] : b[6] > .4 ? ['spd', -1] : null; if (!k) this.ap = 0; else if ((this.ap -= dt) <= 0) { const first = this.apk !== k.join(); this.apk = k.join(); this.ap = first ? .35 : .12; U.apAdj(...k); } if (!k) this.apk = ''; C(2, () => U.apMode('nav')); C(10, () => U.apMode('app'));
      } else { C(2, () => g.cmd('spl')); C(10, () => g.cmd('hover')); C(12, () => g.cmd('flap-')); C(13, () => g.cmd('flap+')); }
    }
    if (up(8) && !this.combo) U.map(); // sozinho, o botão abre o mapa ao soltar
    const x = curve(s.x[2]), y = curve(s.x[3]);
    if (U.mapOpen()) { if (x || y) U.pan(x * dt * 700, y * dt * 700); } else if (g.camMode === 4) { g.orb.yaw += x * dt * 2.2; g.orb.pit = clamp(g.orb.pit + y * dt * 1.5, -.35, 1.45); } else if (x || y || this.looking) { const f = 1 - Math.exp(-dt * 7), L = g.look; L.yaw += (x * 2.5 - L.yaw) * f; L.pit += (-y * 1.1 - L.pit) * f; this.looking = !!(x || y) || Math.abs(L.yaw) + Math.abs(L.pit) > .01; if (!this.looking) L.yaw = L.pit = 0; }
  }
  step(s, b, dt) { // direção com repetição
    const x = b[15] > .4 || s.x[0] > .55 ? 1 : b[14] > .4 || s.x[0] < -.55 ? -1 : 0, y = b[13] > .4 || s.x[1] > .55 ? 1 : b[12] > .4 || s.x[1] < -.55 ? -1 : 0; if (!x && !y) { this.rep = 0; this.held = false; return null; } if ((this.rep -= dt) > 0) return null; this.rep = this.held ? .11 : .36; this.held = true; return y && !(x && Math.abs(s.x[0]) > Math.abs(s.x[1])) ? [0, y] : [x, 0];
  }
  menu(s, b, hit, dt) {
    const U = this.ui, d = this.step(s, b, dt); if (this.osk) return this.type(d, hit); const L = U.layer(); if (!L) return;
    if (d) this.move(L, ...d); if (hit(0)) this.press(L); if (hit(1)) U.back(); if (hit(9)) U.start(); if (hit(4)) U.tab(-1); if (hit(5)) U.tab(1);
    const x = curve(s.x[2]), y = curve(s.x[3]), z = b[7] - b[6]; U.right(x, y, Math.abs(z) > .06 ? z : 0, dt); if (hit(2)) U.pick();
  }
  items(L) { return [...L.querySelectorAll('button:not(:disabled),input:not(:disabled)')].filter(e => e.offsetParent && !e.closest('.list')).map(e => { const r = e.getBoundingClientRect(); return { e, l: r.left, r: r.right, t: r.top, b: r.bottom }; }).filter(q => q.r > q.l); }
  move(L, dx, dy) {
    const I = this.items(L), c = I.find(q => q.e === document.activeElement); if (!c) return this.first(L);
    if (dx && c.e.type === 'range') { c.e.value = +c.e.value + dx * (+c.e.step || 1); c.e.dispatchEvent(new Event('input')); return; }
    if (dx && c.e.type === 'color') { const i = COLORS.indexOf(c.e.value); const n = (i + dx + COLORS.length) % COLORS.length; if (i >= 0 ? (dx > 0 ? i < COLORS.length - 1 : i > 0) : true) { c.e.value = COLORS[i < 0 ? 0 : n]; c.e.dispatchEvent(new Event('input')); return; } }
    const n = nearest(c, I, dx, dy); if (n) { n.e.focus({ preventScroll: true }); n.e.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
  }
  first(L) { const I = this.items(L), q = I.find(q => q.e.matches('.prime,.craft')) || I.find(q => q.e.matches('.page button,.page input')) || I[0]; q?.e.focus(); }
  press(L) { const e = document.activeElement; if (!e || !L.contains(e) || !e.matches('button,input')) return this.first(L); if (e.matches('input:not([type])')) return this.keyboard(e); if (e.type === 'range' || e.type === 'color') return; const id = e.dataset.id; e.click(); if (id) L.querySelector(`[data-id="${id}"]`)?.focus(); }
  // ---------- teclado virtual: o foco continua no campo, aqui só anda o realce
  keyboard(inp) {
    document.getElementById('osk')?.remove(); if (!inp) { this.osk = null; return; } const air = !!inp.nextElementSibling?.matches('.list'), box = document.createElement('div'); box.id = 'osk';
    box.innerHTML = ROWS.map(r => `<div>${[...r].map(c => `<span>${c === ' ' ? 'espaço' : c}</span>`).join('')}</div>`).join('') + `<p>${[[0, 'digita'], [2, 'apaga'], ...(air ? [['4/5', 'escolhe na lista']] : []), [9, 'confirma'], [1, 'fecha']].map(([i, t]) => `<b>${this.name(i)}</b> ${t}`).join(' &nbsp; ')}</p>`; document.body.append(box); this.osk = { inp, box, x: 0, y: 1, air }; if (air) { inp.value = ''; } this.paint();
  }
  paint() { const o = this.osk; [...o.box.querySelectorAll('div')].forEach((r, j) => [...r.children].forEach((c, i) => c.classList.toggle('on', i === o.x && j === o.y))); }
  type(d, hit) {
    const o = this.osk, I = o.inp, send = k => I.dispatchEvent(new KeyboardEvent('keydown', { key: k, code: k })), put = v => { if (I.maxLength > 0 && v.length > I.maxLength) return; I.value = v; I.dispatchEvent(new Event('input')); };
    if (d) { o.y = (o.y + d[1] + 4) % 4; o.x = (o.x + d[0] + ROWS[o.y].length) % ROWS[o.y].length; this.paint(); } if (hit(0)) put(I.value + ROWS[o.y][o.x]); if (hit(2)) put(I.value.slice(0, -1)); if (o.air && hit(4)) send('ArrowUp'); if (o.air && hit(5)) send('ArrowDown');
    if (hit(9)) { this.keyboard(null); if (o.air) send('Enter'); I.blur(); I.focus(); } else if (hit(1)) { this.keyboard(null); I.blur(); if (o.air) this.ui.refresh(); I.focus(); }
  }
}
