// Roda dentro do navegador (node exporta.mjs --cabine): tira a cabine de cada aeronave do jogo antigo, em metros a partir do olho do piloto.
import * as THREE from 'three';
import { FLEET } from '../../../Horizonte/src/fleet.js';
import { Model } from '../../../Horizonte/src/model.js';
import { Cockpit } from '../../../Horizonte/src/cabin.js';
const manda = (n, b) => fetch('/' + n, { method: 'POST', body: b }), png = c => c.convertToBlob({ type: 'image/png' });
const chave = c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let h = c.width * 4099 + c.height; for (let i = 0; i < d.length; i += 97) h = Math.imul(h, 31) + d[i] | 0; return h; };
const LADO = 2048, placas = new Map(); // painéis de interruptores: poucos desenhos, todos numa imagem só que as 36 dividem

function pecas(ck) {
  const fora = new Set(ck.gh.map(q => q[1])), luz = new Map(ck.lit), R = [];
  const anda = (o, g, base) => { if (fora.has(o)) return; if (o === ck.stick) [g, base] = ['cabman', o.matrixWorld.clone().invert()]; else if (o === ck.thr) [g, base] = ['cabpot', o.matrixWorld.clone().invert()]; if (o.isMesh && !(o.material.transparent && o.material !== ck.hm)) R.push([o, g, new THREE.Matrix4().multiplyMatrices(base, o.matrixWorld), luz.get(o.material) || 0]); o.children.forEach(c => anda(c, g, base)); };
  ck.g.position.set(0, 0, 0); ck.g.updateMatrixWorld(true); ck.og.updateMatrixWorld(true); anda(ck.g, 'cab', new THREE.Matrix4()); anda(ck.og, 'cab', new THREE.Matrix4()); return R;
}
(async () => {
  await document.fonts.ready; const T = [];
  for (const s of FLEET) {
    const m = new Model(s, s.liv, {}), casco = Math.max(.5, ...m.bodies.slice(0, 1).flatMap(b => b.map(r => r[1] || 0))) + .04; m.dispose(); const ck = new Cockpit(s, s.cg), P = pecas(ck); T.push([s, ck, P, casco]);
    for (const [o] of P) { const t = o.material.map; if (t && t !== ck.tex && t !== ck.ht && !o.material.alphaTest) { t.k ??= chave(t.image); if (!placas.has(t.k)) placas.set(t.k, { c: t.image }); } }
  }
  const A = new OffscreenCanvas(LADO, LADO), g = A.getContext('2d'); let x = 0, y = 0, linha = 0;
  for (const p of [...placas.values()].sort((a, b) => b.c.height - a.c.height)) { if (x + p.c.width > LADO) { x = 0; y += linha + 4; linha = 0; } p.x = x; p.y = y; x += p.c.width + 4; linha = Math.max(linha, p.c.height); if (y + p.c.height > LADO) throw Error('chaves não cabem'); g.drawImage(p.c, p.x, p.y); }
  await manda('chaves.png', await png(A));
  for (const [s, ck, P, casco] of T) {
    const B = [], partes = []; let shell = null;
    for (const [o, grupo, M, k] of P) {
      const q = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry, a = q.attributes, n = a.position.count, m = o.material, slot = m === ck.scr ? 1 : m === ck.hm ? 2 : 0, p = a.position.clone().applyMatrix4(M), N = a.normal.clone().transformDirection(M), uv = a.uv ? a.uv.array.slice() : new Float32Array(n * 2); let tipo = 0;
      if (m.alphaTest) { tipo = 2; shell = m.map.image; } else if (!slot && m.map) { tipo = 1; const r = placas.get(m.map.k); for (let i = 0; i < n; i++) { uv[i * 2] = (r.x + .5 + uv[i * 2] * (r.c.width - 1)) / LADO; uv[i * 2 + 1] = 1 - (r.y + .5 + (1 - uv[i * 2 + 1]) * (r.c.height - 1)) / LADO; } }
      partes.push({ g: grupo, slot, n, tipo, luz: m === ck.rm ? .9 : k, cor: m.color.toArray(), rug: m.roughness ?? 1, met: m.metalness ?? 0 }); B.push(p.array, N.array, uv);
    }
    if (shell) await manda(s.id + '_cab.png', await png(shell)); await manda(s.id + '.bin', new Blob(B.map(b => new Float32Array(b))));
    await manda(s.id + '.json', JSON.stringify({ partes, casco, frente: -ck.L.z0 - .02, man: ck.stick.position.toArray(), pot: ck.thr.position.toArray(), volante: !!ck.yoke, puxa: !!ck.push, relogio: !!ck.steam, heli: ck.L.heli, madeira: ['cub', 'bis14'].includes(s.id) }));
    await manda('log', s.id + ' ' + partes.reduce((t, p) => t + p.n / 3, 0));
  }
  await manda('fim', '');
})().catch(e => manda('log', 'ERRO ' + e.stack).then(() => manda('fim', '')));
