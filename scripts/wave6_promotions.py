"""Import or verify the ten owner-selected Wave 6 illustrations; no network or inference."""
import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = '9aa2b9a80e752d1d2bbdadb0a848b06e5dd29806'
STAGE = 'f49eabb17b948601628a2b318a4489734be6ab2e'
MANIFEST = 'docs/assets/gallery/manifest.json'
E = 'evidence/remake-wave-6/'
CALLS = dict(italy=25, latvia=2, libya=3, lithuania=26, luxembourg=5, mali=6, mauritania=27, mauritius=28, nauru=9, nicaragua=29)


def blob(ref, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', f'{ref}:{path}'])


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def gate(apply=False):
    if not __debug__:
        raise RuntimeError('Verification requires assertions')
    site = json.loads(blob(BASE, MANIFEST))
    approved = json.loads(blob(STAGE, E+'owner-promo-decisions.json'))['approved']
    assert {s:r['call'] for s,r in approved.items()} == CALLS
    rows = json.loads(blob(STAGE, E+'local-gallery/derivatives.json'))
    deriv = {(r['id'], r['role']):r for r in rows}
    assert len(rows) == 20 and set(deriv) == {(s,k) for s in CALLS for k in ('promo','poster')}
    files = {}
    for e in site['entries']:
        s = e['id']
        if s not in CALLS:
            continue
        p, model = deriv[s,'promo'], deriv[s,'poster']
        raw = blob(STAGE, p['source']); high = blob(STAGE, p['output'])
        assert sha(raw) == p['source_sha256'] == approved[s]['png_sha256']
        assert sha(high) == p['output_sha256'] and p['approved_promo_call'] == CALLS[s]
        native = blob(STAGE, str(Path(p['source']).with_name('native.jpeg').as_posix()))
        assert sha(native) == approved[s]['native_sha256']
        source = Image.open(io.BytesIO(raw)).convert('RGB'); assert source.size == (1056,976)
        e['provenance'] = dict(kind='AI-generated promotional illustration; not an actual-model screenshot',provider='xai',model='grok-imagine-image',source=model['source'],sourceSha256=model['source_sha256'],sha256=sha(native),nativeDimensions=list(source.size),reviewStatus='accepted',reviewNotes=f'Owner selected Wave 6 call {CALLS[s]}.',exactModelEquivalenceClaimed=False,transform='Proportional WebP; no crop or padding')
        for key in ('thumbnail','image','image4k'):
            src=e[key]['src']; data=high
            if key!='image4k':
                im=source.copy(); im.thumbnail((600,600) if key=='thumbnail' else (1400,1400),Image.Resampling.LANCZOS)
                out=io.BytesIO(); im.save(out,'WEBP',quality=80 if key=='thumbnail' else 85,method=6); data=out.getvalue()
            im=Image.open(io.BytesIO(data)); assert im.format=='WEBP'; im.verify()
            meta=dict(src=src,width=im.width,height=im.height,bytes=len(data),sha256=sha(data))
            if key=='image4k':
                assert im.size==(4224,3904)
                meta['upscale']=dict(tool='Real-ESRGAN',model='realesrgan-x4plus',modelSha256Prefix='ec90f9f7',kind=p['label'],sourceKind='provider-native-png',sourceSha256=sha(raw),sourceWidth=source.width,sourceHeight=source.height)
            e[key]=meta; files['docs/'+src]=data
    assert len(files)==30
    current=json.loads((ROOT/MANIFEST).read_bytes())
    if apply:
        assert current in (site,json.loads(blob(BASE,MANIFEST))), 'unexpected current manifest'
        for path,data in files.items(): (ROOT/path).write_bytes(data)
        (ROOT/MANIFEST).write_bytes((json.dumps(site,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    assert json.loads((ROOT/MANIFEST).read_bytes())==site
    for path,data in files.items(): assert (ROOT/path).read_bytes()==data,path
    print('Verified ten owner selections, thirty release assets and 191 unchanged marketing records.')
    return json.loads(blob(BASE,MANIFEST))


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--apply',action='store_true'); gate(parser.parse_args().apply)
