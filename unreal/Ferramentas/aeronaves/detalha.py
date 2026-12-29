# blender -b --factory-startup -P detalha.py -- id [id ...]   Dados/aeronaves/<id>.* -> Dados/gerado/aeronaves/<id>/*.glb
# UV0 pintura; UV1 = (sombra de contato, desgaste de aresta); UV2 = (r, g); UV3 = (b, rugosidade/2 + 0.5 se metal)
import bpy, bmesh, sys, os, json, math, time, zlib, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'Dados')); IDS = sys.argv[sys.argv.index('--') + 1:]
SLOT = ['pintura', 'pecas', 'vidro', 'luz']; LISOS = {'cub', 'bis14', 'ask21', 'as33'}; FICCAO = {'darkstar', 'batwing', 'quinjet', 'xwing', 'falcon', 'fantasticar', 'lobo'}; HELI = {'h125', 'r44', 'uh60', 'ch47'}
slot = lambda m: 0 if m == 'paint' else 2 if m in ('glass', 'gold') else 3 if m in ('lamp', 'blue', 'redglow') else 1
def malha(nome, V, F, uv, mats, attr):
    me = bpy.data.meshes.new(nome); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); n = len(F); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
    for s in SLOT: me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    me.materials.append(bpy.data.materials.get('aresta') or bpy.data.materials.new('aresta')); me.polygons.foreach_set('material_index', mats.astype(np.int32)); 
    for k, a in {'UVMap': uv, **attr}.items(): me.uv_layers.new(name=k).data.foreach_set('uv', a.astype(np.float32).ravel())
    ob = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(ob); return ob
def le(id):
    j = json.load(open(f'{R}/aeronaves/{id}.json', encoding='utf8')); b = np.fromfile(f'{R}/aeronaves/{id}.bin', np.float32); o = 0; G = {}
    for p in j['partes']:
        n = p['n']; a = b[o:o + n * 3].reshape(-1, 3); N = b[o + n * 3:o + n * 6].reshape(-1, 3); uv = b[o + n * 6:o + n * 8].reshape(-1, 2).copy(); o += n * 9; uv[:, 1] = 1 - uv[:, 1]
        V = np.stack([-a[:, 2], -a[:, 0], a[:, 1]], 1); N = np.stack([-N[:, 2], -N[:, 0], N[:, 1]], 1) # jogo -> Blender: nariz +X, asa esquerda +Y, cima +Z
        t = V.reshape(-1, 3, 3); fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); area = np.linalg.norm(fn, axis=1); vira = (fn * N.reshape(-1, 3, 3).sum(1)).sum(1) < 0; F = np.arange(n).reshape(-1, 3); F[vira] = F[vira][:, [0, 2, 1]]; F = F[area > 1e-9]
        if p['mat'] == 'paint': # tampas coladas entre dois pedaços de asa ficam por dentro e mancham a luz
            _, k, c = np.unique(np.sort(np.unique(np.round(V / 1e-3).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)[F], axis=1), axis=0, return_inverse=True, return_counts=True); dentro = c[k.ravel()] > 1; dentro.any() and print('HZ tampas', id, int(dentro.sum()), 'de', len(F)); F = F[~dentro]
        G.setdefault(p['g'], []).append((V, F, uv, slot(p['mat']), p, N)); 
    assert o == len(b), id; return j, G
