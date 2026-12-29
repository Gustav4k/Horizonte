"""Grava uma malha em .glb direto do numpy. Entrada: x leste, y norte, z cima (m); a Unreal recebe X leste, Y sul, Z cima."""
import json, struct, numpy as np
def salvar(f, v, tri, uv=None, uv1=None, n=None, nome='m'):
    v = np.asarray(v, np.float32); g = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); tri = np.asarray(tri, np.uint32).reshape(-1)
    bufs = []; views = []; acc = []; off = 0
    def add(a, ct, ty, tgt, mm=False):
        nonlocal off
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); bufs.append(b); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b), 'target': tgt}); off += len(b)
        d = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': ty}
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    at = {'POSITION': add(g, 5126, 'VEC3', 34962, True)}
    if n is not None: n = np.asarray(n, np.float32); at['NORMAL'] = add(np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1), 5126, 'VEC3', 34962)
    if uv is not None: at['TEXCOORD_0'] = add(np.asarray(uv, np.float32), 5126, 'VEC2', 34962)
    if uv1 is not None: at['TEXCOORD_1'] = add(np.asarray(uv1, np.float32), 5126, 'VEC2', 34962)
    idx = add(tri, 5125, 'SCALAR', 34963)
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': nome}], 'materials': [{'name': 'M'}],
         'meshes': [{'name': nome, 'primitives': [{'attributes': at, 'indices': idx, 'material': 0}]}], 'buffers': [{'byteLength': off}], 'bufferViews': views, 'accessors': acc}
    J = json.dumps(j).encode(); J += b' ' * (-len(J) % 4); B = b''.join(bufs)
    open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(J) + 8 + len(B)) + struct.pack('<II', len(J), 0x4E4F534A) + J + struct.pack('<II', len(B), 0x004E4942) + B)
