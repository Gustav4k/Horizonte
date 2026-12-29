# blender -b --factory-startup -P rochas.py : barranco de basalto (Barranco0-2) e pedra solta (Pedra0-1) -> Dados/gerado/obj_*.glb. Frente para -Y, pé em z=0, metros
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, noise, Matrix
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dados', 'gerado')
def limpa():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def prisma(bm, c, raio, z0, z1, lados, giro, torto, r): # coluna de basalto: polígono irregular, topo quebrado e inclinado
    A = [giro + (i + r.uniform(-.22, .22)) * 2 * math.pi / lados for i in range(lados)]; R = [raio * r.uniform(.85, 1.15) for _ in A]; ix, iy = r.uniform(-.35, .35), r.uniform(-.35, .35); v = []
    for z, q, e in ((z0, 1.03, 0), (z1 - .25, 1, 1), (z1, .86, 1)):
        v.append([bm.verts.new((c[0] + math.cos(a) * k * q + torto[0] * z, c[1] + math.sin(a) * k * q + torto[1] * z, z + e * (ix * math.cos(a) + iy * math.sin(a)) * raio)) for a, k in zip(A, R)])
    for a, b in zip(v, v[1:]):
        for i in range(lados): j = (i + 1) % lados; bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(v[0][::-1]); bm.faces.new(v[-1])
def fecha(bm, nome, forca):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 1.1], cuts=2, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=bm.faces); bm.normal_update(); s = Vector((sum(map(ord, nome)) % 97, 3, 7)); N = [v.normal.copy() for v in bm.verts]
    for v, n in zip(bm.verts, N): p = v.co; v.co = p + n * forca * (noise.noise(p * .8 + s) + .6 * noise.noise(p * 2.3 + s)) + Vector((noise.noise(p * .21 + s), noise.noise(p * .19 - s), 0)) * forca * 2 # aresta viva, face irregular
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.new('M_' + nome)); o = bpy.data.objects.new(nome, me); bpy.context.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    for n, q in (('UVMap', (.5, .5)), ('UV2', (0, 1))):
        for d in me.uv_layers.new(name=n).data: d.uv = q
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32)); assert len(me.polygons) > 300, nome
    bpy.ops.export_scene.gltf(filepath=f'{O}/obj_{nome}.glb', use_selection=True, export_yup=True, export_animations=False); print('ROCHA', nome, len(me.polygons), [round(x, 1) for x in o.dimensions]); return o
def barranco(i, larg=20, alto=24):
    r = random.Random(40 + i); bm = bmesh.new(); s = Vector((i * 31.7, 5, 9)); X = -larg / 2; col = []
    while X < larg / 2: # blocos largos e estreitos misturados: junta vertical irregular, como no basalto do Iguaçu
        l = r.choice((1.1, 1.4, 1.9, 2.6, 3.4)); col.append((X + l / 2, l)); X += l * .93
    for x, l in col:
        fundo = 3.2 * noise.noise(Vector((x * .17, 0, 0)) + s) + 1.3 * r.uniform(-1, 1) + abs(x / larg * 2) ** 3 * 1.2; z = -1
        while z < alto - .5: # cada coluna sobe em tocos; quanto mais alto, mais recuada, com lascas que sobram e lascas que faltam
            h = min(r.uniform(2.0, 8.5), alto + r.uniform(-1.5, 1.2) - z); u = z / alto; pat = 2.6 * (u > .36 + .16 * noise.noise(Vector((x * .2, 9, 0)) + s)) + 2.2 * (u > .72 + .14 * noise.noise(Vector((x * .24, 4, 0)) + s)); y = fundo + pat + r.uniform(-.7, .7) + 2.4
            if h < .6: break
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x + r.uniform(-.15, .15), y + 3, z + h / 2)) @ Matrix.Rotation(r.uniform(-.22, .22), 4, 'Z') @ Matrix.Rotation(r.uniform(-.05, .05), 4, 'X') @ Matrix.Rotation(r.uniform(-.035, .035), 4, 'Y') @ Matrix.Diagonal((l * r.uniform(1.0, 1.12), 6, h + .25, 1)))
            for _ in range(r.choice((0, 1, 1, 2))): prisma(bm, (x + r.uniform(-l, l) * .4, y + r.uniform(-.5, .3)), r.uniform(.45, .95), z - .2, z + h * r.uniform(.35, 1), r.choice((5, 6, 7)), r.uniform(0, 6), (0, .02), r)
            z += h
    for k in range(46): # pedras paradas nos patamares e no pé
        x = r.uniform(-larg / 2, larg / 2); prisma(bm, (x, 2.4 + r.choice((-2.2, .2, 2.4)) + r.uniform(-1, 1)), r.uniform(.4, 1.1), -.6, r.uniform(.3, 1.4), 5, r.uniform(0, 6), (r.uniform(-.2, .2), 0), r)
    return fecha(bm, f'Barranco{i}', .22)
def pedra(i):
    r = random.Random(80 + i); bm = bmesh.new()
    for k in range(5): prisma(bm, (r.uniform(-.6, .6), r.uniform(-.6, .6)), r.uniform(.7, 1.1), -.5, r.uniform(.7, 1.5), 6, r.uniform(0, 6), (r.uniform(-.2, .2), r.uniform(-.2, .2)), r)
    return fecha(bm, f'Pedra{i}', .16)
def foto(L, f): # conferência
    c = bpy.context.scene; x = 0
    for o in L: o.location = (x, 0, 0); x += 21 if 'Bar' in o.name else 6
    d = bpy.data.lights.new('s', 'SUN'); d.energy = 3.5; l = bpy.data.objects.new('s', d); l.rotation_euler = (.9, .15, -.7); c.collection.objects.link(l); k = bpy.data.cameras.new('c'); k.lens = 32; q = bpy.data.objects.new('c', k); c.collection.objects.link(q); q.location = (x / 2 - 12, -52, 26); q.rotation_euler = (1.33, 0, 0); c.camera = q
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .45, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6; c.world = w
    c.render.engine = 'CYCLES'; c.cycles.samples = 12; c.render.resolution_x, c.render.resolution_y = 1500, 700; c.render.filepath = f; bpy.ops.render.render(write_still=True)
limpa(); foto([barranco(0), barranco(1), barranco(2), pedra(0), pedra(1)], os.path.abspath(O + '/../../Saved/Teste/rochas.png'))
