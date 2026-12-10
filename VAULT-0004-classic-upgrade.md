# VAULT-0004: BoxSV Classic — the VAULT-0001 lifecycle plus in-place `upgrade` to QPS2
**Status:** DRAFT (local Script-VM verified; independent-engine verified — not deployed, not funded) · **Version:** 0.1.0 · **Date:** 2026-12-09
**Depends on:** VAULT-0001 (sealed vault boxes); VAULT-0005 Quantum-Sealed Box (the `upgrade` target)
**Companion (same repo):** `vault/classic/` — compiled artifact `artifacts/vault-classic.json` (md5 `c679820b67bbe2b3aef128dcc2df8ba9`), `lib.js`, `vectors.js` (22 positives / 54 negatives), `measure.js`, `compile.js`; source `vault/src/contracts/vault-classic.ts`. Uses `vault/qps2/` (release artifact md5 `db24a72ba5f80c5209fef6f5fddbb1bd`, `evidence/qps2-template.json` pinned layout, `lib.js`). Design source: `design/issue42/G2.md` §8 (slice 5). Verification: `vault/qps2-node-check/evidence/node-check-d22.json`.

---

## 1. Abstract

BoxSV Classic is the issuer/promo tier: an **ordinary ECDSA owner key** (VAULT-0001 semantics) at scale, with one addition — an owner-signed **`upgrade`** transition that spends the Classic box into a single **VAULT-0005 Quantum-Sealed** output, in place, in one transaction, keeping `boxId`/`contentRef`/`sealNo` and the seal's phase. Classic boxes are upgrade-capable **from their first mint**: the QPS2 layout is pinned in the Classic state at mint, and a wrong pin can never be repaired (fail closed). The deployed VAULT-0001 contract is **not** touched — its boxes can never be upgraded in place; VAULT-0004 is a separate contract class.

## 2. Contract structure (byte-exact)

**Constructor constants (compiled into the code region):** `issuerId`, `collectionId`, `boxId`, `contentRef` (the immutable content commitment of VAULT-0001).

**State suffix (rewritten by every Classic transaction):**

| Field | Bytes | Meaning |
|---|---|---|
| `boxState` | 1 | `0` SEALED · `1` OPENED (VAULT-0001 naming) |
| `sealNo` | int (LE) | set at mint; preserved by every transition |
| `qpsTemplateHash` | 32 | the masked QPS2 template hash, **set at mint, immutable** (§5) |
| `owner` | 33 | ordinary ECDSA public key (compressed) |

Canonical-zero constructor state (the release/deposit shape): `{ boxState:0, sealNo:0, qpsTemplateHash:0…0 (32), owner:0…0 (33) }`. Compiled template **9,775 B**; Classic lock, continuation form **10,046 B** (codePart 9,969 + state tail 77); deploy form **9,983 B** (never funded).

## 3. Methods

The public-method selector is the **last** unlocking item.

| Method | Selector | Allowed in | State written | Value rule | Proving vectors |
|---|---|---|---|---|---|
| `transfer` | `OP_0` | SEALED or OPENED | `owner := nextOwner` | Box value carried whole | **P2, P4, P12**; neg **L01, L03, L07, L08, L09, L12, L13** |
| `open` | `OP_1` | SEALED | `boxState := OPENED` (irreversible) | Box value carried whole | **P3**; neg **L02, L04, L05, L06, L10, L11, L13** |
| `upgrade` | `OP_2` | SEALED or OPENED | spends into **one** QPS2 output | Box value carried whole | **P5, P7, B1–B10**; neg **U01–U38** |

`transfer` and `open` are VAULT-0001's, with one addition: `boxState ∈ {SEALED, OPENED}` is asserted on `transfer` too (fail closed; **L12**). There is **no `withdraw`** — VAULT-0001 as this repo implements it has none, so the value stays with the box. In every method the outputs are rebuilt on chain (`buildStateOutput` / the witnessed QPS2 script + the declared change) and compared with `hashOutputs`: **one Box output of the whole value, nothing else but the fee change** — which is what preserves `sealNo`, `qpsTemplateHash` and `contentRef` through a transfer, and forbids a reseal (**L06**), a fan-out (**L11**) and a second output (**L09, L10, U30–U33**). An unknown selector `3` is rejected (**U41**); selector confusion both ways is rejected (**U34, U35, L13**).

## 4. The `upgrade(sig, qpsScript, qpsOwner)` transition

