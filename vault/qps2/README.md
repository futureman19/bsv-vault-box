# QPS2 — the one-output sealed Box contract (G2 slices 2b + 2c)

`src/qps2box.ts` → `artifacts/qps2box.json` (+ `.scrypt`), compiled offline by `compile.js` through the scrypt-ts transpiler 1.2.29 and the native `scryptc` 1.20.0 (scrypt-ts 1.4.5, scryptlib 2.2.6). Every transaction below is verified with the local JS Script interpreter of scryptlib, the same VM and flags as the research harness (`vault/qps2-research/`). **Local VM vectors only: nothing is deployed, funded or broadcast.** Design: `design/issue42/G2.md` §1–5, §7; byte contract: `design/issue42/G1.md`.

Slice 2b built the state layout, the G1 Lamport verification and `seal`/`transfer`/`open`. Slice 2c completes the launch transition table: `reseal`, the value rules (`withdraw`, `addValue`), the trustless sale (`list`, `delist`, `claim` without an owner signature), the `import` genesis builder, the template-hash rule and cross-language signature vectors. **`downgrade` (0B) is not built** (G2 D6: pending owner confirmation). The Classic-side `upgrade` transition that feeds `import` is slice 5.

## Run (from `vault/qps2/`)

Prerequisites: `npm ci` in `vault/`, and the native compiler at `vault/node_modules/scryptlib/compiler/scryptc/win32/scryptc.exe` (not installed by `npm ci`; copy it from a machine that has it, same package version). `python` on `PATH` for the cross-language vectors (standard library only; without it the committed `xlang/vectors.json` is still verified against the contract and the missing steps are reported).

```
node compile.js    # COMPILE OK -> artifacts/qps2box.json  templateBytes 36811  abi move,claim  netCalls 0
node vectors.js    # SUMMARY positives 25/25 negatives 78/78 ruleChecksLocated 27/27 sabotage 39/39 alternatives 1/1 xlang 5/5 builders 3/3 -> QPS2 VECTORS PASS   (~8 min)
node template.js   # MASKED TEMPLATE HASH 217be483… -> QPS2 TEMPLATE PASS
node collection.js --self-test   # 38/38 -> QPS2 COLLECTION SELF-TEST PASS. A collection's issuerId / collectionId / boxId(n), masked template hash and Classic pin, without recompiling; descriptors in artifacts/collections/ - design/issue42/collection-identity.md
node measure.js    # GO/NO-GO …Qps2Box.move peak stack 855/1000 -> GO;  …Qps2Box.claim peak stack 83/1000 -> GO -> QPS2 MEASUREMENT PASS
```

- `node vectors.js --fast` skips the variant compiles (positives, negatives, cross-language vectors; ~20 s).
- `node vectors.js --xlang-write` (re)writes `xlang/vectors.json` from `xlang/sign.py`; the plain run fails if the committed file is not byte-identical to a fresh Python run.
- `python xlang/sign.py selftest` and `python xlang/sign.py verify xlang/vectors.json` need no Node at all.

Evidence: `evidence/qps2-vectors.json` (every vector with its transaction hash, size and failing opcode), `evidence/qps2-stack-measurement.json`, `evidence/qps2-template.json`. `artifacts/sabotage/` (one reverted-rule variant per rule) and `artifacts/alt/` (the alternative encoding) are git-ignored and rebuilt by every full `vectors.js` run.

## Contract

