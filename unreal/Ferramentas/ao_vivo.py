"""Editor aberto na tela: importa uma aeronave por vez, pinta, põe no pátio /Game/Vitrine e leva a câmera até ela."""
import os, json, glob, time, unreal
os.environ['HZ_FASE'] = 'nada'; exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Ferramentas/montar.py', encoding='utf8').read())
unreal.SystemLibrary.execute_console_command(None, 'r.Shadow.Virtual.Enable 0'); unreal.SystemLibrary.execute_console_command(None, 't.MaxFPS 30') # a sombra virtual de vários aviões juntos travou a placa
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); UE = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); V = unreal.Vector
if EL.does_asset_exist('/Game/Vitrine'): LE.load_level('/Game/Vitrine'); EA.destroy_actors([a for a in EA.get_all_level_actors() if not isinstance(a, unreal.WorldSettings)])
else: LE.new_level('/Game/Vitrine')
l = EA.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 9000), unreal.Rotator(pitch=-38, yaw=150)).get_component_by_class(unreal.DirectionalLightComponent); l.set_mobility(unreal.ComponentMobility.MOVABLE); l.set_editor_property('intensity', 60000.); l.set_editor_property('atmosphere_sun_light', True)
EA.spawn_actor_from_class(unreal.SkyAtmosphere, V()); c = EA.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 5000)).get_component_by_class(unreal.SkyLightComponent); c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property('real_time_capture', True)
p = EA.spawn_actor_from_class(unreal.PostProcessVolume, V()); p.set_editor_property('unbound', True); q = p.get_editor_property('settings')
for k, v in dict(auto_exposure_min_brightness=12., auto_exposure_max_brightness=15.).items(): q.set_editor_property('override_' + k, True); q.set_editor_property(k, v)
p.set_editor_property('settings', q)
ch = EA.spawn_actor_from_object(EL.load_asset('/Engine/BasicShapes/Plane'), V(25000, 25000, 0)); ch.set_actor_scale3d(V(900, 900, 1)); ch.static_mesh_component.create_dynamic_material_instance(0, EL.load_asset('/Engine/BasicShapes/BasicShapeMaterial')).set_vector_parameter_value('Color', unreal.LinearColor(.1, .1, .11, 1))
IDS = sorted((os.path.basename(f)[:-5] for f in glob.glob(R + 'Dados/aeronaves/*.json')), key=lambda d: os.path.getsize(f'{G}aeronaves/{d}/corpo.glb')); IDS.remove('darkstar'); IDS.insert(0, 'darkstar'); N = {'i': 0, 'fase': 0, 't': time.time() + 5}; FOTOS = R + 'Saved/Vitrine/'; os.makedirs(FOTOS, exist_ok=True)
def olha(cam, al): UE.set_level_viewport_camera_info(cam, unreal.MathLibrary.find_look_at_rotation(cam, al))
def poe(d, i):
    x, y = i % 6 * 10000, i // 6 * 10000; J = json.load(open(R + f'Dados/aeronaves/{d}.json', encoding='utf8')); mn, mx = J['bmin'], J['bmax']; z = -mn[1] * 100; S = []
    for a in EL.list_assets('/Game/Aeronaves/' + d):
        n = a.split('/')[-1].split('.')[0]; g = J['giros'].get(n); o = V(-g['p'][2] * 100, g['p'][0] * 100, g['p'][1] * 100) if g else V(); s = EA.spawn_actor_from_object(EL.load_asset(a), V(x, y, z) + o); s.set_actor_label(f'{d}_{n}'); s.set_folder_path(d); S.append(s)
    sobe = -min(b[0].z - b[1].z for b in (s.get_actor_bounds(False) for s in S)); z += sobe # o trem passa do bmin do casco
    for s in S: s.add_actor_world_offset(V(0, 0, sobe), False, False)
    r = max(b - a for a, b in zip(mn, mx)) * 100; al = V(x - (mn[2] + mx[2]) * 50, y, z + (mn[1] + mx[1]) * 50); cam = al + V(.72, -.62, .34) * r * .85; olha(cam, al); return al, r
assert len(IDS) == 36
def passo(dt):
    if N.get('ocupado') or time.time() < N['t']: return # a importação roda a interface por dentro e chamaria de novo
    N['ocupado'] = True
    try: faz()
    finally: N['ocupado'] = False
def faz():
    i = N['i']
    if i >= len(IDS): unreal.unregister_slate_post_tick_callback(H); LE.save_current_level(); log('vivo fim'); return
    d = IDS[i]
    try:
        if N['fase'] == 0:
            mk = f'{G}aeronaves/{d}/importado'
            if not os.path.exists(mk) or os.path.getmtime(mk) < os.path.getmtime(f'{G}aeronaves/{d}/corpo.glb'): aviao(d); vesteAviao(d) # só o que mudou
            N['c'] = poe(d, i); N.update(fase=1, t=time.time() + 5); unreal.SystemLibrary.collect_garbage(); log('vivo', i + 1, 'de', len(IDS), d); return
        f = FOTOS + d + ('_tras' if N['fase'] > 2 else '') + '.png'
        if N['fase'] in (1, 3): os.path.exists(f) and os.remove(f); N.update(fase=N['fase'] + 1, fim=time.time() + 60); unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, f); return
        if not os.path.exists(f) and time.time() < N['fim']: return # a foto sai alguns quadros depois
        if N['fase'] == 2: al, r = N['c']; olha(al + V(-.72, .5, .3) * r * .85, al); N.update(fase=3, t=time.time() + 3); return
    except Exception as e: log('ERRO vivo', d, e)
    N.update(i=i + 1, fase=0, t=time.time() + .5)
H = unreal.register_slate_post_tick_callback(passo)
