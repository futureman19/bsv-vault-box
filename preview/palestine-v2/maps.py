from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random
R = Path(__file__).parent/'maps'; R.mkdir(exist_ok=True)
g = np.random.default_rng(711); r = random.Random(711)
y, x = np.mgrid[:256, :512]
cloud = np.asarray(Image.fromarray(g.integers(0,255,(16,30),dtype='uint8')).resize((512,256),Image.Resampling.BICUBIC), float)

# Pale cream limestone with faint horizontal bedding and hairline cracks.
v = (cloud-128)*0.06 + 2.2*np.sin(y*0.5 + np.sin(x*0.015)) + g.normal(0,1.3,(256,512))
limestone = Image.fromarray(np.clip(np.array([224,218,201])+v[:,:,None],0,255).astype('uint8'))
d = ImageDraw.Draw(limestone)
for i in range(150):
    a,b = r.randrange(512), r.randrange(256); w = r.randrange(1,3); ln = r.randrange(6,30)
    c = r.randrange(198,216)
    d.line([(a,b),(a+ln, b+r.randrange(-3,4))], fill=(c,c-4,c-9), width=w)
limestone.save(R/'limestone.png')

# Warm ochre terrace soil.
ve = (cloud-128)*0.09 + g.normal(0,1.5,(256,512)) + 1.8*np.sin(y*0.7)
earth = Image.fromarray(np.clip(np.array([166,122,72])+ve[:,:,None],0,255).astype('uint8'))
earth.save(R/'earth.png')

# Shared roughness (non-color).
rough = Image.fromarray(np.clip(138 + v*1.9, 0, 255).astype('uint8'))
rough.save(R/'rough.png')
print('PALESTINE MAPS', 'limestone.png', 'earth.png', 'rough.png')
