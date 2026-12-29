"""Texturas repetíveis dos solos -> Dados/gerado/T_<nome>.png. RGBA: R tom (0 escuro, 1 claro), G e B inclinação em x e y, A altura."""
import os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dados', 'gerado'); N = 2048
FX, FY = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.rfftfreq(N) * N, indexing='ij'); F = np.hypot(FX, FY); YY, XX = np.mgrid[0:N, 0:N].astype(np.float32)
def fbm(r, bet, lo, hi): # ruído em Fourier: já nasce repetível; média 0, desvio 1
    A = np.where((F >= lo) & (F < hi), np.maximum(F, 1) ** -bet, 0); h = np.fft.irfft2(A * np.exp(2j * np.pi * r.random(F.shape)), (N, N)); return (h / h.std()).astype(np.float32)
def borra(a, s): k = int(s * 3) + 1; return cv2.GaussianBlur(np.pad(a, k, mode='wrap'), (0, 0), s)[k:-k, k:-k]
def carimba(a, x, y, raio, f): # soma f(u, v) num quadrado em volta de (x, y), dando a volta na borda
    i = np.arange(-raio, raio + 1); u, v = np.meshgrid(i, i); a[np.ix_((int(y) + i) % N, (int(x) + i) % N)] += f(u.astype(np.float32), v.astype(np.float32))
def riscos(r, n, comp, esp, curva=.5): # lâminas ou folhas em camadas: devolve tom e altura, a de cima cobre a de baixo
    tom = np.zeros((N, N), np.float32); alt = np.zeros((N, N), np.float32); X = r.uniform(0, N, (n, 2)); a = r.uniform(0, 6.283, n); l = r.uniform(*comp, n); c = r.uniform(-curva, curva, n); t = np.clip(r.normal(.5, .2, n), .05, 1)
    for k in range(n):
        s = np.linspace(0, 1, 7); ang = a[k] + c[k] * s; p = X[k] + np.cumsum(np.stack([np.cos(ang), np.sin(ang)], 1), 0) * l[k] / 7; w = max(1, int(r.uniform(*esp))); h = .25 + .75 * k / n
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                q = p + (dx, dy)
                if q.max() < -9 or q[:, 0].min() > N + 9 or q[:, 1].min() > N + 9 or q[:, 0].max() < -9 or q[:, 1].max() < -9: continue
                for j in range(6): cv2.line(tom, *[tuple(int(v) for v in z) for z in q[j:j + 2]], float(t[k] * (.45 + .55 * h) * (.7 + .3 * j / 5)), w, cv2.LINE_AA); cv2.line(alt, *[tuple(int(v) for v in z) for z in q[j:j + 2]], float(h * (.6 + .4 * j / 5)), w, cv2.LINE_AA)
    return tom, alt
def salva(nome, tom, alt, forca):
    alt = (alt - alt.min()) / np.ptp(alt); gx, gy = [(np.roll(alt, -1, i) - np.roll(alt, 1, i)) * forca for i in (1, 0)]; n = np.sqrt(gx * gx + gy * gy + 1); c = lambda v: np.clip(v * 255, 0, 255).astype(np.uint8)
    assert abs(tom[:, 0] - tom[:, -1]).mean() < .25, nome + ' não emenda'
    cv2.imwrite(f'{O}/T_{nome}.png', np.dstack([c(.5 - gy / n * .5), c(.5 - gx / n * .5), c(tom), c(alt)])); return nome, float(tom.mean()), float(np.hypot(gx, gy).mean())
def molda(r, alt, n, raio, fundo, borda): # pisa ou revolve: cada marca refaz o chão embaixo dela, a última vale; é a sobreposição que parece pisoteio
    for _ in range(n):
        L = r.uniform(*raio); B = L * r.uniform(.38, .55); a = r.uniform(0, 6.283); ca, sa = np.cos(a), np.sin(a); R = int(L * 1.7) + 2; i = np.arange(-R, R + 1); u, v = np.meshgrid(i, i); x, y = (u * ca + v * sa) / L, (v * ca - u * sa) / B; y = y * (1 + .35 * x) + r.uniform(-.25, .25) * x * x
        d = np.hypot(x, y) * (1 + .10 * np.sin(np.arctan2(y, x) * 3 + r.uniform(0, 6))); ix = np.ix_((int(r.uniform(0, N)) + i) % N, (int(r.uniform(0, N)) + i) % N); A = alt[ix]; dentro = 1 / (1 + np.exp((d - .92) * 13)); f = r.uniform(.55, 1.15); alt[ix] = A * (1 - dentro * .85) + dentro * (.85 * A.mean() - fundo * f * (1 + .35 * x)) + borda * f * np.exp(-((d - 1.18) / .20) ** 2) * (.6 + .5 * np.sin(np.arctan2(y, x) * 2 + a))