- Constructor constants (compiled into the code): `network`, `issuerId`, `collectionId`, `boxId`. `version 0x02` is the `nVersion` assert; `templateKind 0x00` and `role 0x00` are compiled in.
- State: `owner` (Lamport key ID = SHA-256 of the 512 public elements), `phase` (0 PACKED · 1 SEALED · 2 OPENED), `sealNo`, `gen`, `contentRef`, **`price`** (sats, 0 = not for sale), **`sellerHash`** (hash160 of the payout address while `price > 0`).
- Message (G1 §3): `M = SHA256("BoxSV/QPS2" ‖ 0x00 ‖ network ‖ boxId ‖ genLE8 ‖ action ‖ role 0x00 ‖ target32 ‖ D(preimage))`, `D(x) = SHA256(SHA256(x))`, `preimage` = legacy ALL|FORKID (0x41) sighash preimage. Lamport-256, **MSB first** (the release encoding; `--alt bit-order-le` is compiled, verified on its own chain and rejected by the release contract).
- **Two public methods.**
  - `move` — every owner action (bytes `01`–`08`), one dispatcher, one Lamport signature. `sCrypt` inlines each method call, so one public method per action would carry the ~30 KB verifier once per action.
  - `claim` (`09`) — **no owner signature and no signature argument at all**, so it never reads Lamport material and no Lamport material can make it do anything else.
- **The two paths are disjoint in both directions** (vectors N30, N31, N65, N66, N67): `move` accepts action bytes `01`–`08` only and rejects `09` in its header before any key material is read; `claim` accepts the selector `09` only and performs exactly one transition. `sCrypt`'s own public-method selector (the last unlock item: `OP_0` = `move`, `OP_1` = `claim`) only chooses which body runs; each body verifies everything it needs from its own arguments, the spent state and the preimage.

| Action | Byte | Phase | State written | Value rule |
|---|---|---|---|---|
| `seal` | 01 | PACKED (fresh: `sealNo 0`, `contentRef 0`) | `SEALED`, `sealNo := 1`, `contentRef := manifest` (≠ 0) | `V' == V` |
| `transfer` | 02 | SEALED or OPENED | `owner := target32` | `V' == V` |
| `open` | 03 | SEALED | `OPENED` | `V' == V` |
| `withdraw` | 04 | OPENED | — | `V' == V − R`, `1 ≤ R ≤ V − 1`, plus an exact P2PKH output of `R` sats to the witnessed hash160 |
| `reseal` | 05 | OPENED | `SEALED`, `sealNo + 1`, `contentRef := manifest` (≠ 0) | `V' == V` |
| `addValue` | 06 | any | — | `V' == V + delta`, `delta ≥ 1` |
| `list` | 07 | SEALED or OPENED | `price := P > 0`, `sellerHash := witnessed hash160` | `V' == V` |
| `delist` | 08 | SEALED or OPENED | `price := 0`, `sellerHash := 0` | `V' == V` |
| `claim` | 09 | SEALED or OPENED, `price > 0` | `owner := claimant target32`, `gen + 1`, `price := 0`, `sellerHash := 0` | `V' == V`, plus an exact P2PKH output of `price` sats to `sellerHash` |

**D22 / #51:** a listing exists only on the state whose owner listed it. Every non-list move writes `price = 0` and a zero `sellerHash` into the successor, so transfer, open, reseal, addValue and withdraw all end the old listing; the buyer must explicitly relist. P19–P21 prove move-from-listed → relist → claim, and N74–N78 reject claims against each non-relisted successor.

Every owner action also rotates the key (`target32` non-zero and ≠ `owner`) and increments `gen`. Both methods: `OP_PUSH_TX` with sighash type 0x41 and `nVersion 02000000`, successor built with `getNewStateScript`, and the output set rebuilt — Box output, the declared payout, the declared P2PKH fee change — and checked against `hashOutputs`, so no other output can exist.

