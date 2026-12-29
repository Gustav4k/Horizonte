"""Relevo, satélite e máscaras -> Dados/gerado: malhas do terreno, texturas e o relevo limpo usado pelos outros passos."""
import os, sys, glob, json, math, numpy as np, cv2
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); from geo import *; import glb
D = os.path.join(os.path.dirname(__file__), '..', 'Dados'); O = os.path.join(D, 'gerado'); os.makedirs(O, exist_ok=True)
def junta(p, e, xs, ys):
    with ThreadPoolExecutor(8) as t: L = list(t.map(lambda y: np.hstack([cv2.imread(f'{D}/{p}/{x}_{y}.{e}') for x in xs]), ys))
    return np.vstack(L)
def alt(i): i = i.astype(np.float32); return i[..., 2] * 256 + i[..., 1] + i[..., 0] / 256 - 32768
def ll(px, py, z, x0, y0): n = 2 ** z; return np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (y0 + py / 256) / n)))), (x0 + px / 256) / n * 360 - 180
xs, ys = tiles(); X0, Y0 = xs[0], ys[0]; H = alt(junta('relevo', 'png', xs, ys)); S = junta('sat', 'jpg', xs, ys); h, w = H.shape
def pix(lat, lon): x, y = tile(lat, lon); return (x - X0) * 256, (y - Y0) * 256
def linha(g): return np.array([pix(p['lat'], p['lon']) for p in g if p], np.float32)

# terra x mar: a linha de costa do mapa fecha a barreira e o mar é inundado a partir de um ponto no oceano
uso = [e for n in ('uso', 'costa') for e in json.load(open(f'{D}/osm/{n}.json', encoding='utf8'))['elements']]; h2, w2 = 2 * h, 2 * w; bar, mata, areia, lago = [np.zeros((h2, w2), np.uint8) for _ in range(4)]
def aneis(e):
    if e['type'] == 'way': return [linha(e.get('geometry', []))]
    r = []; ab = [[(p['lat'], p['lon']) for p in m['geometry'] if p] for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')]
    while ab: # emenda os trechos do contorno
        a = ab.pop(0); achou = True
        while achou and a[0] != a[-1]:
            achou = False
            for i, b in enumerate(ab):
                if b[0] == a[-1]: a += b[1:]
                elif b[-1] == a[-1]: a += b[::-1][1:]
                else: continue
                ab.pop(i); achou = True; break
        r.append(np.array([pix(*p) for p in a], np.float32))
    return r
for e in uso:
    t = e.get('tags', {}); nat = t.get('natural')
    for g in aneis(e):
        if len(g) < 2: continue
        q = (g * 32).astype(np.int32).reshape(-1, 1, 2)
        if nat == 'coastline': cv2.polylines(bar, [q], False, 255, 1, cv2.LINE_8, 4)
        elif len(g) > 2: cv2.fillPoly({'beach': areia, 'sand': areia, 'water': lago}.get(nat, mata if nat in ('wood', 'scrub') or t.get('landuse') == 'forest' else np.zeros((1, 1), np.uint8)), [q], 255, cv2.LINE_8, 4)
f = np.where(bar > 0, 1, 0).astype(np.uint8); mask = np.zeros((h2 + 2, w2 + 2), np.uint8); mask[1:-1, 1:-1] = f; sx, sy = [int(v * 2) for v in pix(-23.06, -43.15)]; cv2.floodFill(f, mask, (sx, sy), 2); mar2 = f == 2
print('mar %.0f%%' % (mar2.mean() * 100)); assert .25 < mar2.mean() < .75, 'a costa vazou'
MP = 40075016 * math.cos(math.radians(LAT0)) / 2 ** Z / 256; sd = cv2.GaussianBlur((cv2.distanceTransform((~mar2).astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform(mar2.astype(np.uint8), cv2.DIST_L2, 5)) * MP / 2, (0, 0), 1.6) # metros até a linha d'água, terra positiva: suave, sem os degraus da imagem
mar, lago1, mata1 = mar2[::2, ::2], lago[::2, ::2] > 0, mata[::2, ::2] > 0; agua = mar | lago1; dT = sd[::2, ::2] / MP
# as lagoas Rodrigo de Freitas e de Piratininga faltam no mapa baixado: mancha grande, baixa e de um azul-escuro só na foto também é lago; encosta na sombra varia mais
b, g, r = [cv2.GaussianBlur(S[..., i], (0, 0), 1.5).astype(int) for i in range(3)]; ro, nr = nd.label(cv2.morphologyEx(((b > r + 12) & (b >= g - 2) & (b < 75) & ~mar & (dT * MP > 60)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))))
for i, q in enumerate(nd.find_objects(ro), 1):
    if (v := ro[q] == i).sum() * MP * MP > 5e5 and np.median(H[q][v]) < 20 and S[q][nd.binary_erosion(v, iterations=3)].std(0).max() < 3: print('lago na foto', q, int(v.sum() * MP * MP / 1e4), 'ha'); lago1[q] |= nd.binary_fill_holes(cv2.dilate(v.astype(np.uint8), np.ones((3, 3))))
agua = mar | lago1

# o radar mediu o topo dos prédios: na baixada fica só o chão
H = np.where(mar, 0, np.maximum(H, 1)); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)); chao = cv2.GaussianBlur(cv2.morphologyEx(H.astype(np.float32), cv2.MORPH_OPEN, k), (0, 0), 7)
a = np.clip((38 - chao) / 22, 0, 1) * np.clip((45 - (H - chao)) / 20, 0, 1); H = H * (1 - a) + np.minimum(H, chao) * a
# bairro espremido entre morro e mar: ali o radar só viu telhado; a rua sobe no máximo 9% a partir do ponto baixo mais perto
ruaP = np.zeros((h, w), np.uint8)
for e in json.load(open(f'{D}/osm/ruas.json', encoding='utf8'))['elements']:
    if e['tags'].get('tunnel') not in ('yes', 'building_passage'): cv2.polylines(ruaP, [(linha(e['geometry']) * 16).astype(np.int32).reshape(-1, 1, 2)], False, 255, 3, cv2.LINE_8, 4)
