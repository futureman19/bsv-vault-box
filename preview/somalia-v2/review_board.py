from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent; board=Image.new('RGB',(1170,680),'#10151a');draw=ImageDraw.Draw(board)
for n,x,y,w,h in [('desktop-closed',0,0,460,330),('desktop-open',460,0,460,330),('desktop-open-rear',0,340,460,330),('poster',460,340,460,330),('mobile-closed',920,0,245,330),('mobile-open',920,340,245,330)]:
 im=Image.open(R/(n+'.png')).convert('RGB');im.thumbnail((w,h-20));board.paste(im,(x+(w-im.width)//2,y));draw.text((x+12,y+h-15),n,fill='#e9d7ad')
board.save(R/'comparison.jpg',quality=92)
