"""Single authorized Wave 5 edit; fail closed after reservation, no retry."""
import base64, hashlib, json, os, uuid, io
from datetime import datetime, timezone
from pathlib import Path
from decimal import Decimal
import requests
from PIL import Image
from dotenv import dotenv_values
E=Path(__file__).resolve().parent
P=Path.home()/'.hermes/profiles/telegram2'
assert Path(os.environ['HERMES_HOME']).resolve()==P.resolve()
D=P.parent/'manager/outbox/telegram2'
g=json.loads((D/'decision__1796257767.json').read_bytes())['credential_guard']; d=json.loads((D/'decision__1796259883.json').read_bytes())['correction']
sha=lambda b: hashlib.sha256(b).hexdigest()
import sys
def scope(event,args):
 if event=='open' and isinstance(args[0],str) and Path(args[0]).name=='.env' and Path(args[0]).resolve()!=(P/'.env').resolve(): raise PermissionError('Unscoped dotenv')
sys.addaudithook(scope)
from tools.xai_http import resolve_xai_http_credentials
c=resolve_xai_http_credentials();keys=[c['api_key']];assert c['provider']=='xai' and c['base_url']=='https://api.x.ai/v1' and sha(keys[0].encode())==g['expected_key_sha256']
h={'Authorization':'Bearer '+keys[0],'User-Agent':'hermes-agent/1.0'}
s=requests.Session(); s.mount('https://',requests.adapters.HTTPAdapter(max_retries=0)); api='https://api.x.ai/v1';r=s.get(api+'/api-key',headers=h,allow_redirects=False,timeout=20);r.raise_for_status();i=r.json();assert i['user_id']==g['expected_user_id'] and i['team_id']==g['expected_team_id'] and i['team_blocked'] is False
p=E/'spend-ledger.json'; L=json.loads(p.read_bytes()); calls=L['calls']; assert len(calls)==10 and all(x['status']=='ok' for x in calls) and sum(Decimal(x['cost_usd']) for x in calls)==Decimal(L['actual_total_usd'])==Decimal('.22')
item=next(x for x in json.loads((E/'model-ledger.json').read_bytes()) if x['id']=='eritrea'); b=(E.parent.parent/item['poster']['path']).read_bytes();assert sha(b)==item['poster']['sha256']==d['model_poster_sha256']; mime=Image.MIME[Image.open(io.BytesIO(b)).format];dest=E/'native/eritrea-call11';dest.mkdir(exist_ok=False)
prompt='Photograph precisely the closed collectible shown. The low oval on the lid is filled, pale softly shaded powder blue all across its center and edge. Keep its original lightness and low saturation: not a turquoise ring, no dark outline or hollow center. Preserve the Fiat Tagliero wing silhouette, coral masonry, every fitting, feet, latch, hinges, proportions and camera angle exactly. Improve only subtle surface realism and soft studio light. No added people, text, logos, insignia or objects.'
row=dict(slug='eritrea',attempt=2,started=datetime.now(timezone.utc).isoformat(),poster_sha256=sha(b),idempotency=str(uuid.uuid4()),status='pending',model='grok-imagine-image',prompt=prompt);calls.append(row)
def save():
 t=p.with_suffix('.tmp');t.write_text(json.dumps(L,indent=2));t.replace(p)
save();h['Idempotency-Key']=row['idempotency'];r=s.post(api+'/images/edits',headers=h,json=dict(model=row['model'],prompt=prompt,image={'url':'data:'+mime+';base64,'+base64.b64encode(b).decode(),'type':'image_url'}),allow_redirects=False,timeout=180);row['http_status']=r.status_code;save();r.raise_for_status();v=r.json();u=v['usage'];cost=Decimal(str(u['cost_in_usd'])) if 'cost_in_usd' in u else Decimal(u['cost_in_usd_ticks'])/10**10;row.update(status='billed',usage=u,cost_usd=str(cost));L['actual_total_usd']=str(Decimal('.22')+cost);save();assert 0<=cost<=2 and Decimal(L['actual_total_usd'])<=5
url=v['data'][0]['url'];img=s.get(url,timeout=45);img.raise_for_status();b=img.content;im=Image.open(io.BytesIO(b));im.load();(dest/('original.'+im.format.lower())).write_bytes(b);im.save(dest/'promo.png');row.update(status='ok',native_sha256=sha(b),png_sha256=sha((dest/'promo.png').read_bytes()),dimensions=im.size,format=im.format);save();print(row['status'],cost,im.size)
