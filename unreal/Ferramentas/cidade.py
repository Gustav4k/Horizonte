"""Prédios e ruas do OpenStreetMap, casario distante e posições das árvores -> Dados/gerado. UV0 = metros na fachada; UV1 = (sorteio, altura)."""
import os, sys, json, math, re, numpy as np
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *; import glb
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dados'); O = os.path.join(D, 'gerado')
def carrega():
    global H, PASSO, MT, g0, AE
    H = np.load(f'{O}/H.npy', mmap_mode='r'); PASSO = np.load(f'{O}/passo.npy'); MT = np.load(f'{O}/mata.npy', mmap_mode='r'); g0 = json.load(open(f'{O}/grade.json')); AE = np.load(f'{O}/aero.npy', mmap_mode='r')
def grade(x, y):
    la = np.radians(LAT0 + np.asarray(y) / KY); n = 2 ** Z
    return ((LON0 + np.asarray(x) / KX + 180) / 360 * n - g0['X0']) * 256, ((1 - np.arcsinh(np.tan(la)) / np.pi) / 2 * n - g0['Y0']) * 256
def solo(x, y): # mesma malha que vai para o jogo: o passo muda de pedaço para pedaço
    px, py = grade(x, y); px = np.clip(px * 2, 0, H.shape[1] - 1.01); py = np.clip(py * 2, 0, H.shape[0] - 1.01); n = len(PASSO); s = np.maximum(PASSO[(py // (H.shape[0] // n)).astype(int), (px // (H.shape[1] // n)).astype(int)], 1); i = (py // s).astype(int) * s; j = (px // s).astype(int) * s; a = (px - j) / s; b = (py - i) / s; h = lambda i, j: H[np.minimum(i, H.shape[0] - 1), np.minimum(j, H.shape[1] - 1)]
    return (h(i, j) * (1 - a) + h(i, j + s) * a) * (1 - b) + (h(i + s, j) * (1 - a) + h(i + s, j + s) * a) * b
def orelhas(P):
    """Triangula um polígono simples anti-horário."""
    I = list(range(len(P))); T = []
    cr = lambda a, b, c: (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c][0] - P[a][0])
    while len(I) > 3:
        for k in range(len(I)):
            a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]
            if cr(a, b, c) <= 0: continue
            if any(cr(a, b, q) >= 0 and cr(b, c, q) >= 0 and cr(c, a, q) >= 0 for q in I if q not in (a, b, c)): continue
            T.append((a, b, c)); I.pop(k); break
        else: I.pop(0) # contorno ruim no mapa: segue sem travar
    T.append(tuple(I)); return T
def monumentos():
    """Monumentos do Rio: id, x, y, ângulo de +X (anti-horário a partir do leste) e caixa local, lida do .glb."""
    M = []
    for r in json.load(open(os.path.join(D, '..', 'Ferramentas', 'monumentos', 'lugares.json'), encoding='utf8')):
        if r['id'] == 'cristo' or not (BOX[0] < r['lat'] < BOX[2] and BOX[1] < r['lon'] < BOX[3]): continue
        with open(f"{O}/monumentos/{r['id']}.glb", 'rb') as f: f.seek(12); n = int.from_bytes(f.read(4), 'little'); f.read(4); j = json.loads(f.read(n))
        P = [j['accessors'][p['attributes']['POSITION']] for m in j['meshes'] for p in m['primitives']]; M.append((r['id'], *xy(r['lat'], r['lon']), math.radians(90 - r['frente']), min(p['min'][0] for p in P), max(p['max'][0] for p in P), min(-p['max'][2] for p in P), max(-p['min'][2] for p in P)))
    return M
def ocupado(M, x, y): # o prédio do mapa sai de onde entra um monumento ou um aeroporto
    if 'AE' in globals():
        i, j = grade(x, y)
        if 0 <= j < AE.shape[0] and 0 <= i < AE.shape[1] and AE[int(j), int(i)]: return True
    for id, mx, my, a, x0, x1, y0, y1 in M:
        if id in ('bondinho', 'pontern'): continue
        u, v = x - mx, y - my; p, q = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        if x0 - 4 < p < x1 + 4 and y0 - 4 < q < y1 + 4: return True
    return False
def num(s):
    m = re.search(r'\d+(\.\d+)?', str(s or '').replace(',', '.')); return float(m[0]) if m else 0
class Malha:
    def __init__(s): s.v = []; s.t = []; s.a = []; s.b = []; s.n = []; s.k = 0
    def add(s, v, t, a, b, n): s.v += v; s.t += [i + s.k for i in t]; s.a += a; s.b += b; s.n += n; s.k += len(v)
    def bloco(s, P, z0, z1, chao, sd, h):
        p = 0; n = len(P); T = orelhas(P) if n > 4 else [(0, 1, 2), (0, 2, 3)][:n - 2]
        for i in range(n):
            (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]; L = math.hypot(x1 - x0, y1 - y0) or 1; nn = ((y1 - y0) / L, -(x1 - x0) / L, 0)
            s.add([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], [0, 1, 2, 0, 2, 3], [(p, z0 - chao), (p + L, z0 - chao), (p + L, z1 - chao), (p, z1 - chao)], [(sd, h)] * 4, [nn] * 4); p += L
        s.add([(x, y, z1) for x, y in P], [i for t in T for i in t], [(x, y) for x, y in P], [(sd, h)] * n, [(0, 0, 1)] * n)
    def salvar(s, nome): glb.salvar(f'{O}/{nome}.glb', s.v, s.t, s.a, s.b, s.n, nome); return len(s.t) // 3
def predios(q):
    carrega(); M = Malha(); MO = monumentos(); r = np.random.default_rng(int(q)); c = 0
    for e in json.load(open(f'{D}/osm/predios{q}.json', encoding='utf8'))['elements']:
        P = [xy(p['lat'], p['lon']) for p in e['geometry'][:-1]]; lat, lon = e['geometry'][0]['lat'], e['geometry'][0]['lon']
        m0, m1 = (CITY[0] + CITY[2]) / 2, (CITY[1] + CITY[3]) / 2
        if len(P) < 3 or (lat >= m0) != (q[0] == '1') or (lon >= m1) != (q[1] == '1'): continue
        A = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) / 2
        if abs(A) < 12 or ocupado(MO, *np.mean(P, 0)): continue
        if A < 0: P = P[::-1]; A = -A
        t = e.get('tags', {}); h = num(t.get('height')) or num(t.get('building:levels')) * 3.1 or (r.uniform(3.2, 9) if A < 220 else r.uniform(9, 26)); h = min(max(h, 3), 180)
        X, Y = np.array(P).T; g = solo(X, Y); lo = float(g.min()); md = min(float(g.max()) + .15, lo + 5) # térreo acima do chão; na ladeira forte o lado de cima encosta no barranco, em vez de o prédio subir num muro
        if md < .35: continue
        sd = float(r.random()); M.bloco(P, lo - 4, md + h, md, sd, h); c += 1
        if h > 16 and A > 90: # casa de máquinas e caixa d'água
            i = max(range(len(P)), key=lambda i: math.dist(P[i], P[i - 1])); u = np.subtract(P[i], P[i - 1]); u = u / np.hypot(*u); w = np.array([-u[1], u[0]]); k = np.mean(P, 0); a, b = 2 + A ** .5 * .12, 1.6 + A ** .5 * .07
            M.bloco([tuple(k + u * i * a + w * j * b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], md + h, md + h + r.uniform(2.5, 4.5), md, sd, -1)
    return f'predios{q}: {c}, {M.salvar("Predios_" + q)} tri'
LARG = {'motorway': 17, 'trunk': 17, 'primary': 14, 'secondary': 11, 'tertiary': 9}
def ruas(_):
    carrega(); M = Malha()
    for e in json.load(open(f'{D}/osm/ruas.json', encoding='utf8'))['elements']:
        t = e['tags']
        if t.get('tunnel') in ('yes', 'building_passage') : continue
        w = LARG.get(t['highway'].replace('_link', ''), 7) / 2; P = np.array([xy(p['lat'], p['lon']) for p in e['geometry']]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        if d[-1] < 4: continue
        s = np.unique(np.r_[d, np.arange(0, d[-1], 9)]); x = np.interp(s, d, P[:, 0]); y = np.interp(s, d, P[:, 1]); tx, ty = np.gradient(x), np.gradient(y); L = np.hypot(tx, ty) + 1e-6; nx, ny = -ty / L * w, tx / L * w
        ponte = 5.5 if t.get('bridge') == 'yes' else 0; c = solo(x, y); zl = np.maximum(np.maximum(solo(x + nx, y + ny), c), 1) + .2 + ponte; zr = np.maximum(np.maximum(solo(x - nx, y - ny), c), 1) + .2 + ponte; n = len(s)
        v = [q for i in range(n) for q in ((x[i] + nx[i], y[i] + ny[i], zl[i]), (x[i] - nx[i], y[i] - ny[i], zr[i]))]; T = [q for i in range(n - 1) for q in (2 * i, 2 * i + 1, 2 * i + 3, 2 * i, 2 * i + 3, 2 * i + 2)]
        M.add(v, T, [q for i in range(n) for q in ((w, s[i]), (-w, s[i]))], [(w, 0)] * (2 * n), [(0, 0, 1)] * (2 * n))
    return f'ruas: {M.salvar("Ruas")} tri'
def casario(k):
    """Fora da área com prédios mapeados: volumes sorteados onde o satélite mostra cidade."""
    import cv2
    carrega(); r = np.random.default_rng(50 + k); x0, y0 = xy(BOX[0], BOX[1]); x1, y1 = xy(BOX[2], BOX[3]); ym = np.linspace(y0, y1, 5); p = 42
    X, Y = np.meshgrid(np.arange(x0 + 200, x1 - 200, p), np.arange(ym[k], ym[k + 1], p)); X = (X + r.uniform(-9, 9, X.shape)).ravel(); Y = (Y + r.uniform(-9, 9, Y.shape)).ravel()
    m = cv2.resize(cv2.imread(f'{O}/T_Mascara.png'), (g0['w'], g0['h'])); s = cv2.resize(cv2.imread(f'{O}/T_Satelite.png'), (g0['w'], g0['h'])).astype(int); px, py = [np.clip(a.astype(int), 0, l - 1) for a, l in zip(grade(X, Y), (g0['w'], g0['h']))]
    q = m[py, px]; c = s[py, px]; la, lo = LAT0 + Y / KY, LON0 + X / KX; dentro = (la > CITY[0]) & (la < CITY[2]) & (lo > CITY[1]) & (lo < CITY[3]); ok = ~dentro & (q[:, 1] > 150) & (q[:, 2] < 60) & (q[:, 0] < 60) & (c[:, 2] >= c[:, 1] - 2) & (r.random(len(X)) < .85)
    a, b = np.array(xy(*GALEAO[0])), np.array(xy(*GALEAO[1])); L = math.dist(a, b); u = (b - a) / L; ao = (X - a[0]) * u[0] + (Y - a[1]) * u[1]; tr = (Y - a[1]) * u[0] - (X - a[0]) * u[1]; ok &= ~((ao > -300) & (ao < L + 300) & (tr > -300) & (tr < 680) | (ao > -1800) & (ao < L + 1800) & (abs(tr) < 160)) # aeroporto e o caminho de quem pousa
    X, Y = X[ok], Y[ok]; G = solo(X, Y); M = Malha(); MO = monumentos()
    for x, y, g in zip(X, Y, G):
        if ocupado(MO, x, y): continue
        a = .35 + .5 * math.sin(x / 900) * math.cos(y / 1100) + r.normal(0, .06); u = np.array([math.cos(a), math.sin(a)]); w = np.array([-u[1], u[0]]); alto = r.random() < .1; l, b = (r.uniform(7, 11), r.uniform(6, 9)) if alto else (r.uniform(8, 17), r.uniform(6, 13)); h = r.uniform(18, 48) if alto else r.uniform(3.5, 10)
        M.bloco([(x + u[0] * i * l + w[0] * j * b, y + u[1] * i * l + w[1] * j * b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], g - 5, g + h, g, float(r.random()), h)
    return f'casario {k}: {len(X)}, {M.salvar(f"Casario_{k}")} tri'
def livre(x0, y0, x1, y1, p=1.5): # 255 onde há rua, prédio ou água, a 1,5 m por ponto
    import cv2
    q = np.zeros((int((y1 - y0) / p), int((x1 - x0) / p)), np.uint8); L = lambda g: np.stack([(np.array([xy(a['lat'], a['lon']) for a in g]) - (x0, y0)) / p], 0).astype(np.int32).reshape(-1, 1, 2)
    for e in json.load(open(f'{D}/osm/ruas.json', encoding='utf8'))['elements']:
        if e['tags'].get('tunnel') not in ('yes', 'building_passage') and len(e['geometry']) > 1: cv2.polylines(q, [L(e['geometry'])], False, 255, max(1, int((LARG.get(e['tags']['highway'].replace('_link', ''), 7) + 3) / p)))
    for n in ('00', '01', '10', '11'):
        for e in json.load(open(f'{D}/osm/predios{n}.json', encoding='utf8'))['elements']:
            g = e.get('geometry') or next((m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')), None)
            if g and len(g) > 2: cv2.fillPoly(q, [L(g)], 255); cv2.polylines(q, [L(g)], True, 255, 2)
    return q
ZS, NIT = (-23.0, -43.262, -22.925, -43.145), (-22.985, -43.145, -22.9, -43.04) # Zona Sul e Niterói
def mata(_):
    """x, y, z, escala, giro, tipo (float32). Tipos: 0 a 2 árvores, 5 coqueiro, 6 arbusto, 7 capim (3 e 4 são barcos), 8 e 9 dossel, 10 emergente, 11 embaúba, 12 palmito, 13 samambaiaçu."""
    import cv2
    carrega(); r = np.random.default_rng(3); m, s = [cv2.resize(cv2.imread(f'{O}/{n}.png'), (g0['w'], g0['h'])).astype(int) for n in ('T_Mascara', 'T_Satelite')]; n = []
    with open(f'{O}/arvores.bin', 'wb') as f:
        for caixa, plantas in ((ZS, (('arvore', 11, 1.), ('coqueiro', 9, 1.), ('sub', 7.5, 1.), ('campo', 5, 1.))), (NIT, (('arvore', 15, 1.35), ('coqueiro', 12, 1.)))):
            x0, y0 = xy(*caixa[:2]); x1, y1 = xy(*caixa[2:]); q = livre(x0, y0, x1, y1)
            for t, p, esc in plantas:
                X, Y = np.meshgrid(np.arange(x0 + p, x1 - p, p), np.arange(y0 + p, y1 - p, p)); X = (X + r.uniform(-.45 * p, .45 * p, X.shape)).ravel(); Y = (Y + r.uniform(-.45 * p, .45 * p, Y.shape)).ravel(); k = q[((Y - y0) / 1.5).astype(int), ((X - x0) / 1.5).astype(int)] == 0; X, Y = X[k], Y[k]
                px, py = [a.astype(int) for a in grade(X, Y)]; M, S = m[py, px], s[py, px]; mt = MT[py, px]; terra = (M[:, 1] - 128) / 127 * 200; verde = (S[:, 1] > S[:, 2] + 5) & (S[:, 1] > S[:, 0] + 7) # terra: metros até o mar; acima de uns 630 m começa a neve
                k = {'arvore': mt > r.uniform(70, 170, len(X)), 'coqueiro': (M[:, 0] > 25) & (M[:, 0] < 150) & (terra > 45) & (r.random(len(X)) < .5) | verde & (mt < 60) & (terra > 20) & (terra < 190) & (r.random(len(X)) < .05), 'sub': (mt > 90) & (r.random(len(X)) < .75), 'campo': verde & (mt < 90) & (M[:, 0] < 20) & (terra > 15)}[t]
                X, Y = X[k], Y[k]; z = solo(X, Y); c = len(X); tipo = {'arvore': r.choice([0, 1, 2, 8, 9, 10, 11, 12], c, p=[.14, .13, .14, .22, .16, .02, .05, .14]), 'coqueiro': np.full(c, 5), 'sub': r.choice([6, 7, 13], c, p=[.5, .2, .3]), 'campo': np.where(r.random(c) < .06, 6, 7)}[t]
                a = np.stack([X, Y, z, esc * r.uniform(.75, 1.35, c), r.uniform(0, 360, c), tipo], 1).astype(np.float32); a = a[(z > 1.5) & (z < r.uniform(600, 660, c))]; a.tofile(f); n.append((t, len(a)))
    assert all(c > 300 for _, c in n), n; return f'plantas: {n}'
if __name__ == '__main__':
    assert len(orelhas([(0, 0), (4, 0), (4, 4), (2, 1), (0, 4)])) == 3
    assert ocupado([('t', 0, 0, math.pi / 2, -50, 50, -5, 5)], 0, 40) and not ocupado([('t', 0, 0, math.pi / 2, -50, 50, -5, 5)], 40, 0)
    if sys.argv[1:] == ['mata']: print(mata(0)); sys.exit()
    T = [(predios, q) for q in ('11', '10', '01', '00')] + [(ruas, 0), (mata, 0)] + [(casario, k) for k in range(4)]
    with ProcessPoolExecutor(5) as p:
        for f in [p.submit(f, a) for f, a in T]: print(f.result(), flush=True)
