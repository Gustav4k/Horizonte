"""Coordenadas comuns: metros locais (x leste, y norte) em volta da entrada da baía."""
import math
LAT0, LON0 = -22.955, -43.175
Z = 14
BOX = (-23.10, -43.36, -22.80, -43.02)      # terreno: sul, oeste, norte, leste
CITY = (-23.015, -43.255, -22.895, -43.155)  # prédios e ruas
GALEAO = (-22.8125, -43.2636), (-22.8290, -43.2385) # cabeceiras 15 e 33
HANGAR = 2230, 470                          # metros da cabeceira 15 ao longo da pista e para nordeste dela
KY = 6371000 * math.pi / 180
KX = KY * math.cos(math.radians(LAT0))
def xy(lat, lon): return (lon - LON0) * KX, (lat - LAT0) * KY
def tile(lat, lon, z=Z):
    n = 2 ** z; return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
def tiles():
    x0, y0 = tile(BOX[2], BOX[1]); x1, y1 = tile(BOX[0], BOX[3])
    return range(int(x0), int(x1) + 1), range(int(y0), int(y1) + 1)
