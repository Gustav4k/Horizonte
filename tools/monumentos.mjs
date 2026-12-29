// node tools/monumentos.mjs <pasta dos .glb> <lugares.json> [ids] : simplifica e comprime os monumentos para app/data/monumentos
import fs from 'fs'; import path from 'path'; import assert from 'assert';
import { MeshoptSimplifier as S, MeshoptEncoder as E } from 'meshoptimizer';
await S.ready; await E.ready; const [dir, lug, ...so] = process.argv.slice(2), OUT = 'app/data/monumentos', MAX = 70000, LONGE = 9000; fs.mkdirSync(OUT, { recursive: true });
const lista = [];
for (const m of JSON.parse(fs.readFileSync(lug, 'utf8'))) {
  const f = m.id === 'cristo' ? path.join(dir, '..', 'obj_Cristo.glb') : path.join(dir, m.id + '.glb'), b = fs.readFileSync(f), n = b.readUInt32LE(12), j = JSON.parse(b.toString('utf8', 20, 20 + n)), o = 28 + n;
  const ler = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], c = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[a.componentType], at = o + (v.byteOffset || 0) + (a.byteOffset || 0); return new T(b.buffer.slice(b.byteOffset + at, b.byteOffset + at + a.count * c * T.BYTES_PER_ELEMENT)); };
  const P = [], N = [], C = [], I = []; let nv = 0;
  for (const p of j.meshes.flatMap(q => q.primitives)) {
    const a = p.attributes, pos = ler(a.POSITION), nor = ler(a.NORMAL), k = pos.length / 3, cor = a.TEXCOORD_3 !== undefined, u1 = cor && ler(a.TEXCOORD_1), u2 = cor && ler(a.TEXCOORD_2), u3 = cor && ler(a.TEXCOORD_3), luz = (j.materials[p.material]?.name || '').startsWith('luz'), c = new Uint8Array(k * 4);
    for (let i = 0; i < k; i++) { const ao = cor ? .45 + .55 * u1[i * 2] : 1, x = cor ? [u2[i * 2], 1 - u2[i * 2 + 1], u3[i * 2]] : [.58, .57, .52], r = cor ? 1 - u3[i * 2 + 1] : .5; for (let q = 0; q < 3; q++) c[i * 4 + q] = Math.round(255 * Math.sqrt(Math.min(1, Math.max(0, x[q] * (luz ? 1 : ao))))); c[i * 4 + 3] = luz ? 255 : Math.round(200 * Math.min(1, (r - (r >= .5 ? .5 : 0)) * 2)); }
    P.push(pos); N.push(nor); C.push(c); I.push(ler(p.indices).map(i => i + nv)); nv += k;
  }
  const cat = (L, T) => { const r = new T(L.reduce((s, x) => s + x.length, 0)); let k = 0; for (const x of L) { r.set(x, k); k += x.length; } return r; };
  const pos = cat(P, Float32Array), nor = cat(N, Float32Array), col = cat(C, Uint8Array), idx = Uint32Array.from(cat(I, Uint32Array)), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < pos.length; i++) { lo[i % 3] = Math.min(lo[i % 3], pos[i]); hi[i % 3] = Math.max(hi[i % 3], pos[i]); }
  if (!so.length || so.includes(m.id)) {
    const at = new Float32Array(nv * 6); for (let i = 0; i < nv; i++) for (let q = 0; q < 3; q++) { at[i * 6 + q] = nor[i * 3 + q]; at[i * 6 + 3 + q] = col[i * 4 + q] / 255; }
    const red = (de, alvo, erro, w) => S.simplifyWithAttributes(de, pos, 3, at, 6, [w, w, w, w, w, w], null, Math.min(de.length, alvo * 3), erro, ['Prune'])[0], A = idx.length > MAX * 3 ? red(idx, MAX, .003, .3) : idx, B = A.length > LONGE * 3 ? red(A, LONGE, .06, .1) : A;
    const [re, uni] = E.reorderMesh(Uint32Array.from(A), true, true), q = new Uint16Array(uni * 4), nn = new Int8Array(uni * 4), cc = new Uint8Array(uni * 4), a2 = Uint32Array.from(A, i => re[i]), pr = new Float32Array(uni * 3); for (let i = 0; i < nv; i++) if (re[i] !== 0xffffffff) pr.set(pos.subarray(i * 3, i * 3 + 3), re[i] * 3);
    const b2 = B.length > LONGE * 9 ? S.simplifySloppy(a2, pr, 3, null, LONGE * 6, .05)[0] : Uint32Array.from(B, i => re[i]); assert(!b2.includes(0xffffffff), 'o modelo distante usa vértice que o próximo não tem: ' + m.id);
    for (let i = 0; i < nv; i++) { const v = re[i]; if (v === 0xffffffff) continue; for (let k = 0; k < 3; k++) { q[v * 4 + k] = Math.round((pos[i * 3 + k] - lo[k]) / (hi[k] - lo[k] || 1) * 65535); nn[v * 4 + k] = Math.round(nor[i * 3 + k] * 127); } cc.set(col.subarray(i * 4, i * 4 + 4), v * 4); }
    const u8 = x => new Uint8Array(x.buffer, x.byteOffset, x.byteLength), st = [[q, uni, 8, 'ATTRIBUTES'], [nn, uni, 4, 'ATTRIBUTES'], [cc, uni, 4, 'ATTRIBUTES'], [a2, a2.length, 4, 'TRIANGLES'], [b2, b2.length, 4, 'TRIANGLES']].map(([x, k, s, mo]) => { const e = E.encodeGltfBuffer(u8(x), k, s, mo); return { k, s, mo, e }; });
    let h = Buffer.from(JSON.stringify({ lo, hi, s: st.map(x => [x.k, x.s, x.mo, x.e.length]) })); const t = Buffer.alloc(4); t.writeUInt32LE(h.length); fs.writeFileSync(`${OUT}/${m.id}.bin`, Buffer.concat([t, h, ...st.map(x => Buffer.from(x.e))])); console.log(m.id, idx.length / 3 | 0, '->', a2.length / 3 | 0, b2.length / 3 | 0, uni);
  }
  lista.push([m.id, m.nome, +m.lat.toFixed(6), +m.lon.toFixed(6), m.frente, ...[lo[0], hi[0], lo[2], hi[2], hi[1]].map(x => +x.toFixed(1))]);
}
fs.writeFileSync(`${OUT}/lista.json`, JSON.stringify(lista)); console.log(lista.length, 'monumentos');
