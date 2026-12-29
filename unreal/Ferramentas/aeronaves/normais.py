"""Relevo pintado pelo jogo -> mapa de normais em escala real, por região do atlas."""
import sys, os, json, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Dados', 'aeronaves'); cv2.setNumThreads(2)
def uma(id):
    f = f'{R}/{id}_rel.png'
    if not os.path.exists(f): return
    d = cv2.imread(f); N = d.shape[0]; Q = N // 4; h = d[..., 2].astype(np.float32) / 127 * .0045; out = np.zeros_like(d); out[..., 0] = 255; out[..., 1:] = 128; c = json.load(open(f'{R}/{id}.json', encoding='utf8'))['caixa']
    def faz(y0, x0, w, W, H):
        a = h[y0:y0 + Q, x0:x0 + w]; nx = -cv2.Sobel(a, cv2.CV_32F, 1, 0, scale=1 / 8) / (W / w); ny = -cv2.Sobel(a, cv2.CV_32F, 0, 1, scale=1 / 8) / (H / Q); l = 1 / np.sqrt(nx * nx + ny * ny + 1); out[y0:y0 + Q, x0:x0 + w] = np.dstack([l, ny * l, nx * l]) * 127 + 128
    if 'side' in c: [faz(k * Q, 0, N, c['side'][2], c['side'][1]) for k in (0, 1)]
    if 'fin' in c: [faz(2 * Q, k * N // 2, N // 2, c['fin'][2], c['fin'][1]) for k in (0, 1)]
    if 'top' in c: faz(3 * Q, 0, N, max(c['top'][0], .1), c['top'][2])
    cv2.imwrite(f'{R}/{id}_nrm.png', out, [cv2.IMWRITE_PNG_COMPRESSION, 1])
ids = sorted(f[:-5] for f in os.listdir(R) if f.endswith('.json'))
with ThreadPoolExecutor(3) as p: list(p.map(uma, ids))
print('normais', len(ids))
