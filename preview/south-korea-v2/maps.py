from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);Y,X=np.mgrid[:256,:512];u=(X+.5)/512;v=(Y+.5)/256
s=np.zeros((256,512,3))+[13,15,23];t=(v+.29*u+.055*np.sin(u*np.pi*2))%1
for center,width,col in [(.29,.021,[240,6,119]),(.34,.007,[255,105,178]),(.64,.013,[16,232,248]),(.69,.032,[3,192,220])]:s[np.abs(t-center)<width]=col
shade=np.sin(u*25+v*13)*1.5;Image.fromarray(np.uint8(np.clip(s+shade[:,:,None],0,255))).save(R/'shell.png');Image.fromarray(np.uint8(55+12*np.sin(u*44+v*18)+4*np.cos(v*57))).save(R/'rough.png')
