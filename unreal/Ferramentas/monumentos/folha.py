from PIL import Image, ImageDraw; import os, sys; A = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(A, '..', '..', 'Dados', 'gerado', 'monumentos', 'ver'); I = [l.split('|')[0] for l in open(A + '/lista.txt', encoding='utf8')]; I = [i for i in I if os.path.exists(f'{V}/{i}.jpg')]
for n in range(0, len(I), 25):
    im = Image.new('RGB', (2000, 1500))
    for k, i in enumerate(I[n:n + 25]): im.paste(Image.open(f'{V}/{i}.jpg').resize((398, 298)), (400 * (k % 5), 300 * (k // 5))); ImageDraw.Draw(im).text((400 * (k % 5) + 5, 300 * (k // 5) + 4), i, fill=0)
    im.save(f'{V}/folha{n // 25}.png')
