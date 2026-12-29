"""Cúmulos modelados no Blender e gravados como volume: blender -b --factory-startup -P Ferramentas/nuvens.py
Sai Dados/gerado/nuvens.png, 64 fatias de 512x512 num mosaico 8x8: um trecho de céu de 25,6 x 25,6 x 3,2 km que se repete sem emenda.
Vermelho = distância até a casca da nuvem (0,5 na casca, +-300 m); verde = sorteio de cada nuvem, para o clima escolher quantas aparecem."""
import bpy, bmesh, math, os, random, time, numpy as np, openvdb
from mathutils import Vector, noise
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; VOX, N, NZ, BANDA, PISO = 50., 512, 64, 6, 200.; T0 = time.time()
def bola(n):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); v = np.array([p.co[:] for p in bm.verts], np.float32); f = np.array([[p.index for p in q.verts] for q in bm.faces], np.int32); bm.free(); return v, f
BOLA = bola(2), bola(3)
def modelo(k, raio, alto):
    """Torres que nascem de uma base achatada e brotam em gomos cada vez menores; medidas em metros."""
    r = random.Random(k); gomos = []
    for _ in range(max(9, int(raio / 120))):
        a, d = r.uniform(0, 6.283), raio * .68 * math.sqrt(r.random()); g = raio * r.uniform(.26, .42) * (1.15 - .6 * d / raio); gomos.append((Vector((math.cos(a) * d, math.sin(a) * d * .7, g * .35)), g))
    torres = [max(gomos, key=lambda q: q[1])] + r.sample(gomos, max(1, len(gomos) // 3))
    for i, (c, g) in enumerate(torres): # cada torre sobe afinando e pendendo com o vento
        topo = alto * (1 if i == 0 else r.uniform(.4, .85)); z = c.z
        while z + g * .8 < topo: z += g * r.uniform(.5, .75); g = max(g * r.uniform(.84, .97), alto * .13); c = Vector((c.x + r.uniform(-.2, .35) * g, c.y + r.uniform(-.25, .25) * g, z)); gomos.append((c, g))
    for nivel in (.52, .46): # couve-flor: gomos sobre gomos, só para cima e para os lados
        novos = []
        for c, g in gomos:
            if g < 110: continue
            for _ in range(6): d = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(.25, .8)))).normalized(); novos.append((c + d * g * .84, g * nivel * r.uniform(.7, 1.15)))
        gomos += novos; C, H = np.array([c for c, _ in gomos], np.float32), np.array([g for _, g in gomos], np.float32); gomos = [q for i, q in enumerate(gomos) if not (np.linalg.norm(C - C[i], axis=1) + H[i] * .8 < H * (np.arange(len(H)) != i)).any()] # o que ficou enterrado noutro gomo só pesaria
    V, F, n = [], [], 0
    for c, g in gomos: v, q = BOLA[g >= 250]; V.append(v * g + np.array(c, np.float32)); F.append(q + n); n += len(v)
    V, F = np.concatenate(V), np.concatenate(F); me = bpy.data.meshes.new(f'Nuvem{k}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True); o = bpy.data.objects.new(f'Nuvem{k}', me); bpy.context.collection.objects.link(o)
    m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = 34; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
    for v in me.vertices:
        p = v.co; s = 38 * noise.noise(p / 210) + 20 * noise.noise(p / 90 + Vector((k, 0, 0))); q = p + v.normal * s; base = 26 * noise.noise(Vector((p.x, p.y, 0)) / 300) # base plana: é a altura em que o vapor condensa
        v.co = Vector((q.x, q.y, base + max(0, q.z) if q.z > 0 else base + q.z * .10))
    me.shade_smooth(); return o
def volume(o, giro, esc):
    me = o.data; me.calc_loop_triangles(); P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T)
    c, s = math.cos(giro), math.sin(giro); P = P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]], np.float32) * esc
    g = openvdb.FloatGrid.createLevelSetFromPolygons(P, triangles=T.reshape(-1, 3).astype(np.uint32), transform=openvdb.createLinearTransform(voxelSize=VOX), halfWidth=BANDA); (a, b) = g.evalActiveVoxelBoundingBox()
    A = np.empty([b[i] - a[i] + 1 for i in range(3)], np.float32); g.copyToArray(A, ijk=a); return -A / (BANDA * VOX * 2) + .5, a
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
r = random.Random(7); tipos = [(380, 230), (470, 320), (580, 350), (700, 500), (820, 540), (950, 820), (1100, 760), (1300, 1250), (1500, 1100), (1700, 2100), (2000, 1700), (2300, 2350)]; M = [modelo(i, *t) for i, t in enumerate(tipos)]
print('HZ modelos %.0f s' % (time.time() - T0), [len(o.data.vertices) for o in M], flush=True); ceu = np.zeros((N, N, NZ), np.float32); sorte = np.zeros((N, N, NZ), np.float32); L = N * VOX; postas = []; ordem = [11] * 2 + [10] * 3 + [9] * 4 + [8] * 5 + [7] * 7 + [6] * 8 + [5] * 9 + [4] * 11 + [3] * 13 + [2] * 18 + [1] * 24 + [0] * 30
for i in ordem:
    e = r.uniform(.85, 1.12); ra = tipos[i][0] * e
    for _ in range(400):
        x, y = r.uniform(0, L), r.uniform(0, L)
        if all(math.hypot(*(min(abs(u - v), L - abs(u - v)) for u, v in ((x, q[0]), (y, q[1])))) > (ra + q[2]) * .86 for q in postas): break
    else: continue
    postas.append((x, y, ra)); A, a = volume(M[i], r.uniform(0, 6.283), e); X, Y = [(int(p / VOX) + a[j] + np.arange(A.shape[j])) % N for j, p in enumerate((x, y))]; z = int(PISO / VOX) + a[2] + np.arange(A.shape[2]); ok = (z >= 0) & (z < NZ); I = np.ix_(X, Y, z[ok]); A = np.clip(A[:, :, ok], 0, 1); mais = A > ceu[I]; ceu[I] = np.where(mais, A, ceu[I]); sorte[I] = np.where(mais, ((len(postas) * .618034) % 1), sorte[I])
