"""Peças de construção em metros. Frente do monumento = +X, chão = z 0. Mesmas UVs das aeronaves (detalha.py)."""
import bpy, bmesh, math, random
from contextlib import contextmanager
from mathutils import Matrix, Vector
pi, sin, cos = math.pi, math.sin, math.cos
# nome: (cor sRGB, rugosidade, metal)
CORES = dict(pedra=('b9ab92', .85, 0), claro=('ded8ca', .8, 0), branco=('eeeeea', .6, 0), concreto=('a5a29b', .85, 0), areia=('c8a877', .92, 0), tijolo=('9c5a40', .88, 0), telha=('a4553a', .85, 0), vidro=('27404f', .08, 1), vidroclaro=('6f93a6', .08, 1), aco=('8e959b', .4, 1), ferro=('6b5138', .6, 0), escuro=('24272b', .6, 0), verde=('6f9c86', .7, 0), ouro=('d9a53a', .25, 1), vermelho=('b9331f', .55, 0), internac=('b5432b', .55, 0), azul=('2f5f9e', .5, 0), agua=('2f6b70', .1, 0), grama=('4d6b34', .95, 0), amarelo=('d9b23c', .7, 0), rosa=('c98f7c', .8, 0), marmore=('efebe2', .45, 0), cinza=('6d7074', .8, 0), asfalto=('3a3b3d', .9, 0), madeira=('7a5a3c', .85, 0), roxo=('6d5a86', .6, 0), luz=('ffd9a0', 1, 0))
lin = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 # sRGB -> linear
PAL = {k: (tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)), r, m) for k, (h, r, m) in CORES.items()}; NOMES = list(PAL)
bm = None; M = Matrix(); ULT = 'claro'; CLASSICO = False; PEDRA = ('pedra', 'claro', 'areia', 'marmore', 'rosa', 'tijolo'); lim = lambda v, a, b: max(a, min(b, v))
def novo(classico=False): # clássico = paredes de pedra ganham rodapé, cunhais e cornija com dentículos
    global bm, M, ULT, CLASSICO; bm = bmesh.new(); M = Matrix(); ULT = 'claro'; CLASSICO = classico; random.seed(7)
@contextmanager
def em(x=0, y=0, z=0, giro=0, esc=1, incl=0):
    global M; a = M; M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Rotation(math.radians(incl), 4, 'Y') @ Matrix.Scale(esc, 4)
    try: yield
    finally: M = a
def roda(n, r=0, ini=0):
    for i in range(n):
        a = ini + 360 * i / n
        with em(giro=a):
            with em(x=r): yield i
def V(*p): return bm.verts.new(M @ Vector(p))
def face(v, c):
    try: f = bm.faces.new(v); f.material_index = NOMES.index(c); return f
    except ValueError: pass
def aneis(R, c, fecha=True):
    R = [[V(*p) for p in r] for r in R]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n): face((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]), c)
    if fecha: face(R[0][::-1], c); face(R[-1], c)
def caixa(x, y, z, a, b, h, c, topo=(1, 1), giro=0): # caixa: centro em planta, base em z; topo afunila
    g = math.radians(giro); q = lambda s, t, k: (x + (s * cos(g) - t * sin(g)) * k[0] / 2 * a if giro == 0 else x + s * a / 2 * k[0] * cos(g) - t * b / 2 * k[1] * sin(g), y + t * b / 2 * k[1] if giro == 0 else y + s * a / 2 * k[0] * sin(g) + t * b / 2 * k[1] * cos(g))
    Q = ((-1, -1), (1, -1), (1, 1), (-1, 1)); aneis([[(*q(s, t, (1, 1)), z) for s, t in Q], [(*q(s, t, topo), z + h) for s, t in Q]], c)