def pedras(r, tom, alt, n, raio, claro): # seixos meio enterrados, cada um com a sua cor
    for _ in range(n):
        R = raio[0] * (raio[1] / raio[0]) ** (r.random() ** 2.2); q = r.uniform(.6, 1); a = r.uniform(0, 6.283); ca, sa = np.cos(a), np.sin(a); w = int(R * 1.4) + 2; i = np.arange(-w, w + 1); u, v = np.meshgrid(i, i); x, y = (u * ca + v * sa) / R, (v * ca - u * sa) / (R * q); d = (np.abs(x) ** 2.6 + np.abs(y) ** 2.6) ** (1 / 2.6) * (1 + .08 * np.sin(3 * np.arctan2(y, x) + a)); ix = np.ix_((int(r.uniform(0, N)) + i) % N, (int(r.uniform(0, N)) + i) % N)
        A, T = alt[ix], tom[ix]; m = d < 1; h = np.sqrt(np.clip(1 - d * d, 0, 1)) * R; T[(d >= 1) & (d < 1.25)] *= .72; A[m] = (A.mean() + h * .75)[m]; T[m] = np.clip(r.uniform(*claro) + .10 * x, 0, 1)[m]; alt[ix], tom[ix] = A, T
def cava(alt, s): return np.clip((alt - borra(alt, s)) / (alt.std() + 1e-6), -2.5, 2.5) # positivo na crista, negativo no fundo
# alturas dos solos em pixels da própria textura: a inclinação que o material usa é a real
def salvaReal(nome, tom, alt, k=1.):
    a = np.clip((alt - np.percentile(alt, .05)) / (np.percentile(alt, 99.95) - np.percentile(alt, .05)), 0, 1); return salva(nome, tom, a, np.ptp(np.percentile(alt, (.05, 99.95))) / 2 * k)
def areia(): # 6 m (2,9 mm por ponto): areia fofa pisoteada, ondinhas do vento onde ninguém passou, conchas e gravetos
    r = np.random.default_rng(1); w = fbm(r, 1.7, 1, 24); o = ((YY * 34 + XX * 6) / N + w * .55) % 1; ond = np.where(o < .72, o / .72, (1 - o) / .28) ** 1.3; livre = np.clip(.35 + .9 * fbm(r, 2, 1, 5), 0, 1); alt = fbm(r, 1.7, 2, 90) * 9 + ond * 13 * livre
    molda(r, alt, 620, (36, 60), 17, 6); alt = borra(alt, 6) * .75 + borra(alt, 2.5) * .25; molda(r, alt, 260, (38, 54), 15, 6); alt = borra(alt, 2.6); alt += fbm(r, 1, 40, 700) * .8 + fbm(r, 0, 400, 1024) * .10; c1, c2 = cava(alt, 5), cava(alt, 26)
    tom = np.clip(.53 + .055 * c1 + .06 * c2 + .05 * fbm(r, 1.6, 2, 40) + .05 * fbm(r, .1, 250, 1024), 0, 1); pedras(r, tom, alt, 900, (1.6, 6), (.15, 1)); t, h = riscos(r, 90, (16, 60), (1, 4), .6); m = h > .05; tom[m] = (.10 + .22 * t)[m]; alt[m] += 3; return salvaReal('Areia', tom, alt)
def terra(): # 5 m: terra vermelha seca, com torrões, rachaduras, pedrinhas e palha
    r = np.random.default_rng(6); alt = fbm(r, 1.45, 2, 500) * 11; x = np.abs(fbm(r, 1.2, 14, 260)); alt += np.minimum(x, 1.2) * 9; molda(r, alt, 700, (12, 46), 9, 6); f1, f2 = np.abs(fbm(r, 1.5, 7, 220)), np.abs(fbm(r, 1.4, 16, 400)); fr = np.exp(-(f1 / .045) ** 2) * np.clip(.4 + .8 * fbm(r, 1.8, 1, 7), 0, 1) + .5 * np.exp(-(f2 / .04) ** 2) * np.clip(fbm(r, 1.8, 1, 9), 0, 1); alt = alt - fr * 9 + fbm(r, .6, 80, 900) * 1.6
    tom = np.clip(.45 + .08 * cava(alt, 4) + .08 * cava(alt, 22) + .08 * fbm(r, 1.5, 2, 60) + .06 * fbm(r, .2, 200, 1024) - .22 * fr, 0, 1); pedras(r, tom, alt, 3000, (2, 15), (.3, .75)); t, h = riscos(r, 700, (18, 70), (1, 3), .5); m = h > .05; tom[m] = (.45 + .5 * t)[m]; alt[m] += 2.5; return salvaReal('Terra', tom, alt)
