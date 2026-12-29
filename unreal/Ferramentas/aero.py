"""blender -b --factory-startup -P Ferramentas/aero.py -- GRU JFK ... : aeroporto de verdade a partir de Dados/aero/<sigla>.json (OpenStreetMap)
-> Dados/gerado/aero/<sigla>.glb (pavimento, pintura, terminais, pontes de embarque, torre, hangares) e <sigla>.json (aviões estacionados, veículos, postes e a área que o terreno aplaina).
Metros a partir da cabeceira da pista principal: x leste, y norte, z 0 = asfalto da pista.
slot 'pista': UV0 = (través, ao longo), UV1 = (largura, comprimento). slot 'aero': UV0 = metros, UV1 = (tipo, sorteio)
tipos: 0 asfalto, 1 concreto, 2 amarelo, 3 vidro, 4 parede clara, 5 cobertura lisa, 6 cobertura metálica, 7 hangar, 8 aço branco, 9 lâmpada branca, 10 luz azul, 11 luz vermelha, 12 prédio comum, 13 concreto aparente, 14 aço colorido, 15 porta de hangar"""
import bpy, bmesh, json, math, os, random, re, sys
from mathutils import Vector as V, geometry as Ge
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *; from aero_estilo import ESTILO, TORRE
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); O = R + '/Dados/gerado/aero'; os.makedirs(O, exist_ok=True)
LISTA = {q[0]: q for q in json.load(open(R + '/Content/Dados/mapa/aeroportos.json', encoding='utf8'))['lista']}
PISTAS = {a[1]: a[9] for a in json.load(open(R + '/../Horizonte/app/data/airports.json', encoding='utf8')) if a[1]}

class Malha:
    def __init__(s): s.v, s.f, s.u, s.w, s.m = [], [], [], [], []
    def face(s, P, uv, w, m=0):
        k = len(s.v); s.v += P; s.f.append(tuple(range(k, k + len(P)))); s.u += uv; s.w += [w] * len(P); s.m.append(m)
    def caixa(s, c, ex, ey, ez, tipo, k, topo=None): # c = centro da base; ex, ey = meios-lados (vetores); ez = altura
        c, ex, ey = V(c), V(ex), V(ey); z = V((0, 0, ez)); q = [c - ex - ey, c + ex - ey, c + ex + ey, c - ex + ey]
        for i in range(4):
            a, b = q[i], q[(i + 1) % 4]; L = (b - a).length; s.face([a, b, b + z, a + z], [(0, a.z), (L, a.z), (L, a.z + ez), (0, a.z + ez)], (tipo, k))
        t = [p + z for p in q]; s.face(t, [(p.x, p.y) for p in t], (tipo if topo is None else topo, k)); s.face(q[::-1], [(p.x, p.y) for p in q[::-1]], (tipo, k))
    def tubo(s, a, b, ra, rb, n, tipo, k): # tronco de cone entre dois pontos
        a, b = V(a), V(b); e = (b - a).normalized(); x = e.orthogonal().normalized(); y = e.cross(x); L = (b - a).length; c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        for i in range(n):
            (c0, s0), (c1, s1) = c[i], c[i + 1]; p = [a + (x * c0 + y * s0) * ra, a + (x * c1 + y * s1) * ra, b + (x * c1 + y * s1) * rb, b + (x * c0 + y * s0) * rb]; u0, u1 = 2 * math.pi * max(ra, rb) * i / n, 2 * math.pi * max(ra, rb) * (i + 1) / n
            s.face(p, [(u0, a.z), (u1, a.z), (u1, a.z + L), (u0, a.z + L)], (tipo, k))
    def salva(s, f):
        s.v = [V((p.x, p.y, -1)) if abs(p.z) < 1e-6 else p for p in s.v] # as paredes entram no chão
        me = bpy.data.meshes.new('m'); me.from_pydata(s.v, [], s.f); u0, u1 = me.uv_layers.new(name='UV0'), me.uv_layers.new(name='UV1')
        u0.data.foreach_set('uv', [c for p in s.u for c in (p[0], 1 - p[1])]); u1.data.foreach_set('uv', [c for p in s.w for c in (p[0], 1 - p[1])]); me.polygons.foreach_set('material_index', s.m)
        for n in ('aero', 'pista'): me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free(); me.validate(); ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.ops.export_scene.gltf(filepath=f, use_selection=True, export_normals=True, export_apply=False); n = len(me.polygons); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return n

def area(P): return sum(a.x * b.y - b.x * a.y for a, b in zip(P, P[1:] + P[:1])) / 2
def limpa(P, eps=.4): # tira pontos repetidos e quase em linha; devolve no sentido anti-horário
    P = [V(p[:2]) for p in P]; P = P[:-1] if len(P) > 1 and (P[0] - P[-1]).length < .05 else P; Q = []
    for i, p in enumerate(P):
        if Q and (p - Q[-1]).length < .3: continue
        a, b = Q[-1] if Q else P[-1], P[(i + 1) % len(P)]; d = b - a
        if d.length > .01 and abs(d.x * (p.y - a.y) - d.y * (p.x - a.x)) / d.length < eps * .3 and (p - a).dot(d) > 0 and (b - p).dot(d) > 0: continue
        Q.append(p)
    return Q if len(Q) < 3 or area(Q) > 0 else Q[::-1]
