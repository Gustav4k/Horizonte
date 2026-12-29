# python junta.py saida.jpg id ... : junta as quatro vistas do ver.py (uma aeronave por linha)
import sys; from PIL import Image
o, ids = sys.argv[1], sys.argv[2:]; f = Image.new('RGB', (1920, 270 * len(ids)))
for r, i in enumerate(ids):
    for k in range(4): f.paste(Image.open(f'Saved/v{k}_{i}.jpg').resize((480, 270), 3), (480 * k, 270 * r))
f.save(o, quality=90)
