# Assa a oclusão de ambiente (Cycles) de cada avião exportado pelo jogo.
# uso: blender -b --factory-startup -P tools/ao_blender.py -- pasta_dump pasta_saida [amostras]
# Entrada <id>.bin: float32 [nPartes, (n, ox, oy, oz, occ) x nPartes, xyz de cada vértice (triângulos soltos), depois as normais na mesma ordem]
# Saída <id>.bin: uint8 por vértice, na mesma ordem do jogo (255 = céu livre)
import bpy, sys, os, struct, array, time
from mathutils import kdtree

args = sys.argv[sys.argv.index('--') + 1:]
src, dst = args[0], args[1]
samples = int(args[2]) if len(args) > 2 else 96
os.makedirs(dst, exist_ok=True)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = samples
if sc.world is None:
    sc.world = bpy.data.worlds.new('w')


def load(path):
    f = array.array('f'); f.frombytes(open(path, 'rb').read())
    n = int(f[0]); parts = []; o = 1 + n * 5
    for i in range(n):
        c, ox, oy, oz, occ = f[1 + i * 5: 6 + i * 5]; c = int(c)
        parts.append([c, (ox, oy, oz), occ > .5, f[o:o + c * 3]]); o += c * 3
    for q in parts: q.append(f[o:o + q[0] * 3]); o += q[0] * 3
    return parts


def tri(vs, nr, i):  # vira o triângulo cuja frente não bate com a normal que o jogo usa
    a, b, c = vs[i], vs[i + 1], vs[i + 2]; u = [b[k] - a[k] for k in range(3)]; v = [c[k] - a[k] for k in range(3)]
    fn = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    gx = nr[i * 3] + nr[i * 3 + 3] + nr[i * 3 + 6]; gy = nr[i * 3 + 1] + nr[i * 3 + 4] + nr[i * 3 + 7]; gz = nr[i * 3 + 2] + nr[i * 3 + 5] + nr[i * 3 + 8]
    return (i, i + 1, i + 2) if fn[0] * gx + fn[1] * -gz + fn[2] * gy >= 0 else (i, i + 2, i + 1)


def bake(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs: ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS', use_clear=True)


for name in sorted(os.listdir(src)):
    if not name.endswith('.bin'): continue
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.world = bpy.data.worlds.new('w')
    parts = load(os.path.join(src, name)); objs = []; lo = [1e9] * 3; hi = [-1e9] * 3
    for k, (c, off, occ, p, nr) in enumerate(parts):
        vs = [(p[i * 3] + off[0], -(p[i * 3 + 2] + off[2]), p[i * 3 + 1] + off[1]) for i in range(c)]  # y para cima do jogo vira z do Blender
        for v in vs:
            for a in range(3): lo[a] = min(lo[a], v[a]); hi[a] = max(hi[a], v[a])
        me = bpy.data.meshes.new(f'p{k}'); me.from_pydata(vs, [], [tri(vs, nr, i) for i in range(0, c - 2, 3)])
        ob = bpy.data.objects.new(f'p{k}', me); sc.collection.objects.link(ob)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.color_attributes.new('ao', 'BYTE_COLOR', 'POINT'); me.color_attributes.active_color_name = 'ao'
        objs.append((ob, occ, vs))
    size = max(hi[a] - lo[a] for a in range(3))
    sc.world.light_settings.distance = size * .12
    movers = [o for o, occ, _ in objs if not occ]; fixed = [o for o, occ, _ in objs if occ]
    for o in movers: o.hide_render = True  # trem, hélices e vidro não escurecem o casco
    if fixed: bake(fixed)
    for o in movers: o.hide_render = False
    if movers: bake(movers)
    out = bytearray()
    for ob, occ, vs in objs:
        me = ob.data; col = me.color_attributes['ao'].data; kd = kdtree.KDTree(len(me.vertices))
        for v in me.vertices: kd.insert(v.co, v.index)
        kd.balance()
        for v in vs: out.append(max(0, min(255, round(col[kd.find(v)[1]].color[0] * 255))))
    open(os.path.join(dst, name), 'wb').write(out)
    print(f'AO {name} {len(out)} vértices {time.time() - t0:.1f}s', flush=True)
