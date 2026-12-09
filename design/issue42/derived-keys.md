# #42 · Derived Box keys — design note and risk check (owner decision pending)

Status: **proposal, 2026-12-08.** Owner chose "write up and risk-check first, then decide" (Telegram, 2026-12-08 ~20:35 PST). Nothing is built. No testnet, no key, no spend. Trigger: `sirdeggen/PQC-demos` derives its one-time keys from the wallet instead of storing them (reference and follow-up on #42).

## 1. What changes for a buyer — in one breath

**Today:** every Box gets a fresh random key, and *that key needs its own verified backup* (a password file, or two-of-three shares) before a receive ID is shown or the Box may move. Each later move rotates to another new key with its own backup.

**Proposed:** the wallet holds one Box-key seed, created on the buyer's device at wallet setup and covered by **the wallet's own backup**. Every Box key for every generation is **recomputed** from that seed when needed. One backup — the wallet's — covers the wallet and every Box. Buying becomes "new receive ID → paste into BoxSV"; moving a Box needs no backup step.

## 2. What stays exactly as it is

- The contract: QPS2 is unchanged (it only sees key hashes; `owner`, `target32`, `gen` as in `G2.md` §3). No new script, no new vector.
- KEY-HOLDER.md, every line: buyer-held keys made on the buyer's device; only public commitments go to the seller; the seller never knows a buyer secret; no browser-storage-only implementation; no reset; lost backup = locked forever; reserve before opening a secret; archive the exact signed bytes before release; retrieve, never re-sign; missing fresh history or a consumed key without bytes means stop.
- The ledger discipline in the wallet (`reserved | signed | released | quarantined`), the sign-only default, the testnet-only broadcast switch.
- The fee allowance (D10/D13): it is locked to the buyer's ordinary BSV key and is not touched by this note.

## 3. The shape (byte-exact definition belongs to the protocol spec, task B)

```
boxSeed    = 32 random bytes, created at wallet setup, stored only inside the encrypted wallet backup
keySeed    = HKDF-SHA-256(ikm = boxSeed,
                          salt = ascii("BoxSV/key/v1") ‖ u32le(counter),
                          info = ascii("lamport")  ‖ u32le(gen) ‖ key0Id,   L = 32)
Box key    = LamportPrivateKey.fromSeed(keySeed)      // existing expansion: secret[i][b] = SHA-256(seed ‖ i_be16 ‖ b)
```

- `counter` is the wallet's next free key number (never reused; the wallet's public registry keeps the highest one). `gen` is the Box's on-chain generation. `key0Id` is the key ID of generation 0, so two Boxes can never share a key line.
- **Receive ID** = key(`counter`, gen 0). Its public key hash goes to BoxSV exactly as today.
- **Rotation:** when a move is planned, key(`counter`, gen + 1) is derived; `target32` is its hash. QPS2's rule `target32 ≠ owner` holds because `gen` is in `info`.
- `LamportPrivateKey.fromSeed` today carries the label "test vectors only, never fund" because its input in the vectors is a known string. Under this note its input is a 32-byte HKDF output from a secret seed; the label and the code comment change with the implementation.
- The Box-key seed is separate from the wallet's ordinary BSV key and from every other wallet key (domain separation above), but travels **inside the same backup container**.

## 4. Restore after a lost device (the KEY-HOLDER tests)

1. **Device loss:** restore the wallet backup → `boxSeed` is back → re-import the Boxes (by transaction ID, or from the buyer's BoxSV order history; both are public data) → for each Box the wallet derives keys for `counter` = 0 … highest and matches generation 0's key hash to the Box's first owner output on chain → from then on keys are recomputed per `gen` from what the chain shows. No Box-key file is needed.
2. **Signing after a restore:** unchanged rule and it matters more here — nothing is signed without fresh chain history showing the Box still at that generation. A restored wallet has an empty ledger; the chain is the record of consumed keys (KEY-HOLDER: "an independently authenticated record of consumed keys").
3. **Copied old backups:** see the trade-off in §5.
4. **Two devices:** the chain decides; a raced Box is marked lost as today. Both devices derive the same key, which is why rule 2 is absolute.
5. **Interrupted signing, offline use:** unchanged (archived bytes, never re-signed; sign offline, check the chain when asked).

## 5. The one real trade-off — said plainly

**Everything rests on one backup.** A stolen or copied wallet backup exposes every Box the buyer owns and will own (today: one backup, one Box). A lost wallet backup locks every Box (today: only the Boxes whose own backup was lost). That is how ordinary wallets work and buyers understand it, but it is a real concentration of risk and belongs on screen once, in one sentence.

Two KEY-HOLDER sentences change wording, not meaning: "generates fresh private keys" becomes "generates unique keys on the buyer's device from the buyer's own seed"; the first-run warning stays true with "backup" meaning the wallet's backup ("Lost device + lost wallet backup = locked forever. There is no reset.").

## 6. Prerequisite the app does not have yet

**The desktop app has no wallet-level backup today** (verified 2026-12-08: the only backup code in the repository is the Box-key backup, `src/boxsv/core/backup.ts`; no "back up your wallet" flow exists in `desktop/src`). This proposal therefore cannot ship alone: it is designed **together with the Wallet section's key and backup screens**, which are the next slices after BoxSV. That is also the right moment to decide — before those screens are built.

## 7. What it removes from the app, and what it adds

Removes (built in BoxSV slice 2, PR #14): the three Box-key backup kinds for new Boxes (password / plain shares / sealed shares), the per-key backup proof, key replacement, and the "the current key has no verified backup" blockers. Boxes already holding random keys (none on mainnet; the G3 testnet rehearsal collection would be re-minted) keep the old path until they are moved or discarded.

Adds: wallet setup creates `boxSeed` and one wallet backup (encrypted file with a password, or two-of-three shares — same strength as today's per-key backups), verified by a restore before the first receive ID; restore-by-backup with counter matching (§4); the derivation function and its vectors.

## 8. Cost (estimate, not measured)

Design note + protocol spec with an independent review: 1–2 days. Wallet core (derivation, restore, ledger interplay, vectors): ~2 days. App (wallet backup setup, restore, removal of the Box-key backup screens): ~3 days. Drive and tests: ~1 day. **About 7 focused days, most of it replacing work that exists.** No chain cost, no fee, no new on-chain risk.

## 9. Not yet verified

- Counter matching speed (§4), measured 2026-12-08 in plain Python: 1,000 candidate keys × 512 SHA-256 in 0.45 s (about 2,200 keys per second) — trivial for any realistic wallet.
- Wallet section design, checked 2026-12-08: the design set has no wallet-backup page (only "backup guidance" in Settings, `MAP.md`, and the BoxSV backup in slice 5 of `PLAN.md`), so this proposal fills a gap instead of changing an existing Wallet design.
- Qwen lane's view: not requested yet (task A in progress). The independent review below was made by a fresh reviewer with no part in writing this note; Qwen's review is still wanted before any build.

## 10. Decision asked of the owner

1. **Adopt** — design the Wallet section's backup around one wallet backup that covers the wallet and every Box; build it with the Wallet slices (recommended, before those screens are built).
2. **Keep random per-Box keys** — record as decided and stop proposing (the per-Box backup ritual stays).
3. **Decide later** — BoxSV slices continue; the Wallet section's backup screens wait.
