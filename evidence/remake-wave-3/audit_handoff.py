"""Read-only audit of previews; all generated files are beside this script."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZIP_STORED
from base64 import b64encode
from PIL import Image, ImageDraw, ImageFont, ImageChops
import json, struct
from io import BytesIO
E=Path(__file__).resolve().parent
ROOT=E.parent.parent
rows=json.loads((E/'native.json').read_bytes()); assert len(rows)==len({r['id'] for r in rows})==10
sha=lambda b:sha256(b).hexdigest()
read=lambda p:json.loads(p.read_bytes())
boards=[]; summaries=[]; sections=[]
for r in rows:
 i=r['id']; d=ROOT/'preview'/(i+'-v2'); h=d/(d.name+'.html'); g=d/(i+'.glb'); zf=d/(d.name+'-source.zip'); inv=read(d/'inventory.json'); dl=read(d/'delivery-check.json'); print(i,flush=True)
 files=[h,g,d/(i+'.blend'),zf,d/'poster.png',d/'poster.jpg',d/'provider-original.jpg',d/'promo.png',d/'promo-comparison.jpg',d/'comparison.jpg',d/'inventory.json',d/'delivery-check.json']
 required=set('mechanism.blend maps/rough.png maps/shell.png design-brief.md author.py build.py maps.py diorama.py package_source.py verify_browser.py verify_extended.py verify_parity.py verify_source.py verify_theme.py browser-check.json extended-check.json theme-check.json parity-check.json source-check.json hinge-attachment-check.json tests.mjs motion.mjs motion-output.txt viewer.js viewer.bundle.js template.html README.md THREE-LICENSE.txt desktop-closed.png desktop-open.png desktop-open-rear.png mobile-closed.png mobile-open.png mobile-fallback.png mobile-nojs.png'.split())|{p.name for p in files if p.name not in ['inventory.json','delivery-check.json','provider-original.jpg','promo.png','promo-comparison.jpg',zf.name]}
 assert required<=inv.keys(),required-inv.keys()
 with ZipFile(zf) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==dl['archive_members'] and set(z.namelist())==set(inv)|{'inventory.json'}
  for n in z.namelist():
   assert n in [p.relative_to(d).as_posix() for p in d.rglob('*') if p.is_file()] and not any(t in n.split('/') for t in ('..','.','node_modules'))
   b=z.read(n); assert b==(d/n).read_bytes() and (n=='inventory.json' or sha(b)==inv[n]),n
 assert dl['archive_sha256']==sha(zf.read_bytes()) and dl['archive_bytes']==zf.stat().st_size and dl['all_members_byte_equal'] and dl['recovered_html_offline_open_reset']
 hb=h.read_bytes();gb=g.read_bytes(); assert len(hb)==dl['html_bytes']<5000000 and len(gb)==dl['glb_bytes'] and struct.unpack('<4sII',gb[:12])==(b'glTF',2,len(gb)) and b64encode(gb) in hb and b64encode((d/'poster.jpg').read_bytes()) in hb
 for n,k in [('poster.png','sourceSha256'),('provider-original.jpg','sha256'),('promo.png','pngSha256')]: assert sha((d/n).read_bytes())==r[k]
 with Image.open(d/r['original']) as a, Image.open(d/'promo.png') as b:
  assert list(a.size)==r['dimensions']==list(b.size) and ImageChops.difference(a.convert('RGB'),b.convert('RGB')).getbbox() is None
 qa={a['case']:a for a in read(d/'browser-check.json')}; assert set(qa)=={'desktop','mobile','corrupted GLB'}
 for n in ('desktop','mobile'):
  v=qa[n]; assert all(v[k] is True for k in ('offline_file','rotation','open_close','reset_mid_motion','reduced_motion')) and not any(v[k] for k in ('overflow','errors','external_requests')); a=v['asset']; assert a['bytes']==len(gb) and a['nonfinite']==a['degenerate']==0 and a['open_projection_max_abs_ndc']<1
 assert qa['mobile']['touch_rotation'] and qa['corrupted GLB']['fallback'] and not qa['corrupted GLB']['unhandled_errors']; ext=read(d/'extended-check.json'); assert ext['status']=='PASS' and ext['noJS_poster'] and ext['poster_nonblack_alpha']; s=read(d/'source-check.json'); assert s['saved_source_reopened'] and not s['collisions'] and s['collision_samples']==81 and read(d/'parity-check.json')['source_and_export_geometry_match']
 for p in d.glob('*.png'):
  with Image.open(p) as im: im.load()
 boards.append(files[8]); labels=['Offline viewer','GLB','Editable Blender scene','Model source archive','Model poster','Viewer fallback','Native provider original','Promo PNG','Promo comparison board','Model QA board','Source inventory','Delivery QA']
 title=i.replace('-',' ').title(); summaries.append((title,len(hb),len(gb),zf.stat().st_size,len(inv)+1));parts=[f'## {title}',r['reviewNotes']]
 v=d/'visual-review.md'; caveat=v.read_text('utf8').strip() if v.exists() else (d/'README.md').read_text('utf8').strip().split('\n\n')[-1].split(' Run `')[0].split(' Preview only.')[0]; parts+=['**Model review (author notes):** '+caveat,'| Artifact | Exact worktree-relative path | Bytes | Pixels (W × H) | SHA-256 |','|---|---|---:|---|---|']
 for label,p in zip(labels,files):
  size='—'
  if p.suffix in ('.png','.jpg'):
   with Image.open(p) as im: im.load(); size='%d × %d'%im.size
  parts.append(f'| {label} | `{p.relative_to(ROOT).as_posix()}` | {p.stat().st_size:,} | {size} | `{sha(p.read_bytes())}` |')
 parts+=['',f'Archive: **{len(inv)+1} members** ({len(inv)} inventoried payloads plus the inventory). Offline evidence: `{(d/"browser-check.json").relative_to(ROOT).as_posix()}`, `{(d/"extended-check.json").relative_to(ROOT).as_posix()}`.'];sections.append('\n'.join(parts[:1])+ '\n\n'+parts[1]+'\n\n'+parts[2]+'\n\n'+'\n'.join(parts[3:]))
for page in range(2):
 im=Image.new('RGB',(1200,5*662+76),'#151923');draw=ImageDraw.Draw(im);font=ImageFont.truetype('arialbd.ttf',32);draw.text((20,17),f'BoxSV   /   Model poster vs. promotional illustration   /   {page+1} of 2',font=font,fill='white')
 for j,p in enumerate(boards[page*5:page*5+5]):
  y=76+j*662;draw.text((20,y+4),summaries[page*5+j][0],font=font,fill='#f3cf85');
  with Image.open(p) as b: assert b.size==(1200,610); im.paste(b,(0,y+48))
 out=E/f'contact-sheet-{page+1}.jpg';im.save(out,quality=94,subsampling=0);Image.open(out).verify()
report=E/'REPORT.md'; prefix=['# BoxSV remake wave 3 | Comparison handoff','**10 candidates for visual review.** All ten complete HTML viewers are below the strict 5,000,000-byte cap. Left: actual-model poster. Right: separate xAI promotional illustration, not an interactive model or a guarantee of geometry or material fidelity.',f'Worktree root: `{ROOT.as_posix()}`. Paths in the tables resolve from that root. In the review ZIP, each original board has the same path as in the table. The comparison ZIP contains the boards and this report, not the ten offline viewers or editable sources.','## Verification scope','Independent checks on delivered bytes: measured HTML/GLB and source ZIP, validated GLB header and byte-exact GLB and fallback JPEG embedded in HTML; decoded images, checked all native ledger hashes and dimensions, and compared native JPEG and promo PNG decoded RGB pixels. Read each source ZIP, checked CRC, exact roster, inventory, all member bytes against disk and required model/source/QA roles. Model source archives predate the three promo files; their absence from those archives is intentional.','Offline QA is **recorded evidence, not a fresh browser run**: desktop and touch-emulated mobile file loads, rotation, open/close, reset mid-motion, reduced motion; no network requests, runtime errors or overflow in normal cases. Recorded corrupt-GLB and JS-disabled poster fallbacks, recovered HTML open/reset, source/export parity, and no reported collisions over 81 sampled poses per box. Emulation is not a physical-device test and sampled clearance is not continuous proof.','| Box | HTML bytes | GLB bytes | Source ZIP bytes | ZIP members |\n|---|---:|---:|---:|---:|\n'+'\n'.join('| %s | %s | %s | %s | %s |'%tuple([x[0]]+[f'{n:,}' for n in x[1:]]) for x in summaries),'Contact sheets: `evidence/remake-wave-3/contact-sheet-1.jpg` and `evidence/remake-wave-3/contact-sheet-2.jpg`. Original boards: `evidence/remake-wave-3/promo-comparisons.zip`. Provider URLs and original provenance: `evidence/remake-wave-3/native.json`.'];report.write_bytes(('\n\n'.join(prefix+sections)+'\n').encode())
zipout=E/'promo-comparisons.zip'; expected={p.relative_to(ROOT).as_posix():p for p in boards}|{'REPORT.md':report}
with ZipFile(zipout,'w',ZIP_STORED) as z:
 for n,p in expected.items(): z.write(p,n)
with ZipFile(zipout) as z: assert z.testzip() is None and len(z.namelist())==len(expected)==11 and set(z.namelist())==set(expected) and all(z.read(n)==p.read_bytes() for n,p in expected.items())
print(summaries, 'review ZIP',zipout.stat().st_size,sha(zipout.read_bytes()))