def cx(x, y, z, a, b, h, c, topo=(1, 1), giro=0):
    global ULT; caixa(x, y, z, a, b, h, c, topo, giro)
    if c in PEDRA + ('branco', 'concreto') and min(a, b) > 5 and h > 5: ULT = c
    if not (CLASSICO and c in PEDRA and topo == (1, 1) and giro == 0 and min(a, b) > 5 and h > 5.5): return
    k = lim(h * .022, .18, .7)
    caixa(x, y, z, a + k * 1.6, b + k * 1.6, k * 2.2, c); caixa(x, y, z + k * 2.2, a + k * .8, b + k * .8, k * .5, c)
    for d, e, g in ((.5, 2.6, .45), (1.3, 1.5, .5), (2.1, 1.0, .5), (2.6, .5, .5)): caixa(x, y, z + h - k * e + (.07 if e == .5 else 0), a + k * d, b + k * d, k * g, c) # a última passa da laje: planos iguais piscam
    for L, D, g in ((b, a, 0), (a, b, 90), (b, a, 180), (a, b, 270)):
        with em(x, y, z, g):
            n = min(160, int(L / (k * 1.5)))
            for i in range(n): caixa(D / 2 + k * .45, -L / 2 + L * (i + .5) / n, h - k * 2.1, k * .5, k * .7, k * .6, c)
            m = int((h - k * 6) / (k * 2.6))
            for j in range(min(m, 40)): # cunhais alternados
                w = k * (3 if j % 2 else 2); p = (h - k * 6) / min(m, 40)
                for t in (-1, 1): caixa(D / 2 + k * .1, t * (L / 2 - w / 2), k * 3 + p * j, k * .35, w, p * .86, c)
def torno(x, y, z, P, c, n=40, sx=1, sy=1, fecha=True):
    n = n * 2 if n >= 14 and n != 16 else n; aneis([[(x + max(r, .01) * sx * cos(2 * pi * i / n), y + max(r, .01) * sy * sin(2 * pi * i / n), z + h) for i in range(n)] for r, h in P], c, fecha)
