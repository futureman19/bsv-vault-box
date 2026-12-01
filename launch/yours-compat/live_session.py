"""Live Yours Wallet compatibility session: disposable wallet, zero sats, no-send.

Drives the REAL installed Yours Wallet build (an unpacked copy of the extension code, never the
owner's Chrome profile or its extension storage) inside a throwaway Chromium profile:
  1. create a fresh wallet in the extension (random password, seed archived OUTSIDE the repo),
  2. open the local harness page on 127.0.0.1 and run the BoxSV adapter against the injected
     window.CWI: connect, identity + BRC-42 derived-key read, then Reserve/Open/Withdraw
     signature requests (hashToDirectlySign + response envelope),
  3. approve each Yours permission prompt the wallet shows (screenshots kept as evidence),
  4. collect server-side verification (adapter + independent @bsv/sdk) and write evidence.

Nothing is funded and nothing is broadcast: the adapter has no send method and never calls
createAction/signAction. Secrets never reach the repository or stdout.
"""
import argparse
import hashlib
import json
import re
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STORE_EXTENSION_ID = 'mlbnicldlpdimbjdcncnklfempedeipj'  # Chrome Web Store id of "Yours Wallet"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def port_open(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(('127.0.0.1', port)) == 0


def write_json(p: Path, data) -> None:
    p.write_text(json.dumps(data, indent=2), encoding='utf-8')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--extension', required=True, help='unpacked Yours Wallet extension directory (a copy)')
    ap.add_argument('--profile', required=True, help='disposable Chromium user-data-dir (created if missing; must be empty)')
    ap.add_argument('--secrets', required=True, help='file OUTSIDE the repo for the disposable seed/password')
    ap.add_argument('--evidence', required=True, help='evidence directory inside the repo (must not exist)')
    ap.add_argument('--port', type=int, default=8792)
    ap.add_argument('--host', default='boxsv.localhost', help='hostname for the harness origin (Yours rejects bare IP origins; *.localhost resolves to loopback in Chromium)')
    ap.add_argument('--browser-executable', help='Chromium executable (Playwright default when omitted)')
    ap.add_argument('--timeout-minutes', type=float, default=20)
    a = ap.parse_args()

    ext = Path(a.extension).resolve()
    profile = Path(a.profile).resolve()
    secrets_path = Path(a.secrets).resolve()
    evidence = Path(a.evidence).resolve()
    if not (ext / 'manifest.json').is_file():
        sys.exit('extension dir has no manifest.json')
    if evidence.exists():
        sys.exit('evidence dir exists; choose a new one')
    if secrets_path.is_relative_to(ROOT) or evidence.is_relative_to(profile):
        sys.exit('secrets file must live outside the repository')
    if profile.exists() and any(profile.iterdir()):
        sys.exit('profile dir must be empty (disposable profile only)')
    profile.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True)
    (evidence / 'screenshots').mkdir()

    manifest = json.loads((ext / 'manifest.json').read_text(encoding='utf-8'))
    extension_info = {
        'name': manifest.get('name'), 'version': manifest.get('version'), 'manifest_version': manifest.get('manifest_version'),
        'source': 'unpacked copy of the owner-installed Chrome Web Store build; code only, no extension storage copied',
        'store_extension_id': STORE_EXTENSION_ID,
        'background_sha256': sha256_file(ext / 'background.js'), 'inject_sha256': sha256_file(ext / 'inject.js'), 'content_sha256': sha256_file(ext / 'content.js'),
        'manifest_sha256': sha256_file(ext / 'manifest.json'),
    }
    write_json(evidence / 'extension.json', extension_info)

    server_log = (evidence / 'server.log').open('w', encoding='utf-8')
    server = subprocess.Popen(['node', str(HERE / 'server.js'), '--port', str(a.port), '--evidence', str(evidence), '--seed-file', str(secrets_path)], cwd=str(ROOT), stdout=server_log, stderr=subprocess.STDOUT)
    for _ in range(100):
        if port_open(a.port):
            break
        time.sleep(0.1)
    else:
        server.terminate()
        sys.exit('harness server did not start')

    summary = {'extension': extension_info, 'harness_origin': f'http://{a.host}:{a.port}', 'ok': False}
    prompts = []          # every permission prompt the wallet showed
    sw_lines = []         # service-worker console
    page_text_log = []    # non-secret UI text we observed on the extension page
    try:
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                str(profile), headless=False, executable_path=a.browser_executable, viewport={'width': 420, 'height': 760},
                args=[f'--disable-extensions-except={ext}', f'--load-extension={ext}', '--no-first-run', '--no-default-browser-check', '--disable-sync', '--window-size=460,820', f'--host-resolver-rules=MAP {a.host} 127.0.0.1'],
            )
            try:
                # Event delivery needs a Playwright call to pump; poll with wait_for_timeout, not time.sleep.
                pump = ctx.new_page()
                sw = None
                for _ in range(120):
                    if ctx.service_workers:
                        sw = ctx.service_workers[0]
                        break
                    pump.wait_for_timeout(500)
                if sw is None:
                    raise RuntimeError('extension service worker never started')
                sw_lines.append(f'[sw] {sw.url}')

                def on_console(m):
                    sw_lines.append(f'[sw:{m.type}] {m.text}')

                def watch_worker(w):
                    w.on('console', on_console)
                    w.on('close', lambda: sw_lines.append('[sw] closed'))
                watch_worker(sw)
                ctx.on('serviceworker', watch_worker)

                ext_id = re.match(r'chrome-extension://([a-z]+)/', sw.url).group(1)
                summary['unpacked_extension_id'] = ext_id
                summary['store_extension_id_note'] = f'unpacked copy id differs from the store id {STORE_EXTENSION_ID}; code hashes tie it to the installed 5.1.1 build'

                password = secrets.token_urlsafe(18) + '!a1'

                # ---- 1. disposable wallet in the extension UI ----
                page = pump
                page.goto(f'chrome-extension://{ext_id}/index.html')
                page.wait_for_load_state('networkidle')
                create = page.get_by_role('button', name='Create New Wallet')
                create.wait_for(timeout=30000)
                page_text_log.append('[start] ' + re.sub(r'\s+', ' ', page.inner_text('body'))[:400])
                create.click()
                page.get_by_placeholder('Password', exact=True).wait_for(timeout=15000)
                page.get_by_placeholder('Password', exact=True).fill(password)
                page.get_by_placeholder('Confirm password', exact=True).fill(password)
                page.get_by_role('button', name='Generate Seed').click()
                grid = page.locator('.grid.grid-cols-3 > div')
                grid.first.wait_for(timeout=30000)
                page.wait_for_timeout(500)
                words = []
                for i in range(grid.count()):
                    parts = grid.nth(i).inner_text().split()
                    words.append(parts[-1])
                mnemonic = ' '.join(words)
                if not 12 <= len(words) <= 24 or any(not re.fullmatch(r'[a-z]+', w) for w in words):
                    raise RuntimeError(f'seed extraction failed ({len(words)} words)')
                # Archive OUTSIDE the repo; never printed, never committed.
                secrets_path.parent.mkdir(parents=True, exist_ok=True)
                secrets_path.write_text(json.dumps({'note': 'DISPOSABLE, UNFUNDED compatibility wallet. Never fund. Safe to delete.', 'created': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'extension_version': extension_info['version'], 'mnemonic': mnemonic, 'password': password}, indent=2), encoding='utf-8')
                summary['seed_words'] = len(words)
                page.get_by_role('button', name='Next').click()
                enter = page.get_by_role('button', name='Enter')
                enter.wait_for(timeout=30000)
                page_text_log.append('[wallet-ready] ' + re.sub(r'\s+', ' ', page.inner_text('body'))[:200])
                enter.click()
                page.wait_for_timeout(1500)
                page_text_log.append('[wallet-home] ' + re.sub(r'\s+', ' ', page.inner_text('body'))[:300].replace(mnemonic.split()[0], '[w]'))
                # Never screenshot the extension page: the wallet home may echo recovery material promos.
                summary['onboarding'] = 'fresh wallet created in disposable profile'

                # ---- 2. harness page + prompt handling ----
                app = ctx.new_page()
                # Yours Wallet 5.1.1 rejects IP-address originators ("IP address originators are not
                # permitted") and accepts DNS hostnames incl. *.localhost, so the harness origin is a name.
                app.goto(f'http://{a.host}:{a.port}/?ext={ext_id}', wait_until='load')
                app.wait_for_function('typeof window.BoxSVWalletTransport === "object"', timeout=15000)
                pending, prompt_pages, other = [], [], []
                ctx.on('page', lambda pg: pending.append(pg))
                app.evaluate('window.runBoxsvCompat()')

                def body_text(pg, n=1400):
                    try:
                        return re.sub(r'\s+', ' ', pg.inner_text('body'))[:n]
                    except Exception as e:  # noqa: BLE001
                        return f'<no text: {e}>'

                def check_prompt(pg):
                    if pg.is_closed():
                        return None
                    rec = {'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'url': pg.url.replace(ext_id, '<ext-id>')}
                    try:
                        pw = pg.locator('input[type="password"]')
                        if pw.count() and pw.first.is_visible():
                            rec.update(screen='unlock', text=body_text(pg, 500), screenshot=f'unlock-{len(prompts) + 1}.png')
                            pg.screenshot(path=str(evidence / 'screenshots' / rec['screenshot']))
                            pw.first.fill(password)
                            pg.keyboard.press('Enter')
                            rec['action'] = 'typed disposable password + Enter (wallet unlock screen)'
                            return rec
                        usb = pg.get_by_role('button', name=re.compile(r'USB'))
                        if usb.count() and usb.first.is_visible():
                            rec.update(screen='usb-check', text=body_text(pg), action='NOT clicked — USB security prompt is out of scope; fail closed')
                            pg.screenshot(path=str(evidence / 'screenshots' / f'usb-{len(prompts) + 1}.png'))
                            return rec
                        btn = pg.get_by_role('button', name=re.compile(r'^(Allow|Approve|Accept)'))
                        if btn.count() and btn.first.is_visible():
                            boxes = pg.locator('input[type="checkbox"]')
                            for i in range(boxes.count()):
                                try:
                                    if not boxes.nth(i).is_checked():
                                        boxes.nth(i).check()
                                except Exception:  # noqa: BLE001
                                    pass
                            rec.update(screen='permission', text=body_text(pg), screenshot=f'prompt-{len(prompts) + 1}.png')
                            pg.screenshot(path=str(evidence / 'screenshots' / rec['screenshot']))
                            label = btn.first.inner_text().strip()
                            btn.first.click()
                            rec['action'] = f'clicked "{label}"'
                            return rec
                    except Exception as e:  # noqa: BLE001
                        rec['error'] = str(e)[:300]
                        return rec
                    return None

                deadline = time.time() + a.timeout_minutes * 60
                status = 'running'
                while time.time() < deadline:
                    for pg in pending:
                        (prompt_pages if 'prompt.html' in pg.url else other).append(pg)
                    pending.clear()
                    for pg in prompt_pages:
                        rec = check_prompt(pg)
                        if rec:
                            prompts.append(rec)
                            write_json(evidence / 'prompts.json', prompts)
                    status = app.evaluate('window.__boxsvCompat.status')
                    if status in ('done', 'failed'):
                        break
                    app.wait_for_timeout(400)
                summary['status'] = status
                try:
                    app.screenshot(path=str(evidence / 'screenshots' / 'harness-final.png'), full_page=True)
                except Exception:  # noqa: BLE001
                    pass
                state = app.evaluate('window.__boxsvCompat')
                write_json(evidence / 'page-state.json', state)
                write_json(evidence / 'extension-page-text.json', page_text_log)
            finally:
                ctx.close()
    except Exception as e:  # noqa: BLE001
        summary['driver_error'] = str(e)[:600]
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except Exception:  # noqa: BLE001
            server.kill()
        server_log.close()
        write_json(evidence / 'prompts.json', prompts)
        (evidence / 'sw-console.log').write_text('\n'.join(sw_lines), encoding='utf-8')

    # ---- 3. results + secret hygiene ----
    session_path = evidence / 'session.json'
    session = json.loads(session_path.read_text(encoding='utf-8')) if session_path.exists() else {}
    enroll = (session.get('enroll') or {})
    results = session.get('results') or []
    derivation = enroll.get('independentDerivation') or {}
    calls = [c for c in session.get('providerCalls', []) if c.get('kind') == 'provider']
    summary.update({
        'reported_network': (enroll.get('reported') or {}).get('network'),
        'identity_key': (enroll.get('reported') or {}).get('identityKey'),
        'derived_signing_key': (enroll.get('reported') or {}).get('signingKey'),
        'independent_seed_derivation_matches': {'identity': derivation.get('identityMatches'), 'derived': derivation.get('signingKeyMatches')} if derivation else None,
        'provider_calls': len(calls),
        'provider_call_errors': [{'method': c.get('method'), 'error': c.get('error')} for c in calls if not c.get('ok')],
        'actions_verified': [r['action'] for r in results if r.get('allVerified')],
        'actions_failed': [{'action': r['action'], 'adapterVerified': r.get('adapterVerified'), 'adapterError': r.get('adapterError'), 'sdk': r.get('sdk'), 'sdkError': r.get('sdkError')} for r in results if not r.get('allVerified')],
        'permission_prompts': len(prompts),
        'prompt_actions': [p.get('action') for p in prompts],
        'funds_sent': 0, 'broadcast': False, 'send_method_exists': False,
    })
    # Secrets must not appear anywhere in the evidence tree. Individual BIP-39 words are common
    # English ("camera", "check", "cost"…), so only the password, the full mnemonic or any
    # three consecutive seed words count as a leak; single-word hits are reported, not redacted.
    leaks = []
    single_word_hits = {}
    if secrets_path.exists():
        s = json.loads(secrets_path.read_text(encoding='utf-8'))
        words = s['mnemonic'].split()
        needles = [('password', s['password']), ('mnemonic', s['mnemonic'])] + [(f'phrase{i}', ' '.join(words[i:i + 3])) for i in range(len(words) - 2)]
        for f in evidence.rglob('*'):
            if f.is_file() and f.suffix in ('.json', '.log', '.txt', '.html'):
                t = f.read_text(encoding='utf-8', errors='ignore')
                hits = sum(1 for w in set(words) if len(w) > 4 and re.search(r'\b' + re.escape(w) + r'\b', t))
                if hits:
                    single_word_hits[f.name] = hits
                for name, needle in needles:
                    if needle and needle in t:
                        t = t.replace(needle, '[REDACTED]')
                        leaks.append(f'{f.name}:{name}')
                        f.write_text(t, encoding='utf-8')
    summary['secret_redactions'] = leaks
    summary['seed_word_coincidences_common_english'] = single_word_hits
    summary['ok'] = bool(summary.get('status') == 'done' and len(summary['actions_verified']) == 3 and not leaks and not summary.get('driver_error'))
    write_json(evidence / 'summary.json', summary)
    print(json.dumps(summary, indent=2))
    return 0 if summary['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