- **Value leaving while SEALED is impossible by any path**: `withdraw` needs OPENED; `addValue` only adds; every other action carries the value unchanged (N37, N46, N47).
- **`V' == V` is enforced twice on chain** on the non-value actions: by the explicit assert and, independently, by the outputs rebuild, which builds the successor Box output from the *spent* value (see the `value-preserved` sabotage run).
- **Deposits are built in continuation form from the canonical-zero constructor** (every genesis-state literal zero), with the initial state in the state tail: `gen 0`, PACKED, `sealNo 0`, `contentRef 0`, `price 0`, `sellerHash 0`, `owner` = the first owner's key ID. The deploy form (constructor state executed from literal pushes) carries the first owner's key ID in its code region and must never be funded (P0, P0S).
- **`import` (`0A`) is a genesis builder**, not a method: a continuation-form output whose state carries `boxId`/`contentRef`/`sealNo`/`phase` of the Classic box, `gen 0`, `owner = target32` (P16, and P17 is its first QPS2 move). Nothing on chain can see the Classic box; the binding is made by the Classic `upgrade` transition (slice 5, separate PR). The builder refuses a mismatched `boxId`, a Classic box that is not sealed and an empty `contentRef`/`sealNo 0` (B1–B3).

## Template hash (G2 §7) — `template.js`

The code region of a lock script is everything before the state tail. For the release shape it is **36,992 B** and ends with the `OP_RETURN` separator; the state tail is 101 B (more when a number needs more bytes).

- A continuation script is `code ‖ 00 ‖ push owner ‖ phase ‖ sealNo ‖ gen ‖ push contentRef ‖ price ‖ push sellerHash ‖ length LE32 ‖ version`. `template.js` locates the tail by parsing that layout for the known state and cross-checks the boundary against scryptlib's `codePart`.
- Identity literals (byte offsets in the lock script): `network` 117 (`OP_0`), `issuerId` 119, `collectionId` 152, **`boxId` 185** — `boxId` occurs exactly once in the code region. The constructor's genesis-state literals follow at 218–307 and are all zero.
- **Masked template hash** = SHA-256 of the code region with the `boxId` slot (bytes 185–216) zeroed. For this repo's fixture collection: `217be4836f5d40fc21d5771c13cfaacf0aefbe019dd3f1d02352713a3a31e831` (artifact md5 `db24a72ba5f80c5209fef6f5fddbb1bd`). It is a property of the compiled artifact plus `network`/`issuerId`/`collectionId`; the real collection gets its own value when it exists.
- Established from the bytes: another Box of the collection (other `boxId`, first owner, value and state) has a code region that differs **only inside the 32-byte `boxId` slot** and the same masked template hash; a Box of another collection differs only inside the three identity slots (95 of the 96 bytes here; one byte happens to coincide), and with all three slots zeroed both code regions hash to the same value. Every release-shape output of the suite shares one code region (SHA-256 `55955e934768368f47344a4e1f8cbb05f13c83857ee28220130edef4d17ec050`), including the `import` genesis.
- **The rule is a builder rule, not something Script can check.** Two other shapes carry the first owner's key ID in the code region and do not satisfy it: the deploy form, and an owner-literal continuation form that `lib.js` builds by script surgery (the deploy form's code with a state tail appended, what a builder that compiles the owner into the code would emit). **The contract spends both** (P0S, P7L): the state is read from the tail and the dead literal is never read. So a recogniser must compare the code region against the published masked template itself; it cannot infer it from the fact that a Box is spendable.
- **Finding that corrects slice 2b's README.** 2b stated that the code region is byte-identical in the deploy form and in every continuation. It is not: scryptlib zeroes the state literals of any instance restored from a genesis script (`fromHex`), so a continuation script built the 2b way already had a canonical-zero code region (2b's P6, unestablished), while the deploy form built from `new C(...)` carries the first owner's key ID. The two forms' code regions differ in exactly those 32 bytes.

## Numbers (local JS interpreter; fees are G3)

