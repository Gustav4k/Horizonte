"""lista.txt (id|nome|lat|lon|frente|título) + Wikidata, numa consulta só -> lugares.json. A coordenada oficial só vale perto da minha."""
import json, math, os, re, urllib.parse, urllib.request
A = os.path.dirname(os.path.abspath(__file__)); L = [l.split('|') for l in open(f'{A}/lista.txt', encoding='utf8').read().splitlines()]
q = 'SELECT ?l ?c WHERE { VALUES ?l { ' + ' '.join(json.dumps(l[1], ensure_ascii=False) + '@en' for l in L) + ' } { ?i rdfs:label ?l } UNION { ?i skos:altLabel ?l } ?i wdt:P625 ?c }'
r = json.load(urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql', urllib.parse.urlencode({'query': q, 'format': 'json'}).encode(), {'User-Agent': 'flight-sim-build/1.0'}), timeout=70))['results']['bindings']; C = {}
for b in r: lo, la = map(float, re.findall(r'-?[\d.]+', b['c']['value'])[:2]); C.setdefault(b['l']['value'], []).append((la, lo))
R = []
for id, nome, la, lo, fr, tit, *fixo in L:
    la, lo = float(la), float(lo); d, a, o = min([(math.hypot((x - la) * 111320, (y - lo) * 111320 * math.cos(math.radians(la))), x, y) for x, y in C.get(nome, [])] or [(1e9, la, lo)])
    ok = d < 1500 and not fixo; R.append(dict(id=id, nome=tit, lat=a if ok else la, lon=o if ok else lo, frente=float(fr), oficial=ok, dist=round(d)))
json.dump(R, open(f'{A}/lugares.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0); assert len({r['id'] for r in R}) == len(R)
print(len(R), 'oficiais', sum(r['oficial'] for r in R), 'sem oficial', [r['id'] for r in R if not r['oficial']], 'longe', [(r['id'], r['dist']) for r in R if r['oficial'] and r['dist'] > 150])
