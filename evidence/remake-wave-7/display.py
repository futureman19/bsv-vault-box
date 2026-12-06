from pathlib import Path as P
import hashlib,sys,json,subprocess,zipfile
import numpy as np,onnxruntime as ort
from PIL import Image
E=P('evidence/remake-wave-7');D=E/'local-gallery';D.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
model=P(sys.argv[1]);digest=sha(model);assert digest=='ec90f9f71386729be0d7ffb324ac4c61a55f3539c8e7ff42ab57984952005ce9'
rows=json.loads((E/'accepted.json').read_bytes());jobs=[]
assert len(rows)==9 and {r['id'] for r in rows}==set('niger oman senegal suriname uganda tuvalu tunisia atlantic-ocean southern-ocean'.split())
for r in rows:
 s=r['id'];folder=E/'sources'/r['version'];p=folder/'promo.png';poster=folder/'poster.png';assert sha(p)==r['promo_png_sha256'] and sha(poster)==r['source_poster_sha256'];jobs.extend([(s,'promo',p,r['approved_call']),(s,'poster',poster,r['approved_call'])])
print('All inputs verified',flush=True); so=ort.SessionOptions();so.intra_op_num_threads=4; so.enable_cpu_mem_arena=False;session=ort.InferenceSession(str(model),sess_options=so,providers=['CPUExecutionProvider']);records=json.loads((D/'derivatives.json').read_bytes()) if (D/'derivatives.json').exists() else []
for s,role,p,c in jobs:
 prior=[r for r in records if r['id']==s and r['role']==role]
 if prior:
  assert len(prior)==1 and prior[0]['output_sha256']==sha(prior[0]['output']) and prior[0]['source_sha256']==sha(p) and prior[0]['onnx_sha256']==digest
  continue
 im=np.asarray(Image.open(p).convert('RGB'));h,w,_=im.shape;out=Image.new('RGB',(4*w,4*h));pad=16; tile=192; arr=np.pad(im,((pad,pad),(pad,pad),(0,0)),mode='reflect')
 for y in range(0,h,tile):
  for x in range(0,w,tile):
   th=min(tile,h-y);tw=min(tile,w-x);q=arr[y:y+th+2*pad,x:x+tw+2*pad]; v=session.run(None,{'input':np.ascontiguousarray(q.transpose(2,0,1)[None],dtype=np.float32)/255})[0][0,:,4*pad:4*(pad+th),4*pad:4*(pad+tw)];out.paste(Image.fromarray(np.rint(255*np.clip(v.transpose(1,2,0),0,1)).astype('uint8')),(4*x,4*y))
 if role=='poster':out=out.resize((3840,3520),Image.Resampling.LANCZOS)
 dst=D/f'{s}-{role}.webp';out.save(dst,quality=94,method=4);back=Image.open(dst);back.load();assert back.size==out.size
 records.append(dict(id=s,role=role,approved_promo_call=c,source=p.as_posix(),source_sha256=sha(p),source_size=[w,h],source_bytes=p.stat().st_size,output=dst.as_posix(),output_sha256=sha(dst),output_size=out.size,output_bytes=dst.stat().st_size,transform='Real-ESRGAN x4plus 4x'+(' + Lanczos' if role=='poster' else ''),onnx_sha256=digest,label='AI-upscaled; not native 4K'));tmp=D/'ledger.tmp';tmp.write_text(json.dumps(records,indent=2));tmp.replace(D/'derivatives.json');print(len(records),s,role,flush=True)