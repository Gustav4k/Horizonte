"""python plantas.py : árvores, coqueiro, arbusto e capim com folha de verdade -> Dados/gerado/obj_*.glb
UV0 = (quantos metros o ponto verga no vendaval, quanto a folha treme em metros); UV1 = (tom e ritmo do galho, luz que chega; negativo = madeira)"""
import numpy as np, os, sys
from glb import salvar
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dados', 'gerado'); r = np.random.default_rng(7)
uni = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)
class Planta:
    def __init__(s, alto, verga): s.alto, s.verga, s.V, s.T, s.N, s.A, s.B, s.n = alto, verga, [], [], [], [], [], 0
    def curva(s, z): return s.verga * np.clip(z / s.alto, 0, 1.2) ** 1.5
    def add(s, v, t, n, tom, luz, treme=0.):
        k = len(v); s.V.append(v); s.T.append(np.asarray(t) + s.n); s.N.append(uni(n)); s.A.append(np.stack([s.curva(v[:, 2]), np.broadcast_to(treme, k)], 1)); s.B.append(np.stack([np.broadcast_to(tom, k), np.broadcast_to(luz, k)], 1)); s.n += k
    def galho(s, P, R, tom, n=6, gomo=0.): # tubo por uma linha de pontos; gomo: sulco entre as quinas do cacto
        P = np.asarray(P, float); D = uni(np.gradient(P, axis=0)); a = np.linspace(0, 2 * np.pi, n, endpoint=False); e = np.cross(D, [.3, .9, .1]); e = uni(e); f = np.cross(D, e); N = np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * f[:, None]
        v = P[:, None] + N * np.asarray(R)[:, None, None] * (1 - gomo * (np.arange(n) % 2))[None, :, None]; m = len(P); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij'); q = (j + 1) % n; A, B, C, E = i * n + j, i * n + q, i * n + n + j, i * n + n + q
        s.add(v.reshape(-1, 3), np.stack([A, B, E, A, E, C], -1).reshape(-1, 3), N.reshape(-1, 3), tom, -(.35 + .65 * np.clip(np.repeat(P[:, 2], n) / s.alto, 0, 1)))
    def folhas(s, base, dire, comp, larg, normal, tom, luz, treme, dobra=.18): # losango dobrado na nervura
        k = len(base); d = uni(dire); l = uni(np.cross(d, normal)); u = np.cross(l, d); c, w = np.broadcast_to(comp, k)[:, None], np.broadcast_to(larg, k)[:, None]
        m = base + d * c * .45; v = np.stack([base, m + l * w * .5 + u * w * dobra, base + d * c - u * c * .1, m - l * w * .5 + u * w * dobra], 1).reshape(-1, 3); i = np.arange(k)[:, None] * 4
        s.add(v, np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]), np.repeat(normal, 4, 0), np.repeat(np.broadcast_to(tom, k), 4), np.repeat(np.broadcast_to(luz, k), 4), (np.broadcast_to(treme, k)[:, None] * [0, .6, 1, .6]).ravel())
    def salva(s, nome):
        v, n = np.concatenate(s.V), np.concatenate(s.N); t = np.concatenate(s.T); assert t.max() < len(v) and np.isfinite(v).all() and np.isfinite(n).all(), nome
        salvar(f'{O}/obj_{nome}.glb', v, t, np.concatenate(s.A), np.concatenate(s.B), n, nome); print(nome, len(t), v.min(0).round(1), v.max(0).round(1))
