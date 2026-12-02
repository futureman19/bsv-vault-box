from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
R=Path(__file__).resolve().parent
board=Image.new('RGB',(1200,760),'#13181e');draw=ImageDraw.Draw(board)
for name,box,label in [('desktop-closed.png',(0,30,600,452),'DESKTOP / CLOSED'),('desktop-open.png',(600,30,1200,452),'DESKTOP / OPEN'),('poster.jpg',(0,480,600,760),'SOURCE / CYCLES'),('mobile-closed.png',(600,480,900,760),'TOUCH / CLOSED'),('mobile-open.png',(900,480,1200,760),'TOUCH / OPEN')]:
 im=Image.open(R/name).convert('RGB');im.thumbnail((box[2]-box[0],box[3]-box[1]));board.paste(im,(box[0]+(box[2]-box[0]-im.width)//2,box[1]));draw.text((box[0]+12,box[1]-20),label,fill='#edd8ae')
board.save(R/'comparison.jpg',quality=90)
