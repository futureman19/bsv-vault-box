from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)

def save(f,a):Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/f)
g=2.8*n+2*np.cos(x*.09+y*.1);save('shell.png',[240,237,225]+g[:,:,None]);save('rough.png',170+g*3)
u=x%64-32;v=(y%128-64)/2;a=np.maximum(abs(u),abs(v));b=(abs(u)+abs(v))*.7071;star=np.minimum(a,b);im=np.empty((256,512,3));im[:]=[238,236,219];im[star<21]=[32,87,154];im[star<15]=[227,232,216];im[star<11]=[38,116,162];im[star<6]=[13,48,103];im[(abs(u)+abs(v)>46)]=[20,59,130];im[(abs(u)>30)|(abs(v)>30)]=[190,188,171];save('weave.png',im+g[:,:,None]*.7)
