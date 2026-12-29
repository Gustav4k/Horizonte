// Som 100% sintetizado: motor por tipo, vento, avisos e chamadas de altura em português.
// [serra Hz base, +Hz, ganho serra, apito Hz, +Hz, ganho apito, ruído Hz, +Hz, ganho ruído, tremor Hz, fundo do tremor]
const T = {
  pistao: [34, 62, .30, 0, 0, 0, 260, 500, .10, 17, .35], merlin: [26, 46, .42, 900, 900, .012, 220, 420, .16, 12, .4], tprop: [62, 44, .16, 1500, 1500, .016, 600, 900, .16, 24, .2],
  jato: [0, 0, 0, 900, 2300, .018, 320, 900, .30, 0, 0], caca: [38, 20, .08, 1300, 2500, .016, 210, 900, .44, 0, 0], heli: [42, 12, .12, 2300, 700, .012, 130, 90, .42, 13, .9], plasma: [58, 74, .14, 340, 520, .05, 900, 900, .07, 6, .25], vento: [0, 0, 0, 0, 0, 0, 300, 0, 0, 0, 0]
};
export class Audio {
  constructor() { this.vol = .7; this.voice = true; this.kind = 'vento'; this.said = {}; this.erro = ''; }
  start() { // precisa de um gesto do usuário
    if (this.x) { this.x.resume().catch(e => this.erro = e.message); return; } let x; try { x = new AudioContext(); } catch (e) { this.erro = e.message; return; } // sem placa de som o voo segue mudo
    this.erro = ''; this.x = x; const m = this.m = x.createGain(); m.gain.value = 0; const lim = x.createDynamicsCompressor(); m.connect(lim); lim.connect(x.destination);
    const b = x.createBuffer(1, x.sampleRate * 3, x.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; this.nb = b; const noise = () => { const s = x.createBufferSource(); s.buffer = b; s.loop = true; s.start(0, Math.random() * 2); return s; };
    const G = (v = 0) => { const g = x.createGain(); g.gain.value = v; return g; }, F = (type, f, q = .7) => { const n = x.createBiquadFilter(); n.type = type; n.frequency.value = f; n.Q.value = q; return n; }, O = (type, f) => { const o = x.createOscillator(); o.type = type; o.frequency.value = f; o.start(); return o; };
    this.eng = G(1); this.cab = F('lowpass', 18000); this.eng.connect(this.cab); this.cab.connect(m); this.trem = G(1); this.trem.connect(this.eng); this.lfo = O('sine', 10); this.lg = G(0); this.lfo.connect(this.lg); this.lg.connect(this.trem.gain);
    this.saw = O('sawtooth', 60); this.saw2 = O('sawtooth', 60.7); this.sg = G(); this.sf = F('lowpass', 700); this.saw.connect(this.sf); this.saw2.connect(this.sf); this.sf.connect(this.sg); this.sg.connect(this.trem);
    this.wh = O('sine', 1000); this.wg = G(); this.wh.connect(this.wg); this.wg.connect(this.eng); this.nf = F('bandpass', 500, .5); this.ng = G(); noise().connect(this.nf); this.nf.connect(this.ng); this.ng.connect(this.trem);
    this.rf = F('lowpass', 130); this.rg = G(); noise().connect(this.rf); this.rf.connect(this.rg); this.rg.connect(this.eng); this.vf = F('bandpass', 700, .4); this.vg = G(); noise().connect(this.vf); this.vf.connect(this.vg); this.vg.connect(m);
    this.hg = G(); this.horn = O('square', 440); const hf = F('lowpass', 1400); this.horn.connect(hf); hf.connect(this.hg); this.hg.connect(m); this.rainf = F('highpass', 2600); this.raing = G(); noise().connect(this.rainf); this.rainf.connect(this.raing); this.raing.connect(m);
  }
  blip(f0, f1, t = .12, v = .12, type = 'sine') { if (!this.x) return; const x = this.x, o = x.createOscillator(), g = x.createGain(), n = x.currentTime; o.type = type; o.frequency.setValueAtTime(f0, n); o.frequency.exponentialRampToValueAtTime(f1, n + t); g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.0001, n + t); o.connect(g); g.connect(this.m); o.start(); o.stop(n + t); }
  burst(f, t, v, q = .8, type = 'bandpass') { if (!this.x) return; const x = this.x, s = x.createBufferSource(), w = x.createBiquadFilter(), g = x.createGain(), n = x.currentTime; s.buffer = this.nb; w.type = type; w.frequency.value = f; w.Q.value = q; g.gain.setValueAtTime(v, n); g.gain.exponentialRampToValueAtTime(.0001, n + t); s.connect(w); w.connect(g); g.connect(this.m); s.start(0, Math.random()); s.stop(n + t); }
  play(k) { this.onplay?.(k); ({ touch: () => { this.burst(1700, .35, .5, 3); this.burst(120, .3, .7, .7, 'lowpass'); }, gear: () => this.burst(320, 1.4, .22, 2), flap: () => this.burst(520, .6, .1, 4), click: () => this.blip(900, 700, .04, .05), ring: () => { this.blip(660, 990, .16, .14); setTimeout(() => this.blip(990, 1320, .2, .12), 90); }, ok: () => [523, 659, 784, 1046].forEach((f, i) => setTimeout(() => this.blip(f, f, .3, .12), i * 110)), crash: () => { this.burst(90, 2.2, 1.4, .5, 'lowpass'); this.burst(900, .9, .6, .5); }, thunder: () => this.burst(70, 3.2, .9, .4, 'lowpass'), ap: () => { this.blip(700, 700, .09, .1, 'triangle'); setTimeout(() => this.blip(520, 520, .14, .1, 'triangle'), 110); }, alarm: () => { this.blip(980, 980, .12, .13, 'square'); } })[k]?.(); }
  boom(v, gap, dull) { // onda N: dois estampidos, proa e cauda, com o ronco depois
    this.onplay?.('boom'); for (const d of [0, gap]) setTimeout(() => { this.burst(dull ? 60 : 85, .55, v * 1.6, .6, 'lowpass'); if (!dull) this.burst(420, .16, v * .8, .5, 'lowpass'); }, d * 1000); if (!dull) setTimeout(() => this.burst(55, 2.6, v * .5, .4, 'lowpass'), gap * 1000 + 120);
  }
  say(t) { if (!this.voice || !this.x || this.vol <= 0 || typeof speechSynthesis === 'undefined') return; const u = new SpeechSynthesisUtterance(t); u.lang = 'pt-BR'; u.rate = 1.15; u.volume = this.vol; speechSynthesis.speak(u); }
  // d: rpm, thr, ab, v (m/s), inside, horn, rain, active
  update(d) {
    if (!this.x) return; const n = this.x.currentTime, S = (p, v, t = .08) => p.setTargetAtTime(v, n, t), q = T[this.kind] || T.vento, r = Math.max(0, d.rpm), w = d.inside ? .55 : 1; S(this.m.gain, d.active ? this.vol : 0, .15);
    S(this.saw.frequency, q[0] + q[1] * r + .1); S(this.saw2.frequency, (q[0] + q[1] * r) * 1.009 + .1); S(this.sg.gain, q[2] * (.25 + .75 * r) * (r > .03 ? 1 : 0)); S(this.sf.frequency, 260 + 900 * r + d.thr * 500); S(this.wh.frequency, q[3] + q[4] * r + .1); S(this.wg.gain, q[5] * Math.min(1, r * 2)); S(this.nf.frequency, q[6] + q[7] * r); S(this.ng.gain, q[8] * r * r * (.5 + .5 * d.thr)); S(this.lfo.frequency, q[9] * (.4 + .6 * r) + .1); S(this.lg.gain, q[10] * .5);
    S(this.rg.gain, d.ab * 1.5 + (q === T.caca || q === T.jato ? r * r * .35 : 0)); S(this.cab.frequency, d.inside ? 900 : 16000); S(this.eng.gain, d.ahead ? 0 : w, d.ahead ? .02 : .04); const V = Math.min(1.4, d.v / 160); S(this.vf.frequency, 300 + V * 900); S(this.vg.gain, V * V * .2 * (d.inside ? 1.1 : .8) + (q === T.vento ? V * .16 : 0)); S(this.hg.gain, d.horn && n % .5 < .3 ? .05 : 0, .01); S(this.raing.gain, d.rain * .05);
  }
  callouts(ft, down) { // altura por rádio: fala só descendo, uma vez por patamar
    const L = [[500, 'quinhentos'], [100, 'cem'], [50, 'cinquenta'], [40, 'quarenta'], [30, 'trinta'], [20, 'vinte'], [10, 'dez']]; for (const [h, t] of L) { if (ft > h * 1.4 + 20) this.said[h] = 0; else if (down && ft < h && ft > h * .6 && !this.said[h]) { this.said[h] = 1; this.say(t); break; } }
  }
}