casaP = np.zeros((h, w), np.uint8)
for n in ('00', '01', '10', '11'):
    for e in json.load(open(f'{D}/osm/predios{n}.json', encoding='utf8'))['elements']:
        g = e.get('geometry') or next((m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')), None)
        if g and len(g) > 3: cv2.fillPoly(casaP, [(linha(g) * 16).astype(np.int32).reshape(-1, 1, 2)], 255, cv2.LINE_8, 4)
casaP = cv2.dilate(casaP, np.ones((3, 3))); urbP = cv2.morphologyEx(np.where(mata1, 0, np.maximum(ruaP, areia[::2, ::2])).astype(np.uint8) | casaP, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))); urbP[mata1 & (casaP == 0) | mar] = 0
env = np.where(mar, 2.5, H).astype(np.float32)
for k in (32, 16, 8, 4, 2, 1) * 2:
    b = np.pad(env, k, mode='edge')
    for i in (-k, 0, k):
        for j in (-k, 0, k):
            if i or j: env = np.minimum(env, b[k + i:k + i + h, k + j:k + j + w] + .09 * MP * math.hypot(i, j))
a = np.clip((20 - env) / 7, 0, 1) * np.clip((45 - (H - env)) / 12, 0, 1) * cv2.GaussianBlur(urbP.astype(np.float32) / 255, (0, 0), 1.5); print('chão urbano: %.1f km2 baixaram mais de 5 m' % (((H - env) * a > 5).sum() * MP ** 2 / 1e6)); H = H * (1 - a) + np.minimum(H, env) * a
rug = cv2.GaussianBlur(H, (0, 0), 2.); H = H + np.clip((rug - 60) / 80, 0, 1) * (H - rug) * .8 # devolve a aresta das pedras
H = np.where(lago1, np.minimum(H, nd.minimum_filter(H, 5)), H).astype(np.float32); H = np.where(mar, H, cv2.GaussianBlur(H, (0, 0), .8))
yy, xx = np.mgrid[0:h, 0:w]
for la, lo, pico, r in ((-22.9493, -43.1566, 396, 26), (-22.9519, -43.2105, 704, 30)): # o radar perde os picos finos: altitude oficial
    x, y = pix(la, lo); d = np.hypot(xx - x, yy - y); m = H[int(y) - 12:int(y) + 13, int(x) - 12:int(x) + 13].max(); g = np.clip((H - m * .25) / (m * .75), 0, 1); H = H + (pico - m) * g * np.clip(1.6 - d / r, 0, 1)