The QPS2 lock script is a **witness item** (`qpsScript`) — it cannot be built in Script (37 KB), so it is witnessed and **pinned byte-for-byte** by five checks:

1. **Template pin** — `SHA-256(code region with the boxId slot zeroed) == this.qpsTemplateHash` (the masked template hash of VAULT-0005 §8, as `vault/qps2/template.js` defines it). Wrong pin (**U01**); one flipped code byte (**U02**).
2. **Identity literals** — the `issuerId`, `collectionId`, `boxId` literals of the code region equal this box's own. boxId mismatch (**U03**); issuer mismatch (**U04** mis-pinned, **U05** right-pin second guard); collection mismatch (**U06**, **U07**).
3. **Official-Box rule** — the canonical-zero genesis literals are present at their offsets. Non-canonical (owner-literal) genesis literals rejected (**U08** mis-pinned, **U09** right-pin second guard).
4. **State tail rebuilt** — continuation form, exact length; `owner == qpsOwner` (**U14**), phase mapping (§4.1), `sealNo == this.sealNo` (**U17**), `gen 0` (**U19**), `contentRef == this.contentRef` (**U18**), `price 0` / `sellerHash 0` (**U20, U21**), the format byte (**U22**) and the state-length field (**U23**). Deploy form (**U11**), truncated (**U12**) and extended (**U13**) scripts are rejected by the length rule; zero QPS2 owner key ID is rejected (**U10**).
5. **The Classic box itself** — `boxState ∈ {SEALED, OPENED}` (**U26**), `sealNo ≥ 1` (**U24**), `contentRef ≠ 0` (**U25**); `qpsOwner ≠ 0` (nobody could ever spend a Box owned by the zero key ID; **U10**).

Owner signature: another key (**U27**), empty (**U28**), and former owner after transfer (**U29**) are rejected. Preimage tampering: input value (**U36**), sighash type (**U37**), nVersion (**U38**). Policy gates: surplus stack item → CLEANSTACK (**U39**, reject-policy), non-minimal push → MINIMALDATA (**U40**, reject-policy). **Nothing in the successor is free to differ** from what the Classic state plus the witnessed key ID determines.

### 4.1 Phase mapping (the only state translation)

`QPS2.phase = Classic.boxState + 1`: Classic SEALED (`0`) → QPS2 SEALED (`1`); Classic OPENED (`1`) → QPS2 OPENED (`2`). Asserted against the rebuilt tail — an OPENED box upgraded with a SEALED tail (**U15**) and a SEALED box upgraded with an OPENED tail (**U16**) are rejected. `sealNo` and `contentRef` are carried unchanged; `gen 0`; `price 0`; `sellerHash 0`; `owner = qpsOwner`.

## 5. Template pinning

`qpsTemplateHash` lives in the **Classic state**, not in the code: it is fixed at Classic **mint** and **no transition rewrites it** (the outputs rebuild it byte-for-byte; a transfer that rewrites the pin is rejected, **L07**). The Classic code region does not depend on the QPS2 build. The pin is per `network` / `issuerId` / `collectionId` / QPS2-template-build; boxes of another issuer or collection share none of it (their identity literals differ). **A Classic box minted with a wrong pin can never be upgraded** — no transition repairs a pin (**U01**). Minting must write the real collection's masked template hash into the Classic state; the vectors use the QPS2 **fixture** collection (network `00`), so no real collection's pin is committed yet (§12).

## 6. The QPS2 layout the pin rests on (three sources must agree)

`vault/classic/lib.js layoutFacts()` re-derives the QPS2 layout from a real `vault/qps2/lib.js` output and compares it with `vault/qps2/evidence/qps2-template.json` and the constants compiled into `vault-classic.ts` — **18 facts**: code region **36,992 B** ending in `OP_RETURN`; offsets `network` **117**, `issuerId` **119**, `collectionId` **152**, `boxId` **185** (the one boxId slot, occurring exactly once); canonical-zero genesis literals **217–307**; continuation tail from **36,992**: `00 | 0x20 owner | phase | sealNo | gen | 0x20 contentRef | price | 0x14 sellerHash | state-length LE32 | 00`. For the fixture collection the masked template hash is **`217be4836f5d40fc21d5771c13cfaacf0aefbe019dd3f1d02352713a3a31e831`**. The layout facts fail closed on a mismatch (**L07**, harness guards 8/8).

