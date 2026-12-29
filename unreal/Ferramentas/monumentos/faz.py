# blender -b --factory-startup -P faz.py -- parte total [id ...]  -> Dados/gerado/monumentos/<id>.glb e ver/<id>.jpg
import numpy as np, sys, os, json, time, traceback, math; A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A); import bpy, bmesh, pecas, rio, mundo
from mathutils import Vector
arg = sys.argv[sys.argv.index('--') + 1:]; parte, total, so = int(arg[0]), int(arg[1]), arg[2:]; CLASSICOS = set('municipalrj candelaria tiradentes biblioteca copapalace gloria penha ilhafiscal amazonas sesp louvre notredame sacre bigben capitolio vaticano florenca brandemburgo colonia santasofia azul towerbridge altino basilio'.split()); S = os.path.join(A, '..', '..', 'Dados', 'gerado', 'monumentos'); os.makedirs(S + '/ver', exist_ok=True)
ids = [l.split('|')[0] for l in open(f'{A}/lista.txt', encoding='utf8') if l.strip()]; ids = [i for i in ids if i != 'cristo']; ids = [i for i in ids if i in so] if so else ids[parte::total]
def assa(ob): # sombra de contato por vértice, com um chão embaixo -> UV 'sombra'.x
    me = ob.data; bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, -.6)); ch = bpy.context.object; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 20; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.world = bpy.data.worlds.new('a'); sc.world.light_settings.distance = 14
    me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color_name = 'ao'; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    c = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes['ao'].data.foreach_get('color', c); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); w = np.empty(len(me.loops) * 2, np.float32); u = me.uv_layers['sombra'].data; u.foreach_get('uv', w); a = c[::4].copy(); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = np.r_[e.reshape(-1, 2), e.reshape(-1, 2)[:, ::-1]]
    for _ in range(12): # vértice enterrado em outra peça sai preto: recebe a média dos vizinhos visíveis
        k = a < .06
        if not k.any(): break
        q = k[e[:, 0]] & ~k[e[:, 1]]; s = np.bincount(e[q, 0], a[e[q, 1]], len(a)); n = np.bincount(e[q, 0], minlength=len(a)); a[n > 0] = s[n > 0] / n[n > 0]
    a[a < .06] = .6; a = .22 + .78 * a
    w[::2] = a[vi]; g = np.empty(len(w), np.float32); me.uv_layers['corB'].data.foreach_get('uv', g); q = (g[1::2] > .5) & (g[1::2] < .57); w[::2][q] = np.maximum(w[::2][q], .9) # vidro não guarda sombra de contato
    u.foreach_set('uv', w); me.color_attributes.remove(me.color_attributes['ao']); bpy.data.objects.remove(ch)
