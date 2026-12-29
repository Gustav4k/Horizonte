# zoom.py foto x0 y0 x1 y1 [foto x0 y0 x1 y1 ...] -> Saved/zoom.png, recortes ampliados empilhados
import sys
from PIL import Image
a=sys.argv[1:]; R=[]
for i in range(0,len(a),5):
    c=Image.open(f'Saved/Teste/{a[i]}.png').convert('RGB').crop(tuple(map(int,a[i+1:i+5]))); R.append(c.resize((1600,round(1600*c.height/c.width)),Image.LANCZOS))
im=Image.new('RGB',(1600,sum(r.height for r in R))); y=0
for r in R: im.paste(r,(0,y)); y+=r.height
im.save('Saved/zoom.png')