| Vector | Bytes |
|---|---|
| P0 deposit, deploy form — never funded | 37,181 |
| P6 deposit, release shape (canonical-zero, continuation form) | 37,262 |
| P16 `import` genesis | 37,262 |
| P1 `seal` | 100,055 |
| P2 `transfer`, sealed | 100,054 |
| P3 `open` | 100,055 |
| P4 `transfer`, opened | 100,054 |
| P8 `reseal` | 100,054 |
| P9 `transfer` after the reseal | 100,054 |
| P10 `list` (price 700) | 100,058 |
| P11 `claim` (no owner signature) | **74,688** |
| P12 `open` after the claim | 100,054 |
| P13 `withdraw` 250 of 1000 sats | 100,091 |
| P14 `addValue` 500 sats | 100,056 |
| P15 `delist` | 100,055 |
| P19 `transfer` from a listed Box (D22 clears the listing) | 100,055 |
| P20 `relist` by the new owner | 100,058 |
| P21 `claim` after the relist | 74,687 |
| P5 `seal` of a Box funded at 2^31 sats | 100,057 |

Compiled template 36,811 B. Box lock: deploy form 37,012 B, continuation form 37,093 B (37,094 B while `price > 0`). Box input on an owner move: unlocking script 62,716 B (778 pushes), locking script 37,093 B. Claim input: unlocking script 37,315 B (6 pushes).

Peak stack per protected input, measured for **every method** (`measure.js`, 18 vectors): `move` **855 items** — 778 witness pushes + 77 working items, altstack 0 — identical for all 17 measured owner-action vectors and at rule flags 853638 and policy flags 870366; 301,494 B at most, or 338,587 B including the 37,093 B transient inside one `OP_CAT`; reached inside the `OP_PUSH_TX` gadget (lock pc 3113). **GO**: headroom 95 items to the 950 threshold, 145 to the 1,000 limit. `claim` **83 items** (6 witness pushes + 77 working), 260,427 B: GO, headroom 867. The interpreter checks the 1,000 limit only after the script has run, so the GO rests on the measured peak.

Against slice 2b: 849 → 855 items, 85.7 kB → 100.0 kB per owner move, 29,952 → 37,093 B lock. The +6 items are the four new witness pushes of `move` (`newValue`, `amount`, `payHash160`, the public-method selector) and two working items.

## Vectors

**Positives 25/25**, all accepted at rule and policy flags with the successor state read back from the script: the lifecycle on one Box — deposit → seal → transfer → open → reseal → transfer → list → **claim by a buyer** → open → withdraw → addValue — plus delist, addValue while PACKED, import and its first move, the 2^31-sat seal, the deposit forms (P0, P0S, P6L, P7L), P7, and the D22 sequence transfer-from-listed → relist → claim (P19–P21).

**Negatives 78/78** (36 from 2b unchanged in meaning, 37 from slice 2c, 5 for D22), each failing at the named on-chain check:

- *Value rules* — withdraw while SEALED; `R > V − 1`; `R = 0`; `V' ≠ V − R`; exit amount off by one; exit to another hash160; addValue with a wrong delta, with delta 0, with a negative delta; a third, non-P2PKH output on addValue; value leaving while SEALED on a transfer (witness and output agree) and via the change output; zero-value Box.
- *Reseal* — while SEALED; empty manifest; a successor that keeps `sealNo` or the old manifest.
- *List / delist* — price 0; list or delist while PACKED; delist by a non-owner; a successor carrying another price than the witness.
- *D22 listing ends on move* — after transfer, open, open → reseal, addValue, or open → withdraw, a claim against the old listing is rejected at `claim-price` (N74–N78).
- *Claim* — no payout; wrong amount; another hash160 than `sellerHash`; while `price == 0` (unlisted, and again after a claim); a Box value change; price not reset after claim; `target32 == 0`; `target32 ==` the seller key; version-1 transaction; a listed but PACKED Box (constructed).
- *Selector confusion, both directions* — the claim selector `09` presented to the owner path (owner-signed over `09`, and by a non-owner with zero key material); an owner action byte (`02`) presented through the claim path with the payment included.
- *Former owner after claim* (and, from 2b, former owner after transfer, genesis owner, non-owner).
- *From 2b* — Lamport loop (LSB-first, wrong domain, stale or skipped `gen`, network mismatch, other outputs, unbound action / `target32` / role, corrupted element); key ID; header (`target32 == owner`, zero `target32`, tx version 1, unknown action bytes `00` and `0B`); `OP_PUSH_TX` (value, sighash type, `nVersion`, sequence, hash-type field); state machine (open twice, seal twice, transfer while PACKED, empty manifest, phase 3, `gen` 2^64−1); outputs rebuild; policy-only (CLEANSTACK, MINIMALDATA).

