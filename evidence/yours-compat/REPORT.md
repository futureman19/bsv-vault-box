# Live Yours Wallet compatibility session — PASS (no-send, disposable wallet, Yours 5.1.1)

## Verdict

The last engineering gate for the paid-delivery integration — real installed Yours Wallet
connection + signature compatibility — is **cleared for the signing boundary the integration
uses**. Against the owner's installed Yours Wallet **5.1.1** build (unpacked copy of the Chrome
Web Store extension `mlbnicldlpdimbjdcncnklfempedeipj`, code only), with a fresh disposable and
unfunded wallet, the BoxSV no-send adapter completed **Reserve, Open and Withdraw** requests and
every returned signature verified twice: by the adapter (`@scrypt-inc/bsv` ECDSA, low-S DER, exact
request/envelope binding) and independently by `@bsv/sdk@4.1.1` ECDSA over the same digest with the
reported derived public key. The reported identity and BRC-42 keys were also re-derived
independently from the archived disposable seed and match.

Zero sats were sent, nothing was broadcast, `adapter.send()` threw `SEND_DISABLED` after every
request. Two independent disposable wallets (run-01, run-02) produced identical results. This
closes the "only a simulated wallet" gap for connection, key enrollment and signatures; it does
**not** prove a funded sale (see Boundaries).

Branch `feature/yours-live-compat` (based on `feature/paid-finality-review-fix` @
`351e02aa8e94c1323cd7a0d4a7a30537c84c255e`, i.e. the reviewed + corrected paid-delivery
integration). Harness: `launch/yours-compat/` (see its README). Session run by the
glm Hermes lane on 2026-12-01, owner-delegated per the 2026-11-18 re-scope on `t_bc4da8be`.

## Identities

| Item | Value |
|---|---|
| Extension | Yours Wallet, manifest `5.1.1`, MV3; `getVersion` → `yours-wallet-5.1.1` |
| Store id / unpacked id | `mlbnicldlpdimbjdcncnklfempedeipj` (same id when loaded unpacked) |
| `background.js` sha256 | `36aaffe08fadf74850e28c4f65eec5703661d9a39025ea6d1b7761827e39febd` |
| `inject.js` sha256 | `222482d7b23661443dbfb54f6b8a89c2b46ea6e7e41348e3c94408bc95ae75c8` |
| `content.js` sha256 | `7bbb4a3560a716c48d0a9c18d2735a93c076ecaf811cf18d6c92fade4e9287a7` |
| Yours source pin used by the adapter review | `ccdd6f480906c06cfa1481ad3a66f4abc8a5cc9e` = package version 5.1.1 (same line) |
| Adapter bundle served | `launch/wallet-transport/browser/adapter.js`, 2 017 692 bytes, sha256 `1af06825f958c239146bbad29a2b070d029ee47aaf6d5a741e32d94bf91919d6` |
| Harness origin | `http://boxsv.localhost:8792` (see Finding 1) |
| Browser | Playwright Chromium (`chromium-1243`), headed, persistent throwaway profile |
| Wallet | fresh account created in-session; 12-word seed; **unfunded**; network reported `mainnet` |
| run-01 | identity `029ec0012f79f279ba2e75e6b3d69dee93c8b18c5ee4a84252a81d532aa45612e8`, derived `02a72c4a08c019c40be64aa3ffdac0fc393072d4ccfd5ec3bed22a133635544a54` |
| run-02 | identity `0357dd30130827e293b281644b29f6d18493bf3de012145e246c0a7d1a3c3247ab`, derived `03384ee3ed81639d1df91cf53e65fa4d28f6e7bef4426a384acd4dccdf98bc7371` |

Seeds/passwords of both disposable wallets were written outside the repository and never printed;
the driver scanned every evidence text file for them (0 hits in both runs). Neither wallet ever
held sats; they are safe to delete.

## What happened in each run (identical)

