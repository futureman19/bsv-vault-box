# VAULT-0005: Quantum-Sealed Box (QPS2)
**Status:** DRAFT (local Script-VM verified; independent-engine and regtest-node verified — not deployed, not funded) · **Version:** 0.1.0 · **Date:** 2026-12-09
**Depends on:** VAULT-0001 (sealed vault boxes); post-Genesis BSV Script (OP_PUSH_TX covenant capability)
**Companion (same repo):** `vault/qps2/` — compiled artifact `artifacts/qps2box.json` (md5 `db24a72ba5f80c5209fef6f5fddbb1bd`), `lib.js` (VM boundary + builders), `vectors.js` (25 positives / 78 negatives), `measure.js`, `template.js`, `xlang/sign.py` (independent Python signer). Design source: `design/issue42/G2.md`. Verification: `design/issue42/node-check.md` and `vault/qps2-node-check/evidence/node-check-d22.json`.
**Supersedes (launch contract only):** VAULT-0001's single ECDSA owner key and its "re-sealing is impossible" rule.

> **Identifier note.** This is the QPS2 specification first drafted as "VAULT-0002" in `design/issue42/G2.md`. That number already belonged to `VAULT-0002-committee-release.md` (Committee Key-Release, 2026-10-26, a different design, which VAULT-0003 superseded for trustless products). The protocol lane flagged the collision on 2026-12-09; this specification is **VAULT-0005** from then on. Labels inside the pinned evidence under `vault/qps2-node-check/evidence/` still say VAULT-0002 for QPS2: the evidence is pinned by hash and is not edited; those labels mean this document.

---

## 1. Abstract

A Quantum-Sealed Box is a single BSV output locked by the QPS2 covenant whose owner authority is a **Lamport-256 one-time hash-based key**, not an elliptic-curve key. While sealed, no ECDSA key can move the Box: ownership rotates to a fresh one-time key on every transaction, and each move reveals exactly the key material its signature needs (which is why a key is single-use). The Box carries its identity (`boxId`), its phase, a numbered seal, a content commitment, and an optional BSV value and sale listing, all in one output that is spent whole and rebuilt on every move. The covenant enforces the state machine, the value rules and the trustless resale; the permanent record is the chain itself.

This is the premium launch tier (the 201 launch Boxes). The ordinary-key issuer/promo tier is VAULT-0004 (BoxSV Classic), which upgrades in place into this contract (§4 `import`, and VAULT-0004 `upgrade`).

## 2. Object and identity

A **Box** is **one output** (value ≥ 1 sat) locked by the QPS2 covenant, created by a genesis transaction (`deposit` or `import`) and **spent whole** on every move. Identity = `boxId` (a codePart constant) plus the genesis outpoint; history = the chain. Every Box transaction verifies **one Lamport signature** over the owner role's message and **rebuilds the complete output blob** so `hashOutputs` fixes the successor. The message role byte is always `0x00` for this template (reserved so the slot-bearing Quantum Case template can reuse the encoding with role `0x01`; §14).

## 3. State layout (byte-exact)

**codePart (immutable; compiled into the script).** In order:

| Field | Bytes | Value / meaning |
|---|---|---|
| `version` | 1 | `0x02` |
| `network` | 1 | `00` fixture · `01` testnet · `02` mainnet (fixture vectors use `00`) |
| `templateKind` | 1 | `00` one-output launch · `01` slot-bearing Quantum Case |
| `issuerId` | 32 | SHA-256 of the issuer tag (fixture: `sha256("boxsv42-g2-slice2b-issuer")`) |
| `collectionId` | 32 | SHA-256 of the collection tag (fixture: `sha256("boxsv42-g2-slice2b-collection")`) |
| `boxId` | 32 | genesis identifier, never a label (fixture: `sha256("boxsv42-g2-slice2b-box-0001")`) |
| OP_PUSH_TX gadget constants | — | the sighash-preimage gadget (offsets in §8) |

**@state suffix (mutable; rewritten by every Box transaction).** Logical fields (`G2.md` §2):