**How a rule check is named — the sabotage differential, 39/39.** A rule negative passes when the VM rejects it at the expected opcode. That opcode is not read off the script by hand: `compile.js --sabotage <id>` deletes exactly that assert, and the child run compares the two lock scripts, release and variant. The variant must be the release script minus one assert-shaped run of chunks, and the check opcode in that run is the opcode the negative must fail at in the release. So a name cannot drift from the code. (Executed-opcode traces cannot be compared for this: the spent script is inside the preimage, so the Lamport digest bits differ between release and variant.) All **27 rule checks are located** this way. The `listing-ends-on-move` transition variant instead removes the D22 state write; its child carries listings into the N74–N78 parents, accepts all five claims, and explicitly reports that there is no removed check to locate.

- *Rule* (24): with the assert deleted the valid chain still passes and the vector is accepted.
- *Binding* (7): a message field replaced by a constant; the valid chain is rejected at the Lamport loop (the binding is live) and the negative signed with that constant is accepted.
- *Transition* (4): a state write changed; the valid chain no longer passes either. `listing-ends-on-move` has no removed opcode to locate and accepts N74–N78 in the child.
- *Outputs rebuild* (2): the `hashOutputs` check of `move` / of `claim` replaced; the five / five rebuild negatives are accepted.
- *Owner binding* (1): any Lamport key accepted as owner.
- *Redundant rule* (1): `value-preserved`. The assert is located, but with it deleted the sealed-transfer vector is **still rejected, by the outputs rebuild**: a second, independent guard.

**Cross-language vectors 5/5.** `xlang/sign.py` is an independent Python implementation of the G1 signature, written from the specification with the standard library only (not a port of `lib.js`). It regenerates `xlang/vectors.json` (two disposable keys; five signatures), and `vectors.js` checks that a fresh run is byte-identical to the committed file, verifies the committed file with `sign.py` alone, and then verifies in the Script VM against the compiled contract that: a Python-made seal signature (gen 0) and transfer signature (gen 1) are **accepted** with the right successor state; and Python-made signatures over a stale `gen`, over other outputs, or issued for another action are rejected at the Lamport loop. The message inputs of each vector are checked to equal the rebuilt transaction's true inputs, preimage included.

## Decisions recorded by this slice

1. **`claim` is a separate public method** with no signature argument. A buyer must not need the seller's one-time signature, and the owner path must not be reachable with the claim selector: `move` rejects `09` before reading any key material, `claim` accepts only `09`. Cost: one more `OP_PUSH_TX` gadget in the lock (29,713 → 36,811 template bytes after D22). A claim is first-claim-wins and atomic: the payout and the key rotation are in one transaction.
2. **`V' == V` is kept twice** (assert and outputs rebuild). The second guard costs nothing worth removing and is why the `value-preserved` sabotage does not let a value-leaking transfer through.
3. **The partial-withdrawal rule of `reseal` is checker-side.** "New manifest = old minus exactly the withdrawn items" is a property of two manifests and the chain history; Script cannot check it. On chain a reseal only changes the hash (and bumps `sealNo`), so the reseal vector proves the hash change and the non-zero rule, nothing more. The checker (G4) must enforce the manifest relation.
4. **Canonical-zero constructor is the release genesis shape**, and the template rule is a builder rule (see above). A checker must compare the code region to the published masked template; it must not treat "spendable" as "official".
5. **D22 listing ownership.** The owner listed the exact state, not every later state. Every non-list move clears the listing, and the buyer alone can relist after a transfer. Once sold, there is no owner-controlled reversal: "Once it's sold, they cannot take it back."
6. **Generation overflow is a real on-chain rule, not a VM limit**: with the assert removed, a `gen` 2^64−1 Box advances and its successor carries `gen` 2^64, which the 8-byte `genLE8` of the message cannot encode.
7. **Bit order** (2b, unchanged): the big-endian reading is the release contract.

