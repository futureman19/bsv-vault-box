"""Promotional illustration from an actual-model poster (xAI grok-imagine image edit).

Mirrors the Hermes `image_generate` xai edit request the original 197 promos used:
POST {base}/images/edits with a JSON body {model, prompt, image:{url: data URI, type: image_url}}.
Uses the authorized telegram2 resolver and wave-4 spend ledger. Writes provider bytes unchanged
(no crop, no padding) plus a <out>.json sidecar recording prompt, model, hashes and dimensions.

python scripts/promo_from_poster.py --poster preview/<slug>-v2/poster.png --out preview/<slug>-v2/promo.png
"""
import argparse, base64, hashlib, io, json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path
from PIL import Image

DEFAULT_PROMPT = (
    "Ultra-realistic premium product photograph of this exact collectible keepsake box. Keep the box's "
    "silhouette, proportions, colours, every element of the lid scene, the body pattern and the gold hardware "
    "exactly as in the source image - same objects, same places, nothing added or removed. Studio hero shot: "
    "dark charcoal backdrop with a soft light pool, gentle floor reflection, glossy lacquer and polished brass, "
    "crisp micro-detail, cinematic soft key light. No text, no letters, no logos, no watermark, no caption."
)

def sha(b): return hashlib.sha256(b).hexdigest()

# xAI's API edge and image CDN both return 403 to the default urllib User-Agent.
UA = 'hermes-agent/1.0 (+https://hermes-agent.nousresearch.com)'

