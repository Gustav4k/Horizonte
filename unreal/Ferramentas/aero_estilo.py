"""Como é cada aeroporto de verdade: (nome no mapa, altura m, cobertura, quanto ela sobe m, passo ou alcance m, parede, telhado) ou (nome, altura, forma própria).
Coberturas: plano, onda, arcos, dente, abobada (sobe da beira para o meio), arco, asa (beiral mais alto que o centro). Parede e telhado são os tipos de aero.py."""
ESTILO = {
 'GRU': [('Terminal 3', 24, 'arco', 7, 0, 3, 6), ('Terminal [12]', 17, 'plano', 0, 0, 13, 5)], # T3: caixa de vidro; T1 e T2: concreto dos anos 80
 'GIG': [('Terminal', 21, 'plano', 0, 0, 13, 5), ('Píer', 14, 'plano', 0, 0, 3, 6)],
 'SDU': [('Embarque', 11, 'plano', 0, 0, 3, 6), ('', 14, 'plano', 0, 0, 4, 5)],
 'CGH': [('', 17, 'plano', 0, 0, 4, 5)], 'BSB': [('Píer|LATAM', 13, 'arco', 4, 0, 3, 6), ('', 20, 'arco', 6, 0, 3, 6)],
 'VCP': [('Pier', 14, 'arco', 3, 0, 3, 6), ('Terminal 1', 23, 'onda', 4, 60, 3, 6)], 'CWB': [('', 16, 'arco', 4, 0, 3, 6)], 'POA': [('', 18, 'arco', 6, 0, 3, 6)], 'FLN': [('', 17, 'onda', 4, 60, 3, 6)], 'NAT': [('', 18, 'arcos', 6, 45, 3, 6)],
 'JFK': [('TWA|Head House', None, 'twa'), ('Terminal 4', 26, 'arco', 9, 0, 3, 6), ('Terminal 5', 17, 'arco', 4, 0, 3, 5), ('Terminal 8', 23, 'arcos', 8, 55, 3, 6), ('Terminal 1|New Terminal', 25, 'arco', 8, 0, 3, 6), ('Terminal 7', 16, 'plano', 0, 0, 4, 5)],
 'LAX': [('Theme', None, 'tema'), ('Bradley|International|West Gates|Midfield', 25, 'onda', 9, 70, 3, 6), ('', 16, 'plano', 0, 0, 3, 5)],
 'SFO': [('International|Main', 25, 'asa', 9, 0, 3, 6)], 'ORD': [('Terminal 1|Concourse [BC]', 17, 'abobada', 9, 16, 3, 3)], 'MIA': [('', 19, 'plano', 0, 0, 3, 5)], 'LAS': [('', 18, 'plano', 0, 0, 3, 5)], 'YYZ': [('Terminal 1', 24, 'arco', 8, 0, 3, 6)], 'MEX': [('', 17, 'plano', 0, 0, 13, 5)], 'CUN': [('', 14, 'plano', 0, 0, 3, 5)],
 'EZE': [('', 19, 'arco', 6, 0, 3, 6)], 'SCL': [('', 20, 'arco', 5, 0, 3, 6)], 'BOG': [('', 20, 'arco', 4, 0, 3, 6)], 'LIM': [('', 19, 'plano', 0, 0, 3, 5)],
 'MAD': [('T4|Terminal 4|Sat', 20, 'onda', 6, 18, 3, 6), ('', 16, 'plano', 0, 0, 4, 5)], # T4: ondas de asa de gaivota a cada 18 m
 'BCN': [('T1|Terminal 1', 24, 'abobada', 8, 60, 3, 6), ('', 16, 'plano', 0, 0, 3, 5)], 'LIS': [('', 16, 'plano', 0, 0, 3, 5)],
 'CDG': [('Terminal 1$|^Aérogare 1', None, 'tambor'), ('2E|2F|Hall [KLM]|Terminal 2', 17, 'abobada', 8, 22, 3, 6)],
 'LHR': [('Terminal 5(?![BC])|^T5$', 25, 'arco', 13, 0, 3, 6), ('Terminal 2|Queen', 24, 'onda', 6, 65, 3, 6), ('', 17, 'plano', 0, 0, 3, 5)], # T5: um só arco de 156 m
 'BRU': [('', 19, 'arco', 4, 0, 3, 6)], 'FRA': [('Terminal 2', 24, 'arcos', 7, 40, 3, 6), ('Terminal 3', 24, 'plano', 0, 0, 3, 5), ('', 21, 'plano', 0, 0, 4, 5)], 'ZRH': [('Dock|Midfield', 18, 'asa', 5, 0, 3, 6), ('', 20, 'arco', 5, 0, 3, 6)], 'FCO': [('', 19, 'plano', 0, 0, 3, 5)], 'ATH': [('', 19, 'arco', 4, 0, 3, 6)],
 'IST': [('', 26, 'arcos', 9, 40, 3, 6)], 'CAI': [('', 20, 'arco', 6, 0, 3, 6)], 'CMN': [('', 17, 'plano', 0, 0, 3, 5)], 'CPT': [('', 18, 'arco', 6, 0, 3, 6)],
 'DXB': [('3|Concourse [AB]', 17, 'abobada', 14, 38, 3, 6), ('Concourse|1', 17, 'arcos', 6, 40, 3, 6)], 'DOH': [('', 22, 'onda', 13, 130, 3, 6)], 'BOM': [('2', 26, 'plano', 0, 0, 3, 5)], 'KTM': [('', 13, 'plano', 0, 0, 13, 5)],
 'BKK': [('Concourse|Sat|Midfield', 12, 'abobada', 13, 20, 3, 3), ('', 34, 'onda', 6, 60, 3, 6)], 'SIN': [('Jewel', 14, 'abobada', 22, 85, 3, 3), ('', 20, 'plano', 0, 0, 3, 5)],
 'HKG': [('', 19, 'arcos', 8, 36, 3, 6)], 'PVG': [('', 22, 'asa', 12, 0, 3, 6)], 'HND': [('', 23, 'arco', 6, 0, 3, 6)], 'SYD': [('', 18, 'plano', 0, 0, 3, 5)], 'AKL': [('', 16, 'arco', 4, 0, 3, 6)],
}
# altura da torre de controle, em metros, quando o mapa não diz
TORRE = {'BKK': 132, 'HND': 116, 'JFK': 98, 'CAI': 110, 'LHR': 87, 'DXB': 87, 'IST': 90, 'SIN': 81, 'LAX': 84, 'SFO': 67, 'MIA': 100, 'LAS': 107, 'ORD': 79, 'YYZ': 71, 'MAD': 71, 'CDG': 80, 'FRA': 70, 'PVG': 80, 'DOH': 85, 'BOM': 84, 'HKG': 80, 'GRU': 43, 'GIG': 56, 'BSB': 45, 'SYD': 45}