def arvore(nome, h, raio, limbos, por, folhas, chato, comp=.55):
    p = Planta(h, 1.5); k = np.linspace(0, 1, 7); torto = np.cumsum(r.normal(0, .22, (7, 2)), 0) * k[:, None]; topo = h * .62; tr = np.c_[torto, -.6 + k * (topo + .6)]; p.galho(tr, .34 * h / 13 * (1.25 - .85 * k ** .7) + .22 * (k == 0), .5, 9); copa = np.array([torto[-1, 0], torto[-1, 1], h * .62])
    pontas = []
    for i in range(limbos):
        a = i * 2.39996 + r.uniform(-.3, .3); q = ((i + .7) / limbos) ** .55; t0 = r.uniform(.5, .97); b = np.array([np.interp(t0, k, tr[:, j]) for j in range(3)]); fim = np.array([np.cos(a) * raio * q, np.sin(a) * raio * q, h * (.60 + .36 * np.sqrt(max(0, 1 - q * q * .92)) * chato) - r.random() * h * .05]); fim[:2] += torto[-1]
        u = np.linspace(0, 1, 5)[:, None]; meio = b * (1 - u) + fim * u; meio[:, 2] += np.sin(u[:, 0] * np.pi) * -.06 * h * (q - .4); tom = r.random(); p.galho(meio, .15 * h / 13 * (1.05 - .85 * u[:, 0]), tom, 5); pontas.append((fim, tom))
        for _ in range(por): e = fim + r.normal(0, 1, 3) * raio * np.array([.2, .2, .11]); w = meio[3]; p.galho([w, (w + e) / 2 + [0, 0, -.15], e], [.05, .035, .012], tom, 4); pontas.append((e, tom))
    for c, tom in pontas: # cada ponta leva um tufo; a luz cai para dentro e para baixo da copa
        m = int(folhas * r.uniform(.75, 1.25)); d = uni(r.normal(size=(m, 3)) * [1, 1, .8] + [0, 0, .25]); R = raio * r.uniform(.2, .29); q = r.random(m) ** .4; b = c + d * (q * R)[:, None] * [1, 1, .62]
        fora = uni((b - copa) / [raio, raio, h * .4] + d * .35 + [0, 0, .18]); prof = np.linalg.norm((b - copa) / [raio * 1.12, raio * 1.12, h * .46 * chato], axis=1); luz = np.clip(.16 + .84 * np.clip(prof, 0, 1) ** 1.7 * (.62 + .38 * d[:, 2]) * (.55 + .45 * q), .1, 1)
        p.folhas(b, d + r.normal(0, .5, (m, 3)) + [0, 0, -.25], comp * r.uniform(.7, 1.25, m), comp * .52, uni(fora + r.normal(0, .22, (m, 3))), np.clip(tom + r.normal(0, .12, m), 0, 1), luz, .10)
    p.salva(nome)
def coqueiro():
    h = 9.5; p = Planta(h, 1.35); k = np.linspace(0, 1, 13); tr = np.c_[1.5 * k ** 1.8, .3 * np.sin(k * 3), -.5 + k * (h + .5)]; p.galho(tr, .15 + .11 * (1 - k) ** 3 + .012 * (np.arange(13) % 2), .5, 9); topo = tr[-1]
    for i in range(19):
        a, sobe, L = i * 2.39996, 1.15 - 1.5 * (i / 18) ** 1.1, r.uniform(3.1, 3.9); d = np.array([np.cos(a), np.sin(a), 0]); u = np.linspace(0, 1, 9); cai = np.c_[np.outer(np.sin(np.clip(np.cos(sobe * .6), .4, 1) * u) * L * .95, d[:2]), L * (np.sin(sobe) * u * .75 - (.36 + .14 * r.random()) * u ** 2.3)]; tom = r.random(); P = topo + cai; p.galho(P, .035 * (1.1 - u), tom, 4)
        s = np.repeat(np.linspace(.1, .99, 26), 2); lado = np.tile([1., -1.], 26); b = np.stack([np.interp(s, u, P[:, j]) for j in range(3)], 1); g = np.gradient(P, axis=0); f = uni(np.stack([np.interp(s, u, g[:, j]) for j in range(3)], 1)); l = uni(np.cross(f, [0, 0, 1.])) * lado[:, None]
        p.folhas(b, l + f * .55 + [0, 0, -.45], 1.05 * np.sin(np.clip(s * 1.05 + .16, 0, 1) * np.pi) ** .55 * r.uniform(.85, 1.1, 52) + .12, .10, uni(np.cross(f, l) * lado[:, None] * 1. + [0, 0, .8]), np.clip(tom + r.normal(0, .07, 52), 0, 1), .45 + .55 * (1 - i / 18) ** .5, .16 + .1 * s, .5)
    c = topo + np.c_[np.cos(np.arange(7) * .9) * .24, np.sin(np.arange(7) * .9) * .24, np.full(7, -.18)]
    for q in c: p.galho([q + [0, 0, z] for z in (-.15, -.08, .06, .14)], [.03, .12, .12, .03], .9, 6)
    p.salva('Coqueiro')
