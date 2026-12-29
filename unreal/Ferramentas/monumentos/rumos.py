"""Alinha cada monumento ao contorno real do prédio no OpenStreetMap: o múltiplo de 90 graus mais perto do rumo da lista. Reescreve lugares.json."""
import json, math, os, urllib.parse, urllib.request, numpy as np, cv2
A = os.path.dirname(os.path.abspath(__file__)); R = json.load(open(f'{A}/lugares.json', encoding='utf8')); fixo = {l.split('|')[0] for l in open(f'{A}/lista.txt', encoding='utf8') if l.strip().endswith('|osm')}
PONTE = {'pontern': 'Ponte Presidente Costa e Silva', 'pontejk': 'Ponte Juscelino Kubitschek', 'estaiada': 'Ponte Octávio Frias de Oliveira', 'towerbridge': 'Tower Bridge', 'brooklyn': 'Brooklyn Bridge', 'goldengate': 'Golden Gate Bridge', 'portosydney': 'Sydney Harbour Bridge'}
arq = f'{A}/../../Dados/osm/monumentos.json'
if not os.path.exists(arq):
    q = '[out:json][timeout:50];(' + ''.join(f'way(around:{1500 if r["id"] in PONTE else 45},{r["lat"]},{r["lon"]})' + ('[highway][bridge]' if r['id'] in PONTE else '[building]') + ';' for r in R if r['id'] not in fixo) + ');out geom;'
    open(arq, 'wb').write(urllib.request.urlopen(urllib.request.Request('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': q}).encode(), {'User-Agent': 'flight-sim-build/1.0'}), timeout=70).read())
E = json.load(open(arq, encoding='utf8'))['elements']; dif = lambda a, b: (a - b + 180) % 360 - 180
for r in R:
    if r['id'] in fixo: continue
    k = math.cos(math.radians(r['lat'])); P = lambda e: np.array([((p['lon'] - r['lon']) * k * 111320, (p['lat'] - r['lat']) * 111320) for p in e['geometry']], np.float32); ponte = r['id'] in PONTE; m = None
    for e in E:
        if ('highway' in e['tags']) != ponte: continue
        p = P(e); L = math.dist(p[0], p[-1])
        if abs(p).min(0).max() > (1600 if ponte else 60): continue
        if ponte: n = L; g = math.degrees(math.atan2(*(p[-1] - p[0]))); d = np.hypot(*p.T).min(); n = L if d < 250 else 0
        else: c, (w, h), a = cv2.minAreaRect(p); n = w * h if cv2.pointPolygonTest(p, (0, 0), True) > -35 else 0; g = 90 - a
        if n and (m is None or n > m[0]): m = (n, g)
    if m and (ponte or m[0] > 150): q = 180 if ponte else 90; g = min((m[1] + q * i for i in range(4)), key=lambda g: abs(dif(g, r['frente']))); print(r['id'], r['frente'], '->', round(g % 360), end='; '); r['frente'] = round(g % 360, 1)
    else: print(r['id'], 'sem contorno', end='; ')
json.dump(R, open(f'{A}/lugares.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
