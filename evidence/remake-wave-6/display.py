"""Run from repository root, with a local ONNX file as the only argument."""
import sys,json,hashlib,subprocess
from pathlib import Path as P
import numpy as np,onnxruntime as ort
from PIL import Image
E=P('evidence/remake-wave-6'); D=E/'local-gallery'; D.mkdir(exist_ok=True)
sha=lambda p: hashlib.sha256(P(p).read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())
model=P(sys.argv[1]); digest=sha(model); assert digest=='ec90f9f71386729be0d7ffb324ac4c61a55f3539c8e7ff42ab57984952005ce9'
base='42ee39658cc03815352ff45b4350c5852fc37854'; ledger=json.loads(subprocess.check_output(['git','show',f'{base}:{E.as_posix()}/model-ledger.json'])); approved=load(E/'owner-promo-decisions.json')['approved']; assert {k:v['call'] for k,v in approved.items()}==dict(italy=25,latvia=2,libya=3,lithuania=26,luxembourg=5,mali=6,mauritania=27,mauritius=28,nauru=9,nicaragua=29)
assert len(ledger)==10 and set(approved)=={r['id'] for r in ledger}; jobs=[]
for r in ledger:
 s=r['id']; a=approved[s]; c=a['call']; b=E/'promotions'/s
 if c>=25:b=b/f'correction-{c}'
 for key in ('glb','html','poster','source','zip'):assert sha(r[key]['path'])==r[key]['sha256']
 assert sha(b/'native.jpeg')==a['native_sha256'] and sha(b/'promo.png')==a['png_sha256']
 for role,p,size in [('promo',b/'promo.png',(1056,976)),('poster',P(r['poster']['path']),(720,660))]:
  assert Image.open(p).size==size;jobs.append((s,role,p,c))
print('All inputs verified',flush=True); so=ort.SessionOptions();so.intra_op_num_threads=4; so.enable_cpu_mem_arena=False;session=ort.InferenceSession(str(model),sess_options=so,providers=['CPUExecutionProvider']);records=[]
for s,role,p,c in jobs:
 im=np.asarray(Image.open(p).convert('RGB'));h,w,_=im.shape;out=Image.new('RGB',(4*w,4*h));pad=16; tile=192; arr=np.pad(im,((pad,pad),(pad,pad),(0,0)),mode='reflect')
 for y in range(0,h,tile):
  for x in range(0,w,tile):
   th=min(tile,h-y);tw=min(tile,w-x);q=arr[y:y+th+2*pad,x:x+tw+2*pad]; v=session.run(None,{'input':np.ascontiguousarray(q.transpose(2,0,1)[None],dtype=np.float32)/255})[0][0,:,4*pad:4*(pad+th),4*pad:4*(pad+tw)];out.paste(Image.fromarray(np.rint(255*np.clip(v.transpose(1,2,0),0,1)).astype('uint8')),(4*x,4*y))
 if role=='poster':out=out.resize((3840,3520),Image.Resampling.LANCZOS)
 dst=D/f'{s}-{role}.webp';out.save(dst,quality=94,method=4);back=Image.open(dst);back.load();assert back.size==out.size
 records.append(dict(id=s,role=role,approved_promo_call=c,source=p.as_posix(),source_sha256=sha(p),source_size=[w,h],source_bytes=p.stat().st_size,output=dst.as_posix(),output_sha256=sha(dst),output_size=out.size,output_bytes=dst.stat().st_size,transform='Real-ESRGAN x4plus 4x'+(' + Lanczos' if role=='poster' else ''),onnx_sha256=digest,label='AI-upscaled; not native 4K'));tmp=D/'ledger.tmp';tmp.write_text(json.dumps(records,indent=2));tmp.replace(D/'derivatives.json');print(len(records),s,role,flush=True)
