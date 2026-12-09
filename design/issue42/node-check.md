# #42 · Node-check — real-engine + real-node verification of the QPS2 (VAULT-0005) and Classic-upgrade (VAULT-0004) vectors

Status: **NODE-CHECK CLOSED**. Codex lane (Qwen worker), 2026-12-09. Task A of the owner's #42 assignment
(brief: issuecomment-7521816445 + the 16:20 UTC update). Builds on `G2.md` (revision 3) and quotes its
§8/§10 measured numbers. Nothing here authorises funding, deployment or sale. Regtest only; no real value.

Verdict in one line: **an independent Script engine agrees with the harness on all 171 vectors, a real
funded QPS2 owner move was accepted and mined on Bitcoin SV 1.2.3, and a 1-sat Box output is NOT rejected
as dust in v1.2.3 (the dust floor is now a flat 1 sat).**

Evidence file: `vault/qps2-node-check/evidence/node-check.json` (+ `evidence/engine/`, `evidence/node-probes/`).

---

## 1. Independent engine check (Step 2 of the brief)

Engine: **`@bsv/sdk` 4.2.2** (BSV Association TypeScript SDK) `Spend` evaluator — independent of scryptlib
and not derived from it (npm `bsv` v1 *is* the interpreter scryptlib bundles, so it does not count). Drove
`Spend` directly per input (not `Transaction.verify`, which queues the synthetic parents and throws). Node
runtime v24.13.0. Each input evaluated at BOTH the rule flag set and the policy flag set, mapped from the
harness's numeric flags:

- rule ← harness `853638` = `UTXO_AFTER_GENESIS, SIGHASH_FORKID, STRICTENC, DERSIG, DISCOURAGE_UPGRADABLE_NOPS, CHECKLOCKTIMEVERIFY, CHECKSEQUENCEVERIFY`
- policy ← harness `870366` = rule + `LOW_S, NULLDUMMY, MINIMALDATA, CLEANSTACK, NULLFAIL`

Result:

| suite | vectors | agree | diverge |
|---|---|---|---|
| QPS2 (VAULT-0005), `qps2-dump.json` (sha256 `9f030cde…5c49`, artifactMd5 `60ef81e5…34dd0`) | 95 (22 accept, 71 reject, 2 reject-policy) | **95** | 0 |
| Classic upgrade (VAULT-0004), `classic-dump.json` (sha256 `4a3ce829…4da3e`, artifactMd5 `a3dc1bba…2baa939`) | 76 (22 accept, 52 reject, 2 reject-policy) | **76** | 0 |

Every reject's engine reason matched the check the harness names (failure *location* compared, not just the
verdict; the SDK's pc-on-final-falsy-stack and the harness's CLEANSTACK/MINIMALDATA pc conventions differ as
reporting only). The engine refused to parse nothing — every 37 kB covenant script and 62 kB unlocking
script parsed and evaluated. `roundtrip.js` re-confirmed each dump is self-sufficient (QPS2 95/95, Classic
76/76). Full per-vector detail: `evidence/engine/qps2-sdk.json`, `evidence/engine/classic-sdk.json`.

## 2. Real-node check

Node: **Bitcoin SV 1.2.3** (version 101020300, subversion `/Bitcoin SV:1.2.3/`, protocol 70016), binary
sha256 `70b36ab04b1bdd5712e58cf43957e21f6d02dd890f0cce6d0acae16e97783610`. Regtest, `-genesisactivationheight=1`
(post-Genesis throughout), `-listen=0 -dnsseed=0 -connect=0`, loopback RPC on port 18447, fresh disposable
datadir. Built/run via WSL Ubuntu-24.04. Two method notes (both findings, recorded in the evidence):

- **`testmempoolaccept` does not exist in BSV v1.2.3** (Core-only RPC; returns `-32601 Method not found`).
  Acceptance was probed with `sendrawtransaction`, which returns the identical reject reason.
- The ~100 kB move serialises to 200,086 hex chars, over Linux **`MAX_ARG_STRLEN` (128 KB)** for one argv
  argument, so `sendrawtransaction` was issued as **JSON-RPC over HTTP** (`curl --data-binary @file`).

### 2a. Real funded QPS2 lifecycle (the headline)

A real QPS2 Box in the **release continuation form** was funded from actual regtest coinbases and run
through an owner move, using the read-only harness builders (`vault/qps2/lib.js`) unmodified — the node is
the verdict engine, the harness is only the fixture builder. Box value 100,000 sats (above the 1-sat dust
floor; the harness fixture value is probed separately in §4).

| step | txid | size | node result |
|---|---|---|---|
| deposit (PACKED Box, continuation form) | `01f18d5e…c4af2` | 37,287 B; output script 37,085 B | **accepted to mempool, MINED** (block `287736f1…`, 125 conf at query) |
| owner move = **seal** PACKED→SEALED, gen 0→1, owner A0→A1 | `74066b57…5160e7` | 100,043 B; unlocking **62,712 B in 778 chunks**; output script 37,085 B | **accepted to mempool, MINED** (block `01d7fae6…`, 121 conf at query) |
| same move with `nLockTime` mutated 0→1 after signing | — | 100,043 B | **rejected** `-26 mandatory-script-verify-flag-failed (Signature must be zero for failed CHECK(MULTI)SIG operation)` |