| Field | Bytes | Meaning |
|---|---|---|
| `owner` | 32 | Lamport key ID = SHA-256(all 512 public elements) |
| `phase` | 1 | `0` PACKED · `1` SEALED · `2` OPENED |
| `sealNo` | int (LE) | starts 0; +1 on every reseal |
| `gen` | int (LE) | +1 on every Box transaction; the message binds it |
| `contentRef` | 32 | SHA-256 of the canonical manifest of what is inside *this seal* |
| `price` | 8 LE | 0 = not for sale |
| `sellerHash` | 20 | hash160 of the seller's payout address while `price > 0` |

**On-wire continuation tail** (the sCrypt `@state` serialisation, from the end of the 36,992-byte code region; identical to the tail VAULT-0004 `upgrade` rebuilds): `00 | 0x20 <owner:32> | <phase:1> | <sealNo> | <gen> | 0x20 <contentRef:32> | <price> | 0x14 <sellerHash:20> | <state-length LE32> | 00`, where `0x20`/`0x14` are the push-length opcodes for the 32-/20-byte fields. The authoritative state is the suffix after the final `OP_RETURN`. **Successors are always built with `getNewStateScript` from the spent script, never from a fresh constructor** (a fresh constructor writes the deploy-form suffix → rejected, vector **N18**).

> `sealNo`/`gen` are sCrypt variable-length LE state integers, not fixed 4-byte fields: the seal-number encoding is proven at the boundaries 1, 127, 128, 255, 256, 32767, 32768, 2³²−1, 2³², 2⁶³−1 (VAULT-0004 vectors **B1–B10**, which carry `sealNo` into this contract). `G2.md` §2's "4 LE" is the nominal width; see §12.

## 4. Keys and message encoding (byte-exact; G1 contract, unchanged)

