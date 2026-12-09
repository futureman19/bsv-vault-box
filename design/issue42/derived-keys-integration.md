# #42 · Derived keys — desktop integration plan (D20, build step a, part 3)

Status: **plan by the glm lane, 2026-12-09 06:00 PST. Not built.** It starts when the two pure modules are on `main`: `src/boxsv/core/derive.ts` (derivation) and `src/boxsv/core/wallet-container.ts` (the `.boxw` container). The byte-level rules are in `derived-keys-spec.md`; this note only says where they plug into the desktop service (`desktop/src/main/service.ts`, 1,285 lines at `d516ce8`) and what the renderer will be able to call.

## 1. A new module: `desktop/src/main/wallet-store.ts` (electron-free)

Owns the device copy `<dataDir>/wallet.boxw`, the unlocked session, and the key counter. The service keeps its files (`registry.json`, `keys/` ledger, `settings.json`) as the working copies and mirrors them into the container on every change (spec §4.2, §5.2).

| Call | What it does |
|---|---|
| `create(password, backupPath, rng?)` | Makes the wallet's ordinary BSV key (address and WIF) and an independent 32-byte `boxSeed`; seals an empty payload; writes the device copy; writes the backup file to the owner's path; then proves it: reads the backup file back from disk, opens it, and compares file identifier, address and first receive key ID. Any difference destroys the device copy and throws (design `setup-3-failed.html`). |
| `unlock(password)` | Opens the device copy and keeps the payload in memory for the session. Wrong password throws `WRONG_PASSWORD_OR_CORRUPT`; nothing is written. |
| `lock()` | Zeroes the payload and the session key material. Called by: the idle timer (15 minutes, or 60 when the owner picks it), system lock, sleep and quit. |
| `status()` | `{ exists, unlocked, address, backup: { savedAt, path, changesBehind } \| null, lockAfterMinutes }`. `changesBehind` = container revision of the last backup file minus the current revision. |
| `receiveId()` | Requires unlocked. `deriveKeyId(boxSeed, nextLine, 0)`, appends the line record `{ line, receiveKeyId, createdAt }`, advances `nextLine`, persists. |
| `backupAgain(path)` | Seals the current payload into a new file at the owner's path, remembers its revision. |
| `restoreFrom(file or two shares, password)` | Opens the owner's file; that payload becomes the wallet: device copy written, `registry.json` and the `keys/` ledger rebuilt from the payload's records; the device marker is set to the payload's revision. |
| `persist()` | Called by the service's `save()` through the existing hooks: mirrors registry, ledger records and signed-byte archive into the payload, bumps the revision, re-seals, atomic write. |

Rules kept in code: the seed never leaves this module except as a derived key or a derived key ID; every buffer returned to a caller is owned and zeroed by the caller; the marker in `settings.json` (`lastRevision`) makes a stale device copy refuse to open when its own ledger holds records newer than the container (spec §5.4, Q18).

## 2. Changes in `BoxsvService`

| Today | Under D20 |
|---|---|
| `prepareReceive(req)` = generate a random key, write its backup, prove it (L569) | `prepareReceive()` = `wallet.receiveId()`; the returned key carries `origin: "derived"`, its line, and "covered by the wallet backup". No backup parameters. |
| `backupBox`, `writeBackupFiles`, `proveMade`, `readBackupSource`, `restoreRegisteredKey` (L616–699, L895) | Removed. A Box's key is `deriveBoxKey(boxSeed, line, keyIndex)`; nothing is restored from a per-key file. |
| `targetPolicy`, `blockersFor` (L737–765): a target must be a key with a verified backup | A target is either an issued receive ID of this wallet or the next key of the same line (`deriveKeyId(boxSeed, line, keyIndex + 1)`), created on plan and recorded with the Box. No backup check. |
| `signAction` (L824): checks plan, pending, lost, outpoint, ledger, backup; never the chain | In order: wallet unlocked; **chain gate** (reader required; `outpointSpent` = unspent; `txStatus` ≥ 6 confirmations; parent output script and satoshis equal the record; on-chain owner equals `deriveKeyId(boxSeed, line, keyIndex)`; generation as planned; no conflicting unconfirmed spend once Q5 is proven); then `ledger.reserve` as today; then derive the signing key, sign once, archive, release. No reader or an unclear answer: no reservation, no signature. |
| `moveForward` (L995): successor key comes from the registry | Successor key is `K(line, keyIndex + 1)`; the Box record's line entry advances (`keyIndex + 1`, on-chain generation recorded). |
| `importBox`, `importBoxFromChain` (L480, L1037): `holder` from the stored key list | After the record is built: bind (spec §3.5) over the issued lines plus the 1,024 indices after the counter; `holder: "self"` only when an on-chain owner equals one of our line's keys; a raced Box is re-located at its successor output instead of being marked lost. |
| `broadcastSigned` (L1059): test network only, behind the switch | D21: on the real network, per move, after the explicit press; one more `outpointSpent` read before the bytes leave (spec §6.6). The test-network switch is unchanged. |
| `freshContext` option | Used only by `wallet.create` for the backup proof. |

`StoredKey` gains `origin: "derived"`, `line` and `keyIndex`; `backup` is `null` for derived keys and the existing backup checks read as satisfied when the wallet is unlocked.

## 3. What the renderer can call (IPC, `desktop/src/shared/types.ts`)

- New: `walletStatus()`, `setupWallet({ password, backupPath })`, `unlockWallet({ password })`, `lockWallet()`, `backupAgain({ backupPath })`, `restoreWallet({ backupPath } | { sharePaths }, password)`, `replaceWallet({ password, backupPath })`, event `wallet-locked`.
- Changed: `prepareReceive({})`; `signAction` without password or backup fields; plan targets chosen from issued receive IDs or "next key of this Box".
- Removed: `backupBox` and the per-key backup DTOs.

Every refusal keeps a `RefusalCode`: new codes `WALLET_LOCKED`, `WALLET_NONE`, `CHAIN_GATE` (with the exact failed check in the message).

## 4. Tests that must exist before this merges

1. Service journey on a temp directory with a scripted reader: setup (proof passes) → lock/unlock → receive ID → Box arrives at that ID → locate → plan → sign (gate passes) → export → send (scripted) → confirm → the Box sits on the next key of the line.
2. Negatives, each refused with no signature and no reservation: wallet locked; no reader; reader unreachable; outpoint already spent; fewer than 6 confirmations; on-chain owner different from the derived key ID; generation not as planned; a pending record already on the Box.
3. Lost device: new data directory, restore from the backup file → the same address, the same lines, the counter caught up; a Box with a spent key and no archived bytes becomes a consumed record, never a key that can sign.
4. Two devices: a stale device copy (marker behind the ledger) refuses to open; a second device restored from one backup cannot issue a receive ID already in a Box history.
5. Secret hygiene: after every flow, no file under the data directory contains `boxSeed` or the WIF (byte search), and the device copy opens only with the password.
6. The existing per-key tests are deleted with the path they test; the drive journey (`desktop/test/drive-journey.ts`, `smoke-drive.ts`) is re-pointed to setup → unlock → receive → move with the renderer slice (D20 b and c, Codex).

## 5. Order

1. `wallet-store.ts` with its own tests (standalone, no service change).
2. Service: receive, plan, sign, import and move-forward for derived keys, behind a `wallet` option; gate tests first.
3. Removal of the per-key path and the type changes.
4. D20 b and c slices (Codex) against the design pages merged in PR #18, then D20 d: re-mint the test-network collection under the new scheme, lost-device drill, independent review (G7).