assert .15 < (ceu > .5).any(2).mean() < .6 and ceu[:, :, 0].max() < .5 and ceu[:, :, -1].max() < .5, ((ceu > .5).any(2).mean(), ceu[:, :, 0].max(), ceu[:, :, -1].max()) # céu nem vazio nem fechado, e nada cortado no piso ou no teto
def salva(arq, a): h, w = a.shape[:2]; im = bpy.data.images.new('x', w, h); im.colorspace_settings.name = 'Non-Color'; f = np.ones((h, w, 4), np.float32); f[:, :, :a.shape[2]] = a; im.pixels.foreach_set(f[::-1].ravel()); im.filepath_raw = arq; im.file_format = 'PNG'; im.save()
at = np.zeros((8 * N, 8 * N, 3), np.float32)
for k in range(NZ): y, x = k // 8 * N, k % 8 * N; at[y:y + N, x:x + N, 0] = ceu[:, :, k].T; at[y:y + N, x:x + N, 1] = sorte[:, :, k].T
salva(R + 'Dados/gerado/nuvens.png', at); print('HZ nuvens', len(postas), 'cobertura %.2f' % (ceu > .5).any(2).mean())
x = 0 # prova de contato dos modelos
for o, (ra, al) in zip(M, tipos): x += ra; o.location = (x, 0, 0); x += ra * 1.15
s = bpy.context.scene; c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = x; c.clip_end = 1e6; q = bpy.data.objects.new('c', c); s.collection.objects.link(q); q.location = (x / 2, -20000, 1100); q.rotation_euler = (math.pi / 2, 0, 0); s.camera = q
s.render.engine = 'BLENDER_WORKBENCH'; s.display.shading.light = 'STUDIO'; s.display.shading.show_cavity = True; s.render.resolution_x, s.render.resolution_y = 2000, 300; s.render.filepath = R + 'Saved/Teste/nuvens_modelo.png'; bpy.ops.render.render(write_still=True)
