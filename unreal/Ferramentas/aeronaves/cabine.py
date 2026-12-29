# blender -b --factory-startup -P cabine.py -- id [id ...]   Dados/cabines/<id>.* -> Dados/gerado/aeronaves/<id>/cab*.glb
# UV0 textura; UV1 = (luz que chega, tipo + brilho à noite; tipo 0 lisa, 1 interruptores, 2 casco com janelas); UV2 = (r, g); UV3 = (b, rugosidade/2 + 0.5 se metal)
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'Dados')); SLOT = ['cabine', 'tela', 'hud']
rng = np.random.default_rng(1); RAIOS = 36
def quebra(P, N, U, Q, d): # a luz é guardada por vértice: face grande precisa de pontos no meio
    for _ in range(9):
        l = np.linalg.norm(P - P[:, [1, 2, 0]], axis=2); g = l.max(1) > d[Q]
        if not g.any(): break
        k = l[g].argmax(1); i = np.arange(len(k)); o = np.stack([k, (k + 1) % 3, (k + 2) % 3], 1); S = [np.take_along_axis(X[g], o[:, :, None], 1) for X in (P, N, U)]; r = []
        for X, a in zip((P, N, U), S): m = (a[:, 0] + a[:, 1]) / 2; r.append(np.concatenate([X[~g], np.stack([a[:, 0], m, a[:, 2]], 1), np.stack([m, a[:, 1], a[:, 2]], 1)]))
        P, N, U = r; Q = np.concatenate([Q[~g], Q[g], Q[g]])
    return P, N, U, Q