def dentro(p, P):
    r = False
    for a, b in zip(P, P[1:] + P[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: r = not r
    return r
def perto(p, a, b): d = b - a; t = max(0, min(1, (p - a).dot(d) / max(d.length_squared, 1e-6))); return a + d * t
def beira(p, P): # ponto mais perto do contorno, distância e normal para fora
    m = None
    for a, b in zip(P, P[1:] + P[:1]):
        q = perto(p, a, b); d = (p - q).length
        if m is None or d < m[1]: e = (b - a).normalized(); m = (q, d, V((e.y, -e.x)))
    return m
def abre(P, o): # contorno alargado (beiral)
    Q = []; n = len(P)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; e, f = (b - a).normalized(), (c - b).normalized(); m = V((e.y, -e.x)) + V((f.y, -f.x)); m = m.normalized() if m.length > .05 else V((e.y, -e.x)); k = max(.45, m.dot(V((e.y, -e.x)))); Q.append(b + m * (o / k))
    return Q
def eixo(P): # direção do lado mais comprido
    d = {}
    for a, b in zip(P, P[1:] + P[:1]): t = round(math.degrees(math.atan2(b.y - a.y, b.x - a.x)) % 90 / 3) * 3 % 90; d[t] = d.get(t, 0) + (b - a).length
    t = math.radians(max(d, key=d.get)); return V((math.cos(t), math.sin(t)))

def coberta(M, P, fn, passo, tipo, k, esp=1.2, beiral=2.2): # cobertura de altura fn(x, y), fatiada para poder curvar, com testa e forro
    Q = abre(P, beiral); bm = bmesh.new(); v2, _, fc, *_ = Ge.delaunay_2d_cdt(Q, [], [list(range(len(Q)))], 1, .01); vs = [bm.verts.new((*p, 0)) for p in v2]
    for t in fc: bm.faces.new([vs[i] for i in t])
    e = eixo(P); n = V((-e.y, e.x))
    if passo:
        for d in (e, n):
            s = [p.dot(d) for p in Q]; a = math.floor(min(s) / passo) * passo + passo * .5
            while a < max(s): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(d.x * a, d.y * a, 0), plane_no=(d.x, d.y, 0)); a += passo
    Z = {v: fn(v.co.to_2d()) for v in bm.verts}
    for f in bm.faces:
        p = [v for v in f.verts]; p = p if f.normal.z > 0 else p[::-1]; uv = [(v.co.to_2d().dot(e), v.co.to_2d().dot(n)) for v in p]
        M.face([V((v.co.x, v.co.y, Z[v] + esp)) for v in p], uv, (tipo, k)); M.face([V((v.co.x, v.co.y, Z[v])) for v in p[::-1]], uv[::-1], (4, k))
    for b in bm.edges:
        if len(b.link_faces) == 1:
            p, q = b.verts; c = b.link_faces[0].calc_center_median(); d = q.co - p.co
            if d.x * (c.y - p.co.y) - d.y * (c.x - p.co.x) < 0: p, q = q, p
            L = d.length; M.face([V((*p.co.xy, Z[p])), V((*q.co.xy, Z[q])), V((*q.co.xy, Z[q] + esp)), V((*p.co.xy, Z[p] + esp))], [(0, 0), (L, 0), (L, esp), (0, esp)], (8, k))
    bm.free()
def paredes(M, P, z0, fn, tipo, k, passo=0): # parede que sobe até a cobertura
    s = 0
    for a, b in zip(P, P[1:] + P[:1]):
        L = (b - a).length; n = max(1, round(L / passo)) if passo else 1
        for i in range(n):
            p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n); zp, zq = fn(p), fn(q); M.face([V((*p, z0)), V((*q, z0)), V((*q, zq)), V((*p, zp))], [(s + L * i / n, z0), (s + L * (i + 1) / n, z0), (s + L * (i + 1) / n, zq), (s + L * i / n, zp)], (tipo, k))
        s += L
def forma(nome, P, H, A, la): # altura da cobertura em cada ponto
    e = eixo(P); n = V((-e.y, e.x)); s = [p.dot(n) for p in P]; me, lar = (min(s) + max(s)) / 2, max(1, (max(s) - min(s)) / 2); ds = [beira(p, P)[1] for p in [sum(P, V((0, 0))) / len(P)]]
    if nome == 'onda': return lambda p: H + A * (.5 + .5 * math.sin(p.dot(n) * 2 * math.pi / la))
    if nome == 'arcos': return lambda p: H + A * abs(math.sin(p.dot(e) * math.pi / la))
    if nome == 'dente': return lambda p: H + A * ((p.dot(e) / la) % 1)
    if nome == 'abobada': return lambda p: H + A * (1 - (1 - min(1, beira(p, P)[1] / la)) ** 2 if dentro(p, P) else 0)
    if nome == 'arco': return lambda p: H + A * max(0, 1 - ((p.dot(n) - me) / lar) ** 2)
    if nome == 'asa': return lambda p: H + A * min(1.3, abs((p.dot(n) - me) / lar)) ** 1.6
    return lambda p: H

