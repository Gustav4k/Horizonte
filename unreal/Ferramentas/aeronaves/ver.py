# blender -b --factory-startup -P ver.py -- id ... : quatro vistas de cada aeronave já detalhada (lado, cima, frente, trás) em Saved/ver_<id>.jpg, para comparar com fotos
import bpy, sys, os, json, glob, math
from mathutils import Vector
P = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); W, H = 800, 450
for id in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); j = json.load(open(f'{P}/Dados/aeronaves/{id}.json', encoding='utf8')); sc = bpy.context.scene
    for f in glob.glob(f'{P}/Dados/gerado/aeronaves/{id}/*.glb'):
        a = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); g = os.path.basename(f)[:-4]
        if g in j['giros']: p = j['giros'][g]['p']; [setattr(o, 'location', (-p[2], -p[0], p[1])) for o in set(bpy.data.objects) - a if not o.parent]
    for m in bpy.data.materials:
        n = m.name.split('.')[0]; m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF'); N, Lk = m.node_tree.nodes, m.node_tree.links
        if not b: continue
        b.inputs['Roughness'].default_value = .4
        if n == 'pintura': t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{P}/Dados/aeronaves/{id}_cor.png', check_existing=True); Lk.new(t.outputs[0], b.inputs['Base Color'])
        elif n == 'vidro': b.inputs['Base Color'].default_value = (.02, .03, .04, 1); b.inputs['Roughness'].default_value = .08; b.inputs['Alpha'].default_value = 1
        else: # cor guardada em dois canais de UV
            U = [N.new('ShaderNodeUVMap') for _ in 'ab']; C = [N.new('ShaderNodeSeparateXYZ') for _ in 'ab']; c = N.new('ShaderNodeCombineColor')
            for u, s, k in zip(U, C, ('UVMap.002', 'UVMap.003')): u.uv_map = k; Lk.new(u.outputs[0], s.inputs[0])
            Lk.new(C[0].outputs[0], c.inputs[0]); Lk.new(C[0].outputs[1], c.inputs[1]); Lk.new(C[1].outputs[0], c.inputs[2]); Lk.new(c.outputs[0], b.inputs['Base Color'])
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .62, .72, 1)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 3; o = bpy.data.objects.new('s', s); o.rotation_euler = (.5, .35, 0); sc.collection.objects.link(o)
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.clip_end = 5000; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co
    mn, mx = j['bmin'], j['bmax']; al = Vector((-(mn[2] + mx[2]) / 2, 0, (mn[1] + mx[1]) / 2)); D = math.dist(mn, mx); L, E, A = mx[2] - mn[2], mx[0] - mn[0], mx[1] - mn[1]
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.image_settings.file_format = 'JPEG'
    for k, (d, z) in enumerate((((0, 1, .02), max(L, A * W / H) * 1.06), ((0, .001, 1), max(L, E * W / H) * 1.06), ((.8, .62, .3), D * .92), ((-.8, .55, .45), D * .92))):
        d = Vector(d).normalized(); co.location = al + d * D * 3; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); c.ortho_scale = z; sc.render.filepath = f'{P}/Saved/v{k}_{id}.jpg'; bpy.ops.render.render(write_still=True)
    print('HZ ver', id, flush=True)