def faz(id):
    J = json.load(open(f'{R}/cabines/{id}.json', encoding='utf8')); b = np.fromfile(f'{R}/cabines/{id}.bin', np.float32); o = 0; G = {}; pt = J['partes']; alfa = None; f = f'{R}/cabines/{id}_cab.png'
    if os.path.exists(f): im = bpy.data.images.load(f); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); alfa = a.reshape(h, w, 4)[:, :, 3]
    for i, p in enumerate(pt):
        n = p['n']; a = b[o:o + n * 3].reshape(-1, 3); m = b[o + n * 3:o + n * 6].reshape(-1, 3); uv = b[o + n * 6:o + n * 8].reshape(-1, 3, 2); o += n * 8
        V = np.stack([-a[:, 2], -a[:, 0], a[:, 1]], 1).reshape(-1, 3, 3); N = np.stack([-m[:, 2], -m[:, 0], m[:, 1]], 1).reshape(-1, 3, 3); fn = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); x = (fn * N.sum(1)).sum(1) < 0
        for X in (V, N, uv): X[x] = X[x][:, [0, 2, 1]]
        k = np.linalg.norm(fn, axis=1) > 1e-10; G.setdefault(p['g'], []).append((V[k], N[k], uv[k], np.full(int(k.sum()), i)))
    assert o == len(b), id; tipo = np.array([p['tipo'] for p in pt]); G = {g: quebra(*[np.concatenate(x) for x in zip(*L)], np.where(tipo == 2, 9, .08)) for g, L in G.items()}; P, N, U, Q = G['cab']
    casco = [i for i, p in enumerate(pt) if p['tipo'] == 2]; so = ~np.isin(Q, casco[1:]) & (np.array([p['slot'] for p in pt])[Q] != 2); BP, BU, BQ = P[so], U[so], Q[so]; T = BVHTree.FromPolygons(BP.reshape(-1, 3).tolist(), np.arange(len(BP) * 3).reshape(-1, 3).tolist()) # do casco só a primeira das 7 camadas
    def vazado(c, i):
        if alfa is None or tipo[BQ[i]] != 2: return False
        A, B, C = BP[i]; v0, v1, v2 = B - A, C - A, np.array(c) - A; d = [v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1]; q = d[0] * d[2] - d[1] ** 2 or 1e-12; y = (d[2] * d[3] - d[1] * d[4]) / q; z = (d[0] * d[4] - d[1] * d[3]) / q; u = BU[i][0] * (1 - y - z) + BU[i][1] * y + BU[i][2] * z
        return alfa[min(h - 1, max(0, int(u[1] * h))), min(w - 1, max(0, int(u[0] * w)))] < .5
    z = (np.arange(RAIOS) + .5) / RAIOS; f = np.arange(RAIOS) * 2.39996; D = np.stack([np.sqrt(z) * np.cos(f), np.sqrt(z) * np.sin(f), np.sqrt(1 - z)], 1) # mais raios para a frente da face
    os.makedirs(f'{R}/gerado/aeronaves/{id}', exist_ok=True)
    for g, (P, N, U, Q) in G.items():
        piv = J['man'] if g == 'cabman' else J['pot'] if g == 'cabpot' else [0, 0, 0]; piv = np.array([-piv[2], -piv[0], piv[1]]); K = np.round(np.concatenate([P.reshape(-1, 3) / 2e-3, N.reshape(-1, 3) * 8], 1)).astype(np.int64); _, pr, iv = np.unique(K, axis=0, return_index=True, return_inverse=True); iv = iv.ravel(); L = np.ones(len(pr), np.float32)
        for j, i in enumerate(pr):
            q = Q[i // 3]
            if pt[q]['slot'] or q in casco[1:]: L[j] = .5; continue
            p = Vector(P[i // 3, i % 3] + piv); n = Vector(N[i // 3, i % 3]).normalized()
            if n.dot(p) > 0 and tipo[q] == 2 or g == 'cab' and tipo[q] == 0 and abs(p.y) > .3 and n.dot(p) > 0 and p.z > -.3: n = -n # casco: vale o lado de dentro
            x = n.orthogonal().normalized(); y = n.cross(x); ceu = perto = 0.
            for d in D:
                r = x * d[0] + y * d[1] + n * d[2]; c = p + n * .004; livre = True; dist = 0
                for _ in range(4):
                    co, _n, k, l = T.ray_cast(c, r)
                    if co is None: break
                    dist += l
                    if vazado(co, k): c = co + r * .002; continue
                    livre = False; break
                ceu += livre * (1 if r.z > -.1 else .45); perto += 1 if livre else min(1, dist / .45)
            L[j] = .45 * perto / RAIOS + .55 * min(1, 1.7 * ceu / RAIOS)
        n = len(P); me = bpy.data.meshes.new(g); me.vertices.add(n * 3); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
        for s in SLOT: me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.polygons.foreach_set('material_index', np.array([p['slot'] for p in pt], np.int32)[Q]); rep = lambda f: np.repeat(np.array([f(p) for p in pt], np.float32)[Q], 3)
        for k, a in (('UVMap', U.reshape(-1, 2)), ('luz', np.stack([L[iv], rep(lambda p: p['tipo'] + min(.95, p['luz']))], 1)), ('corA', np.stack([rep(lambda p: p['cor'][0]), rep(lambda p: p['cor'][1])], 1)), ('corB', np.stack([rep(lambda p: p['cor'][2]), rep(lambda p: min(p['rug'], .98) / 2 + (.5 if p['met'] > .5 else 0))], 1))): me.uv_layers.new(name=k).data.foreach_set('uv', a.astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', [True] * n); me.normals_split_custom_set((N.reshape(-1, 3) / np.maximum(np.linalg.norm(N.reshape(-1, 3), axis=1), 1e-9)[:, None]).tolist()); ob = bpy.data.objects.new(g, me); bpy.context.scene.collection.objects.link(ob); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        assert np.isfinite(L).all(), id; bpy.ops.export_scene.gltf(filepath=f'{R}/gerado/aeronaves/{id}/{g}.glb', use_selection=True, export_yup=True, export_animations=False)
        print('HZ', id, g, n, 'luz %.2f a %.2f' % (L.min(), L.max()), flush=True)
for i in sys.argv[sys.argv.index('--') + 1:]: bpy.ops.wm.read_factory_settings(use_empty=True); faz(i)
