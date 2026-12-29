import pecas
from pecas import *
from rio import rodagig, igreja
# --- Brasil
def congresso():
    cx(0, 0, 0, 80, 200, 9, 'branco'); cx(0, 0, 9, 84, 206, .8, 'branco'); janelas(-98, 98, 40, 1, 7, 50, 1, 'vidro', .85, .9); domo(0, -52, 9.8, 18, 'branco', 11); torno(0, 52, 9.8, [(10, 0), (17, 3), (25, 9), (27, 11), (25.5, 11), (9, 2)], 'branco', 48)
    for s in (-1, 1): cx(-75, s * 9, 0, 40, 10, 100, 'branco')
    for s in (-1, 1):
        with em(-75, s * 9, giro=90): janelas(-19, 19, 5, 3, 94, 10, 28, 'vidro', .85, .7); janelas(-19, 19, -5, 3, 94, 10, 28, 'vidro', .85, .7)
    cx(-75, 0, 44, 10, 9, 8, 'branco'); cx(60, 0, 0, 40, 14, 4.5, 'claro', (.9, 1)); cx(-75, 0, -.5, 90, 60, .7, 'agua')
def catedralbsb():
    P = [(35, 0), (24, 8), (15, 18), (12, 26), (14, 33), (19, 40)]; torno(0, 0, 0, [(r - 1.2, z) for r, z in P[:5]], 'vidroclaro', 48); cil(0, 0, 32, 10.5, .8, 'branco')
    for i in roda(16): [barra((a[0], 0, a[1]), (b[0], 0, b[1]), 1.3 - .16 * k, 'branco', 6, 1.3 - .16 * (k + 1)) for k, (a, b) in enumerate(zip(P, P[1:]))]
    barra((0, 0, 33), (0, 0, 45), .2, 'aco'); barra((0, -2, 42), (0, 2, 42), .2, 'aco'); torno(0, 0, -.5, [(48, 0), (48, .6)], 'agua', 48); [cx(60 + k * 9, 14, 0, 1.4, 1.4, 4, 'escuro') for k in range(4)]; cx(48, -40, 0, 2, 14, 20, 'branco')
def pontejk(): # três arcos de 240 m que cruzam a pista na diagonal
    cx(0, 0, 15, 1200, 24, 2.5, 'claro'); cx(0, 0, 17.5, 1200, 22, .15, 'asfalto')
    for i in range(3):
        s = 1 if i % 2 else -1; x0 = -360 + 240 * i; f = lambda t: (x0 + 240 * t, s * 16 * (1 - 2 * t), 2 + 58 * 4 * t * (1 - t) + 1); linha([f(k / 30) for k in range(31)], 2.4, 'branco', 8)
        for k in range(5, 26): t = k / 30; p = f(t); barra(p, (p[0], -s * 11 if t < .5 else s * 11, 17), .18, 'aco', 4)
    for x in (-540, -480, -420, -360, -120, 120, 360, 420, 480, 540): cx(x, 0, -8, 5, 18, 23, 'concreto')
def torretvbsb(): treli([(22, 0), (14, 25)], 1.4, 'concreto', .8); cx(0, 0, 25, 34, 34, 6, 'vidro'); cx(0, 0, 31, 36, 36, 1, 'claro'); treli([(6, 32), (5, 55), (4, 80)], .7, 'aco'); cx(0, 0, 75, 14, 14, 4, 'vidro'); treli([(4, 80), (3, 110), (2, 145), (1.2, 185)], .5, 'aco'); barra((0, 0, 185), (0, 0, 224), .6, 'vermelho')
def alvorada():
    cx(0, 0, 1, 30, 105, 8, 'vidro'); cx(0, 0, 9, 40, 112, 1, 'branco'); cx(0, 0, 0, 42, 114, 1, 'marmore'); cx(60, 0, -.2, 40, 90, .5, 'agua')
    for s in (-1, 1): [par([(y - 5, 1), (y - 2.2, 2.6), (y - .5, 9), (y + .5, 9), (y + 2.2, 2.6), (y + 5, 1), (y, 1.8)], s * 19 - .4, s * 19 + .4, 'branco') for y in range(-50, 51, 10)]
    cx(-5, 72, 0, 12, 10, 1, 'marmore'); torno(-5, 72, 1, [(5, 0), (5, 5), (3.4, 11)], 'branco', 20)
def masp():
    for s in (-1, 1): cx(0, s * 37, 0, 24, 4, 24, 'vermelho'); [cx(t * 9, s * 37, 0, 2.5, 4.2, 25, 'vermelho') for t in (-1, 1)]
    [cx(t * 9, 0, 22, 2.5, 78, 2.5, 'vermelho') for t in (-1, 1)]; cx(0, 0, 8, 27, 70, 14, 'concreto'); [janelas(-34, 34, t * 13.5, 9, 12, 24, 2, 'vidro', .92, .85) for t in (-1, 1)]; cx(0, 0, -8, 40, 78, 8, 'concreto')
def estaiada(): # torre em X de 138 m e duas pistas em curva
    for s in (-1, 1): barra((0, s * 38, 0), (0, -s * 22, 138), 3.6, 'concreto', 4, 2.6)
    barra((0, -10, 77), (0, 10, 77), 3, 'concreto', 4); barra((0, -34, 12), (0, 34, 12), 3, 'concreto', 4); barra((0, -36, 24), (0, 36, 24), 3, 'concreto', 4)
    for s, h in ((-1, 12), (1, 24)):
        q = [(x, s * (14 + (x / 145) ** 2 * 45), h + 1.6) for x in range(-145, 146, 10)]; aneis([[(x, y + d, z + e) for d, e in ((-8, 0), (-8, -2), (8, -2), (8, 0))] for x, y, z in q], 'concreto'); aneis([[(x, y + d, z + e) for d, e in ((-7.4, .1), (-7.4, 0), (7.4, 0), (7.4, .1))] for x, y, z in q], 'asfalto')
        for i, p in enumerate(q):
            if abs(p[0]) > 15: k = abs(p[0]) / 145; [barra(p[:1] + (p[1] + d,) + p[2:], (0, s * (2 + 17 * k), 80 + 54 * k), .22, 'amarelo', 4) for d in (-6, 6)]
def altino(): cx(0, 0, 0, 40, 40, 70, 'claro'); [janelas(-19, 19, s * 20, 6, 62, 11, 17) for s in (-1, 1)]; cx(0, 0, 70, 30, 30, 40, 'claro'); [janelas(-14, 14, s * 15, 72, 36, 8, 10) for s in (-1, 1)]; cx(0, 0, 110, 20, 20, 22, 'claro'); [janelas(-9, 9, s * 10, 112, 18, 5, 5) for s in (-1, 1)]; cx(0, 0, 132, 11, 11, 13, 'claro', (.8, .8)); cil(0, 0, 145, 3.5, 6, 'claro'); agulha(0, 0, 151, 2.5, 10, 'aco')
def sesp(): gotica(105, 44, 28, (62, 34), 'claro', 'verde'); cil(-16, 0, 28, 13, 16, 'claro', n=8); domo(-16, 0, 44, 13, 'verde', 16, lant=6, nerv=8)
def obeliscosp(): cx(0, 0, 0, 34, 34, 3, 'grama', (.8, .8)); cx(0, 0, 3, 9, 7, 66, 'marmore', (.65, .65)); cx(0, 0, 69, 5.8, 4.5, 3, 'marmore', (.1, .1))
def farol(z, h, faixas, r=3): 
    n = len(faixas); [cil(0, 0, z + h * i / n, r - r * .3 * i / n, h / n, c, r - r * .3 * (i + 1) / n) for i, c in enumerate(faixas)]; cil(0, 0, z + h, r * .95, .5, 'claro'); cil(0, 0, z + h + .5, r * .5, 2.4, 'luz'); domo(0, 0, z + h + 2.9, r * .55, 'escuro')
def barra_(): poli([(36, 0), (20, 14), (12, 32), (-6, 20), (-34, 22), (-24, 0), (-34, -22), (-6, -20), (12, -32), (20, -14)], -4, 11, 'claro', .95); cx(-10, 0, 7, 24, 18, 5, 'branco'); telhado(-10, 0, 12, 24, 19, 3, 'telha'); farol(7, 19, ['branco', 'escuro'] * 3)
def amazonas():
    cx(-5, 0, 0, 74, 38, 17, 'rosa'); cx(-10, 0, 17, 40, 32, 7, 'rosa'); telhado(-28, 0, 17, 26, 36, 5, 'telha'); cx(34, 0, 0, 8, 26, 19, 'claro'); colunas((38.5, -11, 6), (38.5, 11, 6), 8, .55, 9, 'marmore'); frontao(33, 39, 25, 17, 5, 'claro'); [janelas(-17, 17, 32.2, 1, 15, 7, 2, l=.4)]; cil(-4, 0, 24, 10, 3, 'claro')
    torno(-4, 0, 27, [(10 * cos(pi / 2 * k / 10), 11 * sin(pi / 2 * k / 10)) for k in range(11)], 'verde', 36); 
    for i in range(18):
        t = 2 * pi * i / 18; q = [(-4 + 10.1 * cos(pi / 2 * k / 8) * cos(t), 10.1 * cos(pi / 2 * k / 8) * sin(t), 27 + 11.1 * sin(pi / 2 * k / 8)) for k in range(9)]; linha(q, .3, ('amarelo', 'azul', 'ouro')[i % 3], 4)
    cil(-4, 0, 38, 1.8, 3, 'claro'); domo(-4, 0, 41, 1.9, 'ouro')
def gasometro(): cx(0, 0, 0, 34, 88, 24, 'claro'); [janelas(-42, 42, s * 17, 3, 19, 14, 3, l=.5) for s in (-1, 1)]; torno(0, 50, 0, [(4.6, 0), (3.6, 60), (3, 112), (3.6, 114), (3.4, 117)], 'claro', 24)
def pampulha(): 
    def ab(x0, x1, y, w, h, c): aneis([[(x, y + w * k / 12, h * (1 - (k / 12) ** 2) * f) for k in range(-12, 13)] for x, f in ((x0, 1), (x1, 1))], c)
    ab(-12, 16, 0, 8, 11, 'branco'); ab(-18, -12, 0, 9, 13, 'branco'); [ab(-18, -11, y, w, h, 'branco') for y, w, h in ((14, 5, 7), (-13, 4.5, 6), (23, 4.5, 6), (-21, 4, 5))]; aneis([[(x, 27 * k / 12 + 1, .2 + 7 * abs(sin(k * .62))) for k in range(-12, 13)] for x in (-18.4, -18.2)], 'azul'); janelas(-5, 5, 16, 0, 7, 8, 1, 'vidro', .7, .9); cx(18, -13, 0, 2.6, 1.6, 16, 'azul', (1.5, 1)); cx(18, 0, 3.4, 10, 5, .3, 'branco', (1, 1))
def mon(): cx(0, 0, 0, 12, 12, 12, 'amarelo'); aneis([[(x, 35 * cos(t), 21 + 10.5 * sin(t)) for t in [2 * pi * k / 48 for k in range(48)]] for x in (-15, 15)], 'branco'); [aneis([[(x, 32 * cos(t), 21 + 8.8 * sin(t)) for t in [2 * pi * k / 48 for k in range(48)]] for x in (s * 15, s * 15.2)], 'vidro') for s in (-1, 1)]; cx(-70, 0, 0, 40, 200, 12, 'branco'); [janelas(-98, 98, -50, 2, 8, 40, 1, 'vidro', .9, .8)]; linha([(12 + 4 * k, 8 * sin(k * .7), .2 + 9 * (1 - k / 11)) for k in range(12)], 1.2, 'branco', 4); cx(30, 0, -.3, 60, 90, .5, 'agua')
def encantado(): cristo_(37.5, 6, 'claro')
# --- Europa
def louvre():
    cx(0, 0, 0, 35.4, 35.4, 21.6, 'vidroclaro', (.01, .01))
    for i in roda(4): [barra((17.75, y, 0), (17.75 * (1 - (1 - abs(y) / 17.75)), y, 21.6 * (1 - abs(y) / 17.75)), .09, 'aco', 4) for y in [-17.7 + 35.4 * k / 18 for k in range(19)]]; [barra((17.75 * (1 - k / 12), -17.7 * (1 - k / 12), 21.6 * k / 12), (17.75 * (1 - k / 12), 17.7 * (1 - k / 12), 21.6 * k / 12), .09, 'aco', 4) for k in range(12)]
    [cx(a, b, 0, 7, 7, 4.5, 'vidroclaro', (.01, .01)) for a, b in ((0, 32), (0, -32), (-32, 0))]; cx(-10, 95, 0, 190, 28, 24, 'claro'); cx(-10, -95, 0, 190, 28, 24, 'claro'); cx(-100, 0, 0, 28, 215, 24, 'claro')
    for s in (-1, 1): cx(-10, s * 95, 24, 186, 22, 8, 'cinza', (.97, .4))
    cx(-100, 0, 24, 26, 210, 8, 'cinza', (.4, .97)); [cx(-100, y, 0, 34, 34, 32, 'claro') for y in (-95, 0, 95)]; [cx(-100, y, 32, 32, 32, 12, 'cinza', (.6, .6)) for y in (-95, 0, 95)]; janelas(-78, 78, -86, 3, 18, 26, 2, l=.4)
def notredame(): gotica(128, 42, 35, (69, 0), 'claro', 'cinza', 60)
def sacre():
    cx(0, 0, 0, 70, 34, 20, 'branco'); cx(28.3, 0, 0, 14, 36, 22, 'branco'); arcada(-12, 12, 36, 3, 0, 13, 3, 'branco'); cil(-5, 0, 20, 10, 28, 'branco'); domo(-5, 0, 48, 10.5, 'branco', 24, lant=12, nerv=16); [(cil(-5 + a * 15, b * 15, 20, 4.5, 12, 'branco'), domo(-5 + a * 15, b * 15, 32, 4.8, 'branco', 11, lant=6, nerv=10)) for a in (-1, 1) for b in (-1, 1)]; cx(-36, 0, 0, 13, 13, 66, 'branco'); domo(-36, 0, 66, 6.5, 'branco', 14, lant=6); [cx(40 + k * 5, 0, -2 - k * 2.4, 5, 24, 2.4, 'claro') for k in range(8)]
