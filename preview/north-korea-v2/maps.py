from pathlib import Path
from PIL import Image
import math,random
r=Path(__file__).resolve().parent/'maps';r.mkdir(exist_ok=True);rng=random.Random(923)
a=Image.new('RGB',(192,192));b=Image.new('L',a.size)
for y in range(a.height):
 for x in range(a.width):
  t=round(4*math.sin(x*math.tau/96+.7*math.sin(y*math.tau/192))+rng.uniform(-3,3));a.putpixel((x,y),(17+t,18+t,21+t));b.putpixel((x,y),round(52+7*math.cos(x*math.tau/192)+rng.uniform(-4,4)))
a.save(r/'lacquer.png');b.save(r/'satin.png')