def terminal(M, P, H, est, r):
    nome, A, la, parede, tipo = est; k = r.random(); fn = forma(nome, P, H, A, la); curva = nome != 'plano'; Ar = abs(area(P)); passo = 0 if not curva else max(4, min(la / 4, 14), math.sqrt(Ar / 2500)); paredes(M, P, 0, fn, parede, k, passo and max(passo, 5)); coberta(M, P, fn, passo, tipo, k, 1.2 + (H > 15) * .6, 3 if H > 11 else 1.2)
    e = eixo(P); n = V((-e.y, e.x))
    if curva: return
    s, t = [p.dot(e) for p in P], [p.dot(n) for p in P]; D = max(15, math.sqrt(Ar / 160)); a = min(s) + D / 2
    while a < max(s): # máquinas de ar, claraboias e dutos
        b = min(t) + D / 2
        while b < max(t):
            p = e * (a + r.uniform(-.2, .2) * D) + n * (b + r.uniform(-.2, .2) * D); b += D
            if not dentro(p, P) or beira(p, P)[1] < 6 or r.random() > .55: continue
            z = H + 1.2 + (H > 15) * .6; q = r.random(); lx, ly, h = (r.uniform(1.5, 3), r.uniform(1, 2), r.uniform(1.2, 2.4)) if q < .7 else (r.uniform(4, 7), .5, .6) if q < .85 else (r.uniform(3, 5), r.uniform(2, 3), .7); M.caixa((p.x, p.y, z), V((*e, 0)) * lx, V((*n, 0)) * ly, h, 8 if q < .85 else 3, r.random())
        a += D
def hangar(M, P, H, r):
    k = r.random(); s = forma('arco', P, H, H * .22, 1); paredes(M, P, 0, s, 7, k, 8); coberta(M, P, s, 7, 6, k, .5, .6); a, b = max(zip(P, P[1:] + P[:1]), key=lambda q: (q[1] - q[0]).length); d = (b - a).normalized(); n = V((d.y, -d.x)); L = (b - a).length * .8; c = (a + b) / 2 + n * .25; M.caixa((c.x, c.y, 0), V((*d, 0)) * L / 2, V((*n, 0)) * .2, H * .82, 15, k)
def torre(M, p, H, r):
    x, y = p; k = r.random(); ra = max(2.6, min(5.5, H * .055)); cab = max(4.2, min(8.5, ra * 1.7)); z = H - 9; M.tubo((x, y, 0), (x, y, z - 5), ra * 1.25, ra, 16, 13, k); M.tubo((x, y, z - 5), (x, y, z - 1), ra, cab * 1.05, 16, 4, k); M.tubo((x, y, z - 1), (x, y, z), cab * 1.2, cab * 1.2, 16, 8, k); M.tubo((x, y, z), (x, y, z + 4.2), cab * .92, cab * 1.12, 16, 3, .99); M.tubo((x, y, z + 4.2), (x, y, z + 5.2), cab * 1.25, cab * 1.2, 16, 8, k); M.tubo((x, y, z + 5.2), (x, y, z + 6), cab * 1.2, cab * .3, 16, 5, k); M.tubo((x, y, z + 6), (x, y, H + 3), .3, .08, 6, 14, .1); M.tubo((x, y, H + 3), (x, y, H + 3.7), .35, .35, 6, 11, 0); M.tubo((x + 2, y + 1, z + 6), (x + 2, y + 1, z + 7.5), 1, 1.3, 10, 4, k)
    M.tubo((x, y, z - 1), (x, y, z - .99), cab * 1.2, 0, 16, 8, k); M.tubo((x, y, 0), (x, y, 5), ra * 2.6, ra * 2.6, 16, 12, k); M.tubo((x, y, 5), (x, y, 5.6), ra * 2.7, 0, 16, 5, k)
def ponte(M, L, r): # L: do terminal ao avião
    k = r.random(); zs = [4.6 - .9 * i / max(1, len(L) - 1) for i in range(len(L))]; M.tubo((*L[0], 0), (*L[0], 8), 2.3, 2.3, 12, 4, k); M.tubo((*L[0], 8), (*L[0], 8.4), 2.6, 1.8, 12, 8, k)
    for i, (a, b) in enumerate(zip(L, L[1:])):
        d = b - a
        if d.length < 1: continue
        e = d.normalized(); n = V((-e.y, e.x)); u = d.length
        for lar, z0, h, t, a0, a1 in ((1.75, 0, 3.1, 4, 0, .62), (1.5, .15, 2.7, 8, .55, 1), (1.78, 1.2, 1.1, 3, .04, .58)): # dois túneis, um corre dentro do outro
            p, q = a + e * u * a0, a + e * u * a1; zp, zq = (zs[i] + (zs[i + 1] - zs[i]) * w + z0 for w in (a0, a1)); w = n * lar; c = [V((*(p - w), zp)), V((*(q - w), zq)), V((*(q + w), zq)), V((*(p + w), zp))]; t_ = [x + V((0, 0, h)) for x in c]; Lt = (q - p).length
            for i0, i1 in ((0, 1), (2, 3), (1, 2), (3, 0)): M.face([c[i0], c[i1], t_[i1], t_[i0]], [(0, 1), (Lt, 1), (Lt, 1 + h), (0, 1 + h)], (t, k))
            M.face(t_, [(0, 0), (Lt, 0), (Lt, 3), (0, 3)], (8, k)); M.face(c[::-1], [(0, 0), (Lt, 0), (Lt, 3), (0, 3)], (8, k))
    a, b = L[-2], L[-1]; e = (b - a).normalized(); n = V((-e.y, e.x)); p = b - e * 5; M.caixa((b.x, b.y, zs[-1] - .1), V((*e, 0)) * 1.9, V((*n, 0)) * 2.3, 3.4, 4, k)
    for s in (-1, 1): q = p + n * 2.2 * s; M.tubo((*q, .9), (*q, zs[-1] + 2), .22, .22, 8, 8, k); M.tubo((*(q - n * .3), .55), (*(q + n * .3), .55), .55, .55, 12, 0, k)
    M.caixa((p.x, p.y, .7), V((*n, 0)) * 2.5, V((*e, 0)) * .35, .5, 14, .15)

