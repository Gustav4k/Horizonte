"""confere.py [ids...]: acha triângulos de pintura cuja normal suavizada foge da face (manchas de luz). Imprime área ruim e onde está."""
import sys, os, json, struct, glob
import numpy as np
from concurrent.futures import ProcessPoolExecutor
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Dados', 'gerado', 'aeronaves')
def um(d):
    b = open(f'{R}/{d}/corpo.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]
    def le(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]; return np.frombuffer(B, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    ruim = 0; tot = 0; L = []
    for p in J['meshes'][0]['primitives']:
        if J['materials'][p['material']]['name'].split('.')[0] != 'pintura': continue
        P, N, I = le(p['attributes']['POSITION']), le(p['attributes']['NORMAL']), le(p['indices']).reshape(-1, 3); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); a = np.linalg.norm(f, axis=1); f = f / np.maximum(a, 1e-12)[:, None]; a = a / 2
        # triângulo grande e quase plano mostra desvio pequeno com sol baixo
        g = np.degrees(np.arccos(np.clip(np.einsum('ijk,ik->ij', N[I], f), -1, 1))).max(1); m = (g > 25) & (a > 2e-4) | (g > 7) & (a > 4e-3); ruim += a[m].sum(); tot += a.sum(); L += [(a[i], g[i], P[I[i]].mean(0)) for i in np.nonzero(m)[0]]
    assert tot > 0 or d == 'bis14', d + ' sem pintura' # o 14 Bis é só tecido e madeira
    L.sort(key=lambda x: -x[0]); return d, ruim, tot or 1, len(L), [f'{x[0] * 1e4:.0f}cm2 {x[1]:.0f}gr em {np.round(x[2], 2).tolist()}' for x in L[:4]]
if __name__ == '__main__':
    ids = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(R + '/*/corpo.glb'))
    with ProcessPoolExecutor(4) as ex:
        for d, r, t, n, l in sorted(ex.map(um, ids), key=lambda x: -x[1] / x[2]): print(f'{d:12} ruim {r / t * 100:5.2f}%  {n:5} tri | ' + ' ; '.join(l[:3]))
