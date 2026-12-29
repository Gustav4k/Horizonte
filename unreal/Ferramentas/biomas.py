"""python biomas.py : bioma nativo de cada ponto do planeta -> Content/Dados/mapa/biomas.png (cinza, 0,05 grau) e flora.json (o que nasce em cada um)
Fonte: Dados/bioma/Ecoregions2017.zip, RESOLVE Ecoregions 2017 (Dinerstein et al.), CC BY 4.0, https://ecoregions.world"""
import cv2, json, os, struct, zipfile, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); W, H = 7200, 3600
T, TV, TS = (.030, .060, .013), (.040, .066, .015), (.060, .066, .022) # verdes: mata, mais claro, seco
OURO, PALHA, CAMPO = (.150, .120, .040), (.190, .160, .080), (.075, .100, .026)
def r(nome, mata, esparsa, arb, cap, arvores, arbusto='Arbusto', va=T, vb=(.034, .064, .015), vc=CAMPO, casca=(.085, .062, .044), flor=0, passo=15, sub=0):
    """mata, esparsa: chance de árvore onde a foto mostra mata e onde mostra terreno aberto; arb, cap: arbusto e capim no aberto; arvores: [malha, peso, escala]; passo: metros entre árvores; sub: chance de sub-bosque debaixo da mata"""
    return dict(nome=nome, mata=mata, esparsa=esparsa, arb=arb, cap=cap, arvores=arvores, arbusto=arbusto, va=va, vb=vb, vc=vc, casca=casca, flor=flor, passo=passo, sub=sub)
A0, A1, A2 = 'Arvore0', 'Arvore1', 'Arvore2'
FLORA = [r('nada', 0, 0, 0, 0, [[A0, 1, 1]]),
  r('floresta tropical', 1, .05, .35, .55, [['Copa0', 4, 1.25], ['Copa1', 4, 1.25], [A1, 2, 1.5], ['Emergente', .5, 1.2], ['Palmito', 2, 1.25], ['Embauba', .4, 1.3], ['Coqueiro', .15, 1.5]], flor=.35, passo=12.5, sub=.8),
  r('mata atlântica', 1, .05, .35, .6, [['Copa0', 4, 1.05], ['Copa1', 3, 1.05], [A0, 2, 1.35], [A2, 2, 1.3], ['Emergente', .25, .95], ['Palmito', 2, 1.1], ['Embauba', .9, 1.2]], flor=1, passo=11.5, sub=.8),
  r('mata tropical seca', .8, .06, .4, .6, [[A0, 2, 1.05], [A2, 3, 1.05], ['Acacia', 1, 1.1]], va=(.050, .066, .018), vc=(.110, .105, .035)),
  r('caatinga', .7, .30, 1.1, .3, [['Jurema', 6, 1.5], ['Mandacaru', 2.6, 1], ['Xique', 2.6, 1.1], ['Umbuzeiro', 1.6, 1.25], ['Torta', .6, .85]], 'Espinho', va=(.070, .076, .030), vb=(.105, .092, .050), vc=PALHA, casca=(.24, .21, .18)),
  r('cerrado', .6, .10, .5, .85, [['Torta', 6, 1.15], [A2, 1.5, .8], ['Coqueiro', .4, 1.1]], va=(.052, .070, .018), vb=(.055, .070, .020), vc=OURO, flor=.8),
  r('campo alagado', .7, .025, .2, .95, [[A2, 2, 1], ['Coqueiro', 2, 1.1], ['Torta', 1, 1.2]], vc=(.080, .105, .025)),
  r('mata de araucárias', .9, .05, .3, .7, [['Araucaria', 3, 1.15], ['Copa0', 2, .9], [A1, 2, 1.1]], va=(.022, .045, .014), passo=11.5, sub=.7),
  r('campo temperado', .5, .006, .08, .95, [[A0, 1, 1], ['Torta', 1, 1.1]], va=TV, vc=(.100, .110, .034)),
  r('savana africana', .5, .06, .35, .9, [['Acacia', 6, 1.2], ['Torta', 2, 1.1], [A2, .6, 1]], 'Espinho', va=(.052, .066, .020), vb=(.070, .076, .028), vc=OURO),
  r('eucaliptos', .85, .05, .4, .55, [['Eucalipto', 6, 1.15], ['Torta', 1, 1.1]], va=(.042, .058, .030), vb=(.055, .066, .034), vc=(.140, .120, .050), casca=(.32, .28, .23), passo=12.5, sub=.5),
  r('floresta temperada', .95, .035, .3, .7, [[A0, 3, 1.35], [A1, 3, 1.4], [A2, 1, 1.3], ['Pinheiro', .8, 1.1], ['Conifera', .6, 1.1], ['Copa0', 3, 1.05], ['Copa1', 2, 1.05]], va=TV, passo=11.5, sub=.5),
  r('floresta de coníferas', 1, .06, .35, .5, [['Conifera', 6, 1.45], ['Pinheiro', 3, 1.35]], va=(.018, .038, .014), passo=9, sub=.5),
  r('taiga', .95, .10, .45, .35, [['Conifera', 7, .95], ['Pinheiro', 2, 1], ['Betula', 1.6, 1]], va=(.017, .034, .014), vb=(.045, .058, .020), vc=(.085, .085, .035), passo=8, sub=.4),
  r('tundra', 0, 0, .10, .45, [['Betula', 1, .3]], vb=(.055, .055, .022), vc=(.105, .090, .040)),
  r('campo de altitude', .25, .008, .16, .75, [['Torta', 1, .8]], vb=(.058, .066, .024), vc=(.130, .115, .045)),
  r('mediterrâneo', .7, .06, .7, .35, [['Torta', 4, 1.15], ['Pinheiro', 3, .95], ['Cipreste', 1, 1]], va=(.046, .058, .026), vb=(.050, .062, .026), vc=(.150, .130, .055)),
  r('deserto', .12, .002, .11, .06, [['Acacia', 1, .75]], 'Espinho', va=(.066, .072, .034), vb=(.105, .098, .055), vc=PALHA),
  r('deserto com cactos', .15, .014, .22, .08, [['Cacto', 5, 1.35], ['Torta', 1, .75]], 'Espinho', va=(.066, .076, .034), vb=(.092, .096, .046), vc=PALHA),
  r('areia nua', 0, 0, .004, .002, [['Acacia', 1, .7]], 'Espinho', vb=(.105, .098, .055), vc=PALHA),
  r('manguezal', 1, .15, .5, .1, [[A2, 5, .75], [A0, 1, .7]], va=(.030, .056, .016), passo=10, sub=.6),
  r('pinhal tropical', .9, .05, .35, .6, [['Pinheiro', 5, 1.4], [A2, 1, 1]], va=(.026, .048, .015), vc=(.110, .110, .035), passo=11, sub=.5),
  r('estepe fria', .2, .003, .25, .55, [['Pinheiro', 1, .7]], 'Espinho', va=(.040, .052, .022), vb=(.090, .096, .055), vc=(.160, .140, .070))]