for id in ids:
    try:
        t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); pecas.novo(id in CLASSICOS); f = mundo.barra_ if id == 'barra' else getattr(rio, id, None) or getattr(mundo, id); f(); bm = pecas.bm
        bm.normal_update() # sem normal, a triangulação tapa os vãos dos arcos
        bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4]); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4); abertas = {'opera'}; id in abertas or bmesh.ops.recalc_face_normals(bm, faces=[g for g in bm.faces if any(len(e.link_faces) > 1 for e in g.edges)])
        # faces grandes viram malha fina, para a sombra assada nos vértices ter degradê
        lado = max(1.6, max(v.co.xy.length for v in bm.verts) / 60)
        for _ in range(5):
            E = [e for e in bm.edges if e.calc_length() > lado * 1.6]
            if not E or len(bm.faces) > 450000: break
            bmesh.ops.subdivide_edges(bm, edges=E, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4])
        L = [bm.loops.layers.uv.new(n) for n in ('UVMap', 'sombra', 'corA', 'corB')]; me = bpy.data.meshes.new(id); base = [pecas.PAL[n] for n in pecas.NOMES]
        for g in bm.faces:
            c, r, m = base[g.material_index]; n = g.normal; e = 0 if abs(n.x) > max(abs(n.y), abs(n.z)) else 1 if abs(n.y) > abs(n.z) else 2
            for l in g.loops: p = l.vert.co; l[L[0]].uv = (p.y, p.z) if e == 0 else (p.x, p.z) if e == 1 else (p.x, p.y); l[L[1]].uv = (1, 0); l[L[2]].uv = (c[0], c[1]); l[L[3]].uv = (c[2], r / 2 + .5 * m)
            g.material_index = 1 if pecas.NOMES[g.material_index] == 'luz' else 0
        bm.to_mesh(me); bm.free(); [me.materials.append(bpy.data.materials.new(n)) for n in ('pecas', 'luz')]; ob = bpy.data.objects.new(id, me); bpy.context.scene.collection.objects.link(ob); ob.select_set(True); bpy.context.view_layer.objects.active = ob; assa(ob); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        bpy.ops.export_scene.gltf(filepath=f'{S}/{id}.glb', use_selection=True, export_yup=True, export_animations=False)
        P = [v.co for v in me.vertices]; mn = Vector([min(p[i] for p in P) for i in range(3)]); mx = Vector([max(p[i] for p in P) for i in range(3)]); sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 720, 540
        for k, mt in enumerate(me.materials):
            mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes['Principled BSDF']; u = [nt.nodes.new('ShaderNodeUVMap') for _ in 'ab']; u[0].uv_map, u[1].uv_map = 'corA', 'corB'; s = [nt.nodes.new('ShaderNodeSeparateXYZ') for _ in 'ab']; c = nt.nodes.new('ShaderNodeCombineColor'); iv = nt.nodes.new('ShaderNodeMath'); iv.operation = 'ADD'; iv.inputs[0].default_value = 0
            for x, y in ((u[0].outputs[0], s[0].inputs[0]), (u[1].outputs[0], s[1].inputs[0]), (s[0].outputs[0], c.inputs[0]), (s[0].outputs[1], iv.inputs[1]), (iv.outputs[0], c.inputs[1]), (s[1].outputs[0], c.inputs[2]), (c.outputs[0], b.inputs['Base Color'])): nt.links.new(x, y)
            us = nt.nodes.new('ShaderNodeUVMap'); us.uv_map = 'sombra'; ss = nt.nodes.new('ShaderNodeSeparateXYZ'); mx_ = nt.nodes.new('ShaderNodeVectorMath'); mx_.operation = 'SCALE'; nt.links.new(us.outputs[0], ss.inputs[0]); nt.links.new(c.outputs[0], mx_.inputs[0]); nt.links.new(ss.outputs[0], mx_.inputs['Scale']); nt.links.new(mx_.outputs[0], b.inputs['Base Color'])
            if k: b.inputs['Emission Color'].default_value = (1, .75, .4, 1); b.inputs['Emission Strength'].default_value = 2
        l = bpy.data.lights.new('s', 'SUN'); l.energy = 4; o = bpy.data.objects.new('s', l); o.rotation_euler = (.8, .25, 1.1); sc.collection.objects.link(o); w = sc.world = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.5, .6, .75, 1); bg.inputs[1].default_value = .7
        cam = bpy.data.cameras.new('c'); cam.clip_end = 50000; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; d = Vector((1, -.6, .4)).normalized(); al = (mn + mx) / 2; R = (mx - mn).length * (.42 if mx.x - mn.x > 700 else 1.7); co.location = al + d * R; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.render.image_settings.file_format = 'JPEG'; sc.render.filepath = f'{S}/ver/{id}.jpg'; bpy.ops.render.render(write_still=True)
        print(f'HZ {id} {len(me.polygons)} faces, {mx.x-mn.x:.0f}x{mx.y-mn.y:.0f} m, altura {mx.z:.0f} m, {time.time()-t:.1f}s', flush=True)
    except Exception: print('HZ ERRO', id, traceback.format_exc().replace('\n', ' | ')[-420:], flush=True)