PASSO = .16
def curva(P, N, U, Q, tol):
    """Triângulos PN: divide só as arestas onde a corda se afasta da curva dada pelas normais. Aresta viva ou solta fica reta, igual dos dois lados."""
    for vez in range(6):
        n = len(P); _, v = np.unique(np.round(P.reshape(-1, 3) / 3e-4).astype(np.int64), axis=0, return_inverse=True); v = v.reshape(-1, 3); a = v.ravel(); b = v[:, [1, 2, 0]].ravel(); na, nb = N.reshape(-1, 3), N[:, [1, 2, 0]].reshape(-1, 3); pa, pb = P.reshape(-1, 3), P[:, [1, 2, 0]].reshape(-1, 3)
        t = a > b; lo, hi = np.where(t, b, a), np.where(t, a, b); nl, nh = np.where(t[:, None], nb, na), np.where(t[:, None], na, nb); pl, ph = np.where(t[:, None], pb, pa), np.where(t[:, None], pa, pb); _, e, c = np.unique(lo * (v.max() + 1) + hi, return_inverse=True, return_counts=True); e = e.ravel(); m = len(c)
        sl, sh = [np.stack([np.bincount(e, x[:, i], m) for i in range(3)], 1) / c[:, None] for x in (nl, nh)]; bom = (c == 2) & (np.linalg.norm(sl, axis=1) > .997) & (np.linalg.norm(sh, axis=1) > .997); A = np.zeros((m, 3)); B = A.copy(); A[e] = pl; B[e] = ph; d = B - A
        o = -((d * sl).sum(1)[:, None] * sl - (d * sh).sum(1)[:, None] * sh) / 8; l = np.linalg.norm(o, axis=1); k = np.minimum(1, .09 * np.linalg.norm(d, axis=1) / np.maximum(l, 1e-9)); o *= k[:, None]; giro = np.degrees(np.arccos(np.clip((sl * sh).sum(1) / np.maximum(np.linalg.norm(sl, axis=1) * np.linalg.norm(sh, axis=1), 1e-9), -1, 1))); div = bom & ((l > tol) & (vez < 3) | (giro > .2) & (np.linalg.norm(d, axis=1) > PASSO)) # face grande quase plana faz sombra em dente com sol rasante
        if not div.any(): break
        mp = ((A + B) / 2 + o)[e].reshape(-1, 3, 3); mn = na + nb; mn = (mn / np.maximum(np.linalg.norm(mn, axis=1), 1e-9)[:, None]).reshape(-1, 3, 3); mu = (U + U[:, [1, 2, 0]]) / 2; s = div[e].reshape(-1, 3); out = [[], [], [], []]
        for bits in range(8):
            w = np.nonzero((s == [bits & 1 > 0, bits & 2 > 0, bits & 4 > 0]).all(1))[0]
            if not len(w): continue
            X = [np.concatenate([p[w], q[w]], 1) for p, q in ((P, mp), (N, mn), (U, mu))]; k = [i for i in range(3) if bits >> i & 1] # vértices 0..2, meios 3..5 (3 = entre 0 e 1)
            if not k: T = [(0, 1, 2)]
            elif len(k) == 3: T = [(0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5)]
            elif len(k) == 1: i = k[0]; T = [(i, 3 + i, (i + 2) % 3), (3 + i, (i + 1) % 3, (i + 2) % 3)]
            else: i = next(i for i in range(3) if i not in k); j1, j2 = (i + 1) % 3, (i + 2) % 3; T = [(i, j1, 3 + j1), (i, 3 + j1, 3 + j2), (3 + j1, j2, 3 + j2)]
            for t in T: [out[z].append(x[:, list(t)]) for z, x in enumerate(X)]; out[3].append(Q[w])
        P, N, U, Q = [np.concatenate(x) for x in out]
    return P, N, U, Q
def monta(nome, L, tol):
    P, N, U, Q = curva(*[np.concatenate(x) for x in zip(*[(v[f], nn[f], uv[f], np.full(len(f), i)) for i, (v, f, uv, s, p, nn) in enumerate(L)])], tol); L = [(P[Q == i].reshape(-1, 3), np.arange((Q == i).sum() * 3).reshape(-1, 3), U[Q == i].reshape(-1, 2), s, p) for i, (_, _, _, s, p, _) in enumerate(L)]
    V = []; F = []; U = []; M = []; C = []; D = []; k = 0
    for v, f, uv, s, p in L:
        V.append(v); F.append(f + k); U.append(uv[f.ravel()]); M.append(np.full(len(f), s)); c = p['cor']; q = len(f) * 3; C.append(np.tile([c[0], c[1]], (q, 1))); D.append(np.tile([c[2], min(p['rug'], .98) / 2 + (.5 if p['met'] > .5 else 0)], (q, 1))); k += len(v)
    U = np.concatenate(U); return malha(nome, np.concatenate(V), np.concatenate(F), U, np.concatenate(M), {'sombra': np.ones_like(U), 'corA': np.concatenate(C), 'corB': np.concatenate(D)})
