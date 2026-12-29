"""Pista do Santos Dumont, no lugar real, sobre o relevo. UV0 = metros (través, ao longo); UV1 = (largura, comprimento)."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *; import glb, hangar, cidade as C
C.carrega(); O = C.O
def faixa(nome, a, b, larg):
    a, b = np.array(xy(*a)), np.array(xy(*b)); L = math.dist(a, b); u = (b - a) / L; n = np.array([-u[1], u[0]]); s = np.linspace(0, L, 90); P = a + np.outer(s, u); z = max(C.solo(*(P + n * k).T).max() for k in (-larg / 2, 0, larg / 2)) + .25
    v = [(*(p + n * k * larg / 2), z) for p in P for k in (1, -1)]; t = [i for k in range(len(s) - 1) for i in (2 * k, 2 * k + 1, 2 * k + 3, 2 * k, 2 * k + 3, 2 * k + 2)]; glb.salvar(f'{O}/{nome}.glb', v, t, [(k * larg / 2, q) for q in s for k in (1, -1)], [(larg, L)] * len(v), [(0, 0, 1)] * len(v), nome); return z, L, a, u
z, L, a, u = faixa('Pista', (-22.91639, -43.1625), (-22.90472, -43.16333), 42)
z2, L2, a2, u2 = faixa('PistaGaleao', *GALEAO, 47); n2 = np.array([-u2[1], u2[0]]); c2 = a2 + u2 * HANGAR[0] + n2 * HANGAR[1]; zh = float(C.solo(*c2)) + .3; print('hangar', hangar.salva(f'{O}/Hangar.glb', c2, u2, n2, zh), 'triângulos')
def pico(lat, lon, r=350):
    x, y = xy(lat, lon); X, Y = np.meshgrid(np.arange(x - r, x + r, 6), np.arange(y - r, y + r, 6)); Zs = C.solo(X, Y); i = np.unravel_index(Zs.argmax(), Zs.shape); return [float(X[i]), float(Y[i]), float(Zs[i])]
r = np.random.default_rng(5); barcos = []
for la, lo, n, e in ((-22.9468, -43.1735, 170, 230), (-22.9445, -43.1690, 45, 330), (-22.9395, -43.1690, 25, 500), (-22.975, -43.175, 12, 900)):
    x, y = xy(la, lo); q = 0
    while q < n:
        p = np.array([x, y]) + r.normal(0, e, 2)
        if all(C.solo(*(p + np.array(d))) < -.8 for d in ((0, 0), (40, 0), (-40, 0), (0, 40), (0, -40))): barcos.append([*map(float, p), float(r.uniform(0, 360)), float(r.uniform(.8, 1.7)), int(r.random() < .35)]); q += 1
mon = [] # id, x, y, z, ângulo
for id, x, y, g, x0, x1, y0, y1 in C.monumentos():
    if id == 'bondinho': x, y, h = pico(-22.9493, -43.1566)
    elif id == 'penha': x, y, h = pico(-22.8400, -43.2760, 260)
    else: h = 0 if id == 'pontern' else max(1.5, float(C.solo(x, y)))
    mon.append([id, float(x), float(y), h, math.degrees(g)])
json.dump({'monumentos': mon, 'cristo': pico(-22.95192, -43.21049), 'pao': pico(-22.9493, -43.1566), 'pista': {'z': z, 'L': L, 'ini': a.tolist(), 'dir': u.tolist()}, 'barcos': barcos, 'pistas': [{'nome': k, 'z': float(z_), 'L': L_, 'ini': a_.tolist(), 'dir': u_.tolist()} for k, z_, L_, a_, u_ in (('Galeão', z2, L2, a2, u2), ('Santos Dumont', z, L, a, u))], 'hangar': [*c2.tolist(), zh, *(-n2).tolist()]}, open(f'{O}/lugares.json', 'w')); print([(m[0], round(m[3])) for m in mon]); print('pista', round(L), 'z', round(float(z), 1), 'cristo', pico(-22.95192, -43.21049), 'pao', pico(-22.9493, -43.1566), len(barcos))