**Lamport-256.** A key = 256 ordered pairs of 32-byte secrets. Public element `i` = `SHA-256(secret)` for each of the 512 secrets (serialised `(i,0),(i,1)`). **Key ID = SHA-256(all 512 public elements concatenated)**. A signature reveals one secret per digest bit, **MSB first** (the big-endian Lamport bit order is the release encoding; the research harness's LSB-first order is rejected — vector **N01**).

**Message.**
```
M = SHA256( "BoxSV/QPS2" ‖ 0x00 ‖ network ‖ boxId32 ‖ genLE8 ‖ action ‖ role ‖ target32 ‖ D(preimage) )
D(x) = SHA256(SHA256(x))
```
- `"BoxSV/QPS2"` = the 10 raw ASCII bytes (`lib.js TAG`). The research domain `"QPS-01-BOXSV-V1-TESTNET"` is rejected (**N02**).
- `network` = 1 byte; a signature over `01` on a `00` Box is rejected (**N13**).
- `boxId32` = the codePart `boxId`.
- `genLE8` = the current `gen` as 8-byte LE; a signature over a stale (**N03**) or skipped (**N04**) generation is rejected.
- `action` = 1 byte (§6); a signature for one action presented to another is rejected (**N21**).
- `role` = `0x00`; a signature over role `01` is rejected (**N23**).
- `target32` = the **next owner's key ID** (zero on genesis/import). It is bound: a signature over a different target (**N22**), a zero target (**N14**), or `target == current owner` (key reuse, **N05**) is rejected.
- `preimage` = the legacy ALL|FORKID (`0x41`) sighash preimage ending `41000000`. Tampering any covered field is rejected: input value (**N09**), sighash type `01` instead of `41` (**N10**), inner nVersion (**N11**), sequence (**N12**), hash-type field `41000100` (**N35**); a signature issued for different outputs but presented with the true preimage is rejected (**N16**).

**Conformance.** The independent Python signer `vault/qps2/xlang/sign.py` (written from this section, not ported) reproduces accepted `seal`/`transfer` and rejected stale-gen / wrong-outputs / wrong-action vectors (5/5, `xlang/vectors.json`).

## 5. Covenant input verification

The single Box input verifies, in order: **OP_PUSH_TX preimage validity** · sighash type `0x41` · nVersion `02000000` (a version-1 tx with an otherwise valid signature is rejected, **N15**) · field lengths · `gen == state.gen` · **Lamport verification over M** · the rebuilt output blob ⇒ `hashOutputs`. The witness is ≈ 24,576 B of key material (8,192 B revealed secrets + 16,384 B public elements) + the preimage push + `target32` + the action selector. A corrupted signature element (**N26**) and a non-owner key (**N27**) are rejected.

## 6. Transitions (byte selectors; every claim tagged to its vectors)

| action | byte | phase before → after | signs | rules | proving vectors |
|---|---|---|---|---|---|
| `deposit` | `00` | — (genesis) → PACKED | issuer (ordinary key; no covenant input) | output `gen=0, sealNo=0, contentRef=0, price=0, owner=target32` | **P0** (deploy form), **P6** (continuation, canonical-zero), **P6L/P7L** (owner-literal shape — see §8) |
| `import` | `0A` | — (genesis from Classic) → carried | Classic owner via VAULT-0004 `upgrade` | carries `boxId/contentRef/sealNo`, phase mapped, `gen=0`, `owner=target32` | **P16**, **P17** (first QPS2 move) |
| `seal` | `01` | PACKED → SEALED | owner | `sealNo := 1`, `contentRef := manifest` | **P1, P7, P0S**; neg **N19** (seal twice), **N24/N32** (empty manifest) |
| `transfer` | `02` | SEALED/OPENED → unchanged | owner | `owner := target32`, `gen+1`; `price := 0`, `sellerHash := 0` | **P2, P4, P9, P17, P19**; neg **N06/N07** (former owner), **N20** (while PACKED), **N74** (claim after move without relist) |
| `open` | `03` | SEALED → OPENED | owner | seal #n broken publicly & irreversibly; `contentRef` unchanged until reseal; `price := 0`, `sellerHash := 0` | **P3, P12**; neg **N08** (open twice), **N75** (claim after move without relist) |
| `reseal` | `05` | OPENED → SEALED | owner | `sealNo+1`, `contentRef := new manifest`; `price := 0`, `sellerHash := 0` | **P8**; neg **N49** (while SEALED), **N50** (empty manifest), **N51** (sealNo not incremented), **N52** (old manifest kept), **N76** (claim after move without relist) |
| `addValue` | `06` | any → unchanged | owner **+ payer input(s)** | `V' = V + delta`, `delta ≥ 1`; payer P2PKH supplies `delta`+fee; `price := 0`, `sellerHash := 0` | **P14, P18**; neg **N43** (wrong delta), **N44** (delta 0), **N48** (negative delta), **N45** (extra output), **N72** (unknown phase), **N77** (claim after move without relist) |
| `withdraw` | `04` | OPENED → OPENED | owner | `V' = V − R`, `1 ≤ R ≤ V−1`, exact P2PKH exit of `R` to witnessed hash160; `price := 0`, `sellerHash := 0` | **P13**; neg **N37** (while SEALED), **N38** (R>V−1), **N39** (R=0), **N40** (V'≠V−R), **N41** (exit off-by-one), **N42** (wrong hash160), **N78** (claim after move without relist) |
| `list` | `07` | SEALED/OPENED → unchanged | owner | `price := P>0`, `sellerHash := hash160(payout)` | **P10, P20**; neg **N53** (price 0), **N54** (while PACKED), **N57** (successor price ≠ witness) |
| `delist` | `08` | SEALED/OPENED → unchanged | owner | `price := 0`, `sellerHash := 0` | **P15**; neg **N55** (non-owner), **N56** (while PACKED) |
| `claim` | `09` | SEALED/OPENED → unchanged | **no owner signature** | only while `price>0`; outputs contain a P2PKH of **exactly** `price` to `sellerHash`; `owner := claimant target32` (non-zero, ≠ current owner); `gen+1`; `price := 0`; `V' == V` | **P11, P21**; neg **N58** (no payout), **N59** (wrong amount), **N60** (wrong seller), **N61** (price 0), **N62** (claim twice), **N63** (value changed), **N64** (price not reset), **N69/N70** (bad target), **N71** (version 1), **N73** (listed-but-PACKED) |
| `downgrade` | `0B` | — | — | **Not built** (D6, owner decision 2026-12-08); selector `0x0B` rejected as unknown | neg **N31** |

**Listing ownership (D22, #51).** A listing exists only on the state whose owner listed it. Every non-`list` owner move clears `price` and `sellerHash`; a buyer never inherits a live listing. **P19–P21** prove transfer-from-listed → relist → buyer claim. **N74–N78** prove that `transfer`, `open`, `open → reseal`, `addValue`, and `open → withdraw` each end the old listing, so its former terms cannot be claimed. Once sold, the successor belongs to the buyer and carries no seller-controlled return path. The owner's reason for the rule is: **"No. Once it's sold, they cannot take it back."**

**Selector separation.** `claim` is a distinct public method with no witness and no role byte, so it cannot be confused with an owner-signed action: an owner action presented through the claim path (**N67**), and `claim` presented through the owner path both as a plain rotation (**N65**) and by a non-owner (**N66**), are rejected. Unknown action byte `0x00` as an owner action (**N30**) and any unknown selector are rejected.

**Key rotation.** Every Box transaction rotates the key (`target32 ≠ current`, non-zero) — **N05, N14**. After a claim, the former seller cannot sign (**N68**).

## 7. Value rules

- `V` is read from the preimage (`value`, 8 B LE) and the rebuilt output. Arithmetic uses sCrypt `int` ⇒ **launch limit 2³¹−1 sats** (≈ 21.47 BSV); the 8-byte wire encoding is kept for a later widening. The 2³¹−1 cap is **not enforced in Script** (a Box funded at 2³¹ sats is accepted, vector **P5**) and is **wallet policy** until deliberately widened (§12).
- `V ≥ 1` in every continuation; a zero-value Box output is rejected (**N36**). Identity sits in `boxId`, so value changes never touch identity.
- `addValue`: `V' == V + delta`, `delta ≥ 1`; other inputs minus outputs = fee; no output beyond the Box and fee-change (**N43–N45, N48**).
- `withdraw`: OPENED only; `V' == V − R`; exit P2PKH exactly `R` to the witnessed hash160; `V' ≥ 1` (**N37–N42**).
- `claim`: `price > 0`; payout exactly `price` to `sellerHash`; `V' == V` (**N58–N63**).
- Value may not leave while SEALED: a sealed transfer with `V' = V−1` (**N46**) or paying 1 sat of the Box into change (**N47**) is rejected; the outputs-rebuild is a second guard. Box value not preserved on a move is rejected (**N17**).
- Fees are paid by the owner's ordinary P2PKH inputs, never deducted from `V`. Ordinal sat-ordering for a value-carrying output is **unverified** (G3).

## 8. Official identity, template rule, and Certificate of Authenticity

**Template rule (slice 2c, closed for the compiled artifact).** The compiled code region embeds the constructor pushes as literals at fixed offsets, so the recogniser masks the `boxId` slot before hashing. `vault/qps2/template.js`: release code region **36,992 B**; offsets `network` **117**, `issuerId` **119**, `collectionId` **152**, `boxId` **185** (one occurrence); **masked template hash `217be4836f5d40fc21d5771c13cfaacf0aefbe019dd3f1d02352713a3a31e831`** for the fixture `issuerId`/`collectionId` (artifact md5 `db24a72ba5f80c5209fef6f5fddbb1bd`). A Box is **official** iff its code region equals the published masked template **and** `issuerId` equals the BoxSV issuer.

**Canonical-zero is a builder rule, not Script-enforced.** Official deposits are built from a canonical-zero constructor (zero genesis-state literals). The contract *also* spends the deploy form (**P0/P0S**) and an owner-literal continuation shape (**P6L/P7L**, the dead literal is never read) — so only canonical-zero deposits count as official; the recogniser enforces this off-chain (§12).

**Certificate of Authenticity (CoA).** A standard 1Sat ordinal (pointer): a 1-sat output `OP_0 OP_IF "ord" OP_1 "application/json" OP_0 <canonical JSON> OP_ENDIF <P2PKH lock>` plus a MAP `OP_RETURN`. JSON: `{ "app":"boxsv", "type":"coa", "v":1, "collection":{"id","name","size"}, "number":n, "box":{"id","genesis":txid,"page","check","upgradedFrom"?}, "issuer":{"alg","pubkey","sig"} }`, issuer-signed over the canonical JSON. The card is a reference — selling it does not sell the Box.

## 9. Sizes and limits (byte-exact; local JS interpreter, Box = 1000 sats, fees not modelled)

Compiled template **36,811 B**; deploy lock **37,012 B**; continuation lock **37,093 B**; listed continuation lock **37,094 B**. Transactions: deploy **37,181 B**; continuation deposit **37,262 B**; seal **100,055 B**; transfer **100,054 B** (from listed **100,055 B**); open **100,055 B**; reseal **100,054 B**; list **100,058 B**; relist after move **100,058 B**; claim **74,688 B** (after relist **74,687 B**); withdraw **100,091 B**; addValue **100,056 B**; delist **100,055 B**; `import` genesis **37,262 B**. Box input on an owner move: unlocking **62,716 B** + locking **37,093 B**; claim unlocking **37,315 B**.

**Peak stack: 855 items** on `move` (identical on all 20 measured owner-action vectors) and **83** on `claim`, at rule flags `853638` and policy flags `870366` (headroom 95 to the 950 GO threshold). The 1,000-item limit is **pre-Genesis only**; post-Genesis there is no item-count cap (a byte budget applies). **Verified on a real node for the earlier 37,085-B build** (Bitcoin SV 1.2.3 regtest, `node-check.md`): a real funded `seal` (100,043 B, 62,712 B unlocking in 778 chunks, 37,085 B output) was accepted to the mempool **and mined**; 100,001-, 1,001- and 999-item spends all accepted post-Genesis; a **1-sat** Box output is **not** dust (v1.2.3 hardcodes the dust floor to 1 sat/output). The local interpreter checks the 1,000-item cap only after the script ends, so the GO rests on the measured peak **and** the live-node probes.

## 10. Witness dependency

1. **Permanent record = the chain.** A key is used iff its Box output was spent; a spent Lamport key is revealed in the spending input. Any verifier derives the full history from public data.
2. **What needs more than the chain:** only the confirmation window, and two devices holding the *same current key*. Wallet rules before signing: Box output unspent at ≥ 6 confirmations · no conflicting spend in the mempool · the key ID reserved in the local durable ledger **before** the secret is opened · exact signed bytes archived before release · a reservation without bytes = key burned, quarantine, never re-sign.
3. **Witness = optional, pinned, portable** (`reserve(keyId, intentId) → grant|deny` over an authenticated append-only history; MIT verifier). 0 witnesses = **single-device mode** (labelled); 1+ pinned witnesses = every configured witness must grant or the wallet refuses (fail closed). Outage: moves wait; permanent shutdown: remove the pin, fall back to single-device after a confirmed-unspent check — nothing is locked forever by a witness.
4. **Honest limit:** a stolen device racing the rightful owner during the restore window is resolved by the chain, as with any double-spend. Stated to the buyer at purchase.

## 11. Security claims → vector map

| Claim | Vectors |
|---|---|
| Ownership rotates every move; reused/zero/foreign key rejected | N05, N14, N27, N68 |
| Former owner loses authority after transfer/claim | N06, N07, N68 |
| Generation is bound and strictly advances | N03, N04, N25, N34 |
| Message binds network, boxId, action, role, target | N13, N21, N22, N23 |
| Lamport bit order and domain are the release encoding | N01, N02, N26 |
| Sighash (ALL\|FORKID) covers the whole tx; gadget agrees | N09–N12, N16, N35; real funded move accepted+mined (`node-check.md`) |
| Tx version pinned to 2 | N15, N71 |
| Successor must be `getNewStateScript`, not a fresh constructor | N18, N25 |
| Phase machine (no double-open/seal, gated actions) | N08, N19, N20, N37, N49, N54, N56, N73 |
| Value conservation; no value leaves while SEALED | N17, N36, N38–N48 |
| Trustless resale pays the exact price to the exact seller | N58–N64 |
| Claim path cannot be confused with the owner path | N65, N66, N67 |
| `downgrade` does not exist | N31 |
| Policy gates (CLEANSTACK, MINIMALDATA) | N28, N29 |
| Independent engine agreement (all of the above) | 103/103 QPS2 vectors, `@bsv/sdk` 4.2.2 (`node-check-d22.json`) |

## 12. Disagreements with earlier documents (code wins)

1. **VAULT-0002 identifier collision - resolved 2026-12-09.** This QPS2 spec and `VAULT-0002-committee-release.md` (committee key-release) shared the number; they are different designs. This specification is renumbered **VAULT-0005**; the compiled QPS2 contract is unchanged.
2. **`sealNo`/`gen` width.** `G2.md` §2 lists "4 LE"; the compiled sCrypt `@state` uses variable-length LE (boundary vectors B1–B10 carry `sealNo` to 2⁶³−1). Code wins: variable-length LE.
3. **2³¹−1 value cap.** Stated as a launch limit in `G2.md` §5 but **not enforced in Script** (P5 accepts 2³¹ sats). It is wallet policy, not a contract guarantee.
4. **Canonical-zero constructor.** A **builder rule**, not Script-enforced — the contract also spends the deploy form and an owner-literal shape (P0/P0S/P6L/P7L). Officiality is decided off-chain by the masked-template recogniser.
5. **Reseal partial-withdrawal rule** (new manifest = previous minus exactly the withdrawn items) is **checker-side**, not on chain.
6. **`addValue`** enforces only `V' == V + delta` (`delta ≥ 1`); the payer's contribution beyond the fee is not observable on chain.
7. **`claim`** carries no witness and no role byte.
8. **`downgrade`** is not built (D6); selector `0x0B` is rejected.
9. **`import`** carries no Classic-parent-outpoint state field; the on-chain link is the upgrade transaction itself, and the issuing CoA records the provenance.

## 13. G4 reviewer checklist (what to check, how to reproduce)

1. **Reproduce the artifact.** From `vault/` with the native `scryptc` 1.20.0 present, the transpiler+`compileContract` route reproduces `vault/qps2/artifacts/qps2box.json` byte-identically; assert md5 `db24a72ba5f80c5209fef6f5fddbb1bd`.
2. **Re-run the vectors.** `cd vault/qps2 && node vectors.js` → 25 positives, 78 negatives with asserted causes, rule-check locations 27/27, sabotage differential 39/39, alternatives 1/1, cross-language 5/5, builders 3/3. Each negative must fail **at the named on-chain check** (the located opcode), not merely fail.
3. **Sabotage differential.** For each of the 38 assert-removal rules, `node compile.js --sabotage <id>` reverts exactly one assert; the child run must show the variant is the release script minus that assert and that the reverted rule's vector then passes. The transition variant `listing-ends-on-move` instead removes the D22 state write: its child run accepts N74–N78 with the listing carried into their parents, and reports that a state write has no removed opcode to locate. A rule is "enforced" only if its release negative fails at the named check.
4. **Independent engine.** Re-run `@bsv/sdk` 4.2.2 `Spend` per input over a fresh dump (`QPS2_DUMP=<file> node vectors.js`) at rule flags `853638` and policy flags `870366`; expect 103/103 agreement (`vault/qps2-node-check/evidence/engine/qps2-sdk-d22.json`).
5. **Stack measurement.** `node measure.js` → peak 855 on `move`, 83 on `claim`, of 1,000 (GO ≤ 950), identical at both flag sets.
6. **Template rule.** Confirm `template.js` offsets (network 117, issuerId 119, collectionId 152, boxId 185), code region 36,992 B and masked hash `217be483…e831`; confirm the recogniser masks only the `boxId` slot.
7. **Live-node limits** (`node-check.md`): real funded seal accepted+mined on Bitcoin SV 1.2.3; 100,001-item spend accepted post-Genesis; 1-sat Box output not dust. Reproduce on a disposable regtest node (no real value).
8. **Message encoding.** Cross-check `lib.js digestM` and `xlang/sign.py` against §4 byte-for-byte (tag, `0x00`, network, boxId32, genLE8, action, role, target32, `SHA256(SHA256(preimage))`, MSB-first reveal).

## 14. Graduation and out of scope

**Graduation (Draft → Stable):** (1) compile the launch collection's real constants into the template and the Classic pin (today's are the network-`00` fixture); (2) G3 full lifecycle on testnet; (3) independent cryptographer review of the Lamport construction and message encoding; (4) owner-approved mainnet canary.

**Out of scope / unverified:** relay and miner policy on a public network (regtest ≠ mainnet miner policy); native node verification *time*; ordinal sat-ordering for value-carrying outputs; the slot-bearing **Quantum Case** two-output template (role `0x01`, `place`/`withdrawItem`, measured peak 865 — reserved, post-launch); SLH-DSA (NO-GO); fiat; mobile. **Local Script-VM + one regtest node are correctness/limits evidence, not an independent security audit.** Nothing here authorises funding, deployment or sale.