def modif(ob, **k):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    for n, o in k.items():
        m = ob.modifiers.new(n, o.pop('t')); [setattr(m, a, v) for a, v in o.items()]; bpy.ops.object.modifier_apply(modifier=m.name)
def solda(ob, d=2e-4):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4); bm.to_mesh(ob.data); bm.free()
def chanfra(ob, w):
    modif(ob, ch=dict(t='BEVEL', width=w, segments=2, limit_method='ANGLE', angle_limit=math.radians(48), use_clamp_overlap=True, material=4, loop_slide=False, harden_normals=False))
    me = ob.data; n = len(me.polygons); mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi); are = mi == 4
    if are.any(): # a faixa do chanfro herda o material da vizinha e fica marcada como gasta
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); pend = [f for f in bm.faces if f.material_index == 4]
        for _ in range(4):
            r = []
            for f in pend:
                q = [g.material_index for e in f.edges for g in e.link_faces if g.material_index != 4]; (r.append(f) if not q else setattr(f, 'material_index', max(set(q), key=q.count)))
            pend = r
        for f in pend: f.material_index = 1
        bm.to_mesh(me); bm.free()
    at = me.attributes.new('gasto', 'FLOAT', 'FACE'); at.data.foreach_set('value', are.astype(np.float32))
def superficie(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 0], context='FACES'); bmesh.ops.triangulate(bm, faces=bm.faces); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv['UVMap']; A = np.array([f.calc_area() for f in bm.faces]); return bm, uv, A, BVHTree.FromBMesh(bm)
def acessorios(id, ob, j, liso, soltos):
    """Chapas de acesso, parafusos, grelhas e antenas pousados na curva real do casco."""
    bm, uv, A, T = superficie(ob); rng = np.random.default_rng(zlib.crc32(id.encode())); L = j['bmax'][2] - j['bmin'][2]
    if not len(A): bm.free(); return
    acab = j['acab']; out = bmesh.new(); O = [out.loops.layers.uv.new(n) for n in ('UVMap', 'sombra', 'corA', 'corB')]; esc = min(1.5, max(.55, L / 22)); aco = ((1, .35), (.23, .25), (.27, .5 + .2)); pin = ((1, 1), (.5, .5), (.5, .5))
    def bary(co, i):
        f = bm.faces[i]; a, b, c = [l.vert.co for l in f.loops]; u = [l[uv].uv for l in f.loops]; v0, v1, v2 = b - a, c - a, co - a; d = v0.dot(v0) * v1.dot(v1) - v0.dot(v1) ** 2 or 1e-9; y = (v1.dot(v1) * v2.dot(v0) - v0.dot(v1) * v2.dot(v1)) / d; z = (v0.dot(v0) * v2.dot(v1) - v0.dot(v1) * v2.dot(v0)) / d; y = min(max(y, 0), 1); z = min(max(z, 0), 1); return u[0] * (1 - y - z) + u[1] * y + u[2] * z
    def face(vs, us, s, cor, gasto=0):
        try: f = out.faces.new(vs)
        except ValueError: return
        f.material_index = s
        for l, w in zip(f.loops, us): l[O[0]].uv = w; l[O[1]].uv = (1, gasto); l[O[2]].uv = cor[1]; l[O[3]].uv = cor[2]
    def quadro(co, n):
        x = Vector((1, 0, 0)); x = (x - n * x.dot(n)); 
        if x.length < .2: return None
        x.normalize(); return x, n.cross(x)
    def pousa(co, n, x, y, w, h, alt, nx=6, ny=4, rai=.25):
        g = []
        for a in range(nx + 1):
            for b in range(ny + 1):
                u, v = a / nx * 2 - 1, b / ny * 2 - 1; r = rai * min(w, h); X, Y = u * w / 2, v * h / 2; cx, cy = max(abs(X) - (w / 2 - r), 0), max(abs(Y) - (h / 2 - r), 0); q = math.hypot(cx, cy)
                if q > r: X -= math.copysign(cx * (1 - r / q), X); Y -= math.copysign(cy * (1 - r / q), Y)
                p = co + x * X + y * Y; hit = T.ray_cast(p + n * .12 * esc, -n, .24 * esc)
                if hit[0] is None or hit[1].dot(n) < .86 or abs((hit[0] - co).dot(n + hit[1])) > .008: return None # degrau ou articulação no meio
                g.append((hit[0], hit[1], hit[2]))
        return g
    def chapa(co, n, w, h, alt, paraf=True):
        q = quadro(co, n)
        if not q: return False
        x, y = q; nx, ny = 6, 4; g = pousa(co, n, x, y, w, h, alt, nx, ny)
        if not g: return False
        U = [bary(c, i) for c, _, i in g]; 
        if max((a - U[0]).length for a in U) > .25: return False
        top = [out.verts.new(c + m * alt) for c, m, _ in g]; ix = lambda a, b: a * (ny + 1) + b
        for a in range(nx):
            for b in range(ny): k = [ix(a, b), ix(a + 1, b), ix(a + 1, b + 1), ix(a, b + 1)]; face([top[i] for i in k], [U[i] for i in k], 0, pin)
        borda = [ix(a, 0) for a in range(nx)] + [ix(nx, b) for b in range(ny)] + [ix(a, ny) for a in range(nx, 0, -1)] + [ix(0, b) for b in range(ny, 0, -1)]; base = {i: out.verts.new(g[i][0] - g[i][1] * .004) for i in borda}
        for a, b in zip(borda, borda[1:] + borda[:1]): face([base[a], base[b], top[b], top[a]], [U[a], U[b], U[b], U[a]], 0, pin, 1)
        if paraf:
            for i in borda[::1]:
                c, m, _ = g[i]; c = c + (co - c) * .1 + m * (alt + .0008); r = .0065 * esc; a, b = quadro(c, m) or (x, y); vs = [out.verts.new(c + (a * math.cos(t) + b * math.sin(t)) * r + m * 0) for t in [k * math.pi / 3 for k in range(6)]]; tp = out.verts.new(c + m * r * .4)
                for k in range(6): face([vs[k], vs[(k + 1) % 6], tp], [(0, 0)] * 3, 1, aco)
        return True
    def grelha(co, n, w, h):
        q = quadro(co, n)
        fundo = T.ray_cast(co - n * .02, -n)
        if fundo[0] is None or fundo[3] < .35: return False # deriva e asa finas não têm por onde respirar
        if not q or not chapa(co, n, w * 1.25, h * 1.35, .004 * esc): return False
        x, y = q; N = 7; esc_ = ((1, .3), (.02, .02), (.022, .35))
        for k in range(N):
            c = co + x * w * ((k + .5) / N - .5); hh = [T.ray_cast(c + y * s * h / 2 + n * .1, -n, .3) for s in (-1, 1)]
            if any(q[0] is None for q in hh): continue
            a, b = [q[0] + q[1] * .005 * esc for q in hh]; d = w / N; t = n * d * .32; f, g2 = x * d * .45, x * -d * .35
            v = [out.verts.new(p) for p in (a + g2, b + g2, b + f + t, a + f + t)]; face(v[::-1] if (v[1].co - v[0].co).cross(v[2].co - v[0].co).dot(n) < 0 else v, [(0, 0)] * 4, 1, esc_)
            v = [out.verts.new(p) for p in (a + f, b + f, b + f + t, a + f + t)]; face(v, [(0, 0)] * 4, 1, esc_, 1)
        return True
    def sorteia(cond=lambda c, n: True):
        i = int(rng.choice(len(A), p=A / A.sum())); f = bm.faces[i]; u, v = sorted(rng.random(2)); a, b, c = [l.vert.co for l in f.loops]; p = a * u + b * (v - u) + c * (1 - v); n = f.normal.copy(); return (p, n) if cond(p, n) else None
    ob2 = bmesh.new(); ob2.from_mesh(ob.data); bmesh.ops.delete(ob2, geom=[f for f in ob2.faces if f.material_index != 2], context='FACES'); vidro = BVHTree.FromBMesh(ob2) if ob2.faces else None; ob2.free(); longe = lambda p, r: not vidro or vidro.find_nearest(p, r)[0] is None # nada em cima das janelas
    feitos = []
    def tenta(q, fn, raio, cond=lambda c, n: True):
        k = 0
        for _ in range(q * 14):
            if k >= q: break
            s = sorteia(cond)
            if s and longe(s[0], raio * 1.4) and all((s[0] - o).length > raio + r for o, r in feitos) and fn(*s): feitos.append((s[0], raio)); k += 1
        return k
    r = lambda a, b: float(rng.uniform(a, b)) * esc; tot = 0
    if not liso:
        tot += tenta(7, lambda c, n: grelha(c, n, r(.24, .4), r(.12, .2)), .35 * esc, lambda c, n: abs(n.z) < .98); alt = (.0025 if j['ram'] else .004) * esc
        tot += tenta(int(44 + min(L, 60) * 1.1), lambda c, n: chapa(c, n, r(.28, .7), r(.18, .42), alt), .3 * esc); tot += tenta(90, lambda c, n: chapa(c, n, r(.1, .2), r(.08, .14), alt), .12 * esc)
        if id in ('xwing', 'falcon'): tot += tenta(260 if id == 'falcon' else 120, lambda c, n: chapa(c, n, r(.15, .8), r(.1, .4), r(.015, .07), False), .16 * esc) # caixas e dutos de nave
    V = np.array([v.co[:] for v in bm.verts]); my = abs(V[:, 1]).max(); escuro = ((1, 0), (.03, .03), (.035, .3)); branco = ((1, 0), (.5, .5), (.5, .25))
    def lamina(c, n, h, w, cor): # antena de lâmina, enflechada
        x = Vector((1, 0, 0)); x = (x - n * x.dot(n)).normalized(); y = n.cross(x); R = [[out.verts.new(c + n * (h * t - .004) + x * (w * (u * (1 - .45 * t) - .55 * t)) + y * (w * .11 * e * (1 - .3 * t))) for u, e in ((.5, 0), (.2, 1), (-.2, .8), (-.5, 0), (-.2, -.8), (.2, -1))] for t in (0, .33, .66, 1)]
        for p, q in zip(R, R[1:]): [face([p[i], p[(i + 1) % 6], q[(i + 1) % 6], q[i]], [(0, 0)] * 4, 1, cor) for i in range(6)]
        face(R[-1], [(0, 0)] * 6, 1, cor)
    def tubo(p, q, a, b, cor, n=8):
        d = (q - p).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized(); w = d.cross(u); R = [[out.verts.new(c + (u * math.cos(t) + w * math.sin(t)) * k) for t in [2 * math.pi * i / n for i in range(n)]] for c, k in ((p, a), (q, b))]; [face([R[0][i], R[0][(i + 1) % n], R[1][(i + 1) % n], R[1][i]], [(0, 0)] * 4, 1, cor) for i in range(n)]; face(R[1], [(0, 0)] * n, 1, cor)
    x0, x1 = V[:, 0].min(), V[:, 0].max(); Mv = np.concatenate([np.zeros((1, 3)) + 1e3] + [np.array([v.co[:] for v in o.data.vertices]) for n, o in soltos.items()]) # superfícies móveis
    if id not in FICCAO and L > 13 and not j['ab']: # os pequenos já trazem as antenas do modelo
        for t, s in ((.3, 1), (.42, 1), (.56, 1), (.26, -1), (.45, -1), (.62, -1)): # antenas no dorso e na barriga
            o = Vector((x1 - (x1 - x0) * t, 0, 60 * s)); h = T.ray_cast(o, Vector((0, 0, -s)))
            if h[0] is not None and h[1].z * s > .8: lamina(h[0], Vector((0, 0, s)), r(.16, .26), r(.13, .2), branco if t < .5 else escuro); tot += 1
        if id not in HELI: # descarregadores de estática no bordo de fuga
            for s in (-1, 1):
                for y in np.linspace(.45, .97, 7) * my:
                    w = V[abs(V[:, 1] - s * y) < my * .025]
                    if len(w) and not (Mv[abs(Mv[:, 1] - s * y) < my * .025, 0] < w[:, 0].min()).any(): p = Vector(w[w[:, 0].argmin()]); tubo(p + Vector((.02, 0, 0)), p + Vector((-.17 * esc, 0, -.012)), .004 * esc, .0015 * esc, escuro, 5); tot += 1
    if not liso and not j['ram'] and id not in FICCAO: # cavernas: fileiras de rebites em volta da fuselagem
        for X in np.arange(x0 + L * .12, x1 - L * .1, max(.5, L / 34)):
            h = T.ray_cast(Vector((X, 0, 60)), Vector((0, 0, -1))), T.ray_cast(Vector((X, 0, -60)), Vector((0, 0, 1)))
            if h[0][0] is None or h[1][0] is None: continue
            zc = (h[0][0].z + h[1][0].z) / 2; ra = max(.2, (h[0][0].z - h[1][0].z) / 2); m = int(min(110, 2 * math.pi * ra / (.055 * esc)))
            for i in range(m):
                t = 2 * math.pi * i / m; d = Vector((0, math.cos(t), math.sin(t))); q = T.ray_cast(Vector((X, 0, zc)) + d * ra * 1.7, -d, ra)
                if q[0] is None or q[1].dot(d) < .55: continue
                a, b = quadro(q[0], q[1]) or (None, None)
                if a is None: continue
                k = .0055 * esc; U_ = bary(q[0], q[2]); vs = [out.verts.new(q[0] + (a * math.cos(w) + b * math.sin(w)) * k) for w in [z * math.pi / 3 for z in range(6)]]; tp = out.verts.new(q[0] + q[1] * k * .45); [face([vs[z], vs[(z + 1) % 6], tp], [U_] * 3, 0, pin, .4) for z in range(6)]
    bm.free(); me = bpy.data.meshes.new('ac'); bmesh.ops.recalc_face_normals(out, faces=[]); out.to_mesh(me); out.free(); [me.materials.append(m) for m in ob.data.materials]; me.attributes.new('gasto', 'FLOAT', 'FACE'); ac = bpy.data.objects.new('ac', me); bpy.context.scene.collection.objects.link(ac); return ac, tot