def marcos(M, nome, P, r): # prédios que têm forma própria; devolve True se fez
    c = sum(P, V((0, 0))) / len(P); Rm = max((p - c).length for p in P)
    if nome == 'twa': # quatro cascas de concreto que se tocam no centro, abertas para os lados, como um pássaro pousando
        e = eixo(P); a0 = math.atan2(e.y, e.x); N, K = 96, 14; g = []
        for j in range(K + 1):
            u = j / K; l = []
            for i in range(N): t = 2 * math.pi * i / N; lo = abs(math.cos(2 * t)); rr = Rm * (.40 + .60 * lo ** .8) * (1.12 if abs(math.cos(t)) > .7 else .78); l.append(V((c.x + math.cos(t + a0) * rr * u, c.y + math.sin(t + a0) * rr * u, 7 + 9.5 * lo ** 1.3 * math.sin(u * math.pi * .62) - 3.5 * (1 - lo) * u ** 2)))
            g.append(l)
        for j in range(K):
            for i in range(N):
                q = [g[j][i], g[j + 1][i], g[j + 1][(i + 1) % N], g[j][(i + 1) % N]]; q = q[:3] if j == 0 else q; uv = [(p.x, p.y) for p in q]; M.face([p + V((0, 0, .9)) for p in q], uv, (4, .97)); M.face(q[::-1], uv[::-1], (13, .5))
        for i in range(N): a, b = g[K][i], g[K][(i + 1) % N]; up = V((0, 0, .9)); M.face([a, b, b + up, a + up], [(0, 0), (2, 0), (2, 1), (0, 1)], (4, .97)); p, q = g[K - 3][i], g[K - 3][(i + 1) % N]; M.face([V((p.x, p.y, 0)), V((q.x, q.y, 0)), q, p], [(i * 2.6, 0), (i * 2.6 + 2.6, 0), (i * 2.6 + 2.6, q.z), (i * 2.6, p.z)], (3, .3))
        return True
    if nome == 'tema': # LAX Theme Building: disco suspenso por dois arcos cruzados
        M.tubo((*c, 0), (*c, 21), 5, 5, 24, 13, .4); M.tubo((*c, 18), (*c, 21), 8, 19, 48, 4, .97); M.tubo((*c, 21), (*c, 24.5), 18.5, 18.5, 48, 3, .99); M.tubo((*c, 24.5), (*c, 25.5), 20, 19, 48, 4, .97); M.tubo((*c, 25.5), (*c, 26.5), 19, 0, 48, 5, .5)
        for a in (.6, .6 + math.pi / 2):
            d = V((math.cos(a), math.sin(a))); q = [V((*(c + d * 52 * u), 41 * (1 - u * u))) for u in [i / 16 - 1 for i in range(33)]]
            for p, s in zip(q, q[1:]): M.tubo(p, s, 1.6, 1.6, 10, 4, .97)
        return True
    if nome == 'tambor': # CDG Terminal 1: anel de concreto com vazio no meio
        N = 72; ro, ri = Rm * .97, Rm * .42
        for z0, z1, rr in ((0, 6, .9), (6, 11, 1), (11, 16, .97), (16, 21, 1), (21, 27, .95), (27, 33, .98)): M.tubo((*c, z0), (*c, z1), ro * rr, ro * rr, N, 13 if int(z0) % 2 == 0 or z0 > 20 else 3, .4)
        M.tubo((*c, 33), (*c, 6), ri, ri, N, 3, .6)
        for i in range(N): a, b = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N; q = [V((c.x + math.cos(t) * s, c.y + math.sin(t) * s, 33)) for t, s in ((a, ri), (a, ro * .98), (b, ro * .98), (b, ri))]; M.face(q, [(p.x, p.y) for p in q], (5, .4))
        return True