# relevo no dobro da resolução: ruas e prédios ganham chão plano, e a praia desce contínua para dentro d'água
H = cv2.warpAffine(H.astype(np.float32), np.float32([[.5, 0, 0], [0, .5, 0]]), (w2, h2), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE); H = np.where(mar2, 0, cv2.GaussianBlur(H, (0, 0), 1.2))
LARG = {'motorway': 17, 'trunk': 17, 'primary': 14, 'secondary': 11, 'tertiary': 9}; plano = np.zeros((h2, w2), np.uint8); nivel = H.copy(); alt2 = lambda q: H[np.clip(q[:, 1].astype(int), 0, h2 - 1), np.clip(q[:, 0].astype(int), 0, w2 - 1)]; ponto = lambda p: tuple(int(v * 16) for v in p)
for e in json.load(open(f'{D}/osm/ruas.json', encoding='utf8'))['elements']:
    t = e['tags']; g = linha(e['geometry']) * 2
    if len(g) < 2 or t.get('tunnel') in ('yes', 'building_passage') or t.get('bridge') == 'yes': continue
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(g, axis=0).T))]; k = np.linspace(0, d[-1], max(2, int(d[-1] / 2.5))); g = np.stack([np.interp(k, d, g[:, i]) for i in (0, 1)], 1); z = nd.uniform_filter1d(alt2(g), 9, mode='nearest'); l = max(2, round((LARG.get(t['highway'].replace('_link', ''), 7) + 4) / (MP / 2)))
    for i in range(len(g) - 1): a, b, zz = ponto(g[i]), ponto(g[i + 1]), float(z[i] + z[i + 1]) / 2; cv2.line(nivel, a, b, zz, l, cv2.LINE_8, 4); cv2.line(plano, a, b, 1, l, cv2.LINE_8, 4)
