# blender -b --factory-startup -P objetos.py : Cristo, barcos e chama (as plantas saem de plantas.py) -> Dados/gerado/obj_*.glb  (UV1.x = tom, UV1.y = tipo)
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector, noise, Matrix
O = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Dados', 'gerado')); bpy.ops.wm.read_factory_settings(use_empty=True); rng = np.random.default_rng(11)
def salva(nome, bm, liso=60, tipo=None):
    me = bpy.data.meshes.new(nome); bm.normal_update(); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(bpy.data.materials.new('M_' + nome)); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(liso))
    if 'UVMap' not in me.uv_layers: me.uv_layers.new(name='UVMap')
    bpy.ops.export_scene.gltf(filepath=f'{O}/obj_{nome}.glb', use_selection=True, export_yup=True, export_animations=False); print('HZ', nome, len(me.polygons)); return ob
def tubo(bm, S, n=48, dobra=0, eixo=None):
    """S: [(centro, raio a, raio b, expoente)], anéis perpendiculares a eixo."""
    R = []
    for k, (c, a, b, e) in enumerate(S):
        r = []
        for i in range(n):
            t = i / n * 2 * math.pi; x, y = math.cos(t), math.sin(t); f = 1 + dobra * math.sin(t * 11 + .6 * math.sin(k * .7)) * (1 - k / len(S)); u = math.copysign(abs(x) ** (2 / e), x) * a * f; v = math.copysign(abs(y) ** (2 / e), y) * b * f; r.append(bm.verts.new(Vector(c) + (Vector((u, v, 0)) if eixo is None else Vector((u, 0, v)))))
        R.append(r)
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
# Cristo: 30 m + 8 m de pedestal, braços de 28 m ao longo de Y, rosto para +X
bm = bmesh.new(); tubo(bm, [((0, 0, z), a, a, 9) for z, a in ((-6, 6.5), (0, 6.5), (0, 5), (1, 5), (1, 4.2), (7, 3.6), (7, 4), (8, 4))], 32)
tubo(bm, [((x, 0, 8 + z), a, b, 2.6) for z, a, b, x in ((0, 2.3, 3.1, 0), (1.2, 2.1, 2.85, 0), (4, 1.85, 2.5, 0), (8, 1.7, 2.3, 0), (12, 1.65, 2.25, 0), (15, 1.6, 2.3, 0), (18, 1.6, 2.6, 0), (20.5, 1.5, 2.9, 0), (22.3, 1.25, 2.9, 0), (23.4, .95, 1.7, 0), (24.2, .75, .85, .1), (25, .72, .75, .15))], 72, .035)
for s in (-1, 1): # braço com a manga larga caindo
    tubo(bm, [((.05, s * y, 8 + z), a, b, 2.4) for y, z, a, b in ((1, 21.2, 1.35, 2.0), (3.5, 21.3, 1.15, 1.75), (6, 21.35, 1.0, 1.65), (8.5, 21.4, .9, 1.6), (10.8, 21.5, .85, 1.5), (11.6, 21.6, .8, 1.35))], 40, .03, 1); tubo(bm, [((.05, s * y, 8 + z), a, b, 2.2) for y, z, a, b in ((11.4, 21.75, .5, .5), (12.3, 21.8, .42, .4), (12.9, 21.8, .55, .3), (13.7, 21.8, .5, .2), (14.1, 21.8, .2, .1))], 20, 0, 1)
bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1, matrix=Matrix.Translation((.2, 0, 8 + 26.7)) @ Matrix.Diagonal((1.35, 1.2, 1.85, 1))); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=Matrix.Translation((-.45, 0, 8 + 26.2)) @ Matrix.Diagonal((1.25, 1.45, 2.2, 1))); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=Matrix.Translation((1.45, 0, 8 + 26.4)) @ Matrix.Diagonal((.35, .2, .45, 1))); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1, matrix=Matrix.Translation((1.05, 0, 8 + 25.3)) @ Matrix.Diagonal((.55, .6, .8, 1)))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); salva('Cristo', bm, 45)
# barcos: casco, cabine e mastro (UV1.y: 0 casco, 1 cabine)
def barco(nome, L, vela):
    bm = bmesh.new(); S = []
    for t in (0, .15, .4, .7, .88, 1): w = L * .16 * (1 - max(0, t - .4) ** 2 * 2.7); S.append((t, max(w, .05)))
    A = [[bm.verts.new((L * (t - .5), y * w, z + .25 * t ** 3 * L * .2)) for y, z in ((-1, L * .1), (-.75, -.1), (0, -.5), (.75, -.1), (1, L * .1))] for t, w in S]
    for a, b in zip(A, A[1:]):
        for i in range(4): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
        bm.faces.new((a[4], b[4], b[0], a[0]))
    bm.faces.new(A[0]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for x, y, z, a, b, c in [(-.05 * L, 0, L * .15, L * .4, L * .18, L * .1)] + ([(.03 * L, 0, L * .6, .14, .14, L * 1.1), (-.17 * L, 0, L * .24, L * .4, .22, .22)] if vela else [(-.08 * L, 0, L * .24, L * .22, L * .16, L * .08)]): bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((a, b, c, 1)))
    salva(nome, bm, 30)
barco('Veleiro', 10, True); barco('Lancha', 12, False)
# chama: 5 m para trás (-X), mantos concêntricos; UV = (camada, distância)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); N, K = 40, 30
for c, f in enumerate((1, .72, .42)):
    R = [[bm.verts.new((-5 * f ** .5 * t, *(w * .43 * f * (1 - .72 * t ** 1.3) * (1 + .1 * math.sin(t * 24) * (1 - t)) for w in (math.cos(i / N * 6.2832), math.sin(i / N * 6.2832))))) for i in range(N)] for t in [k / K for k in range(K + 1)]]
    for k in range(K):
        for i in range(N):
            F = bm.faces.new((R[k][i], R[k + 1][i], R[k + 1][(i + 1) % N], R[k][(i + 1) % N]))
            for l, t in zip(F.loops, (k, k + 1, k + 1, k)): l[uv].uv = (c / 2, 1 - t / K)
salva('Chama', bm, 180)