def arbusto():
    p = Planta(1.9, .32)
    for i in range(26):
        a = r.uniform(0, 6.283); q = r.random() ** .6; e = np.array([np.cos(a) * q * 1.5, np.sin(a) * q * 1.5, 1.9 * (1 - .55 * q * q) * r.uniform(.65, 1)]); b = e * [.18, .18, 0]; tom = r.random(); p.galho([b, (b + e) / 2 + [0, 0, .12], e], [.03, .02, .006], tom, 4)
        m = 34; t = r.uniform(.3, 1.05, m)[:, None]; c = b * (1 - t) + e * t; d = uni(r.normal(size=(m, 3)) + e / 2 + [0, 0, .3]); p.folhas(c, d, r.uniform(.24, .46, m), .15, uni(c / [1.6, 1.6, 1.4] + d * .4 + [0, 0, .3]), np.clip(tom + r.normal(0, .12, m), 0, 1), np.clip(.25 + .75 * c[:, 2] / 1.6, 0, 1), .05)
    p.salva('Arbusto')
def capim(): # touceira de 4 m: lâminas em três lances, cada uma para um lado
    p = Planta(1.05, .5); n = 420; a, q = r.uniform(0, 6.283, n), np.sqrt(r.random(n)) * 2.1; b = np.c_[np.cos(a) * q, np.sin(a) * q, np.full(n, -.08)]; h = r.uniform(.45, 1.1, n) * (1.1 - .32 * (q / 2.1) ** 2); g = r.uniform(0, 6.283, n); d = np.c_[np.cos(g), np.sin(g)]; l = np.c_[-d[:, 1], d[:, 0], np.zeros(n)]; w = r.uniform(.018, .034, n)[:, None]; cai = (h * r.uniform(.15, .75, n))[:, None]; pe = lambda t: b + np.c_[d * cai * t ** 2, h * (t - .12 * t ** 3)]
    v = np.stack([pe(0) - l * w, pe(0) + l * w, pe(.5) - l * w * .8, pe(.5) + l * w * .8, pe(1.)], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; N = np.repeat(uni(np.c_[d * .35, np.ones(n)]), 5, 0); p.add(v, np.concatenate([i + [0, 1, 3], i + [0, 3, 2], i + [2, 3, 4]]), N, np.repeat(r.random(n), 5), np.tile([.25, .25, .7, .7, 1.], n), np.tile([0, 0, .02, .02, .06], n)); p.salva('Capim')
def tufo(p, c, m, comp, larg, tom, luz, abre=.6, sobe=.2): # agulhas em volta de um ponto
    d = uni(r.normal(size=(m, 3)) * [1, 1, abre] + [0, 0, sobe]); p.folhas(np.repeat([c], m, 0) + d * comp * .15, d, comp * r.uniform(.7, 1.2, m), larg, uni(d * .5 + r.normal(0, .3, (m, 3)) + [0, 0, .7]), np.clip(tom + r.normal(0, .12, m), 0, 1), luz, .03)
def conifera(nome, h, raio): # abeto: andares de galhos caídos, copa em cone
    p = Planta(h, .9); k = np.linspace(0, 1, 7); p.galho(np.c_[0 * k, 0 * k, -.6 + k * (h + .6)], .20 * h / 16 * (1.05 - k), .5, 7); n = 30
    for i in range(n):
        t = i / (n - 1); z = h * (.08 + .90 * t); L = raio * (1 - t) ** .85 + .25; tom = r.random()
        for j in range(7 if t < .7 else 5):
            a = i * 1.1 + j * 6.283 / (7 if t < .7 else 5) + r.uniform(-.2, .2); d = np.array([np.cos(a), np.sin(a), 0]); l = L * r.uniform(.8, 1.12); u = np.linspace(0, 1, 4); P = np.array([0, 0, z]) + np.outer(u * l, d) + np.c_[0 * u, 0 * u, l * (-.42 * u + .20 * u ** 2)]; p.galho(P, .035 * (1.1 - u), tom, 3)
            m = int(8 + 9 * l); s = r.uniform(.12, 1.02, m); b = np.stack([np.interp(s, u, P[:, q]) for q in range(3)], 1); lado = np.array([-d[1], d[0], 0]) * np.where(r.random(m) < .5, 1, -1)[:, None]
            p.folhas(b, lado * .8 + d * .75 + r.normal(0, .18, (m, 3)) + [0, 0, -.30], (.62 * (1.15 - .6 * s) * (.5 + .5 * l / raio) + .16), .24, uni(np.c_[b[:, :2] * .25, np.ones(m)] + r.normal(0, .15, (m, 3))), np.clip(tom + r.normal(0, .12, m), 0, 1), np.clip(.22 + .78 * s, 0, 1), .03)
    p.salva(nome)
def pinheiro(nome, h, raio, nu, taca=False): # tronco nu e copa no alto; taca: galhos que sobem em candelabro (araucária)
    p = Planta(h, 1.); k = np.linspace(0, 1, 7); torto = np.cumsum(r.normal(0, .02 if taca else .10, (7, 2)), 0) * k[:, None]; tr = np.c_[torto, -.6 + k * (h * .97 + .6)]; p.galho(tr, .24 * h / 14 * (1.15 - .85 * k), .5, 8); n = 7 if taca else 11
    for i in range(n):
        t = i / (n - 1); z = h * (nu + (.93 - nu) * t); L = raio * (.75 + .25 * t if taca else (1 - .75 * t ** 1.6)); b0 = np.array([np.interp(z, tr[:, 2], tr[:, q]) for q in range(3)]); tom = r.random()
        for j in range(8 if taca else 4):
            a = i * .9 + j * 6.283 / (8 if taca else 4) + r.uniform(-.25, .25); d = np.array([np.cos(a), np.sin(a), 0]); l = L * r.uniform(.85, 1.1); u = np.linspace(0, 1, 5); P = b0 + np.outer(u * l, d) + np.c_[0 * u, 0 * u, l * ((-.10 * u + .42 * u ** 3) if taca else (.10 * u + .12 * u ** 2))]; p.galho(P, .06 * (1.1 - u), tom, 4)
            for s in ((.74, .9, 1.) if taca else (.45, .65, .82, 1.)):
                c = np.array([np.interp(s, u, P[:, q]) for q in range(3)]) + r.normal(0, .12 if taca else .35, 3) * [1, 1, .5]; tufo(p, c, 34, .62 if taca else .75, .17 if taca else .13, tom, .45 + .55 * s, .6, .35)
    p.salva(nome)
def cacto(): # colunar com braços: serve de mandacaru e de saguaro
    p = Planta(5, .03)
    def coluna(P, R): P = np.asarray(P, float); m = len(P); p.galho(P, R * np.r_[.85, np.ones(m - 3), .75, .12], .5, 16, .2)
    coluna([[0, 0, z] for z in (-.3, .4, 1.4, 2.6, 3.8, 4.7, 5.0)], .24)
    for i in range(5):
        a = i * 2.4; d = np.array([np.cos(a), np.sin(a), 0]); z = 1.2 + .38 * i; A = r.uniform(1.1, 1.9); coluna([[0, 0, z] + d * x + [0, 0, y] for x, y in ((.1, 0), (.45, .05), (.68, .3), (.72, .3 + A * .5), (.72, .2 + A), (.72, .32 + A))], .155)
    p.salva('Cacto')
def espinho(): # arbusto seco: muito galho, pouca folha
    p = Planta(1.8, .2)
    for i in range(38):
        a = r.uniform(0, 6.283); q = r.random() ** .6; e = np.array([np.cos(a) * q * 1.4, np.sin(a) * q * 1.4, 1.8 * (1 - .5 * q * q) * r.uniform(.6, 1)]); b = e * [.12, .12, 0]; tom = r.random(); p.galho([b, (b + e) / 2 + r.normal(0, .1, 3), e], [.03, .02, .007], tom, 4)
        for _ in range(3): f = e + r.normal(0, .28, 3); p.galho([(b + e) / 2, (e + f) / 2, f], [.012, .009, .004], tom, 3)
        m = 13; c = e + r.normal(0, .22, (m, 3)); d = uni(r.normal(size=(m, 3)) + [0, 0, .3]); p.folhas(c, d, r.uniform(.12, .24, m), .08, uni(d * .4 + [0, 0, .8]), np.clip(tom + r.normal(0, .12, m), 0, 1), np.clip(.4 + .6 * c[:, 2] / 1.6, 0, 1), .03)
    p.salva('Espinho')
def cipreste():
    h = 11; p = Planta(h, .5); k = np.linspace(0, 1, 5); p.galho(np.c_[0 * k, 0 * k, -.5 + k * h], .16 * (1.05 - k), .5, 6); m = 3400; t = r.random(m) ** .9; a = r.uniform(0, 6.283, m); R = 1.15 * np.clip(np.sin(np.clip(t * .93 + .07, 0, 1) * np.pi) ** .6, .05, 1) * r.uniform(.75, 1, m); d = np.c_[np.cos(a), np.sin(a), 0 * a]; b = d * R[:, None] + np.c_[0 * a, 0 * a, .5 + t * (h - .7)]
    p.folhas(b, d * .35 + [0, 0, 1.] + r.normal(0, .15, (m, 3)), .55, .17, uni(d + [0, 0, .3]), r.random(m), np.clip(.35 + .65 * (R / 1.15), 0, 1), .02); p.salva('Cipreste')
def coluna(p, P, R, tom): P = np.asarray(P, float); m = len(P); p.galho(P, R * np.r_[.8, np.ones(m - 3), .8, .15], tom, 12, .32) # cacto de quinas
def mandacaru(): # tronco curto que se abre em candelabro de colunas em pé
    p = Planta(6.5, .04); coluna(p, [[0, 0, z] for z in (-.4, .3, 1., 1.8, 3.2, 4.8, 6.1, 6.4)], .21, .5)
    for i in range(13):
        a = i * 2.39996; d = np.array([np.cos(a), np.sin(a), 0]); z = 1.1 + .22 * i; x = r.uniform(.55, 1.25); A = r.uniform(1.6, 3.) * (1.1 - .035 * i); tom = r.random(); coluna(p, [[0, 0, z] + d * x * u + [0, 0, y] for u, y in ((.1, 0), (.55, .06), (.9, .3), (1, .7), (1.03, .3 + A * .6), (1.05, .2 + A), (1.05, .4 + A))], .135, tom)
    p.salva('Mandacaru')
def xique(): # xique-xique: touceira baixa de colunas que deitam e levantam
    p = Planta(1.7, .02)
    for i in range(26):
        a = i * 2.39996; d = np.array([np.cos(a), np.sin(a), 0]); q = (i / 25) ** .6; x = 1.7 * q; A = r.uniform(.8, 1.7) * (1.1 - .45 * q); coluna(p, [d * x * u + [0, 0, y] for u, y in ((.15, -.1), (.5, .08), (.85, .22), (1, .5), (1.05, .25 + A * .7), (1.07, A), (1.07, A + .1))], .075, r.random())
    p.salva('Xique')
def retorcida(nome, h, pes, abre, folhas, comp): # tronco que torce a cada palmo, dividido desde o chão
    p = Planta(h, .5)
    def ramo(b, d, L, R, nivel, tom):
        P = [b]
        for _ in range(6): d = uni(d + r.normal(0, .40, 3) + [0, 0, .10 if nivel else .22]); P.append(P[-1] + d * L / 6)
        p.galho(P, R * np.linspace(1, .55, 7), tom, (8, 6, 4, 3)[nivel])
        if nivel == 3:
            m = int(folhas * r.uniform(.5, 1.4)); c = np.array(P)[r.integers(2, 7, m)] + r.normal(0, .16, (m, 3)); e = uni(r.normal(size=(m, 3)) + [0, 0, .3]); p.folhas(c, e, comp * r.uniform(.7, 1.3, m), comp * .5, uni(e * .5 + [0, 0, .7]), np.clip(tom + r.normal(0, .12, m), 0, 1), np.clip(.35 + .65 * c[:, 2] / h, 0, 1), .04); return
        for k in range(3): ramo(P[(6, 5, 3)[k]], uni(d + r.normal(0, .7, 3) + [0, 0, .05]), L * .66, R * .55, nivel + 1, r.random())
    for i in range(pes): a = i * 6.283 / pes + r.uniform(-.4, .4); ramo(np.array([np.cos(a) * .12, np.sin(a) * .12, -.4]), uni(np.array([np.cos(a) * abre, np.sin(a) * abre, 1.])), h * .46, .15 * h / 4.5, 0, r.random())
    p.salva(nome)
def palma(p, topo, h, n, L0, L1, larg, m=22): # coroa de folhas de palmeira
    for i in range(n):
        a, sobe, L = i * 2.39996, 1.2 - 1.45 * (i / n) ** 1.1, r.uniform(L0, L1); d = np.array([np.cos(a), np.sin(a), 0]); u = np.linspace(0, 1, 7); P = topo + np.c_[np.outer(np.sin(np.clip(np.cos(sobe * .6), .4, 1) * u) * L * .95, d[:2]), L * (np.sin(sobe) * u * .75 - (.36 + .14 * r.random()) * u ** 2.3)]; tom = r.random(); p.galho(P, .03 * (1.1 - u), tom, 3)
        s = np.repeat(np.linspace(.1, .99, m), 2); lado = np.tile([1., -1.], m); b = np.stack([np.interp(s, u, P[:, j]) for j in range(3)], 1); g = np.gradient(P, axis=0); f = uni(np.stack([np.interp(s, u, g[:, j]) for j in range(3)], 1)); l = uni(np.cross(f, [0, 0, 1.])) * lado[:, None]
        p.folhas(b, l + f * .55 + [0, 0, -.35], L * .27 * np.sin(np.clip(s * 1.05 + .16, 0, 1) * np.pi) ** .55 + .1, larg, uni(np.cross(f, l) * lado[:, None] + [0, 0, .8]), np.clip(tom + r.normal(0, .07, 2 * m), 0, 1), .5 + .5 * (1 - i / n) ** .5, .1 + .1 * s, .5)
def palmito(): # açaí e juçara: touceira de caules finos
    p = Planta(15, 1.2)
    for i, h in enumerate((14.5, 12, 10)): a = i * 2.2; k = np.linspace(0, 1, 9); x = np.c_[np.cos(a) * (.3 + 1.7 * k ** 1.6), np.sin(a) * (.3 + 1.7 * k ** 1.6), -.4 + k * (h + .4)]; p.galho(x, .10 - .03 * k, .5, 6); palma(p, x[-1], h, 10, 2.3, 2.9, .10)
    p.salva('Palmito')
def feto(): # samambaiaçu, do sub-bosque
    p = Planta(3, .25); k = np.linspace(0, 1, 6); p.galho(np.c_[.15 * k, .1 * k * k, -.3 + 2.1 * k], .11 - .02 * k, .3, 6); palma(p, np.array([.15, .1, 1.8]), 3, 14, 1.7, 2.2, .22, 13); p.salva('Feto')
if __name__ == '__main__':
    arvore('Arvore0', 13, 6.2, 11, 5, 84, 1); arvore('Arvore1', 16.5, 5.0, 10, 5, 84, 1.12, .5); arvore('Arvore2', 10, 6.8, 12, 5, 80, .8, .58); coqueiro(); arbusto(); capim()
    arvore('Acacia', 7, 5.2, 13, 6, 46, .42, .26); arvore('Torta', 5.2, 2.9, 9, 4, 44, .9, .30); arvore('Eucalipto', 22, 4.4, 10, 5, 46, 1.2, .42); arvore('Betula', 13, 2.9, 12, 5, 52, 1.35, .30)
    conifera('Conifera', 16, 2.9); pinheiro('Pinheiro', 14, 3.4, .5); pinheiro('Araucaria', 17, 4.6, .74, True); cacto(); espinho(); cipreste()
    mandacaru(); xique(); retorcida('Jurema', 4.5, 3, .55, 7, .16); retorcida('Umbuzeiro', 4.6, 2, .8, 34, .24)
    arvore('Copa0', 17, 7.4, 15, 6, 78, 1.08, .66); arvore('Copa1', 20, 6.4, 14, 6, 78, 1.15, .62); arvore('Emergente', 32, 10.5, 15, 6, 80, .72, .85); arvore('Embauba', 13, 3.4, 8, 2, 15, 1.1, 1.35); palmito(); feto()