def sombra(obs, amostras=24):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = amostras; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = 4
    for o in obs: o.data.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color_name = 'ao'
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for o in obs:
        me = o.data; c = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes['ao'].data.foreach_get('color', c); ao = c[::4].copy(); ar = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ar); ar = ar.reshape(-1, 2)
        for _ in range(4): # vértice enterrado em outra peça não escurece a vizinha
            ok = ao >= .2; s, k = np.zeros(len(ao)), np.zeros(len(ao))
            for a, b in (ar.T, ar.T[::-1]): m = ok[b]; s += np.bincount(a[m], ao[b[m]], len(ao)); k += np.bincount(a[m], minlength=len(ao))
            m = ~ok & (k > 0); ao[m] = s[m] / k[m]
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); g = np.zeros(len(me.polygons), np.float32)
        if 'gasto' in me.attributes: me.attributes['gasto'].data.foreach_get('value', g)
        lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); w = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['sombra'].data.foreach_get('uv', w); w = w.reshape(-1, 2); w[:, 0] = ao[vi]; w[:, 1] = np.maximum(np.repeat(g, lt), w[:, 1] * (o.name == 'ac')); me.uv_layers['sombra'].data.foreach_set('uv', w.ravel()); me.color_attributes.remove(me.color_attributes['ao'])
