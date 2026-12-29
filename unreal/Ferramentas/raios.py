"""Tipos de raio: blender -b --factory-startup -P Ferramentas/raios.py -> Dados/gerado/obj_Raio0..5.glb
Medidas em metros, de z=0 (chão) a z=1500 (base da nuvem); os dois horizontais ficam em volta de z=0. O jogo estica até a nuvem.
UV0 = (instante em que a descarga chega ali, 0..1; nível: 0 tronco, 1 galho), UV1 = (grossura, lado 0 ou 1). Cada canal é uma fita quase sem largura, com o sentido do canal guardado na normal: M_Raio vira a fita para a câmera e a engorda conforme a distância."""
import bpy, math, os, random
from mathutils import Vector
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def quebra(r, a, b, solto, menor=11):
    """Caminho em zigue-zague de a até b: cada metade se desvia, em todas as escalas, como o ar que vai se rompendo aos saltos."""
    c = (b - a).length
    if c < menor: return [a]
    d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .5))); m = (a + b) / 2 + d * c * solto; return quebra(r, a, m, solto, menor) + quebra(r, m, b, solto, menor)
def ramos(r, P, t0, t1, w, nivel, quantos, abre, comp, vies, solto, L):
    """Guarda o caminho P e faz brotar galhos dele, que saem no sentido da descarga."""
    n = len(P); L.append((P, t0, t1, w, nivel))
    if nivel > 2: return
    for _ in range(quantos):
        i = int(n * r.uniform(.06, .86)); f = i / n; s = (P[min(n - 1, i + 6)] - P[max(0, i - 6)]).normalized(); lado = s.cross(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))).normalized(); d = (s + lado * r.uniform(*abre) + vies).normalized(); c = comp * r.uniform(.25, 1) * (1 - f * .55)
        ramos(r, quebra(r, P[i], P[i] + d * c, solto) + [P[i] + d * c], t0 + (t1 - t0) * f, min(1, t0 + (t1 - t0) * f + c / 1700), w * r.uniform(.35, .6), nivel + 1, max(1, quantos // 3), abre, comp * .42, vies, solto, L)
def fita(L, nome):
    V, F, U0, U1, N = [], [], [], [], []
    for P, t0, t1, w, nivel in L:
        if len(P) < 3: continue
        b = len(V); n = len(P); x = Vector((1, 0, 0))
        for i, p in enumerate(P):
            s = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized(); x = (x - s * x.dot(s)).normalized(); f = i / (n - 1); g = w * (1 if nivel == 0 else 1 - .8 * f)
            for k in (0, 1): V.append(p + x * (k - .5)); N.append(s); U0.append((t0 + (t1 - t0) * f, 1 - min(1, nivel))); U1.append((g, 1 - k))
        F += [(b + i * 2, b + i * 2 + 1, b + i * 2 + 3, b + i * 2 + 2) for i in range(n - 1)]
    me = bpy.data.meshes.new(nome); me.from_pydata(V, [], F); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N)
    for q, u in (('UVMap', U0), ('UV1', U1)): c = me.uv_layers.new(name=q); [setattr(c.data[l.index], 'uv', u[l.vertex_index]) for l in me.loops] # o glTF guarda 1 - v
    o = bpy.data.objects.new(nome, me); bpy.context.collection.objects.link(o); me.materials.append(bpy.data.materials.get('raio') or bpy.data.materials.new('raio'))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.gltf(filepath=f'{R}/Dados/gerado/obj_{nome}.glb', use_selection=True, export_apply=True); print('HZ raio', nome, len(F), 'faces', len(L), 'canais'); assert len(F) < 60000; return o
def desce(k, dx, quantos, comp, w, solto):
    r = random.Random(k); L = []; a, b = Vector((0, 0, 1500)), Vector((dx, dx * .3, 0)); ramos(r, quebra(r, a, b, solto) + [b], 0, 1, w, 0, quantos, (.45, 1.1), comp, Vector((0, 0, -.25)), solto, L); return L
def deitado(k, bracos, alcance, abertura, w):
    r = random.Random(k); L = []; g = r.uniform(0, 6.28)
    for i in range(bracos):
        a = g + abertura * i / bracos + r.uniform(-.25, .25); b = Vector((math.cos(a), math.sin(a), r.uniform(-.06, .03))) * alcance * r.uniform(.6, 1); ramos(r, quebra(r, Vector(), b, .12, 16) + [b], 0, 1, w, 0, 5, (.4, 1.), alcance * .34, Vector((0, 0, -.05)), .13, L)
    return L
def sobe():
    r = random.Random(77); L = []; b = Vector((40, 10, 420)); ramos(r, quebra(r, Vector(), b, .10) + [b], 0, .3, 1.1, 0, 1, (.3, .6), 200, Vector((0, 0, .5)), .12, L)
    for i in range(5): a = 1.26 * i + r.uniform(-.4, .4); c = b + Vector((math.cos(a) * r.uniform(300, 620), math.sin(a) * r.uniform(300, 620), r.uniform(850, 1080))); ramos(r, quebra(r, b, c, .13) + [c], .3, 1, .75, 0, 4, (.4, .9), 330, Vector((0, 0, .3)), .13, L)
    return L
O = [fita(desce(11, 260, 15, 620, 1, .13), 'Raio0'), # ramificado, o mais comum
     fita(desce(23, -420, 7, 420, .75, .16), 'Raio1'), # fino e torto
     fita(desce(35, 120, 2, 260, 1.7, .085) + [(q[0], *q[1:]) for q in desce(36, 175, 0, 1, .9, .10)], 'Raio2'), # positivo: grosso, quase reto, dois canais juntos
     fita(deitado(4, 6, 2300, 6.28, .8), 'Raio3'), # aranha, corre por baixo da nuvem
     fita(deitado(15, 2, 2600, 6.28, 1.), 'Raio4'), # de nuvem para nuvem
     fita(sobe(), 'Raio5')] # sobe da terra e se abre
import bmesh # prova: engorda só para a foto
m = bpy.data.materials['raio']; m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.6, .7, 1, 1); m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 6
for i, o in enumerate(O):
    uv = o.data.uv_layers['UV1'].data; g = {l.vertex_index: uv[l.index].uv.x for l in o.data.loops}; n = {l.vertex_index: o.data.corner_normals[l.index].vector.copy() for l in o.data.loops}
    for v in o.data.vertices: v.co += n[v.index].cross(Vector((0, 1, 0))).normalized() * (v.index % 2 - .5) * 16 * g.get(v.index, 0)
    if i in (3, 4): o.rotation_euler.x = .9; o.scale = (.3,) * 3; o.location.z = 750
    o.location.x = i * 1500
s = bpy.context.scene; s.world = bpy.data.worlds.new('w'); c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = 9400; c.data.clip_end = 1e5; c.location = (3750, -20000, 750); c.rotation_euler = (math.pi / 2, 0, 0)
e = [x.identifier for x in s.render.bl_rna.properties['engine'].enum_items]; s.render.engine = next(x for x in e if 'EEVEE' in x) if any('EEVEE' in x for x in e) else 'BLENDER_EEVEE'; s.render.resolution_x, s.render.resolution_y = 2000, 360; s.render.filepath = R + '/Saved/Teste/raios.png'; bpy.ops.render.render(write_still=True)
