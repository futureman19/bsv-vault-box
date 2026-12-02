from pathlib import Path
import json,hashlib,io,urllib.request
from PIL import Image,ImageDraw,ImageOps
from concurrent.futures import ThreadPoolExecutor
pairs=[('costa-rica', 'owM3_ua4Sfu7l5gmfy0jMQ/file_ecf83e6c-d4f4-4457-930d-0102be3b0249'), ('cuba', 'PLn-sKmFRf-YtkGkdhUCjQ/file_d0bdc787-0ad0-4f70-a73e-49b4cb055bfd'), ('czechia', 'Rscc73yQRX2AVh1Pgm_dtA/file_12147996-acc5-4c0d-9728-7ab0580d7ba3'), ('germany', '34B4JgDtRgalU6sxq2pcew/file_95e43a69-26c6-4b4f-bd22-dd0e49070fc2'), ('greece', 'I3gmzvXeSguzOp642BmRrA/file_db4666be-3533-45d1-8bf5-0857a0d1cc51'), ('india', 'zR9PzGBITeqNzJqVDLfLZg/file_232bc466-1433-45d6-82d9-d90a5835e014'), ('israel', 'RVHZKkUDRmS8rSh7gLvx8w/file_30968f16-ed02-4f91-a2d5-eb81a43b8ec9'), ('japan', '1ScAfaMMT92k01K0fmIL0A/file_138c3bdd-fbdd-4d9c-8b35-10e988bbb483'), ('mexico', 'kQRa0WJ1TsChq2Y2HihhOA/file_fdfaec3e-b06c-4af0-b1f3-05d84b5aadb0'), ('morocco', 'TwXGXlY1QoSfmDJqUUQMxQ/file_6058aa94-14b7-450c-b8b5-dd93c9f6687a')]
h=lambda b:hashlib.sha256(b).hexdigest()
def process(pair):
 s,url=pair; d=Path('preview')/(s+'-v2'); src=d/'poster.png'; u='https://files-cdn.x.ai/'+url+'.png'; raw=urllib.request.urlopen(u,timeout=60).read(); im=Image.open(io.BytesIO(raw)); ext={'JPEG':'jpg','PNG':'png'}[im.format]; orig=d/('provider-original.'+ext); orig.write_bytes(raw); im.convert('RGB').save(d/'promo.png'); board=Image.new('RGB',(1200,610),'#191919'); draw=ImageDraw.Draw(board)
 for i,p in enumerate([src,d/'promo.png']):
  thumb=ImageOps.contain(Image.open(p).convert('RGB'),(598,570));board.paste(thumb,(i*600+(600-thumb.width)//2,32));draw.text((i*600+16,10),s+' | '+['MODEL POSTER','PROMOTIONAL ILLUSTRATION'][i],fill='white')
 board.save(d/'comparison.jpg',quality=94);return dict(id=s,provider='xai',model='grok-imagine-image',providerUrl=u,original=orig.name,dimensions=im.size,sha256=h(raw),pngSha256=h((d/'promo.png').read_bytes()),sourceSha256=h(src.read_bytes()))
rows=list(ThreadPoolExecutor(5).map(process,pairs));Path('evidence/remake-wave-2/native.json').write_text(json.dumps(rows,indent=2)+'\n'); print([(r['id'],r['dimensions'],r['original']) for r in rows])