def towerbridge():
    for s in (-1, 1):
        x = s * 38; cx(x, 0, -6, 21, 40, 14, 'pedra'); cx(x, 0, 8, 17, 18, 40, 'claro'); [cil(x + a * 8.5, b * 9, 8, 2, 45, 'claro', n=8) for a in (-1, 1) for b in (-1, 1)]; [agulha(x + a * 8.5, b * 9, 53, 2.1, 10, 'cinza') for a in (-1, 1) for b in (-1, 1)]; cx(x, 0, 48, 16, 17, 14, 'cinza', (.25, .1)); agulha(x, 0, 62, 1, 5, 'ouro')
        with em(x, giro=90): janelas(-6, 6, 9, 16, 30, 3, 4, l=.4)
        with em(x, giro=-90): janelas(-6, 6, 9, 16, 30, 3, 4, l=.4)
        x2 = s * 126; cx(x2, 0, -2, 12, 18, 26, 'claro'); cx(x2, 0, 24, 11, 16, 8, 'cinza', (.3, .1)); cx(s * 82, 0, 7, 78, 18, 2, 'azul')
        for t in (-1, 1): linha([(s * (46 + 74 * k / 14), t * 8.5, 42 - 78 * (k / 14) + 60 * (k / 14) ** 2) for k in range(15)], .8, 'azul', 6); [barra((s * (46 + 74 * k / 14), t * 8.5, 9), (s * (46 + 74 * k / 14), t * 8.5, 42 - 78 * (k / 14) + 60 * (k / 14) ** 2), .2, 'branco', 4) for k in range(1, 14)]
    cx(0, 0, 7, 62, 16, 2, 'azul'); [cx(0, t * 5, 41, 62, 3.5, 4, 'azul') for t in (-1, 1)]; [cx(0, t * 5, 42, 62, 3.7, 2, 'vidroclaro') for t in (-1, 1)]
def londoneye(): 
    with em(giro=90): rodagig(60, 70, 32, 'branco', 'luz', 64)
def coliseu():
    a, b = 94, 78; n = 80
    for z, h in ((0, 10.5), (10.5, 11.5), (22, 11.5)):
        for i in range(n):
            if z >= 22 and 20 <= i < 54: continue
            t = 2 * pi * i / n; u = 2 * pi * (i + 1) / n; w = math.dist((a * cos(t), b * sin(t)), (a * cos(u), b * sin(u)))
            with em(a * cos((t + u) / 2), b * sin((t + u) / 2), giro=math.degrees(math.atan2(a * sin((t + u) / 2), b * cos((t + u) / 2)))): arcada(-w / 2 - .1, w / 2 + .1, -1.2, 2.4, z, h, 1, 'areia', .62, .72); cil(.2, w / 2, z, .5, h * .9, 'pedra', n=8); cx(.1, 0, z + h - 1, 1.2, w + .3, .9, 'pedra'); z >= 22 and (cx(-1.2, 0, 33.5, 2.4, w + .3, 14.5, 'areia'), i % 2 and cx(.05, 0, 38, .3, 1.4, 2, 'escuro'), cx(0, 0, 47, 1.2, w + .3, 1.2, 'pedra'))
    torno(0, 0, 0, [(90, 0), (90, 21), (80, 21), (72, 14), (62, 12), (45, 2), (45, 0)], 'pedra', 80, 1, .82); torno(0, 0, 0, [(44, 0), (44, 1)], 'areia', 48, 1, .62); [cx(0, k * 5, 0, 74 - abs(k) * 8, .9, 2.6, 'tijolo') for k in range(-4, 5)]
def pisa():
    with em(incl=4):
        cil(0, 0, -1, 7.9, 11, 'marmore', n=40); [barra((7.9 * cos(t), 7.9 * sin(t), 0), (7.9 * cos(t), 7.9 * sin(t), 10), .3, 'claro', 6) for t in [2 * pi * k / 15 for k in range(15)]]; cil(0, 0, 10, 6.2, 39, 'marmore', n=40)
        for k in range(6): z = 10 + 6.4 * k; torno(0, 0, z, [(8, 0), (8, .5)], 'claro', 40); [cil(7.6 * cos(t), 7.6 * sin(t), z + .5, .2, 5.2, 'marmore', n=6) for t in [2 * pi * j / 30 for j in range(30)]]; torno(0, 0, z + 5.2, [(8, 0), (8, 1.2)], 'marmore', 40)
        cil(0, 0, 48.6, 5, 6.5, 'marmore'); [cx(5 * cos(t), 5 * sin(t), 49.5, .8, 1.5, 3.6, 'escuro', giro=math.degrees(t)) for t in [2 * pi * j / 8 for j in range(8)]]; torno(0, 0, 55, [(5.4, 0), (5.4, .7)], 'claro', 32)
def vaticano():
    cx(-60, 0, 0, 185, 95, 45, 'claro'); cx(-75, 0, 0, 60, 150, 45, 'claro'); cx(38, 0, 0, 14, 115, 46, 'claro'); colunas((46, -24, 4), (46, 24, 4), 8, 1.5, 28, 'marmore'); frontao(38, 47, 52, 33, 8, 'marmore'); cx(42, 0, 32, 9, 116, 2, 'marmore'); janelas(-55, 55, 45, 4, 26, 11, 2, l=.4); [cx(43, y, 46, 1.2, 1.2, 5, 'marmore') for y in range(-54, 55, 9)]; cx(48, 0, 0, 12, 60, 3, 'claro')
    cil(-75, 0, 45, 26, 28, 'claro', n=32); [cil(-75 + 26 * cos(t), 26 * sin(t), 48, 1.6, 20, 'marmore', n=8) for t in [2 * pi * k / 16 for k in range(16)]]; domo(-75, 0, 73, 25, 'cinza', 34, n=48, lant=26, nerv=16, cn='claro'); [(cil(-40, s * 38, 45, 9, 10, 'claro'), domo(-40, s * 38, 55, 9, 'cinza', 11, lant=6, nerv=8)) for s in (-1, 1)]
    for s in (-1, 1): # colunata da praça
        for r in (98, 104, 110, 116): [cil(165 + r * .85 * cos(t), s * (22 + r * sin(t) * .9), 0, .8, 13, 'claro', n=6) for t in [pi * (.12 + .76 * k / 34) for k in range(35)]]
        aneis([[(165 + r * .85 * cos(t), s * (22 + r * sin(t) * .9), z) for r, z in ((95, 13), (119, 13), (119, 16), (95, 16))] for t in [pi * (.11 + .78 * k / 40) for k in range(41)]], 'claro'); cx(80, s * 62, 0, 65, 8, 15, 'claro', giro=0)
    cx(165, 0, 0, 7, 7, 8, 'pedra'); cx(165, 0, 8, 2.8, 2.8, 25, 'rosa', (.65, .65)); cx(165, 0, 33, 1.8, 1.8, 2, 'rosa', (.05, .05))
def florenca():
    cx(0, 0, 0, 100, 38, 30, 'marmore'); cx(0, 0, 0, 100, 18, 42, 'marmore'); telhado(0, 0, 42, 100, 20, 5, 'telha'); [cx(0, s * 14, 30, 98, 9, 3, 'telha', (1, .3)) for s in (-1, 1)]; frontao(49, 51, 20, 42, 6, 'marmore'); cx(50, 0, 0, 2, 40, 32, 'verde'); cx(51, 0, 0, 1, 36, 31, 'marmore'); [par([(y - 2.5, 0), (y + 2.5, 0), (y + 2.5, 8), (y, 11), (y - 2.5, 8)], 51.4, 51.7, 'escuro') for y in (-12, 0, 12)]
    [(cil(-68 + 26 * cos(g), 26 * sin(g), 0, 17, 32, 'marmore', n=8), domo(-68 + 26 * cos(g), 26 * sin(g), 32, 15, 'telha', 12, n=8)) for g in (pi / 2, pi, -pi / 2)]; cil(-68, 0, 0, 27, 54, 'marmore', n=8); torno(-68, 0, 54, [(27.5 * cos(pi / 2 * k / 12) ** .85, 38 * sin(pi / 2 * k / 12)) for k in range(12)] + [(3.6, 38)], 'telha', 8); [linha([(-68 + (27.8 * cos(pi / 2 * k / 12) ** .85 if k < 12 else 3) * cos(i * pi / 4), (27.8 * cos(pi / 2 * k / 12) ** .85 if k < 12 else 3) * sin(i * pi / 4), 54 + 38.2 * sin(pi / 2 * k / 12)) for k in range(13)], .8, 'marmore', 6) for i in range(8)]; cil(-68, 0, 92, 4, 12, 'marmore', n=8); agulha(-68, 0, 104, 4.5, 8, 'claro'); esf(-68, 0, 113, 1.2, 'ouro')
    cx(44, -34, 0, 14.5, 14.5, 82, 'marmore'); [cx(44, -34, z, 16, 16, 1.4, 'verde') for z in (14, 28, 42, 56, 80)]
    with em(44, -34):
        for i in roda(4): janelas(-5, 5, 7.25, 30, 48, 2, 3, l=.4, a=.7)
    cil(105, 0, 0, 14, 20, 'marmore', n=8); torno(105, 0, 20, [(14.5, 0), (2, 12), (1, 18)], 'claro', 8)
def sagrada():
    cx(0, 0, 0, 90, 45, 45, 'areia'); cx(-10, 0, 0, 30, 70, 45, 'areia'); telhado(0, 0, 45, 90, 24, 14, 'pedra')
    def t(x, y, h, r, c='areia', ponta='ouro'): torno(x, y, 0, [(r, 0), (r, h * .35), (r * .93, h * .55), (r * .72, h * .75), (r * .4, h * .92), (r * .16, h)], c, 14); [cx(x + r * .97 * cos(g), y + r * .97 * sin(g), z, .5, r * .3, h * .035, 'escuro', giro=math.degrees(g)) for g in [2 * pi * k / 8 for k in range(8)] for z in (h * .4, h * .46, h * .52)]; esf(x, y, h + 1.5, r * .3, ponta); barra((x, y, h), (x, y, h + 6), .4, ponta)
    for s in (-1, 1): [t(-10 + d, s * 38, h, 4.3) for d, h in ((-15, 98), (-5, 107), (5, 107), (15, 98))]
    [t(48, y, h, 4.6) for y, h in ((-15, 105), (-5, 117), (5, 117), (15, 105))]; [t(-10 + a * 13, b * 12, 135, 5.5, 'claro') for a in (-1, 1) for b in (-1, 1)]; t(-34, 0, 138, 7, 'claro', 'branco'); t(-10, 0, 164, 9, 'claro', 'branco'); cx(-10, 0, 164, 1.6, 1.6, 9, 'branco'); cx(-10, 0, 168, 1.6, 8, 1.6, 'branco')
def atomium():
    import itertools; r = 26.5; E = Vector((1, 1, 1)).normalized(); R = E.rotation_difference(Vector((0, 0, 1))).to_matrix(); N = [R @ Vector(p) * r + Vector((0, 0, 51)) for p in itertools.product((-1, 1), repeat=3)]; C = Vector((0, 0, 51)); [esf(*p, 9, 'aco', n=32) for p in N + [C]]
    for i, p in enumerate(N):
        barra(p, C, 1.5, 'aco', 12); [barra(p, q, 1.6, 'aco', 12) for q in N[i + 1:] if (p - q).length < r * 2.05]
    [barra((20 * cos(g), 20 * sin(g), 0), (17 * cos(g), 17 * sin(g), 28), 1.2, 'aco', 8) for g in [2 * pi * k / 3 + .5 for k in range(3)]]; cil(0, 0, 0, 13, 4, 'claro')
def torretv(H, esf_z, r, c, base=8, bc='vidro', ant='vermelho'): torno(0, 0, 0, [(base * 2, 0), (base, H * .06), (base * .6, H * .3), (base * .45, esf_z)], c, 32); esf(0, 0, esf_z, r, bc, n=36); torno(0, 0, esf_z, [(r * 1.01, -.8), (r * 1.01, .8)], 'escuro', 36); torno(0, 0, esf_z + r, [(base * .35, -2), (base * .28, (H - esf_z) * .3)], c, 16); n = 6; z0 = esf_z + r + (H - esf_z) * .3; [cil(0, 0, z0 + (H - z0) * k / n, base * .2 * (1 - k / 9), (H - z0) / n, (ant, 'branco')[k % 2], n=10) for k in range(n)]
def tvberlim(): torretv(368, 213, 16, 'concreto', 8, 'aco')
def colonia(): gotica(144, 60, 45, (95, 62), 'cinza', 'escuro', 60)
def partenon(): cx(0, 0, -6, 80, 42, 6, 'pedra'); templo(69.5, 30.9, 17, 8, .95, 10.4, 'marmore'); cx(-8, 0, 2, 30, 19, 5, 'marmore'); [colunas((s * 27, -8, 2), (s * 27, 8, 2), 6, .8, 10, 'marmore', False) for s in (-1, 1)]
def minar(x, y, h, r, c='claro', p='cinza', bal=2): torno(x, y, 0, [(r * 1.35, 0), (r * 1.35, h * .22), (r, h * .26), (r * .9, h * .82)], c, 14); [torno(x, y, h * (.42 + .4 * k / max(1, bal - 1) if bal > 1 else .7), [(r, 0), (r * 1.7, h * .015), (r * 1.7, h * .03)], c, 14) for k in range(bal)]; torno(x, y, h * .82, [(r * .95, 0), (.05, h * .18)], p, 14)
def santasofia():
    cx(0, 0, 0, 78, 72, 24, 'rosa'); cx(0, 0, 24, 40, 44, 17, 'rosa'); cil(0, 0, 41, 17.5, 5, 'rosa', n=40); domo(0, 0, 46, 16.5, 'cinza', 10, n=40, lant=3, nerv=40); [cx(17.6 * cos(t), 17.6 * sin(t), 41, .6, 1.3, 4, 'escuro', giro=math.degrees(t)) for t in [2 * pi * k / 40 for k in range(40)]]; [domo(s * 20, 0, 24, 17, 'cinza', 14) for s in (-1, 1)]; [domo(s * 30, t * 16, 22, 8, 'cinza', 7) for s in (-1, 1) for t in (-1, 1)]; [cx(t * 14, s * 25, 0, 6, 10, 38, 'rosa') for s in (-1, 1) for t in (-1, 1)]; [minar(a * 44, b * 40, 62, 2.6, 'claro' if a > 0 else 'tijolo', bal=1) for a in (-1, 1) for b in (-1, 1)]; janelas(-33, 33, 39, 3, 18, 12, 3, l=.4)