def foto(id, j):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 960, 540; m = bpy.data.materials['pintura']; m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{R}/aeronaves/{id}_cor.png'); nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .4
    p = bpy.data.materials['pecas']; p.use_nodes = True; nt = p.node_tree; b = nt.nodes['Principled BSDF']; A, B = [nt.nodes.new('ShaderNodeUVMap') for _ in 'ab']; A.uv_map = 'corA'; B.uv_map = 'corB'; sa, sb = nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeSeparateXYZ'); c = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(x, y) for x, y in ((A.outputs[0], sa.inputs[0]), (B.outputs[0], sb.inputs[0]), (sa.outputs[0], c.inputs[0]), (sa.outputs[1], c.inputs[1]), (sb.outputs[0], c.inputs[2]), (c.outputs[0], b.inputs['Base Color']))]
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 4; o = bpy.data.objects.new('s', s); o.rotation_euler = (.7, .3, -.9); sc.collection.objects.link(o); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (.45, .55, .7, 1); bg.inputs[1].default_value = .8
    c = bpy.data.cameras.new('c'); c.lens = 50; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; mn, mx = j['bmin'], j['bmax']; al = Vector((-(mn[2] + mx[2]) / 2, 0, (mn[1] + mx[1]) / 2)); d = math.dist(mn, mx); dr = Vector((-.8, 1, .62)).normalized(); co.location = al + dr * d * 1.5; co.rotation_euler = (-dr).to_track_quat('-Z', 'Y').to_euler(); c.clip_end = 2000
    if ZOOM: a = [float(x) for x in ZOOM.split(',')]; al = Vector(a[:3]); dr = Vector(a[3:6]).normalized(); co.location = al + dr * a[6]; co.rotation_euler = (-dr).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.image_settings.file_format = 'JPEG'; sc.render.filepath = f'{R}/gerado/aeronaves/ver/{id}.jpg'; bpy.ops.render.render(write_still=True)
