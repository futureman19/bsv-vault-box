from pathlib import Path
from PIL import Image
import numpy as np
P=Path(__file__).parent/'maps'; P.mkdir(exist_ok=True)
y,x=np.mgrid[:256,:512];rng=np.random.default_rng(71)
def field(w,h):
 a=rng.integers(0,256,(h,w),dtype=np.uint8)
 return (np.asarray(Image.fromarray(a).resize((512,256),Image.Resampling.BICUBIC)).astype(float)-128)/96
fiber=field(120,18)*3+field(50,140)*2+rng.normal(0,1,x.shape)*1.5
cloud=field(13,6)*5+field(45,25)*3
fiber+=cloud
shell=np.array([48,73,52])+(.65*fiber+3*np.sin(y*.22+.7*np.sin(x*.04)))[:,:,None]
warp=x+2.1*np.sin(y*.062)+1.2*field(30,16); h=y+2*np.sin(x*.06)+field(17,8)*1.8
u=(warp%128)-64;v=h-128
im=np.zeros((*x.shape,3))+[184,108,60]
# Broken pairs of chevrons around a small red lozenge; ink skips within fibres.
char=((np.abs(np.abs(u)*1.43+np.abs(v)-78)<9)&(np.abs(v)<70)) | ((np.abs(v)>99)&(np.abs(v)<105))
red=((np.abs(u)*1.3+np.abs(v)<34) | ((np.abs(v)>82)&(np.abs(v)<92)) | ((np.abs(u)>51)&(np.abs(v)<18)))
im[char]=[51,39,32];im[red]=[149,52,36];im+=fiber[:,:,None]
for f,a in [('shell',shell),('rough',141+2*fiber),('weave',im)]:Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/(f+'.png'))