def azul():
    cx(0, 0, 0, 62, 62, 20, 'claro'); cx(0, 0, 20, 40, 40, 10, 'claro'); cil(0, 0, 30, 13, 4, 'claro'); domo(0, 0, 34, 12.6, 'azul', 9, lant=3, nerv=24); [domo(20 * cos(i * pi / 2), 20 * sin(i * pi / 2), 20, 12, 'azul', 9) for i in range(4)]; [domo(a * 23, b * 23, 19, 6, 'azul', 5, lant=2) for a in (-1, 1) for b in (-1, 1)]; cx(58, 0, 0, 52, 62, 9, 'claro'); cx(58, 0, 9, 38, 48, .3, 'marmore'); [domo(35 + 5.8 * k, s * 28, 9, 3, 'azul', 2.4, n=14) for k in range(9) for s in (-1, 1)]; [minar(a * 33, b * 33, 64, 2, 'claro', bal=3) for a in (-1, 1) for b in (-1, 1)]; [minar(84, b * 33, 64, 2, 'claro', bal=2) for b in (-1, 1)]; [janelas(-29, 29, s * 31, 2, 16, 11, 3, l=.4) for s in (-1, 1)]
def basilio():
    cx(0, 0, 0, 44, 40, 7, 'tijolo'); arcada(-20, 20, 22, 1, 0, 6, 7, 'claro'); cil(0, 0, 7, 6, 22, 'tijolo', n=8); torno(0, 0, 29, [(6.4, 0), (1.3, 18)], 'tijolo', 8); [cil(0, 0, z, 6.5 if z < 28 else 3.4, .7, 'claro', n=8) for z in (12, 19, 28)]; cebola(0, 0, 46, 1.7, 'ouro')
    for i, (a, b) in enumerate((('verde', 'amarelo'), ('azul', 'branco'), ('vermelho', 'verde'), ('amarelo', 'verde'), ('azul', 'vermelho'), ('verde', 'claro'), ('vermelho', 'branco'), ('ouro', 'azul'))):
        g = i * pi / 4; R, h, r = (14, 22, 3.6) if i % 2 == 0 else (13, 15, 2.7); x, y = R * cos(g), R * sin(g); cil(x, y, 7, r, h - 7, 'tijolo', n=8); cil(x, y, h - 1, r * 1.15, .8, 'claro', n=8); cil(x, y, h, r * .7, 3, 'claro'); cebola(x, y, h + 3, r * 1.15, a); [linha([(x + r * 1.17 * q * cos(t + z * .9), y + r * 1.17 * q * sin(t + z * .9), h + 3 + r * 1.15 * 2.6 * z) for q, z in ((.95, .12), (1.05, .25), (1, .38), (.8, .52), (.5, .66), (.25, .78))], .28, b, 4) for t in [2 * pi * k / 8 for k in range(8)]]; barra((x, y, h + 3 + r * 3), (x, y, h + 6 + r * 3), .15, 'ouro')
def belem():
    poli([(24, 0), (18, 10), (0, 12), (0, -12), (18, -10)], -4, 12, 'claro'); cx(-6, 0, -4, 13, 13, 34, 'claro'); cx(-6, 0, 24, 14.5, 14.5, 2, 'claro'); cx(-6, 0, 26, 9, 9, 6, 'claro'); [(cil(-6 + a * 7, b * 7, 22, 1.4, 5, 'claro'), domo(-6 + a * 7, b * 7, 27, 1.5, 'claro', 2)) for a in (-1, 1) for b in (-1, 1)]; [(cil(x, y, 6, 1.4, 4, 'claro'), domo(x, y, 10, 1.6, 'claro', 2)) for x, y in ((24, 0), (18, 10), (18, -10), (2, 12), (2, -12))]; arcada(-5, 5, 2, 2, 12, 5, 5, 'claro'); janelas(-5, 5, .5, 17, 7, 2, 1)
# --- Américas
def arranha(P, c, vidro='vidro', pe=4, acesa=.12): [(predio(0, 0, z0, a, b, z1 - z0, c, pe, 5, vidro, acesa=acesa)) for a, b, z0, z1 in P]
def empire(): arranha([(57, 129, 0, 22), (44, 100, 22, 80), (42, 70, 80, 116), (40, 57, 116, 290), (32, 46, 290, 320)], 'claro', pe=5); [cx(s * 20.6, 0, 22, 1, 14, 270, 'claro') for s in (-1, 1)]; torno(0, 0, 320, [(8, 0), (7, 35), (5, 52), (4.5, 61)], 'aco', 16); barra((0, 0, 381), (0, 0, 443), 1.2, 'aco', 8, .2)
def chrysler():
    arranha([(61, 62, 0, 60), (40, 45, 60, 110), (33, 33, 110, 208)], 'claro', pe=5); [cx(a * 17, b * 17, 205, 5, 5, 4, 'aco') for a in (-1, 1) for b in (-1, 1)]
    for g in (0, 90):
        with em(giro=g):
            for k in range(7): w = 33 - k * 4; z = 208 + k * 9; aneis([[(x, w / 2 * cos(t), z - 4 + 16 * sin(t)) for t in [pi * j / 14 for j in range(15)]] for x in (-w / 2, w / 2)], 'aco'); [par([(w * .36 * cos(t) - 1.1, z - 3 + 13 * sin(t)), (w * .36 * cos(t) + 1.1, z - 3 + 13 * sin(t)), (w * .36 * cos(t), z + 13 * sin(t))], s * (w / 2 + .05), s * (w / 2 + .3), 'luz') for t in [pi * (j + 1) / 8 for j in range(7)] for s in (-1, 1)]
    agulha(0, 0, 272, 4, 47, 'aco')
def brooklyn():
    def t(): 
        [cx(0, y, -8, 18, 8, 90, 'pedra', (.8, .85)) for y in (-15.5, 0, 15.5)]; [par([(m - 4.6, 58), (m, 76), (m + 4.6, 58), (m + 6, 58), (m + 6, 84), (m - 6, 84), (m - 6, 58)], -7.5, 7.5, 'pedra') for m in (-7.75, 7.75)]; cx(0, 0, 82, 17, 42, 3, 'pedra')
    pensil(486, 285, 41, 84, 26, 'ferro', 'aco', .5, 12, t); [barra((s * 243, y, 82), (s * 243 + d * k * 11, y, 41), .12, 'aco', 4) for s in (-1, 1) for y in (-12, 12) for d in (-1, 1) for k in range(1, 12)]
def goldengate():
    def t():
        for y in (-13.7, 13.7): [cx(0, y, z, 10 - k * 1.1, 8 - k * .7, h, 'internac') for k, (z, h) in enumerate(((-6, 76), (70, 48), (118, 40), (158, 37), (195, 32)))]
        [cx(0, 0, z, 6, 22, h, 'internac') for z, h in ((108, 9), (150, 8), (188, 7), (219, 8))]; [barra((0, s * 11, 5), (0, -s * 11, 60), 1.2, 'internac', 4) for s in (-1, 1)]; torno(0, 0, -20, [(28, 0), (28, 18)], 'concreto', 32, .8, 1.4)
    pensil(1280, 343, 72, 227, 27.4, 'internac', 'internac', .7, 16, t); [barra((x, y, 71.5), (x + 8, y, 64), .5, 'internac', 4) for x in range(-980, 980, 16) for y in (-13, 13)]; [barra((x + 8, y, 64), (x + 16, y, 71.5), .5, 'internac', 4) for x in range(-980, 980, 16) for y in (-13, 13)]; [cx(0, y, 63.5, 1960, .8, .8, 'internac') for y in (-13, 13)]
def washington(): cx(0, 0, 0, 16.8, 16.8, 152, 'marmore', (.625, .625)); cx(0, 0, 152, 10.5, 10.5, 17, 'marmore', (.02, .02)); torno(0, 0, -1, [(40, 0), (40, 1.1)], 'claro')
def capitolio():
    cx(0, 0, 0, 50, 106, 21, 'marmore'); [(cx(0, s * 91, 0, 72, 45, 21, 'marmore'), cx(0, s * 61, 0, 34, 20, 17, 'marmore'), colunas((37, s * 91 - 14, 6), (37, s * 91 + 14, 6), 8, .8, 11, 'marmore'), frontao(34, 39, 34, 19, 6, 'marmore'), cx(37, s * 91, 0, 8, 36, 6, 'marmore'), cx(37, s * 91, 17, 5, 34, 2, 'marmore'), domo(0, s * 30, 21, 9, 'claro', 4, lant=2)) for s in (-1, 1)]
    cx(28, 0, 0, 12, 48, 6, 'marmore'); colunas((32, -20, 6), (32, 20, 6), 12, .8, 11, 'marmore'); cx(29, 0, 17, 8, 46, 2, 'marmore'); frontao(26, 33, 28, 19, 6, 'marmore'); [janelas(-50, 50, x, 2, 18, 22, 3, l=.4) for x in (25, -25)]; degraus(12, 40, 0, 3, 5, 'claro')
    cil(0, 0, 21, 18, 9, 'marmore'); cil(0, 0, 30, 13.5, 12, 'marmore'); [cil(16 * cos(t), 16 * sin(t), 30, .6, 10, 'marmore', n=8) for t in [2 * pi * k / 36 for k in range(36)]]; cil(0, 0, 40, 17, 2, 'marmore'); cil(0, 0, 42, 13, 9, 'marmore'); [cx(13 * cos(t), 13 * sin(t), 43, .5, 1.4, 5, 'escuro', giro=math.degrees(t)) for t in [2 * pi * k / 24 for k in range(24)]]; domo(0, 0, 51, 13.5, 'marmore', 17, n=48, nerv=36); cil(0, 0, 67.5, 3, 7, 'marmore'); domo(0, 0, 74.5, 3, 'marmore', 3); barra((0, 0, 77), (0, 0, 84), 1.1, 'verde', 8, .5); cx(-45, 0, -3, 40, 150, 4, 'claro')
def lincoln(): degraus(37, 58, 0, 4, 4, 'marmore', 1.6); [colunas((s * 16.5, -27, 4), (s * 16.5, 27, 4), 12, 1.1, 13.4, 'marmore', False) for s in (-1, 1)]; [colunas((-16.5, s * 27, 4), (16.5, s * 27, 4), 8, 1.1, 13.4, 'marmore', False) for s in (-1, 1)]; cx(0, 0, 4, 24, 42, 16, 'marmore'); cx(12.05, 0, 4, .3, 12, 12, 'escuro'); cx(0, 0, 17.4, 37, 58, 4, 'marmore'); cx(0, 0, 21.4, 26, 46, 6, 'marmore'); cx(350, 0, -.6, 610, 50, .7, 'agua')
def needle():
    for i in roda(3): linha([(16, 2.2, 0), (6.5, 1.6, 60), (4.2, 1.2, 112), (9, 1.8, 146)], .8, 'branco', 6); linha([(16, -2.2, 0), (6.5, -1.6, 60), (4.2, -1.2, 112), (9, -1.8, 146)], .8, 'branco', 6)
    cil(0, 0, 0, 3, 146, 'aco', n=6); torno(0, 0, 30, [(11, 0), (11, 3)], 'branco', 24); torno(0, 0, 144, [(9, 0), (20, 6), (21, 8), (20, 9)], 'branco', 48); torno(0, 0, 153, [(16, 0), (17, 4)], 'vidro', 48); torno(0, 0, 157, [(20, 0), (20, .8), (12, 4), (5, 6), (3, 10)], 'branco', 48); treli([(1.6, 166), (.6, 178)], .2, 'branco'); barra((0, 0, 178), (0, 0, 184), .3, 'vermelho')
def cntower():
    c = 'concreto'; [aneis([[(cos(g) * a - sin(g) * b, sin(g) * a + cos(g) * b, z) for a, b in ((0, -w), (r, -w * .7), (r, w * .7), (0, w))] for r, w, z in ((33, 3.5, 0), (17, 3.4, 90), (10, 3.2, 200), (7, 3, 335))], c) for g in [2 * pi * k / 3 for k in range(3)]]; cil(0, 0, 0, 7, 446, c, 4, n=6)
    torno(0, 0, 330, [(8, 0), (19, 6), (22.5, 9), (22.5, 13)], 'branco', 48); torno(0, 0, 343, [(21, 0), (21, 5), (22, 5), (22, 8), (17, 9), (16, 19), (6, 23)], 'vidro', 48); torno(0, 0, 441, [(4, 0), (6.5, 3), (6.5, 7), (4, 10)], 'claro', 24); barra((0, 0, 451), (0, 0, 553), 2.5, 'branco', 8, .3)
def gateway(): # catenária ponderada de 192 m
    f = lambda t: (0, 91.5 * t, 192 * (1 - (math.cosh(3.0022 * t) - 1) / (math.cosh(3.0022) - 1))); R = []
    for k in range(61):
        t = -1 + 2 * k / 60; p = Vector(f(t)); d = (Vector(f(min(1, t + .01))) - Vector(f(max(-1, t - .01)))).normalized(); n = d.cross(Vector((1, 0, 0))); L = 5.2 + 11 * (1 - p.z / 192); h = L * .866; R.append([tuple(p + Vector((s * L / 2, 0, 0)) * 1 + n * q * h) for s, q in ((-1, -1 / 3), (1, -1 / 3), (0, 2 / 3))])
    aneis(R, 'aco')
def hollywood():
    for i, (l, dz) in enumerate(zip('HOLLYWOOD', (3, 1, 0, 1, 2, 0, 1, 3, 5))): 
        with em(0, (i - 4) * 12.5, dz): texto(l, 13.7, .5, 'branco'); [barra((-.5, s * 3, 0), (-.5, s * 3, 12), .25, 'aco', 4) for s in (-1, 1)]; [barra((-6, s * 3, 0), (-.5, s * 3, 9), .2, 'aco', 4) for s in (-1, 1)]
