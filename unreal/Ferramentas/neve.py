"""blender -b --factory-startup -P Ferramentas/neve.py : pedras com capa de neve -> Dados/gerado/obj_*.glb e a foto Saved/Teste/neve.png
UV0 = (0 agulha, 1 madeira, 2 pedra, 3 neve; quantos metros o ponto verga); UV1 = (tom, luz que chega)"""
import bpy, bmesh, math, os, random
from mathutils import Vector, noise
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); O = os.path.join(R, 'Dados', 'gerado')
bpy.ops.wm.read_factory_settings(use_empty=True)

class Peca:
    def __init__(s, alto=0, verga=0): s.v, s.n, s.f, s.u, s.w, s.alto, s.verga = [], [], [], [], [], alto, verga
    def add(s, v, n, f, tipo, tom, luz):
        k = len(s.v); s.v += v; s.n += n; s.f += [tuple(i + k for i in q) for q in f]; s.w += [(tom, l) for l in (luz if isinstance(luz, list) else [luz] * len(v))]
        s.u += [(tipo, s.verga * min(max(p.z / s.alto, 0), 1.2) ** 1.5 if s.alto else 0) for p in v]
    def tubo(s, P, raios, lados, tipo, tom, luz, achata=1, calombo=0): # linha de pontos com raio em cada um; achata e calombo: almofada de neve
        v, n = [], []; m = len(P)
        for i, (p, q) in enumerate(zip(P, raios)):
            d = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized(); e = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); g = e.cross(d)
            for j in range(lados):
                a = j * 2 * math.pi / lados; x = e * math.cos(a) + g * math.sin(a) * achata; x *= q * (1 + calombo * noise.noise((p + x) * 2.7)); v.append(p + x); n.append((e * math.cos(a) * achata + g * math.sin(a)).normalized())
        f = [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(m - 1) for j in range(lados)]; f += [tuple(range(lados))[::-1], tuple(range((m - 1) * lados, m * lados))]
        s.add(v, n, f, tipo, tom, luz)
    def folha(s, b, d, comp, larg, normal, tom, luz): # raminho de agulhas: losango dobrado na nervura
        d = d.normalized(); l = d.cross(normal).normalized(); m = b + d * comp * .45 - normal * larg * .18; s.add([b, m + l * larg / 2, b + d * comp, m - l * larg / 2], [normal] * 4, [(0, 1, 2), (0, 2, 3)], 0, tom, luz)
    def malha(s, bm, tipo, tom, luz): # guarda um bmesh pronto
        bm.normal_update(); bm.verts.index_update(); s.add([v.co.copy() for v in bm.verts], [v.normal.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], tipo, tom, luz); bm.free()
    def salva(s, nome, angulo=None):
        me = bpy.data.meshes.new(nome); me.from_pydata(s.v, [], s.f); me.materials.append(bpy.data.materials.new('M_' + nome)); o = bpy.data.objects.new(nome, me); bpy.context.collection.objects.link(o)
        for n, D in (('UVMap', s.u), ('UV2', s.w)): # o glTF guarda 1 - v
            c = me.uv_layers.new(name=n).data
            for l in me.loops: c[l.index].uv = (D[l.vertex_index][0], 1 - D[l.vertex_index][1])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        if angulo: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angulo))
        else: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(s.n)
        assert len(me.polygons) > 300 and all(math.isfinite(x) for p in s.v for x in p), nome
        bpy.ops.export_scene.gltf(filepath=f'{O}/obj_{nome}.glb', use_selection=True, export_yup=True, export_animations=False); print('NEVE', nome, len(me.polygons), [round(x, 1) for x in o.dimensions]); return o

