from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
phase=.035*y+.34*np.sin(x*.042)+.13*np.sin(x*.094+y*.035)
g=5*np.sin(phase)+2*np.cos(phase*4)+n*1.0
rgb=[25, 53, 80]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(99+4*g,0,255))).save(P/'rough.png')
