"""Etiquetas das cabines em inglês: Dados/cabines/chaves.png -> chaves_en.png (mesmo desenho, só as palavras mudam)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dados', 'cabines'); im = Image.open(D + '/chaves.png').convert('RGB'); A = np.asarray(im).astype(int); d = ImageDraw.Draw(im)
def fonte(px, peso='SemiBold'): f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', px); f.set_variation_by_name(peso); return f
CICLO = 'IGNITION ELEC HYD FUEL ICE PRESS LIGHTS RADIO APU PUMP OXY WARN'.split(); K = 2048 / 1932 # caixas medidas numa vista de 1932 pontos
BLOCOS = [(0, 0, 152, 1085, 0), (155, 0, 306, 1085, 2), (310, 0, 593, 963, 0), (597, 0, 880, 963, 0), (883, 0, 1374, 680, 6), (1377, 0, 1869, 680, 6), (245, 1089, 1212, 1250, 6), (0, 1575, 1450, 1650, 0)]
claro = (A.min(2) > 150) & (A.max(2) - A.min(2) < 22); n = 0; F = fonte(11, 'Bold')
for x0, y0, x1, y1, c in BLOCOS:
    x0, y0, x1, y1 = (round(v * K) for v in (x0, y0, x1, y1)); M = claro[y0:y1, x0:x1]; rot = []
    fresta = (abs(A[y0:y1, x0:x1] - (23, 25, 27)).max(2) < 5).mean(1) > .8 # as linhas escuras entre as fileiras de placas
    for y in np.flatnonzero(fresta[:-1] & ~fresta[1:]) + 1:
        xs = np.flatnonzero(M[y + 3:y + 19].any(0)); rot += [(q[0] + x0, q[-1] + x0, y + y0) for q in np.split(xs, np.flatnonzero(np.diff(xs) > 9) + 1) if len(q) > 7]
    for i, (a, b, t) in enumerate(rot):
        for l in range(t + 3, t + 20): d.line([(a - 3, l), (b + 3, l)], fill=im.getpixel((a - 5, l)))
        d.text(((a + b) / 2 + .5, t + 11.5), CICLO[(c + i) % 12], font=F, fill=(233, 239, 239), anchor='mm'); n += 1
    print(len(rot), end=' ')
R = fonte(27, 'SemiBold')
for i, s in enumerate(('COM 1  118.70', 'COM 2  121.50', 'NAV 1  109.30', 'NAV 2  114.00')):
    y = round((1129 + 93.4 * i) * K); x = round(121 * K); px = A[y - 14:y + 15, 24:232]; cor = tuple(int(v) for v in px.reshape(-1, 3)[px.sum(2).argmax()]); d.rectangle((x - 90, y - 15, x + 90, y + 15), fill=tuple(int(v) for v in A[y, 24])); d.text((x, y), s, font=R, fill=cor, anchor='mm')
print(n, 'etiquetas'); im.save(D + '/chaves_en.png')
