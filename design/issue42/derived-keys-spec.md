# #42 · Derived Box keys under one wallet backup — protocol specification

**Status: DRAFT 0.2 (2026-12-08 23:05 PST). DRAFT 0.1 was written by a drafting worker the same evening; the coordinating engineer (glm lane) then reviewed it line by line and settled its questions (§10.0). Next: independent review by the protocol lane, then the build (D20, build step 1). Nothing here is built.** Written against dogfood-wallet `origin/main` `ce81c1b`, `design/issue42/G2.md` (revision 3) and `vault/qps2/README.md`. No key for use was created, nothing was signed or broadcast and no chain was read for this draft; the only computations were the fixture vectors of §9.1 (published seeds, never fund). References such as `service.ts:840` are to that commit: `desktop/src/main/` for `service.ts`, `index.ts`, `fresh-context.ts`; `src/boxsv/core/` for the other file names; full paths otherwise.

## 1. Purpose, scope and status

Owner decision D20 (2026-12-08): *one backup for everything before launch*. The Dogfood BoxSV Wallet stops giving every Box a random key with its own backup. It creates one 32-byte **boxSeed** at wallet setup, covers it with **one wallet backup**, and **recomputes** every Box key for every generation from that seed. This document is the buildable text of that decision: the byte-exact derivation (§3), the wallet backup container and its seals (§4), the key counter and the second-device rule (§5), the chain read that must pass before any signature (§6), the lifecycle flows (§7), what the change removes from the app (§8), the vectors and tests (§9) and the open questions (§10). Out of scope: the QPS2 contract (unchanged), the fee allowance (D10/D13), the BoxSV website, the command-line agent vault of `src/vault.ts`, screen design, and any on-chain or funded activity. It is a draft: it settles what it can from the review's "must be settled before any build" list (`derived-keys.md:32`); the rest is in §10.

## 2. Terms and the key model

| Term | Meaning |
|---|---|
| **boxSeed** | 32 bytes of operating-system randomness, created once at wallet setup. The only secret any Box key is made from. Independent of the wallet's ordinary BSV key and of every other wallet key. |
| **key line** (line) | The sequence of one-time keys `K(N,0), K(N,1), K(N,2) …` made from boxSeed for one line index. One line belongs to one Box for the life of the seed. |
| **line index** `N` | The wallet's own number of a line: `uint32`, handed out by the counter (§5), never reused. It is not the on-chain generation. |
| **key index** `j` | `uint32`: where a key sits in its line. `j = 0` is the receive key; for a held Box `j = gen − startGen`. |
| **generation** (`gen`) | The Box's on-chain counter (`G2.md:33`): 0 at genesis, +1 on every Box transaction. Read from the Box's lock script, never from the wallet. |
| **start generation** (`startGen`) | The `gen` of the output at which the Box arrived on the line's receive key. Recorded when the Box is bound to the line. |
| **receive key** | `K(N,0)`, the first key of a line. Its key ID is the 64-hex-character value the buyer pastes into BoxSV (the `target32` of a deposit, transfer or claim). |
| **key ID** | SHA-256 of a key's 512 public elements (`lamport.ts:37-40`), 32 bytes, shown as lowercase hex. Public. |
| **wallet backup** | The sealed container file of §4, in one of the two valid forms: the password file, or the sealed two-of-three share set (the share set after launch — D23). |
| **device seal** | The container file kept in the data directory (`wallet.boxw`) plus the unlocked session: the same seal as the backup, with the unwrapped data key held only in the main process's memory (§4.6). |

**What is random, and from which generator.** Exactly these are random, each from `node:crypto` `randomBytes` (`bytes.ts:56-59`), which draws on the runtime's operating-system CSPRNG: `boxSeed` (32 B), the container's data key `DEK` (32 B), `fileId` (16 B), every KDF salt (16 B), every AES-GCM nonce (12 B) and the Shamir coefficients (`shares.ts:77`). The wallet's ordinary BSV key is a separate `PrivateKey.fromRandom()` (`vault.ts:117`), the call the command-line vault already makes. There is no other entropy source: no user text, no time, no `Math.random`. **Everything else is derived**: every Box key and key ID (from `boxSeed`, `N`, `j`), the BSV address (from the BSV key), the password key `KEK` (from the owner's password and a salt).

**Decision — `boxSeed` is never derived from the ordinary BSV key or from any BIP32 path.** *Why:* D20 (e); a seed reachable from a secp256k1 key voids the post-quantum claim (`derived-keys.md:29`).

**Decision — the receive key is derived without the Box's `boxId`.** *Why:* the buyer pastes a receive ID before a Box exists, and a resale must not need the seller's help (`KEY-HOLDER.md:10`).

## 3. Byte-exact derivation

### 3.1 Notation
`u32le(x)`: 4 bytes, little-endian. `be16(i)`: 2 bytes, big-endian. `A ‖ B`: concatenation. `"…"`: the ASCII bytes of the text, no terminator, no length prefix. `HKDF-SHA-256(IKM, salt, info, L)` is RFC 5869 with SHA-256: `PRK = HMAC-SHA-256(key = salt, message = IKM)`; `T(1) = HMAC-SHA-256(key = PRK, message = info ‖ 0x01)`; for `L = 32` the output is `T(1)`.

### 3.2 Derivation
```
keySeed(N, j) = HKDF-SHA-256(IKM  = boxSeed,                        32 bytes
                             salt = "BoxSV/key/v1" ‖ u32le(N),       16 bytes
                             info = "lamport"      ‖ u32le(j),       11 bytes
                             L    = 32)
secret[i][b]  = SHA-256(keySeed(N, j) ‖ be16(i) ‖ byte(b))     i = 0..255, b = 0..1   (35-byte input)
public[2·i+b] = SHA-256(secret[i][b])                        512 values, 16,384 bytes, order (0,0),(0,1),(1,0),(1,1) …
keyId(N, j)   = SHA-256(public[0] ‖ public[1] ‖ … ‖ public[511])     64 lowercase hex characters
```
`N` and `j` are `uint32`. In `node:crypto`: `hkdfSync("sha256", boxSeed, salt, info, 32)`, then the existing expansion of `LamportPrivateKey.fromSeed` (`lamport.ts:80-94`), reached through `fromSeedBytes` (§3.3). The expansion is the one the committed cross-language vectors use; only its input changes (a 32-byte HKDF output instead of a test string).

**Decision — line index and key index are two fixed-width inputs; `key0Id` is dropped.** *Why:* a never-reused counter already separates lines, and `key0Id` made the derivation circular (`derived-keys.md:13`).

**Decision — `N` and `j` are little-endian while the pair index inside the expansion stays big-endian.** *Why:* the envelope follows RFC 5869's byte-string convention; the expansion must not change, because the compiled contract's vectors depend on it.

### 3.3 The one audited function
1. A new module `src/boxsv/core/derive.ts` exports `deriveBoxKey(boxSeed, N, j)` → `LamportPrivateKey`. It is **the only non-test code that may call `LamportPrivateKey.fromSeedBytes`**; a source-gate test asserts that no file under `src/` or `desktop/src/`, other than `derive.ts` and `test-support/`, contains `fromSeedBytes(` or `fromTestSeed(`.
2. `LamportPrivateKey.fromSeedBytes(seed)` **throws unless `seed.length === 32`**. Today `fromSeed` accepts any length, none included (`lamport.ts:80-94`). The committed cross-language vectors are built from UTF-8 string seeds (`fixtures.ts:43-46`; `testdata/boxsv/xlang-vectors.json`, pinned by hash): they stay exactly as they are, reached through a test-support-only constructor `fromTestSeed(text)` that lives outside the audited path and is never exported to runtime code.
3. Two call patterns exist, nothing else:
   - **Compare only** (`deriveKeyId`): derive, read `keyId`, `destroy()` in `finally`; never `reveal()`, never `signDigest`. Used by the chain gate, line matching and receive-ID issue.
   - **Sign**: only inside `executeOwnerMove`, after `ledger.reserve` returned. It receives a *deriver* (`() => LamportPrivateKey`) in place of today's ready-made key (`build.ts:326`), calls it once after the reservation, keeps the existing check that burns a key whose ID is not the owner (`build.ts:342-345`), and destroys the key in its `finally` (`build.ts:354`).
