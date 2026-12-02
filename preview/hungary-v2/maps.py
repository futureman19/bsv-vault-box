from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];n=np.random.default_rng(97).normal(0,1,x.shape)
v=.5+.5*np.sin(.021*x+.031*y+1.7*np.sin(.025*y));g=v**2.3;rgb=np.array([36,105,88])+g[:,:,None]*[109,34,-43]+n[:,:,None]*1.4;rough=63+21*v+1.2*n
im=Image.new('RGB',(512,256),'#154e49');d=ImageDraw.Draw(im)
for q in range(-1,5):
 a=q*128+64;d.line([(a,213),(a+5,177),(a,142),(a,111)],fill='#d9b358',width=5);d.polygon([(a+1,188),(a-35,158),(a-48,119),(a-18,138)],fill='#9bb664');d.polygon([(a+4,162),(a+22,124),(a+50,112),(a+32,145)],fill='#cbad53');d.polygon([(a-34,42),(a-11,67),(a,34),(a+11,68),(a+35,40),(a+29,88),(a+15,111),(a,122),(a-17,109),(a-30,86)],fill='#ecbd62');d.polygon([(a-23,68),(a,90),(a+23,69),(a+13,96),(a,110),(a-14,95)],fill='#b58242')
for j in [13,22,233,242]:d.line((0,j,512,j),fill='#d2b168',width=3)
Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(rough,0,255))).save(P/'rough.png');im.resize((512,256),Image.Resampling.LANCZOS).save(P/'band.png')
