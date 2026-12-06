"""Check frozen public catalogs and Git blob identities, including raw untouched records."""
import hashlib, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'scripts'))
from wave7_release import BASE,CALLS,G,gate
ref=sys.argv[1] if len(sys.argv)>1 else 'HEAD'
git=lambda *a:subprocess.check_output(['git',*a],cwd=ROOT)
sha=lambda x:hashlib.sha256(x).hexdigest()

def fields(raw,manifest):
    text=raw.decode('utf-8');dec=json.JSONDecoder();pos=text.index('[', text.index('"entries"'))+1 if manifest else text.index('{')+1;out={}
    while True:
        while text[pos].isspace():pos+=1
        if text[pos] in ']}':break
        start=pos; val,pos=dec.raw_decode(text,pos)
        if manifest:key=val['id']
        else:
            key=val;pos=text.index(':',pos)+1
            while text[pos].isspace():pos+=1
            val,pos=dec.raw_decode(text,pos)
        assert key not in out;out[key]=text[start:pos].encode()
        while text[pos].isspace():pos+=1
        if text[pos]==',':pos+=1
    return out

def tree(rev):
    rows=git('ls-tree','-rz',rev,'--','docs').split(b'\0');return {p.decode():meta.split()[2] for meta,p in (r.split(b'\t',1) for r in rows if r)}

a,b=tree(BASE),tree(ref);assert a.keys()==b.keys();changed={p for p in a if a[p]!=b[p]};allowed={G+f for f in ['manifest.json','models/index.json','stories.json']}|{G+p for s in CALLS for p in [s+'.webp',s+'-thumb.webp',s+'-4k.webp','models/'+s+'.glb','models/'+s+'.jpg']};assert changed==allowed,changed^allowed
for f in ['manifest.json','models/index.json','stories.json']:
    old,new=[fields(git('show',rev+':'+G+f),f=='manifest.json') for rev in [BASE,ref]];assert old.keys()==new.keys() and len(old)==201;assert {s for s in old if old[s]!=new[s]}==set(CALLS);assert old['solomon-islands']==new['solomon-islands']
assert all(git('show',ref+':'+p)==(ROOT/p).read_bytes() for p in changed),'Checkout differs from Git blob bytes';print(json.dumps(dict(base=BASE,ref=git('rev-parse',ref).decode().strip(),public_files_changed=len(changed),unique_designs=201,untouched_designs=192,solomon_islands='all public blobs and three raw catalog records unchanged',sha256={p:sha(git('show',ref+':'+p)) for p in sorted(changed)}),indent=2))
