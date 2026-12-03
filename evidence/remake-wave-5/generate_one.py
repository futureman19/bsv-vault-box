"""Run one image_generate xAI edit, disabling optional paid storage for this process only."""
import sys, os, json, hashlib, io, uuid
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timezone
from unittest.mock import patch
import requests
from PIL import Image
F=Path(__file__).resolve().parent
ROOT=F.parent.parent
P=Path.home()/'.hermes/profiles/telegram2'
assert Path(os.environ['HERMES_HOME']).resolve()==P.resolve()
def scope(e,a):
    if e=='open' and isinstance(a[0],str) and Path(a[0]).name=='.env' and Path(a[0]).resolve()!=(P/'.env').resolve(): raise PermissionError('Unscoped dotenv')
sys.addaudithook(scope)
from plugins.image_gen import xai
from hermes_cli.config import load_config
from tools.xai_http import resolve_xai_http_credentials
G=json.loads((P.parent/'manager/outbox/telegram2/decision__1796257767.json').read_text())['credential_guard']
sha=lambda b:hashlib.sha256(b).hexdigest()
c=resolve_xai_http_credentials(); k=c['api_key']; assert c['provider']=='xai' and c['base_url']=='https://api.x.ai/v1' and sha(k.encode())==G['expected_key_sha256']
r=requests.get(c['base_url']+'/api-key',headers={'Authorization':'Bearer '+k,'User-Agent':'hermes-agent/1.0'},allow_redirects=False,timeout=20);r.raise_for_status(); ident=r.json();assert ident['user_id']==G['expected_user_id'] and ident['team_id']==G['expected_team_id'] and ident['team_blocked'] is False
model='grok-imagine-image';assert xai._resolve_edit_model()==model
ledger=F/'spend-ledger.json'; L=json.loads(ledger.read_text()) if ledger.exists() else {'task':'t_0d303cc0','actual_total_usd':'0','calls':[]};calls=L['calls']; assert all(i['status']=='ok' for i in calls) and len(calls)<10
roster=json.loads((F/'model-ledger.json').read_text()); item=roster[len(calls)]; slug=item['id'];poster=ROOT/item['poster']['path'];assert sha(poster.read_bytes())==item['poster']['sha256'] and slug==sys.argv[1]
costs=[Decimal(i['cost_usd']) for i in calls];assert sum(costs)==Decimal(L['actual_total_usd']) and sum(costs)+Decimal(2)<=5
row={'slug':slug,'started':datetime.now(timezone.utc).isoformat(),'poster_sha256':item['poster']['sha256'],'idempotency':str(uuid.uuid5(uuid.NAMESPACE_URL,'boxsv/t_0d303cc0/'+item['poster']['sha256'])),'status':'pending'}; calls.append(row)
def save():
    tmp=ledger.with_suffix('.tmp');tmp.write_text(json.dumps(L,indent=2));tmp.replace(ledger)
prompt='Photograph this exact closed collectible box for a premium catalog. Preserve camera angle, every lid feature and its position, body pattern and color, latch, fittings, material and feet. Improve only surface realism, reflection and soft studio light. Charcoal studio backdrop. No added objects, text, logos, insignia, people or inscriptions.'
orig=xai.post_json
sent=False
def post(url,**kw):
    global sent
    assert not sent and url=='https://api.x.ai/v1/images/edits' and kw['headers']['Authorization']=='Bearer '+k and kw['payload']['model']==model and set(kw['payload'])=={'image','model','prompt'};sent=True;kw['headers']['Idempotency-Key']=row['idempotency'];save();return orig(url,**kw)
cfg=load_config();cfg.setdefault('image_gen',{}).setdefault('xai',{})['storage']={'enabled':False}
with patch('hermes_cli.config.load_config',return_value=cfg),patch.object(xai,'post_json',post):
    out=xai.XAIImageGenProvider().generate(prompt,image_url=str(poster),model=model)
if isinstance(out,str):out=json.loads(out)
if not out.get('success'):
    row.update(status='failed',error=str(out.get('error','unknown'))[:500]);save();sys.exit(row['error'])
u=out.get('usage') or {};row.update(status='cost_unverified',usage=u);save();cost=Decimal(str(u['cost_in_usd'])) if 'cost_in_usd' in u else Decimal(u['cost_in_usd_ticks'])/10**10;assert cost.is_finite() and cost>=0;row['cost_usd']=str(cost);L['actual_total_usd']=str(sum(costs)+cost);save();assert cost<=2 and sum(costs)+cost<=5
b=Path(out['image']).read_bytes(); im=Image.open(io.BytesIO(b));im.load(); dest=F/'native'/slug;dest.mkdir(exist_ok=False,parents=True);(dest/('original.'+im.format.lower())).write_bytes(b);im.save(dest/'promo.png');row.update(status='ok',native_sha256=sha(b),png_sha256=sha((dest/'promo.png').read_bytes()),dimensions=im.size,format=im.format,model=model,prompt=prompt);save();print(slug,row['cost_usd'],row['dimensions'])
