# python Ferramentas/lua.py -> Dados/gerado/T_Lua.png: o lado da Lua que se vê da Terra (mares nos lugares de verdade, crateras, raios de Tycho), já com fase; alfa = disco
import os, numpy as np
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); N = 1024; r = np.random.default_rng(69)
y, x = np.mgrid[1.02:-1.02:N * 1j, -1.02:1.02:N * 1j]; d2 = x * x + y * y; z = np.sqrt(np.clip(1 - d2, 0, 1)); P = np.stack([x, y, z], -1)
def ruido(f, k): # ruído suave em 3D, na esfera
    g = r.random((k, k, k)); q = (P * .5 + .5) * f; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); s = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): s = s + g[(i[..., 0] + a) % k, (i[..., 1] + b) % k, (i[..., 2] + c) % k] * np.where(a, t[..., 0], 1 - t[..., 0]) * np.where(b, t[..., 1], 1 - t[..., 1]) * np.where(c, t[..., 2], 1 - t[..., 2])
    return s
fb = sum(ruido(f, 64) * a for f, a in ((5, .5), (11, .27), (23, .14), (47, .09)))
def onde(la, lo): la, lo = np.radians(la), np.radians(lo); return np.array([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)])
# latitude, longitude e raio em graus dos mares
MARES = ((33, -16, 18), (28, 17, 11), (8, 31, 13), (17, 59, 7), (-8, 51, 11), (-15, 35, 6), (-24, -39, 7), (-21, -17, 11), (18, -57, 19), (0, -45, 15), (-10, -23, 9), (56, 0, 8), (56, -25, 7), (13, 4, 5), (57, 25, 6), (-10, -45, 9), (44, -31, 6))
mar = np.zeros_like(x)
for la, lo, g in MARES: a = np.degrees(np.arccos(np.clip(P @ onde(la, lo), -1, 1))); mar = np.maximum(mar, 1 / (1 + np.exp((a - g + (fb - .5) * 16) / .9)))
cor = .80 + .22 * (fb - .5) - mar * (.44 + .20 * (fb - .5)); h = fb * .010 * (1 - .7 * mar)
raios = ((-43, -11, 1.0, 60), (10, -20, .55, 16), (8, -38, .45, 10), (47, -47, .3, 8)) # Tycho, Copérnico, Kepler, Aristarco
for la, lo, f, al in raios:
    c = onde(la, lo); a = np.degrees(np.arccos(np.clip(P @ c, -1, 1))); u = np.cross([0, 1, 0], c); u /= np.linalg.norm(u); v = np.cross(c, u); an = np.arctan2(P @ v, P @ u); s = sum(np.maximum(0, np.cos((an - q) * k)) ** 60 for q, k in zip(r.uniform(0, 6.28, 7), (1, 1, 2, 1, 2, 1, 3)))
    cor += f * (.26 * np.clip(s, 0, 1.3) * np.exp(-a / al) * (.5 + fb) + .14 * np.exp(-(a / 3.2) ** 2))
def cratera(c, g, p):
    global h, cor
    a = np.degrees(np.arccos(np.clip(P @ c, -1, 1))) / g; k = a < 1.7
    if k.any(): h[k] += p * np.where(a[k] < 1, a[k] ** 3 * 1.35 - 1, .35 * np.exp(-(a[k] - 1) * 5)) * (1 - np.exp(-(1.7 - a[k]) * 6))
for _ in range(900):
    c = r.normal(size=3); c[2] = abs(c[2]); c /= np.linalg.norm(c); g = min(4.2, .55 * r.pareto(1.9) + .5); i = int((1.02 - c[1]) / 2.04 * N), int((c[0] + 1.02) / 2.04 * N)
    if mar[min(i[0], N - 1), min(i[1], N - 1)] < .4 or r.random() < .12: cratera(c, g * .75, .0022 * g ** .6)
for la, lo, g in ((-43, -11, 1.6), (10, -20, 1.7), (-58, -14, 3.6), (-9, -2, 2.5), (-14, -2, 1.8), (51, -9, 1.7), (-11, 26, 1.7), (-18, 26, 1.6)): cratera(onde(la, lo), g, .006)
gy, gx = np.gradient(h, 2.04 / N); n = P - np.stack([gx, -gy, 0 * gx], -1) * 1.6; n /= np.linalg.norm(n, axis=-1, keepdims=True)
sol = np.array([.72, .14, .68]); sol /= np.linalg.norm(sol); l = np.clip(n @ sol, 0, 1); lz = np.clip(P @ sol, 0, 1); luz = np.clip(l * 1.05 / (l + np.maximum(z, .12) * .6 + .08), 0, 1.2) * np.clip(lz * 9, 0, 1) # a Lua é poeira: não escurece na borda como bola de gude
c = np.clip(cor * luz, 0, 1)[..., None] * np.array([1., .965, .90]) + .012 * np.array([.6, .75, 1.]); al = np.clip((1 - np.sqrt(d2)) * N / 2.04 / 1.5 + .5, 0, 1)
im = Image.fromarray((np.concatenate([np.clip(c, 0, 1) ** (1 / 2.2), al[..., None]], -1) * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS); im.save(R + '/Dados/gerado/T_Lua.png'); f = Image.new('RGB', im.size, (6, 9, 16)); f.paste(im, (0, 0), im); f.save(R + '/Saved/Teste/lua.png'); assert .15 < c[d2 < 1].mean() < .7
