from pecas import *
def bondinho():
    # origem: pico do Pão de Açúcar; Morro da Urca fica a ~750 m a oeste e 177 m mais baixo
    E = [(0, 0, 0), (-735, -190, -172), (-1010, -760, -386)]
    for x, y, z in E: cx(x, y, z - 6, 30, 22, 13, 'concreto'); cx(x, y, z + 7, 34, 26, 1, 'branco'); cx(x, y, z + 1.5, 30.4, 22.4, 3, 'vidro')
    for a, b in zip(E, E[1:]):
        a, b = Vector(a) + Vector((0, 0, 5)), Vector(b) + Vector((0, 0, 5)); L = (b - a).length; f = lambda t, d=0: a.lerp(b, t) + Vector((0, d, -L * .045 * 4 * t * (1 - t)))
        for d in (-3, 3): linha([tuple(f(k / 24, d)) for k in range(25)], .07, 'escuro', 4)
        for t, d in ((.35, -3), (.65, 3)): p = f(t, d); barra(p, p - Vector((0, 0, 3)), .12, 'aco'); esf(p.x, p.y, p.z - 4.6, 2.3, 'vidroclaro', 1.35, .85, .75); cx(p.x, p.y, p.z - 6.3, 5, 3, .5, 'amarelo')
def maracana():
    a, b = 1.12, .96; N = 60
    torno(0, 0, 0, [(128, 0), (128, 24), (122, 24), (75, 3), (75, 0)], 'concreto', 96, a, b); poli([(52.5 * s, 34 * t) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .3, .1, 'grama'); torno(0, 0, 0, [(75, 0), (75, .3)], 'grama', 64, a, b)
    torno(0, 0, 0, [(120, 21.8), (76, 3.6)], 'azul', 96, a, b, False); torno(0, 0, 0, [(108, 17.6), (96, 12.7)], 'amarelo', 96, a, b, False)
    torno(0, 0, 0, [(137, 29), (68, 26), (68, 25.7), (137, 28.6), (137, 29)], 'branco', 96, a, b, False)
    for i in range(N): t = 2 * pi * i / N; p = lambda r, z: (r * a * cos(t), r * b * sin(t), z); barra(p(131, 0), p(131, 28.7), .8, 'claro', 4); barra(p(131, 14), p(136, 28.6), .4, 'claro', 4); barra(p(137, 29.2), p(68, 27.2), .18, 'aco', 4)
    for s in (0, 180):
        with em(giro=s): perfil([(120 * a, 24), (190, 0), (194, 0), (120 * a, 25)], -9, 9, 'concreto')
def lapa(): # 270 m, 42 arcos em duas fileiras
    with em(giro=90): arcada(-135, 135, 0, 4.2, -2, 10, 21, 'branco', .7, .85); arcada(-135, 135, 0, 3.8, 8, 9, 21, 'branco', .7, .85); cx(0, 0, 17, 4.6, 270, .6, 'claro'); [cx(s * 2.1, 0, 17.6, .3, 270, 1, 'branco') for s in (-1, 1)]; cx(0, 40, 17.7, 2, 9, 3, 'amarelo')
def pontern(): # 8,8 km sobre a baía; vão central de 300 m a 72 m
    Z = lambda x: 12 + 54 * math.exp(-(x / 900) ** 2); n = 176; L = 8800
    X = [-L / 2 + L * i / n for i in range(n + 1)]
    for a, b in zip(X, X[1:]): aneis([[(x, y, Z(x) + z) for y, z in ((-13, 0), (-13, -1), (-4, -4.5), (4, -4.5), (13, -1), (13, 0))] for x in (a, b)], 'concreto'); aneis([[(x, y, Z(x) + z) for y, z in ((-12, .15), (-12, 0), (12, 0), (12, .15))] for x in (a, b)], 'asfalto')
    for x in X:
        if abs(x) < 150: continue
        for y in (-4.5, 4.5): cil(x, y, -12, 1.5, Z(x) + 9, 'claro', n=10)
        cx(x, 0, -2, 7, 17, 3, 'concreto')
    for i in range(0, n + 1, 1): x = X[i]; barra((x, 0, Z(x)), (x, 0, Z(x) + 9), .12, 'aco', 4); cx(x, 0, Z(x) + 9, .5, 5, .2, 'luz')
def mac(): torno(0, 0, 0, [(12, -1), (12, 0)], 'agua', 48); torno(0, 0, 0, [(4.5, 0), (4.5, 4), (9, 6), (20, 8.5), (24, 11.5), (25, 15), (25, 16), (23.5, 16.2), (0, 16.6)], 'branco', 72); torno(0, 0, 0, [(22.4, 10), (24.55, 12.9)], 'vidro', 72, fecha=False); linha([(9 + 22 * sin(t / 14 * pi), 6 + t * 2, 6 - t * .43) for t in range(15)], 1.6, 'rosa', 6)
def amanha(): # 330 m, espinha branca em balanço nas duas pontas
    cx(0, 0, 0, 215, 34, 9, 'vidroclaro'); cx(0, 0, 0, 225, 42, 1, 'branco'); E = lambda x: 17 + 3 * cos(x / 165 * pi / 2)
    aneis([[(x, y * w, E(x) + z) for y, z in ((-1, -1), (-.3, 1.2), (0, 2), (.3, 1.2), (1, -1), (0, -3))] for x, w in [(-165 + 330 * i / 40, 4 + 16 * sin(pi * i / 40) ** .6) for i in range(41)]], 'branco')
    for i in range(48): x = -118 + i * 5; k = 1 + .25 * sin(i * .5); [linha([(x, s * 19, 1), (x + 2, s * 21 * k, 9), (x + 4, s * 14, E(x) - .5)], .45, 'branco', 4) for s in (-1, 1)]; [cx(x, s * 21, E(x) + 1.4, 4, 13, .25, 'vidro') for s in (-1, 1)]
    for s in (-1, 1): cx(0, s * 52, -.8, 330, 50, .6, 'agua')
def catedralrj():
    torno(0, 0, 0, [(53, 0), (53, 4), (50, 4), (16, 72), (16, 75), (0, 75)], 'concreto', 64)
    for k in range(1, 17): r = 50 - 34 * k / 17; torno(0, 0, 4 + 4 * k, [(r + 1.6, 0), (r + 1.6, 1.2), (r - 1, 1.2), (r - 1, 0), (r + 1.6, 0)], 'cinza', 64, fecha=False)
    for i in roda(4):
        for k in range(16): r = 50.3 - 34 * k / 16; cx(r + .6, 0, 4 + 4.25 * k, 1.6, 9 - k * .25, 4, ('vermelho', 'azul', 'amarelo', 'verde')[i], topo=(1, 1))
    cx(0, 0, 75, 1, 1, 8, 'aco'); cx(0, 0, 80, 1, 5, 1, 'aco'); cx(70, 10, 0, 5, 5, 46, 'concreto')
def sambodromo(): # 700 m de avenida, arquibancadas e o arco da Apoteose
    cx(0, 0, 0, 700, 13, .3, 'claro')
    for s in (-1, 1):
        for i in range(6): x = -290 + i * 104; [cx(x, s * (14 + k * 2.4), 0, 88, 2.4, 3 + k * 1.5, 'concreto') for k in range(9)]; cx(x, s * 11, 0, 92, 4, 3, 'rosa')
    for s in (-1, 1):
        P = [(345 + 0, s * (2 + 26 * sin(pi * k / 16)) if k < 16 else 0, 26 * k / 16) for k in range(17)]; linha([(345, s * 27 * cos(pi / 2 * k / 12), 27 * sin(pi / 2 * k / 12)) for k in range(13)], 1.3, 'branco', 8)
    linha([(345, 0, 27), (345, 0, 10)], 1, 'branco', 8); cx(345, 0, 0, 40, 60, 1, 'claro')
def copapalace(): # corpo principal de oito andares e base com colunata
    cx(0, 0, 0, 28, 95, 27, 'marmore'); cx(18, 0, 0, 16, 120, 7, 'marmore'); janelas(-46, 46, 14, 7.5, 19, 20, 6, l=.45); janelas(-46, 46, -14, 2, 25, 20, 7, l=.45); cx(0, 0, 27, 30, 97, 1, 'claro'); cx(0, 0, 28, 20, 40, 4, 'marmore'); [cx(0, s * 40, 28, 18, 12, 4, 'marmore') for s in (-1, 1)]; arcada(-58, 58, 26.5, 1, 0, 6.6, 19, 'marmore', .7, .85); cx(26, 0, 7, 3, 122, .8, 'claro'); cx(-34, 10, .2, 14, 34, .3, 'agua')
def municipalrj():
    cx(-6, 0, 0, 72, 48, 20, 'marmore'); cx(-16, 0, 20, 34, 30, 12, 'marmore'); telhado(-16, 0, 32, 34, 32, 5, 'verde'); cx(28, 0, 0, 14, 44, 4, 'claro'); janelas(-22, 22, 30, 4.5, 13, 9, 2, l=.5); colunas((34, -11, 5), (34, 11, 5), 6, .8, 10, 'marmore'); cx(33, 0, 15, 6, 28, 2.5, 'marmore'); degraus(12, 30, 0, 2, 4, 'claro')
    domo(8, 0, 21, 10, 'verde', 11, lant=6, nerv=16, cn='ouro'); cil(8, 0, 19, 10.5, 2.5, 'marmore')
    for s in (-1, 1): cil(27, s * 20, 20, 5, 3, 'marmore'); domo(27, s * 20, 23, 5, 'verde', 6, lant=4, nerv=12, cn='ouro')
    esf(8, 0, 38.5, .8, 'ouro')
def candelaria():
    cx(-4, 0, 0, 64, 32, 19, 'claro'); telhado(-4, 0, 19, 64, 30, 5, 'cinza'); cx(-14, 0, 0, 20, 40, 19, 'claro'); cx(29, 0, 0, 3, 34, 21, 'claro'); frontao(28, 30.6, 16, 21, 6, 'claro'); janelas(-9, 9, 30.5, 3, 15, 3, 2); colunas((31, -8, 0), (31, 8, 0), 6, .7, 18, 'pedra')
    for s in (-1, 1): cx(26, s * 13.5, 21, 7, 7, 12, 'claro'); cx(26, s * 13.5, 33, 5, 5, 5, 'claro'); cebola(26, s * 13.5, 38, 2.6, 'cinza'); janelas(s * 13.5 - 2.5, s * 13.5 + 2.5, 29.5, 22, 10, 1, 1)
    cil(-14, 0, 22, 9.5, 15, 'claro', n=8); domo(-14, 0, 37, 9.5, 'claro', 12, lant=10, nerv=8)
def igreja(L, W, H, torre, c='branco', t='telha', ponta='telha', detalhe='pedra'): # igreja colonial de duas torres
    cx(0, 0, 0, L, W, H, c); telhado(0, 0, H, L, W + 1, W * .35, t); x = L / 2; frontao(x - 1, x + .4, W * .55, H, W * .3, c); janelas(-W * .3, W * .3, x + .1, 1, H * .9, 3, 2, l=.4)
    for s in (-1, 1): cx(x - W * .15, s * W * .55, 0, W * .32, W * .32, torre, c); janelas(s * W * .55 - W * .1, s * W * .55 + W * .1, x + W * .01 + .1, torre * .72, torre * .2, 1, 1); torno(x - W * .15, s * W * .55, torre, [(W * .19, 0), (W * .16, W * .12), (W * .06, W * .3), (.05, W * .6)], ponta, 8); cx(x - W * .15, s * W * .55, torre - .6, W * .36, W * .36, .7, detalhe)
def penha(): # no alto do penhasco, com a escadaria de 382 degraus
    igreja(34, 15, 13, 27, 'claro', 'telha', 'cinza'); cx(0, 0, -8, 46, 30, 8, 'pedra'); perfil([(22, 0), (95, -48), (95, -52), (22, -10)], -3.5, 3.5, 'claro'); [perfil([(22, 1), (95, -47), (95, -48), (22, 0)], y - .2, y + .2, 'branco') for y in (-3.6, 3.6)]
def engenhao():
    torno(0, 0, 0, [(115, 0), (118, 20), (112, 20), (72, 2), (72, 0)], 'concreto', 80, 1.15, .95); torno(0, 0, 0, [(72, 0), (72, .4)], 'vermelho', 64, 1.15, .9); torno(0, 0, 0, [(60, .4), (60, .5)], 'grama', 64, 1.1, .75); torno(0, 0, 0, [(110, 19), (74, 3)], 'azul', 80, 1.15, .95, False)
    for i in roda(4): 
        s = 1.15 if i % 2 == 0 else .95; R = 112 * s; pts = [(R + 8, -75 + 150 * k / 24, 18 + 34 * sin(pi * k / 24)) for k in range(25)]; linha(pts, 1.6, 'branco', 8); aneis([[(R - 45, y * .8, 27), (R + 8, y, 27 + 5 * cos(y / 75 * pi / 2)), (R + 8, y, 26.5 + 5 * cos(y / 75 * pi / 2)), (R - 45, y * .8, 26.5)] for y in [-75 + 150 * k / 24 for k in range(25)]], 'branco'); [barra(p, (R - 30, p[1] * .85, 28.5), .2, 'aco', 4) for p in pts[2:-2:2]]
def ilhafiscal(): # palacete neogótico verde-água
    poli([(45 * cos(t) * 1.6, 45 * sin(t)) for t in [2 * pi * k / 24 for k in range(24)]], -3, 4, 'pedra'); cx(0, 0, 1, 14, 62, 10, 'verde'); cx(0, 0, 1, 18, 16, 14, 'verde'); telhado(0, 0, 15, 18, 16, 6, 'cinza')
    for s in (-1, 1):
        for x in (-7, 7): cil(x, s * 31, 1, 1.6, 14, 'verde', n=8); agulha(x, s * 31, 15, 1.8, 7, 'cinza')
        with em(0, s * 20): cx(0, 0, 11, 12, 20, 1.2, 'claro')
    cx(0, 0, 15, 8, 8, 12, 'verde'); agulha(0, 0, 27, 5, 13, 'cinza'); [cil(a * 4, b * 4, 15, .8, 14, 'verde', n=6) for a in (-1, 1) for b in (-1, 1)]; [agulha(a * 4, b * 4, 29, .9, 4, 'cinza', 6) for a in (-1, 1) for b in (-1, 1)]
    for x in (7.05, -7.05): janelas(-30, 30, x, 2, 8, 15, 2, l=.45); janelas(-7, 7, 9.05, 2, 12, 4, 2, l=.5)
    esf(4.2, 0, 23, 1.6, 'luz', .15)
def pracinhas(): cx(0, 0, 0, 90, 60, 2.5, 'claro'); [cx(-20, s * 5.5, 2.5, 4, 1.6, 31, 'concreto', topo=(1.2, 1)) for s in (-1, 1)]; perfil([(-30, 33.5), (8, 33.5), (10, 35), (-30, 35)], -9, 9, 'concreto'); cx(20, 0, 2.5, 26, 22, 7, 'vidro'); cx(20, 0, 9.5, 30, 26, .8, 'concreto'); [cx(-2 + k, 24 + k * .7, 2.5, 1.2, 1.2, 5.5, 'cinza') for k in (0, 2.2, 4.4)]
def gloria(): # nave formada por dois octógonos alongados
    for x, r in ((-6, 8), (7, 7)): torno(x, 0, 0, [(r, 0), (r, 12), (r + .6, 12), (r + .6, 13), (r * .5, 16)], 'branco', 8, 1.1, .95)
    for x in range(8): t = x * pi / 4 + pi / 8; cx(-6 + 8 * 1.1 * cos(t), 8 * .95 * sin(t), 0, .9, .9, 13, 'pedra'); cx(7 + 7 * 1.1 * cos(t), 7 * .95 * sin(t), 0, .9, .9, 13, 'pedra')
    cx(16, 0, 0, 6, 6, 21, 'branco'); cebola(16, 0, 21, 2.7, 'cinza'); janelas(-1.5, 1.5, 19.1, 13, 6, 1, 1); cx(0, 0, -6, 60, 40, 6, 'pedra')
def central(): # torre de 135 m com relógio nas quatro faces
    cx(-15, 0, 0, 60, 170, 32, 'claro'); [janelas(-84, 84, x, 3, 28, 42, 8) for x in (15, -45)]; cx(8, 0, 0, 22, 22, 108, 'claro'); cx(8, 0, 108, 18, 18, 17, 'claro'); cx(8, 0, 125, 10, 10, 6, 'claro'); cx(8, 0, 131, 1, 1, 14, 'aco')
    with em(8, 0):
        for i in roda(4): janelas(-10, 10, 11, 34, 58, 5, 16, l=.35); linha([(11.4, 7.5 * cos(t), 100 + 7.5 * sin(t)) for t in [2 * pi * k / 32 for k in range(33)]], .5, 'escuro', 6); aneis([[(x, 7.3 * cos(t), 100 + 7.3 * sin(t)) for t in [2 * pi * k / 32 for k in range(32)]] for x in (11, 11.3)], 'luz'); barra((11.6, 0, 100), (11.6, 3, 104), .4, 'escuro', 4); barra((11.6, 0, 100), (11.6, -5.5, 101), .3, 'escuro', 4); [barra((11.5, 6.2 * cos(k * pi / 6), 100 + 6.2 * sin(k * pi / 6)), (11.5, 7 * cos(k * pi / 6), 100 + 7 * sin(k * pi / 6)), .3, 'escuro', 4) for k in range(12)]
def petrobras(): # cubo vazado
    cx(0, 0, 0, 24, 24, 100, 'cinza'); cx(0, 0, 0, 90, 90, 1, 'claro'); B = 11
    for z0, z1, P in ((14, 38, [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1)]), (46, 70, [(1, -1), (-1, 1), (0, 1), (0, -1), (1, 0), (-1, 0)]), (78, 106, [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)])):
        for a, b in P: predio(a * 24, b * 24, z0, 25, 25, z1 - z0, 'concreto', 3.5, 3.2)
    for z in (13, 45, 77, 106): cx(0, 0, z, 75, 75, 1.2, 'concreto')
