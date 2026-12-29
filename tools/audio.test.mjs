// Som sem placa de som: um AudioContext de mentira anota o que o jogo pediu.
import test from 'node:test'; import assert from 'node:assert';
import { Audio } from '../src/audio.js';
const param = () => ({ value: 0, alvo: null, setTargetAtTime(v) { this.alvo = v; }, setValueAtTime(v) { this.value = v; }, exponentialRampToValueAtTime() { } });
class Falso {
  constructor() { this.sampleRate = 100; this.currentTime = .1; this.destination = {}; this.state = 'running'; this.feitos = 0; this.retomadas = 0; }
  no() { this.feitos++; return { gain: param(), frequency: param(), Q: param(), connect() { }, start() { }, stop() { } }; }
  createGain() { return this.no(); } createDynamicsCompressor() { return this.no(); } createBufferSource() { return this.no(); } createBiquadFilter() { return this.no(); } createOscillator() { return this.no(); }
  createBuffer(c, n) { const d = new Float32Array(n); return { getChannelData: () => d }; }
  resume() { this.retomadas++; return Promise.resolve(); }
}
const voo = { rpm: .8, thr: 1, ab: 0, v: 60, inside: false, horn: false, rain: 0, active: true, ahead: 0 };
const liga = () => { globalThis.AudioContext = Falso; const a = new Audio(); a.start(); return a; };

test('cria uma vez e depois só retoma', () => { const a = liga(), x = a.x; a.start(); assert.equal(a.x, x); assert.equal(x.retomadas, 1); assert.equal(a.erro, ''); });
test('sem placa de som o voo segue mudo, com o motivo guardado', () => {
  globalThis.AudioContext = class { constructor() { throw Error('sem dispositivo'); } }; const a = new Audio(); a.start(); assert.equal(a.erro, 'sem dispositivo');
  a.update(voo); a.play('touch'); a.boom(1, 0, false); a.say('teste'); a.callouts(90, true);
  globalThis.AudioContext = Falso; a.start(); assert.equal(a.erro, ''); assert.ok(a.x, 'o próximo voo tenta de novo');
});
test('falha ao retomar não derruba o jogo', async () => { const a = liga(); a.x.resume = () => Promise.reject(Error('bloqueado')); a.start(); await new Promise(r => setTimeout(r)); assert.equal(a.erro, 'bloqueado'); });
test('mudo e pausa zeram o volume geral', () => { const a = liga(); a.vol = .5; a.update(voo); assert.equal(a.m.gain.alvo, .5); a.update({ ...voo, active: false }); assert.equal(a.m.gain.alvo, 0); a.vol = 0; a.update(voo); assert.equal(a.m.gain.alvo, 0); });
test('buzina de alerta só toca com alerta', () => { const a = liga(); a.update(voo); assert.equal(a.hg.gain.alvo, 0); a.update({ ...voo, horn: true }); assert.ok(a.hg.gain.alvo > 0); });
test('altura falada: uma vez por patamar, só descendo, e calada com a voz desligada', () => {
  const ditos = []; globalThis.SpeechSynthesisUtterance = class { constructor(t) { this.t = t; } }; globalThis.speechSynthesis = { speak: u => ditos.push(u.t) }; const a = liga();
  a.callouts(90, false); a.callouts(95, true); a.callouts(90, true); a.callouts(45, true); assert.deepEqual(ditos, ['cem', 'cinquenta']);
  a.voice = false; a.callouts(9, true); assert.equal(ditos.length, 2);
});