N = {f['nome']: i for i, f in enumerate(FLORA)}
def receita(e):
    n, b, z = e['ECO_NAME'].lower(), int(float(e['BIOME_NUM'])), e['REALM']; tem = lambda *p: any(q in n for q in p)
    if z == 'Antarctica' or tem('rock and ice'): return 'nada'
    if tem('araucaria'): return 'mata de araucárias'
    if tem('caatinga') and b == 2: return 'caatinga'
    if tem('cerrado', 'llanos', 'guianan savanna', 'beni savanna'): return 'cerrado'
    if tem('uruguayan savanna', 'humid pampas'): return 'campo temperado'
    if tem('serra do mar', 'bahia', 'paraná', 'pernambuco', 'brazilian atlantic'): return 'mata atlântica'
    if tem('atacama', 'sahara desert', 'namib', 'taklimakan', 'south sahara', 'libyan', 'red sea coastal', 'arabian desert', 'arabian sand'): return 'areia nua'
    if z == 'Australasia' and not tem('zealand', 'canterbury', 'fiordland', 'nelson', 'northland', 'westland', 'richmond', 'southland', 'south island', 'north island', 'rakiura', 'chatham', 'new guinea', 'papua', 'guinean', 'caledonia', 'vanuatu', 'solomon', 'sulawesi', 'timor', 'sunda', 'sumba', 'halmahera', 'buru', 'seram', 'banda') and b in (2, 4, 7, 8, 10, 12): return 'eucaliptos'
    if b == 13: return 'deserto com cactos' if tem('sonoran', 'chihuahuan', 'baja', 'tehuac', 'tamaulipan', 'mezquital', 'guajira', 'central mexican') else 'estepe fria' if tem('great basin', 'gobi', 'snake-columbia', 'wyoming', 'colorado', 'junggar', 'alashan', 'kazakh', 'central asian northern', 'caspian', 'qaidam', 'ordos') else 'deserto'
    if b == 7: return {'Afrotropic': 'savana africana', 'Neotropic': 'cerrado'}.get(z, 'mata tropical seca')
    if b == 8: return 'savana africana' if z == 'Afrotropic' else 'estepe fria' if tem('patagonian', 'mongolian', 'kazakh') else 'campo temperado'
    return {1: 'floresta tropical', 2: 'mata tropical seca', 3: 'pinhal tropical', 4: 'floresta temperada', 5: 'floresta de coníferas', 6: 'taiga', 9: 'campo alagado', 10: 'campo de altitude', 11: 'tundra', 12: 'mediterrâneo', 14: 'manguezal'}[b]
