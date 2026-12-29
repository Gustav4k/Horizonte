"""python Ferramentas/aero_osm.py [tudo] -> Dados/aero/<sigla>.json : traçado de cada aeroporto no OpenStreetMap (os do menu; com 'tudo', os 1.100). Continua de onde parou."""
import os, sys, json, math, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); O = R + '/Dados/aero'; os.makedirs(O, exist_ok=True)
J = json.load(open(R + '/Content/Dados/mapa/aeroportos.json', encoding='utf8')); L = [('GIG', -22.810, -43.250), ('SDU', -22.9105, -43.1631)]
for q in J['lista'][:None if 'tudo' in sys.argv else J['menu']]: L.append((q[0], (q[4] + q[6]) / 2 / KY + LAT0, (q[3] + q[5]) / 2 / KX + LON0))
P = ['JFK', 'GRU', 'LAX', 'LHR', 'CDG', 'MAD', 'LIS', 'MIA', 'DXB', 'HND']; L.sort(key=lambda a: P.index(a[0]) if a[0] in P else 99) # estes primeiro
L = [a for a in L if not os.path.exists(f'{O}/{a[0]}.json')]
def onde(e): p = e if 'lat' in e else (e.get('geometry') or [{}])[0] or e.get('bounds') and {'lat': e['bounds']['minlat'], 'lon': e['bounds']['minlon']}; return (p or {}).get('lat'), (p or {}).get('lon')
def pega(G): # vários aeroportos numa consulta só: o servidor é público e a espera na fila é o que demora
    q = '[out:json][timeout:170];(' + ''.join(f'nwr["aeroway"~"^(taxiway|taxilane|apron|terminal|gate|hangar|tower|control_tower|jet_bridge|parking_position)$"](around:5500,{la:.5f},{lo:.5f});nwr["man_made"="tower"]["tower:type"="aircraft_control"](around:5500,{la:.5f},{lo:.5f});' for s, la, lo in G) + ');out geom;area["aeroway"="aerodrome"]["iata"~"^(' + '|'.join(a[0] for a in G) + ')$"]->.a;(way["building"](area.a);relation["building"](area.a););out geom;'
    for k in range(6 if len(G) == 1 else 2):
        try:
            b = urllib.request.urlopen(urllib.request.Request('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': q}).encode(), {'User-Agent': 'flight-sim/1.0'}), timeout=200).read(); d = json.loads(b)
            if 'remark' in d: raise RuntimeError(d['remark'][:80])
            D = {a[0]: {} for a in G}
            for e in d['elements']:
                la, lo = onde(e)
                if la is None: continue
                s = min(G, key=lambda a: ((la - a[1]) ** 2 + ((lo - a[2]) * math.cos(math.radians(la))) ** 2))[0]; D[s][e['type'], e['id']] = e
            for s, E in D.items():
                f = f'{O}/{s}.json'
                with open(f + '.p', 'w', encoding='utf8') as h: json.dump({'elements': list(E.values())}, h)
                os.replace(f + '.p', f)
            print(*[f'{s}:{len(E)}' for s, E in D.items()], flush=True); time.sleep(1); return len(b)
        except Exception as e: err = e; time.sleep(8 * (k + 1)) # espera em vez de insistir
    if len(G) > 1: return sum(pega([a]) for a in G) # grande demais junto: um por vez
    print('FALHOU', [a[0] for a in G], err, flush=True); return -1
N = 10 if 'tudo' in sys.argv else 4
with ThreadPoolExecutor(2) as p: r = list(p.map(pega, [L[i:i + N] for i in range(0, len(L), N)]))
print(len(L), 'aeroportos, falhas', sum(v < 0 for v in r), round(sum(max(v, 0) for v in r) / 1e6, 1), 'MB')
