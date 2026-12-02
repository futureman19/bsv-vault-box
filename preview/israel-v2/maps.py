from PIL import Image
import numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent/'maps';p.mkdir(exist_ok=True);rng=np.random.default_rng(89);y,x=np.mgrid[:256,:512];noise=rng.normal(0,1,x.shape);field=np.sin(y*.082+np.sin(x*.027)*2)+.6*np.cos(y*.15+x*.017)+noise*.45
rgb=np.array([199,176,141])+field[:,:,None]*5.2;Image.fromarray(rgb.clip(0,255).astype('uint8')).save(p/'surface.png');Image.fromarray((180+7*field).clip(0,255).astype('uint8')).save(p/'rough.png')
