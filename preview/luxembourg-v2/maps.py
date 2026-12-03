from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
phase=.12*y+.035*x+1.4*np.sin(.024*x)+.45*np.sin(.041*y);g=2.8*n+7*np.sin(phase)+14*np.maximum(0,np.cos(phase+.4))**18;im=np.array([63,74,76])+g[:,:,None];accent=im*.78+np.array([8,14,0]);
Image.fromarray(np.clip(im,0,255).astype('uint8')).save(P/'shell.png');Image.fromarray(np.clip(155+g*2,0,255).astype('uint8')).save(P/'rough.png');Image.fromarray(np.clip(accent,0,255).astype('uint8')).save(P/'weave.png')
