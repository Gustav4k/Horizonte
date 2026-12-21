// roda dentro da página de teste: funde as bordas, normaliza o contraste e junta as camadas
const N = 1024, B = 160, M = N - B, S = 512, out = new OffscreenCanvas(2 * S, S * L.length).getContext('2d'), tmp = new OffscreenCanvas(M, M).getContext('2d');
const load = async (k, c) => { const i = new Image(); i.src = `_tc/${k}/plane_Plane_${c}.png`; await i.decode(); const g = new OffscreenCanvas(N, N).getContext('2d'); g.drawImage(i, 0, 0, N, N); return g.getImageData(0, 0, N, N).data; };
const seamless = (f) => { // funde os B pixels finais sobre os iniciais, nos dois eixos
  const a = new Float32Array(M * M); for (let y = 0; y < M; y++) for (let x = 0; x < M; x++) { const u = Math.min(1, x / B), v = Math.min(1, y / B), p = (X, Y) => f((Y * N + X) * 4), row = Y => u < 1 ? p(x, Y) * u + p(x + M, Y) * (1 - u) : p(x, Y); a[y * M + x] = v < 1 ? row(y) * v + row(y + M) * (1 - v) : row(y); } return a; };
const norm = (a, std, cap) => { let m = 0, s = 0; for (const v of a) m += v; m /= a.length; for (const v of a) s += (v - m) ** 2; s = Math.sqrt(s / a.length) || 1; const k = Math.min(cap, std / s); return a.map(v => Math.max(0, Math.min(255, 128 + (v - m) * k))); };
for (let i = 0; i < L.length; i++) {
  const n = await load(L[i] === 'chrome_smudged' ? 'plastic_textured' : L[i], 'normal'), r = await load(L[i], 'roughness'), c = await load(L[i], 'baseColor');
  const x = norm(seamless(q => n[q]), 30, 7), y = norm(seamless(q => n[q + 1]), 30, 7), z = norm(seamless(q => r[q]), 36, 7), t = norm(seamless(q => c[q] * .3 + c[q + 1] * .55 + c[q + 2] * .15), 24, 4);
  for (const [px, fn] of [[0, q => [x[q], y[q], z[q]]], [S, q => [t[q], t[q], t[q]]]]) { const d = tmp.createImageData(M, M); for (let q = 0; q < M * M; q++) { const v = fn(q); d.data[q * 4] = v[0]; d.data[q * 4 + 1] = v[1]; d.data[q * 4 + 2] = v[2]; d.data[q * 4 + 3] = 255; } tmp.putImageData(d, 0, 0); out.imageSmoothingQuality = 'high'; out.drawImage(tmp.canvas, px, i * S, S, S); }
}
const b = new Uint8Array(await (await out.canvas.convertToBlob({ type: 'image/webp', quality: .93 })).arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return 'base64,' + btoa(s);
