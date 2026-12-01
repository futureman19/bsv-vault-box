# Live Yours Wallet compatibility session (no-send)

Runs the BoxSV no-send wallet transport (`launch/wallet-transport/adapter.js`) against the **real
installed Yours Wallet extension**, not a fixture: a disposable, unfunded wallet is created in a
throwaway Chromium profile, the harness page on a local hostname connects through the injected
`window.CWI`, and Reserve / Open / Withdraw signature requests are signed by the extension and
verified twice. Zero sats, no broadcast, `adapter.send()` still throws.

Results and findings: `evidence/yours-compat/REPORT.md`.

## What is exercised

| Step | Real extension call | Evidence |
|---|---|---|
| Provider surface | `typeof window.CWI.*` (inject.js from Yours 5.1.1) | `page-state.json` |
| Connect | `waitForAuthentication`, `isAuthenticated`, `getNetwork`, `getVersion` | provider log + prompt screenshots |
| Enrollment | `getPublicKey({identityKey:true})`, `getPublicKey({protocolID:[1,'boxsv custody'], keyID:'<network>:owner:v1', counterparty:'self', forSelf:true})` | keys compared with an independent derivation from the archived seed |
| Signatures | `createSignature({…, hashToDirectlySign:[32 bytes]})` for Open/Withdraw and `createSignature({…, data:[envelope]})` for all three | DER verified by adapter (bsv ECDSA) **and** independently by `@bsv/sdk` ECDSA |
| No-send | `adapter.send()` → `SEND_DISABLED` after every request | `page-state.json` |

Not exercised (by design): `createAction`, `signAction`, funding, broadcast, the Yours transaction builder. The session proves the signing boundary the paid-delivery integration depends on, not chain inclusion or a funded sale.

## Run it

Requirements: Node 24, Python with Playwright, a copy of the installed extension directory
(code only — never copy a browser profile's extension storage), and a Chromium that Playwright drives.

```sh
# from the feature checkout root
npm ci --prefix vault --ignore-scripts --no-audit --no-fund
npm ci --prefix launch/wallet-transport --ignore-scripts --no-audit --no-fund
npm run build:browser --prefix launch/wallet-transport
node --test launch/yours-compat/test.js          # offline tests (no browser)

# copy the installed Yours Wallet extension code (store id mlbnicldlpdimbjdcncnklfempedeipj)
cp -r "$LOCALAPPDATA/Google/Chrome/User Data/Default/Extensions/mlbnicldlpdimbjdcncnklfempedeipj/<version>_0" /tmp/yours-wallet

python launch/yours-compat/live_session.py \
  --extension /tmp/yours-wallet \
  --profile   /tmp/yours-live-profile            # must be empty; throwaway
  --secrets    /tmp/yours-live-secrets.json      # OUTSIDE the repo: disposable seed + password
  --evidence   evidence/yours-compat/run-03      # must not exist
  [--browser-executable "C:/Users/<you>/AppData/Local/ms-playwright/chromium-<rev>/chrome-win64/chrome.exe"]
```

The browser opens visibly (extensions need a headed Chromium). The driver creates the wallet, clicks
"Allow" on every Yours permission prompt, writes `session.json`, `prompts.json`, `page-state.json`,
`extension.json`, `sw-console.log` and prompt screenshots into the evidence directory, then scans
the evidence tree for the seed/password and redacts any hit (a hit fails the run). The seed/password
file stays outside the repository; the wallet is unfunded and can be deleted.

## Facts the live session established about Yours Wallet 5.1.1

- Originator must be a DNS hostname: the wallet answers `IP address originators are not permitted.` for `http://127.0.0.1…`. Use a name such as `boxsv.localhost` (Chromium maps `*.localhost` to loopback; the driver also passes `--host-resolver-rules`). Production `https://boxsv.com` is unaffected; the local continuous demo on `127.0.0.1` is.
- New accounts are mainnet; `getVersion` returns `yours-wallet-5.1.1`.
- Every `getPublicKey` (identity or derived) and every `createSignature` opens a "Protocol Permission" dialog (protocol `identity key retrieval` or `boxsv custody`, "Level 1 · this app only"). Read-only calls (`isAuthenticated`, `getNetwork`) do not. The adapter's defensive re-checks therefore cost 5 prompts for Reserve and 8 for Open/Withdraw.
- `hashToDirectlySign` is supported: the returned DER signatures verify over exactly the adapter's ALL|FORKID digest for `[1,'boxsv custody']` / `<network>:owner:v1` / `self`.
- Reported identity key equals `Mnemonic.toSeed → HD.fromSeed → m/0'/236'/0'/0/0`; the reported derived key equals the BRC-42 child of that identity key (checked independently with `@bsv/sdk` from the archived seed).

## Files

- `server.js` — 127.0.0.1-only harness server: builds synthetic prepared requests bound to the reported keys, verifies responses with the adapter and with `@bsv/sdk`, writes `session.json`. No outbound HTTP.
- `index.html` — harness page; wraps `window.CWI` with a logging proxy so the extension's own error text is kept (the adapter collapses it to `PROVIDER_ERROR`).
- `live_session.py` — Playwright driver: disposable wallet onboarding, prompt approval, evidence + secret scan.
- `test.js` — offline tests: known-answer derivation, request round trips, tamper rejection, digest equality with the adapter.
