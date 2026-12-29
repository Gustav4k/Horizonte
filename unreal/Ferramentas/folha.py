"""folha.py [ids...]: junta as fotos da vitrine (frente e trás) em Saved/folha.png"""
import sys, os
from PIL import Image, ImageDraw
I = sys.argv[1:]; im = Image.new('RGB', (1920, 540 * len(I)))
for i, d in enumerate(I):
    for k, s in enumerate(('', '_tras')):
        f = f'Saved/Vitrine/{d}{s}.png'
        if os.path.exists(f): im.paste(Image.open(f).convert('RGB').crop((100, 90, 1180, 698)).resize((960, 540)), (960 * k, 540 * i))
    ImageDraw.Draw(im).text((10, 540 * i + 8), d, fill=(255, 40, 40), font_size=30)
im.save('Saved/folha.png')