def santacruz(): # fortaleza na ponta da barra
    P = [(60, 0), (45, 38), (0, 52), (-55, 40), (-80, 0), (-55, -38), (0, -50), (45, -36)]; poli(P, -14, 22, 'claro', .97); poli([(x * .8, y * .8) for x, y in P], 8, 7, 'pedra', .98)
    for i in range(8):
        (a, b), (c, d) = P[i], P[(i + 1) % 8]
        for k in range(7): t = (k + .5) / 7; x, y = a + (c - a) * t, b + (d - b) * t; cx(x * .985, y * .985, 1.5, 2.6, 2.6, 2.2, 'escuro', giro=math.degrees(math.atan2(d - b, c - a))); cx(x * .96, y * .96, 8, 4, 1.4, 1.6, 'branco', giro=math.degrees(math.atan2(d - b, c - a)))
    cx(-15, 5, 15, 26, 10, 6, 'branco'); telhado(-15, 5, 21, 26, 11, 3, 'telha'); cil(38, 0, 8, 2.2, 12, 'branco'); cil(38, 0, 20, 1.5, 2.5, 'luz'); domo(38, 0, 22.5, 1.7, 'vermelho')
def rodagig(R, h, n, c, luz, seg=48):
    for y in (-1.6, 1.6): linha([(R * cos(t), y, h + R * sin(t)) for t in [2 * pi * k / seg for k in range(seg + 1)]], .35, c, 6); linha([(R * .94 * cos(t), y, h + R * .94 * sin(t)) for t in [2 * pi * k / seg for k in range(seg + 1)]], .22, c, 4)
    for k in range(n): t = 2 * pi * k / n; barra((0, 0, h), (R * cos(t), 0, h + R * sin(t)), .12, c, 4); p = ((R + 2.2) * cos(t), 0, h + (R + 2.2) * sin(t)); esf(*p, 1.9, 'vidroclaro', 1, 1.2, .9, 10); cx(R * .97 * cos(t), 0, h + R * .97 * sin(t), .7, 3.4, .5, luz)
    cil(0, 0, h - 1.5, 1, 3, 'aco'); barra((0, -5, h), (0, 5, h), 1.3, 'aco', 12); [barra((sx * R * .42, sy * 7, 0), (0, sy * 4, h), .8, c, 8) for sx in (-1, 1) for sy in (-1, 1)]