nivel = H + np.clip(nivel - H, -4, 4) # rua na encosta não corta o morro
casas = []
for n in ('00', '01', '10', '11'):
    for e in json.load(open(f'{D}/osm/predios{n}.json', encoding='utf8'))['elements']:
        g = e.get('geometry') or next((m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')), None)
        if g and len(g) > 3: q = linha(g) * 2; z = alt2(np.vstack([q, q.mean(0)])); casas.append(((q * 16).astype(np.int32).reshape(-1, 1, 2), float(z.mean()), float(np.ptp(z)), q.mean(0)))
predio = np.zeros((h2, w2), np.uint8); cv2.polylines(plano, [c[0] for c in casas], True, 2, 4, cv2.LINE_8, 4)
for q, z, dz, _ in casas: # na encosta íngreme a casa fica sobre a fundação, sem cortar o morro
    cv2.fillPoly(predio, [q], 255, cv2.LINE_8, 4)
    if dz < 7: cv2.polylines(nivel, [q], True, z, 4, cv2.LINE_8, 4)
for q, z, dz, _ in casas:
    if dz < 7: cv2.fillPoly(nivel, [q], z, cv2.LINE_8, 4)
rr = np.random.default_rng(11)
def ruido(esc, k=0): # ruído suave com manchas de `esc` pontos
    q = cv2.resize(rr.standard_normal((int(h2 / esc) + 3, int(w2 / esc) + 3)).astype(np.float32), (w2, h2), interpolation=cv2.INTER_CUBIC); return q
gy, gx = np.gradient(cv2.GaussianBlur(H, (0, 0), 3), MP / 2); inc = np.hypot(gx, gy); livreN = 1 - cv2.GaussianBlur(cv2.dilate(np.maximum((plano > 0).astype(np.uint8), (predio > 0).astype(np.uint8)), np.ones((5, 5))).astype(np.float32), (0, 0), 2)
grota = lambda e: 1 - np.minimum(np.abs(ruido(e) + .5 * ruido(e / 2)) * 1.3, 1) # vale estreito onde o ruído cruza o zero
nivel = nivel + (livreN * (np.clip(inc * 7, .4, 3.2) * (.35 * ruido(6) + .22 * ruido(3) - .9 * grota(13) - .5 * grota(7)))).astype(np.float32) # encosta de verdade tem grota, lombada e degrau
H = np.where(mar2, 0, cv2.GaussianBlur(nivel, (0, 0), .8)); urb = cv2.GaussianBlur(cv2.dilate(np.maximum((plano > 0).astype(np.uint8) * 255, predio), np.ones((3, 3))), (0, 0), 1.2)
areia = np.where((predio > 0) | (urb > 200), 0, areia).astype(np.uint8); pr = cv2.GaussianBlur(cv2.dilate(areia, np.ones((9, 9))).astype(np.float32) / 255, (0, 0), 6); decl = .9 - .84 * np.clip(pr * 1.6, 0, 1) # praia desce manso; cais e pedra mergulham
# Galeão: pista, pátio e hangar num plano só, a 4 m
gx, gy = np.meshgrid(np.arange(w2, dtype=np.float32), np.arange(h2, dtype=np.float32)); pa, pb = [np.array(pix(*q)) * 2 for q in GALEAO]; gu = (pb - pa) / math.dist(pa, pb); ao, tr = [((gx - pa[0]) * i + (gy - pa[1]) * j) * MP / 2 for i, j in (gu, (gu[1], -gu[0]))]; gL = math.dist(pa, pb) * MP / 2
g = np.maximum(np.maximum(-ao, ao - gL), np.maximum(-150 - tr, tr - 620)); g = np.clip(1 - (g - 60) / 220, 0, 1); g = g * g * (3 - 2 * g); H = H * (1 - g) + 4 * g; aero = g > .5; piso = (np.maximum(np.maximum(-ao, ao - gL), abs(tr) - 32) < 0) | (np.maximum(abs(ao - HANGAR[0]) - 110, abs(tr - HANGAR[1] + 40) - 130) < 0)
# os dois aeroportos inteiros planos (pátios, táxis e terminais de Ferramentas/aero.py), 20 cm abaixo do asfalto; os prédios do mapa saem dali
PZ = [float(q['z']) for q in json.load(open(f'{O}/lugares.json'))['pistas']]; mapaero = np.zeros((h2, w2), np.uint8)
for s, z0 in zip(('GIG', 'SDU'), PZ):
    m = np.zeros((h2, w2), np.uint8)
    for e in json.load(open(f'{D}/aero/{s}.json', encoding='utf8'))['elements']:
        k = e.get('tags', {}).get('aeroway'); g = e.get('geometry')
        if not g or k not in ('apron', 'taxiway', 'taxilane', 'terminal', 'hangar'): continue
        q = (linha(g) * 32).astype(np.int32).reshape(-1, 1, 2); cv2.polylines(m, [q], k not in ('taxiway', 'taxilane'), 255, max(3, round(60 / MP * 2)), cv2.LINE_8, 4); k in ('apron', 'terminal', 'hangar') and cv2.fillPoly(m, [q], 255, cv2.LINE_8, 4)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((61, 61))); f = np.clip(1 - cv2.distanceTransform(255 - m, cv2.DIST_L2, 5) * MP / 2 / 140, 0, 1); f = f * f * (3 - 2 * f); H = H * (1 - f) + (z0 - .2) * f; piso |= m > 0; mapaero |= m
np.save(f'{O}/aero.npy', mapaero[::2, ::2])
fora = cv2.distanceTransform(1 - ((areia > 0) & (sd < 160)).astype(np.uint8), cv2.DIST_L2, 5) * MP / 2 # a faixa de areia não vira barranco: o morro só começa depois dela
H = np.where(sd > 0, np.minimum(np.maximum(H, np.minimum(sd * decl, 2.6)), .25 + sd * np.maximum(decl * 1.6, .1 + .9 * (1 - np.clip(pr * 2, 0, 1))) + np.minimum(np.maximum(sd - 25, 0), fora) * 1.5), np.maximum(sd * decl, -28)).astype(np.float32)
print('picos', [round(float(H[int(2 * y) - 12:int(2 * y) + 13, int(2 * x) - 12:int(2 * x) + 13].max())) for x, y in (pix(-22.9493, -43.1566), pix(-22.9519, -43.2105))]); pra = cv2.GaussianBlur(((areia > 0) & (sd < 160)).astype(np.float32), (0, 0), 1.2); perfil = np.interp(sd, [0, 7, 17, 24, 60, 160], [0, .75, 2.15, 1.85, 2.3, 3.2]) + np.clip((sd - 18) / 12, 0, 1) * (.16 * ruido(5) + .10 * ruido(2.5)) # rampa molhada, degrau da maré e areia plana com montinhos
H = np.where(sd > 0, H * (1 - pra) + np.minimum(perfil, sd * .125 + .1) * pra, H).astype(np.float32); assert H[(sd > 0) & (sd < 6)].max() < 12 and H[mar2 & (sd < -3)].max() < 0, 'dente na costa'; assert np.percentile(H[(areia > 0) & (sd > 0) & (sd < 60)], 99) < 9, 'barranco na praia'; H = np.pad(H, ((0, 1), (0, 1)), mode='edge'); np.save(f'{O}/H.npy', H); json.dump({'X0': X0, 'Y0': Y0, 'w': w, 'h': h}, open(f'{O}/grade.json', 'w')); H1 = H[:-1:2, :-1:2]; areia1 = areia[::2, ::2]; urb1 = urb[::2, ::2]

urb1 = np.where(piso[::2, ::2] | aero[::2, ::2] & (S.min(2) > 105), 255, urb1).astype(np.uint8) # pista, táxis e pátios: claros no satélite
# mata: polígonos do mapa mais o verde escuro do satélite em terreno inclinado
b, g, r = [cv2.GaussianBlur(S[..., i], (0, 0), 1).astype(np.float32) for i in range(3)]; gy, gx = np.gradient(cv2.GaussianBlur(H1, (0, 0), 2), MP); inc = np.hypot(gx, gy)
verde = (g > b * 1.02) & (g > r * 1.04) & (g < 95); pedra = (inc > 1.0) & ~(g > r * 1.12); mt = (mata1 & (g >= r * .98) | verde) & ~agua & ~pedra & (areia1 == 0); mt = cv2.GaussianBlur(cv2.morphologyEx(mt.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3))), (0, 0), 1.)
# praia: polígonos do mapa, mais a faixa clara colada ao mar; nunca onde há rua ou prédio
claro = (dT * MP < 45) & ~agua & (r > 125) & (r > b) & (urb1 < 60) & (H1 < 5); ar = cv2.GaussianBlur(np.maximum(areia1, claro.astype(np.uint8) * 255), (0, 0), .7); costa = np.where(lago1, 0, np.clip(dT * MP / 200 * 127 + 128, 0, 255)) # lago vale zero: M_Terreno desenha água ali e ninguém planta nele
def tex(n, im, sz): cv2.imwrite(f'{O}/{n}.png', cv2.resize(im, (sz, sz), interpolation=cv2.INTER_CUBIC), [cv2.IMWRITE_PNG_COMPRESSION, 2])
i = nd.distance_transform_edt(cv2.erode((~mar).astype(np.uint8), np.ones((3, 3))) == 0, return_distances=False, return_indices=True); tex('T_Satelite', S[i[0], i[1]], 4096); tex('T_Mascara', np.dstack([ar, costa.astype(np.uint8), mt, urb1]).astype(np.uint8), 4096); np.save(f'{O}/mata.npy', mt); tex('T_Costa', (np.clip(sd / 400 + .5, 0, 1) * 65535).astype(np.uint16), 4096)

