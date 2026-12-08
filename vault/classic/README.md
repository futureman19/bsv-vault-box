# VAULT-0004 — BoxSV Classic: the VAULT-0001 lifecycle plus the `upgrade` transition (G2 slice 5)

`vault/src/contracts/vault-classic.ts` → `vault/classic/artifacts/vault-classic.json` (+ `.scrypt`), compiled offline by `vault/classic/compile.js` through the scrypt-ts transpiler 1.2.29 and the native `scryptc` 1.20.0 (scrypt-ts 1.4.5, scryptlib 2.2.6). Every transaction below is verified with the local JS Script interpreter of scryptlib, the same VM, flags and discipline as `vault/qps2/` (rule flags 853638, policy flags 870366). **Local VM vectors only: nothing is deployed, funded or broadcast.** The deployed VAULT-0001 (`vault/src/contracts/vault.ts`, `vault/artifacts/vault.json`) is not touched: its boxes can never be upgraded in place (G2 D5). Classic boxes become upgrade-capable from their first mint under this contract.

Slice 5 adds one transition to the Classic lifecycle: `upgrade`, owner-signed, in either state a transfer is allowed in. It spends the Classic box into ONE output locked by the QPS2 covenant in continuation form — the output `vault/qps2/lib.js importGenesis` builds — with `issuerId`/`collectionId`/`boxId`/`contentRef`/`sealNo` carried, the phase mapped (Classic SEALED → QPS2 SEALED, Classic OPENED → QPS2 OPENED), `gen 0`, `price 0`, `sellerHash 0`, and `owner` = a QPS2 Lamport key ID from the witness. The QPS2 contract then spends that output (G2 §4 `import`).

## Run (from `vault/classic/`)

Prerequisites: `npm ci` in `vault/` and the native compiler at `vault/node_modules/scryptlib/compiler/scryptc/win32/scryptc.exe` (as for `vault/qps2/`); `vault/qps2/` in the tree — its release artifact, `evidence/qps2-template.json` (the pinned layout) and `lib.js` (the VM boundary and the cross-contract builders) are used unchanged. **Do not run `npm run compile` or `npm test` in `vault/` for this contract:** they run scrypt-cli and rewrite the deployed `vault/artifacts/vault.json`. The classic compiler compiles exactly one file and writes only inside `vault/classic/`.

```
node compile.js    # COMPILE OK -> classic/artifacts/vault-classic.json  templateBytes 9775  placeholders 8  compiler 1.20.0+commit.693498a ... abi transfer,open,upgrade,  netCalls 0
node vectors.js    # SUMMARY positives 22/22 negatives 54/54 ruleChecksLocated 17/17 sabotage 23/23 layout 18/18 harness 8/8 ... -> VAULT-0004 VECTORS PASS   (~2.5 min)
node measure.js    # ...VaultClassic.transfer peak stack 83/1000 -> GO; open 82/1000 -> GO; upgrade 84/1000 -> GO -> VAULT-0004 MEASUREMENT PASS
```

- `node vectors.js --fast` skips the 23 variant compiles (positives, negatives, layout facts, harness guards; ~10 s) and writes `evidence/vault-classic-vectors.fast.json` (git-ignored): the committed evidence is always from a full run. A rule check is then located from the last full run's evidence when the artifact is unchanged.
- `node compile.js --sabotage <id>` writes `artifacts/sabotage/<id>/vault-classic.json`: exactly one named assert reverted (list: the `SABOTAGE` table in `compile.js`).
- Evidence: `evidence/vault-classic-vectors.json` (every vector with its transaction hash, size, failing opcode and located check), `evidence/vault-classic-stack.json`. `artifacts/sabotage/` and `.variants/` are git-ignored and rebuilt by every full `vectors.js` run.

**Why a self-contained `vault/classic/` and not the existing mocha runner.** `vault/package.json` wires `pretest` to `npm run compile` (scrypt-cli over all of `src/contracts`), which would emit this contract next to the deployed one and rewrite `artifacts/vault.json`; `tests/vault.test.ts` is the scrypt-ts signer/provider runner (`NETWORK=local|testnet`, `getDefaultSigner`, `findSig`) for the VAULT-0001 artifact. Slice 5 needs the slice 2b/2c discipline instead — offline compile, serialized-VM vectors with asserted causes, the sabotage differential that names each rule, a stack measurement against evidence — so `vault/classic/` mirrors `vault/qps2/` (`compile.js`, `lib.js`, `vectors.js`, `measure.js`) and `package.json` is unchanged.

## Contract

- Constructor constants (compiled into the code): `issuerId`, `collectionId`, `boxId`, `contentRef` (the immutable content commitment of VAULT-0001).
- State (the suffix, rewritten by every Classic transaction): `boxState` (0 SEALED · 1 OPENED), `sealNo` (set at mint), **`qpsTemplateHash`** (set at mint, see below), `owner` (ordinary ECDSA public key).