def rodario(): rodagig(40, 46, 54, 'branco', 'luz'); cx(0, 0, 0, 50, 24, 4, 'azul')
def tiradentes():
    cx(0, 0, 0, 36, 66, 20, 'claro'); colunas((21, -13, 4), (21, 13, 4), 6, .9, 13, 'claro'); cx(20, 0, 17, 6, 32, 3, 'claro'); cx(20, 0, 0, 8, 34, 4, 'claro'); janelas(-32, 32, 18, 2, 17, 13, 3); janelas(-32, 32, -18, 2, 17, 13, 3); cil(0, 0, 20, 9, 7, 'claro'); domo(0, 0, 27, 9, 'verde', 8, lant=4, nerv=12); [cx(17, s * 14, 20, 5, 6, 7, 'claro') for s in (-1, 1)]
def biblioteca():
    cx(0, 0, 0, 50, 88, 21, 'claro'); janelas(-42, 42, 25, 3, 17, 15, 3); janelas(-42, 42, -25, 3, 17, 15, 3); colunas((28, -9, 5), (28, 9, 5), 6, .9, 12, 'marmore'); cx(27, 0, 17, 6, 24, 2.4, 'marmore'); frontao(24, 30, 24, 19.4, 4.5, 'marmore'); cx(29, 0, 0, 10, 26, 5, 'claro'); cil(8, 0, 21, 8, 4, 'claro'); domo(8, 0, 25, 8, 'vidroclaro', 7, lant=3, nerv=16); [domo(0, s * 28, 21, 5, 'vidroclaro', 4, nerv=10) for s in (-1, 1)]
def fortecopa(): poli([(55, 0), (38, 30), (-20, 35), (-55, 20), (-55, -20), (-20, -35), (38, -30)], -8, 14, 'pedra', .93); [(cil(x, y, 6, 8, 3, 'concreto'), domo(x, y, 9, 7, 'cinza', 3), [barra((x + 5, y + k, 10.5), (x + 18, y + k, 11.5), .5, 'escuro', 8) for k in (-1.6, 1.6)]) for x, y in ((12, 0), (-22, 10))]; cil(-2, -20, 6, 2, 6, 'concreto')
def obeliscorio(): cx(0, 0, 0, 7, 7, 3, 'pedra'); cx(0, 0, 3, 2.6, 2.6, 15, 'claro', (.6, .6)); cx(0, 0, 18, 1.56, 1.56, 1.6, 'claro', (.05, .05))