def obeliscoba(): cx(0, 0, 0, 6.8, 6.8, 63, 'branco', (.52, .52)); cx(0, 0, 63, 3.5, 3.5, 4.5, 'branco', (.1, .1)); [cx(1.8 * s, 0, 60, .2, .6, 1.2, 'escuro') for s in (-1, 1)]
# --- Ásia e Oceania
def burjkhalifa():
    H = [585, 560, 530, 497, 465, 432, 400, 366, 333, 300, 265, 232, 200, 165, 132, 100, 66, 34]
    cil(0, 0, 0, 13, 600, 'vidroclaro', 8, n=12)
    for i, g in enumerate((90, 210, 330)):
        with em(giro=g):
            for k in range(6): h = H[k * 3 + i]; r = 8.6 - k * .25; x = 10 + k * 7.4; cil(x, 0, 0, r, h, 'vidroclaro', n=20); cx(x / 2, 0, 0, x, r * 1.9, h, 'vidroclaro'); [torno(x, 0, z, [(r + .25, 0), (r + .25, .6)], 'aco', 20) for z in range(12, h, 14)]
    torno(0, 0, 600, [(8, 0), (7, 30), (4.5, 40), (4, 100), (2, 110), (1.4, 200), (.1, 228)], 'aco', 12); [torno(0, 0, z, [(12.4 - z * .007, 0), (12.4 - z * .007, 1)], 'escuro', 12) for z in (150, 300, 450, 560)]
def burjarab():
    # vela: mastro na ponta +X e tecido branco entre as duas asas
    poli([(70 * cos(t) * .9, 60 * sin(t)) for t in [2 * pi * k / 24 for k in range(24)]], -6, 10, 'claro'); f = lambda z: 1 - (z / 330) ** 2.2
    for s in (-1, 1): aneis([[(38 - 62 * f(z) * (1 - .15 * z / 330) * t, s * 40 * f(z) * t ** .8 + s * (1.5 if t == 0 else 0), z) for t in (0, .33, .66, 1)] + [(38 - 62 * f(z) * t * 1.04 - 4, s * (40 * f(z) * t ** .8 - 7 * f(z)) if t else 0, z) for t in (1, .66, .33, 0)] for z in range(4, 300, 12)], 'vidroclaro')
    aneis([[(38 - 62 * f(z) * (1 - .15 * z / 330) - 6 * cos(y * pi / 2) * f(z), y * 38 * f(z), z) for y in [-1 + k / 6 for k in range(13)]] for z in range(4, 292, 12)], 'branco'); linha([(40, 0, 4), (44, 0, 120), (40, 0, 230), (30, 0, 290), (28, 0, 321)], 1.8, 'branco', 8); [linha([(38 - 62 * f(z), s * 40 * f(z), z) for z in range(4, 300, 16)], 1.2, 'branco', 6) for s in (-1, 1)]; [barra((38 - 62 * f(z), s * 40 * f(z), z), (42, 0, z + 60), 1, 'branco', 6) for s in (-1, 1) for z in (20, 100, 180)]; torno(48, 0, 200, [(3, 0), (12, 4), (12, 5)], 'branco', 24); cx(-24, 0, 196, 27, 22, 5, 'escuro')
def abraj():
    predio(0, 0, 0, 60, 130, 120, 'claro', 5, 6); [(predio(a * 20, b * 90, 0, 36, 44, h, 'claro', 5, 6), torno(a * 20, b * 90, h, [(14, 0), (12, 12), (1, 34)], 'verde', 8)) for a, b, h in ((1, 1, 220), (1, -1, 220), (-1, 1, 240), (-1, -1, 240))]; predio(0, 0, 120, 43, 43, 260, 'claro', 5, 6); cx(0, 0, 380, 47, 47, 60, 'claro')
    for i in roda(4): aneis([[(x, 21.5 * cos(t), 411 + 21.5 * sin(t)) for t in [2 * pi * k / 40 for k in range(40)]] for x in (23.6, 24.1)], 'verde'); linha([(24.3, 21.5 * cos(t), 411 + 21.5 * sin(t)) for t in [2 * pi * k / 40 for k in range(41)]], 1, 'ouro', 4); barra((24.8, 0, 411), (24.8, 10, 416), .8, 'luz', 4); barra((24.8, 0, 411), (24.8, -5, 428), .7, 'luz', 4)
    [agulha(a * 22, b * 22, 440, 3, 24, 'ouro') for a in (-1, 1) for b in (-1, 1)]; torno(0, 0, 440, [(20, 0), (15, 20), (8, 40), (6, 80), (3, 110), (.5, 140)], 'ouro', 12); linha([(0, 11 * cos(t), 589 + 11 * sin(t)) for t in [pi * (.72 + 1.56 * k / 20) + 0 for k in range(21)]], 1.4, 'ouro', 6)
def taj():
    m = 'marmore'; cx(0, 0, 0, 95, 95, 6, m); poli([(28.5 * a + (0 if abs(a) < 1 else 0), 28.5 * b) for a, b in ((1, -.7), (1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7), (-.7, -1), (.7, -1))], 6, 21, m)
    for i in roda(4): cx(27, 0, 6, 5, 21, 26, m); par([(-6, 6), (6, 6), (6, 18), (3.5, 23), (0, 26), (-3.5, 23), (-6, 18)], 29.4, 29.7, 'cinza'); [par([(y - 2.3, z), (y + 2.3, z), (y + 2.3, z + 5), (y, z + 7.6), (y - 2.3, z + 5)], 28.4, 28.8, 'cinza') for y in (-15.5, 15.5) for z in (7, 16.5)]; [agulha(29.5, s * 10.5, 32, .7, 5, m) for s in (-1, 1)]
    cil(0, 0, 27, 10, 9, m, n=40); torno(0, 0, 36, [(10, 0), (11.2, 4), (11, 9), (8.6, 15), (4.5, 20), (1.2, 23.5), (.3, 25)], m, 40); barra((0, 0, 60), (0, 0, 73), .5, 'ouro', 8, .1); [(cil(a * 16, b * 16, 27, 4.2, 5, m, n=8), torno(a * 16, b * 16, 32, [(4.4, 0), (4.9, 1.6), (4, 5), (1.4, 8), (.1, 10)], m, 20)) for a in (-1, 1) for b in (-1, 1)]
    for a in (-1, 1):
        for b in (-1, 1): x, y = a * 44, b * 44; torno(x, y, 6, [(2.9, 0), (2.1, 32)], m, 16); [torno(x, y, z, [(2.4, 0), (3.6, .6), (3.6, 1.2)], m, 16) for z in (16, 27, 37)]; cil(x, y, 38, 1.6, 3, m, n=8); domo(x, y, 41, 2.2, m, 2.6)
    cx(150, 0, -.3, 190, 8, .4, 'agua'); [cx(150, s * 12, 0, 190, 12, .2, 'grama') for s in (-1, 1)]; [(cx(0, s * 120, 0, 28, 56, 16, 'tijolo'), [domo(0, s * 120 + k * 17, 16, 7, m, 9, lant=2) for k in (-1, 0, 1)]) for s in (-1, 1)]
def petronas():
    for s in (-1, 1):
        y = s * 29; Z = [(23, 0, 215), (21, 215, 265), (18.5, 265, 305), (15, 305, 340), (11, 340, 362), (7, 362, 380)]
        for r, a, b in Z:
            P = [(r * (1 if k % 2 == 0 else .86) * cos(2 * pi * k / 32), y + r * (1 if k % 2 == 0 else .86) * sin(2 * pi * k / 32)) for k in range(32)]; poli(P, a, b - a, 'vidroclaro'); [torno(0, y, z, [(r + .5, 0), (r + .5, .9)], 'aco', 32) for z in range(a, b, 5)]
        cil(-6, y + s * 25, 0, 11, 180, 'vidroclaro'); [torno(-6, y + s * 25, z, [(11.4, 0), (11.4, .9)], 'aco', 24) for z in range(0, 180, 5)]; torno(0, y, 380, [(6, 0), (4, 14), (1.5, 24), (1.2, 40)], 'aco', 12); esf(0, y, 422, 2.6, 'aco'); barra((0, y, 424), (0, y, 452), .8, 'aco', 6, .1)
    cx(0, 0, 170, 5, 22, 9, 'vidro'); [barra((0, 0, 170), (0, s * 18, 120), .7, 'aco', 8) for s in (-1, 1)]; cx(25, 0, 0, 80, 150, 25, 'claro')
def sands():
    for k in (-1, 0, 1):
        y = k * 105; [aneis([[(x0 + s * d, y + b, z) for d, b in ((-6.5, -34), (6.5, -34), (6.5, 34), (-6.5, 34))] for z, x0 in ((0, s * 20), (40, s * 12), (80, s * 7), (191, s * 6.5))], 'vidro') for s in (-1, 1)]; [cx(0, y, z, 27 + max(0, (80 - z) * .33), 68.5, .6, 'claro') for z in range(4, 191, 4)]
    aneis([[(x * w, y, 194 + z) for x, z in ((-1, 0), (-.8, 6), (.8, 6), (1, 0), (.5, -4), (-.5, -4))] for y, w in [(-150 + 340 * i / 30, 19 * sin(pi * (i + 1.5) / 33) ** .4) for i in range(31)]], 'branco'); cx(-9, 10, 200, 6, 150, .4, 'agua'); [esf(6, y, 202.5, 3, 'grama', n=8) for y in range(-120, 170, 9)]
def toquio():
    c = 'internac'; P = [(40, 0), (30, 25), (22, 50), (16, 80), (12, 110), (9.5, 145), (7, 180), (5, 215), (3.6, 250)]
    for i, (p, q) in enumerate(zip(P, P[1:])): treli([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q], 1.1 - i * .08, c if i % 2 == 0 or i < 3 else 'branco')
    cx(0, 0, 145, 26, 26, 12, 'branco'); [janelas(-12, 12, s * 13, 146, 9, 10, 2, 'vidro', .8, .7) for s in (-1, 1)]; cx(0, 0, 247, 13, 13, 7, 'branco'); treli([(2.4, 254), (1.4, 290)], .4, 'branco'); barra((0, 0, 290), (0, 0, 333), .8, c, 8, .2); cx(0, 0, 0, 46, 46, 18, 'claro')
def skytree():
    P = [(34, 0), (26, 60), (19, 130), (14, 220), (11, 300), (10, 345)]; T = lambda a, z, n: [(a * cos(2 * pi * k / n), a * sin(2 * pi * k / n), z) for k in range(n)]; Z = [(34 - 24 * (1 - math.exp(-z / 130)) , z) for z in range(0, 346, 23)]
    for (a, z), (b, w) in zip(Z, Z[1:]): u, v = T(a, z, 12), T(b, w, 12); [(barra(u[k], v[k], .9, 'branco', 5), barra(u[k], v[(k + 1) % 12], .5, 'branco', 4), barra(v[k], v[(k + 1) % 12], .4, 'branco', 4)) for k in range(12)]
    cil(0, 0, 0, 4, 450, 'claro'); torno(0, 0, 340, [(12, 0), (24, 14), (25, 18), (17, 22)], 'vidro', 40); torno(0, 0, 352, [(24.4, 0), (25, 2)], 'aco', 40); u, v = T(9, 360, 10), T(7.5, 445, 10); [(barra(u[k], v[k], .6, 'branco', 4), barra(u[k], v[(k + 1) % 10], .3, 'branco', 4)) for k in range(10)]; torno(0, 0, 440, [(8, 0), (17, 8), (17, 12), (9, 17)], 'vidro', 40); treli([(3.5, 457), (3, 500), (2.4, 560)], .6, 'branco'); barra((0, 0, 560), (0, 0, 634), 1.6, 'branco', 8, .3)
