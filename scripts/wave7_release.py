"""Reconcile the nine approved Wave VII pairs, using only local Git/files."""
import argparse, hashlib, io, json, re, subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = 'bf34baaf93321caf1877257d9870f6a2bd35fcc1'
E = ROOT/'evidence/remake-wave-7'
G = 'docs/assets/gallery/'
CALLS = {'atlantic-ocean':21,'niger':13,'oman':24,'senegal':15,'southern-ocean':32,'suriname':31,'tunisia':20,'tuvalu':19,'uganda':23}
sha = lambda b: hashlib.sha256(b).hexdigest()
load = lambda p: json.loads(p.read_bytes())
blob = lambda ref,p: subprocess.check_output(['git','show',ref+':'+p],cwd=ROOT)

def gate(apply=False):
    assert __debug__
    accepted = load(E/'accepted.json'); copies = load(E/'stories-copy.json')
    assert len(accepted)==9 and {r['id']:r['approved_call'] for r in accepted} == CALLS and copies.keys()==CALLS.keys()
    derivatives=load(E/'local-gallery/derivatives.json'); d={(r['id'],r['role']):r for r in derivatives}
    assert len(d)==len(derivatives)==18 and set(d)=={(s,k) for s in CALLS for k in ['promo','poster']}
    man=json.loads(blob(BASE,G+'manifest.json')); entries={e['id']:e for e in man['entries']}; stories=json.loads(blob(BASE,G+'stories.json')); assert len(entries)==len(man['entries'])==201 and entries.keys()==stories.keys()
    deliver={}
    for r in accepted:
        s=r['id'];v=r['version'];ref=r['commit']; source='preview/'+v+'/poster.png'; e=entries[s]; pp=d[s,'promo']; raw=(ROOT/pp['source']).read_bytes(); im=Image.open(io.BytesIO(raw)).convert('RGB'); w,h=im.size
        assert [w,h]==r['native_dimensions'] and ref==('674ba83a5e21f8002df6d1eade78273d572dc597' if s=='uganda' else '209fe9d8b9746fcae0c8a0ebbab5842d39714408')
        for k,src_hash,sz in [('promo',r['promo_png_sha256'],(w*4,h*4)),('poster',r['source_poster_sha256'],(3840,3520))]:
            rec=d[s,k]; data=(ROOT/rec['output']).read_bytes(); assert rec['approved_promo_call']==CALLS[s] and sha(data)==rec['output_sha256'] and len(data)==rec['output_bytes'] and sha((ROOT/rec['source']).read_bytes())==rec['source_sha256']==src_hash and Image.open(io.BytesIO(data)).size==tuple(rec['output_size'])==sz and rec['onnx_sha256']=='ec90f9f71386729be0d7ffb324ac4c61a55f3539c8e7ff42ab57984952005ce9'
        native=(E/'sources'/v/'native.jpeg').read_bytes(); assert sha(native)==r['native_sha256'] and Image.open(io.BytesIO(native)).convert('RGB').tobytes()==im.tobytes()
        assert sha(blob(ref,source))==r['source_poster_sha256']
        e['provenance']=dict(kind='AI-generated promotional illustration; not an actual-model screenshot',provider='xai',model='grok-imagine-image',source=source,sourceSha256=r['source_poster_sha256'],sha256=r['native_sha256'],nativeDimensions=[w,h],reviewStatus='accepted',reviewNotes=f'Owner selected Wave 7 call {CALLS[s]}.',exactModelEquivalenceClaimed=False,transform='Proportional WebP; no crop or padding')
        for key in ('thumbnail','image','image4k'):
            path=e[key]['src']; data=(ROOT/pp['output']).read_bytes()
            if key!='image4k':
                sub=im.copy(); limit=600 if key=='thumbnail' else 1400; sub.thumbnail((limit,limit),Image.Resampling.LANCZOS); buf=io.BytesIO();sub.save(buf,'WEBP',quality=80 if key=='thumbnail' else 85,method=6);data=buf.getvalue()
            img=Image.open(io.BytesIO(data));img.verify();meta=dict(src=path,width=img.width,height=img.height,bytes=len(data),sha256=sha(data))
            if key=='image4k':meta['upscale']=dict(tool='Real-ESRGAN',model='realesrgan-x4plus',modelSha256Prefix='ec90f9f7',kind=pp['label'],sourceKind='provider-native-png',sourceSha256=sha(raw),sourceWidth=w,sourceHeight=h)
            e[key]=meta;deliver['docs/'+path]=data
        brief=source.replace('poster.png','design-brief.md');text=blob(ref,brief);title,narrative=copies[s];stories[s]=dict(design_version=v,title=title,narrative=narrative,sources=[dict(label='Original design brief',url=f'https://github.com/futureman19/bsv-vault-box/blob/{ref}/{brief}')],model_sha256=r['embedded_glb_sha256'],provenance=dict(commit=ref,model_path=f'preview/{v}/{s}.glb',brief_path=brief,brief_sha256=sha(text)))
    for path,obj in [('manifest.json',man),('stories.json',stories)]:deliver[G+path]=(json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()
    for path,data in deliver.items():
        if apply:(ROOT/path).write_bytes(data)
        assert (ROOT/path).read_bytes()==data,path
    before=json.loads(blob(BASE,G+'models/index.json'));after=load(ROOT/G/'models/index.json');assert before.keys()==after.keys()==entries.keys() and {s for s in before if before[s]!=after[s]}==set(CALLS)
    for s in CALLS:assert after[s]['sha256']==stories[s]['model_sha256'] and after[s]['design_version']==stories[s]['design_version']
    allowed=set(deliver)|{G+'models/index.json'}|{G+'models/'+s+ext for s in CALLS for ext in ['.jpg','.glb']};changed=set(subprocess.check_output(['git','diff','--name-only',BASE,'--','docs'],cwd=ROOT,text=True).splitlines());assert changed==allowed,(changed^allowed)
    print('PASS: 201 unique designs, nine approved pairs, 18 derivatives, exactly 48 public paths; other 192 unchanged including Solomon Islands.')
    return json.loads(blob(BASE,G+'manifest.json'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');gate(p.parse_args().apply)