| Method | Selector | Allowed in | State written | Value rule |
| --- | --- | --- | --- | --- |
| `transfer` | `OP_0` | SEALED or OPENED | `owner := nextOwner` | Box value carried whole |
| `open` | `OP_1` | SEALED | `boxState := OPENED` (irreversible) | Box value carried whole |
| `upgrade` | `OP_2` | SEALED or OPENED | spends into one QPS2 output | Box value carried whole |

- `transfer` and `open` are `vault.ts`'s, with one addition: `boxState ∈ {SEALED, OPENED}` is asserted on `transfer` too (fail closed; L12).
- There is no `withdraw`: VAULT-0001 as this repo implements it has none — the value stays with the box.
- In every method the outputs are rebuilt on chain (`buildStateOutput`/the witnessed QPS2 script + the declared change) and compared with `hashOutputs`: one Box output of the whole value, nothing else but the fee change. That is what preserves `sealNo`, `qpsTemplateHash` and `contentRef` through a transfer, forbids a reseal, a fan-out and a second output.

### `upgrade(sig, qpsScript, qpsOwner)`

The QPS2 lock script is a witness item (`qpsScript`). It is pinned byte for byte:

1. **Template pin** — `SHA-256(code region with the boxId slot zeroed) == this.qpsTemplateHash` (the masked template hash of G2 §7, as `vault/qps2/template.js` defines it).
2. **Identity literals** — the `issuerId`, `collectionId` and `boxId` literals of the code region equal this box's own.
3. **Official-Box rule** — the canonical-zero genesis literals are present at their offsets.
4. **State tail rebuilt** — continuation form, exact length; `owner == qpsOwner` and the phase mapping; `sealNo == this.sealNo`; `gen 0`; `contentRef == this.contentRef`; `price 0`, `sellerHash 0`, the state length field and the format byte.
5. **The Classic box itself** — `boxState ∈ {SEALED, OPENED}`, `sealNo ≥ 1`, `contentRef ≠ 0`; `qpsOwner ≠ 0` (nobody could ever spend a Box owned by the zero key ID).

Nothing in the successor is free to differ from what the Classic state plus the witnessed key ID determines.

**Template pinning.** `qpsTemplateHash` lives in the Classic state, not in the code: it is fixed at Classic mint and no transition rewrites it (the outputs rebuild), and the Classic code region does not depend on the QPS2 build. The pin is per `network`/`issuerId`/`collectionId`/QPS2 template build; boxes of another issuer or collection share none of it because their identity literals differ. A Classic box minted with a wrong pin can never be upgraded — no transition repairs a pin (U01).

## The layout the pin rests on — three sources must agree

`lib.js layoutFacts()` re-derives the QPS2 layout from a real output of `vault/qps2/lib.js` and compares it with `vault/qps2/evidence/qps2-template.json` and with the constants compiled into `vault-classic.ts` (18 facts): code region 36,984 B ending in `OP_RETURN`; `network` 117, `issuerId` 119, `collectionId` 152, `boxId` 185 (the one boxId slot, occurring exactly once); canonical-zero genesis literals 217–307; continuation tail from 36,984: `00 | 20 owner | phase | sealNo | gen | 20 contentRef | price | 14 sellerHash | state length LE32 | 00`. For the fixture collection the masked template hash is `ff8eac1a1643de27b37908a032f8673a67a93ae0f4a73a550dd0aaf5b8e8dfba`.

## Numbers (local JS interpreter; Box 1000 sats, fees not modelled)

| Item | Bytes |
| --- | --- |
| Compiled template | 9,775 |
| Classic lock, deploy form — never funded | 9,983 |
| Classic lock, continuation form (codePart 9,969 + state tail 77) | 10,046 |
| Mint transaction (release shape) | 10,214 |
| `transfer` transaction (unlock 10,340 in 6 pushes) | 20,632 |
| `open` transaction (unlock 10,305 in 5 pushes) | 20,597 |
| `upgrade` transaction, Classic SEALED (unlock 47,426 in 7 pushes; QPS2 output 37,085) | **84,757** |
| `upgrade` transaction, Classic OPENED | 84,756 |
| `upgrade` transaction, `sealNo` 2^63−1 | 84,779 |
| QPS2 `transfer` of the upgraded Box (unchanged QPS2 contract) | 100,038 |

Classic input: `transfer` 20,386 B, `open` 20,351 B, `upgrade` 57,472 B. G2 D5 estimated the import transaction at about 50 KB; measured here it is 84.8 KB with the 36.8 KB QPS2 template of slice 2c.

Peak stack per protected input (stack + altstack items, limit 1,000, GO threshold 950, identical at rule flags 853638 and policy flags 870366): **`transfer` 83, `open` 82, `upgrade` 84 → GO** (max over 3, 1 and 12 vectors; the upgrade peak is the same for every `sealNo` length). The QPS2 `move` on an upgraded Box measures 855, as in `vault/qps2/measure.js`.

## Vectors