ZOOM = os.environ.get('HZ_ZOOM')
for id in IDS:
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); j, G = le(id); PIVO = {**{m['n']: m['p'] for m in j['moveis']}, **{g: q['p'] for g, q in j['giros'].items()}}; L = j['bmax'][2] - j['bmin'][2]; PASSO = max(.06, max(b - a for a, b in zip(j['bmin'], j['bmax'])) / 140); obs = {}; S = f'{R}/gerado/aeronaves/{id}'; os.makedirs(S, exist_ok=True); [os.remove(f'{S}/{f}') for f in os.listdir(S)]; os.makedirs(f'{R}/gerado/aeronaves/ver', exist_ok=True)
    for g, l in G.items(): ob = obs[g] = monta(g, l, max(.0006, L * 3e-5)); solda(ob); chanfra(ob, min(.014, max(.004, L * .0005)) if g == 'corpo' or g[:3] in ('ctl', 'esp') else .003); solda(ob) # o chanfro deixa lascas sem área no corte dos flaps, que entortam a luz das vizinhas
    r = acessorios(id, obs['corpo'], j, id in LISOS, {g: o for g, o in obs.items() if g[:3] == 'ctl'}); n = 0; todos = list(obs.values())
    if r and len(r[0].data.polygons): todos.append(r[0]); n = r[1]
    sombra(todos)
    if len(todos) > len(obs):
        bpy.ops.object.select_all(action='DESELECT'); r[0].select_set(True); obs['corpo'].select_set(True); bpy.context.view_layer.objects.active = obs['corpo']; bpy.ops.object.join()
    tri = 0
    for g, ob in obs.items():
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38)); modif(ob, peso=dict(t='WEIGHTED_NORMAL', keep_sharp=True, weight=80)); tri += sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if g in PIVO: p = PIVO[g]; ob.data.transform(Matrix.Translation((p[2], p[0], -p[1])))
        bpy.ops.export_scene.gltf(filepath=f'{S}/{g}.glb', use_selection=True, export_apply=True, export_animations=False, export_yup=True, export_attributes=False, export_vertex_color='NONE')
        if g in PIVO: ob.location = (-p[2], -p[0], p[1])
    foto(id, j); print(f'HZ {id}: {tri} tri, {n} acessorios, {time.time() - t0:.1f}s', flush=True)
