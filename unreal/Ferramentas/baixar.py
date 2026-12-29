"""Baixa relevo (Terrain Tiles/AWS), satélite (Sentinel-2 cloudless, EOX) e mapa (OpenStreetMap) do Rio para Dados/."""
import os, sys, time, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor as P
sys.path.insert(0, os.path.dirname(__file__)); from geo import *
D = os.path.join(os.path.dirname(__file__), '..', 'Dados'); UA = {'User-Agent': 'flight-sim-build/1.0'}
def get(url, f, data=None, tries=6):
    f = os.path.join(D, f)
    if os.path.exists(f): return 0
    for i in range(tries):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, data, UA), timeout=170).read()
            if data and b'"remark"' in b[-600:]: raise IOError('consulta incompleta')
            os.makedirs(os.path.dirname(f), exist_ok=True); open(f + '.p', 'wb').write(b); os.replace(f + '.p', f); return len(b)
        except Exception as e: err = e; time.sleep(3 + 6 * i)
    print('FALHOU', f, err); return -1
xs, ys = tiles(); jobs = []
for x in xs:
    for y in ys:
        jobs.append((f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png', f'relevo/{x}_{y}.png'))
        jobs.append((f'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{Z}/{y}/{x}.jpg', f'sat/{x}_{y}.jpg'))
x0, y0 = tile(LAT0, LON0, 11)  # anel distante: ~200 km, só para os morros no horizonte
for x in range(int(x0) - 5, int(x0) + 6):
    for y in range(int(y0) - 5, int(y0) + 6):
        jobs.append((f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/11/{x}/{y}.png', f'relevo11/{x}_{y}.png'))
        jobs.append((f'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/11/{y}/{x}.jpg', f'sat11/{x}_{y}.jpg'))
OP = 'https://overpass-api.de/api/interpreter'; s, w, n, e = CITY; q = []
for i in range(2):
    for j in range(2):
        b = (s + (n - s) * i / 2, w + (e - w) * j / 2, s + (n - s) * (i + 1) / 2, w + (e - w) * (j + 1) / 2)
        q.append((f'predios{i}{j}', f'(way["building"]{b};);out tags geom;'))
q.append(('ruas', f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|living_street)(_link)?$"]{CITY};out tags geom;'))
q.append(('costa', f'way["natural"="coastline"]{(BOX[0] - .06, BOX[1] - .06, BOX[2] + .06, BOX[3] + .06)};out tags geom;'))
q.append(('uso', f'(way["natural"~"^(beach|wood|scrub|water|bare_rock|sand|coastline)$"]{BOX};way["landuse"~"^(forest|grass)$"]{BOX};way["leisure"="park"]{BOX};relation["natural"~"^(wood|water|beach)$"]{BOX};relation["landuse"="forest"]{BOX};);out tags geom;'))
def osm(a): r = get(OP, f'osm/{a[0]}.json', urllib.parse.urlencode({'data': f'[out:json][timeout:160];{a[1]}'}).encode()); print(a[0], r, flush=True); return r
with P(16) as a, P(2) as b:
    o = [b.submit(osm, k) for k in q]; r = list(a.map(lambda k: get(*k), jobs)); print('tiles', len(jobs), 'falhas', sum(v < 0 for v in r), flush=True); [k.result() for k in o]
