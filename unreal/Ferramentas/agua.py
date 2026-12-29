"""Malha do mar (UV0 = metros leste/norte, UV1 = coordenada da textura do terreno) e o ruído repetível que todos os materiais usam."""
import os, sys, json, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *; import glb
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dados', 'gerado'); g = json.load(open(f'{O}/grade.json'))
s = np.sign(np.linspace(-1, 1, 161)) * np.abs(np.linspace(-1, 1, 161)) ** 2 * 90000; X, Y = np.meshgrid(s, s); la = np.radians(LAT0 + Y / KY); n = 2 ** Z
U = (((LON0 + X / KX + 180) / 360 * n) - g['X0']) * 256 / g['w']; V = ((1 - np.arcsinh(np.tan(la)) / np.pi) / 2 * n - g['Y0']) * 256 / g['h']; m = len(s); I = np.arange(m * m).reshape(m, m)
t = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[:-1, :-1], I[1:, 1:], I[1:, :-1]], 2).reshape(-1, 3); P = np.stack([X, Y, X * 0], 2).reshape(-1, 3)
a = P[t[0]]; assert np.cross(a[1] - a[0], a[2] - a[0])[2] > 0
glb.salvar(f'{O}/Agua.glb', P, t, np.stack([X, -Y], 2).reshape(-1, 2), np.stack([U, V], 2).reshape(-1, 2), np.tile([0, 0, 1], (m * m, 1)), 'Agua')
r = np.random.default_rng(4); N = 1024
def fbm(bet, lo, hi): # ruído em Fourier: já nasce repetível
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N)); A = np.where((f >= lo) & (f < hi), np.maximum(f, 1) ** -bet, 0); h = np.fft.ifft2(A * np.exp(2j * np.pi * r.random((N, N)))).real; return h / h.std()
a, b, h = fbm(1.6, 1, 400), fbm(.9, 24, 500), fbm(2.0, 3, 200); gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); k = 40 / np.hypot(gx, gy).std() * .5
c = lambda v: np.clip(v, 0, 255).astype(np.uint8); cv2.imwrite(f'{O}/T_Ruido.png', np.dstack([c(128 - gx * k), c(128 + b * 42), c(128 + a * 42), c(128 - gy * k)])) # RGBA: R fbm largo, G fino, B inclinação em x, A em y
print('mar', len(t), 'tri')