The seal's unlocking-script chunk count (778) and the output-script size (37,085 B) match `G2.md` §8 exactly.
The byte sizes differ from §8's synthetic-fixture figures (seal 100,038 B; owner-move unlocking 62,708 B) by
a handful of bytes because the real move is funded by 5×10⁹-sat coinbases with a large change output, not the
harness's 20,000-sat fixture payers — a funding-source difference, not a verdict difference (see §6).

The tampered move proves the sighash binding: `nLockTime` is covered by every ALL|FORKID signature, so
mutating it after signing fails a mandatory script check (NULLFAIL on the fee-payer CHECKSIG, and the covenant
OP_PUSH_TX preimage no longer matches). It was rejected, not relayed.

## 3. The brief's three questions

**Q1 — Is the 1,000-item stack limit enforced per opcode, and the highest stack on owner moves?**
The 1,000-item limit (`MAX_STACK_ELEMENTS_BEFORE_GENESIS = 1000`, `script.h:32`) is **pre-Genesis only** and
is enforced per-opcode at the end of each step (`interpreter.cpp`). **Post-Genesis there is no item-count
limit** — `LimitedStack` enforces a *byte* budget instead (each element counts size + 32 B overhead; policy
default 100 MB, `policy.h:153`). Node proof: shape probes spending **100,001 items**, **1,001 items** and
**999 items** were all **accepted** post-Genesis. The QPS2 owner moves peak at **855 items** (`G2.md` §8,
re-confirmed by the independent engine's stack walk) — far under any limit. Caveat carried from `G2.md` §8:
the *local* interpreter checks the 1,000-item cap only after the script ends, so a local pass does not prove
the node's per-opcode behaviour — these live-node probes do.

**Q2 — Which policy limits apply on relay to (a) a 37,085 B output script, (b) a 62,708 B / 778-chunk
unlocking script, (c) a ~100 kB transaction — standardness only or consensus?**
All three are comfortably within the post-Genesis **policy (standardness/relay)** limits, and far within
consensus:

- Output/unlocking **script size**: policy 500 KB post-Genesis (`policy.h:93`); consensus 4 GB
  (`consensus.h:60`). 37,085 B and 62,708 B are ~7% and ~12% of the policy cap.
- **Transaction size**: policy 10 MB post-Genesis (`policy.h:70`); consensus 1 GB (`consensus.h:29`). The
  ~100 kB move is ~1% of the policy cap. Probes: a 100,074 B tx at 1.00 sat/B and the same at ~10 sat/kB were
  both **accepted**.
- **Pre-Genesis these would NOT relay**: the pre-Genesis tx-size policy is 99,999 B (`policy.h:68`) — below the
  100,043/100,074 B moves — and the pre-Genesis consensus script cap is 10,000 B (`consensus.h:58`) and
  standard scriptSig 1,650 B (`standard.cpp:458`). The QPS2 design therefore **requires Genesis to be active**
  (it is, at height 1 here). These are standardness/relay limits; the script-size and tx-size *consensus*
  limits are orders of magnitude larger.

**Q3 — Does the engine's ALL|FORKID sighash agree with the OP_PUSH_TX gadget?**
**Yes.** (i) The independent `@bsv/sdk` engine agreed on all 22 QPS2 positives — whose unlocking scripts carry
the Lamport signature over the FORKID preimage and the OP_PUSH_TX gadget — and on every reject/reject-policy.
(ii) The **real funded owner move was accepted and mined by the node**, which recomputed the ALL|FORKID sighash
itself and passed the gadget. (iii) The lockTime-tampered move was rejected (§2a). A systematic gadget/sighash
disagreement would have failed every positive; none did.

## 4. Dust — does a default-policy node reject a 1-sat Box output?  (the question that matters most)

**No. In Bitcoin SV v1.2.3 a 1-sat Box output is NOT dust and is relayed and mined.**

Source (decisive) — `src/primitives/transaction.h:203-213`:

```cpp
Amount GetDustThreshold(ProtocolEra era) const {
    // dust threshold is now hardcoded to 1 satoshi per output
    if (scriptPubKey.IsUnspendable(era)) return Amount{0};
    return Amount{1};
}
bool IsDust(ProtocolEra era) const { return (nValue < GetDustThreshold(era)); }
```

`IsStandardTx` rejects an output only when `txout.IsDust(era)` (`src/script/standard.cpp:481`). With the
threshold hardcoded to **1 sat**, an output is dust only if `nValue < 1` — i.e. a **0-sat** spendable output.
A 1-sat output satisfies `1 < 1 == false`, so it is **not** dust. The old size-proportional formula
(`3 × 250 sat/kB × ~37 kB ≈ 27,850 sats`) no longer applies: `init.cpp:3100-3156` logs *"-dustlimitfactor was
removed"* and *"-dustrelayfee was removed"* and hard-sets those constants, but they no longer feed the
threshold.

Empirical confirmation (two node configurations):

- **Default regtest** (`-acceptnonstdtxn` unset, accepts non-standard): P5 = **1 sat in a 37,085 B script**,
  P5b = 1,000 sats, P5c = 30,000 sats, and a deposit carrying the **real 37,085 B covenant script at the
  harness fixture value 1,000 sats** were all **accepted and mined**.
- **Standardness enforced** (node restarted with `-acceptnonstdtxn=0`, mainnet-equivalent relay gate): a
  **1-sat plain P2PKH control**, a **1-sat real-covenant-script output**, a 100,000-sat covenant output, and a
  value sweep 26,000→28,500 sats were **all accepted**. There is **no value threshold above 1 sat** — the flat
  1-sat floor is the whole rule. (A 0-sat spendable output is the only dust rejection.)

Consequence for launch: the Box does **not** need to hold a dust-covering balance to be relayed by a v1.2.3
node; a 1-sat Box is relayable and mineable. This **corrects** the lane's earlier reference note, which
predicted a size-proportional dust rejection — that behaviour predates the v1.2.x change. Miner *policy* on a
public network is a separate matter and is **not** established by this regtest check (§7).

## 5. Round-trip and stack (already done, re-confirmed)

Round-trip 95/95 (QPS2) and 76/76 (Classic) — each dump is self-sufficient. Peak stack 855 items on the QPS2
owner moves, re-confirmed by the independent engine. See `evidence/node-check.json`.

## 6. Divergences from the harness (itemised)

1. **Dust expectation.** The lane reference predicted a default-policy node rejects the real Box shape as dust
   (~28k-sat size-proportional threshold). The v1.2.3 node **accepts and mines** a 1-sat Box: the threshold is
   a flat 1 sat. → The reference expectation is **stale for v1.2.3**; corrected here. Launch-relevant, not a
   contract bug.
2. **Real-move byte sizes.** Harness synthetic fixture: seal 100,038 B, owner-move unlocking 62,708 B
   (`G2.md` §8). Real funded move: 100,043 B, unlocking 62,712 B (778 chunks). → Difference is the funding
   source (real 5×10⁹-sat coinbases + large change vs 20,000-sat fixture payers); chunk count and verdicts
   unchanged.
3. **P1S shape probe rejected** `non-mandatory-script-verify-flag (Script did not clean its stack)`. → This is
   an artifact of the *synthetic* shape probe (a `lockJunk` 37,085 B bare lock spent by a 29-push scriptSig
   leaves 30 items at CLEANSTACK), **not** a contract result. The **real** covenant owner move is accepted and
   mined and supersedes P1S; the real unlocking-script shape was independently accepted via P3S (62,708 B /
   778 chunks).
4. **`testmempoolaccept` unavailable** in BSV v1.2.3 (README suggested it). → Used `sendrawtransaction` over
   JSON-RPC HTTP; reject reasons are identical.

## 7. What this does NOT prove (caveats)

- **Regtest relay/mining ≠ public mainnet miner policy.** A 1-sat Box relaying and mining on a v1.2.3 regtest
  node does not establish that mainnet miners (e.g. via ARC) will accept the ordinal-pair / covenant shapes at
  their own fee and dust policies. That is a G3 (testnet/mainnet-canary) concern.
- The ~100 kB moves exceed the **pre-Genesis** relay limits; the design requires Genesis active (it is here).
- Independent-engine agreement and node acceptance are correctness/limits evidence, **not** an independent
  security audit of the covenant.

## Files

- `evidence/node-check.json` — this run's machine-readable evidence (per-vector verdicts, node identity,
  probe results, dust source citation, divergences).
- `evidence/engine/{qps2-sdk.json,classic-sdk.json,run-sdk.js}` — full independent-engine per-vector detail.
- `evidence/node-probes/{default-node-post-summary.json,standardness-enforced-dust-summary.json}` — raw node
  accept/reject results.
- `evidence/dumps/SHA256SUMS.txt` — SHA-256 pins of the raw vector fixtures (`qps2-dump.json` 30 MB,
  `classic-dump.json` 13 MB). The dumps are harness-generated, use random keys per run (not byte-stable),
  and are **kept on local disk, not committed** (43 MB of generated data is not added to the shared repo
  history); they are reproducible — fresh keys — via the committed export hook
  (`QPS2_DUMP=<file> node vault/qps2/vectors.js`, `CLASSIC_DUMP=<file> node vault/classic/vectors.js`).
  The verdicts derived from the pinned dumps ARE committed (`node-check.json`, `engine/*.json`).
- `probes/` — the probe tooling: `engine-check.js` (the `@bsv/sdk` per-vector evaluator),
  `real-move.js` (the funded QPS2 deposit + owner move + tamper), `probe-build.js` / `dust-bisect.js` /
  `std-dust-build.js` (shape and dust probes), and the WSL node launch/run scripts.