def modelo(n): # aeroporto regional típico, para as pistas de que ainda não há traçado: origem no meio da pista, x ao longo dela, y para o lado do terminal
    r = random.Random(n); L = []; g = lambda P: [{'lat': y, 'lon': x} for x, y in P]; way = lambda P, **t: L.append({'type': 'way', 'id': len(L), 'tags': {k.replace('_', ':') if k == 'building_levels' else k: v for k, v in t.items()}, 'geometry': g(P)}); ret = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    w, pr = (100, 38) if n == 'GEN0' else (150, 46) if n == 'GEN1' else (210, 52); way([(-700, 180), (700, 180)], aeroway='taxiway')
    for x in (-700, -240, 240, 700): s = 1 if x > 0 else -1; way([(x + s * 20, 10), (x + s * 20, 60), (x, 130), (x, 180)], aeroway='taxiway')
    ap = w + 150; way(ret(-ap, 215, ap, 372), aeroway='apron'); way([(-ap + 25, 240), (ap - 25, 240)], aeroway='taxilane'); [way([(x, 180), (x, 240)], aeroway='taxiway') for x in (-w * .7, w * .7)]
    way([(-w, 388), (-w * .35, 388), (-w * .35, 380), (w * .35, 380), (w * .35, 388), (w, 388), (w, 388 + pr), (w * .4, 388 + pr), (w * .4, 400 + pr), (-w * .4, 400 + pr), (-w * .4, 388 + pr), (-w, 388 + pr), (-w, 388)], aeroway='terminal'); x = -w + 24
    while x < w - 10: L.append({'type': 'node', 'id': len(L), 'tags': {'aeroway': 'gate'}, 'lat': 388 if abs(x) > w * .35 else 380, 'lon': x}); x += 46
    for i in range(3): x = ap - 40 + i * 58; way(ret(x, 390, x + 46, 390 + r.choice((36, 42, 50))), aeroway='hangar')
    x = -ap - 60; way(ret(x, 388, x + 85, 388 + 42), building='warehouse', height='11'); way(ret(x - 60, 300, x - 18, 322), building='yes', height='7'); L.append({'type': 'node', 'id': len(L), 'tags': {'aeroway': 'control_tower', 'height': str(r.choice((26, 32, 38)))}, 'lat': 410, 'lon': -w - 40})
    for i in range(7): x = r.uniform(-ap, ap); y = 520 + r.uniform(0, 60); way(ret(x, y, x + r.uniform(12, 34), y + r.uniform(10, 20)), building='yes')
    for i in range(6): L.append({'type': 'node', 'id': len(L), 'tags': {'aeroway': 'parking_position'}, 'lat': 268, 'lon': -ap + 35 + i * (2 * ap - 70) / 5})
    return L
