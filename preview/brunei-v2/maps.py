from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).parent/'maps';R.mkdir(exist_ok=True);Y,X=np.mgrid[:256,:512];rng=np.random.default_rng(463)
a=abs((X//3+9*(Y//48))%18-9);b=abs((Y//3)%16-8);mask=((a+b==8)|(a+b==5)|((a<=1)&(b<=1)));v=3*np.sin(X*np.pi/2)+4*np.cos(Y*np.pi/2)+rng.normal(0,1,X.shape);rgb=np.where(mask[:,:,None],np.array([213,166,74]),np.array([23,46,127]))+v[:,:,None];rough=np.where(mask,92,165)+3*v
Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(R/'grain.png');Image.fromarray(np.clip(rough,0,255).astype('uint8')).save(R/'rough.png')
