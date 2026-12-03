from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];n=np.random.default_rng(97).normal(0,1,x.shape)
u=y+.004*(x-245)**2*.09+7*np.sin(x*.009+y*.045)+3*np.sin(.026*x);g=7*np.sin(u*.34)+5*np.cos(u*.095)+10*np.sin(u*.049)+2.5*n;rgb=np.array([128,60,36])+g[:,:,None]*[1,.78,.52];rough=100+g*.93
im=Image.new('RGB',(512,256),'#39251d');d=ImageDraw.Draw(im)
for q in range(-1,9):
 a=q*64;h=34+17*(q%3);d.rounded_rectangle((a+4,34,a+60,218),radius=14,outline='#ca9657',width=4);d.line([(a+14,180),(a+14,124),(a+32,124),(a+32,h+22),(a+51,h+22)],fill='#dca662',width=8);d.line([(a+25,186),(a+48,161),(a+48,125)],fill='#7bb3a0',width=7);d.ellipse((a+12,48,a+23,61),fill='#f2c38a')
for j in [12,23,232,243]:d.line((0,j,512,j),fill='#d4a565',width=3)
Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(rough,0,255))).save(P/'rough.png');im.resize((512,256),Image.Resampling.LANCZOS).save(P/'band.png')