def faz(sig):
    gen = sig.startswith('GEN'); J = modelo(sig) if gen else json.load(open(f'{R}/Dados/aero/{sig}.json', encoding='utf8'))['elements']; r = random.Random(sig); M = Malha(); PQ = PISTAS.get(sig, []); W = (lambda la, lo: V((lo, la))) if gen else lambda la, lo: V(xy(la, lo))
    if gen: O0, F0 = V((0, 0)), V((1, 0))
    elif sig in LISTA: q = LISTA[sig]; O0, F0 = V(q[3:5]), V(q[5:7])
    else: d = json.load(open(R + '/Content/Dados/mapa/pistas.json', encoding='utf8'))['pistas'][sig == 'SDU']; O0 = V(d['ini']); F0 = O0 + V(d['dir']) * d['L']
    T = lambda g: [W(p['lat'], p['lon']) - O0 for p in g if p]; F0 = F0 - O0
    pistas = [(W(p[2], p[3]) - O0, W(p[4], p[5]) - O0, p[6] or 45) for p in PQ]; pistas = [p for p in pistas if (p[1] - p[0]).length > 400] or [(V((0, 0)), F0, 45)]; pistas = [(V((-1500, 0)), V((1500, 0)), 45)] if gen else pistas; eixoP = lambda p: min((p - perto(p, a, b)).length - w / 2 for a, b, w in pistas)
    lo_, fa, tipoF, linhas, term, hang, ger, tor, pon, gat, vag, cob = 0, [], [], [], [], [], [], [], [], [], [], []; buracos = []
    for e in J:
        t = e.get('tags', {}); a = t.get('aeroway'); g = e.get('geometry')
        if e['type'] == 'node':
            p = W(e['lat'], e['lon']) - O0
            if a in ('gate',): gat.append(p)
            elif a == 'parking_position': vag.append((p, None))
            elif a in ('tower', 'control_tower') or t.get('man_made') == 'tower': tor.append((p, t))
            continue
        an = [T(g)] if g else []
        if e['type'] == 'relation': # costura os pedaços do contorno de fora
            ab = [T(m['geometry']) for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')]; buracos += [limpa(T(m['geometry'])) for m in e.get('members', []) if m.get('role') == 'inner' and m.get('geometry') and a == 'apron']; an = []
            while ab:
                c = ab.pop()
                while (c[0] - c[-1]).length > .5:
                    i = next((i for i, q in enumerate(ab) if min((q[0] - c[-1]).length, (q[-1] - c[-1]).length) < .5), None)
                    if i is None: break
                    q = ab.pop(i); c += q[1:] if (q[0] - c[-1]).length < .5 else q[::-1][1:]
                an.append(c)
        for P in an:
            if len(P) < 2: continue
            if a in ('taxiway', 'taxilane'): linhas.append((P, a, float(re.sub(r'[^\d.]', '', t.get('width', '')) or 0)))
            elif a == 'jet_bridge': pon.append(P)
            elif a == 'parking_position': vag.append((P[-1], (P[-1] - P[-2]).normalized() if (P[-1] - P[-2]).length > .1 else None))
            elif len(P) > 3 and (P[0] - P[-1]).length < .6:
                P = limpa(P)
                if len(P) < 3 or abs(area(P)) < 25: continue
                lv = re.sub(r'[^\d.].*', '', t.get('building:levels', '')); h = re.sub(r'[^\d.].*', '', t.get('height', '')); H = float(h) if h else float(lv) * 4.3 + 1.5 if lv else 0; b = t.get('building', ''); n = t.get('name', '')
                if a == 'apron': fa.append(P)
                elif a in ('tower', 'control_tower') or t.get('man_made') == 'tower': tor.append((sum(P, V((0, 0))) / len(P), t))
                elif a == 'hangar' or b == 'hangar': hang.append((P, H))
                elif b == 'roof': cob.append((P, H))
                elif a == 'terminal' and not re.search('carg|teca|freight|logíst|aviação geral|general av', n.lower()) and b != 'warehouse' or b in ('transportation', 'terminal'): term.append((P, H, n))
                elif b and b != 'no' or a == 'terminal': ger.append((P, H, b, n))
    # ---- pavimento: união de pátios e pistas de táxi numa superfície só
    verts, faces, tp = [], [], []
    def poe(P, t): faces.append(list(range(len(verts), len(verts) + len(P)))); verts.extend(P); tp.append(t)
    for P in fa + [abre(P, 14) for P, *_ in term if abs(area(P)) > 1500]: poe(P, 1) # calçada de concreto em volta do terminal
    for P, a, w in linhas:
        w = (w if 7 < w < 60 else 23 if a == 'taxiway' else 16) / 2; Q = [P[0]]
        for p in P[1:]:
            if (p - Q[-1]).length > 1.2: Q.append(p)
        if len(Q) < 2: continue
        e = [(b - c).normalized() for c, b in zip(Q, Q[1:])]; Q[0] = Q[0] - e[0] * w * .5; Q[-1] = Q[-1] + e[-1] * w * .5; no = [V((-d.y, d.x)) for d in e]; m = [no[0]] + [((a1 + b1).normalized() if (a1 + b1).length > .2 else a1) for a1, b1 in zip(no, no[1:])] + [no[-1]]; m = [q / max(.6, q.dot(no[min(i, len(no) - 1)])) for i, q in enumerate(m)]
        for i in range(len(Q) - 1):
            q = [Q[i] - m[i] * w, Q[i + 1] - m[i + 1] * w, Q[i + 1] + m[i + 1] * w, Q[i] + m[i] * w]
            if area(q) > 1: poe(q, 0)
        z = .03; L = 0
        for i in range(len(Q) - 1): # linha amarela do eixo
            p, q = Q[i], Q[i + 1]; o, o2 = m[i] * .22, m[i + 1] * .22; l = (q - p).length
            if min(eixoP(p), eixoP(q)) > -3: M.face([V((*(p - o), z)), V((*(q - o2), z)), V((*(q + o2), z)), V((*(p + o), z))], [(0, L), (0, L + l), (.3, L + l), (.3, L)], (2, 0))
            L += l
    asf = 0
    if faces:
        v, ed, fc, _, _, of = Ge.delaunay_2d_cdt(verts, [], faces, 1, .02); lado = {}
        for t, o in zip(fc, of):
            if not o: continue
            c = sum((v[i] for i in t), V((0, 0))) / len(t); o = [i for i in o if dentro(c, [verts[k] for k in faces[i]])]; con = any(tp[i] == 1 for i in o)
            if not o: continue # anel de táxi fechado: o Blender preenche o miolo
            if con and all(tp[i] == 1 for i in o) and any(dentro(c, b) for b in buracos): continue
            t = list(t) if area([v[i] for i in t]) > 0 else list(t)[::-1]; M.face([V((*v[i], -.06)) for i in t], [tuple(v[i]) for i in t], (1 if con else 0, 0)); asf += abs(area([v[i] for i in t]))
            for i in range(len(t)): a, b = t[i], t[(i + 1) % len(t)]; lado[(a, b)] = lado.get((a, b), 0) + 1
        sobra = 0
        for (a, b) in lado: # beira do pavimento: faixa dupla e luz azul
            if (b, a) in lado: continue
            p, q = v[a], v[b]; d = q - p; L = d.length
            if L < .5 or min(eixoP(p), eixoP(q), eixoP((p + q) / 2)) < 4: continue
            e = d / L; n = V((-e.y, e.x))
            for o in (.7, 1.15): s, u = p + n * o, q + n * o; M.face([V((*s, .02)), V((*u, .02)), V((*(u + n * .2), .02)), V((*(s + n * .2), .02))], [(0, 0), (L, 0), (L, .2), (0, .2)], (2, 0))
            sobra += L
            while sobra > 45: sobra -= 45; s = p + e * max(0, L - sobra) - n * .8; M.caixa((s.x, s.y, 0), (.14, 0, 0), (0, .14, 0), .38, 10, 0)
    for a, b, w in pistas: # a principal também é desenhada pelo jogo
        if gen or min((a - V((0, 0))).length + (b - F0).length, (b - V((0, 0))).length + (a - F0).length) < 60: continue
        d = b - a; L = d.length; e = d / L; n = V((e.y, -e.x)) * w / 2; c = -.01; M.face([V((*(a - n), c)), V((*(a + n), c)), V((*(b + n), c)), V((*(b - n), c))], [(-w / 2, 0), (w / 2, 0), (w / 2, L), (-w / 2, L)], (w, L), 1)
    # ---- prédios
    est = ESTILO.get(sig, []); noT = lambda P: any(dentro(sum(P, V((0, 0))) / len(P), Q) and abs(area(Q)) > abs(area(P)) * 1.05 for Q, *_ in term)
    def gosto(n, A):
        for pad, H, *resto in est:
            if re.search(pad, n, re.I): return H, resto
        return (19 if A > 25000 else 14 if A > 6000 else 9), ['plano', 0, 0, 3 if A > 1500 else 12, 5]
    feitos = []
    for P, H, n in sorted(term, key=lambda q: -abs(area(q[0]))):
        if any(abs(abs(area(Q)) - abs(area(P))) < 5 and (Q[0] - P[0]).length < 60 for Q in feitos) or noT(P): continue
        feitos.append(P); Hg, g = gosto(n, abs(area(P)))
        if len(g) == 1: marcos(M, g[0], P, r) # forma própria
        else: terminal(M, P, H if 5 < H < 60 and not any(re.search(p[0], n, re.I) for p in est if p[0]) else Hg, g, r)
    for P, H, b, n in ger:
        if noT(P): continue
        m = next((q for q in est if len(q) == 3 and re.search(q[0], n, re.I)), None)
        if m: marcos(M, m[2], P, r); continue
        A = abs(area(P)); H = H or (11 if b in ('warehouse', 'industrial') or A > 5000 else 4.5 + min(9, A / 160) * r.uniform(.6, 1.1)); k = r.random(); paredes(M, P, 0, lambda p: H, 7 if b in ('warehouse', 'industrial') or A > 6000 else 12, k); coberta(M, P, lambda p: H, 0, 6 if A > 5000 else 5, k, .5, .3)
        feitos.append(P)
    for P, H in hang:
        if len(P) > 12: H = H or 12; k = r.random(); paredes(M, P, 0, lambda p: H, 7, k); coberta(M, P, lambda p: H, 0, 6, k, .5, .3)
        else: s = [p.dot(V((-eixo(P).y, eixo(P).x))) for p in P]; hangar(M, P, H or max(6.5, min(26, (max(s) - min(s)) * .3)), r)
        feitos.append(P)
    for P, H in cob:
        H = min(H or 6, 14); coberta(M, P, lambda p: H, 0, 6, .5, .5, 0); s = 0
        for a, b in zip(P, P[1:] + P[:1]):
            n = max(1, round((b - a).length / 12))
            for i in range(n): p = a.lerp(b, i / n); M.tubo((*p, 0), (*p, H), .25, .25, 8, 8, .5)
    grande = max(term, key=lambda q: abs(area(q[0])))[0] if term else None
    if not tor and grande: # sem torre no mapa: do lado de terra do maior terminal
        p, _, n = max((beira(q, grande) for q in [a.lerp(b, .5) for a, b in zip(grande, grande[1:] + grande[:1])]), key=lambda q: eixoP(q[0])); p = p + n * 45
        if eixoP(p) > 120: tor.append((p, {}))
    ts = []
    for p, t in tor:
        h = re.sub(r'[^\d.].*', '', t.get('height', '')); h = float(h) if h else 0
        if eixoP(p) > 40 and all((p - q).length > 60 for q in ts): ts.append(p); torre(M, p, h if 12 < h < 150 else TORRE.get(sig, 45 if len(pistas) > 1 or asf > 5e5 else 28) * (1 if len(ts) == 1 else .6), r)
    # ---- pontes de embarque e aviões parados
    av = []; livre = lambda p, w: all((p - q).length > (w + u) / 2 + 5 for q, _, _, u in av) and eixoP(p) > 75 and all(not dentro(p, Q) and beira(p, Q)[1] > w * .30 for Q in feitos if (Q[0] - p).length < 900)
    GR = [(P, abs(area(P))) for P, _, _ in term if abs(area(P)) > 1500]; perto_t = lambda p: min(((*beira(p, P), P) for P, _ in GR), key=lambda q: q[1]) if GR else None
    B = []
    for P in pon:
        q = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > .5]
        if len(q) < 2 or not GR: continue
        if perto_t(q[0])[1] > perto_t(q[-1])[1]: q = q[::-1]
        B.append(q)
    if len(B) < 4 and GR: # o mapa só tem os portões: uma ponte em cada
        for p in gat:
            q, d, n, P = perto_t(p)
            if d > 45 or eixoP(q) < 110 or any((q - b[0]).length < 40 for b in B) or any(dentro(q + n * s, Q) for s in (12, 30, 55) for Q in feitos): continue
            t = V((-n.y, n.x)); B.append([q, q + n * 12 + t * 3, q + n * 24 + t * 9])
    B = B[:160]; [ponte(M, b, r) for b in B]
    KIT = ((0, 36, 16.4, 5), (1, 65, 33, 6.5), (2, 35, 20.1, 4.6), (3, 27, 12.4, 2.5)) # a320, b777, e195, atr: envergadura, do nariz ao centro, porta atrás do nariz
    for b in B: # a porta dianteira esquerda encosta na ponte
        if r.random() > .72: continue
        q, d, n, P = perto_t(b[-1]); e = -n; grd = r.random() < .3; tpv = KIT[1] if grd else KIT[0] if r.random() < .75 else KIT[2]; esq = V((-e.y, e.x)); c = b[-1] - esq * (4.6 if grd else 3.7) - e * (tpv[2] - tpv[3])
        if livre(c, tpv[1]): av.append((c, math.atan2(e.y, e.x), tpv[0], tpv[1]))
    r.shuffle(vag)
    for p, e in vag:
        if r.random() > .55 or len(av) > 110: continue
        t = perto_t(p); tpv = KIT[1] if asf > 1.2e6 and r.random() < .2 else KIT[0] if r.random() < .6 else KIT[2] if r.random() < .7 else KIT[3]
        if e is None: e = -t[2] if t and t[1] < 120 else None
        if e is None: a, b, w = min(pistas, key=lambda q: (p - perto(p, q[0], q[1])).length); f = (b - a).normalized(); e = V((-f.y, f.x)) * (1 if r.random() < .5 else -1)
        c = p - e * (tpv[2] - 5)
        if livre(c, tpv[1]): av.append((c, math.atan2(e.y, e.x), tpv[0], tpv[1]))
    ins = [[k, round(p.x, 1), round(p.y, 1), round(math.degrees(a), 1)] for p, a, k, _ in av]
    for p, a, k, w in av: # carrinhos, escada e caminhão em volta de cada avião
        e = V((math.cos(a), math.sin(a))); n = V((-e.y, e.x))
        for kk, x, y, g in ((4, 12, -8, 90), (5, -4, -9, 20), (6, 3, -11, 0)):
            if r.random() < .6: q = p + e * x * (1 + .5 * (k == 1)) + n * y; ins.append([kk, round(q.x, 1), round(q.y, 1), round(math.degrees(a) + g + r.uniform(-15, 15), 1)])
    ma = []
    for P, _ in GR: # mastros de luz no pátio
        for a, b in zip(P, P[1:] + P[:1]):
            L = (b - a).length; e = (b - a).normalized(); n = V((e.y, -e.x))
            for i in range(int(L // 90) + (L > 40)):
                p = a + e * (i + .5) * L / (int(L // 90) + 1) + n * 9
                if all((p - q).length > 70 for q in ma) and not any(dentro(p, Q) for Q in feitos) and all((p - q[0]).length > q[3] / 2 + 2 for q in av) and all((p - s).length > 6 for q in B for s in q): ma.append(p); ins.append([7, round(p.x, 1), round(p.y, 1), round(math.degrees(math.atan2(n.y, n.x)), 1)])
    # ---- onde o terreno fica plano: ao longo das pistas, dos táxis e dos pátios
    G = {};
    for P in [[a.lerp(b, i / 20) for i in range(21)] for a, b, _ in pistas] + [P for P, _, _ in linhas] + fa + feitos:
        for p in P: G.setdefault((round(p.x / 500), round(p.y / 500)), 0)
    lin = {}
    for x, y in G: lin.setdefault(y, []).append(x)
    plano = [] # faixas de leste a oeste, uma por linha da grade
    for y, xs in lin.items():
        xs.sort(); i = xs[0]; f = i
        for x in xs[1:] + [None]:
            if x is None or x > f + 1: plano.append([i * 500, y * 500, f * 500, y * 500]); i = x
            f = x
    n = M.salva(f'{O}/{sig}.glb'); json.dump({'ins': ins, 'plano': plano}, open(f'{O}/{sig}.json', 'w'))
    print('HZ', sig, n, 'faces;', len(pistas), 'pistas', len(linhas), 'táxis', len(feitos), 'prédios', len(B), 'pontes', len(av), 'aviões', len(ts), 'torres', len(plano), 'planos', round(asf / 1e4), 'ha', flush=True); assert n > 20
def junta(): # Content/Dados/mapa/aero.json, lido pelo jogo: cada aeroporto com o chão plano, as partes e a malha; quem não tem traçado usa um dos modelos, do lado da pista em que fica o centro do aeroporto
    D = {f[:-5]: json.load(open(f'{O}/{f}')) for f in os.listdir(O) if f.endswith('.json')}; G = [D.pop(f'GEN{i}') for i in range(3)]; REF = {a[1]: V(xy(a[5], a[6])) for a in json.load(open(R + '/../Horizonte/app/data/airports.json', encoding='utf8')) if a[1]}; S = {'GEN': [g['ins'] for g in G]}
    for s, q in LISTA.items():
        if s in D: S[s] = D[s]; continue
        a, b = V(q[3:5]), V(q[5:7]); e = (b - a).normalized(); n = V((-e.y, e.x)); m = (b - a) / 2; k = (0 if (b - a).length < 2200 else 1 if (b - a).length < 3000 else 2)
        if (REF.get(s, a + m) - a - m).dot(n) < 0: e, n = -e, -n # gira meia volta: o terminal passa para o outro lado
        T = lambda x, y: [round(c, 1) for c in m + e * x + n * y]; S[s] = {'gen': k, 'em': [*T(0, 0), round(math.degrees(math.atan2(e.y, e.x)), 2)], 'plano': [T(p[0], p[1]) + T(p[2], p[3]) for p in G[k]['plano']]}
    json.dump(S, open(R + '/Content/Dados/mapa/aero.json', 'w'), separators=(',', ':')); print('HZ junta', len(D), 'com traçado próprio,', len(S) - 1 - len(D), 'com modelo', flush=True)
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for s in sys.argv[sys.argv.index('--') + 1:]:
        try: faz(s)
        except Exception as e: import traceback; print('HZ ERRO', s, e, flush=True); traceback.print_exc()
    junta()