def itsukushima():
    c = 'internac'; [(cil(0, s * 5.5, -3, .95, 16.5, c, .75, n=12), [(cil(d * 4, s * 4.6, -3, .45, 11, c, n=8), barra((d * 4, s * 4.6, 5), (0, s * 5.5, 5), .25, c, 4)) for d in (-1, 1)]) for s in (-1, 1)]; cx(0, 0, 9.5, .7, 15, 1.1, c); cx(0, 0, 11, .5, 1.6, 2, c); aneis([[(x, 12 * k / 8, 13.2 + 1.5 * abs(k / 8) ** 2.4 + dz) for x, dz in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for k in range(-8, 9)], c); aneis([[(x, 12.4 * k / 8, 14.2 + 1.5 * abs(k / 8) ** 2.4 + dz) for x, dz in ((-1.8, 0), (1.8, 0), (0, 1.1))] for k in range(-8, 9)], 'ferro')
def perola():
    r = 'rosa'; [(cil(12 * cos(g), 12 * sin(g), 0, 4.5, 270, 'concreto'), barra((38 * cos(g), 38 * sin(g), 0), (9 * cos(g), 9 * sin(g), 88), 3.5, 'concreto', 12)) for g in [2 * pi * k / 3 for k in range(3)]]; esf(0, 0, 93, 25, 'roxo', n=40); esf(0, 0, 273, 22.5, 'roxo', n=40); [esf(0, 0, z, 6, 'roxo') for z in (138, 160, 182, 204, 226)]; [torno(0, 0, z, [(R + .4, -1.5), (R + .4, 1.5)], 'vidro', 40) for z, R in ((93, 25), (273, 22.5))]; [esf(38 * cos(g), 38 * sin(g), 6, 6, 'roxo') for g in [2 * pi * k / 3 for k in range(3)]]; cil(0, 0, 290, 4, 50, 'concreto'); esf(0, 0, 342, 8, 'roxo'); barra((0, 0, 350), (0, 0, 468), 2.6, 'aco', 8, .4)
def xangai():
    R = []; 
    for k in range(61): t = k / 60; s = (1 - .45 * t); g = t * 2 * pi / 3; R.append([(s * (42 + 5 * cos(3 * a)) * (1 - .12 * math.exp(-((a - .3) / .12) ** 2)) * cos(a + g), s * (42 + 5 * cos(3 * a)) * (1 - .12 * math.exp(-((a - .3) / .12) ** 2)) * sin(a + g), 632 * t - (18 * t * cos(a) if k == 60 else 0)) for a in [2 * pi * j / 48 for j in range(48)]])
    aneis(R, 'vidroclaro'); f = lambda k, j: tuple(q * (1.006 if i < 2 else 1) for i, q in enumerate(Vector(R[int(k)][j % 48]).lerp(Vector(R[min(60, int(k) + 1)][j % 48]), k % 1)))
    for k in range(4, 236): r = [f(k / 4, j) for j in range(0, 48, 2)]; linha(r + r[:1], .16, 'aco', 3)
    for j in range(0, 48): linha([f(k, j) for k in range(0, 60, 2)], .09, 'aco', 3)
def paraiso():
    [torno(0, 0, k * 2, [(45 - k * 7, 0), (45 - k * 7, 2)], 'marmore', 64) for k in range(3)]; cil(0, 0, 6, 12, 28, 'vermelho', n=36); [cil(15 * cos(t), 15 * sin(t), 6, .6, 10, 'vermelho', n=8) for t in [2 * pi * k / 24 for k in range(24)]]
    for z, r, h in ((16, 18, 5), (23, 14.5, 5), (30, 11.5, 8)): torno(0, 0, z, [(r, 0), (r, .4), (r * .8, h * .35), (r * .55, h * .75), (r * .12 if h == 8 else r * .55, h)], 'azul', 48); torno(0, 0, z - 1, [(r * .95, 0), (r * .98, 1)], 'verde', 48)
    esf(0, 0, 39, 1.4, 'ouro', sz=1.3); [perfil([(45, 0), (31, 6), (31, 0)], -4, 4, 'claro')]; perfil([(-45, 0), (-31, 6), (-31, 0)], -4, 4, 'claro')
def telhado_g(x, y, z, L):
    with em(x, y, giro=90): telhado(0, 0, z, L, 7, 3, 'cinza')
def portosydney():
    L = 503; z = lambda x: 6 + 128 * (1 - (2 * x / L) ** 2) ; u = lambda x: 62 + 77 * (1 - (2 * x / L) ** 2); X = [-L / 2 + L * k / 28 for k in range(29)]
    for y in (-15, 15): linha([(x, y, z(x) * .9) for x in X], 1.7, 'cinza', 4); linha([(x, y, u(x)) for x in X], 1.4, 'cinza', 4); [(barra((a, y, z(a) * .9), (a, y, u(a)), .8, 'cinza', 4), barra((a, y, z(a) * .9), (b, y, u(b)) if a < 0 else (b, y, u(b)), .7, 'cinza', 4)) for a, b in zip(X, X[1:])]; [barra((x, y, 52), (x, y, z(x) * .9), .45, 'cinza', 4) for x in X[1:-1] if z(x) * .9 > 55]
    [barra((x, -15, u(x)), (x, 15, u(x)), .6, 'cinza', 4) for x in X]; cx(0, 0, 49, 1149, 49, 3, 'cinza'); cx(0, 0, 52, 1149, 46, .15, 'asfalto'); [cx(s * 262, t * 21, -6, 15, 12, 95, 'areia', (.85, .85)) for s in (-1, 1) for t in (-1, 1)]; [cx(s * x, 0, -5, 5, 40, 54, 'areia') for s in (-1, 1) for x in (315, 370, 425, 480, 535)]
def seul(): torretv(237, 150, 12, 'claro', 5, 'vidro', 'internac')
# --- segunda versão, com mais geometria
from mathutils import noise
def templo(a, b, nx, ny, r, h, c, telh=None, teto=True, z=2): # períptero: friso com tríglifos entre arquitrave e cornija
    degraus(a + 1, b + 1, 0, z, 3, c); [colunas((s * (a / 2 - r * 1.5), -b / 2 + r * 1.5, z), (s * (a / 2 - r * 1.5), b / 2 - r * 1.5, z), ny, r, h, c, False) for s in (-1, 1)]; [colunas((-a / 2 + r * 1.5, s * (b / 2 - r * 1.5), z), (a / 2 - r * 1.5, s * (b / 2 - r * 1.5), z), nx, r, h, c, False) for s in (-1, 1)]
    for s in (-1, 1): caixa(s * (a / 2 - r * 1.5), 0, z + h, r * 3, b, h * .3, c); caixa(0, s * (b / 2 - r * 1.5), z + h, a, r * 3, h * .3, c); frontao(s * a / 2 - r * 1.5 - (s > 0) * r, s * a / 2 + (s < 0) * r * 1.5, b, z + h * 1.3, b * .13, c)
    for g, L, D in ((0, b, a), (90, a, b), (180, b, a), (270, a, b)):
        with em(z=z + h, giro=g):
            n = int(L / (r * 2.4)); caixa(D / 2 + .1, 0, h * .13, .3, L, h * .015, c); caixa(D / 2 + .2, 0, h * .28, .5, L + .6, h * .03, c)
            for i in range(n): [caixa(D / 2 + .08, -L / 2 + L * (i + .5) / n + k * r * .24, h * .15, .22, r * .16, h * .125, c) for k in (-1, 0, 1)]
def rosacea(x, z, r, y=0): # vitral com rendilhado
    par([(y + r * cos(t), z + r * sin(t)) for t in [2 * pi * k / 48 for k in range(48)]], x - .5, x + .15, 'azul')
    for q, e in ((1, .09), (.62, .05), (.28, .06)): linha([(x + .25, y + r * q * cos(t), z + r * q * sin(t)) for t in [2 * pi * k / 48 for k in range(49)]], r * e, ULT_(), 6)
    for k in range(16): t = 2 * pi * k / 16; barra((x + .25, y + r * .28 * cos(t), z + r * .28 * sin(t)), (x + .25, y + r * cos(t), z + r * sin(t)), r * .03, ULT_(), 5); linha([(x + .25, y + r * (.8 + .16 * cos(u)) * cos(t + .196 + .13 * sin(u)), z + r * (.8 + .16 * cos(u)) * sin(t + .196 + .13 * sin(u))) for u in [2 * pi * j / 10 for j in range(11)]], r * .022, ULT_(), 4)
def ULT_(): return pecas.ULT
def ogiva(m, z, l, h, X, c, prof=3, n=12): # portal de arquivoltas em ogiva, na parede x = X
    for k in range(prof):
        w = l / 2 * (1 + .22 * k); H = h * (1 + .1 * k); e = H - w * 1.35; pts = [(m - w, z)] + [(m - w * cos(t), z + e + w * 1.35 * sin(t) ** .85) for t in [pi / 2 * j / n for j in range(n + 1)]]; pts += [(2 * m - y, q) for y, q in pts[-2::-1]]; linha([(X + .2 + .3 * k, y, q) for y, q in pts], l * .06, c, 8)
    e = h - l / 2 * 1.35; pts = [(m - l / 2, z), (m + l / 2, z)] + [(m + l / 2 * cos(t), z + e + l / 2 * 1.35 * sin(t) ** .85) for t in [pi / 2 * j / n for j in range(n + 1)]] + [(m - l / 2 * cos(t), z + e + l / 2 * 1.35 * sin(t) ** .85) for t in [pi / 2 * (n - 1 - j) / n for j in range(n)]]; par(pts, X, X + .12, 'escuro'); barra((X + .2, m, z), (X + .2, m, z + h * .75), l * .035, c, 8)
def gotica(L, W, H, torres, pedra, telha, cruz=None, agulhas=1):
    caixa(0, 0, 0, L - .4, W - .3, H * .55, pedra); cx(0, 0, 0, L - .8, W * .42, H, pedra); telhado(0, 0, H, L, W * .44, W * .3, telha); cx(-L * .15, 0, 0, W * .45, W * 1.35, H, pedra); caixa(0, 0, H * .55, L + .6, W + .8, .8, pedra)
    with em(-L * .15, giro=90):
        telhado(0, 0, H, W * 1.35, W * .46, W * .3, telha)
        for g in (0, 180):
            with em(giro=g): rosacea(W * .675, H * .7, W * .14); ogiva(0, 0, W * .14, H * .3, W * .675, pedra)
    n = int(L / 7); torno(-L / 2, 0, 0, [(W * .5, 0), (W * .5, H * .5), (W * .2, H * .62)], pedra, 12, .7); torno(-L / 2, 0, 0, [(W * .21, 0), (W * .21, H), (.1, H + W * .3)], pedra, 12)
    for i in range(n):
        x = -L / 2 + L * (i + .5) / n
        if abs(x + L * .15) < W * .26 or x > L / 2 - W * .32: continue
        for s in (-1, 1):
            caixa(x, s * W * .53, 0, 1.6, W * .08, H * .7, pedra); caixa(x, s * W * .555, 0, 2, W * .09, H * .3, pedra); caixa(x, s * W * .53, H * .7, 2, W * .09, .5, pedra); agulha(x, s * W * .53, H * .7 + .5, .9, H * .16, pedra, 4)
            for a, b in ((.58, .78), (.74, .93)): # arcobotante em arco, dois lances
                linha([(x, s * W * (.52 - .31 * sin(pi / 2 * t)), H * (a + (b - a) * (1 - cos(pi / 2 * t)) ** .7)) for t in [k / 8 for k in range(9)]], .42, pedra, 6)
            with em(x + L / n / 2, 0, giro=90 * s):
                ogiva(0, H * .1, L / n * .42, H * .36, W * .5, pedra, 2, 8); ogiva(0, H * .6, L / n * .5, H * .34, W * .21, pedra, 2, 8)
    x, a, h, ag = L / 2, W * .3, torres[0], torres[1]
    for s in (-1, 1):
        y = s * (W / 2 - a / 2); cx(x - a / 2, y, 0, a, a, h, pedra)
        with em(x - a / 2, y):
            for g in (0, 90, 180, 270):
                with em(giro=g): [ogiva(q * a * .2, h * .6, a * .2, h * .32, a / 2, pedra, 3) for q in (-1, 1)]; [caixa(a / 2 + .15, 0, h * q, .7, a + 1, .7, pedra) for q in (.24, .44, .56)]; [caixa(a / 2 + .1, -a / 2 + a * (k + .5) / 12, h * .44, .3, a * .025, h * .1, pedra) for k in range(12)]
            [cx(p * a * .48, q * a * .48, 0, a * .16, a * .16, h * 1.03, pedra) for p in (-1, 1) for q in (-1, 1)]; [agulha(p * a * .48, q * a * .48, h * 1.03, a * .1, a * .5, pedra, 4) for p in (-1, 1) for q in (-1, 1)]
            if ag:
                agulha(0, 0, h, a * .52, ag, pedra); [linha([(a * .52 * (1 - .45 * t / .4 if t < .4 else .55 * (1 - t) / .6) * 1.02 * cos(u), a * .52 * (1 - .45 * t / .4 if t < .4 else .55 * (1 - t) / .6) * 1.02 * sin(u), h + ag * t) for u in [2 * pi * j / 8 for j in range(9)]], .18, pedra, 4) for t in [k / 14 for k in range(1, 13)]]
    rosacea(x, H * .72, W * .15); caixa(x - a * .4, 0, H * .92, a * .8, W * .42, H * .08, pedra); [ogiva(y, 0, W * .12, H * .3, x, pedra, 5) for y in (-W * .33, 0, W * .33)]
    for k in range(18): gente(x + .35, -W * .45 + W * .9 * k / 17, H * .42, H * .07, pedra) # galeria dos reis
    if cruz: agulha(-L * .15, 0, H + W * .1, W * .07, cruz, telha)
def cristo_(h, ped, c):
    k = h / 30; esc = lambda *p: tuple(q * k for q in p)
    with em(z=ped):
        escultura(c, [('m', esc(0, 0, 1.6), esc(0, 0, 9), 2.75 * k, 2.35 * k), ('m', esc(0, 0, 9), esc(0, 0, 17), 2.35 * k, 2.2 * k), ('e', esc(0, 0, 19.5), esc(1.7, 3.1, 4)), ('e', esc(.15, 0, 26.6), esc(1.25, 1.1, 1.75)), ('e', esc(-.4, 0, 26.2), esc(1.3, 1.4, 2)), ('m', esc(0, 0, 22.5), esc(.05, 0, 25), 1.05 * k, .9 * k), ('e', esc(1.05, 0, 25.3), esc(.5, .55, .75)), ('e', esc(1.35, 0, 26.7), esc(.22, .17, .42)),
            *[t for s in (-1, 1) for t in (('m', esc(0, s * 1.5, 21.4), esc(.1, s * 6.5, 21.4), 1.5 * k, 1.05 * k), ('m', esc(.1, s * 6.5, 21.4), esc(.1, s * 12, 21.5), 1.05 * k, .8 * k), ('m', esc(.1, s * 2.5, 20.3), esc(.1, s * 11.3, 20.75), 1.3 * k, .85 * k), ('m', esc(.05, s * 1.5, 19.6), esc(.1, s * 7, 20.4), 1.4 * k, .9 * k), ('m', esc(.1, s * 12, 21.5), esc(.15, s * 13.6, 21.5), .42 * k, .4 * k), ('e', esc(.15, s * 14.2, 21.45), esc(.28, .95, .5)))]],
            .16 * k, lambda p, n: (.11 * k * sin(math.atan2(p.y, p.x) * 15 + 1.3 * sin(p.z / k * .35)) * max(0, 1 - p.z / k / 20) if abs(p.y) < 3.4 * k else .05 * k * sin(p.y / k * 3.1 + p.z / k) * (p.z / k < 21)), 4)
    caixa(0, 0, -5, h * .3, h * .3, ped + 5, 'concreto'); caixa(0, 0, ped - .4, h * .32, h * .32, .4, 'claro'); caixa(0, 0, 0, h * .36, h * .36, .8, 'claro')
def eiffel():
    A = lambda z: 62.5 * math.exp(-z / 88) + 1.6 * (1 - z / 330) if z > 57 else 62.5 - (62.5 - 33.6) * (z / 57) ** .85
    c = 'ferro'; Z = [0, 9.5, 19, 28.5, 38, 47.5, 57, 68.6, 80.2, 91.8, 103.4, 115]
    def q(h): R = A(h); r = R - (25 - 11 * h / 57 if h <= 57 else 12 - 5 * (h - 57) / 58); return [Vector((s, t, h)) for s, t in ((R, R), (r, R), (r, r), (R, r))]
    for a in (0, 90, 180, 270): # quatro pés; cada face tem treliça grossa e, dentro dela, outra fina
        with em(giro=a):
            for z, w in zip(Z, Z[1:]):
                u, v = q(z), q(w)
                for i in range(4):
                    j = (i + 1) % 4; barra(u[i], v[i], 1.05, c, 4); barra(u[i], v[j], .42, c, 4); barra(u[j], v[i], .42, c, 4); barra(v[i], v[j], .5, c, 4); g = lambda s, t: u[i].lerp(u[j], s).lerp(v[i].lerp(v[j], s), t); n = 6
                    for x in range(n):
                        for y in range(3): barra(g(x / n, y / 3), g((x + 1) / n, (y + 1) / 3), .11, c, 3); barra(g((x + 1) / n, y / 3), g(x / n, (y + 1) / 3), .11, c, 3)
                    for x in range(1, n, 2): barra(g(x / n, 0), g(x / n, 1), .14, c, 3)
            caixa(50, 50, -2, 27, 27, 3, 'pedra'); [caixa(50 + s * 9.5, 50 + t * 9.5, 1, 7, 7, 2.2, 'claro', (.7, .7)) for s in (-1, 1) for t in (-1, 1)]
            G = lambda R, k: (61 - 24 * sin(pi * k / 40) * .82, R * cos(pi * k / 40), 4 + (R + 1) * sin(pi * k / 40)) # arco decorativo em treliça
            for R in (34, 38): linha([G(R, k) for k in range(41)], .6, c, 6)
            for k in range(40): barra(G(34, k), G(38, k + 1), .2, c, 4); barra(G(38, k), G(34, k + 1), .2, c, 4); barra(G(34, k), G(38, k), .22, c, 4)
            for z, w, h in ((57, 35.5, 4.5), (115, 20.5, 4.2)): # galerias: arcadinhas, guarda-corpo e pavilhões
                n = int(w * 2 / 2.2); arcada(-w, w, w, .5, z - h, h, n, c, .8, .85); caixa(w + .6, 0, z, 2.4, 2 * w + 3, .5, c); [barra((w + 1.6, y, z + .5), (w + 1.6, y, z + 1.8), .07, c, 4) for y in [-w + 2 * w * k / (n * 2) for k in range(n * 2 + 1)]]; barra((w + 1.6, -w, z + 1.8), (w + 1.6, w, z + 1.8), .1, c, 4); caixa(w - 6, 0, z + .5, 8, w * 1.2, 5, 'vidro'); caixa(w - 6, 0, z + 5.5, 9, w * 1.25, .6, c); [caixa(w - 1.95, y, z + .5, .25, .3, 5, c) for y in [-w * .6 + w * 1.2 * k / 14 for k in range(15)]]
    for z, w in ((56, 70), (114, 40)): caixa(0, 0, z, w, w, .9, c)
    treli([(A(z), z) for z in (116, 124, 132, 140, 148, 156, 164, 172, 180, 188, 196, 204, 212, 220, 228, 236, 244, 252, 260, 268, 276)], .6, c); treli([(A(z) * .45, z) for z in range(116, 277, 10)], .25, c)
    caixa(0, 0, 274, 14, 14, 2, c); caixa(0, 0, 276, 17.5, 17.5, .6, c); caixa(0, 0, 276.6, 13.5, 13.5, 4, 'vidro'); caixa(0, 0, 280.6, 15, 15, .6, c); [barra((8.4 * cos(t) * 1.3, 8.4 * sin(t) * 1.3, 281), (6 * cos(t), 6 * sin(t), 284), .12, c, 4) for t in [2 * pi * k / 24 for k in range(24)]]; caixa(0, 0, 281.2, 9.5, 9.5, 6, c); domo(0, 0, 287, 4.8, c, 5, nerv=8); treli([(1.4, 291), (1, 303), (.6, 314)], .16, c); [caixa(s * 1.3, t * 1.3, z, .5, .5, 1.6, 'claro') for z in range(294, 312, 3) for s in (-1, 1) for t in (-1, 1)]; barra((0, 0, 314), (0, 0, 330), .3, c, 8, .1)
def triunfo():
    c = 'claro'; H = 50
    def cr(y1, l, h, x0, x1): par([(-y1, 0), (-l, 0), *[(l * cos(t), h - l + l * sin(t)) for t in [pi - pi * k / 28 for k in range(29)]], (l, 0), (y1, 0), (y1, 36), (-y1, 36)], x0, x1, c)
    cr(22.5, 7.3, 29, 4.2, 11); cr(22.5, 7.3, 29, -11, -4.2); [caixa(0, s * 15, 19, 8.5, 15, 17, c) for s in (-1, 1)]
    for z, e, h, m in ((0, .8, 1.6, c), (28.4, .5, .5, c), (34.5, .5, .5, c), (36, 1, .7, 'pedra'), (36.7, 2, .6, 'pedra'), (37.3, 2.8, .6, 'pedra'), (46.8, .8, .5, c), (48.4, 1.6, .6, 'pedra'), (49, 2.4, .6, 'pedra')):
        if z >= 36: caixa(0, 0, z, 22 + e, 45 + e, h, m)
        else: [caixa(s * 7.6, t * 14.9, z, 6.8 + e, 15.2 + e, h, m) for s in (-1, 1) for t in (-1, 1)]
    caixa(0, 0, 37.9, 21, 44, 10.6, c)
    for g, X, W in ((0, 11, 45), (180, 11, 45), (90, 22.5, 22), (270, 22.5, 22)):
        with em(giro=g):
            n = int(W / 1.1); [caixa(X + .6, -W / 2 + W * (i + .5) / n, 35.4, .9, .55, .55, 'pedra') for i in range(n)]; k = int(W / 3.1); [torno(X - .4, -W / 2 + W * (i + .5) / k, 41.5, [(1.05, 0), (1.05, 2.1)], c, 14, .25) for i in range(k)]; [caixa(X - .4, -W / 2 + W * i / k, 38.4, .5, .35, 8, c) for i in range(k + 1)]; m = int(W / 1.5); [gente(X + .1, -W / 2 + W * (i + .5) / m, 32.1, 2.2, 'pedra', 0, i % 3 == 0) for i in range(m)] # friso
            if X == 11:
                linha([(X + .15, 7.8 * cos(t), 21.7 + 7.8 * sin(t)) for t in [pi * j / 24 for j in range(25)]], .45, c, 8); caixa(X + .3, 0, 28.6, 1.2, 1.5, 2.8, c)
                for s in (-1, 1): # grupos escultóricos e baixos-relevos
                    caixa(X + .9, s * 14.7, 1.6, 2.6, 8, 5, c); [gente(X + 1.2 + .5 * (i % 2), s * 14.7 + dy, 6.6 + z, hh, 'pedra', i * 9 - 18, i % 2) for i, (dy, z, hh) in enumerate(((-2.6, 0, 5), (-1, 0, 5.6), (.8, 0, 5.4), (2.5, 0, 5), (0, 4.6, 6), (-1.7, 3.2, 4), (1.8, 3.2, 4)))]; caixa(X + .1, s * 14.7, 22.6, .5, 9.4, 5.4, c); [gente(X + .5, s * 14.7 - 3.6 + 1.2 * i, 23, 4.2, 'pedra', 0, i % 2) for i in range(7)]
def bigben():
    cx(0, 0, 0, 12, 12, 52, 'pedra'); cx(0, 0, 52, 13.2, 13.2, 11, 'pedra'); cx(0, 0, 63, 12, 12, 6, 'pedra'); caixa(0, 0, 69, 13, 13, 8, 'cinza', (.6, .6)); cx(0, 0, 77, 7, 7, 5.6, 'ouro'); caixa(0, 0, 82.6, 7.6, 7.6, 13, 'cinza', (.02, .02)); esf(0, 0, 96, .5, 'ouro'); barra((0, 0, 95), (0, 0, 98.5), .12, 'ouro')
    for g in (0, 90, 180, 270):
        with em(giro=g):
            aneis([[(x, 3.6 * cos(t), 57.5 + 3.6 * sin(t)) for t in [2 * pi * k / 48 for k in range(48)]] for x in (6.6, 6.75)], 'luz'); [linha([(6.85, r * cos(t), 57.5 + r * sin(t)) for t in [2 * pi * k / 48 for k in range(49)]], e, 'ouro', 5) for r, e in ((3.75, .22), (3.0, .06), (2.2, .05), (.6, .08))]; [barra((6.85, 3 * cos(t), 57.5 + 3 * sin(t)), (6.85, 3.6 * cos(t), 57.5 + 3.6 * sin(t)), .07, 'escuro', 4) for t in [2 * pi * k / 12 for k in range(12)]]; [barra((6.8, .6 * cos(t), 57.5 + .6 * sin(t)), (6.8, 3 * cos(t), 57.5 + 3 * sin(t)), .03, 'escuro', 3) for t in [2 * pi * k / 24 for k in range(24)]]
            barra((7, 0, 57.5), (7, 1.4, 59), .15, 'escuro', 4); barra((7, 0, 57.5), (7, -2.4, 59.4), .1, 'escuro', 4); caixa(6.7, 0, 52.6, .3, 8.6, .5, 'ouro'); caixa(6.7, 0, 61.9, .3, 8.6, .5, 'ouro')
            janelas(-5, 5, 6, 3, 47, 5, 7, l=.35, a=.8); [caixa(6.15, y, 2, .5, .35, 49, 'pedra') for y in [-5 + 2 * k for k in range(6)]]; [caixa(6.2, 0, z, .5, 11, .45, 'pedra') for z in range(9, 51, 7)]; [ogiva(y, 63.6, 1.2, 4.6, 6, 'pedra', 2, 6) for y in (-4, -2, 0, 2, 4)]; [agulha(6.6, y, 63, .35, 4.5, 'pedra', 4) for y in (-6, 6)]; janelas(-3, 3, 3.5, 77.6, 4, 5, 1, l=.6, a=.8); [caixa(5.4 - .32 * z, y * (1 - .05 * z), 70 + z, .8, .9, 1.4, 'ouro') for z in (0, 2.6) for y in (-3, 0, 3)]
    cx(-10, -140, 0, 60, 250, 24, 'pedra'); caixa(-10, -140, 24, 40, 246, 8, 'cinza', (.1, 1))
    for x, s in ((20, 1), (-40, -1)): # Palácio de Westminster
        janelas(-262, -18, x, 2, 20, 62, 4, l=.42, s=s)
        for k in range(32): y = -264 + 248 * k / 31; caixa(x + s * .6, y, 0, 1.3, 1.1, 26, 'pedra'); agulha(x + s * .6, y, 26, .8, 5, 'pedra', 4)
    for a, b, l, h, m in ((-30, -262, 23, 98, 9),):
        cx(a, b, 0, l, l, h, 'pedra')
        for g in (0, 90, 180, 270):
            with em(a, b, 0, g): [ogiva(q * 6.4, z, 4, 22, l / 2, 'pedra', 3, 8) for q in (-1, 0, 1) for z in (18, 44, 70)]
        [(cil(a + p * l / 2, b + q * l / 2, 0, 2.2, 102, 'pedra', n=8), agulha(a + p * l / 2, b + q * l / 2, 102, 2.3, 11, 'cinza')) for p in (-1, 1) for q in (-1, 1)]; barra((a, b, 98), (a, b, 120), .25, 'aco')
    cil(-10, -140, 24, 9, 45, 'pedra', n=8); agulha(-10, -140, 69, 9, 22, 'pedra')
    for i in range(8):
        with em(-10, -140, 0, 22.5 + 45 * i): ogiva(0, 34, 4, 26, 8.4, 'pedra', 2, 8); agulha(9, 3.6, 66, .8, 7, 'pedra', 4)
def shard():
    caixa(0, 0, 0, 52, 52, 244, 'vidroclaro', (.35, .35)); pele(0, 0, 0, 52.3, 52.3, 244, 'aco', 3.6, 1.8, (.35, .35))
    for i, g in enumerate([0, 90, 180, 270]): # lâminas de vidro que não se encontram no topo
        with em(giro=g):
            Z = 306 if i % 2 else 285; f = lambda z: 26.5 - 17.2 * z / 244; w = lambda z: (-(25 - 16 * z / 244), 22 - 14 * z / 244); aneis([[(f(z) + d, w(z)[k], z) for d, k in ((0, 0), (.4, 0), (.4, 1), (0, 1))] for z in (0, Z)], 'vidroclaro'); [barra((f(z) + .5, w(z)[0], z), (f(z) + .5, w(z)[1], z), .1, 'aco', 4) for z in [Z * k / 80 for k in range(80)]]; [barra((f(0) + .5, w(0)[0] + (w(0)[1] - w(0)[0]) * t, 0), (f(Z) + .5, w(Z)[0] + (w(Z)[1] - w(Z)[0]) * t, Z), .07, 'aco', 4) for t in [k / 14 for k in range(15)]]
    treli([(8, 244), (6, 262), (4, 285)], .3, 'aco')
def bruta(x, y, z, a, b, h, c, seed=0, k=.09, n=7, topo=.88): # bloco de pedra irregular
    R = []
    for j in range(n * 2 + 1):
        t = j / (n * 2); f = (1 - (1 - topo) * t) * (.93 if j in (0, n * 2) else 1); r = []
        for i in range(n * 4):
            u = 2 * pi * (i + .5) / (n * 4); e = 5; X = math.copysign(abs(cos(u)) ** (2 / e), cos(u)) * a / 2 * f; Y = math.copysign(abs(sin(u)) ** (2 / e), sin(u)) * b / 2 * f; q = 1 + k * 2 * noise.noise(Vector((X * .9 + seed * 7.3, Y * .9, t * h * .8))) + k * noise.noise(Vector((X * 3 + seed, Y * 3, t * h * 3))); r.append((x + X * q, y + Y * q, z + h * t))
        R.append(r)
    aneis(R, c)
def stonehenge():
    torno(0, 0, -.5, [(55, 0), (55, .6)], 'grama', 48)
    for i in roda(30, 15.5):
        if i not in (4, 9, 13, 14, 15, 18, 19, 23): bruta(0, 0, 0, 1.1, 2.1, 4.1, 'pedra', i); i % 2 == 0 and bruta(0, 1.6, 4.1, 1.05, 3.2, .8, 'pedra', i + 40, topo=1)
    for i, g in enumerate((0, 55, 110, 250, 305)):
        with em(giro=g):
            with em(x=7.5): [bruta(0, s * 1.6, 0, 1.2, 2.1, 5.8 + (i == 0), 'cinza', i * 9 + s) for s in (-1, 1)]; bruta(0, 0, 5.8 + (i == 0), 1.3, 5, 1, 'cinza', i + 70, topo=1)
    for i in roda(18, 11.5, 7): bruta(0, 0, 0, .7, .9, 1.5 + .8 * random.random(), 'cinza', i + 90)
    for k in range(9): a = random.uniform(0, 2 * pi); r = random.uniform(9, 20); bruta(r * cos(a), r * sin(a), 0, random.uniform(1, 3.4), random.uniform(.8, 1.4), .7, 'cinza', k + 120)
def moai():
    for i in range(34): bruta(-3 + 6 * random.random(), -49 + 98 * (i + .5) / 34, -.4, 5, 3.4, 2.9, 'pedra', i, topo=1)
    caixa(0, 0, 0, 9, 99, 2.2, 'pedra')
    for i in range(15):
        k = (.75, .9, 1.05, .8, 1.2, .95, 1, .85, 1.1, .9, .8, 1.05, .95, .85, .75)[i]
        with em(0, (i - 7) * 6.4, 2.4, esc=k):
            escultura('cinza', [('m', (0, 0, .6), (0, 0, 2.6), 1.25, 1.2), ('e', (.15, 0, 2), (1.15, 1.45, 2.1)), ('m', (0, -1.0, 3.3), (0, 1.0, 3.3), .7, .7), ('m', (0, 0, 3.4), (.1, 0, 4.4), .85, .8), ('m', (.1, 0, 4.5), (0, 0, 6.6), .95, .85), ('m', (.95, 0, 6.35), (1.2, 0, 5.2), .22, .36), ('m', (.75, -.65, 6.5), (.75, .65, 6.5), .32, .32), ('m', (.95, -.35, 4.65), (.95, .35, 4.65), .2, .2), ('m', (.8, -.45, 4.2), (.8, .45, 4.2), .35, .35), *[t for s in (-1, 1) for t in (('m', (0, s * .95, 6.4), (0, s * 1.02, 4.7), .2, .24), ('m', (0, s * 1.35, 3.1), (.35, s * 1.4, 1.2), .36, .3), ('m', (.35, s * 1.4, 1.2), (1.15, s * .35, .8), .28, .2))]], .11, lambda p, n: .05 * noise.noise(p * 2.5 + Vector((i * 5, 0, 0))), 3)
            if i in (3, 8, 13): torno(0, 0, 7.2, [(1.25, 0), (1.3, .7), (1.2, 1.4), (.6, 1.5), (.6, 1.9)], 'tijolo', 20)
def basepir(a, h, n, c, k=0, soltos=0): # degraus reais; blocos salientes e faltando quebram a linha
    for i in range(n): w = a * (1 - i / n) + .6; caixa(0, 0, h * i / n, w, w, h / n, c)
    for _ in range(soltos):
        t = 1 - random.random() ** .5; i = int(t * n); w = (a * (1 - i / n) + .6) / 2; g = random.randrange(4); y = random.uniform(-w, w); d = random.uniform(.5, 1.4)
        with em(giro=90 * g): caixa(w + d * .35, y, h * i / n, d, random.uniform(1, 2.6), h / n * random.uniform(.6, 1.02), c)
def gize(): # Quéops na origem; Quéfren, Miquerinos e a Esfinge nas posições relativas reais
    basepir(230, 138.5, 150, 'areia', soltos=6000)
    with em(-340, -340): basepir(215, 136, 140, 'areia', soltos=4500); caixa(0, 0, 108, 46, 46, 28.5, 'claro', (.03, .03))
    with em(-580, -730): basepir(103, 62, 60, 'areia', soltos=1500)
    for k in range(3):
        with em(-640 + k * 50, -820): basepir(38, 24, 18, 'areia', soltos=200)
    for y in (-60, 0, 60):
        with em(170, y): basepir(46, 28, 22, 'areia', soltos=250)
    for i in range(6):
        for j in range(8): caixa(-190 - i * 26, -40 + j * 22, 0, 17, 11, 4, 'areia', (.93, .9)) # mastabas
    with em(330, -420):
        escultura('areia', [('m', (-28, 0, 5), (12, 0, 6), 6, 6.2), ('e', (-26, 0, 6), (9, 8, 7.5)), *[('m', (10, s * 5, 2.2), (38, s * 5, 2), 2.5, 2.3) for s in (-1, 1)], *[('m', (-30, s * 8, 2.5), (-10, s * 8.5, 2.5), 3, 2.5) for s in (-1, 1)], ('m', (8, 0, 8), (10, 0, 14), 4.6, 3.6), ('e', (11, 0, 16.5), (3.2, 3, 3.9)), ('e', (9.6, 0, 16.6), (3.2, 4.6, 4)), *[('m', (10, s * 3.9, 16), (10.5, s * 4.6, 11), 1.5, 1.3) for s in (-1, 1)], ('m', (13.7, 0, 17), (14, 0, 16), .5, .7)], .42, lambda p, n: .22 * sin(p.z * 2.4 + noise.noise(p * .2) * 3) * (p.z < 13) + .25 * noise.noise(p * .7), 3)
def brandemburgo():
    c = 'areia'
    for y in (-14.5, -8.7, -2.9, 2.9, 8.7, 14.5): caixa(0, y, 0, 11, 1.6, 14, c); [coluna(s * 6.5, y, 0, .9, 14, c) for s in (-1, 1)]
    cx(0, 0, 14, 17, 33, 3, c); [caixa(s * 8.6, -15.5 + 31 * k / 21, 14.9, .3, .8, 1.1, c) for s in (-1, 1) for k in range(22)]; cx(0, 0, 17, 13, 24, 5.6 * .65, c); [gente(s * 6.7, -11 + 22 * k / 17, 17.7, 2.2, c, 0 if s > 0 else 180, k % 3 == 0) for s in (-1, 1) for k in range(18)]
    for s in (-1, 1):
        cx(-2, s * 25, 0, 11, 11, 9, c); telhado(-2, s * 25, 9, 14, 12, 3, c); colunas((4.6, s * 25 - 5, 0), (4.6, s * 25 + 5, 0), 5, .55, 8.4, c); frontao(4, 5.6, 12, 9, 3, c)
    z = 20.7; caixa(.8, 0, z, 7, 7, .5, c); [cavalo(2.2 + .25 * (abs(y) < 1), y, z + .5, 3.4, 'verde', y * 3) for y in (-2.4, -.8, .8, 2.4)]; caixa(-1, 0, z + 1.2, 2, 2.2, 1.7, 'verde')
    for s in (-1, 1): linha([(-1 + 1.0 * cos(t), s * 1.3, z + 1.5 + 1.0 * sin(t)) for t in [2 * pi * k / 24 for k in range(25)]], .1, 'verde', 6); [barra((-1, s * 1.3, z + 1.5), (-1 + cos(t), s * 1.3, z + 1.5 + sin(t)), .05, 'verde', 4) for t in [2 * pi * k / 8 for k in range(8)]]
    gente(-.9, 0, z + 1.8, 3.6, 'verde', 0, 1); barra((-.3, -.8, z + 2), (-.3, -.8, z + 6.6), .07, 'verde'); esf(-.3, -.8, z + 6.9, .4, 'verde'); [escultura('verde', [('e', (-1.5, s * .9, z + 4.6), (.12, .9, .45)), ('e', (-1.6, s * 1.4, z + 5.1), (.1, .5, .7))], .08) for s in (-1, 1)]
def liberdade():
    v = 'verde'; poli([(R * cos(t), R * sin(t)) for t, R in [(2 * pi * k / 22, 52 if k % 2 == 0 else 38) for k in range(22)]], -3, 14, 'pedra'); poli([(R * cos(t), R * sin(t)) for t, R in [(2 * pi * k / 22, 53 if k % 2 == 0 else 38.7) for k in range(22)]], 10.2, 1, 'claro'); caixa(0, 0, 11, 28, 28, 8, 'claro', (.85, .85)); caixa(0, 0, 18.7, 25, 25, .9, 'claro')
    caixa(0, 0, 19, 20, 20, 24, 'claro', (.8, .8)); [caixa(0, 0, z, 20.9 - .165 * (z - 19), 20.9 - .165 * (z - 19), .22, 'pedra') for z in range(20, 43, 2)]; caixa(0, 0, 42.4, 18.6, 18.6, 1.2, 'claro'); caixa(0, 0, 43.6, 16.5, 16.5, 2.6, 'claro'); caixa(0, 0, 46, 17.6, 17.6, 1, 'claro')
    for g in (0, 90, 180, 270):
        with em(giro=g): colunas((8.7, -3.6, 30), (8.7, 3.6, 30), 4, .55, 8, 'claro'); caixa(8.6, 0, 38, 1.8, 9.4, 1.4, 'claro'); caixa(8.2, 0, 30, .3, 7.5, 8, 'escuro'); [torno(10, y, 21.5, [(1, 0), (1, 1.4)], 'claro', 14, .4) for y in (-6, -3, 0, 3, 6)]
    k = lambda p, n: (.3 * sin(math.atan2(p.y, p.x) * 13 + 2.2 * sin((p.z - 47) * .16) + 1.2 * noise.noise(p * .25)) * max(.15, 1 - (p.z - 47) / 34)) * (p.z < 73.5) * (abs(p.y) < 5.2)
    escultura(v, [('m', (0, 0, 49), (0, 0, 60), 4.6, 4.1), ('m', (0, 0, 60), (.2, 0, 69), 4.1, 3.6), ('e', (.2, 0, 70), (3.1, 4.2, 5)), ('m', (.2, -3, 73), (.2, 3, 73), 1.9, 1.9), ('m', (-1.2, 3.2, 73), (.6, -2, 58), 1.5, 2.2), ('m', (-1.6, 2.8, 71), (-1.8, 3, 52), 1.6, 2.2), ('m', (.3, 0, 74), (.4, 0, 79), 1.5, 1.35), ('e', (.8, 0, 81), (1.75, 1.6, 2.45)), ('e', (.1, 0, 81.4), (2.1, 2, 2.2)), ('m', (2.3, 0, 81.6), (2.6, 0, 80.7), .3, .42), ('e', (2.1, 0, 79.6), (.6, .8, .4)), ('m', (.2, -3.4, 73.6), (1.2, -5, 79), 1.65, 1.25), ('m', (1.2, -5, 79), (2, -5.2, 87), 1.15, .75), ('e', (2.1, -5.2, 88), (.85, .85, 1)), ('m', (.3, 3.6, 73), (1.6, 5, 67.5), 1.6, 1.3), ('m', (1.6, 5, 67.5), (4.3, 3.4, 66), 1.15, .7)], .27, k, 3)
    torno(.6, 0, 82.4, [(2.25, 0), (2.5, .5), (2.4, 1.3), (2.15, 1.5)], v, 32); [caixa(.6 + 2.45 * cos(t), 2.45 * sin(t), 82.75, .1, .35, .55, 'escuro', giro=math.degrees(t)) for t in [-pi / 2 + pi * i / 12 for i in range(13)]]
    for i in range(7): a = -pi / 2 + (i + .5) / 7 * pi; barra((.6, 2.2 * sin(a), 83.6 + 1.4 * cos(a)), (1.4, 5.9 * sin(a), 84.4 + 5.6 * cos(a)), .34, v, 8, .04)
    torno(2.2, -5.2, 88.6, [(.45, 0), (.5, .8), (1.3, 1.6), (1.75, 1.9), (1.75, 2.1)], v, 24); [barra((2.2 + 1.65 * cos(t), -5.2 + 1.65 * sin(t), 90.6), (2.2 + 1.65 * cos(t), -5.2 + 1.65 * sin(t), 91.5), .05, v, 4) for t in [2 * pi * i / 20 for i in range(20)]]; linha([(2.2 + 1.65 * cos(t), -5.2 + 1.65 * sin(t), 91.5) for t in [2 * pi * i / 24 for i in range(25)]], .07, v, 4)
    escultura('ouro', [('e', (2.2, -5.2, 91.6), (.95, .95, 1)), ('m', (2.2, -5.2, 92), (2.4, -5.1, 94), .75, .08)], .1, lambda p, n: .14 * sin(math.atan2(p.y + 5.2, p.x - 2.2) * 6 + p.z * 2.5))
    with em(4.6, 3.6, 65, 12, incl=14): caixa(0, 0, 0, .7, 3.6, 6, v); caixa(.4, 0, .3, .1, 3.1, 5.4, v); [caixa(.48, 0, 4.4 - i * .7, .06, 2.3, .18, 'escuro') for i in range(4)]
def wtc():
    cx(0, 0, 0, 61, 61, 57, 'aco'); [caixa(s * 30.7, y, 6, .5, .5, 50, 'vidroclaro') for s in (-1, 1) for y in range(-29, 30, 2)]; [caixa(y, s * 30.7, 6, .5, .5, 50, 'vidroclaro') for s in (-1, 1) for y in range(-29, 30, 2)]
    z0, z1 = 57, 406; a = b = 30.5; Q = [Vector((p * a, q * a, z0)) for p, q in ((1, -1), (1, 1), (-1, 1), (-1, -1))]; T = [Vector((*p, z1)) for p in ((b, 0), (0, b), (-b, 0), (0, -b))]; anel = lambda t: [p for i in range(4) for p in (Q[i].lerp(T[i - 1], t), Q[i].lerp(T[i], t))]
    B = [V(*q) for q in Q]; U = [V(*q) for q in T]
    for i in range(4): face((B[i], B[(i + 1) % 4], U[i]), 'vidroclaro'); face((U[i], B[(i + 1) % 4], U[(i + 1) % 4]), 'vidroclaro')
    face(U, 'aco')
    for k in range(88): r = anel(k / 88); linha([tuple(p * 1) for p in r + r[:1]], .13, 'aco', 3)
    for i in range(4):
        barra(Q[i], T[i], .5, 'aco', 6); barra(Q[(i + 1) % 4], T[i], .5, 'aco', 6)
        for k in range(1, 40): t = k / 40; p = Q[i].lerp(Q[(i + 1) % 4], t); barra(p, p.lerp(T[i], .98), .06, 'aco', 3)
    with em(0, 0, 0, 45): caixa(0, 0, 406, 43, 43, 11, 'vidro'); pele(0, 0, 406, 43, 43, 11, 'aco', 3.6, 1.5)
    torno(0, 0, 417, [(16, 0), (16, 3)], 'aco'); torno(0, 0, 424, [(13, 0), (13, 1.2)], 'aco'); [barra((13 * cos(t), 13 * sin(t), 424), (1, 0, 470), .15, 'aco', 4) for t in [2 * pi * k / 8 for k in range(8)]]; treli([(2, 420), (1.6, 470), (.9, 520)], .3, 'aco'); barra((0, 0, 420), (0, 0, 541), .9, 'aco', 8, .3); esf(0, 0, 540, 1, 'luz')
def taipei():
    v = 'vidroclaro'; caixa(0, 0, 0, 62, 62, 110, v, (.75, .75)); pele(0, 0, 0, 62.2, 62.2, 110, 'verde', 4.2, 2.2, (.75, .75))
    for k in range(8):
        z = 112 + k * 34; a = 43; caixa(0, 0, z, a, a, 32, v, (1.17, 1.17)); pele(0, 0, z, a + .2, a + .2, 32, 'verde', 4, 2, (1.17, 1.17)); caixa(0, 0, z + 32, a * 1.22, a * 1.22, 1, 'verde'); caixa(0, 0, z + 33, a * 1.1, a * 1.1, 1, 'verde')
        for g in (0, 90, 180, 270):
            with em(0, 0, z, g): torno(a * .6, 0, 30.5, [(.1, -3), (2.6, -1.5), (3.2, 0), (2.6, 1.5), (.1, 3)], 'ouro', 16, .5); [linha([(a * .6, s * a * .6, 27), (a * .64, s * a * .64, 30), (a * .62, s * a * .62, 33), (a * .58, s * a * .58, 32)], .5, 'aco', 6) for s in (-1, 1)]
    caixa(0, 0, 384, 30, 30, 20, v, (.8, .8)); pele(0, 0, 384, 30.2, 30.2, 20, 'verde', 4, 2, (.8, .8)); caixa(0, 0, 404, 20, 20, 34, v, (.8, .8)); pele(0, 0, 404, 20.2, 20.2, 34, 'verde', 4, 2, (.8, .8)); caixa(0, 0, 438, 12, 12, 10, 'verde'); [torno(0, 0, 448 + k * 5, [(3.4 - k * .22, 0), (3.6 - k * .22, 1), (2.6 - k * .22, 4.8)], 'aco', 16) for k in range(10)]; barra((0, 0, 495), (0, 0, 508), .8, 'aco', 8, .2)
def opera():
    poli([(95, -30), (95, 32), (60, 48), (-80, 58), (-92, 40), (-92, -48), (-60, -58), (60, -46)], -3, 13, 'rosa'); poli([(96, -30.5), (96, 32.5), (60.5, 49), (-80.5, 59), (-93, 40.5), (-93, -48.5), (-60.5, -59), (60.5, -47)], 9.4, .7, 'claro')
    def concha(x, y, w, h, l, vira=1, N=26): # gomos: duas metades que se encontram na cumeeira, com juntas dos painéis em leque
        f = lambda s, u, v: (x + vira * l * (.5 - u + .55 * v ** 1.5 * (1 - u * .4)), y + s * w * (1 - v) ** .62 * (1 - .75 * u ** 1.6), 10 + h * sin(pi / 2 * v) ** .9 * (1 - u) ** .55)
        for s in (-1, 1):
            G = [[V(*f(s, i / N, j / N)) for j in range(N + 1)] for i in range(N + 1)]; [face((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]), 'branco') for i in range(N) for j in range(N)]
            for i in range(0, N, 2): linha([f(s, i / N, j / N) for j in range(0, N + 1, 2)], .16 if i else .55, 'claro', 4)
            for j in range(2, N, 3): linha([f(s, i / N, j / N) for i in range(0, N + 1, 2)], .07, 'claro', 3)
        for i in range(0, N - 1): barra(f(1, i / N, 1), f(1, (i + 1) / N, 1), .5, 'claro', 6)
        a = [f(-1, 0, j / N) for j in range(N + 1)] + [f(1, 0, j / N) for j in range(N, -1, -1)]; g = lambda p: (p[0] - vira * 1.5, p[1] * .97 + y * .03, p[2] * .97); face([V(*g(p)) for p in a], 'vidro')
        for j in range(1, N, 2): p, q = g(f(-1, 0, j / N)), g(f(1, 0, j / N)); p = (p[0] + vira * .2, *p[1:]); q = (q[0] + vira * .2, *q[1:]); barra(p, q, .12, 'aco', 4); [barra((p[0], p[1] * (1 - t) + q[1] * t, 10), (p[0], p[1] * (1 - t) + q[1] * t, p[2]), .1, 'aco', 4) for t in (0, 1)]
    for y, k in ((-25, 1), (23, .88)): concha(52, y, 21 * k, 45 * k, 42 * k); concha(20, y, 23 * k, 56 * k, 48 * k); concha(-14, y, 20 * k, 36 * k, 40 * k); concha(-42, y, 17 * k, 30 * k, 34 * k, -1)
    concha(-72, 40, 9, 14, 20, N=14); concha(-80, 40, 8, 10, 18, -1, N=14); [caixa(-92.5 - k * .9, 0, 9.4 - k * .45, .95, 90, .45, 'rosa') for k in range(22)]; janelas(-28, 30, 95, 1, 7, 14, 1, 'vidro', .85, .85)
