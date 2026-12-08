# QPS2 peak-stack measurement — G2 contract task 2a

Lane glm · 2026-12-07 · local Script VM only, offline · measurement only, no new contract logic

Code: `C:/Users/futur/.hermes/profiles/glm/output/boxsv42-g2/wt/vault/qps2-research/` on branch
`g2/quantum-seal`. Entry point `node measure-stack.js`; raw detail in
`qps2-research/evidence/stack-measurement.json`. Design being measured against:
`design/issue42/G2.md` section 8 ("GO/NO-GO at 950").

## 0. Verdict

**GO.** The two-role `QpsPair.move` unlock peaks at **865 of 1,000 stack items** on every protected
input (role 0 and role 1) of all 7 positive suite vectors. That is 85 items under the 950 threshold
and 135 under the limit. The single-role `QpsLock.migrate` unlock re-measures at **850**, the same
figure as the research `bench.json`. Every clean vector passes at rule flags 853638 **and** at policy
flags 870366.

One finding changes what a green verify means here: **this interpreter does not enforce the
1,000-item limit per opcode.** It checks the stack only once, after a script has fully run, and
accepts a lock that transiently holds 1,100 items (probe in section 1). A script can therefore pass
locally and still be over the limit, so "passes at rule flags" is not evidence of stack compliance.
The measured peak is, and the GO rests on it alone.

## 1. Method

- **VM.** `bsv.Script.Interpreter` from `@scrypt-inc/bsv` 1.0.5 as bundled by scryptlib 2.2.6
  (`dist/main.js` md5 `60c25d47c30f4b1e1f44270e69654ef2`, identical to the research node_modules).
  Driven exactly as `harness.js verify()` drives it: roundtrip-serialized tx, parent-map UTXO
  boundary, one fresh Interpreter per input, `MAX_SCRIPT_ELEMENT_SIZE` raised to `MAX_SAFE_INTEGER`
  by `harness.js` on load. No second VM.
- **Flags.** Rule 853638 (harness `RULE_FLAGS`) and policy 870366 (`DEFAULT_FLAGS`).
- **Peak stack.** The method `bench.js` already uses: the Interpreter's per-step callback, which
  `evaluate()` runs after every opcode, sampling `stack.length + altstack.length` and the summed
  byte length of all stack and altstack items.
- **Cross-check.** For the same verify the stack object's own `push`, `splice` and `write` were
  wrapped so that every stack growth is observed, including inside an opcode. The item peaks are
  equal in all 10 cases (16 protected-input runs), so the harness method misses no stack growth.
- **Instrumentation sanity.** Three throw-away lock scripts were built with a known number of
  pushes; the same instrumentation reports exactly 1,100, 1,000 and 1,001 items for them.
- **Vectors.** Byte-identical rebuilds of `lock-test.js` P1 and `pair-test.js` P1 to P7. The fixture
  and builder code is copied verbatim from the suite files and asserted at startup (a one-digit
  change makes the script refuse to run), and every tx has exactly the byte size recorded in the
  suites' evidence files.
- **Suites re-run first, from a fresh `npm ci`.** `node lock-test.js` printed
  `SUMMARY 43/43 ruleFlags 853638 lockBytes 46073 unlockBytes 71744 txBytes 117945` and
  `LOCK VECTORS PASS`; `node pair-test.js` printed
  `PAIR 57/57 PASS | ruleFlags=853638 sponsoredTxBytes=173883 lockBytes=49006`. Both exit 0. Their
  evidence files match the research ones (pair byte-identical, lock identical apart from the
  verify-time field). `node bench.js` reproduces the research lock figures
  (`ops 41061, exec 35095, peak 850, peakStackBytes 410718`).

Terms used below: a **witness push** is an item the unlock script pushed; a **working item** is
anything the lock itself put on top.

**Where the VM enforces its limit.** `evaluate()` tests `stack.length + altstack.length > 1000`
only after the whole script has run (`@scrypt-inc/bsv/dist/main.js` L8204). Three probes at rule
flags:

