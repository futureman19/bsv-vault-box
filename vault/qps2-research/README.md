# qps2-research — QPS Lamport-lock harness copy for BoxSV #42 / G2 (contract task 2a)

Local-only copy of the research lane's QPS harness so the existing lock and pair vector suites run
inside this worktree against `vault/node_modules`. **Nothing here touches the network**: synthetic
UTXOs, the suites' own disposable deterministic scalars, serialized Script VM only.

Measurement report (outside the repo):
`C:/Users/futur/.hermes/profiles/glm/output/boxsv42-g2/stack-measurement.md`

## Run (offline)

```sh
cd vault
HUSKY=0 npm ci          # once, from the lockfile. HUSKY=0 stops the `prepare` script (husky install)
                        # from writing core.hooksPath into the shared .git/config of the main repo
cd qps2-research
node lock-test.js       # SUMMARY 43/43 ruleFlags 853638 lockBytes 46073 unlockBytes 71744 txBytes 117945
node pair-test.js       # PAIR 57/57 PASS | ruleFlags=853638 sponsoredTxBytes=173883 lockBytes=49006
node bench.js           # optional: the research benchmark; reproduces the single-role peak (850 items).
                        # Reads evidence/pair-vectors.json, so run it after pair-test.js.
node measure-stack.js   # G2 task 2a: CASE / VM_LIMIT / GO/NO-GO / PROJECTION lines, then MEASURE PASS
```

All four write their evidence into `evidence/` next to this file. Exit code 0 = pass.

## Files and provenance

Copied read-only from the research worktree `C:/Users/futur/Desktop/bsv-vault-box/.worktrees/t_b3bf21fd`
at its commit `9ed1dcd`. "Identical" means the same git blob id as in that commit.

| File here | Source in the research worktree | Change |
|---|---|---|
| `harness.js` | `qps-research/harness.js` (blob `03a29bc3`, md5 `e46fb943…`) | two require paths only, see below |
| `lock-test.js` | `qps-research/lock-test.js` | none — identical (blob `44cea9ff`) |
| `pair-test.js` | `qps-research/pair-test.js` | none — identical (blob `7fbd1803`) |
| `bench.js` | `qps-research/bench.js` | none — identical (blob `2c8886d5`) |
| `artifacts/qps/QpsLock.json` | `vault/artifacts/qps/QpsLock.json` | none — identical (blob `e5eacce9`, md5 `f937ee99…`) |
| `artifacts/qps/QpsPair.json` | `vault/artifacts/qps/QpsPair.json` | none — identical (blob `369694ce`, md5 `39f09855…`) |
| `artifacts/qps/QpsWots.json` | `vault/artifacts/qps/QpsWots.json` | none — identical (blob `987d0ff9`, md5 `bd8938aa…`) |
| `artifacts/qps/QpsLock.scrypt`, `QpsPair.scrypt`, `QpsWots.scrypt` | `vault/artifacts/qps/` | none — identical; readable contract source, not loaded at run time |
| `measure-stack.js` | new | this task |
| `evidence/*.json` | written by the scripts above | — |

### The two edits in `harness.js`

1. `const VAULT = path.resolve(__dirname, '..', 'vault')` became `path.resolve(__dirname, '..')`:
   this directory sits inside `vault/`, so `node_modules/scryptlib` is one level up.
2. `require(path.join(VAULT, artifactRel))` became `require(path.join(__dirname, artifactRel))`: the
   QPS artifacts are vendored under `./artifacts/qps` because `vault/artifacts/*` is gitignored
   except `vault.json`.

`lock-test.js`, `pair-test.js` and `bench.js` needed no change: they only `require('./harness')` and
write evidence relative to their own directory. (`bench.js` also reads `evidence/pair-vectors.json`
from there, which is why it runs after `pair-test.js`.)

### Fidelity of the copy

- `evidence/pair-vectors.json` is byte-identical to the research evidence file (md5 `07820f33…`),
  including every txid, so keys, signatures and tx bytes are reproduced exactly.
- `evidence/lock-vectors.json` is identical except the `positiveVerifyMs` timing field.
- `evidence/bench.json` reproduces the research lock figures (`ops 41061`, `exec 35095`,
  `peakStack 850`, `peakStackBytes 410718`); its timing fields are host-specific.
- The VM file `node_modules/@scrypt-inc/bsv/dist/main.js` has the same md5 (`60c25d47…`) as the
  research node_modules copy.

### Not copied

`probe-t1*.js`, `probe-t2-runner*.js` (funded keys / network — must never be run here),
`last-slot-*.js`, `current-half-differential.js`, `duplicate-current-half-probe.js`,
`version-network-differential.js`, `smoke-test.js`, `compile.js`. None is needed for the suites or
for the measurement.

## Environment notes (fresh `npm ci`, Node v24.13.0, npm 11.6.2, lockfile v3, 520 packages)

- `node_modules/scryptlib/compiler/` is **absent** after `npm ci`: the native `scryptc` binary is not
  part of the npm package (the research node_modules has `scryptc.exe`, added separately). Nothing in
  this directory compiles; a later slice that compiles must obtain the binary first.
- `node_modules/json-bigint/lib/parse.js` differs from the research node_modules: here it is the
  version scryptlib's postinstall patch installs, there it is the unpatched upstream file. No effect
  on any result above.