- **22 positives, at rule and policy flags.** Classic lifecycle: mint (release shape), `transfer` sealed, `open`, `transfer` opened, the deploy-form mint and its transfer. Upgrades: of a transferred sealed box signed by its current owner (not the minter), of an opened box, and one per boundary of the seal-number encoding (1, 127, 128, 255, 256, 32767, 32768, 2^32−1, 2^32, 2^63−1), each checked against scryptlib's own serialization.
- **Cross-contract lifecycle, one Box, all accepted:** `Classic mint → transfer → upgrade (SEALED) → QPS2 transfer → QPS2 open → QPS2 reseal (sealNo 3 → 4)` and `Classic mint → transfer → open → transfer → upgrade (OPENED) → QPS2 transfer`. The QPS2 moves are built by `vault/qps2/lib.js spend()` against the upgrade transaction as parent.
- **54 negatives with asserted causes**, each an isolated mutation of a valid spend:
  - template pin: wrong pin, one flipped code byte (U01–U02); identity: boxId, issuer, collection (U03–U07); non-canonical genesis literals (U08–U09)
  - script shape: zero key ID, deploy form, truncated, extended (U10–U13)
  - carried state: owner key ID and phase mapping, `sealNo`, `contentRef`, `gen`, listed Box, sellerHash, format byte, state length (U14–U23)
  - the Classic box itself: `sealNo 0`, no content commitment, unknown state (U24–U26)
  - owner signature: another key, empty, former owner (U27–U29); outputs: two QPS2 outputs, value not preserved, extra output, change mismatch (U30–U33)
  - selector confusion (U34–U35, L13), tampered preimage fields (U36–U38), policy gates: `CLEANSTACK`, `MINIMALDATA` (U39–U40), unknown selector (U41)
  - VAULT-0001 lifecycle preserved: non-owner and former owner on `transfer`/`open`, open twice, reseal by tampered transfer, pin or `sealNo` rewritten, value not preserved, fan-out, unknown state (L01–L12)
- **Sabotage differential 23/23.** Each of the 17 on-chain rules is deleted in turn (`compile.js --sabotage`), the child run shows the variant is the release script minus exactly that assert and that its vectors are then accepted; every rule check is located in the release script by that diff and the release vector must fail at that opcode. The signature checks and outputs rebuilds (6 variants) are replacements: their vectors are accepted by the variant and named from the script structure (`OP_CHECKSIGVERIFY` of the method, trailing boolean after the dispatch).
- **Second guards.** With the right pin, a foreign-issuer, foreign-collection or owner-literal output is still rejected when its identity rule alone is deleted (the template hash catches it), and the deploy form, a truncated or extended script and a listed Box are still rejected when the length rule alone is deleted (the tail rebuild catches it). Each has a second vector with a mis-pinned box that the single deleted rule does let through — which is why both guards are needed.
- **Harness guards (8/8):** the generalized QPS2 builder used by negatives equals `importGenesis` byte for byte on the fixture identity; `vault/qps2/lib.js importGenesis` refuses a mismatched boxId, `sealNo 0` and an unknown phase; the Script encoder of the seal number equals scryptlib's at every boundary; the method regions the locator reads are the regions the dispatch selects.

## Decisions recorded by this slice

1. **A new contract, not an edit.** Deployed VAULT-0001 boxes are final; VAULT-0004 is the upgrade-capable Classic tier.
2. **The pin is state, set at mint, immutable by every transition.** A new QPS2 template build means new Classic boxes with the new pin; existing boxes keep theirs.
3. **The QPS2 script is checked, not constructed.** The code region cannot be built in Script (37 KB), so it is witnessed and pinned by hash, identity literals and the canonical-zero block; the state tail, which depends on the Classic state, is rebuilt and compared literally.
4. **Phase mapping is the only state translation:** `boxState + 1`, asserted against the tail; `sealNo` and `contentRef` carried unchanged; `gen 0`.
5. **`vault/qps2/lib.js` is required unchanged.** Its VM boundary, fixtures, builders and the sabotage locator are used as they are; a change there fails this suite.
6. **A zero QPS2 key ID is refused** although the tail equality alone would accept it.

## Not verified · not enforced · out of scope

- **Local verification is the JS Script interpreter**, not native node consensus; the local check of the 1,000-item limit runs after the script, so the GO rests on the measured peak (83/82/84 of 1,000).
- **Relay and miner policy** for the upgrade transaction: a 37,085-byte witness push and a 37,085-byte output script, the same class as the QPS2 move's pushes (listed unverified in `vault/qps2/README.md`).
- **Not deployed. No real collection's masked template hash is pinned:** the vectors use the QPS2 fixture collection. Minting must write the real value into the Classic state at mint; a wrong value is unrepairable (fail closed).
- **The Classic parent outpoint is not carried** into the QPS2 state: the on-chain link is the upgrade transaction itself (G2 §4 `import`).
- **The layout is pinned to one QPS2 build.** A recompiled QPS2 template (other code length or offsets) needs this contract recompiled and new Classic boxes; the layout facts fail closed on a mismatch.
- **The fee change is the VAULT-0001 idiom:** its amount and address are witnessed and must match the outputs; the contract does not tie them to the fee payer, whose own P2PKH signature covers its coin. One fee input and one change output are exercised.
- **Not built:** the mint tool that writes the pin, the Classic recogniser, the wallet/checker side of an upgrade (later slices); `downgrade` (G2 D6, pending confirmation).