| Probe (lock script) | Observed peak | Final items | Local result |
|---|---|---|---|
| 1,100 pushes, 1,100 drops, one truthy push | 1,100 | 1 | **accepted** |
| 1,000 items left on the stack | 1,000 | 1,000 | accepted |
| 1,001 items left on the stack | 1,001 | 1,001 | rejected `SCRIPT_ERR_STACK_SIZE` |

Under a per-opcode rule the first script is invalid at its 1,001st push. The local VM cannot tell.

## 2. Numbers

**Per transaction.** Peak items is the maximum over the tx's inputs; peak bytes uses the bench
method.

| Case | Shape | Tx bytes | Ops, all inputs | Peak items | Peak bytes | Rule 853638 | Policy 870366 | Headroom to 950 / 1,000 |
|---|---|---|---|---|---|---|---|---|
| `QpsLock.migrate` P1 | 1 protected input / 1 output | 117,945 | 41,061 | 850 | 410,718 | pass | pass | 100 / 150 |
| `QpsPair.move` P1 deposit | 1 protected + inscription + payer / 3 outputs | 173,883 | 43,311 | 865 | 435,151 | pass | pass | 85 / 135 |
| P2 seal | 2 protected + payer / 3 outputs | 249,243 | 86,585 | 865 | 435,528 | pass | pass | 85 / 135 |
| P3 transfer | 2 protected + payer / 3 outputs | 249,243 | 86,585 | 865 | 435,529 | pass | pass | 85 / 135 |
| P4 open | 2 protected + payer / 3 outputs | 249,242 | 86,585 | 865 | 435,528 | pass | pass | 85 / 135 |
| P5 withdraw | 2 protected + payer / 3 outputs | 151,089 | 86,585 | 865 | 370,046 | pass | pass | 85 / 135 |
| P6 deposit, unsponsored | 1 protected + inscription / 2 outputs | 173,395 | 43,304 | 865 | 434,742 | pass | pass | 85 / 135 |
| P7 seal, unsponsored | 2 protected / 2 outputs | 248,452 | 86,578 | 865 | 435,120 | pass | pass | 85 / 135 |
| `QpsLock` N11: P1 + 1 surplus push | as P1 | 117,947 | 41,062 | 851 | 410,719 | pass | fail `CLEANSTACK` | 99 / 149 |
| `QpsPair` N25: P3 + 1 surplus push on input 0 | as P3 | 249,245 | 86,586 | 866 | 435,529 | pass | fail `CLEANSTACK` | 84 / 134 |

The last two rows are the suites' own surplus-item shapes, included to show that each prepended
item costs exactly one stack item. They are the known rule-era malleability residual, not a new
finding.

**Per protected input.** Ops counts cover the unlock pushes plus the executed lock script.

| Vector | Input (role) | Lock bytes | Unlock bytes (pushes) | Ops (executed) | Peak items | Peak after the gadget | Peak bytes: bench method / incl. intra-opcode |
|---|---|---|---|---|---|---|---|
| QpsLock P1 | 0 (single owner) | 46,073 | 71,744 (774) | 41,061 (35,088) | 850 | 821 | 410,718 / 456,853 |
| P1 | 1 (role 0) | 49,006 | 75,276 (784) | 43,289 (35,567) | 865 | 838 | 435,151 / 435,185 |
| P2 | 0 (role 0) | 49,100 | 75,370 (784) | 43,289 (35,913) | 865 | 838 | 435,527 / 435,561 |
| P2 | 1 (role 1) | 49,100 | 75,369 (784) | 43,289 (35,913) | 865 | 838 | 435,528 / 435,562 |
| P3 | 0 (role 0) | 49,100 | 75,370 (784) | 43,289 (36,168) | 865 | 844 | 435,527 / 435,561 |
| P3 | 1 (role 1) | 49,100 | 75,370 (784) | 43,289 (36,161) | 865 | 844 | 435,529 / 435,563 |
| P4 | 0 (role 0) | 49,100 | 75,369 (784) | 43,289 (35,932) | 865 | 838 | 435,526 / 435,560 |
| P4 | 1 (role 1) | 49,100 | 75,369 (784) | 43,289 (35,932) | 865 | 838 | 435,528 / 435,562 |
| P5 | 0 (role 0) | 49,100 | 75,370 (784) | 43,289 (34,957) | 865 | 837 | 370,046 / 370,046 |
| P5 | 1 (role 1) | 49,100 | 75,369 (784) | 43,289 (34,957) | 865 | 837 | 370,046 / 370,046 |
| P6 | 1 (role 0) | 49,006 | 74,971 (784) | 43,289 (35,306) | 865 | 838 | 434,742 / 434,742 |
| P7 | 0 (role 0) | 49,100 | 75,065 (784) | 43,289 (35,652) | 865 | 838 | 435,118 / 435,118 |
| P7 | 1 (role 1) | 49,100 | 75,065 (784) | 43,289 (35,652) | 865 | 838 | 435,120 / 435,120 |

