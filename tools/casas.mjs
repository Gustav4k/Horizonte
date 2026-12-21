// Converte casas.glb (modeladas no SolidCraft) em app/data/casas.json: posição + papel do material por triângulo
import fs from 'fs';
const d = fs.readFileSync('tools/casas.glb'), n = d.readUInt32LE(12), j = JSON.parse(d.subarray(20, 20 + n)), bin = d.subarray(20 + n + 8);
const ROLES = ['wall', 'roof', 'glass', 'trim', 'door', 'metal', 'conc', 'slab', 'hedge', 'pool'], out = [0, 1, 2, 3, 4, 5].map(() => ({ p: [], r: [] }));
const acc = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], o = (v.byteOffset || 0) + (a.byteOffset || 0), c = { SCALAR: 1, VEC3: 3 }[a.type], T = { 5126: [Float32Array, 4], 5125: [Uint32Array, 4], 5123: [Uint16Array, 2] }[a.componentType]; return new T[0](bin.buffer.slice(bin.byteOffset + o, bin.byteOffset + o + a.count * c * T[1])); };
for (const nd of j.nodes) { if (nd.mesh === undefined) continue; const [, m, role] = /^m(\d)_([a-z]+)_/.exec(nd.name), t = nd.translation || [0, 0, 0]; for (const p of j.meshes[nd.mesh].primitives) { const P = acc(p.attributes.POSITION); for (const i of acc(p.indices)) out[m].p.push(+(((P[i * 3] + t[0]) / 1000) - m * 60).toFixed(2), +((P[i * 3 + 2] + t[2]) / 1000).toFixed(2), +(-(P[i * 3 + 1] + t[1]) / 1000).toFixed(2)); for (let k = 0; k < j.accessors[p.indices].count / 3; k++) out[m].r.push(ROLES.indexOf(role)); } }
out.forEach((o, i) => { const c = k => o.p.filter((_, q) => q % 3 === k); console.log(i, o.r.length, 'tri', [0, 1, 2].map(k => [Math.min(...c(k)), Math.max(...c(k))].join('..')).join(' ')); });
fs.writeFileSync('app/data/casas.json', JSON.stringify(out));