def api_key():
    from tools.xai_http import resolve_xai_http_credentials
    if Path(os.environ.get('HERMES_HOME', '')).resolve() != (Path.home() / '.hermes/profiles/telegram2').resolve():
        sys.exit('Wrong Hermes profile; no edit submitted')
    c = resolve_xai_http_credentials(prefer_api_key=True)
    if c.get('provider') != 'xai' or c.get('base_url') != 'https://api.x.ai/v1' or not c.get('api_key'):
        sys.exit('Wrong xAI route; no edit submitted')
    import requests
    response = requests.get('https://api.x.ai/v1/api-key', headers={'Authorization': 'Bearer ' + c['api_key'], 'User-Agent': UA}, allow_redirects=False, timeout=15)
    decision = Path.home() / '.hermes/profiles/manager/outbox/telegram2/decision__1796239139.json'
    if not decision.exists(): decision = decision.parent / 'done' / decision.name
    policy = json.loads(decision.read_text(encoding='utf-8-sig'))['decision']
    uid, team = re.search(r'user_id ([0-9a-f-]{36}).*?team_id ([0-9a-f-]{36})', policy).groups()
    fingerprint = re.search(r'fingerprint=([a-f0-9]{64})\.', policy)[1]
    ident = response.json() if response.status_code == 200 else {}
    if (sha(c['api_key'].encode()) != fingerprint or ident.get('user_id') != uid or ident.get('team_id') != team or ident.get('name',ident.get('key_name')) != 'Hermes' or ident.get('team_blocked') is not False):
        sys.exit('Authorized xAI identity not verified; no edit submitted')
    return c['api_key']

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--poster', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--model', default='grok-imagine-image')
    ap.add_argument('--prompt-file', type=Path)
    ap.add_argument('--base', choices=['https://api.x.ai/v1'], default='https://api.x.ai/v1')
    a = ap.parse_args()
    prompt = a.prompt_file.read_text(encoding='utf-8').strip() if a.prompt_file else DEFAULT_PROMPT
    raw = a.poster.read_bytes()
    data_uri = 'data:image/png;base64,' + base64.b64encode(raw).decode()
    body = json.dumps({'model': a.model, 'prompt': prompt,
                       'image': {'url': data_uri, 'type': 'image_url'}}).encode()
    req = urllib.request.Request(a.base.rstrip('/') + '/images/edits', data=body, method='POST',
                                 headers={'Authorization': 'Bearer ' + api_key(), 'Content-Type': 'application/json',
                                          # xAI's edge returns 403 to the default urllib User-Agent on /images/edits.
                                          'User-Agent': 'hermes-agent/1.0 (+https://hermes-agent.nousresearch.com)'})
    from decimal import Decimal
    from datetime import datetime, timezone
    root = Path(__file__).resolve().parents[1]
    folder = root / 'evidence/remake-wave-4'
    ledger_path = folder / 'spend-ledger.json'
    roster = json.loads((folder / 'model-ledger.json').read_text())
    ledger = json.loads(ledger_path.read_text())
    calls = ledger['image_edit_calls']
    if ledger['task'] != 't_e407552c' or len(calls) >= 10 or any(c['status'] != 'ok' for c in calls): sys.exit('Spend ledger hold')
    target = roster[len(calls)]
    if (a.model != 'grok-imagine-image' or (root / target['poster']['path']).resolve() != a.poster.resolve() or sha(raw) != target['poster']['sha256'] or a.out.exists()): sys.exit('Wrong model, poster or output')
    costs = [Decimal(c['cost_usd']) for c in calls]
    if sum(costs) != Decimal(ledger['actual_total_usd']) or sum(costs) + max(costs, default=Decimal('2')) > 25: sys.exit('Spend limit')
    def persist():
        tmp = ledger_path.with_suffix('.tmp'); tmp.write_text(json.dumps(ledger, indent=2)); tmp.replace(ledger_path)
    row = {'slug':target['id'], 'timestamp':datetime.now(timezone.utc).isoformat(), 'status':'pending', 'usage':None}
    calls.append(row); persist()
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read())
    except urllib.error.HTTPError as e:
        row['status'] = f'HTTP {e.code}'; persist()
        sys.exit(f'HTTP {e.code}: {e.read(400).decode("utf-8", "replace")}')
    row['usage'] = resp.get('usage'); row['status'] = 'cost_unverified'; persist()
    usage = row['usage'] or {}
    if 'cost_in_usd' in usage: cost = Decimal(str(usage['cost_in_usd']))
    elif type(usage.get('cost_in_usd_ticks')) is int: cost = Decimal(usage['cost_in_usd_ticks']) / Decimal(10**10)
    else: sys.exit('Missing actual cost; no further calls')
    if not cost.is_finite() or cost < 0: sys.exit('Unreadable actual cost')
    row['cost_usd'] = str(cost); ledger['actual_total_usd'] = str(sum(costs) + cost)
    row['status'] = 'ok' if cost < 2 and sum(costs) + cost <= 25 else 'cap_failure'; persist()
    if row['status'] != 'ok': sys.exit('Spend limit reached')
    d = (resp.get('data') or [{}])[0]
    if d.get('b64_json'):
        img = base64.b64decode(d['b64_json'])
    elif d.get('url'):
        # The CDN also rejects the default urllib User-Agent; reuse the same UA for the download.
        with urllib.request.urlopen(urllib.request.Request(d['url'], headers={'User-Agent': UA}), timeout=120) as r:
            img = r.read()
    else:
        sys.exit('no image in response: ' + json.dumps(resp)[:300])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_bytes(img)
    with Image.open(io.BytesIO(img)) as im:
        w, h = im.size
        fmt = (im.format or 'PNG').upper()
    side = {'poster': str(a.poster), 'posterSha256': sha(raw), 'out': str(a.out), 'outSha256': sha(img),
            'dimensions': [w, h], 'format': fmt, 'model': a.model, 'provider': 'xai', 'prompt': prompt,
            'providerUrl': d.get('url'), 'usage': resp.get('usage'), 'seconds': round(time.time() - t0, 1)}
    a.out.with_suffix('.json').write_text(json.dumps(side, indent=1), encoding='utf-8')
    print(json.dumps({k: side[k] for k in ('out', 'dimensions', 'outSha256', 'seconds')} | {'usage': resp.get('usage')}))

if __name__ == '__main__':
    main()