def cil(x, y, z, r, h, c, r2=None, n=24): torno(x, y, z, [(r, 0), (r if r2 is None else r2, h)], c, n)
def esf(x, y, z, r, c, sx=1, sy=1, sz=1, n=24): torno(x, y, z, [(r * sin(pi * k / 28), -r * sz * cos(pi * k / 28)) for k in range(29)], c, n, sx, sy)
def domo(x, y, z, r, c, h=None, n=32, lant=None, nerv=0, cn=None):
    h = h or r; A = [pi / 2 * k / 26 for k in range(27)]; torno(x, y, z, [(r * cos(t), h * sin(t)) for t in A], c, n)
    ornato = CLASSICO or nerv
    if ornato and r > 3 and n > 8: [torno(x, y, z + r * q, [(r * (1 + e), 0), (r * (1 + e), r * .035)], cn or ULT, n) for q, e in ((-.06, .05), (-.02, .025))]
    nerv = nerv or (12 if CLASSICO and r > 6 and n > 8 else 0)
    for i in range(nerv):
        a = 2 * pi * i / nerv; linha([(x + (r + .06) * cos(t) * cos(a), y + (r + .06) * cos(t) * sin(a), z + h * sin(t)) for t in A[::2]], r * .016 + .05, cn or c, 6)
    if ornato and r > 8 and n > 8: # chapas da cobertura: juntas horizontais e uma fiada de óculos
        for t in A[3:-3:2]: torno(x, y, z + h * sin(t), [((r + .02) * cos(t), 0), ((r + .09) * cos(t), .05), ((r + .02) * cos(t), .14)], c, n, fecha=False)
        for i in range(nerv // 2 * 2):
            a = 2 * pi * (i + .5) / nerv; t = A[8]
            with em(x + r * cos(t) * cos(a), y + r * cos(t) * sin(a), z + h * sin(t), math.degrees(a)): caixa(-r * .03, 0, 0, r * .12, r * .1, r * .13, cn or c); caixa(r * .032, 0, r * .02, .06, r * .06, r * .09, 'escuro')
    if lant:
        g = cn or c; zt = z + h * .97; q = r * .17; torno(x, y, zt, [(q * 1.35, 0), (q * 1.35, lant * .05), (q * .8, lant * .06), (q * .8, lant * .5)], g, 12); [cil(x + q * cos(a), y + q * sin(a), zt, q * .14, lant * .46, g, n=8) for a in [2 * pi * i / 8 for i in range(8)]]
        torno(x, y, zt + lant * .46, [(q * 1.3, 0), (q * 1.35, lant * .05), (q * 1.05, lant * .08), (q * .8, lant * .2), (q * .25, lant * .28), (.05, lant * .5)], c, 20); esf(x, y, zt + lant * .98, q * .16, g, n=12)
def cebola(x, y, z, r, c, n=24, h=2.6): torno(x, y, z, [(r * a, r * h * b) for a, b in ((.72, 0), (.95, .12), (1.05, .25), (1, .38), (.8, .52), (.5, .66), (.25, .78), (.08, .92), (.02, 1.05))], c, 48); [linha([(x + r * a * 1.01 * cos(t), y + r * a * 1.01 * sin(t), z + r * h * b) for a, b in ((.72, 0), (.95, .12), (1.05, .25), (1, .38), (.8, .52), (.5, .66), (.25, .78), (.08, .92))], r * .02 + .02, c, 5) for t in [2 * pi * i / 12 for i in range(12)]]
def barra(p, q, r, c, n=6, r2=None):
    p, q = Vector(p), Vector(q); d = q - p
    if d.length < 1e-6: return
    n = 12 if n in (6, 8) and max(r, r2 or 0) > .25 else n; d.normalize(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); b = d.cross(a); aneis([[tuple(o + (a * cos(2 * pi * i / n) + b * sin(2 * pi * i / n)) * k) for i in range(n)] for o, k in ((p, r), (q, r if r2 is None else r2))], c)
def linha(P, r, c, n=6): [barra(a, b, r, c, n) for a, b in zip(P, P[1:])]
def par(P, x0, x1, c): aneis([[(x0, y, z) for y, z in P], [(x1, y, z) for y, z in P]], c) # contorno (y,z) puxado em x
def perfil(P, y0, y1, c): aneis([[(x, y0, z) for x, z in P], [(x, y1, z) for x, z in P]], c) # contorno (x,z) puxado em y
def poli(P, z, h, c, k=1): aneis([[(x, y, z) for x, y in P], [(x * k, y * k, z + h) for x, y in P]], c)
def frontao(x0, x1, w, z, h, c): # tímpano recuado, cornijas inclinadas e acrotérios
    par([(-w / 2, z), (w / 2, z), (0, z + h)], x0, x1, c); k = lim(h * .09, .12, .9)
    for a, b in ((x1, x1 + k), (x0 - k, x0)):
        par([(-w / 2 - k, z), (-w / 2 - k, z + k), (0, z + h + k * 1.3), (w / 2 + k, z + k), (w / 2 + k, z), (0, z + h - k * .2)], a, b, c); caixa((a + b) / 2, 0, z - k * .1, k, w + 2 * k, k * .8, c)
        n = min(90, int(w / (k * 1.3))); [caixa((a + b) / 2, -w / 2 + w * (i + .5) / n, z - k * .6, k * .8, k * .6, k * .5, c) for i in range(n)]
    for y, e in ((0, h + k), (-w / 2, k), (w / 2, k)): torno(x1, y, z + e, [(k * .7, 0), (k * .4, k), (k * .9, k * 1.8), (k * .5, k * 2.6), (.02, k * 3.2)], c, 10)
def telhado(x, y, z, a, b, h, c): # duas águas com beiral, cumeeira e fiadas de telha
    with em(x, y):
        k = lim(b * .02, .1, .4); par([(-b / 2 - k, z - k * .4), (b / 2 + k, z - k * .4), (0, z + h)], -a / 2 - k, a / 2 + k, c); barra((-a / 2 - k, 0, z + h), (a / 2 + k, 0, z + h), k * .6, c, 8); p = lim(a / 220, .45, 1.2); n = int(a / p)
        for i in range(n):
            X = -a / 2 + a * (i + .5) / n
            for s in (-1, 1): aneis([[(X - .11, s * Y, Z), (X, s * Y, Z + .13), (X + .11, s * Y, Z)] for Y, Z in ((b / 2 + k, z - k * .4), (0, z + h))], c, False)
        m = int(math.hypot(b / 2, h) / .9)
        for j in range(1, m):
            t = j / m
            for s in (-1, 1): aneis([[(X, s * (b / 2 + k) * (1 - t), z + h * t), (X, s * (b / 2 + k) * (1 - t) + s * .05, z + h * t + .09), (X, s * (b / 2 + k) * (1 - t - .1 / m), z + h * (t + .1 / m))] for X in (-a / 2 - k, a / 2 + k)], c, False)
def arcada(y0, y1, x, esp, z, h, n, c, vao=.72, alt=.8, bico=1): # parede em y com n arcos vazados
    w = (y1 - y0) / n; r = w * vao / 2; e = z + h * alt - r * bico
    for i in range(n):
        m = y0 + w * (i + .5); A = [(m + r * cos(t), e + r * bico * sin(t)) for t in [pi * k / 20 for k in range(21)]]; par([(m - w / 2, z), (m - r, z)] + A[::-1] + [(m + r, z), (m + w / 2, z), (m + w / 2, z + h), (m - w / 2, z + h)], x - esp / 2, x + esp / 2, c)
        k = lim(r * .13, .08, .5)
        for X in (x - esp / 2, x + esp / 2): # arquivolta, impostas e pedra-chave
            aneis([[(X - k * .4, m + (r + d) * cos(t), e + (r + d) * bico * sin(t)) if q else (X + k * .4, m + (r + d) * cos(t), e + (r + d) * bico * sin(t)) for d, q in ((0, 1), (k, 1), (k, 0), (0, 0))] for t in [pi * j / 20 for j in range(21)]], c); caixa(X, m, e + r * bico, k * 1.3, k * 1.2, k * 1.7, c)
            for s in (-1, 1): caixa(X, m + s * (r + k), e - k * .5, k * 1.1, k * 2.2, k * .55, c); caixa(X, m + s * (r + k), z, k * 1.1, k * 2, k, c)
    for d, q in ((.25, .3), (.5, .15)): caixa(x, (y0 + y1) / 2, z + h - lim(h * .03, .15, .6) * (.6 if q == .3 else .3), esp + d, y1 - y0, .3 * lim(h * .03, .15, .6), c)
def coluna(x, y, z, r, h, c, base=True): # fuste canelado com êntase; dórica se atarracada, coríntia se esbelta
    n = 20; e = lambda t: r * (1 - .16 * t ** 1.6); cor = h / r > 15; z0 = z + (r * .7 if base else 0); hc = r * (2.1 if cor else .9); hf = h - (z0 - z) - hc
    aneis([[(x + e(t) * (1 if i % 4 in (0, 1) else .9) * cos(2 * pi * i / (n * 4)), y + e(t) * (1 if i % 4 in (0, 1) else .9) * sin(2 * pi * i / (n * 4)), z0 + hf * t) for i in range(n * 4)] for t in (0, .2, .4, .6, .8, 1)], c); T = z0 + hf
    if base: caixa(x, y, z, r * 2.7, r * 2.7, r * .28, c); torno(x, y, z + r * .28, [(r * 1.28, 0), (r * 1.34, r * .08), (r * 1.28, r * .17), (r * 1.08, r * .2), (r * 1.08, r * .26), (r * 1.18, r * .33), (r * 1.08, r * .42)], c, 20)
    if cor:
        torno(x, y, T, [(r * .92, 0), (r * .92, r * .1), (r * .84, r * .14), (r * .88, r * 1.1), (r * 1.2, r * 1.8)], c, 20)
        for q, hh, m in ((.95, .75, 8), (1.0, 1.35, 8)): # duas fiadas de folhas
            for i in range(m):
                with em(x, y, T + r * .15, 360 * (i + (hh > 1) * .5) / m): aneis([[(r * a, -r * w, r * b), (r * (a + .07), 0, r * b), (r * a, r * w, r * b)] for a, b, w in ((.86, 0, .24), (.95, hh * .6, .26), (1.18, hh, .16), (1.3, hh * .9, .04))], c)
        for i in range(4):
            with em(x, y, T, 45 + 90 * i): cil(r * 1.4, 0, r * 1.5, r * .2, r * .3, c, n=10)
        caixa(x, y, T + r * 1.8, r * 2.7, r * 2.7, r * .3, c)
    else: torno(x, y, T, [(r * .86, 0), (r * .92, r * .1), (r * 1.2, r * .5)], c, 20); caixa(x, y, T + r * .5, r * 2.5, r * 2.5, r * .4, c)
def colunas(p, q, n, r, h, c, base=True):
    for i in range(n): t = i / (n - 1) if n > 1 else .5; coluna(*[a + (b - a) * t for a, b in zip(p, q)], r, h, c, base)
def janelas(y0, y1, x, z, h, nx, nz, c='escuro', l=.5, a=.6, acesa=.12, s=None): # vidro com moldura, peitoril, verga e caixilho; s = lado para onde olha
    w, k = (y1 - y0) / nx, h / nz; s = s or (1 if x >= 0 else -1); L, H = w * l, k * a; f = lim(min(L, H) * .11, .05, .4); corrida = l > .6
    for i in range(nx):
        for j in range(nz):
            m, b = y0 + w * (i + .5), z + k * (j + (1 - a) / 2); X = x + s * .05; q = [(X, m - L / 2, b), (X, m + L / 2, b), (X, m + L / 2, b + H), (X, m - L / 2, b + H)]; face([V(*p) for p in (q if s > 0 else q[::-1])], 'luz' if random.random() < acesa else c); d = x + s * f * .4
            if corrida:
                caixa(x + s * .08, m, b, .1, .07, H, 'aco'); caixa(x + s * .08, m, b + H * .72, .1, L, .06, 'aco'); continue
            caixa(d + s * f * .3, m, b - f, f * 1.6, L + f * 3.2, f, ULT); caixa(d + s * f * .3, m, b + H, f * 1.6, L + f * 3.2, f * .9, ULT); caixa(d + s * f * .6, m, b + H + f * .9, f * 2.3, L + f * 4, f * .45, ULT); [caixa(d, m + t * (L + f) / 2, b, f, f, H, ULT) for t in (-1, 1)]
            e = f * .35; caixa(x + s * .08, m, b, .08, e, H, 'claro'); [caixa(x + s * .08, m, b + H * v, .08, L, e, 'claro') for v in ((.36, .7) if H > L * 1.3 else (.5,))]
def predio(x, y, z, a, b, h, c, pe=3.6, passo=4, vidro='vidro', topo=(1, 1), acesa=.1): # corpo de vidro com lajes e montantes
    cx(x, y, z, a, b, h, vidro, topo); n = max(1, round(h / pe))
    for i in range(n + 1): k = i / n; f = [1 + (t - 1) * k for t in topo]; cx(x, y, z + h * k - .25, a * f[0] + .5, b * f[1] + .5, .5, c)
    if topo == (1, 1):
        for i in range(int(a * b / 160)): # casa de máquinas, dutos e antenas no terraço
            p, q, t = random.uniform(-.36, .36) * a, random.uniform(-.36, .36) * b, random.uniform(1, 2.6); caixa(x + p, y + q, z + h, t * 1.6, t, t * .7, 'aco' if i % 2 else 'claro')
        with em(x, y):
            for d, u, v, g in ((a / 2, .3, b, 0), (-a / 2, .3, b, 0), (b / 2, .3, a, 90), (-b / 2, .3, a, 90)):
                with em(giro=g): caixa(d, 0, z + h, u, v + .3, 1.1, c)
        with em(x, y):
            for g, L, D in ((0, b, a), (90, a, b), (180, b, a), (270, a, b)):
                with em(giro=g):
                    m = max(1, round(L / passo)); [cx(D / 2 + .1, -L / 2 + L * i / m, z, .4, .5, h, c) for i in range(m + 1)]; janelas(-L / 2, L / 2, D / 2, z, h, m, n, vidro, .8, .75, acesa)
def treli(P, r, c, k=1): # torre treliçada: P = [(meia largura, z)]; cada painel tem X, montantes e contraventos finos
    Q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for (a, z), (b, w) in zip(P, P[1:]):
        N = max(1, round((w - z) / max(2.2, (a + b) * 1.0)))
        for v in range(N):
            f = lambda t: (a + (b - a) * t, z + (w - z) * t); m0, h0 = f(v / N); m1, h1 = f((v + 1) / N)
            for i in range(4):
                g = lambda y, t: tuple(Vector((Q[i][0], Q[i][1], 0)).lerp(Vector((Q[(i + 1) % 4][0], Q[(i + 1) % 4][1], 0)), y) * (m0 + (m1 - m0) * t) + Vector((0, 0, h0 + (h1 - h0) * t)))
                barra(g(0, 0), g(0, 1), r, c, 6); barra(g(0, 0), g(1, 1), r * .5 * k, c, 4); barra(g(1, 0), g(0, 1), r * .5 * k, c, 4); barra(g(0, 1), g(1, 1), r * .6 * k, c, 4); e = r * .28 * k
                if m0 > 1.5: barra(g(.5, 0), g(0, .5), e, c, 4); barra(g(.5, 0), g(1, .5), e, c, 4); barra(g(.5, 1), g(0, .5), e, c, 4); barra(g(.5, 1), g(1, .5), e, c, 4); barra(g(0, .5), g(1, .5), e, c, 4)
def agulha(x, y, z, r, h, c, n=8): # flecha; as góticas levam cogulhos nas arestas e florão
    torno(x, y, z, [(r, 0), (r * .55, h * .4), (.05, h)], c, n)
    if CLASSICO and h > 4 and n in (4, 8):
        m = int(lim(h / 1.6, 4, 16))
        for i in range(n):
            t = 2 * pi * i / n
            for j in range(m): q = (j + .5) / m; R = r * (1 - .45 * q / .4 if q < .4 else .55 * (1 - q) / .6); torno(x + R * cos(t), y + R * sin(t), z + h * q, [(.02, -r * .07), (r * .1, 0), (r * .13, r * .08), (.02, r * .16)], c, 5)
    if h > 4: torno(x, y, z + h * .97, [(r * .04, 0), (r * .16, h * .012), (r * .05, h * .025), (.02, h * .05)], c, 8)
def degraus(a, b, z, h, n, c, k=.6): [cx(0, 0, z + h * i / n, a + (n - i) * k * 2, b + (n - i) * k * 2, h / n, c) for i in range(n)]
def pensil(L, lado, deck, torre, larg, c, cabo='aco', rc=.5, hang=15, torref=None, cd='asfalto', flecha=.92): # ponte pênsil em X
    cx(0, 0, deck - 3, L + 2 * lado, larg, 3, c); cx(0, 0, deck, L + 2 * lado, larg * .86, .15, cd)
    for s in (-1, 1):
        with em(x=s * L / 2): torref()
        for t in (-1, 1):
            y = t * larg * .48; f = lambda x: deck + 4 + (torre - deck - 4) * (x / (L / 2)) ** 2; X = [L / 2 * k / 20 for k in range(21)]; linha([(s * x, y, f(x)) for x in X], rc, cabo); linha([(s * L / 2, y, torre), (s * (L / 2 + lado), y, deck)], rc, cabo)
            for i in range(1, int(L / 2 / hang)): barra((s * i * hang, y, deck), (s * i * hang, y, f(i * hang)), rc * .25, cabo, 4)
            for i in range(1, int(lado / hang)): x = i * hang; barra((s * (L / 2 + x), y, deck), (s * (L / 2 + x), y, torre + (deck - torre) * x / lado), rc * .25, cabo, 4)
def texto(t, h, esp, c): # letras em pé, viradas para +X
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = t; cu.size = h * 1.38; cu.extrude = esp / 2; cu.align_x = 'CENTER'; ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob); T = M @ Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X'); v = [bm.verts.new(T @ q.co) for q in me.vertices]; [face([v[i] for i in p.vertices], c) for p in me.polygons]; bpy.data.objects.remove(ob)

