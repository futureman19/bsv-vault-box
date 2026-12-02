from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, random, math
R = Path(__file__).parent/'maps'; R.mkdir(exist_ok=True)
g = np.random.default_rng(711); r = random.Random(711)
y, x = np.mgrid[:256, :512]
cloud = np.asarray(Image.fromarray(g.integers(0,255,(16,30),dtype='uint8')).resize((512,256),Image.Resampling.BICUBIC), float)

# Pale cream limestone: faint bedding, hairline cracks and shallow ashlar joints.
v = (cloud-128)*0.06 + 2.2*np.sin(y*0.5 + np.sin(x*0.015)) + g.normal(0,1.3,(256,512))
limestone = Image.fromarray(np.clip(np.array([224,218,201])+v[:,:,None],0,255).astype('uint8'))
d = ImageDraw.Draw(limestone)
for i in range(150):
    a,b = r.randrange(512), r.randrange(256); w = r.randrange(1,3); ln = r.randrange(6,30)
    c = r.randrange(198,216)
    d.line([(a,b),(a+ln, b+r.randrange(-3,4))], fill=(c,c-4,c-9), width=w)
# shallow course lines, staggered per course, so flat faces read as laid stone
for row,cy in enumerate(range(0,256,42)):
    d.line([(0,cy),(512,cy)], fill=(196,190,174), width=2)
    off = 0 if row%2 else 32
    for cx in range(off,512,64):
        d.line([(cx,cy),(cx,min(255,cy+42))], fill=(201,195,179), width=1)
limestone = limestone.filter(ImageFilter.GaussianBlur(0.4))
limestone.save(R/'limestone.png')

# Warm ochre terrace soil, fine plate grain and a little organic mottle.
ve = (cloud-128)*0.075 + g.normal(0,2.2,(256,512)) + 1.6*np.sin(y*0.9) + 1.1*np.sin(y*0.22+x*0.31)
earth = Image.fromarray(np.clip(np.array([131,88,50])+ve[:,:,None]*1.35,0,255).astype('uint8'))
earth.save(R/'earth.png')

# Woven keffiyeh cloth: fine warp/weft with a soft fibre irregularity.
n = 160
yy, xx = np.mgrid[:n, :n]
warp = 2.4*np.sin(yy*2*np.pi/4.0)
weft = 2.0*np.sin(xx*2*np.pi/4.0)
fib = np.asarray(Image.fromarray(g.normal(0,255,(20,20)).clip(0,255).astype('uint8')).resize((n,n),Image.Resampling.BICUBIC),float)
cl = np.array([232,230,224]) + ((warp+weft)[:,:,None]*0.55) + ((fib-128)*0.035)[:,:,None] + g.normal(0,1.0,(n,n))[:,:,None]
weave = Image.fromarray(np.clip(cl,0,255).astype('uint8'))
d = ImageDraw.Draw(weave)
for i in range(0,n,4): d.line([(0,i),(n,i)], fill=(224,222,216), width=1)
for i in range(0,n,4): d.line([(i,0),(i,n)], fill=(228,226,220), width=1)
weave.save(R/'keffiyeh.png')

# Shared roughness (non-color).
rough = Image.fromarray(np.clip(138 + v*1.9, 0, 255).astype('uint8'))
rough.save(R/'rough.png')
print('PALESTINE MAPS', 'limestone.png', 'earth.png', 'keffiyeh.png', 'rough.png')
