# QPS2 — the one-output sealed Box contract (G2 slice 2b)

`src/qps2box.ts` → `artifacts/qps2box.json` (+ `.scrypt`), compiled offline by `compile.js` through the scrypt-ts transpiler 1.2.29 and the native `scryptc` 1.20.0 (scrypt-ts 1.4.5, scryptlib 2.2.6). Every transaction below is verified with the local JS Script interpreter of scryptlib, the same VM and flags as the research harness (`vault/qps2-research/`). Design: `design/issue42/G2.md` §1–4; byte contract: `design/issue42/G1.md`.

## Run (from `vault/qps2/`)

Prerequisites: `npm ci` in `vault/`, and the native compiler at `vault/node_modules/scryptlib/compiler/scryptc/win32/scryptc.exe` (not installed by `npm ci`; copy it from a machine that has it, same package version).

```
node compile.js    # COMPILE OK -> artifacts/qps2box.json  templateBytes 29713  lock(deploy) 29890 B  lock(continuation) 29952 B
node vectors.js    # SUMMARY positives 8/8 negatives 36/36 sabotage 17/17 alternatives 1/1 -> QPS2 VECTORS PASS
node measure.js    # GO/NO-GO one-output Qps2Box.move peak stack 849/1000 -> GO -> QPS2 MEASUREMENT PASS
```

Evidence: `evidence/qps2-vectors.json`, `evidence/qps2-stack-measurement.json`. `compile.js --alt bit-order-le` builds the alternative encoding under `artifacts/alt/`; `vectors.js` builds one reverted-rule variant per rule under `artifacts/sabotage/` (both directories are git-ignored and reproducible).

## Contract