## What changed relative to slice 2b (both results kept)

- The artifact is new (two public methods, `price`/`sellerHash`): every size above replaces the 2b number; peak stack 849 → 855.
- **The vector chain now starts from the canonical-zero continuation deposit** (the release genesis shape). In 2b, P1–P4 spent the *deploy-form* Box. That path is kept as P0S (seal of the deploy form) so the contract is still shown to spend it, and 2b's P6/P7 (continuation deposit and its seal) are P6/P7 here.
- 2b's "unknown action byte 0x04" negative is now `0x0B`: `04` is `withdraw`.
- Negative names for rule checks come from the sabotage differential instead of a hand-maintained position list; structure names (Lamport bits, key ID, gadget, outputs rebuild) are positional as in 2b.
- The harness's fee change now balances the Box value change (a withdraw of the whole Box value would otherwise overspend).

## Deviations from the G2.md text

- State numbers are minimal Script pushes in the tail (the compiler's state serialization: `<length byte> <little-endian>`), not the fixed widths of the §2 table; the message uses `genLE8` as specified. `price` is not limited to 8 bytes on chain.
- The 2^31−1 launch limit on the Box value is **not enforced in Script** (P5 is accepted at 2^31 sats). It is enforced as wallet policy until widened deliberately.
- `import` carries `boxId`/`contentRef`/`sealNo`/`phase` in the state. The **Classic parent outpoint** named in D5 has no field in the §2 state and is **not carried**: the import genesis transaction itself is the on-chain link until the Classic `upgrade` transition (slice 5) binds it. If provenance must live on the QPS2 output it needs a state field (cost in every future Box output) or a CoA pointer — owner decision.
- `addValue`: on chain only `V' == V + delta` with a witnessed `delta ≥ 1` is checkable. The fee is not in the preimage, so how much the payer contributed beyond the fee is not observable; the payer input is an ordinary P2PKH input.
- `claim` has no witness and no role byte (the one-output template has role `00` only).
- `claim` also requires `target32 ≠` the current owner key (the seller's key), the rotation rule the owner actions carry. That is stricter than the G2.md `claim` row: a claim is a key rotation and installs a fresh key ID; a seller who buys back their own Box uses another key (vector N70).

## Not verified · not enforced · out of scope

- Not verified: BSV node execution (local JS interpreter only); relay and miner policy for a ~100 kB transaction with 37 kB and 63 kB pushes; more than one fee input and one change output; the real collection's template hash (the published value here is the fixture collection's).
- Not enforced on chain: the partial-withdrawal manifest rule (checker-side); the canonical-zero constructor (builder rule); a hand-built genesis output looks like a real Box, official identity is G2 §7 — this includes an `import`-shaped genesis, which a deposit's script cannot be told apart from — since slice 5 a genuine import is an output of a VAULT-0004 Classic `upgrade` transaction (`vault/classic/`), so the recogniser must look at the funding input, not only at the script; key reuse across a Box's history (only `target32 ≠ current owner` is checked); negative `sealNo`/`gen` in a crafted suffix (no transition accepts them).
- Not built: `downgrade` (0B — pending owner confirmation, G2 D6); the slot-bearing Quantum Case template (G2 §11). The Classic-side `upgrade` transition that spends the Classic box into this `import` output is slice 5 (`vault/classic/`, VAULT-0004); the Classic parent outpoint is still not carried in the QPS2 state.