## 7. Sizes and limits (byte-exact; local JS interpreter, Box = 1000 sats, fees not modelled)

| Item | Bytes |
|---|---|
| Compiled template | 9,775 |
| Classic lock, deploy form (never funded) | 9,983 |
| Classic lock, continuation form (codePart 9,969 + tail 77) | 10,046 |
| Mint transaction (release shape) | 10,214 |
| `transfer` transaction (unlock 10,340 in 6 pushes) | 20,632 |
| `open` transaction (unlock 10,305 in 5 pushes) | 20,597 |
| `upgrade`, Classic SEALED (unlock 47,435 in 7 pushes; QPS2 output 37,093) | **84,773** |
| `upgrade`, Classic OPENED | 84,773 |
| `upgrade`, `sealNo` 2⁶³−1 | 84,793 |
| QPS2 `transfer` of the upgraded Box (D22 QPS2 contract) | 100,055 |

Classic input sizes: `transfer` 20,386 B, `open` 20,351 B, `upgrade` 57,481 B. **Peak stack** per protected input (stack + altstack, limit 1,000, GO ≤ 950, identical at rule flags `853638` and policy flags `870366`): **`transfer` 83, `open` 82, `upgrade` 84 → GO** (the upgrade peak is the same for every `sealNo` length). The QPS2 `move` on an upgraded Box measures **855** (as `vault/qps2/measure.js`). G2 D5 estimated the import at ≈ 50 KB; **measured 84.8 KB** with the 36.8 KB QPS2 compiled template.

## 8. Cross-contract lifecycle (one Box, all accepted)

The QPS2 moves are built by `vault/qps2/lib.js spend()` against the **upgrade transaction** as parent, using the **unchanged** QPS2 release artifact:

- `Classic mint → transfer → upgrade (SEALED) → QPS2 transfer → QPS2 open → QPS2 reseal (sealNo 3 → 4)` — **P1, P2, P5, P6, P9, P10**.
- `Classic mint → transfer → open → transfer → upgrade (OPENED) → QPS2 transfer` — **P3, P4, P7, P8**.
- `sealNo` encoding boundaries 1, 127, 128, 255, 256, 32767, 32768, 2³²−1, 2³², 2⁶³−1 — **B1–B10**, each checked against scryptlib's own serialisation.

This proves the upgrade hands off to QPS2 correctly: the upgraded Box's first QPS2 move (`gen 0 → 1`) is accepted by the QPS2 contract with no edit to that contract.

## 9. Security claims → vector map

| Claim | Vectors |
|---|---|
| Only the current owner transfers/opens/upgrades | L01, L02, L03, L04, U27, U29 |
| Open is irreversible; no reseal via tampered transfer | L05, L06 |
| `sealNo`, `qpsTemplateHash`, `contentRef` preserved through transfer | L07, L08 |
| Value conserved; one Box output + fee change only | L09, L10, L11, U30, U31, U32, U33 |
| Upgrade target is pinned to the exact QPS2 template | U01, U02 |
| Upgrade carries this box's identity (issuer/collection/boxId) | U03, U04, U05, U06, U07 |
| Upgrade output is canonical-zero, continuation form, exact length | U08, U09, U11, U12, U13, U22, U23 |
| Upgrade state tail fully determined (owner, phase, sealNo, gen, contentRef, unlisted) | U10, U14, U15, U16, U17, U18, U19, U20, U21 |
| Classic box must be sealed/opened with a real commitment and sealNo ≥ 1 | U24, U25, U26 |
| Sighash (ALL\|FORKID) covers the upgrade tx | U36, U37, U38 |
| Selector separation; unknown selector rejected | U34, U35, U41, L13 |
| Policy gates (CLEANSTACK, MINIMALDATA) | U39, U40 |
| Upgrade hands off to the current QPS2 contract | P5–P10 (cross-contract), B1–B10 |
| Independent engine agreement (all of the above) | 76/76 Classic vectors, `@bsv/sdk` 4.2.2 (`node-check-d22.json`) |

## 10. Decisions recorded / disagreements with earlier documents (code wins)