- Constructor constants (compiled into the code): `network`, `issuerId`, `collectionId`, `boxId`. `version 0x02` and `templateKind 0x00` are constants.
- State: `owner` (Lamport key ID = SHA-256 of the 512 public elements), `phase` (0 PACKED · 1 SEALED · 2 OPENED), `sealNo`, `gen`, `contentRef`.
- Message (G1 §3): `M = SHA256("BoxSV/QPS2" ‖ 0x00 ‖ network ‖ boxId ‖ genLE8 ‖ action ‖ role 0x00 ‖ target32 ‖ D(preimage))`, `D(x) = SHA256(SHA256(x))`, `preimage` = legacy ALL|FORKID (0x41) sighash preimage.
- Lamport-256, **MSB first**: bit *i* of the digest is bit `7 − i % 8` of byte `i // 8` (the digest read as a big-endian integer). This is the same bit order as `proof.py` `chosen()`. The release artifact is this encoding; the little-endian reading (`--alt bit-order-le`) passes the same vectors and is rejected by the release contract.
- Methods: `seal` (0x01: PACKED → SEALED, `sealNo := 1`, `contentRef := witness manifest hash`, which must be non-zero), `transfer` (0x02: SEALED or OPENED, `owner := target32`, `gen+1`), `open` (0x03: SEALED → OPENED). Each one: `OP_PUSH_TX` with sighash type 0x41 and `nVersion 02000000`, Lamport verification, successor built with `getNewStateScript`, the single Box output rebuilt from the preimage and checked against `hashOutputs`, and `target32` non-zero and ≠ `owner`.
- **Deposits are built in continuation form.** A Box is created by a plain transaction whose output carries the continuation form of the script with the initial state (`gen 0`, PACKED, `sealNo 0`, `contentRef 0`, `owner` = the first owner's key ID). The deploy form's data part holds placeholders and must never be funded (vectors P6/P7 exercise this path).

## Numbers (local JS interpreter; fees are G3)

| Vector | Bytes |
|---|---|
| P0 deposit (deploy form — never funded) | 30,058 |
| P6 deposit in continuation form | 30,120 |
| P1 seal | 85,685 |
| P2 transfer, sealed | 85,747 |
| P3 open | 85,746 |
| P4 transfer, opened | 85,746 |
| P5 seal of a Box funded at 2^31 sats | 85,685 |

Box input on a move: unlocking script 55,549 B, locking script 29,952 B.

Peak stack per protected input, identical for seal/transfer/open: **849 items** (774 witness pushes + 75 working items, altstack 0) and 251,425 B, plus a 29,952 B transient inside one `OP_CAT`; reached inside the `OP_PUSH_TX` gadget (lock pc 2362). Passes at rule flags 853638 and policy flags 870366. Headroom 101 items to the 950 threshold, 151 to the 1,000 limit. The interpreter checks the 1,000 limit only after the script has run, so the GO rests on the measured peak.

## Vectors

Positives 8/8: P0, P1, P2, P3, P4, P6, P7, P5 (as in the table), all accepted at rule and policy flags, and the successor state read back from the script equals the transition.

Negatives 36/36, each failing at the named on-chain check:
- Lamport loop — LSB-first signature; wrong domain; stale `gen`; skipped `gen`; network mismatch; signature for other outputs; action not bound; `target32` not bound; role not bound; corrupted public-key element (bit 7).
- Key ID — former owner; genesis owner two moves later; non-owner.
- Header — `target32 == owner`; zero `target32`; tx version 1; unknown action byte (two forms).
- `OP_PUSH_TX` — value; sighash type; `nVersion`; sequence; hash-type field `41000100`.
- State machine — open twice; seal twice; transfer while PACKED; empty manifest; phase 3; `gen` 2^64−1; zero-value Box.
- Outputs rebuild — value not preserved; fresh-constructor successor; seal keeps `contentRef` empty; successor `gen+2`.
- Policy only (accepted at rule flags, rejected at policy flags) — CLEANSTACK; MINIMALDATA.

Sabotage differential 17/17: each rule is reverted in turn (one variant per directory) and the vector that the rule protects is then accepted. Under binding sabotages, action-binding and gen-binding still let P1 pass (the constant happens to match `seal` at `gen 0`) while P2–P4 fail; target, network, domain, role and bit-order bindings make all four moves fail.

## Decisions recorded by this slice

1. **Bit order**: the big-endian reading is the release contract (matches G1 "MSB first" and `proof.py`).
2. **Deposits**: continuation form only.
3. **Template hash (feeds G2 §7)**: the compiled code region is byte-identical in the deploy form and in every continuation and embeds the constructor pushes as literals at fixed offsets (network byte 115, `issuerId` 116, `collectionId` 149, `boxId` 182, genesis owner 215, phase/`sealNo`/`gen` 248–250, `contentRef` 251); only the data part differs. So a per-collection template hash cannot be the hash of the whole code region: a recogniser must mask the per-box slots (`boxId`, and the genesis-state literals if the constructor is not canonical-zero), or deposits must be built from a canonical-zero constructor. Open; not blocking 2c.

## Deviations from the G2.md text

- State numbers are minimal Script pushes in the suffix (the compiler's state serialization), not the fixed 4-byte little-endian widths of the §2 table; the message uses `genLE8` as specified.
- The 2^31−1 launch limit on the Box value is **not enforced in Script** (P5 is accepted at 2^31 sats; a probe was accepted up to 2^53−1, the harness ceiling). It is enforced as wallet policy until widened deliberately.
- `price` and `sellerHash` are absent until 2c.

## Not verified · not enforced · out of scope

- Not verified: BSV node execution (local JS interpreter only); relay and miner policy for an 85.7 kB transaction with 16 kB and 30 kB pushes; more than one fee input and one change output; cross-language vectors from `proof.py` (its bit order is confirmed identical by inspection only).
- Not enforced on chain: a hand-built genesis output looks like a real Box (official identity is G2 §7); key reuse across a Box's history (only `target32 ≠ current owner` is checked); negative `sealNo`/`gen` in a crafted suffix (no transition accepts them).
- Out of scope (slice 2c): `reseal` (with the partial-withdrawal rule), value rules (`addValue`/`withdraw`), `list`/`delist`/`claim`, `import`, `downgrade`, `price`/`sellerHash`.
