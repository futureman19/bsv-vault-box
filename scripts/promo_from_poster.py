"""Promotional illustration from an actual-model poster (xAI grok-imagine image edit).

Mirrors the Hermes `image_generate` xai edit request the original 197 promos used:
POST {base}/images/edits with a JSON body {model, prompt, image:{url: data URI, type: image_url}}.
Reads XAI_API_KEY from the environment or ~/.hermes/.env. Writes the provider PNG unchanged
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
    k = os.environ.get('XAI_API_KEY', '').strip()
    if k: return k
    for p in [Path.home() / '.hermes' / '.env', Path.home() / '.hermes' / 'profiles' / 'glm' / '.env']:
        try:
            for line in p.read_text(encoding='utf-8').splitlines():
                m = re.match(r'\s*XAI_API_KEY\s*=\s*"?([^"\r\n]+)"?', line)
                if m: return m.group(1).strip()
        except FileNotFoundError:
            pass
    sys.exit('XAI_API_KEY not found')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--poster', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--model', default='grok-imagine-image')
    ap.add_argument('--prompt-file', type=Path)
    ap.add_argument('--base', default='https://api.x.ai/v1')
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
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f'HTTP {e.code}: {e.read(400).decode("utf-8", "replace")}')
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
