from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random
R = Path(__file__).parent/'maps'; R.mkdir(exist_ok=True)
g = np.random.default_rng(909); r = random.Random(909)
y, x = np.mgrid[:256, :512]
cloud = np.asarray(Image.fromarray(g.integers(0,255,(16,30),dtype='uint8')).resize((512,256),Image.Resampling.BICUBIC), float)

# Desert sandstone: even fine grit, no directional grain.
v = (cloud-128)*0.035 + g.normal(0,3.6,(256,512))
sandstone = Image.fromarray(np.clip(np.array([190,154,108])+v[:,:,None],0,255).astype('uint8'))
sandstone.save(R/'sandstone.png')

# Shared roughness (non-color).
rough = Image.fromarray(np.clip(150 + v*1.6, 0, 255).astype('uint8'))
rough.save(R/'rough.png')

# Mother-of-pearl: pale blue/white/pink sheen, patchy across facets.
yy, xx = np.mgrid[:256, :256]
c1 = np.asarray(Image.fromarray(g.integers(0,255,(7,7),dtype='uint8')).resize((256,256),Image.Resampling.BICUBIC), float)
pearl = np.stack([
    228 + (c1-128)*0.20 + 9*np.sin(xx*0.05),
    226 + (c1-128)*0.18 + 7*np.cos(yy*0.06),
    223 + (c1-128)*0.24 + 13*np.sin((xx+yy)*0.032)], -1)
Image.fromarray(np.clip(pearl,0,255).astype('uint8')).save(R/'pearl.png')
print('QATAR MAPS', 'sandstone.png', 'dune.png', 'pearl.png', 'rough.png')

# Loose dune sand for the diorama ground: lighter, finer, wind-rippled.
dv = (cloud-128)*0.07 + 3.4*np.sin(y*2.1 + np.sin(x*0.013)*2.0) + g.normal(0,1.4,(256,512))
dune = Image.fromarray(np.clip(np.array([219,192,152])+dv[:,:,None],0,255).astype('uint8'))
dune.save(R/'dune.png')