1. **A new contract, not an edit.** Deployed VAULT-0001 boxes are final; VAULT-0004 is the upgrade-capable Classic tier.
2. **The pin is state, set at mint, immutable by every transition.** A new QPS2 template build means new Classic boxes with the new pin; existing boxes keep theirs.
3. **The QPS2 script is checked, not constructed.** The 37 KB code region is witnessed and pinned by hash + identity literals + the canonical-zero block; the state tail (which depends on the Classic state) is rebuilt and compared literally.
4. **Phase mapping is the only state translation** (`boxState + 1`, asserted against the tail); `sealNo`/`contentRef` carried; `gen 0`.
5. **`vault/qps2/lib.js` is required unchanged** — its VM boundary, fixtures, builders and sabotage locator are used as-is; a change there fails this suite.
6. **A zero QPS2 key ID is refused** although tail equality alone would accept it.
7. **VAULT-0004 identifier.** This is the first standalone VAULT-0004 spec; `G2.md` §8 noted "there is no standalone VAULT-0004 spec document yet" — this document closes that.

## 11. G4 reviewer checklist (what to check, how to reproduce)

1. **Reproduce the artifact.** `cd vault/classic && node compile.js` → `vault-classic.json` (templateBytes 9775, placeholders 8, compiler 1.20.0); assert md5 `c679820b67bbe2b3aef128dcc2df8ba9`. **Do not** run `npm run compile`/`npm test` in `vault/` (they rewrite the deployed `vault/artifacts/vault.json`).
2. **Re-run the vectors.** `node vectors.js` → 22 positives, 54/54 negatives with asserted causes, rule checks located 17/17, sabotage 23/23, layout 18/18, harness 8/8.
3. **Sabotage differential.** `node compile.js --sabotage <id>` for each of the 17 on-chain rules + 6 signature/output replacements; the child run shows the variant is the release script minus exactly that assert and that its vectors then pass.
4. **Second guards.** Confirm that with the right pin a foreign-issuer/foreign-collection/owner-literal output is still rejected when its identity rule alone is deleted (template hash catches it), and that the deploy form / truncated / extended / listed Box is still rejected when the length rule alone is deleted (tail rebuild catches it).
5. **Independent engine.** Re-run `@bsv/sdk` 4.2.2 over a fresh dump (`CLASSIC_DUMP=<file> node vectors.js`) at flags `853638`/`870366`; expect 76/76 agreement (`evidence/engine/classic-sdk-d22.json`).
6. **Stack measurement.** `node measure.js` → transfer 83, open 82, upgrade 84 of 1,000 (GO ≤ 950).
7. **Layout facts.** Confirm `layoutFacts()` 18/18 against `vault/qps2/evidence/qps2-template.json` and `vault-classic.ts` (offsets 117/119/152/185; tail from 36,992; masked hash `217be483…e831`).
8. **Cross-contract.** Confirm the QPS2 moves in P5–P10 are built against the D22 QPS2 release artifact (md5 `db24a72b…bb1bd`).

## 12. Not verified · not enforced · out of scope

- **Local verification is the JS Script interpreter**, not native node consensus; the 1,000-item limit is checked after the script ends, so the GO rests on the measured peak (83/82/84). The independent `@bsv/sdk` engine and a Bitcoin SV 1.2.3 regtest node corroborate the QPS2 side (`node-check.md`); the Classic `upgrade`'s 37,093-B witness push and output are the same class as the QPS2 move's, which the node accepted and mined for the earlier 37,085-B build.
- **Relay and miner policy** for the upgrade transaction (a 37,093-B witness push and output script) on a public network is **unverified** (regtest ≠ mainnet miner policy).
- **Not deployed. No real collection's masked template hash is pinned:** the vectors use the QPS2 fixture collection. Minting must write the real value into the Classic state at mint; a wrong value is unrepairable (fail closed). This is the first G3 prerequisite.
- **The Classic parent outpoint is not carried** into the QPS2 state; the on-chain link is the upgrade transaction itself (VAULT-0005 §6 `import`).
- **The layout is pinned to one QPS2 build.** A recompiled QPS2 template (other code length or offsets) needs this contract recompiled and new Classic boxes; the layout facts fail closed on a mismatch.
- **The fee change is the VAULT-0001 idiom:** its amount and address are witnessed and must match the rebuilt outputs; the contract does not tie them to the fee payer (whose own P2PKH signature covers its coin). One fee input and one change output are exercised.
- **Not built:** the mint tool that writes the pin, the Classic recogniser, the wallet/checker side of an upgrade (later slices); `downgrade` (VAULT-0005 §12, D6 — not built). Nothing here authorises funding, deployment or sale.