def escada(x0, x1, z, larg, c, n): perfil([(x0, z)] + [p for i in range(n) for p in ((x0 + (x1 - x0) * i / n, z * (1 - i / n)), (x0 + (x1 - x0) * (i + 1) / n, z * (1 - i / n)))] + [(x1, 0), (x0, 0)], -larg / 2, larg / 2, c) # desce de x0 (alto) a x1
def chichen():
    for i in range(9):
        a = 55.3 - i * 4.3; caixa(0, 0, i * 2.67, a, a, 2.67, 'pedra', (.98, .98)); caixa(0, 0, i * 2.67 + 2.3, a, a, .37, 'claro')
        for g in (0, 90, 180, 270): # painéis rebaixados de cada patamar
            with em(giro=g): m = max(2, 7 - i // 2); [caixa(a / 2, s * (6 + (a / 2 - 6.5) * (k + .5) / m), i * 2.67 + .5, .35, (a / 2 - 7) / m * .72, 1.5, 'pedra') for s in (-1, 1) for k in range(m)]
    caixa(0, 0, 24, 14, 17, 5.6, 'pedra'); caixa(0, 0, 29.6, 13, 16, .6, 'claro'); caixa(0, 0, 27.4, 14.5, 17.5, .5, 'claro'); [caixa(5.5, y, 30.2, .6, 1, 1.1, 'claro', (1, .5)) for y in range(-7, 8, 2)]
    for g in (0, 90, 180, 270):
        with em(giro=g): escada(8, 36, 24.3, 9.2, 'claro', 91); [perfil([(8, 25), (37, .5), (37, 0), (8, 24)], s * 5.2 - .5, s * 5.2 + .5, 'pedra') for s in (-1, 1)]; caixa(7.05, 0, 24, .3, 2.6, 4, 'escuro'); [bruta(38, s * 5.2, 0, 2.6, 1.3, 1.3, 'claro', s + g) for s in (-1, 1)]
def teotihuacan():
    for z, h, a, b in ((0, 13, 223, 196), (13, 15, 180, 160), (28, 16, 132, 116), (44, 6, 82, 72), (50, 15, 66, 56)):
        n = int(h / 1.2)
        for i in range(n): w = a + (b - a) * i / n; caixa(0, 0, z + h * i / n, w, w, h / n, 'areia', (.996, .996))
        for _ in range(int(a * 6)): t = random.random(); w = (a + (b - a) * t) / 2; y = random.uniform(-w, w); q = random.uniform(.4, 1.1); g = random.randrange(4); r = random.uniform(-.2, .3); bloco_(g, w + r, y, z + h * t, q)
    for x0, x1, z0, z1 in ((98, 125, 13, 0), (66 + 14, 90, 28, 13), (41 + 17, 66, 44, 28), (36, 41, 50, 44), (24, 33, 65, 50)):
        with em(z=z1): escada(x0, x1 + 1, z0 - z1, 16, 'pedra', int((z0 - z1) / .3)); [perfil([(x0, z0 - z1 + .7), (x1 + 1.5, .7), (x1 + 1.5, 0), (x0, 0)], s * 8.6 - .6, s * 8.6 + .6, 'pedra') for s in (-1, 1)]
def bloco_(g, x, y, z, q):
    with em(giro=90 * g): caixa(x, y, z, q, q * 1.4, q * .8, 'pedra')
def angkor():
    def t(x, y, z, r, h): # torre em botão de lótus: patamares com antefixas
        with em(x, y, z):
            N = 9; zz = 0
            for k in range(N):
                R = r * (1 - (k / N) ** 2.1 * .82); e = h * .11 * (1 - .4 * k / N); m = 20; torno(0, 0, zz, [(R * .94, 0), (R * .94, e * .55), (R * 1.04, e * .6), (R * 1.04, e * .8), (R * .9, e)], 'pedra', 12); [torno(R * .96 * cos(a), R * .96 * sin(a), zz + e * .75, [(R * .1, 0), (R * .11, e * .3), (.02, e * .95)], 'pedra', 5) for a in [2 * pi * i / m for i in range(m)]]; zz += e
            torno(0, 0, zz, [(r * .26, 0), (r * .3, h * .04), (r * .12, h * .1), (.03, h * .16)], 'pedra', 12)
            for g in (0, 90, 180, 270):
                with em(giro=g): caixa(r * 1.05, 0, 0, r * .5, r * .7, h * .16, 'pedra'); frontao(r * 1.2, r * 1.3, r * .8, h * .16, h * .09, 'pedra'); caixa(r * 1.31, 0, 0, .1, r * .3, h * .12, 'escuro')
    for a, z, h in ((200, 0, 4), (110, 4, 7), (62, 11, 12)):
        n = 5; [caixa(0, 0, z + h * .7 * i / n, a - i * .7, a * .85 - i * .7, h * .7 / n, 'pedra') for i in range(n)]
        for g, D, L in ((0, a * .92, a * .8), (180, a * .92, a * .8), (90, a * .78, a * .94), (270, a * .78, a * .94)):
            with em(z=z + h * .7, giro=g):
                caixa(D / 2, 0, 0, 5, L, 4, 'pedra'); m = int(L / 2.6); [cil(D / 2 + 3.4, -L / 2 + L * (i + .5) / m, 0, .28, 3, 'pedra', n=8) for i in range(m)]; caixa(D / 2 + 2.8, 0, 3, 2.2, L, .4, 'pedra')
                with em(D / 2, 0, 4, 90): telhado(0, 0, 0, L, 7, 2.6, 'cinza')
                caixa(D / 2 + 3, 0, 0, 6, 9, 5.5, 'pedra'); frontao(D / 2 + 5.6, D / 2 + 6.2, 10, 5.5, 3.2, 'pedra')
                with em(z=-h * .7): escada(D / 2 + a * .04 + 1, D / 2 + a * .04 + 1 + h * .6, h * .7, 5, 'pedra', int(h * 2.5))
    t(0, 0, 19, 9, 46); [t(a * 27, b * 23, 19, 7, 30) for a in (-1, 1) for b in (-1, 1)]; [t(a * 50, b * 42, 9, 6, 17) for a in (-1, 1) for b in (-1, 1)]; caixa(200, 0, 0, 230, 11, 1.6, 'pedra'); [barra((90 + i * 4, s * 5.2, 1.6), (90 + i * 4, s * 5.2, 2.5), .2, 'pedra') for i in range(56) for s in (-1, 1)]; [barra((90, s * 5.2, 2.6), (312, s * 5.2, 2.6), .28, 'pedra', 8) for s in (-1, 1)]; [caixa(230, s * 60, -.4, 60, 40, .5, 'agua') for s in (-1, 1)]; caixa(315, 0, 0, 10, 220, 6, 'pedra'); [colunas((321, -108, 0), (321, 108, 0), 60, .35, 5, 'pedra', False)]; [t(315, y, 4, 6, 14) for y in (-26, 0, 26)]
def lacerda():
    c = 'claro'; caixa(-30, 0, 0, 9, 22, 72, c)
    with em(-25.5): janelas(-10, 10, 0, 6, 62, 3, 14, l=.3, a=.8); [caixa(.2, y, 2, .5, .7, 69, c) for y in (-10.6, -3.5, 3.5, 10.6)]
    caixa(-10, 0, 60, 50, 6, 6, c); [janelas_(s, c) for s in (-1, 1)]; caixa(8, 0, 0, 5, 6, 60, c, (.7, 1)); [caixa(8, 0, z, 5.4 - z * .025, 6.4, .4, 'marmore') for z in range(6, 58, 6)]; caixa(14, 0, 58, 14, 26, 12, c); [caixa(14, 0, z, 14.8, 26.8, .6, 'marmore') for z in (58, 64, 69.6)]; caixa(-30, 0, 72, 11, 26, 2, 'marmore'); caixa(-30, 0, 74, 7, 18, 2.4, c); barra((-30, 0, 76), (-30, 0, 88), .15, 'aco')
    with em(21): janelas(-12, 12, 0, 59, 10, 8, 2, l=.55, a=.7)
def janelas_(s, c):
    with em(-10, 0, 0, 90 * s): janelas(-24, 24, 3, 60.5, 5, 14, 1, l=.6, a=.6)
