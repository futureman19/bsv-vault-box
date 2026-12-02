from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,math,random
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rng=np.random.default_rng(224);noise=rng.normal(0,1,x.shape);random.seed(83)
def store(a,n): Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/n)
g=11*np.cos(y*1.1+np.sin(x*.08))+7*np.sin(x*.86+2*(y//5%2))+4*np.sin(y*.15)+noise*2
store(np.array([184,143,75])+g[:,:,None],'shell.png');store(145+g*1.8,'rough.png');a=np.full((256,512,3),[208,162,87]);phase=np.abs((x%128)-64)/64+np.abs(y-128)/106
for k,color in [(1.70,[42,33,26]),(1.48,[156,33,53]),(1.20,[218,168,87]),(1.02,[41,32,29]),(.83,[159,30,49]),(.54,[228,185,103]),(.33,[33,29,25])]:a[phase<k]=color
a[(y<9)|(y>247)]=[128,32,41];store(a+g[:,:,None]*.88,'weave.png')