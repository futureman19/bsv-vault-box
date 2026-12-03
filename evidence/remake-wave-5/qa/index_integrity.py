"""Verify the release from staged Git bytes, not the Windows checkout."""
import subprocess as sp,json,hashlib
from pathlib import Path
from PIL import Image
from io import BytesIO
root=Path(__file__).resolve().parents[3];base='475433996a7aa89b5c73f1275b43c731824494a1'
def git(*a):return sp.check_output(['git','-C',str(root),*a])
def obj(p):return git('show',':'+p)
f='evidence/remake-wave-5/';d='docs/assets/gallery/'
ledger=json.loads(obj(f+'spend-ledger.json')); models=json.loads(obj(f+'model-ledger.json'));claims=json.loads(obj(f+'visual-acceptance.json'));promos=json.loads(obj(f+'promotion/derivatives.json'));assert len(ledger['calls'])==11 and len(models)==len(promos)==len(claims)==10
sha=lambda b:hashlib.sha256(b).hexdigest();seen=set()
for i,r in enumerate(ledger['calls']):
 s=r['slug']; folder=f+'native/'+('eritrea-call11' if i==10 else s)+'/'; assert sha(obj(folder+'original.jpeg'))==r['native_sha256'] and sha(obj(folder+'promo.png'))==r['png_sha256'];assert i!=10 or s=='eritrea'
 if s!='eritrea' or i==10: assert claims[s]['accepted'] and claims[s]['png_sha256']==r['png_sha256'];seen.add(s)
assert seen==set(promos)=={m['id'] for m in models}
idx=json.loads(obj(d+'models/index.json')); stories=json.loads(obj(d+'stories.json')); manifest=json.loads(obj(d+'manifest.json'));assert len(idx)==len(stories)==len(manifest['entries'])==201
expected={d+'models/index.json',d+'stories.json',d+'manifest.json','docs/gallery-model.js'}
for m in models:
 s=m['id'];a=idx[s];assert sha(obj('docs/'+a['src']))==m['glb']['sha256']==a['sha256']==stories[s]['model_sha256'];assert sha(obj('docs/'+a['poster']))==a['poster_sha256'];assert a['design_version']==stories[s]['design_version']==s+'-v2';expected.update('docs/'+a[k] for k in ('src','poster'))
 for meta in promos[s].values():
  p='docs/'+meta['src'];b=obj(p);assert sha(b)==meta['sha256'] and len(b)==meta['bytes']; im=Image.open(BytesIO(b)); im.load();assert list(im.size)==[meta['width'],meta['height']];expected.add(p)
assert set(git('diff','--cached','--name-only',base,'--','docs').decode().splitlines())==expected
print(f'PASS Git index: 11 native pairs, 10 selected, 30 derivatives, 201 bindings counted; exactly {len(expected)} expected public paths differ.')
