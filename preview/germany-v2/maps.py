from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).parent/'maps';R.mkdir(exist_ok=True);Y,X=np.mgrid[:256,:512];g=np.random.default_rng(241)
# Sawn cathedral figure and fine pores within undulating growth rings.
l=Y+10*np.sin(X/97+Y/59)+17*np.exp(-((X-184)/100)**2)*np.sin(Y/43)+3*np.sin(X/39+Y/24);v=9*np.sin(l*.32)+4*np.sin(l*.83)+7*np.cos(l*.084)-9*(np.cos(l*.34)>.92)+g.normal(0,1.8,X.shape)
Image.fromarray(np.clip(np.array([121, 76, 40])+v[:,:,None]*[1,.78,.53],0,255).astype('uint8')).save(R/'grain.png');Image.fromarray(np.clip(126+v*1.7,0,255).astype('uint8')).save(R/'rough.png')
