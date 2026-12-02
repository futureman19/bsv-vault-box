from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random
R = Path(__file__).parent/'maps'; R.mkdir(exist_ok=True)
g = np.random.default_rng(909); r = random.Random(909)
y, x = np.mgrid[:256, :512]
cloud = np.asarray(Image.fromarray(g.integers(0,255,(16,30),dtype='uint8')).resize((512,256),Image.Resampling.BICUBIC), float)

# Desert sandstone with faint dune ripple striations.
v = (cloud-128)*0.05 + 2.6*np.sin(y*0.9 + np.sin(x*0.01)) + g.normal(0,1.1,(256,512))
sandstone = Image.fromarray(np.clip(np.array([201,172,126])+v[:,:,None],0,255).astype('uint8'))
d = ImageDraw.Draw(sandstone)
for i in range(120):
    a,b = r.randrange(512), r.randrange(256); w = r.randrange(1,3); ln = r.randrange(8,40)
    c = r.randrange(180,205)
    d.line([(a,b),(a+ln, b+r.randrange(-2,3))], fill=(c,c-8,c-16), width=w)
sandstone.save(R/'sandstone.png')

# Shared roughness (non-color).
rough = Image.fromarray(np.clip(150 + v*1.6, 0, 255).astype('uint8'))
rough.save(R/'rough.png')
print('QATAR MAPS', 'sandstone.png', 'rough.png')