def malha(nome, Hh, z, x0, y0, passo, n, corte=None):
    hh, ww = Hh.shape; G = Hh[::passo, ::passo]; py, px = np.mgrid[0:hh:passo, 0:ww:passo]; la, lo = ll(px, py, z, x0, y0); vx, vy = xy(la, lo); V = np.dstack([vx, vy, G]); UV = np.dstack([px / ww, py / hh]); H_, W_ = G.shape
    dx = abs(vx[0, 1] - vx[0, 0]); gy, gx = np.gradient(G, dx); N = np.dstack([-gx, gy, np.ones_like(gx)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    for i in range(n):
        for j in range(n):
            a, b = (H_ - 1) * i // n, (H_ - 1) * (i + 1) // n + 1; c, d = (W_ - 1) * j // n, (W_ - 1) * (j + 1) // n + 1; m = b - a; q = d - c; I = np.arange(m * q).reshape(m, q)
            t = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, :-1], I[1:, 1:], I[:-1, 1:]], 2).reshape(-1, 6); v = V[a:b, c:d].reshape(-1, 3)
            if corte is not None: t = t[~corte[a:b - 1, c:d - 1].reshape(-1)]
            if len(t): glb.salvar(f'{O}/{nome}_{i}{j}.glb', v, t, UV[a:b, c:d].reshape(-1, 2), None, N[a:b, c:d].reshape(-1, 3), f'{nome}_{i}{j}')