def pele(x, y, z, a, b, h, c='aco', pe=4, passo=3, topo=(1, 1)): # grelha fina de caixilhos sobre uma torre de vidro reta ou afunilada
    n = round(h / pe)
    for g, L, D, i, j in ((0, b, a, 0, 1), (90, a, b, 1, 0), (180, b, a, 0, 1), (270, a, b, 1, 0)):
        with em(x, y, z, g):
            m = round(L / passo)
            for k in range(m + 1): t = -.5 + k / m; barra((D / 2, L * t, 0), (D / 2 * topo[i], L * t * topo[j], h), .09, c, 4)
            for k in range(n + 1): t = k / n; X = D / 2 * (1 + (topo[i] - 1) * t); w = L / 2 * (1 + (topo[j] - 1) * t); barra((X, -w, h * t), (X, w, h * t), .11, c, 4)
def escultura(c, P, vox, pregas=None, liso=6): # figura: elipsoides ('e', centro, raios) e membros ('m', p, q, r0, r1) fundidos num corpo só
    global bm; guarda = bm, M; g = bmesh.new(); globals().update(bm=g, M=Matrix())
    for t, *q in P:
        if t == 'e': o, r = q; torno(o[0], o[1], o[2], [(sin(pi * k / 20), -r[2] * cos(pi * k / 20)) for k in range(21)], c, 28, r[0], r[1])
        else: a, b, r0, r1 = q; barra(a, b, r0, c, 20, r1); [torno(*o, [(r * sin(pi * k / 12), -r * cos(pi * k / 12)) for k in range(13)], c, 20) for o, r in ((a, r0), (b, r1))]
    me = bpy.data.meshes.new('e'); bmesh.ops.recalc_face_normals(g, faces=g.faces); g.to_mesh(me); g.free(); ob = bpy.data.objects.new('e', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox; m = ob.modifiers.new('s', 'SMOOTH'); m.iterations = liso; m.factor = .5
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); globals().update(bm=guarda[0], M=guarda[1])
    if pregas:
        N = [v.normal.copy() for v in me.vertices]
        for v, n in zip(me.vertices, N): v.co += n * pregas(v.co, n)
    v = [bm.verts.new(M @ p.co) for p in me.vertices]; [face([v[i] for i in p.vertices], c) for p in me.polygons]