def pedras(nome, blocos, semente):
    r = random.Random(semente); p = Peca()
    for i, (c, tam) in enumerate(blocos):
        bm = bloco(r, Vector(c), tam, semente + i * 9); bm.normal_update(); N = {v: v.normal.copy() for v in bm.verts}; [N.update({v: sum((N[e.other_vert(v)] for e in v.link_edges), N[v] * 2).normalized() for v in bm.verts}) for _ in range(4)]; topo = [f for f in bm.faces if sum(N[v].z for v in f.verts) / 3 > .56 and f.calc_center_median().z > .1]; capa = bmesh.new(); de = {}
        for f in topo: capa.faces.new([de.setdefault(v, capa.verts.new(v.co)) if v not in de else de[v] for v in f.verts])
        for v in [v for v in capa.verts if not v.link_faces]: capa.verts.remove(v)
        beira = {v for e in capa.edges if e.is_boundary for v in e.verts}; esp = .11 * min(tam) + .06 # neve assentada: grossa no meio, some na beira
        for v in capa.verts: v.co.z += .015 if v in beira else esp * (1 + .5 * noise.noise(v.co * 1.4))
        for _ in range(3): bmesh.ops.smooth_vert(capa, verts=[v for v in capa.verts if v not in beira], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        p.malha(bm, 2, r.random(), .8); capa.faces.ensure_lookup_table()
        if len(capa.faces): p.malha(capa, 3, r.random(), 1.)
        else: capa.free()
    a = r.uniform(0, 6); mx = max(abs(c[0]) + t[0] for c, t in blocos) # neve que o vento acumula encostada na pedra
    q = bmesh.new(); bmesh.ops.create_uvsphere(q, u_segments=18, v_segments=9, radius=1)
    for v in q.verts: v.co = Vector((v.co.x * mx * 1.15 + math.cos(a) * mx * .35, v.co.y * mx * .85 + math.sin(a) * mx * .35, v.co.z * .45 * (1 + .6 * noise.noise(v.co * 1.7 + Vector((semente, 1, 1)))) - .12))
    p.malha(q, 3, .5, .95); return p.salva(nome, 34)

todos = [pedras('PedraNeve0', [((0, 0, .7), (2.0, 1.6, 1.5))], 11), pedras('PedraNeve1', [((0, 0, .6), (1.7, 1.3, 1.3)), ((2.3, .5, .3), (1.0, .9, .8)), ((-1.7, 1.2, .2), (.8, 1.0, .7)), ((.9, -1.7, .1), (.6, .7, .5))], 23),
         pedras('PedraNeve2', [((0, 0, 1.6), (1.3, 1.1, 3.2)), ((1.5, .6, .9), (1.1, 1.0, 2.2)), ((-1.5, .3, .6), (1.2, .9, 1.7)), ((.3, -1.4, .3), (1.0, .8, 1.0))], 37)]
COR = {0: (.022, .045, .024), 1: (.10, .07, .05), 2: (.13, .125, .12), 3: (.82, .86, .93)}; x = 0; mt = [bpy.data.materials.new(f'p{k}') for k in COR] # daqui para baixo só a foto
for k, m in enumerate(mt): m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*COR[k], 1); b.inputs['Roughness'].default_value = .8
for o in todos:
    me = o.data; me.materials.clear(); [me.materials.append(m) for m in mt]; uv = me.uv_layers['UVMap'].data
    for f in me.polygons: f.material_index = round(uv[f.loop_start].uv.x)
    x += o.dimensions.x / 2; o.location.x = x; x += o.dimensions.x / 2 + 1
s = bpy.context.scene; s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .5, .75, 1); sol = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN')); sol.data.energy = 3.5; sol.rotation_euler = (.9, .2, -.6); s.collection.objects.link(sol)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.location = (x / 2, -44, 9); cam.rotation_euler = (math.radians(86), 0, 0); cam.data.angle = 2 * math.atan(x / 2 * 1.04 / 44)
s.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in s.render.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'; s.render.resolution_x, s.render.resolution_y = 1600, 760; s.view_settings.view_transform = 'Standard'; s.render.filepath = os.path.abspath(f'{R}/Saved/Teste/neve.png'); bpy.ops.render.render(write_still=True)
