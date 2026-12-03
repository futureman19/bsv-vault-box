from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];n=np.random.default_rng(71).normal(0,1,x.shape);sin=np.sin;pi=np.pi
K='senegal'
if K=='niger':
 g=4*n+2*sin(.35*x+.82*y)+5*sin(.023*x+.042*y); rgb=[132,63,38];a=np.zeros((*x.shape,3))+[111,46,29];a[(y%64<8)]=[54,34,28];d=abs(x%64-32)/32+abs(y%94-47)/47;a[(abs(d-.83)<.11)]=[210,136,70];a[(abs(d-.57)<.07)]=[39,71,63];a[(abs(d-.35)<.05)]=[234,195,129];a[(y%64<3)&(x%12<7)]=[221,188,131];weave=g*.5
elif K=='oman':
 g=4*sin(.14*y+.6*sin(.043*x))+3*n+8*sin(.028*y+.022*x);rgb=[101,63,47];a=np.zeros((*x.shape,3))+[37,89,91];u=abs((x%80)-40)/40;v=abs(y%96-48)/48;a[abs(u+v-.88)<.08]=[182,176,148];a[abs(u-v)<.075]=[74,141,137];a[(y%112<12)]=[190,159,98];a[(y%112<5)]=[65,44,35];a[(abs(u+v-.43)<.065)]=[226,219,191];weave=2*sin(y*.8)+n*2
else:
 g=6*sin(.55*y+.55*sin(x*.33))+4*sin(x*.86+y*.72)+2*n;rgb=[165,125,77];a=np.zeros((*x.shape,3))+[216,174,105];a[(y%100>35)&(y%100<72)]=[87,113,72];a[(y%100<16)]=[111,52,37];a[(y%100>77)&(y%100<86)]=[52,73,61];a[((x+y//3)%28<7)&(y%100>42)&(y%100<68)]=[232,193,122];weave=10*sin((x+y)*.64)*np.where((x//8+y//6)%2==0,1,-1)+5*sin(y*1.02)+n*2
for f,data in [('shell',g[:,:,None]+rgb),('rough',153+2*g),('weave',a+weave[:,:,None])]:Image.fromarray(np.uint8(np.clip(data,0,255))).save(P/(f+'.png'))
