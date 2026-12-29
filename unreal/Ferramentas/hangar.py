"""Hangar de 130 x 120 m ao lado da pista do Galeão, porta virada para ela. Local: x ao longo da pista, y para dentro, z cima.
UV0 = metros na face; UV1 = (tipo, tom). Tipos: 0 piso, 1 chapa, 2 aço, 3 luminária, 4 porta, 5 pintado."""
import math, numpy as np, glb
L, P = 65., 60. # meia largura e meia profundidade
teto = lambda x: 26 + 8 * (1 - (x / L) ** 2)
def salva(f, c, u, n, z0):
    V, T, A, B, N = [], [], [], [], []
    def quad(p, tipo, tom=.5, uv=None):
        p = np.array(p, float); e = p[1] - p[0]; k = np.cross(e, p[3] - p[0]); k /= np.linalg.norm(k); e /= np.linalg.norm(e); w = np.cross(k, e); i = len(V); V.extend(p); N.extend([k] * 4); A.extend(uv if uv is not None else [((q - p[0]) @ e, (q - p[0]) @ w) for q in p]); B.extend([(tipo, tom)] * 4); T.extend([i, i + 1, i + 2, i, i + 2, i + 3])
    def viga(a, b, l, h, tipo=2, tom=.5):
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); s = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); s /= np.linalg.norm(s); t = np.cross(s, d); s, t = s * l / 2, t * h / 2; q = [-s - t, s - t, s + t, -s + t]
        for i in range(4): j = (i + 1) % 4; quad((a + q[j], b + q[j], b + q[i], a + q[i]), tipo, tom)
        quad([a + k for k in q[::-1]], tipo, tom); quad([b + k for k in q], tipo, tom)
    caixa = lambda x, y, z, l, p, h, tom, tipo=5: viga((x, y, z), (x, y, z + h), l, p, tipo, tom) if h else None
    pe = lambda *q: [(x, z) for x, y, z in q]
    quad([(-L, -P, 0), (L, -P, 0), (L, P, 0), (-L, P, 0)], 0, uv=[(-L, -P), (L, -P), (L, P), (-L, P)])
    for s in (-1, 1): quad([(s * L, -P * s, 0), (s * L, P * s, 0), (s * L, P * s, 26), (s * L, -P * s, 26)][::-1], 1, uv=[(2 * P, 26), (0, 26), (0, 0), (2 * P, 0)][::1])
    X = np.linspace(-L, L, 27)
    for a, b in zip(X, X[1:]):
        quad([(a, -P, teto(a)), (b, -P, teto(b)), (b, P, teto(b)), (a, P, teto(a))][::-1], 1, .2, uv=[(a, 200 + P * 2), (b, 200 + P * 2), (b, 200), (a, 200)])
        q = [(a, P, 0), (b, P, 0), (b, P, teto(b)), (a, P, teto(a))]; quad(q, 1, uv=pe(*q)); q = [(a, -P, 24.5), (b, -P, 24.5), (b, -P, teto(b)), (a, -P, teto(a))]; quad(q, 1, .8, uv=pe(*q))
    Y = np.arange(-P + .6, P, 11.88)
    for y in Y: # tesouras do telhado e pilares
        c0 = [(x, y, teto(x) - .5) for x in X]; c1 = [(x, y, teto(x) - 3.2) for x in X]
        for i in range(len(X) - 1): viga(c0[i], c0[i + 1], .3, .3); viga(c1[i], c1[i + 1], .3, .3); viga(c0[i], c1[i + 1], .16, .16) if i % 2 else viga(c1[i], c0[i + 1], .16, .16)
        for s in (-1, 1): caixa(s * (L - .5), y, 0, .7, .5, 26, .5, 2)
    for x in X[1:-1:2]: viga((x, -P, teto(x) - .35), (x, P, teto(x) - .35), .18, .3)
    for y in Y[:-1] + 5.94:
        for x in np.linspace(-54, 54, 8): caixa(x, y, teto(x) - 4.1, 7, 1.1, .25, 1, 3)
    for s in (-1, 1): # folhas da porta, recolhidas dos dois lados
        for k in range(3): caixa(s * (L - 7 - k * .8), -P + 1 + k * 1.1, 0, 14, .7, 24.6, .3 + .2 * k, 4)
    r = np.random.default_rng(4)
    for s in (-1, 1): # bancadas, armários e caixas junto às paredes
        y = -P + 14
        while y < P - 8:
            k = r.integers(0, 4); x = s * (L - 2.2)
            if k == 0: [caixa(x, y + i * 1.3, .12, .7, 1.2, 1.5, .02) for i in range(3)]
            elif k == 1: caixa(x, y + 2, .85, 1.1, 5, .1, .55); [caixa(x, y + j, 0, .9, .12, .85, .5, 2) for j in (-.3, 4.3)]; caixa(x, y + 1, .95, .5, .9, .45, .02); caixa(x, y + 3, .95, .4, .6, .3, .62)
            elif k == 2: [caixa(x, y + 1.5 * i, 0, 1.3, 1.3, h, .1) for i, h in enumerate((1.3, 2.6, 1.3))]
            else: [caixa(x + a, y + b, 0, .1, .1, 4.5, .62) for a in (-.6, .6) for b in (0, 5)]; [caixa(x, y + 2.5, .4 + 1.4 * h, 1.3, 5, .1, .62) for h in range(3)]; [caixa(x, y + r.uniform(.6, 4.4), .5 + 1.4 * h, .8, .8, .7, r.choice((.02, .1, .55))) for h in range(3) for _ in range(2)]
            y += r.uniform(9, 15)
    for x in (-34, 38): # escada amarela de manutenção
        for i in range(12): caixa(x, P - 6 - i * .42, i * .33, 1.5, .42, .1, .13)
        caixa(x, P - 11.9, 3.9, 1.8, 2.2, .12, .13); [caixa(x + a, P - 11.9 + b, 0, .12, .12, 5, .13) for a in (-.85, .85) for b in (-1, 1)]; [viga((x + a, P - 6, 1.1), (x + a, P - 10.8, 5), .07, .07, 5, .13) for a in (-.8, .8)]
    u, n = np.array([*u, 0]), np.array([*n, 0]); M = np.array([u, n, (0, 0, 1)]); W = np.array(V) @ M + np.array([*c, z0])
    N = np.array(N) @ M; T = np.array(T); assert np.isfinite(N).all() and len(T) // 3 < 40000; t = T.reshape(-1, 3)
    if np.linalg.det(M) < 0: t = t[:, ::-1] # base espelhada: sem isto as faces virariam do avesso
    glb.salvar(f, W, t, A, B, N, 'Hangar'); return len(t)