def tabela(d):
    n, h, t = struct.unpack('<IHH', d[4:12]); F, p, L = [], 32, []
    while d[p] != 13: F.append((d[p:p + 11].split(b'\0')[0].decode(), d[p + 16])); p += 32
    for i in range(n):
        o, x = h + i * t + 1, {}
        for k, l in F: x[k] = d[o:o + l].decode('cp1252', 'replace').strip(); o += l
        L.append(x)
    return L
def main():
    z = zipfile.ZipFile(f'{R}/Dados/bioma/Ecoregions2017.zip'); E = tabela(z.read('Ecoregions2017.dbf')); s = z.read('Ecoregions2017.shp'); M = np.zeros((H, W), np.uint8); p, conta = 100, {}
    while p < len(s):
        i, l = struct.unpack('>II', s[p:p + 8]); c = s[p + 8:p + 8 + l * 2]; p += 8 + l * 2
        if struct.unpack('<i', c[:4])[0] == 0: continue
        a, t = struct.unpack('<ii', c[36:44]); pa = np.r_[np.frombuffer(c, '<i4', a, 44), t]; q = np.frombuffer(c, '<f8', t * 2, 44 + 4 * a).reshape(-1, 2); f = receita(E[i - 1]); conta.setdefault(f, []).append(E[i - 1]['ECO_NAME'])
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.c_[(q[j:k, 0] + 180) * W / 360, (90 - q[j:k, 1]) * H / 180] * 16 - 8).astype(np.int32) for j, k in zip(pa[:-1], pa[1:])], 255, cv2.LINE_8, 4); M[m > 0] = N[f]
        if f == 'nada': M[m > 0] = 255
    for _ in range(3): d = cv2.dilate(M, np.ones((3, 3), np.uint8)); M = np.where(M == 0, np.where(d == 255, 0, d), M) # costa e ilhas pequenas pegam o bioma do lado
    M[M == 255] = 0; D = f'{R}/Content/Dados/mapa'; cv2.imwrite(f'{D}/biomas.png', M, [cv2.IMWRITE_PNG_COMPRESSION, 9]); json.dump(FLORA, open(f'{D}/flora.json', 'w', encoding='utf8'), ensure_ascii=False)
    for f, v in conta.items(): print(f'{f}: {len(v)} regiões, ex.: {", ".join(v[:4])}')
    em = lambda la, lo: FLORA[M[int((90 - la) * 20), int((lo + 180) * 20)]]['nome']
    for la, lo, f in ((-3, -62, 'floresta tropical'), (-15.8, -47.9, 'cerrado'), (-8.5, -39, 'caatinga'), (-17.5, -57, 'campo alagado'), (-22.9, -43.4, 'mata atlântica'), (-31, -55, 'campo temperado'), (-2.3, 34.8, 'savana africana'), (24, 10, 'deserto'), (62, 100, 'taiga'), (72, 100, 'tundra'), (48.5, 2.5, 'floresta temperada'), (37.5, -5, 'mediterrâneo'), (32, -112, 'deserto com cactos'), (-33.7, 150, 'eucaliptos'), (47.5, -121, 'floresta de coníferas'), (-80, 0, 'nada')): print('ok ' if em(la, lo) == f else 'DIFERENTE', la, lo, em(la, lo), '| esperado', f)
if __name__ == '__main__': main()
