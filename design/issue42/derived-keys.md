# #42 · Derived Box keys — design note, risk check and review (adopted by the owner: D20)

Status: **ADOPTED by the owner on 2026-12-08 at about 22:00 PST — decision D20 on #42: "one backup for everything before launch", with every change the independent review demanded. The first mainnet sale waits for it; per-Box key backups end.** This note is the proposal and its review history; the buildable text is `derived-keys-spec.md` (in progress). Written 2026-12-08 after the owner chose "write up and risk-check first, then decide" (Telegram, about 20:35 PST). Nothing is built yet. No testnet, no key, no spend. Trigger: `sirdeggen/PQC-demos` derives its one-time keys from the wallet instead of storing them (reference and follow-up on #42).

## 0. Independent review (2026-12-08 21:50 PST) — verdict: adopt with changes, only after its prerequisites exist

A reviewer with no part in writing this note checked it against KEY-HOLDER.md, `G2.md`, `service.ts` and `lamport.ts`. Its verdict: the convenience gain is real and the maths holds (a different key for every key line and generation; 1,000 candidate keys in 0.42 s), but the safety case rests on three things the code does not have. Until they are built and tested and the owner approves the rule change, **launch Boxes keep random per-Box keys**.

**What this note got wrong (corrected):**
1. §2 says every KEY-HOLDER line is unchanged; §5 changes one. "Generates fresh private keys" becomes "unique keys made from one seed". That is an amendment of an owner-approved rule and needs the owner's explicit yes.
2. §4.2 says "nothing is signed without fresh chain history". **The app has no such rule.** `signAction` never calls the chain reader; the rule exists only as text (G2 §6.2) and as a constant the post-broadcast watch uses. §4.5 (sign offline) contradicts §4.2.
3. §3/§4.1 use the on-chain generation as the key index. A Box that is bought or transferred arrives on the buyer's key at on-chain generation 1 or more, so a receive key made earlier cannot encode it. The index must be the wallet's own line number (0, 1, 2 … from the receive key), with the on-chain start generation recorded.
4. §3 puts `key0Id` (the key ID of generation 0) into its own derivation — circular. A never-reused counter already separates lines; drop `key0Id` or fix it at index 0.
5. §3 says the counter is "kept in the wallet's public registry". That registry is device-local, not in the backup: after a lost device the highest counter is unknown, and two devices restored from one backup would hand out the same next receive ID. QPS2 does not detect a key ID reused on another Box.
6. §5 understates today: one Box-key backup is one key of one generation of one Box and stops mattering once that Box moves. Derivation makes a copied backup a permanent co-owner of every Box, present and future.
7. §6 is half wrong. True: the desktop app has no wallet key, no wallet setup and no wallet-backup screen (the renderer has seven screens; the fee key is a WIF typed per call). False: "the only backup code is the Box-key backup" — `scripts/backup-rehearsal.ts` and `docs/backup-rehearsal.md` rehearse a wallet-level backup for the command-line vault, but as a **folder copy** of the whole vault directory including `wif.enc` and the `wrap.key` that unlocks it.
8. §6/§9: the Wallet section's planned slices are "home and read-only local vault selection, Safety, receive/send" — no wallet-key or backup screens are planned, so this is a new design, not a gap-filler beside an existing one.
9. §7: while one legacy Box holds a random key, nothing can be removed and the app carries two key models. "None on mainnet" cannot be checked from the repository.
10. §8: "about 7 days, no fee" is wrong. It leaves out the chain gate (not built), the Wallet key-and-backup slice (not planned), the dual path and the vectors; and moving legacy Boxes onto the seed costs one paid move per Box (100,039 B each; at the measured 0.089 sat/B 8,903 sats, about one eighth of a US cent a Box; $0.25 for all 201).
11. §3 on `fromSeed`: it has no seed-length check (an empty seed gives a key ID anyone can recompute), and four comments in three files say real keys come only from `generate()`.

**New finding about the design as built (independent of this proposal):** a Box key restored from its backup on a new device has no memory of an earlier signature, because the ledger and the signed-bytes archive live only in the device's data folder. If an earlier signed file still exists somewhere and reaches an attacker while the Box is unspent, a one-time key can end up signing twice. A chain check before signing would catch the broadcast case, not the never-broadcast one; the complete fix is that the backup of a key carries that key's signing record. Filed on #42 for the protocol lane and the owner.

**Ranked risks of the derivation design (reviewer's list, condensed):**
- HIGH — One wallet backup becomes a permanent master key; a copied backup never goes stale. Mitigate: memory-hard passphrase or sealed two-of-three shares (password and two custodians), never passwordless shares or a folder copy; one plain sentence at setup; a "move to a new seed" action after a suspected leak.
- HIGH — Where the seed lives is unspecified: the service keeps a secret in memory for one call and never writes one. Mitigate: the seed is never stored unencrypted — re-open the sealed backup on each receive, plan and sign call, or hold it in the main process behind an OS keystore unlock; zero every buffer (today `kdf.ts` and `fromSeed` leave some); test that no file under the data directory contains the seed.
- HIGH — Counter and Box-to-line map are device-local. Mitigate: keep the counter high-water mark and the map inside the sealed backup, rewritten atomically; never issue a receive ID equal to a key ID in a known Box history; a negative vector proving two Boxes cannot share a line.
- HIGH — Restore then re-sign: build the G2 §6 rule first — no reserve until a fresh chain read shows the outpoint unspent with confirmations, the on-chain owner equal to the derived key ID and the generation as expected; no reader means no signature for derived-key Boxes.
- MEDIUM — Index definition (see correction 3), legacy migration and who pays, backup strength (PBKDF2 at 600,000 is thin for a permanent master: use a memory-hard KDF), the missing Wallet key-and-backup slice; `boxSeed` must be an independent 256-bit random value, never derived from the ordinary BSV key (that would silently break the quantum claim).
- LOW — The fee allowance and the seed in one container make a theft self-funding; keep the fee key out unless the Wallet design unifies them with one restore proof.

**Must be settled before any build (condensed):** the owner's explicit approval of the KEY-HOLDER amendment; the chain gate built and tested; counters surviving device loss and a second device; the byte-exact derivation with independently reproduced vectors (a Box bought by transfer and by claim, and a full restore); secret handling (container, memory-hard KDF, allowed variants, zeroing); the Wallet key-and-backup slice designed and scheduled; the legacy question settled on chain; restore with boxsv.com offline; the owner-facing sentence about the single point of failure; a redone estimate with the Qwen lane's review.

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
