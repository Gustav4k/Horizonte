"""blender -b --factory-startup -P Ferramentas/aero_kit.py : o que se repete nos aeroportos -> Dados/gerado/aero/kit/*.glb
Os aviões estacionados são os do próprio jogo, com as peças no lugar e o trem no chão; nariz para +x. Carrinhos, escada, caminhão e mastro usam os tipos de aero.py."""
import bpy, json, os, sys
from mathutils import Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from aero import Malha, R, O
K = O + '/kit'; os.makedirs(K, exist_ok=True)
for a in ('a320', 'b777', 'e195', 'atr'):
    bpy.ops.wm.read_factory_settings(use_empty=True); J = json.load(open(f'{R}/Dados/aeronaves/{a}.json', encoding='utf8'))
    for n, p in [('corpo', (0, 0, 0))] + [(m['m'], m['p']) for m in J['moveis'] if m['m']] + [(n, g['p']) for n, g in J['giros'].items()]:
        f = f'{R}/Dados/gerado/aeronaves/{a}/{n}.glb'
        if not os.path.exists(f): continue
        bpy.ops.import_scene.gltf(filepath=f, merge_vertices=True)
        for o in bpy.context.selected_objects:
            if not o.parent: o.location += V((-p[2], -p[0], p[1]))
    M = [o for o in bpy.data.objects if o.type == 'MESH']; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in M]; bpy.context.view_layer.objects.active = M[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.join(); o = M[0]; bpy.ops.object.transform_apply()
    z = min(v.co.z for v in o.data.vertices); [setattr(v.co, 'z', v.co.z - z) for v in o.data.vertices]
    N = [m.name.split('.')[0] for m in o.data.materials]; S = sorted(set(N)); I = [S.index(N[p.material_index]) for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(bpy.data.materials[n]) for n in S]; o.data.polygons.foreach_set('material_index', I) # 'pintura.003' volta a ser 'pintura'
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 40000 / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.shade_smooth_by_angle(angle=.6)
    x = [v.co.x for v in o.data.vertices]; bpy.ops.export_scene.gltf(filepath=f'{K}/{a}.glb', use_selection=True, export_normals=True); print('HZ', a, len(o.data.polygons), 'faces; nariz', round(max(x), 1), 'cauda', round(min(x), 1), 'altura', round(max(v.co.z for v in o.data.vertices), 1), [m.name for m in o.data.materials], len(o.data.uv_layers), 'uvs', flush=True); assert max(x) > 8 and z < 0
bpy.ops.wm.read_factory_settings(use_empty=True); X, Y = V((1, 0, 0)), V((0, 1, 0))
def roda(M, x, y, r=.38): M.tubo((x, y - .14, r), (x, y + .14, r), r, r, 12, 0, 0); M.tubo((x, y - .15, r), (x, y - .14, r), .02, r * .5, 8, 8, 0); M.tubo((x, y + .14, r), (x, y + .15, r), r * .5, .02, 8, 8, 0)
def faz(n, f): M = Malha(); f(M); print('HZ', n, M.salva(f'{K}/{n}.glb'), 'faces', flush=True)
def carrinhos(M): # trator de bagagem e três carretas
    M.caixa((0, 0, .45), X * 1.5, Y * .75, .55, 14, .03); M.caixa((-.7, 0, 1), X * .5, Y * .7, .35, 14, .03); M.caixa((-.3, 0, 1), X * .08, Y * .6, .5, 0, 0); [M.tubo((q, s, 1), (q, s, 2), .04, .04, 6, 14, .4) for q in (-1.1, .1) for s in (-.65, .65)]; M.caixa((-.5, 0, 2), X * .8, Y * .78, .08, 8, 0); [roda(M, q, s) for q in (-.95, .95) for s in (-.72, .72)]
    for i in range(3):
        c = -4 - i * 3.6; M.caixa((c, 0, .55), X * 1.45, Y * .8, .14, 14, .4); M.caixa((c, 0, 2.05), X * 1.45, Y * .8, .06, 8, 0); [M.tubo((c + q, s, .69), (c + q, s, 2.05), .04, .04, 6, 8, 0) for q in (-1.4, 1.4) for s in (-.75, .75)]; M.tubo((c + 1.4, 0, .5), (c + 2.2, 0, .5), .04, .04, 6, 14, .4); [roda(M, c + q, s, .28) for q in (-1, 1) for s in (-.68, .68)]
        for j in range(7): M.caixa((c - 1.05 + j % 4 * .68, -.36 + j // 4 * .7, .69), X * .29, Y * .26, .45 + (j * 37 % 5) * .13, 14, (j * 31 + i * 17) % 100 / 100)
def escada(M): # caminhonete com escada de passageiros
    M.caixa((0, 0, .5), X * 2.9, Y * .95, .5, 8, 0); M.caixa((2, 0, 1), X * .75, Y * .92, .95, 8, 0); M.caixa((2.35, 0, 1.25), X * .42, Y * .86, .6, 3, 0); [roda(M, q, s, .42) for q in (-1.9, 1.9) for s in (-.9, .9)]
    for i in range(16): M.caixa((-2.9 + i * .33, 0, 1 + i * .17), X * .19, Y * .7, .06, 8, 0)
    for s in (-.72, .72): M.tubo((-3, s, .95), (2.4, s, 3.62), .09, .09, 6, 14, .13); M.tubo((-3, s, 1.95), (2.4, s, 4.62), .035, .035, 6, 8, 0); [M.tubo((-3 + i * 1.08, s, .95 + i * .534), (-3 + i * 1.08, s, 1.95 + i * .534), .03, .03, 6, 8, 0) for i in range(6)]
    M.caixa((2.9, 0, 3.6), X * .6, Y * .75, .08, 8, 0); [M.tubo((2.4, s, 1.9), (2.6, s, 3.6), .07, .07, 6, 14, .4) for s in (-.6, .6)]
def caminhao(M): # comissaria: baú erguido
    M.caixa((0, 0, .7), X * 3.9, Y * 1.1, .3, 14, .4); M.caixa((3.1, 0, 1), X * .85, Y * 1.15, 1.5, 8, 0); M.caixa((3.45, 0, 1.6), X * .52, Y * 1.08, .75, 3, 0); M.caixa((-.9, 0, 2.1), X * 2.9, Y * 1.2, 2.3, 4, .9, 8); M.caixa((-.9, 0, 2.6), X * 2.92, Y * 1.22, .5, 14, .8); [roda(M, q, s, .5) for q in (-2.4, 2.9) for s in (-1, 1)]
    for s in (-.7, .7): M.tubo((-2.8, s, 1), (.8, s, 2.1), .07, .07, 6, 14, .4); M.tubo((.8, s, 1), (-2.8, s, 2.1), .07, .07, 6, 14, .4)
def mastro(M): # +x é o lado do pátio
    M.tubo((0, 0, 0), (0, 0, 1), .6, .6, 12, 13, .5); M.tubo((0, 0, 0), (0, 0, 25), .34, .14, 10, 8, 0); M.caixa((0, 0, 24.6), X * .25, Y * 2.2, .25, 8, 0)
    for i in range(8): y = -1.95 + i % 4 * 1.3; z = 24.9 + i // 4 * .75; M.caixa((.3, y, z), X * .16, Y * .45, .55, 14, .4); M.face([V((.48, y - .4, z + .06)), V((.48, y + .4, z + .06)), V((.48, y + .4, z + .5)), V((.48, y - .4, z + .5))], [(0, 0), (1, 0), (1, 1), (0, 1)], (9, 0))
for f in (carrinhos, escada, caminhao, mastro): faz(f.__name__, f)
