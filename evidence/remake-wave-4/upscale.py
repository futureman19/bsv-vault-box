"""Batch 4x upscale (Real-ESRGAN x4plus ONNX, CPU) of the 201 gallery natives into scratch.
Sources: provider PNG natives where available (sources.json), else the shipped webp (cropped native).
Outputs: out/<slug>.png (4x) and out/meta.json entries {source, sourceSha256, sourceW, sourceH, outW, outH}."""
import sys, os, json, hashlib, numpy as np, onnxruntime as ort
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
S='C:/Users/futur/.hermes/profiles/glm/cache/scratch/yours-live/upscale'
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=str(ROOT/'.wave4up'); os.makedirs(OUT,exist_ok=True)
MODEL=S+'/realesrgan_x4plus.onnx'
SRC={r['id']:str(ROOT/r['preview']/'promo.png') for r in json.loads((ROOT/'evidence/remake-wave-4/model-ledger.json').read_bytes())}
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def work(slug):
    dst=f'{OUT}/{slug}.png'; meta=f'{OUT}/{slug}.json'
    if os.path.exists(dst) and os.path.exists(meta): return slug,'cached'
    sp=SRC[slug]
    so=ort.SessionOptions(); so.intra_op_num_threads=4
    sess=ort.InferenceSession(MODEL, sess_options=so, providers=['CPUExecutionProvider'])
    im=Image.open(sp).convert('RGB'); W,H=im.size; tw,th=536,488
    out=Image.new('RGB',(W*4,H*4))
    for y in range(0,H,th):
        for x in range(0,W,tw):
            tile=im.crop((x,y,min(x+tw,W),min(y+th,H)))
            if tile.size!=(tw,th): pad=Image.new('RGB',(tw,th)); pad.paste(tile,(0,0)); tile=pad
            a=np.transpose(np.asarray(tile).astype(np.float32)/255.0,(2,0,1))[None]
            r=sess.run(None,{'input':a})[0]
            t=Image.fromarray((np.clip(np.transpose(r[0],(1,2,0)),0,1)*255).astype(np.uint8))
            out.paste(t.crop((0,0,min(tw,W-x)*4,min(th,H-y)*4)),(x*4,y*4))
    out.save(dst, compress_level=3)
    json.dump({'source':sp,'sourceKind':('shipped-webp' if sp.lower().endswith('.webp') else 'provider-native-png'),'sourceSha256':sha(sp),'sourceW':W,'sourceH':H,'outW':W*4,'outH':H*4,'pngSha256':sha(dst)}, open(meta,'w'))
    return slug,'ok'
if __name__=='__main__':
    slugs=list(SRC);done=0
    with ProcessPoolExecutor(max_workers=3) as ex:
        for slug,st in ex.map(work, slugs):
            done+=1; print(done, slug, st, flush=True)
    print('ALL DONE', done)