def relevo(): # 48 m (2,3 cm por ponto): o que se vê do ar. Sulcos de enxurrada, montinhos, moitas ralas e trilhas; R = marca de umidade e sujeira
    r = np.random.default_rng(7); w = fbm(r, 1.9, 1, 14); alt = fbm(r, 1.75, 2, 400) * 9; sul = np.abs(fbm(r, 2, 4, 60) + .25 * w); vale = np.exp(-(sul / .20) ** 2); alt -= vale * 13 * np.clip(.5 + .5 * fbm(r, 1.8, 1, 6), 0, 1); molda(r, alt, 900, (10, 42), 5, 4); molda(r, alt, 3000, (4, 11), 2.5, 1.4); alt = borra(alt, 1.6) + fbm(r, .8, 90, 900) * .8
    return salvaReal('Relevo', np.clip(.5 + .10 * cava(alt, 6) + .10 * cava(alt, 40) + .09 * fbm(r, 1.4, 2, 200) - .16 * vale, 0, 1), alt)
def grama(): # 3 m
    r = np.random.default_rng(2); tom, alt = riscos(r, 52000, (22, 62), (2, 5)); m = fbm(r, 1.5, 2, 30); return salva('Grama', np.clip(tom * (1 + .16 * m), 0, 1), alt * .8 + .08 * m, 2.6)
def folhas(): # 4 m: chão da mata, terra escura com folhas secas e gravetos
    r = np.random.default_rng(3); terra = fbm(r, 1.1, 4, 700); tom = np.clip(.16 + .07 * terra, 0, 1); alt = .25 + .06 * terra
    for k in range(5200):
        a, L, B, t, q = r.uniform(0, 6.28), r.uniform(12, 34), r.uniform(.32, .5), np.clip(r.normal(.5, .22), .1, 1), r.uniform(-.3, .3); ca, sa = np.cos(a), np.sin(a); R = int(L) + 2; i = np.arange(-R, R + 1); u, v = np.meshgrid(i, i); x, y = (u * ca + v * sa) / L, (v * ca - u * sa) / L; dentro = np.abs(y) < B * (1 - x * x) * (np.abs(x) < 1); ix = np.ix_((int(r.uniform(0, N)) + i) % N, (int(r.uniform(0, N)) + i) % N)
        nerv = 1 - .35 * (np.abs(y) < .035); T, H = tom[ix], alt[ix]; T[dentro] = (t * nerv * (.75 + .5 * (y / B * q + .5)))[dentro]; H[dentro] = (.35 + .5 * k / 5200 + q * y + .12 * x * x)[dentro]; tom[ix], alt[ix] = T, H
    t2, a2 = riscos(r, 260, (50, 170), (3, 7), .3); m = a2 > .05; tom = np.where(m, t2 * .7, tom); alt = np.where(m, .75 + a2 * .3, alt); return salva('Folhas', tom, alt, 3)
def rocha(): # 14 m: gnaisse, com faixas, fraturas e manchas de líquen
    r = np.random.default_rng(4); a, b = fbm(r, 1.9, 2, 500), fbm(r, 1.5, 6, 900); P = r.uniform(0, N, (170, 2)); w1, w2 = fbm(r, 1.7, 3, 60) * 34, fbm(r, 1.7, 3, 60) * 34; d1 = np.full((N, N), 1e9, np.float32); d2 = d1.copy()
    for px, py in P: # distância às duas sementes mais próximas: a fronteira entre elas é a fratura
        dx, dy = np.abs(XX + w1 - px) % N, np.abs(YY + w2 - py) % N; d = np.hypot(np.minimum(dx, N - dx), np.minimum(dy, N - dy) * .7); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    fr = np.exp(-((d2 - d1) / 7) ** 2) * np.clip(.5 + .6 * fbm(r, 1.5, 2, 12), 0, 1); faixa = np.sin(YY / N * 6.2832 * 9 + a * 1.6 + w1 * .02); liq = np.clip(fbm(r, 1.3, 8, 200) - .9, 0, 1)
    return salva('Rocha', np.clip(.5 + .11 * b + .07 * faixa - .36 * fr + .22 * liq, 0, 1), a * .22 + b * .10 - fr * .5, 22)
def piso(): # 6 m: placas de cimento, juntas, trincas e manchas
    r = np.random.default_rng(5); n = 4; q = N // n; ux, uy = XX % q, YY % q; j = np.minimum(np.minimum(ux, q - ux), np.minimum(uy, q - uy)); junta = np.exp(-(j / 5) ** 2); placa = r.uniform(-.1, .1, (n, n))[(YY // q).astype(int), (XX // q).astype(int)]; m, g = fbm(r, 1.6, 2, 80), fbm(r, .5, 60, 1000); tr = np.exp(-(np.abs(fbm(r, 1.8, 2, 200)) / .012) ** 2) * (fbm(r, 1.6, 1, 6) > .5)
    return salva('Piso', np.clip(.52 + placa + .09 * m + .05 * g - .34 * junta - .28 * tr, 0, 1), .06 * g + placa * .8 - junta * .7 - tr * .5, 9)
if __name__ == '__main__':
    with ProcessPoolExecutor(5) as p:
        for f in [p.submit(k) for k in (areia, terra, relevo, grama, folhas, rocha, piso)]: print(f.result(), flush=True)
