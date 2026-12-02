from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).parent/'maps';R.mkdir(exist_ok=True);Y,X=np.mgrid[:256,:512];rng=np.random.default_rng(463)
v=6*np.cos(.28*X+1.5*np.sin(Y*.23))*np.cos(.27*Y+.9*np.sin(X*.37))+rng.normal(0,3,X.shape);rgb=np.array([161,92,60])+v[:,:,None]*[1,.69,.54];rough=110+3*v
Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(R/'grain.png');Image.fromarray(np.clip(rough,0,255).astype('uint8')).save(R/'rough.png')