4. **Zeroing**: after every call the key-seed buffer, the 16,384-byte secret buffer and the 16,384-byte public buffer are zeroed. Today `fromSeed` zeroes only its 35-byte frame (`lamport.ts:92`).
5. `LamportPrivateKey.generate()` stays for tests and for "another party's key" only. Its comment "the only constructor a wallet uses for real keys" (`lamport.ts:70`) is false under this spec and changes. `fromSecrets` (`lamport.ts:100-105`) is removed: no per-key secret is restored from a file any more.

### 3.4 Receive key and the keys that follow
- **Receive key** = `K(N,0)`. The wallet takes `N` from the counter (§5.2), derives the key ID by compare only, and shows it.
- **A Box arrives** on `K(N,0)` at on-chain generation `startGen`. From then on the key that owns the Box at on-chain generation `g` is `K(N, g − startGen)`.
- **Every owner move** (`seal`, `transfer`, `open`, `withdraw`, `reseal`, `addValue`, `list`, `delist`) signs with `K(N, g − startGen)` and installs `K(N, g − startGen + 1)` as the next owner unless it transfers the Box away (`G2.md:50-62`). For those actions the plan's `targetKeyId` is computed by the wallet, not chosen by the owner.
- `target32 ≠ current owner` holds by construction because `j` is in `info`; `plan.ts:140-145` keeps checking it.
- **A Box that leaves and comes back gets a new line**: it can re-enter only at a receive key, `j = 0`.

### 3.5 Matching a Box to its line
All three ways of acquiring a Box put the receive key ID into the Box state as `target32` (`G2.md:52-62`; action bytes `plan.ts:22-24`; `vault/qps2/README.md:37-45`):

| How the Box is bought | Transaction that installs our key | On-chain result | `startGen` |
|---|---|---|---|
| Primary mint (`deposit` `00`) or `import` genesis (`0A`) | BoxSV's genesis transaction | `owner = keyId(N,0)`, `gen = 0` | 0 |
| **Transfer** (`02`), signed by the seller | The seller's transaction | `owner := keyId(N,0)`, `gen + 1` | that `gen + 1` |
| **Claim** (`09`), no owner signature; our wallet signs the fee input only | Our claim transaction | `owner := keyId(N,0)`, `gen + 1`, `price := 0` | that `gen + 1` |

**Bind algorithm** — at import, at restore, and as part of every signature:
1. Obtain the Box's **owner sequence** `O[0..k]`: the `owner` of every output the Box has had, from its genesis output to its current unspent output (§3.6). `g[p]` is the `gen` of the output that carried `O[p]`.
2. Candidates: every index in the line map, then every index in `[nextLine, nextLine + 1024)`. Compute `id(N) = keyId(N,0)` by compare only, once per candidate.
3. Find every `p` with `O[p] = id(N)`.
   - **None for every candidate**: the Box is on no key of this seed. It is listed as *not holdable here*; nothing is ever signed for it.
   - **More than one**: the receive key ID occurs twice in one Box's history, so the key was consumed by its first stay (QPS2 checks only `target32 ≠ current owner`, `vault/qps2/README.md:146`). Refuse `LINE_CONFLICT`.
   - **Exactly one, at `p`**: `startGen = g[p]`. For `q = p+1 … k` require `O[q] = keyId(N, q − p)` **and** `g[q] = startGen + (q − p)`: every Box transaction raises the generation by exactly one (`G2.md` §4), so the position and the generation must agree, and a gap means an output of the history is missing. The first `q` that fails is the generation at which the Box left this line. If none fails, the Box is **held** and its current key index is `j = k − p`, the same key as `K(N, g[k] − startGen)` of §3.4.
4. If line `N` is bound to another `boxId`: refuse `LINE_CONFLICT`. The second Box is never signed.
5. Only an arrival at `j = 0` makes a Box holdable. A current owner equal to `keyId(N, j)`, `j > 0`, without such an arrival is not explained by this wallet and is refused.

**Decision — derive, then compare, before anything is reserved.** *Why:* D20 (d): a wrong line, a stale index or a reused counter must fail on a public comparison, never at signature time.

### 3.6 Restore: rebuild every line from the backup and the chain
A restored wallet knows `boxSeed`, `nextLine` and the line map **as they were when the backup was written**, which may be older than the chain. For each Box (every record of the registry mirror, plus any `txid:vout` the owner enters):
1. **Locate.** Read the transaction that holds a Box output (`fetchTxHex`); its bytes must be canonical and hash to the id (`parseChainTransaction`, `chain.ts:210-231`). Walk **back** to the genesis output (each step: fetch the transaction named by the input whose previous output is an official Box with this `boxId`), then **forward** from the last known output (`outpointSpent`; the spender is verified the same way, its spending input found with `spendingInput`, `chain.ts:234-236`; the successor is located as in `chain.ts:377-391`) until the outpoint is unspent. Record every `owner` and `gen`. **Never stop at the first owner**: the lost device may have moved the Box after the backup was taken, and a key ID in the middle of a history is what exposes a reused line. About two reads per move of history.
2. **Bind** with §3.5.
3. **Catch the counter up.** A bound line with `N ≥ nextLine` was issued by a device this backup never saw: add it to the map and set `nextLine = max(nextLine, N + 1)`.
4. **Consume what the chain shows spent.** For every key of a bound line whose key ID is the `owner` of a **spent** output and whose ledger record is missing, write a `quarantined` record, reason "spent on chain; bytes not in this backup". The chain is the record of consumed keys (`G2.md:80`); that key never signs here.

Without a chain reader the Boxes stay as the mirror shows them, flagged *not located*; nothing is signed (§6.3).

