from pathlib import Path
from PIL import Image
import numpy as np
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rng=np.random.default_rng(71);n=rng.normal(0,1,x.shape)
s='solomon-islands'
if s=='solomon-islands':
 rib=np.where((x//10+y//10)%2==0,np.cos(x*.63),np.cos(y*.63));g=7*rib+2*n+5*np.cos(.059*x+.017*y);rgb=[29,86,84];base=[187,161,115];stripe=((x+y)//17%5==0)|((x-y)//17%8==0);im=np.where(stripe[:,:,None],[37,56,50],base)+g[:,:,None];im[(y<11)|(y>244)]=[235,220,183]
elif s=='suriname':
 phase=y*.35+.9*np.sin(x*.018)+1.6*np.sin(x*.038+y*.06);g=9*np.sin(phase)+4*np.sin(3*phase)+3*n;rgb=[158,86,48];u=np.abs(x%100-50);v=np.abs(y-128);im=np.zeros((*x.shape,3))+[23,70,55];im[(np.abs(2*u+v-97)<17)|(np.abs(2*u-v-29)<10)]=[164,55,39];im[(np.abs(2*u+v-74)<4)|(np.abs(v-107)<4)]=[227,169,96];im+=g[:,:,None]*.3
else:
 g=7*np.sin(.093*y+.5*np.cos(x*.09))+3*n+5*np.sin(.21*y+.012*x);rgb=[49,79,56];u=np.abs(x%90-45);v=np.abs(y-128);im=np.zeros((*x.shape,3))+[183,104,63];im[(v<72)&((u+v*.68)%47<20)]=[50,42,35];im[(v>74)&(v<106)]=[146,45,35];im[(v>110)&(v<118)]=[48,43,36];im+=g[:,:,None]*.76
for f,a in [('shell',rgb+g[:,:,None]),('rough',129+g*2),('weave',im)]:Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/(f+'.png'))
