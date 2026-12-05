from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
phase=.023*x+.044*y+.72*np.sin(.032*x+.021*y)+.24*np.sin(.085*y+.013*x)
g=-52*np.exp(-(np.sin(phase)/.073)**2)-12*np.exp(-(np.sin(phase*2+.045*y)/.13)**2)+4*np.sin(.011*x+.06*y)+1.7*n;rgb=[233,231,224]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(115+2*g,0,255))).save(P/'rough.png')
im=np.zeros((256,512,3),dtype='uint8')+[103,77,43];pat=(np.abs((y-128)/85-np.sin(x*np.pi/64))<.09)|(np.abs((y-128)/85+np.sin(x*np.pi/64))<.09)|((y%245)<7);im[pat]=[229,183,92]
Image.fromarray(im.astype('uint8')).save(P/'weave.png')