# terreno em 16 x 16 pedaços: 4,4 m onde há cidade ou praia, 8,8 m na costa e nas encostas, 17,6 m no resto; pedaço só de mar não existe
for f in glob.glob(f'{O}/Terreno_*.glb'): os.remove(f)
NP = 16; ch, cw = h2 // NP, w2 // NP; qtd = np.zeros((NP, NP), int); PASSO = np.zeros((NP, NP), int); gy, gx = np.gradient(H, MP / 2); tri = 0
for *_, c in casas: i, j = int(c[1] // ch), int(c[0] // cw); 0 <= i < NP and 0 <= j < NP and qtd.__setitem__((i, j), qtd[i, j] + 1)
def saia(I): return np.concatenate([I[0, ::-1], I[1:, 0], I[-1, 1:], I[-2::-1, -1]]) # contorno, para a borda que desce e esconde a emenda
for i in range(NP):
    for j in range(NP):
        c = np.s_[i * ch:(i + 1) * ch + 1, j * cw:(j + 1) * cw + 1]; z = H[c]
        if z.max() < -2: continue
        s = PASSO[i, j] = 1 if qtd[i, j] > 250 or (areia[c] > 0).sum() > 400 and qtd[i, j] > 10 else 2 if z.min() < 0 or qtd[i, j] > 20 or z.max() > 250 else 4; e = np.s_[i * ch:(i + 1) * ch + 1:s, j * cw:(j + 1) * cw + 1:s]; py, px = np.mgrid[e] / 2; la, lo = ll(px, py, Z, X0, Y0); vx, vy = xy(la, lo); V = np.dstack([vx, vy, H[e]]).reshape(-1, 3); n = np.dstack([-gx[e], gy[e], np.ones_like(vx)]).reshape(-1, 3); n /= np.linalg.norm(n, axis=1, keepdims=True); uv = np.dstack([px / w, py / h]).reshape(-1, 2)
        m, q = vx.shape; I = np.arange(m * q).reshape(m, q); t = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, :-1], I[1:, 1:], I[:-1, 1:]], 2).reshape(-1, 3); k = saia(I); B = np.arange(len(k)) + len(V); k2, B2 = np.roll(k, -1), np.roll(B, -1); t = np.vstack([t, np.stack([k, B, B2], 1), np.stack([k, B2, k2], 1)]); V = np.vstack([V, V[k] - (0, 0, 12)]); tri += len(t)
        glb.salvar(f'{O}/Terreno_{i:02d}{j:02d}.glb', V, t, np.vstack([uv, uv[k]]), None, np.vstack([n, n[k]]), f'Terreno_{i:02d}{j:02d}')
np.save(f'{O}/passo.npy', PASSO); print('terreno', dict(zip(*map(list, np.unique(PASSO, return_counts=True)))), tri, 'triângulos')
# horizonte: malha grossa com um furo onde fica o terreno detalhado
tx, ty = map(int, tile(LAT0, LON0, 11)); a11 = range(tx - 5, tx + 6); b11 = range(ty - 5, ty + 6); H11 = alt(junta('relevo11', 'png', a11, b11)); S11 = junta('sat11', 'jpg', a11, b11)
H11 = np.where(H11 < 1.5, -40, np.maximum(H11 - np.clip(H11 * .3, 0, 12), 1.8)).astype(np.float32); py, px = np.mgrid[0:H11.shape[0]:2, 0:H11.shape[1]:2]; la, lo = ll(px, py, 11, tx - 5, ty - 5); furo = (la < BOX[2] - .002) & (la > BOX[0] + .002) & (lo > BOX[1] + .002) & (lo < BOX[3] - .002)
malha('Longe', H11, 11, tx - 5, ty - 5, 2, 2, furo); tex('T_Longe', S11, 2048)
cv2.imwrite(f'{O}/ver_mascara.jpg', cv2.resize(np.dstack([ar, costa.astype(np.uint8), mt]).astype(np.uint8), (1100, 1050))); cv2.imwrite(f'{O}/ver_sat.jpg', cv2.resize(S, (1100, 1050)))
for n, p in {'Pão de Açúcar': (-22.9493, -43.1566), 'Corcovado': (-22.9519, -43.2105), 'Copacabana': (-22.9697, -43.1845)}.items(): x, y = map(int, pix(*p)); print(n, H1[y - 6:y + 7, x - 6:x + 7].max())
