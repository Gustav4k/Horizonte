# borda.py: Dados/gerado/T_Borda.png, um quadro por aeronave (ordem alfabética, 6 x 6) com a distância de cada ponto do casco ao bordo de ataque
# metade esquerda: vista de cima (|x| de 0 a 1,1 meia envergadura); metade direita: vista de lado (altura de bmin a bmax), para as derivas. De alto a baixo: do nariz -6% ao fim do avião
# 0,25 = no bordo; daí até 1 = para trás, 15% do comprimento; daí até 0 = ar à frente, 5% do comprimento
import json, glob, os, numpy as np
from scipy.spatial import cKDTree
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Dados'); W, H = 256, 512
def frente(a, z, lim): # em cada coluna de `a`, o ponto mais à frente do casco
    C = np.full(W, 1e9); a = a / lim * W - .5; i0, i1 = np.arange(len(a)), np.roll(np.arange(len(a)).reshape(-1, 3), 1, 1).ravel(); p, q = a[i0], a[i1]; zp, zq = z[i0], z[i1]
    s = p > q; p, q, zp, zq = np.where(s, q, p), np.where(s, p, q), np.where(s, zq, zp), np.where(s, zp, zq); c0 = np.ceil(p).astype(int); n = np.maximum(0, np.floor(q).astype(int) - c0 + 1); e = np.repeat(np.arange(len(p)), n); c = c0[e] + np.arange(len(e)) - np.repeat(np.cumsum(n) - n, n)
    ok = (c >= 0) & (c < W); e, c = e[ok], c[ok]; np.minimum.at(C, c, zp[e] + (zq[e] - zp[e]) * (c - p[e]) / np.maximum(q[e] - p[e], 1e-9)); return C
def mapa(C, lim, z0, z1, L):
    X, Z = (np.arange(W) + .5) * lim / W, z0 + (np.arange(H) + .5) * (z1 - z0) / H; P = []
    S = np.concatenate([[-1], np.flatnonzero(np.abs(np.diff(C)) > 9 * lim / W), [W - 1]]); C = C.copy(); C[[i for a, b in zip(S[1:], S[2:]) if b - a < 8 for i in range(a + 1, b + 1)]] = 1e9 # farol e quina da ponta
    for i in range(W - 1):
        if C[i] < 1e8 and C[i + 1] < 1e8 and abs(C[i + 1] - C[i]) <= 9 * lim / W: t = np.linspace(0, 1, 12)[:, None]; P.append(np.stack([X[i], C[i]]) * (1 - t) + np.stack([X[i + 1], C[i + 1]]) * t) # degrau (raiz da asa, ponta) não corta o ar
    g = np.stack(np.meshgrid(X, Z), -1).reshape(-1, 2); d = cKDTree(np.concatenate(P)).query(g)[0].reshape(H, W) if P else np.full((H, W), 1e9); ha = np.flatnonzero(C < 1e8); fora = Z[:, None] < (C[ha[np.abs(np.arange(W)[:, None] - ha).argmin(1)]] if len(ha) else np.full(W, -1e9))[None] # além da ponta da asa vale a coluna vizinha: sem isso a passagem de 0 a 1 risca o ar
    return np.where(fora, .25 - .25 * np.minimum(1, d / (.05 * L)), .25 + .75 * np.minimum(1, d / (.15 * L)))
if __name__ == '__main__':
    A = sorted(glob.glob(R + '/aeronaves/*.json')); assert len(A) <= 36; T = np.full((6 * H, 12 * W), 1.)
    for k, f in enumerate(A):
        j = json.load(open(f, encoding='utf8')); b = np.fromfile(f[:-4] + 'bin', np.float32); o = 0; V = []; fora = {m["n"] for m in j["moveis"] if m["t"] == "trem"} | set(j["giros"])
        for p in j['partes']:
            n = p['n']; v = b[o:o + n * 3].reshape(-1, 3); o += n * 9
            if p['mat'] in ('paint', 'paint2') and p['g'] not in fora: V.append(v)
        assert o == len(b)
        if not V: continue
        V = np.concatenate(V); z0, z1 = j['bmin'][2], j['bmax'][2]; L = z1 - z0; lx, y0, ly = j['bmax'][0] * 1.1, j['bmin'][1], j['bmax'][1] - j['bmin'][1]; z0 -= .06 * L
        m = np.concatenate([mapa(np.minimum(frente(V[:, 0], V[:, 2], lx), frente(-V[:, 0], V[:, 2], lx)), lx, z0, z1, L), mapa(frente(V[:, 1] - y0, V[:, 2], ly), ly, z0, z1, L)], 1); y, x = k // 6 * H, k % 6 * 2 * W; T[y:y + H, x:x + 2 * W] = m
    Image.fromarray((T * 255 + .5).astype(np.uint8)).save(R + '/gerado/T_Borda.png'); print('HZ borda', len(A), 'aeronaves')
