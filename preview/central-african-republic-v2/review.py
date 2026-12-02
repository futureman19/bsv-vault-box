from pathlib import Path
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True);c=b.new_context(offline=True,viewport={'width':1280,'height':960});p=c.new_page();p.goto((R/(R.name+'.html')).as_uri());p.wait_for_function('pilot.ready');label=p.locator('canvas').get_attribute('aria-label');assert R.name.removesuffix('-v2').replace('-',' ') in label.lower();p.locator('canvas').hover();p.mouse.wheel(0,-520);p.wait_for_timeout(350);p.locator('canvas').screenshot(path=str(R/'feature-closeup.png'));b.close()
board=Image.new('RGB',(1280,970),'#10151a');dr=ImageDraw.Draw(board)
for n,x,y,w,h in [('desktop-closed',0,0,500,455),('desktop-open',500,0,500,455),('mobile-closed',1000,0,280,940),('feature-closeup',0,455,1000,460)]:
 im=Image.open(R/(n+'.png'));im.thumbnail((w,h));board.paste(im,(x+(w-im.width)//2,y));dr.text((x+8,y+h),n,fill='#dbc9a1')
board.save(R/'comparison.jpg',quality=87)