OP_SHA256 count per protected input: 261 (`QpsLock`) and 262 (`QpsPair`; 260 on the withdraw, which
skips the registry block and its two hashes). Every clean input ends with exactly one stack item,
so it is CLEANSTACK-clean.

Lock bytes differ between P1/P6 (49,006) and the rest (49,100) only because a genesis box carries
the deploy-form script and a continuation carries the state suffix.

## 3. Where the peak sits

- **Witness pushes.** `QpsPair.move` takes 784: 256 `pqSig` elements, 512 `pqPk` elements and 16
  scalar arguments (action, recipientCommit, slots[4], exitHash, parent, sponsor, sponsorSig,
  fundingPrefix, fundingLocktime, fundingValue, change, preimage, prevouts). `QpsLock.migrate` takes
  774: the same 768 plus 6. All of them are pushed before the lock starts.
- **The peak is inside the OP_PUSH_TX gadget, in its byte-reversal step.** The gadget derives the
  signature's `s` value from `hash256(preimage)`. Twice it cuts a 32-byte value into single bytes
  with 31 `OP_SPLIT` steps (every split leaves one more byte piece on the stack until a run of
  `OP_SWAP OP_CAT` joins them again), and the second cut feeds the DER signature for the gadget's
  `OP_CHECKSIG`. That second cut is the deepest point: lock chunk 1,601 is the size operand of its
  last split. All 784 witness pushes are still untouched underneath: **784 + 81 working items =
  865**. Depth is 825 after the `OP_CHECKSIG` (chunk 1,711) and 813 after its `OP_VERIFY`
  (chunk 1,720). `QpsLock` has the same 111-chunk gadget tail and peaks at chunk 1,286, the same
  position in it: 774 + 76 = 850. The altstack is empty at the peak in every case.
- **After the gadget the stack is shallower.** In P3 the depth is 825 right after the gadget's
  `OP_CHECKSIG`, 813 after its `OP_VERIFY`, at most 826 between there and the Lamport bit loop, 830
  through the bit loop, and at most 844 in the registry code near the end of the script; the final
  output rebuild stays at 838. So the tail of the contract runs 21 items below the peak (27 to 28
  for the other actions).
- **Bytes peak somewhere else: the output rebuild.** P3 peaks at 435,527 bytes at chunk 42,086 (the
  35,750th executed opcode, 827 items). The largest items are two 98,222-byte copies of the rebuilt
  outputs blob (2 × `buildOutput` of the 49,100-byte state script), the 49,259-byte preimage, two
  49,100-byte scriptCode items, a 48,994-byte remainder and the 16,384-byte `pkConcat`. The withdraw
  (P5) peaks at 370,046 bytes because it builds two small P2PKH outputs instead of two 49 KB
  continuations. Byte totals are a memory figure; no rule limits them.

## 4. GO/NO-GO for the two-role contract

- **865 ≤ 950: GO.** Headroom is 85 items to the threshold and 135 to the limit.
- **Budget for what G2 adds.** Everything G2 adds on top of the research contract (target64 binding,
  the extra state fields, the full outputs blob, value and sale rules) runs after the gadget. That
  phase may deepen by 21 items before it even becomes the contract's peak, and by 106 items (to 950)
  before the threshold is reached; 156 items to the limit. That 106 is the working budget for G2's
  state and output logic.
