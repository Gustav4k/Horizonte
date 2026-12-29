"""Mapa que vai dentro do jogo (o resto do planeta vem da internet durante o voo) e a lista de aeroportos -> Content/Dados/mapa."""
import os, re, sys, json, math, glob, shutil, urllib.request
from concurrent.futures import ThreadPoolExecutor as P
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *
A = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(A, '..', 'Content', 'Dados', 'mapa'); T = os.path.join(O, 't'); H = os.path.join(A, '..', '..', 'Horizonte'); os.makedirs(T, exist_ok=True)
URL = {'r': 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', 's': 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'}
def pega(j):
    k, z, x, y = j; f = f'{T}/{k}_{z}_{x}_{y}'
    if os.path.exists(f): return 0
    for _ in range(5):
        try:
            b = urllib.request.urlopen(urllib.request.Request(URL[k].format(z=z, x=x, y=y), None, {'User-Agent': 'flight-sim-build/1.0'}), timeout=60).read(); open(f + '.p', 'wb').write(b); os.replace(f + '.p', f); return len(b)
        except Exception as e: err = e
    print('FALHOU', j, err); return -1
def caixa(z, s, o, n, l): a, b = tile(n, o, z), tile(s, l, z); return [(x, y) for x in range(int(a[0]), int(b[0]) + 1) for y in range(int(a[1]), int(b[1]) + 1)]
J = {('r', 4, x, y) for x in range(16) for y in range(16)} | {('s', 5, x, y) for x in range(32) for y in range(32)}
for z in range(5, 10): # sudeste do Brasil: também funciona sem internet
    for x, y in caixa(z, -26, -51, -18, -39): J.add(('r', z, x, y)); J |= {('s', z + 1, 2 * x + i, 2 * y + j) for i in (0, 1) for j in (0, 1)}
for x, y in caixa(10, -23.7, -44.3, -22.2, -42.1): J.add(('r', 10, x, y)); J |= {('s', 11, 2 * x + i, 2 * y + j) for i in (0, 1) for j in (0, 1)}
with P(16) as p: r = list(p.map(pega, sorted(J)))
print(len(J), 'quadros, falhas', sum(v < 0 for v in r), round(sum(os.path.getsize(f) for f in glob.glob(T + '/*')) / 1e6), 'MB')
# aeroportos: os grandes do mundo e os médios do Brasil, só a maior pista, em metros locais (x leste, y norte)
L = []
for id, iata, nome, cid, pais, la, lo, elev, tam, pistas in json.load(open(f'{H}/app/data/airports.json', encoding='utf8')):
    if not iata or not pistas or tam < (2 if pais == 'BR' else 3) or BOX[0] < la < BOX[2] and BOX[1] < lo < BOX[3] or id == 'SBGL' or id == 'SBRJ': continue
    d = max(pistas, key=lambda q: math.hypot((q[4] - q[2]) * KY, (q[5] - q[3]) * KY * math.cos(math.radians(la)))); a, b = xy(d[2], d[3]), xy(d[4], d[5])
    if math.dist(a, b) < 900: continue
    L.append([iata, cid or nome, pais, round(a[0], 1), round(a[1], 1), round(b[0], 1), round(b[1], 1), elev, d[6] or 45, tam])
MENU = 'GRU CGH VCP BSB CNF PLU NAT MAO BEL CWB POA FLN IGU GYN EZE SCL LIM BOG CUN MEX MIA JFK ORD LAX SFO LAS YYZ LIS MAD BCN CDG LHR BRU FRA ZRH INN FCO ATH IST CAI CMN CPT NBO DXB DOH BOM KTM BKK SIN HKG PVG HND SYD AKL'.split()
N = {'New York': 'Nova York', 'London': 'Londres', 'Lisbon': 'Lisboa', 'Zurich': 'Zurique', 'Rome': 'Roma', 'Spata-Artemida': 'Atenas', 'Istanbul': 'Istambul', 'Cape Town': 'Cidade do Cabo', 'Kathmandu': 'Katmandu', 'Bangkok': 'Bangcoc', 'Singapore': 'Singapura', 'Tokyo': 'Tóquio', 'Shanghai': 'Xangai', 'Mexico City': 'Cidade do México', 'San Francisco': 'São Francisco', 'Frankfurt am Main': 'Frankfurt', 'Bogota': 'Bogotá', 'Madrid': 'Madri', 'Brussels': 'Bruxelas'}
for q in L: q[1] = q[1].split(' (')[0]; q[1] = N.get(q[1], q[1])
L.sort(key=lambda q: (MENU.index(q[0]) if q[0] in MENU else 999, q[1])); falta = [m for m in MENU if m not in [q[0] for q in L]]; print(len(L), 'aeroportos; fora do menu:', falta)
json.dump({'menu': len(MENU) - len(falta), 'lista': L}, open(f'{O}/aeroportos.json', 'w', encoding='utf8'), ensure_ascii=False)
# som de cada aeronave, como no jogo antigo
t = open(f'{H}/src/fleet.js', encoding='utf8').read(); q = re.findall(r"P\('(\w+)'|snd: '(\w+)'", t); som = {}; at = None
for i, s in q:
    if i: at = i
    elif at: som[at] = s
json.dump(som, open(f'{O}/sons.json', 'w')); print(len(som), 'sons')