def gente(x, y, z, h, c, giro=0, braco=0): # figura em pé, h metros: estátuas de cornija, relevos e nichos
    with em(x, y, z, giro, h / 1.8):
        escultura(c, [('m', (0, -.1, .1), (0, -.09, .9), .13, .15), ('m', (0, .1, .1), (0, .09, .9), .13, .15), ('m', (0, 0, .85), (0, 0, 1.35), .17, .2), ('m', (0, -.2, 1.38), (0, .2, 1.38), .09, .09), ('e', (.02, 0, 1.66), (.1, .085, .13)), ('m', (0, 0, 1.4), (0, 0, 1.6), .06, .06), ('m', (0, .24, 1.38), (.12, .3, 1.1), .06, .05), ('m', (.12, .3, 1.1), (.24, .12, 1.15), .05, .04), ('m', (0, -.24, 1.38), (.1, -.34, 1.38 + .3 * (braco or -1)), .06, .05)], .045, lambda p, n: .018 * sin(math.atan2(p.y, p.x) * 11) * (p.z < 1.2), 2)
def cavalo(x, y, z, h, c, giro=0):
    with em(x, y, z, giro, h / 2.2): escultura(c, [('e', (0, 0, 1.25), (.75, .3, .34)), ('m', (.6, 0, 1.4), (1.0, 0, 2.0), .24, .15), ('m', (1.0, 0, 2.0), (1.35, 0, 1.8), .14, .09), ('m', (.5, -.17, 1.1), (.62, -.17, .55), .12, .07), ('m', (.62, -.17, .55), (.5, -.17, .05), .07, .06), ('m', (.5, .17, 1.1), (.85, .17, .8), .12, .07), ('m', (.85, .17, .8), (.75, .17, .4), .07, .06), *[t for s in (-.17, .17) for t in (('m', (-.55, s, 1.15), (-.7, s, .6), .15, .07), ('m', (-.7, s, .6), (-.6, s, .05), .07, .06))], ('m', (-.7, 0, 1.4), (-1.0, 0, .8), .08, .05)], .06, None, 3)