- **Budget for the witness.** Each witness push moves the peak one for one. G2 drops the four
  registry slots and the sponsor grammar and adds target64, an action byte and action arguments, so
  its witness count should land at or below 784; it needs to be counted, not assumed.
- **Not a consensus result.** See the second caveat in section 6.

## 5. What would reduce the peak

Not required for a GO, but these are the levers if G2's additions eat the headroom. The figures are
arithmetic from the measured split (784 witness pushes + 81 working items, with every witness push
still on the stack at the peak). They are not compiled or re-measured; each needs a recompiled
contract and a re-run.

1. **Pass `pqPk` as one 16,384-byte `bytes` argument instead of `bytes[512]`: 865 to about 354.**
   The lock does not grow and the tx loses about 509 bytes per input (512 one-byte push opcodes
   go, a 3-byte `PUSHDATA2` header arrives). The contract must slice each 32-byte element out of
   the blob at a constant offset, which is new logic for slice 2b. It also removes the unrolled
   `pkConcat` concatenation loop.
2. **Pass `pqSig` the same way: a further 255 items, to about 99.**
3. **G2.md section 8's own fallback, public key in the lock: 865 to about 353.** The lock grows by
   512 × 33 = 16,896 bytes per output (pair continuation lock 49,100 to about 65,996; the
   single-role lock would be 46,073 to about 62,969, which is G2.md's "≈ 62 KB"). Tx size is
   roughly unchanged, because the preimage embeds the lock (+16,896 per input) while the 512 pushes
   leave (−16,896). The cost moves to the UTXO set: 66 KB in each of the two Box outputs.
4. **What does not help:** reordering witness arguments (every push precedes the lock, so order is
   irrelevant to the peak); `OP_TOALTSTACK` (the limit counts stack and altstack together); trimming
   state fields or registry checks (that code runs after the gadget, where 21 items are already
   unused).

Option 1 is the cheapest per item saved and keeps the lock small, but it is a guess until compiled:
whether scryptc emits a flat slicing sequence for constant indices was not tested here.

## 6. Caveats

- **Local JS interpreter only.** No node, no relay or miner policy, nothing broadcast.
- **The per-opcode placement of the 1,000-item rule is taken from bitcoind's `EvalScript`, which
  this interpreter's header says it is translated from. The BSV node source was not consulted in
  this task.** If a node applied the rule only at the end of the script, as this VM does, the peak
  would not matter; this report assumes it does matter.
- **Policy flags are wallet policy, not consensus.**
- **Byte figures differ by method.** The bench-method figure cannot see a transient of this bsv
  build: `OP_CAT` overwrites the lower operand with the concatenation before popping the upper one
  (`dist/main.js` L9257–L9261). The true byte peaks are 456,853 (lock) and 435,561 (pair). Item
  peaks are unaffected.
- **`execOps` differs from bench.json by 7** for the lock (35,088 here, 35,095 there). The two runs
  use different fixture keys (`lock-test.js` P1's and `bench.js`'s own), so data-dependent branches
  need not match. Total ops (41,061) and the peak (850 items, 410,718 bytes) are identical.
- **The `QpsPair` measured is the research contract** (LSB-first bits, fixed registry, sponsor
  grammar), not the G2 byte contract. It is the baseline G2 starts from; G2's own contract needs
  its own run of `measure-stack.js` once it compiles.
- **This install cannot compile.** `npm ci` does not deliver `scryptlib/compiler/scryptc`
  (see `qps2-research/README.md`).

## 7. Reproduce

```sh
cd C:/Users/futur/.hermes/profiles/glm/output/boxsv42-g2/wt/vault
HUSKY=0 npm ci
cd qps2-research
node lock-test.js
node pair-test.js
node measure-stack.js      # CASE lines, VM_LIMIT lines, GO/NO-GO line, PROJECTION line, MEASURE PASS
```

Environment: Node v24.13.0, npm 11.6.2, `@scrypt-inc/bsv` 1.0.5, scryptlib 2.2.6, scrypt-ts 1.4.5.
Two consecutive runs of `measure-stack.js` (22 s each) produced byte-identical stdout and evidence.