**Cost, measured on the drafting machine** (Windows x64, one run each, the same one-`createHash`-per-block shape as `lamport.ts:31-33`): 1,000 key IDs in 1.42 s under Electron 45.6.1 (the app's runtime), 2.18 s under Node 24.13.0, 0.43 s under Bun 1.3.9. The 1,024-wide window is about 1.5 s per restore under Electron; one key ID for the chain gate about 1.4 ms.

**Decision — the search window is 1,024 indices beyond the counter.** *Why:* it recovers every Box funded to a receive ID issued after the backup was taken, at a cost a restore can afford.

## 4. Wallet backup container

### 4.1 What it carries
The **payload** (the plaintext inside the container) is one canonical-JSON object with exactly these keys. The byte-exact record schemas, scalar bounds, invariants, reader refusal contract and fixtures are in [wallet-payload.md](wallet-payload.md).

| Key | Type | Content |
|---|---|---|
| `archive` | array | The exact bytes of every owner move this wallet signed: `{ "id": string, "tx": hex }`, ascending by `id`; `id` = `<keyId>.<intentId>`, the name of the ledger's bytes file (`ledger.ts:151`). A claim's bytes are not here: they sit in the Box record's pending move (`claimTxHex`, `service.ts:116-135`). |
| `boxSeed` | hex32 | The seed. |
| `bsv` | object | `{ "address": string, "wif": string }`: the ordinary BSV key as a mainnet WIF (compressed public key) and its address. |
| `createdAt` | string | ISO-8601 UTC time of wallet setup. |
| `ledger` | array | One `LedgerRecord` (`ledger.ts:25-35`) per key ever reserved, ascending by `keyId`. |
| `lines` | array | The Box-to-line map: one line record per issued index, ascending by `index`. |
| `nextLine` | integer | The key counter: highest issued index + 1. |
| `payloadVersion` | `1` | |
| `registry` | array | The Box records of `StoredBox` (`service.ts:150-170`) without `parentTxHex` and without `history[].signedHex` (re-read from the chain or taken from the archive), ascending by `boxId`. |
| `revision` | integer | +1 every time the container is written. Orders two copies of one container. |

Line record: `{ "boxId": hex32|null, "index": integer, "keyIds": [hex32 …], "label": string, "receiveKeyId": hex32, "startGen": integer|null, "state": "issued" | "bound" | "excluded" }`. `keyIds[k−1]` is the key ID of `K(index, k)`. `issued`: the receive key exists, no Box has arrived. `bound`: a Box arrived. `excluded`: skipped (§5.3), never issued.

**Decision — the container is the only durable home of `boxSeed`, the BSV key, the counter and the line map; the file ledger (`keys/`) and `registry.json` stay the device's working copies and are mirrored into it.** *Why:* D20 (c) and (f) need these inside the sealed backup, while the ledger's crash discipline (`ledger.ts:158-201`, `build.ts:336-356`) is tested and should not be re-implemented inside one file.

### 4.2 Canonical serialisation
The payload is UTF-8, no BOM, no trailing newline, under the rules of `canonicalJson` (`bytes.ts:110-139`):
- no whitespace; object keys sorted by UTF-16 code unit (every key is a fixed ASCII name above, so code-point order agrees); no duplicate and no unknown key — a reader refuses them, as `exactKeys` does (`backup.ts:110-117`);
- strings as ECMAScript `JSON.stringify` writes them: only `"` and `\` escaped, control characters below U+0020 as `\b \t \n \f \r` or `\u00xx`, every other character literal UTF-8, lone surrogates forbidden;
- integers only, within ±(2^53−1), as plain decimal digits; larger numbers as decimal strings (the existing `"gen":"0"` convention); `bigint` as a decimal string; `true`, `false`, `null`; arrays in order;
- `reason` and `bytes` of a ledger record are absent when there is no reason and no archived bytes (`ledger.ts:327`); `lost` of a Box record is absent when the Box is not lost.

### 4.3 File layout
Name `dogfood-wallet-backup-<YYYYMMDD>.boxw` by default; the device copy is `<data directory>/wallet.boxw`. A text editor shows `DOGFOODW` then binary. Size: 156 bytes + payload — 484 bytes for an empty wallet, about 0.2 MB more per archived move (hex).

```
FILE   = header ‖ payloadTag ‖ ciphertext
header = magic ‖ formatVersion ‖ fileId ‖ payloadLength ‖ wrapCount ‖ WRAP[wrapCount] ‖ payloadNonce
WRAP   = wrapKind ‖ kdfId ‖ scryptN ‖ scryptR ‖ scryptP ‖ kdfSalt ‖ wrapNonce ‖ wrappedDek ‖ wrapTag
```

| Field | Bytes | Offset | Content (integers little-endian) |
|---|---|---|---|
| `magic` | 8 | 0 | ASCII `DOGFOODW` = `44 4f 47 46 4f 4f 44 57` |
| `formatVersion` | 2 | 8 | `1` |
| `fileId` | 16 | 10 | Random at wallet setup; the same in every copy and in every share file |
| `payloadLength` | 8 | 26 | `uint64`, number of payload bytes, 1 … 2^32−1 |
| `wrapCount` | 1 | 34 | `1` = password form, `0` = sealed-share form; anything else is refused |
| `wrapKind` | 1 | 35 | `1` = scrypt password |
| `kdfId` | 4 | 36 | `1` = scrypt |
| `scryptN` | 4 | 40 | `131072` |
| `scryptR` | 4 | 44 | `8` |
| `scryptP` | 4 | 48 | `1` |
| `kdfSalt` | 16 | 52 | Random, unique per wrap |
| `wrapNonce` | 12 | 68 | Random |
| `wrappedDek` | 32 | 80 | The DEK, sealed under the KEK |
| `wrapTag` | 16 | 112 | GCM tag of the wrap |
| `payloadNonce` | 12 | 128 (35 with no wrap) | Random |
| `payloadTag` | 16 | 140 (47) | GCM tag of the payload |
| `ciphertext` | `payloadLength` | 156 (63) | The payload, sealed under the DEK |

The WRAP fields exist only when `wrapCount = 1`. A reader computes offsets from `wrapCount`, never from fixed numbers.

### 4.4 Keys, associated data, wrong password
- **DEK** — 32 random bytes; seals the payload; never stored in the clear.
- **KEK** — `scrypt(UTF-8(NFKC(password)), kdfSalt, N, r, p, 32 bytes)`; exists only while a wrap is made or opened. Password normalisation is NFKC then UTF-8, as today (`kdf.ts:28-32`). The password is never stored.
- **Wrap**: `wrappedDek ‖ wrapTag = AES-256-GCM(KEK, wrapNonce, DEK)` with **AAD = the 45 clear bytes of the WRAP** (`wrapKind` through `wrapNonce`).
- **Payload seal**: `ciphertext ‖ payloadTag = AES-256-GCM(DEK, payloadNonce, payload)` with **AAD = every header byte before `payloadTag`** (`magic` through `payloadNonce`).
- **Nonce rule**: a fresh random 96-bit nonce for every seal. One DEK seals far fewer than 2^32 times (the NIST SP 800-38D bound for random nonces), so it is never rotated for nonce reasons; a new seed gets a new DEK.
- **Opening order.** (1) Length ≥ 63, magic, `formatVersion = 1`, `wrapCount ∈ {0, 1}`, and `length = 35 + 93·wrapCount + 28 + payloadLength` exactly. (2) `wrapKind = 1`, `kdfId = 1`, `N` a power of two with 2^15 ≤ N ≤ 2^20, `r = 8`, `p = 1` — all checked **before any KDF runs**, so a hostile file cannot force more than 1 GiB or an unbounded delay. (3) `wrapCount = 1`: derive the KEK and open the wrap; a failed tag is **"wrong password or damaged file"** and nothing else is touched. `wrapCount = 0`: the caller must supply the DEK of §4.5; without one the file is refused unread. (4) Open the payload: a failed tag is "damaged file". (5) Parse by §4.1–4.2; `payloadVersion = 1`; `boxSeed` 32 bytes and not all zero; the WIF must produce `bsv.address` (the check `vault.ts:383-387` makes). (6) Every ledger record with `bytes` must find an archive entry whose SHA-256 and length match. Any failure returns nothing and zeroes every buffer, the plaintext included.

**Decision — scrypt replaces PBKDF2-HMAC-SHA-256 (600,000) for the wallet backup.** *Why:* D20 (a) demands a memory-hard KDF; PBKDF2 is not one (`derived-keys.md:29`).
**Decision — `N = 2^17`, `r = 8`, `p = 1`, written in the file.** *Why:* OWASP's minimum scrypt work factor where Argon2id is not available; 128 MiB per guess; `node:crypto` has it (`scryptSync`, `scrypt`) in Bun and in Electron's Node, so no new dependency. **`maxmem` must be passed explicitly.** Measured in all four runtimes: the default (32 MiB) is refused, and so is exactly `128·N·r·p` = 134,217,728; the smallest accepted value was 134,219,776 (Bun, Electron) and 134,220,800 (Node 24.13.0, Python). The reference used `128·N·r·p + 67,108,864`; the build should pass no less than `128·N·r·p + 4,096`.

**Measured** (drafting machine, Windows x64, `scryptSync`, one password, two runs unless one is shown; memory = 128·N·r):

| `N` | Memory | Node 24.13.0 | Bun 1.3.9 | Electron 45.6.1 (Node 24.23.0) |
|---|---|---|---|---|
| 2^16 | 64 MiB | 111 / 118 ms | 116 / 120 ms | 285 / 252 ms |
| 2^17 | 128 MiB | 224 / 229 ms | 273 / 244 ms | 459 / 441 ms |
| 2^18 | 256 MiB | 445 / 440 ms | 478 / 472 ms | 924 / 1012 ms |
| 2^19 | 512 MiB | 1004 ms | 951 ms | 2161 ms |

The KDF runs in the fresh-context worker or through the async form, so the main thread is not blocked.

### 4.5 The sealed two-of-three share form

**D23 (owner, 2026-12-09): not at launch.** Version one of the wallet ships with the one-file password backup only; the wallet refuses the share form as not built (`SHARE_FORM_NOT_BUILT`). This section stays the design of the later addition, and nothing in it is promised to a buyer at launch.
Allowed beside the password form (D20 a). The container is written with `wrapCount = 0`; the DEK is split by the existing Shamir code (`shares.ts:67-89`, GF(2^8), 2 of 3, unchanged) and each share is sealed under the password.
- Share file = canonical JSON (§4.2) plus a final `\n`, with exactly these fields: `{ "cipher": "aes-256-gcm", "container": hex32, "format": "boxsv-wallet-backup-share", "index": 1..3, "kdf": { "name": "scrypt", "n": 131072, "p": 1, "r": 8, "salt": hex32 }, "sealed": { "ciphertext": hex64, "iv": hex24, "tag": hex32 }, "version": 1 }`. `container` is the `fileId` of §4.3; `sealed` holds the 32-byte share. Each share has its own salt and nonce; its KDF values stay within the bounds of §4.4.
- `sealed` = AES-256-GCM(scrypt(password, that share's salt), iv, the 32-byte share) with **AAD = `"boxsv-wallet-share-v1" ‖ fileId ‖ byte(index)`**.
- Restore: password → open any **two** shares with distinct indices whose `container` equals the file's `fileId` → `combineKey` → DEK → payload. A wrong password, a share of another container or one index twice is refused (`backup.ts:263-289` behaves the same today).
- Both forms may exist for one wallet and open the same payload. **A lost password locks both.**

**Decision — plain (passwordless) shares are not a form of the wallet backup.** *Why:* D20 (a): two custodians alone would then co-own every Box, present and future, with no password to brute-force.

### 4.6 The two seals and what each protects
The payload is **the same bytes** in the device copy and in the backup copy. They differ in where the file is and how current it is, not in strength.
- **Device seal** — `<data directory>/wallet.boxw`, sealed as in §4.3–4.4. While the wallet is locked it holds no readable secret. After the owner unlocks (§7.2) the main process holds the DEK, `boxSeed` and derived keys in memory and rewrites the file as records change (§5.2); at lock they are zeroed. Nothing else on the device can open the container.
- **Backup seal** — a copy of the same file, written to a path the owner chooses off the device. It is a **snapshot**: after every receive ID, signature or restored record the device copy is newer. The app shows "backup is N changes behind" and offers *Back up again*. Writing a copy is an **unlocked** operation and re-seals first, so a copy never lags the device's ledger after a crash.

**Decision — version 1 has no device-stored key and no automatic unlock; the password is entered at every app start.** *Why:* a permanent master key must not open from material a thief gets with the files. An operating-system keystore wrap can be added later as a third wrap kind without changing the payload (Q1).

| Threat | Outcome | What the design does about it |
|---|---|---|
| Device files stolen (copy of the data directory) | Records, signed transactions and the sealed container leak; `boxSeed` and the BSV key do not without the password. An exported-but-unbroadcast signed transaction in `keys/` can be broadcast by whoever holds it — true today as well. | scrypt per password guess; no secret in the clear. |
| Backup file stolen, no password | As above, minus the clear records. | scrypt per password guess. |
| Backup file stolen with the password | **Total loss of every Box held now or received until it is moved**, of the signing history and of the ordinary BSV key — which also pays fees, so the theft is self-funding. | §7.6: move every Box to a new seed and sweep the BSV key. Nothing else helps; there is no revocation. |
| Malware on the device | **Total loss**, including at signing time (it can alter what is approved). | Nothing in this spec. A limit, stated. |
| Lost device | Recoverable from the latest backup copy: Boxes re-located by transaction ID (§3.6), counter caught up from funded lines. Receive IDs issued after that copy and not yet funded are unknown. | D20 (f): the backup carries the ledger and the archive. |
| Lost password | Locked forever, in both valid forms. No reset, no 12-word recovery (`KEY-HOLDER.md:8`). | Nothing; by decision. |
| Two devices restored from one backup | Both derive the same keys. If both sign one Box, the chain accepts one transaction and the other is discarded; no key is lost. Both offer the same next receive ID until the counter is caught up from the chain. The gate looks at the chain when the owner signs, not when the transaction is broadcast, so it does not detect a second live device. | §5.4: one active device holds a seed. |

### 4.7 Which backup forms are valid

| Form | Valid for the seed? |
|---|---|
| Password file (§4.3, one wrap) | **Yes — the default.** |
| Sealed two-of-three shares (password **and** two custodians, §4.5) | Yes — after launch (D23); not built in version one. |
| Plain two-of-three shares without a password | **No.** |
| Folder copy of the data directory | **No**: it holds the container only by accident and goes stale silently. |
| Folder copy of the command-line vault (`wif.enc` beside `wrap.key`) | **No**, and it protects nothing: its own runbook says so (`docs/backup-rehearsal.md:84-85`). |

## 5. Key counter and the second-device rule

### 5.1 Where the counter lives
`nextLine` in the payload (§4.1), inside the sealed container. No copy exists in a clear file. An unreadable or missing container is a refusal, never a default: `readJson` today turns a damaged `registry.json` into an empty one (`service.ts:222-229`, `286-291`), which for a counter would mean issuing line 0 again.

### 5.2 When it advances, and the atomic rewrite
The counter advances at one event only: an index is issued or excluded (§5.3, §7.3). Order, in one synchronous step:
1. `c = nextLine`; derive `keyId(c,0)` (compare only); run the check of §5.3.
2. Append the line record; `nextLine = c + 1`; `revision + 1`.
3. Serialise and seal the payload with a fresh nonce, under the DEK already in memory; build the file with the unchanged WRAP.
4. Write it with the existing `atomicWrite` (`service.ts:203-220`): temp file opened `wx`, mode 0600; write; `fsync`; `rename` over `wallet.boxw`; directory `fsync` (a no-op on Windows, `service.ts:197-201`).
5. Only now return the key ID to the caller.

If step 4 fails, the old file is complete and the in-memory counter is re-read from it: the ID was not issued. A crash at any point leaves the old or the new complete file. **An increment is durable before it is used and cannot be lost by a crash.** The same rewrite runs after every ledger transition: through the existing `MoveHooks.afterReserve` and `afterArchive` (`build.ts:69-72`), which the core calls right after `ledger.reserve` and `ledger.archive` (`build.ts:337`, `357`), and once more in the `finally` of every service call that can change the ledger, which covers `burn` and `release`. A crash between the ledger write and the rewrite can only leave the container *behind* the device; at the next unlock the wallet re-seals before anything else.

### 5.3 A receive ID never equals a key ID already in a Box history
Before an index is issued, `keyId(c,0)` is compared with: every `receiveKeyId` and every `keyIds[]` entry of the line map; every owner value in every Box record (`owner`, `history[].toKeyId`, `pending.targetKeyId`); and, when a reader is configured, every owner value of every located Box's history. On a match the index is recorded `excluded`, `nextLine = c + 1` (rewritten as in §5.2), and `c + 1` is tried. A match between two different `(N, j)` pairs would be a hash collision; the case this really catches is **a counter that was already used** — a stale backup or a second device.

### 5.4 Two devices restored from one backup
- Both devices derive identical keys; that is what makes restore possible. They do **not** share ledgers, so neither knows the other's reservations.
- **Signing:** the chain decides. The gate (§6) runs immediately before each reservation. If both devices sign one Box, one transaction confirms and the other is discarded. The losing device re-locates the Box at its successor output, whose key it derives. A `raced` Box is therefore no longer lost for good, although the app marks it so today (`service.ts:1149-1158`). The gate reads the chain when the owner signs, and the owner may broadcast much later, so the gate is no guard against a second live device. **Rule: one active device holds a seed.** After a restore the owner is told to destroy or re-seed the other device. A pinned witness (`G2.md:82`) would make this deterministic; it is not part of this spec (Q14).
- **Receiving:** device B, restored from a copy with `nextLine = c`, would offer index `c` again although device A may have issued it. Funded lines are recovered by §3.6 step 3. **Receive IDs issued on A after that copy and not yet funded are invisible to B and to the chain.** Rule: after every restore the wallet tells the owner to replace the receive ID on every BoxSV order that is not yet filled (Q4).

## 6. The chain gate before signing

### 6.1 What it is
Reads and checks that run in `signAction` **after the owner approves the plan and before `ledger.reserve`**. `signAction` today never calls the chain reader (`service.ts:822-890`); "nothing is signed without fresh chain history" exists only as text (`G2.md:81`). D20 (b) makes it code: **offline signing ends for Boxes — one online check per signature.** No reader means no signature for a derived-key Box (`derived-keys.md:28`).

### 6.2 Algorithm (owner signature)
Inputs: the Box record (`boxId`, outpoint `txid:vout`, stored script and satoshis, line `N`, `startGen`) and the plan's spent generation `g`.
1. **No reader configured** → refuse `CHAIN`. No signature, no reservation.
2. `outpointSpent(txid, vout)` (`GET /tx/{txid}/{vout}/spent`, `woc.ts:90-94`, `250-258`). Throws, or not a well-formed spend status → refuse `CHAIN` (unclear; nothing decided). **Spent**: by this wallet's archived pending transaction → refuse `PENDING` and offer the archived bytes (§6.5); by anything else → refuse `LOST` ("the Box has moved; locate it again").
3. `txStatus(txid)`. Throws or malformed → refuse `CHAIN`. Require `confirmed = true` and `confirmations ≥ 6` (`DEFAULT_MIN_CONFIRMATIONS`, `chain.ts:85`; `G2.md:81`). Otherwise refuse `STATE`: wait.
4. `fetchTxHex(txid)` → `parseChainTransaction` (`chain.ts:210-231`). Output `vout` must be an official Box of the pinned collection with the same `boxId` (`parseBoxScript`, `recogniseBox`), and its script and satoshis must equal the stored ones byte for byte. Otherwise refuse `STATE`: the local record is stale; re-import.
5. From that script read the on-chain `owner` and `gen`. Require `gen = g` and the plan's spent script to equal it. Otherwise refuse `PLAN`: plan again.
6. `j = gen − startGen`; require `0 ≤ j < 2^32`; compute `keyId(N, j)` (compare only); **require it to equal the on-chain `owner`**. Otherwise refuse `LINE`: never sign with a key that is not the owner.
7. Require the ledger to hold **no** record of that key ID (`ledgerStateOf` = `null`, `service.ts:358-365`) and the Box to have no pending move. Otherwise refuse as today (`service.ts:838-840`).
8. Steps 2–4 **are** the "no conflicting unconfirmed spend" check: an unconfirmed spender of the outpoint makes step 2 answer *spent*, and this wallet's own earlier signature makes step 7 refuse.
9. Pass. Continue in the existing order: quote, `ledger.reserve` (durable), container rewrite, `deriveBoxKey`, sign, `ledger.archive` (durable), container rewrite (`build.ts:336-356`).

Answers are not cached between the plan and the signature, nor between signatures. If the chain changes after a pass and before the broadcast, the chain decides as today; no read can remove that window.

### 6.3 Every failure

| Case | Result |
|---|---|
| No reader configured | No signature, no reservation (`CHAIN`). |
| Reader unreachable, timeout (30 s, `woc.ts:28`), HTTP error, throttled past the retries | No signature, no reservation (`CHAIN`). An unclear answer is never a pass. |
| Outpoint spent by another transaction | No signature (`LOST`); the Box is re-located. |
| Outpoint spent by our archived transaction | No new signature; the archived bytes are offered. |
| Fewer than 6 confirmations, or unconfirmed | No signature (`STATE`). |
| Bytes do not hash to the txid, or the output is not the recorded Box | No signature (`STATE`). |
| On-chain generation ≠ planned | No signature (`PLAN`). |
| Derived key ID ≠ on-chain owner | No signature (`LINE`). |
| Ledger record for the key, or a pending move | No signature (`KEY_USED`, `QUARANTINED`, `PENDING`). |

In every row the ledger and the container are untouched, because the reservation comes after the gate.

### 6.4 Interaction with the sign-only posture
The app still signs and exports by default and broadcasts only on the owner's switch, to the BSV test network (`service.ts:1065-1067`, `woc.ts:266-268`). The gate adds **reads, not sends**: three requests per owner signature. The Settings text "only when you ask for it" (`SettingsScreen.tsx:44-49`; `desktop/README.md:70-72`, `119-120`) becomes "…and before every signature". A claim carries no owner signature (`executeClaim`, `build.ts:365-371`), so it has no Lamport gate; its target must be an `issued` line, marked `bound` when the claim is signed. The `--smoke` run and the UI drive sign offline today and need a scripted reader that answers the gate (`ScriptedReader` in `src/boxsv/core/test-support/scripted-reader.ts`, as `desktop/test/chain.test.ts` uses).

### 6.5 A restored wallet offers archived bytes instead of signing again
On restore the ledger and archive of the container are materialised into `keys/` (§7.5), so the ledger answers as on the device that signed. For the Box's current key: `signed` or `released` with bytes → the Box shows its pending move and *Export again (same bytes)* (`service.ts:912-952`); `reserved`, or `quarantined` without bytes → the key is burned, the Box is locked, nothing is retried (`ledger.ts:181-190`); a claim → its bytes come from the Box record's pending move (`claimTxHex`). Those bytes are retrieved, never signed again (`KEY-HOLDER.md:8`). If the chain shows that transaction confirmed, §3.6 relocates the Box to its successor, whose key has no record.

### 6.6 One more look when the signed file is handed over
When a signed file is exported, and again immediately before any broadcast through the app, the wallet reads `outpointSpent` once more. If the Box's outpoint shows a spend that is not the pending transaction of the Box record, the hand-over is stopped with *"Do not send this file: this Box has already moved. Locate it again."* A second signature made with the same one-time key must never reach the network. This is what makes a second device, or an older exported file, harmless in the common case; it cannot see a signature that was never sent, which is why §5.4 keeps the rule *one active device holds a seed*. It depends on Q5: the spent lookup must report unconfirmed spends (proven in G3).

## 7. Lifecycle flows

### 7.1 Wallet setup
1. Create the BSV key (`PrivateKey.fromRandom()`), `boxSeed`, `DEK`, `fileId`, the KDF salt and the nonces. Payload: `nextLine = 0`; `lines`, `ledger`, `registry`, `archive` empty; `revision = 0`.
2. The owner reads and ticks one sentence: *"Your backup is the only way back in. Lost computer and lost backup means locked forever. Anyone with a copy of your backup and your password owns everything in this wallet, now and later. There is no reset."* (D20 g; the wording of the design page `desktop/design/whole-app/setup-1.html`, to be used word for word.)
3. The owner chooses the form (password by default, or sealed shares — the password only in version one, D23; the design pages are `setup-2.html` and `setup-2-shares.html`), enters the password twice, and picks where the backup is written, off this device.
4. The file is written, **read back from disk**, and opened in the fresh-context worker (`node:worker_threads`, `fresh-context.ts:21`) from those read-back bytes. The worker reports only `{ bsvAddress, receive0KeyId = keyId(0,0), payloadSha256, revision }`; the creating process compares all four with its own. **On any difference the seed is destroyed: no wallet exists and no receive ID is shown.** (D20 a: proven by a real restore before the wallet holds funds or issues a receive ID.)
5. The device copy `wallet.boxw` is written from the same bytes. The wallet is *set up, locked*.
6. No Box is imported and nothing is planned before step 4 has passed.

### 7.2 Unlock for a session
1. The owner enters the password. The service reads `wallet.boxw` — or a file the owner picks when the device copy is missing, which is a restore (§7.5) — and runs the opening order of §4.4, zeroing the KEK and the plaintext buffer after parsing.
2. Held in the main process until lock: `DEK`, `boxSeed`, `nextLine`, the line map, the BSV key (when needed). The JavaScript strings that `JSON.parse` produces (the WIF, the hex seed) cannot be zeroed — a limit that already applies (`core/README.md:354-355`).
3. Reconcile, using the **device marker**: the data directory's `settings.json` (clear, not secret) remembers the `revision` of the last container this device wrote. Marker newer than the file's `revision` → the file is older than this device: refuse. Marker equal or older, and the device's ledger holds records the file lacks (a crash between a ledger write and its rewrite) → adopt the device's records and re-seal before anything else. No marker and a non-empty device ledger → provenance unknown: refuse.
4. Lock on owner action, on exit and after an idle timeout (15 minutes by default; Settings offers 15 minutes or 1 hour; lock also on system sleep — decided, §10.0); zero every buffer. A call that needs the seed while locked is refused `WALLET_LOCKED`.

### 7.3 Receive a Box
1. *Receive*: `issueReceiveId()` (unlocked) runs §5.2 and returns `keyId(c,0)`.
2. The owner pastes it into BoxSV. The line is `issued` and waits.
3. When the Box exists, the owner locates it by `txid:vout` through the reader (`importBoxFromChain`, `service.ts:1035-1048`) or pastes the holding transaction. The bind algorithm (§3.5) runs; the line becomes `bound` with its `startGen`; the container is rewritten.
4. **A claim is different.** The listed Box is imported first; the plan's target is an `issued` line; when the claim is signed the line is marked `bound` with the successor generation as `startGen`, and the claim's bytes stay in the Box record's pending move (§4.1).

### 7.4 Move a Box
Plan as today (`planAction`, `service.ts:764-812`), with the next owner computed: `keyId(N, j+1)` for the seven actions that keep the Box; for a transfer, either an external key ID the owner confirms or one of this wallet's `issued` receive keys. **There is no backup step.** On approval: gate (§6) → reserve → sign → archive → export, the last three as today (`service.ts:912-952`).

### 7.5 Restore on a new device
1. Start with an empty data directory; choose *Restore*; pick the backup file (and two shares in that form); enter the password.
2. Open the container (§4.4). If the data directory already holds ledger records the container lacks → refuse: the backup is older than this device.
3. Materialise: every archive entry to `keys/<id>.tx`, every ledger record to `keys/<keyId>.json`, the registry mirror (Box records with their pending moves) to `registry.json`; then `KeyLedger.open` reconciles as after a crash (`ledger.ts:158-201`). The file becomes `wallet.boxw`, the device marker is set to its `revision`, and the wallet is unlocked.
4. §3.6 for every Box, through the chain reader. **boxsv.com is not needed** (D20 h): a Box is found from any transaction ID that ever held it, because the history is walked on the chain (`KEY-HOLDER.md:10`).
5. The counter and the map are caught up; the container is rewritten.
6. Boxes whose line cannot be recovered are listed as *locked* (§7.7).

### 7.6 Replace the backup after a suspected leak
- **Only the password may be known; no file copied** → change the password: a new salt and a new wrap of the same DEK. Seed and Boxes stay. Costs nothing.
- **File and password may both be known, or the device had malware** → **move every Box to a new seed**: set up a new wallet (§7.1) with a new `boxSeed` and a new BSV key; unlock the old one; for each held Box issue a receive key on the new wallet and transfer the Box to it from the old wallet.
  - Cost: one signed move per Box, paid by the old wallet's fee key. The brief's reference size is 85,746 B per move (the slice-2b `open` size, `G2.md:97`), about 7,631 sats at 0.089 sat/B; the current contract artifact measures 100,039 B for a transfer (`G2.md:98`, `vault/qps2/README.md:73`), about 8,903 sats. For all 201 launch Boxes that is about 1.53 million or 1.79 million sats. The fee actually paid is quoted from the assembled transaction (`build.ts:250-282`). Design pages use the transfer size: 100,039 B, about 8,903 sats at 0.089 sat/B (decided, §10.0); the ten-move allowance of D13 is re-based on the final contract at G5.
  - A PACKED Box cannot be transferred (`G2.md:55`): it costs a seal and a transfer, two moves, and a manifest hash.
  - Every move needs the gate and confirmations; moves on different Boxes are independent.
  - After the last move confirms, the old seed cannot move any Box. **Old receive IDs stay dangerous**: a Box later delivered to an old receive ID is co-owned by whoever holds the old backup. Replace them on open orders (Q4).
  - The old BSV key is in the same container and a Box move does not rotate it. **Replace therefore also signs one ordinary transaction that sends the whole balance of the old key to the new wallet's address** (built with the existing transaction builder, quoted before the owner approves, exported like a Box move). Until that transaction confirms, the old key's funds stay exposed.

### 7.7 Boxes whose key line cannot be recovered
A Box is shown as **locked — this wallet cannot sign for it** when its owner matches no key of the seed (it was sold, or it sits on a key of a previous seed because the move never finished), when its receive key ID occurs twice in its history (§3.5), or when its line is bound to another Box. Nothing is signed and there is no reset (`KEY-HOLDER.md:8`). If an older backup of the same seed exists, restoring it on another device and moving the Box onto a new line is the only route.

## 8. What is removed and what replaces it
D20 (i): the random per-Box key path is **removed**, not carried. Lines are at `ce81c1b`.

| Existing | Where | Replacement |
|---|---|---|
| `generate()` for a receive key; `prepareReceive` | `service.ts:567-589` | `issueReceiveId` (§5.2, §7.3); `derive.ts` (§3.3) |
| `writeBackupFiles`, `proveMade`, `backupTargets`, `validateVariant`, `readBackupSource`, `backupBox`, `restoreRegisteredKey` | `service.ts:591-701`, `893-905` | Removed. Container seal and open (§4); the unlock session (§7.2) |
| `StoredBackup`, `StoredKey`, `RegistryFile.keys`, `listKeys`, `KeyDto`, `BackupDto` | `service.ts:101-114`, `172-176`, `406-412`, `556-559`; `types.ts:25-48` | Line records in the container; a public `listLines` (index, receive key ID, state, Box) |
| "No verified backup" blocker and `NO_BACKUP` | `service.ts:755`, `840` | Removed. New refusals: `WALLET_UNSETUP`, `WALLET_LOCKED`, `LINE`, `LINE_CONFLICT` |
| Target must be a backed-up key | `service.ts:735-746` | Target is computed: `keyId(N, j+1)`; a transfer may go to an external ID or an `issued` receive key |
| `fromSecrets`; `fromSeed` without a length check; "only constructor a wallet uses" | `lamport.ts:100-105`, `80-94`, `70` | §3.3 |
| `backup.ts` with `boxsv-lamport-backup`, `boxsv-lamport-backup-sealed-share`, `boxsv-lamport-backup-share`; `backup-worker.ts` | `backup.ts:25-29` | `wallet-container.ts` (§4) and a container worker. The three formats are retired |
| PBKDF2 key derivation | `kdf.ts:40-44` | scrypt (§4.4). `seal` and `open` stay, now with AAD |
| `shares.ts` | `shares.ts` | **Kept unchanged.** Only the plain-share file type goes |
| `testKey` from a string seed; string-seed cross-language vectors | `fixtures.ts:43-46`; `lamport.test.ts:34-44`; `testdata/boxsv/xlang-vectors.json` | 32-byte seeds. The vectors must be regenerated (Q2) |
| Screens: `BackupFlow` (three variants per key), `Receive`, "Current key / backup verified", "NO verified backup – cannot move", key pickers filtered by `backupVerified`, per-key password prompts | `BackupFlow.tsx:7-20`, `95`, `262-319`; `BoxDetail.tsx:151-184`; `Boxes.tsx:42`, `59-67`; `ActionFlow.tsx:50-52`, `207-222`, `288-294` | Wallet setup, unlock, back up again, replace, restore (§7); one wallet password prompt; the line list |
| `FirstRun` = warning only | `FirstRun.tsx:30-45` | The warning plus wallet setup (§7.1) |
| `copyReceivingId` requires `backupVerified` | `index.ts:131-137` | Requires an `issued` line |
| A `raced` Box is lost for good | `service.ts:1149-1158` | The losing device re-locates the Box at its successor output, whose key it derives (§5.4) |
| The owner key reaches the core ready-made and is opened after the reservation | `service.ts:868-870`; `build.ts:326`, `340` | The core receives a deriver and derives the key after the reservation (§3.3) |
| Bridge methods `prepareReceive`, `backupBox`, `listKeys` | `api.ts:25-28` | `walletStatus`, `setupWallet`, `unlock`, `lock`, `issueReceiveId`, `listLines`, `writeBackup`, `restoreWallet` |
| Tests built on per-key backups | `desktop/test/service.test.ts:165`, `195-207`; `chain.test.ts:107`, `185-200`; `drive-journey.ts:94-98`, `161-176` | Rewritten on §9 |
| Rules for per-key backup and default plain shares | `desktop/README.md:18-22`, `29`; `core/README.md:227-253` | Rewritten from this spec |
| Command-line vault and its folder-copy rehearsal | `src/vault.ts:26-70`; `scripts/backup-rehearsal.ts`; `docs/backup-rehearsal.md` | **Not changed.** It never holds `boxSeed` and is not a valid form (§4.7) |

## 9. Vectors and tests

### 9.1 Worked vectors, computed for this draft
Two independent implementations written from §3–§4 — `node:crypto` under Node 24.13.0, Bun 1.3.9 and Electron 45.6.1, and Python 3.14 with `hashlib`, `hmac` and `cryptography` 50.0.2 — gave byte-identical values on the drafting machine. **The coordinating engineer then rebuilt the text's examples from scratch with a fifth implementation** (Python `hashlib`/`hmac` and `cryptography` AESGCM, written from §3–§4 only): the HKDF case, D1, D3, D4, D5, and C1's file SHA-256, `wrappedDek` and `payloadTag` all match; a wrong password and a flipped `scryptN` byte are refused. **The build must reproduce them from this text and publish them with its own independent implementation.** Every seed here is a published fixture: never fund.

KDF checks: HKDF-SHA-256, RFC 5869 test case 1 (`IKM = 0x0b × 22`, `salt = 000102…0c`, `info = f0f1…f9`, `L = 42`) → `3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865`. scrypt, RFC 7914 §12 (`P = ""`, `S = ""`, `N = 16`, `r = 1`, `p = 1`, `dkLen = 64`) → `77d6576238657b203b19ca42c18a0497f16b4844e3074ae8dfdffa3fede21442fcd0069ded0948f8326a753a0fc81f17e8d3e0fb2e0d3628cf35e20c38d18906`.

Derivation. `seed A` = `000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f`; `seed B` = `ff` × 32.

| Id | boxSeed | N | j | keySeed | secret[0][0] | secret[255][1] | key ID |
|---|---|---|---|---|---|---|---|
| D1 | A | 0 | 0 | `2af97e9c0c835f34fa9b328a3bc3195c1652fb402b996adfc13b8c18c7a74de0` | `f7e64043c9218a95136162a97fd5b74a5e88110a8d2b5baa68fd0c6e600711c4` | `86c6ef019ba7bcefcc2394dbf75f6b122947c35bfdb50cc4bb175d94df7c4fb9` | `efc8dbfbcadbb7a57dcc0bf5c9e6f95745d2e325819c84fb2fc006fe4dfd020b` |
| D2 | A | 0 | 1 | `eb4c1f4915ad693603e9e30df7fc2cdaae800b1a0ae72678ad872674d240968a` | `bc9c5e8743aad5eed54b2cb840a3d77f54e285f72a9944f27c68f97bda055a62` | `28d6687bc6fc171d264360aa10934d8f4184ec617b4dd13b632edb349b4d687f` | `3c518ca17df1bd810d29bfb57ee7f8951c60ec4e7b4ec9af776a42a441181b6a` |
| D3 | A | 1 | 0 | `936ad2eb55c5421fdf446803f6a7929e8286282dbf7f3956a2bcd452c0e46483` | `05e19298aa1802c40f6b798cfb8a6b5096f7ab1e1f3e3646117029108da356a1` | `e7551520282d5754320763c230ac0a647a6027667fa045356cf5ef507c85fb4a` | `f27c5fae08376673dc0c2b17ea2a9eb489b08003add51c8d477bb84c2f3f6b8c` |
| D4 | A | 4294967295 | 4294967295 | `50fb98b4ddbb169609fe19da70e3a582376112b2e8cd77400115282f7b930f59` | `e75c6934dd317069f5c99e8bc90ccf1887fd975a0becfd4b940c9646f8d9abbf` | `e1720784d423014e4111749ba41c5f50fc6370796c5ad20cbc12f7d56cccccaf` | `2e5451abceb823e5a27a0747684897e0267b09d700a0666ac5f951c301b3875c` |
| D5 | B | 0 | 0 | `9ee1e8f64b290bd5c3ed2e996aa2ef4abae9ecc50ddafe50e79dd02c0780bba2` | `19f3efe837db8280706c2b18df7d8f5aa728e65831fb813dac39652319173298` | `8b29d3e82f137921ca021195d8ead71ecb698d1d185a05131c5495cfec041239` | `e0da4d181f31240c0879bf99855079fc97d05aa9c13c2f605efc5d63857edda0` |

`fromSeed` must reject seeds of 0, 1, 31, 33 and 64 bytes; the reference accepts 32 only.

Container C1 (password form). `fileId = 000102030405060708090a0b0c0d0e0f`; `DEK = 202122232425262728292a2b2c2d2e2f303132333435363738393a3b3c3d3e3f`; `kdfSalt = 101112131415161718191a1b1c1d1e1f`; `wrapNonce = 303132333435363738393a3b`; `payloadNonce = 404142434445464748494a4b`; password `correct horse battery staple`; `N = 131072, r = 8, p = 1`. The payload is this 328-byte string (the BSV pair is the public test scalar 1):
```
{"archive":[],"boxSeed":"000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f","bsv":{"address":"1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH","wif":"KwDiBf89QgGbjEhKnhXJuH7LrciVrZi3qYjgd9M7rFU73sVHnoWn"},"createdAt":"2026-12-08T00:00:00.000Z","ledger":[],"lines":[],"nextLine":0,"payloadVersion":1,"registry":[],"revision":0}
```
Expected file: length **484** bytes; SHA-256 `bed7d2796d15ece4693f0faf391497cad82f226e1512a26ba727e8cff47a007a`; `wrappedDek` `84352e04c66e391fcb5d1eef796a241f390e51022e16b5d14011692c4a06ea76`; `payloadTag` `1a6e8d2fe3aae2049ab7a84ab97c7017`; payload SHA-256 `8d369467faa023948d9c43bb52262f4639fa770ade3f449c80ecb71426f06c2b`. The reference refuses: a wrong password; one flipped byte in each of magic, version, `fileId`, `payloadLength`, `wrapCount`, `scryptN`, `kdfSalt`, `wrapNonce`, `wrappedDek`, `wrapTag`, `payloadNonce`, `payloadTag` and `ciphertext`; a file one byte short; a file one byte long — 16 refusals, identical in all four runtimes.

### 9.2 Vectors to publish and reproduce independently
- **C2** sealed-share form with fixed coefficients, salts and nonces: the three share files' text and hashes, and the restored DEK. **C3** a payload with one archive entry and one non-ASCII label (canonical JSON). **C4** every refusal of §4.4 and of §4.5.
- **L1 Box bought by transfer**: genesis deposit to a seller key; the seller's transfer to `keyId(0,0)`; expected `startGen = 1`; the buyer's next move signs with `keyId(0,1)`.
- **L2 Box bought by claim**: the seller lists; the buyer's claim installs `keyId(1,0)`; expected `startGen`; the next move signs with `keyId(1,1)`.
- **L3 Full restore**: a container snapshot; a fresh data directory; a scripted reader with the history of L1 and L2 and one move made after the snapshot. Expected: lines rebound, archived bytes offered, counter unchanged.
- **L4 Two devices**: B is restored from an old copy; A has issued and funded line `nextLine`; B's catch-up binds it and advances the counter. Both then sign one Box: one transaction confirms; the loser re-locates it and signs its next move with `keyId(N, j+1)`.
- **L5 Reused counter**: a container edited to a lower `nextLine`; the next receive ID equals an owner in a Box history → excluded, never issued.
- **L6 Wrong password**; **L7 a tampered byte** (C4); **L8 an empty or short seed rejected**.
- **Derivation negatives**: salt `BoxSV/key/v2` or info `Lamport` gives a different key ID; a swapped `N`/`j` gives a different key ID.

### 9.3 Negative tests
- **Two Boxes can never share a key line**: (a) two Boxes whose owner is `keyId(N,0)` for one `N` → the second import is `LINE_CONFLICT` and nothing is signed; (b) a Box whose current owner is `keyId(N,j)` while line `N` is bound to another Box → refused at bind and at the gate; (c) a plan whose target equals a key ID in any Box history → refused; (d) L5; (e) one receive key ID twice in a Box's history → refused.
- **No file under the data directory ever contains a secret.** After setup, unlock, receive, bind, plan, sign, export, lock, restore, seed replacement and every crash point of `ledger.ts`, every file under the data directory — recursively, including `*.tmp-*`, `registry.json` and `events.jsonl` — is searched for: the 32 raw seed bytes; their lowercase and uppercase hex; the raw DEK and its hex; the first secret element of every derived key; the BSV private key's 32 raw bytes; its WIF. **No hit is allowed in any file.**
- **The gate**: no reader; a reader that throws; HTTP 500; spent by another transaction; spent by ours; 0 and 5 confirmations; bytes that do not hash to the txid; a changed script; a changed generation; a wrong derived key ID; a ledger record; a pending move. Each: no signature, **and the ledger and the container are byte-identical before and after**.
- **Crash points of the counter**: after the temp write, before the rename, after the rename. The counter is the old or the new value: never lost, never issued twice.
- **Existing gates stay**: cross-language Lamport vectors, the interop gate against the pinned contract, the chain-watch tests (`core/README.md:312-328`).

## 10. Open questions

### 10.0 Decisions on the drafter's questions (glm lane, 2026-12-08 23:05 PST)

| Question | Decision | Who may change it |
|---|---|---|
| Q1 device seal | **Password at every app start; no key stored on the device; no automatic unlock in version 1.** Reason: a permanent master key must not open from files a thief gets with the device. An operating-system keystore wrap can be added later as a third wrap kind. | The owner (convenience against security) |
| Q2 vectors | **Committed cross-language vectors stay untouched.** Runtime keys go through a strict 32-byte constructor (`fromSeedBytes`); the vectors keep their string seeds through a test-support-only `fromTestSeed` (§3.3). | Nobody without re-opening G1 |
| Q3 compare before reserve | **Accepted.** The compare-only derivation never signs and is zeroed; the signing-capable key is still derived only after the durable reservation. Flagged for the protocol lane. | The protocol lane |
| Q4 unfunded receive IDs | **Residual risk accepted, with copy.** A receive ID is shown for one purchase only; after any restore the wallet says: *Backed up or restored? Take a new receive ID for your next Box.* BoxSV takes the receive ID at checkout, so an unfilled order holds none. | The owner |
| Q5 mempool spends | **Must be proven in G3** with one live read-only test before the gate is called complete. | — |
| Q6 BSV key in the container | **Kept in (D20: everything).** Replace also signs a sweep of the old key's balance to the new wallet (§7.6). | — |
| Q7 password minimum | **At least 12 characters or 6 words, no composition rules, a warning below that.** Shown in plain words at setup. | The owner |
| Q8 scrypt cost | **`N = 2^17` stays for version 1** (OWASP minimum, about 0.45 s per unlock under Electron, 128 MiB). The value is in the file and the reader accepts up to `2^20`; G7's reviewer may raise the default to `2^18`. Low-memory machines are refused with a clear sentence, not silently weakened. | G7 |
| Q9 session | **Lock after 15 minutes idle by default; Settings offers 15 minutes or 1 hour; lock on system lock, sleep and exit.** Never during a flow. | The owner |
| Q10 fee reference | **100,039 B per transfer, about 8,903 sats at 0.089 sat/B.** D13's ten-move allowance is re-based at G5. | G5 |
| Q11 command-line vault | **The desktop wallet creates and owns its own BSV key and its own data; the command-line agent vault is untouched and never holds `boxSeed`.** Using one wallet for both is a later design, not launch. | The owner |
| Q12 legacy Boxes | **No Box has been sold (pre-launch), so nothing is migrated.** The owner confirms; if wrong, D20 (i) is revisited before `generate()` leaves the runtime path. | The owner |
| Q13 real collection | **Known G5 item:** a production collection needs its own artifact and pin before anything is used for real. | — |
| Q14 witness | **No pinned witness at launch.** The rule *one active device holds a seed* plus §6.6 carry the two-device case. | G7 |
| Q15 stale backup | **Reminder only** ("backup is N changes behind"); no action is refused. The one mandatory proof is at setup. | The owner |
| Q16 re-seals | **Three re-seals per signature accepted for version 1** (correctness first); measure before optimising. | — |
| Q17 search window and catch-up | **Agreed as written** (1,024 indices; counter caught up from funded lines). | The protocol lane |
| Q18 device marker | **Agreed as written.** | The protocol lane |

**Owner approval (2026-12-09 07:30 PST).** Shown the four defaults glm had chosen for him in the D20 design report, the owner answered *"I'll go with your recommendations"*: **Q1** (password at every app start), **Q7** (at least 12 characters or 6 words), **Q9** (lock after 15 minutes idle) and **Q15** (a stale backup is a reminder only) are approved as written and stay changeable by the owner alone. Q12 is a fact rather than a recommendation and still waits for the owner's explicit word.

### 10.1 The drafter's questions, as asked
1. **Device seal.** Version 1 asks for the password at every app start and stores no key on the device. Does the owner want automatic unlock on one device (a third wrap kind under the operating-system keystore, Electron `safeStorage`/DPAPI, injected as an interface so `service.ts` stays free of Electron imports)? It weakens "device files stolen" from *needs the password* to *needs the Windows account*.
2. **The 32-byte rule breaks the committed cross-language vectors.** `fromSeed` is called with UTF-8 strings by `fixtures.ts:43-46`, `lamport.test.ts:34-44` and `testdata/boxsv/xlang-vectors.json` (pinned by hash, `core/README.md:73`). Regenerate them in `vault/qps2/xlang/sign.py` with 32-byte seeds and re-pin (cross-repository work, before the wallet core), or keep a test-only string-seed helper outside the audited path?
3. **Compare before reserve.** A key ID cannot be computed without the 512 secrets, so "derive, compare, destroy" runs before `ledger.reserve` (§3.3). Does the protocol lane accept this under "reserve before the secret is opened" (`KEY-HOLDER.md:8`), or must the gate compare against the public key IDs cached in the line record and derive only after the reservation?
4. **Unfunded receive IDs are invisible.** A receive ID issued by a lost or second device, pasted into BoxSV and not yet minted can be neither found on the chain nor excluded. Can BoxSV replace the receive ID on an unfilled order? If not, the exposure in §5.4 stays.
5. **Strength of "no conflicting unconfirmed spend".** Whether WhatsOnChain's spent lookup reports mempool spends is not established by the repository (U2): `SpentStatus` has no confirmed-or-mempool field (`chain.ts:63-67`), and the endpoint was never called live (`core/README.md:305-310`). It needs one live read-only test in G3 before the gate is called complete.
6. **The ordinary BSV key in the same container.** The fee allowance (D10/D13) is locked to that key, so a stolen backup with its password is self-funding (`derived-keys.md:30`). Keep it in (D20: everything), and should *replace the backup* also rotate it and sweep its funds?
7. **Password minimum.** Proposed: at least 12 characters or 6 words, no composition rules, with a warning below that. scrypt at 0.45 s per guess cannot rescue a weak password.
8. **scrypt cost.** `N = 2^17` is about 0.45 s under Electron here (128 MiB). Raise to 2^18 (about 1 s, 256 MiB) for launch? And what is the floor for low-memory machines?
9. **Session timeout.** 15 minutes idle, and lock on system sleep: agreed?
10. **Fee reference.** The brief says an owner move is 85,746 B; the current artifact measures 100,039 B. Which number do the design pages use?
11. **The command-line vault.** This spec gives the desktop wallet its own BSV key created at setup and leaves `src/vault.ts` alone. Should the two share one key and one directory instead?
12. **Legacy Boxes.** D20 (i) states that no QPS2 Box exists on mainnet; the repository cannot confirm it (U5). Confirm on chain before `generate()` leaves the runtime path. The G3 testnet rehearsal collection is assumed to be re-minted.
13. **Real collection.** The wallet recognises official Boxes of the fixture collection only (`collection.ts:3-9`, `13-19`): not production constants. A real collection needs its own artifact and pin before any of this is used for real.
14. **Witness.** Derived keys make a second device cheap. Should a pinned witness (`G2.md:82`) be required at launch so that two-device signing is deterministic?
15. **Stale backup reminder.** The off-device copy goes stale after every change. Is "backup is N changes behind" enough, or should some actions refuse until the owner has backed up again?
16. **Three re-seals per signature.** The ledger mirror is rewritten after the reservation, after the archive and once more in the caller's `finally` (§5.2). Accepted, or is one write preferred?
17. **Search window** of 1,024 (§3.6) and the **counter catch-up** rule: agreed?
18. **Device marker.** `settings.json` remembers the `revision` of the last container the device wrote (§7.2). It is a clear file that `readJson` reads with a fallback to empty (`service.ts:222-229`); a missing marker with a non-empty device ledger is a refusal. Agreed?

### 10.2 Where the existing code contradicts this spec
- `lamport.ts:70` and `fixtures.ts:43` say real keys come only from `generate()`; §3.3 makes `deriveBoxKey` the only source of Box keys.
- `fromSeed` accepts an empty seed (`lamport.ts:80-94`), which gives a key ID anyone can recompute; §3.3 requires 32 bytes for every runtime key (vector path excepted, §3.3 item 2).
- `signAction` never reads the chain (`service.ts:822-890`), and the app tells the owner the chain is read only on request (`SettingsScreen.tsx:44-49`); §6 reads it before every signature.
- The default backup in the UI is plain shares (`BackupFlow.tsx:27`, `desktop/README.md:29`); §4.7 makes it invalid.
- `BackupFlow` says existing copies are not revoked (`BackupFlow.tsx:122`, `165`); under one seed an old copy never goes stale (`derived-keys.md:27`).
- A damaged registry reads as empty (`service.ts:222-229`); §5.1 requires a refusal.
- `proveBackupInFreshContext` needs Bun's `Worker` (`backup.ts:342`) and cannot run under Electron; the container proof must follow the desktop's `node:worker_threads` path (`fresh-context.ts:1`, `10-11`).

### 10.3 Not determined from the code
- **U1.** Which operating-system primitive `randomBytes` calls under Bun and under Electron's Node.
- **U2.** Whether the WhatsOnChain spent lookup includes unconfirmed transactions (Q5).
- **U3.** scrypt and derivation timings on hardware other than the drafting machine.
- **U4.** Whether the operating-system keystore route of Q1 is available and acceptable; nothing in the repository uses it.
- **U5.** That no QPS2 Box exists on mainnet (Q12); the repository cannot show it.
- **U6.** The text of D10/D13: taken from `derived-keys.md:45`, not from the decisions themselves.
- **U7.** Whether a buyer knows a Box's `boxId` before minting; it changes nothing in the derivation (§2) but matters for Q4.