| Step | Result |
|---|---|
| `window.CWI` injected on the harness page | object; `waitForAuthentication, isAuthenticated, getNetwork, getPublicKey, createSignature, getVersion, createAction, signAction, verifySignature, listOutputs, getHeight, getHeaderForHeight` all functions; `window.yours` undefined (consistent with the pinned source: `inject.js` binds `window.CWI`, no `window.yours`) |
| `waitForAuthentication` → `isAuthenticated` → `getNetwork` → `getVersion` | `{authenticated:true}`, `{authenticated:true}`, `mainnet`, `yours-wallet-5.1.1` |
| `getPublicKey({identityKey:true})` | prompt "Protocol Permission / identity key retrieval / Level 1 · this app only / Origin boxsv.localhost" → Allow → identity key |
| `getPublicKey({protocolID:[1,'boxsv custody'], keyID:'mainnet:owner:v1', counterparty:'self', forSelf:true})` | prompt "Protocol Permission / boxsv custody / Level 1 · this app only" → Allow → derived key |
| Independent enrollment | seed → `Mnemonic.toSeed → HD.fromSeed → m/0'/236'/0'/0/0` → identity key **matches**; BRC-42 child `[1,'boxsv custody']/mainnet:owner:v1/self` **matches** (`@bsv/sdk` 4.1.1) |
| Adapter `request(Reserve)` | 1 envelope signature (`data`, 345 B) → adapter verify ✓, SDK verify ✓ |
| Adapter `request(Open)` | `hashToDirectlySign` 32-B digest → DER `…41` ✓ (adapter + SDK); envelope (487 B) ✓ |
| Adapter `request(Withdraw)` | `hashToDirectlySign` 32-B digest → DER ✓ (adapter + SDK); envelope (485 B) ✓ |
| `adapter.send()` after each request | throws `SEND_DISABLED` |
| Provider calls / errors | 45 / 0 (`waitForAuthentication 4, isAuthenticated 9, getNetwork 9, getPublicKey 18, createSignature 5`) |
| Permission prompts | 23, all "Protocol Permission" (9 × identity key retrieval, 14 × boxsv custody), all approved by the driver; screenshots `run-02/screenshots/prompt-*.png` |
| Duration | ≈ 40 s from wallet creation to last verified result |

Raw evidence per run: `session.json` (enrollment, request hashes, both verifiers per action,
provider log), `page-state.json` (every harness step), `prompts.json` (each dialog's text),
`extension.json`, `sw-console.log` (service worker console, 0 errors), `extension-page-text.json`
(non-secret UI text of onboarding), `summary.json`, `harness-sha256.txt` (run-02).

## Findings

1. **IP-address origins are rejected.** `waitForAuthentication` from `http://127.0.0.1:8792`
   returned `IP address originators are not permitted.` (recorded in `probe-ip-origin-rejected/`).
   The 5.1.1 permission manager (`prepareOriginator`) accepts DNS hostnames with optional port,
   rejects IPv4/IPv6, and allows `localhost`/`*.localhost`. Consequence: the local continuous demo
   (`launch/continuous/server.js` on `127.0.0.1:8791`) cannot be driven with the real extension
   as-is; serve it under a hostname (e.g. `boxsv.localhost` + `--host-resolver-rules`) for any
   future real-wallet session. Production `https://boxsv.com` is a hostname and unaffected.
2. **`hashToDirectlySign` is supported by the installed build.** Two `createSignature` calls per
   run carried a 32-byte `hashToDirectlySign` under `[1,'boxsv custody']`/`mainnet:owner:v1`/`self`
   and returned low-S DER signatures that verify over exactly the adapter's ALL|FORKID digest
   (server-side digest equality is also unit-tested in `launch/yours-compat/test.js`). The
   "fail closed if rejected" branch was not needed.
3. **Yours prompts on every key read and every signature.** Grants did not suppress later prompts
   within the session: 23 "Allow" dialogs for three buyer actions (Reserve 5, Open 8, Withdraw 8,
   enrollment 2). The adapter re-checks authentication/network/identity/derived key after each
   signature, which triples the prompts. Not a correctness issue; a UX cost for the real buyer
   flow worth a product decision (e.g. a session-scoped grant or fewer re-checks).
4. **Network for a new account is `mainnet`**; the adapter policy/keyID followed `getNetwork`
   (`mainnet:owner:v1`). Testnet accounts were not exercised.
5. **Extension observation vs. signing.** Prior handoffs had only `typeof window.CWI === 'object'`
   on a documentation page. This session invoked real provider methods, approved real prompts and
   verified real extension signatures; the fixture/ProtoWallet path was not used at any point
   during the two runs (only in the offline tests).

## Boundaries (unchanged by this report)

- No funds, no broadcast, no `createAction`/`signAction`: input selection, fee quoting, the Yours
  transaction builder, chain inclusion/unspentness and a funded payment → delivery are **not**
  proven here. That remains the funded-launch gate (owner-approved, `t_1823b5a6` / `t_88561d42`).
- Proven for Yours Wallet 5.1.1 desktop Chromium from a local hostname origin. Not proven: other
  Yours versions, the production origin `https://boxsv.com` (same code path; the prompt will show
  "Origin boxsv.com"), mobile/Safari, or the Yours mobile app.
- Launch holds are untouched: 201 one-of-ones, 73 art holds, economics/price/odds/reveal/refunds,
  legal, issuer keys, storage budget, sale activation. Nothing here authorizes minting, spending
  or release.

## Exact reproduction

See `launch/yours-compat/README.md` ("Run it"). Offline tests: `node --test launch/yours-compat/test.js`
(6 pass). Adapter baseline in the same checkout: `npm test --prefix launch/wallet-transport`
(32 pass).
