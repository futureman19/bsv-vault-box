# Wallet payload schemas (version 1)

**Status: normative appendix to `derived-keys-spec.md` §4.1–4.2, written against dogfood-wallet `main` `447d74eb17fe83921db38c3c285f7a198e3014d5` (`447d74e`).** The source of truth is the shipped validator in `src/boxsv/core/wallet-container.ts` and the store constants in `desktop/src/main/wallet-store.ts` at that commit. This appendix describes what that reader accepts; it does not add a production rule. Where earlier prose differs, §8 lists the difference and this appendix follows the code.

The fixtures below reuse only the published C1 fixture and the existing independent-reader fixture values. They are disposable, unfunded examples; nothing here signs or broadcasts a transaction.

## 1. Common encoding and refusal rules

The payload is one JSON object. **Required** means the own property must be present. **Optional** means it may be absent; if present, it must have the stated type. `null` is accepted only where the field table says so. There is no general coercion from strings to numbers, from arrays to objects, or from `null` to an optional field.

Every fixed record has exactly its listed required and optional keys. An unknown key refuses with `<path>.<key> is an unknown field`; a missing required key refuses with `<path> is missing the field <key>`. At the top level the paths are respectively `<key>` and `the payload`. This applies recursively to `bsv`, archive entries, ledger records and their `bytes`, line records, registry records and their `outpoint`, pending moves and their `successor`, history entries, and `lost` and its `outpoint`. **The sole exception is the contents of `pending.watch`:** `watch` itself must be an object or `null`, but the validator does not constrain its nested keys or schema.

| Name used below | Exact JSON representation and bounds | Refusal after the schema prefix |
|---|---|---|
| object | A non-null object, not an array. | `must be an object` |
| array | A JSON array. Its length is bounded only by the container's byte limit unless a field says otherwise. | `must be an array` |
| text | A JSON string. Empty text is accepted unless a field gives a length. Length means ECMAScript UTF-16 code units. Lone surrogates are rejected by canonicalisation (C09). | `must be text` |
| integer | A JSON number for which `Number.isSafeInteger` is true, in `0..2^53-1` unless a narrower bound is given. Negative, fractional, non-finite, numeric-string and Boolean values are not integers. | `must be an integer` |
| hex | A non-empty string of an even number of lowercase `0-9a-f` digits. No `0x`, uppercase, odd length or empty string. | `must be an even number of lowercase hex digits` |
| hex32 / hex20 | Exactly 32 / 20 bytes of lowercase hex (64 / 40 digits). | `must be 32 bytes of lowercase hex` / `must be 20 bytes of lowercase hex` |
| decimal | A JSON string matching `^[0-9]{1,20}$`. Leading zeroes are allowed; signs, whitespace, exponent form and JSON numbers are not. There is no additional numeric range check. | `must be a whole number written as decimal digits` |
| time | A string matching `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z$`, for which ECMAScript `Date.parse` is not `NaN`. Offsets other than literal `Z`, date-only forms and more than nine fractional digits are refused. | `must be an ISO-8601 UTC time` |
| Boolean | Literal `true` or `false`, not `0`, `1` or text. | `must be true or false` |
| enum | One of the exact case-sensitive strings in the field's row. | `must be one of <comma-separated choices>`, except `lost.kind`, which says `must be "raced"` |

The **schema prefix** below is `wallet container: the payload is not valid: `. Thus P049's complete sentence is `wallet container: the payload is not valid: revision must be an integer`. A schema failure has code `CONTAINER_PAYLOAD`.

The time rule deliberately names `Date.parse`, not a separate calendar validator. At the pinned runtime it normalises some spellings that a strict calendar reader rejects: for example, `2026-02-30T00:00:00Z` and `2026-01-01T24:00:00Z` pass, while `2026-13-01T00:00:00Z` fails. An implementation seeking production compatibility must reproduce the ECMAScript result rather than silently substituting a stricter calendar.

## 2. Payload and record schemas

### 2.1 Top-level payload

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `archive` | array of archive entries (§2.4) | required | Strictly ascending by `id`; §3. |
| `boxSeed` | hex32 | required | Must not be 32 zero bytes (P126–P127). |
| `bsv` | object (§2.2) | required | Exact `address`, `wif` keys and matching mainnet key pair. |
| `createdAt` | time | required | Wallet-setup timestamp; no ordering against other times is checked. |
| `ledger` | array of ledger records (§2.5) | required | Strictly ascending by `keyId`; archive links in §3. |
| `lines` | array of line records (§2.6) | required | Strictly ascending by `index`, each below `nextLine`; gaps are allowed. |
| `nextLine` | integer | required | `0..2^32` inclusive (P046–P047). |
| `payloadVersion` | integer | required | Exactly numeric `1`. It is checked **before** the top-level exact-key check, so a missing or different version gets the version refusal first (P001). |
| `registry` | array of registry Box records (§2.3) | required | Strictly ascending by `boxId`; no history-array ordering is imposed. |
| `revision` | integer | required | `0..2^53-1`; the validator imposes no relationship to record contents (P049). |

There are no optional top-level keys. Unknown and missing top-level keys are P002–P003; a non-array `archive` is P004.

### 2.2 `bsv`

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `address` | text | required | Must equal the address produced by `bsv.wif` (P132). No separate length or alphabet check substitutes for that equality. |
| `wif` | text | required | Must parse as WIF, serialise back to the identical **mainnet, compressed-key** WIF, and produce `address`. Malformed WIF is P130; another network or non-canonical form is P131. |

Unknown/missing `bsv` keys are P128–P129. The fixture key is the repository's published public test scalar, never a real wallet key.

### 2.3 Registry Box record

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `boxId` | hex32 | required | Strict registry ordering key (P052, P074). |
| `label` | text | required | Any length, including empty (P053). |
| `network` | integer | required | `0..2^53-1`; no network enum is enforced here (P054). |
| `issuerId` | hex32 | required | P055. |
| `collectionId` | hex32 | required | P056. |
| `outpoint` | object | required | Exactly `txid`, `vout`, `satoshis`; below (P057–P063). |
| `scriptHex` | hex | required | Opaque bytes to this validator; no script parsing or length cap beyond the payload limit (P064). |
| `official` | Boolean | required | No consistency rule with `officialReasons` is imposed (P065). |
| `officialReasons` | array of text | required | May be empty; every element is text (P066–P067). |
| `holder` | enum | required | `self`, `external` or `unverified` (P068). |
| `pending` | object or `null` | required | Pending move of §2.3.2; `null` means none (P069). |
| `lost` | object | optional; **not nullable** | Lost record of §2.3.5. Absence, not `null`, represents not lost (P070). |
| `history` | array of history entries | required | Entries follow §2.3.3; no ascending or uniqueness rule (P071). |
| `importedAt` | time | required | P072. |
| `updatedAt` | time | required | No ordering against `importedAt` or other timestamps is checked (P073). |

Unknown/missing registry keys are P050–P051. A record may structurally carry both `pending` and `lost`; the payload validator does not make them mutually exclusive.

#### 2.3.1 Registry `outpoint`

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `txid` | hex32 | required | P060. |
| `vout` | integer | required | `0..2^53-1` (P061). |
| `satoshis` | decimal | **required string, never a JSON integer** | One to twenty digits, including leading zeroes (P062–P063). |

Unknown/missing outpoint keys are P058–P059.

#### 2.3.2 `pending` move

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `action` | enum | required | `seal`, `transfer`, `open`, `withdraw`, `reseal`, `addValue`, `list`, `delist`, `claim` (P077). |
| `planDigest` | hex32 | required | P078. |
| `keyId` | hex32 or `null` | required; nullable | Non-null value is checked (P079). |
| `intentId` | text or `null` | required; nullable | No length or character restriction here; empty text is accepted, non-text is P080. |
| `txid` | hex32 | required | P081. |
| `bytes` | integer | **required JSON integer, not a decimal string** | `0..2^53-1` (P082). |
| `feeSats` | decimal | **required string, never a JSON integer** | One to twenty digits (P083). |
| `targetKeyId` | hex32 | required | P084. |
| `successor` | object | required | Exact successor state below (P085). |
| `claimTxHex` | hex or `null` | required; nullable | Non-null value must be non-empty lowercase even hex (P096). |
| `signedAt` | time | required | P097. |
| `exportedTo` | text or `null` | required; nullable | Empty text is accepted; non-text is P098. |
| `exportedAt` | time or `null` | required; nullable | P099. |
| `broadcastAt` | time or `null` | required; nullable | No ordering against `signedAt`/`exportedAt` is checked (P100). |
| `watch` | object or `null` | optional; nullable | Only the outer type is checked. Arrays and scalars are P101; arbitrary nested keys and values that are valid canonical JSON are carried unchanged. |
| `handoffOutcome` | enum | optional; **not nullable** | `accepted` or `unclear`. Absence is valid; `null` and every other value are P102–P103. There is no validator rule tying its presence to `broadcastAt` or `watch`. |

Unknown/missing pending keys are P075–P076. The comments describe `keyId = intentId = null` as the claim convention and `claimTxHex` as the claim's byte home, but the validator does **not** enforce an action-specific relation among `action`, `keyId`, `intentId` and `claimTxHex`.

#### 2.3.3 Pending `successor` state

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `owner` | hex32 | required | P088. |
| `phase` | enum | required | `PACKED`, `SEALED` or `OPENED` (P089). |
| `phaseCode` | integer | **required JSON integer** | `0..2^53-1`; no equality mapping to `phase` is validated (P090). |
| `sealNo` | decimal | **required string** | One to twenty digits (P091). |
| `gen` | decimal | **required string** | One to twenty digits (P092). |
| `contentRef` | hex32 | required | P094. |
| `price` | decimal | **required string** | One to twenty digits (P093). |
| `sellerHash` | hex20 | required | Exactly 20 bytes (P095). |

Unknown/missing successor keys are P086–P087.

#### 2.3.4 `history` entry

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `action` | enum | required | The same nine move names as `pending.action` (P106). |
| `txid` | hex32 | required | P107. |
| `fromTxid` | hex32 | required | P108. |
| `fromVout` | integer | required | `0..2^53-1` (P109). |
| `toKeyId` | hex32 | required | P110. |
| `at` | time | required | P111. |
| `via` | enum | optional; **not nullable** | `owner` or `chain` (P112). |
| `signingKey` | hex32 or `null` | optional; nullable | Non-null value is checked (P113). |

Unknown/missing history keys are P104–P105. Signed bytes are deliberately not a history field: `signedHex` is unknown. There is no history ordering, txid-link or action-consistency check in the payload validator.

#### 2.3.5 `lost` record and its `outpoint`

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `kind` | string literal | required | Exactly `raced` (P116). |
| `reason` | text | required | Any length, including empty (P117). |
| `at` | time | required | P118. |
| `outpoint` | object | required | Exactly `txid` (hex32) and `vout` (integer), with no `satoshis` key (P119–P123). |
| `byTxid` | hex32 | required | P124. |
| `spentBy` | hex32 or `null` | required; nullable | Non-null value is checked (P125). |

Unknown/missing lost keys are P114–P115. The validator does not require `lost.outpoint` to equal the containing Box's current `outpoint`.

### 2.4 Archive entry

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `id` | text | required | One to 200 UTF-16 code units (P008–P009). The writer convention is `<keyId>.<intentId>`; apart from the ledger lookup below, the reader does not enforce that shape. |
| `tx` | hex | required | Opaque non-empty lowercase bytes, not parsed as a transaction (P010–P012). |

Unknown/missing archive keys are P006–P007; a non-object entry is P005. The archive is strictly ascending by `id` (P013).

### 2.5 Ledger record and archived-byte descriptor

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `version` | integer | required | Exactly numeric `1` (P016). |
| `keyId` | hex32 | required | Strict ledger ordering key (P017, P033). |
| `intentId` | text | required | One to 128 UTF-16 code units (P018–P019). The payload reader imposes no character alphabet or eight-character minimum. |
| `state` | enum | required | `reserved`, `signed`, `released`, `quarantined` (P020). |
| `reason` | text | optional; **not nullable** | Empty text is allowed; non-text is P021. |
| `bytes` | object | optional; conditionally required | Required by property presence whenever `state` is `signed` or `released` (P022–P023). Allowed for the other states too; if present it must be an object and the archive link must hold (P024). |
| `created` | time | required | Missing `created` is P015. |
| `updated` | time | required | No ordering against `created` is checked. |

Unknown/missing ledger keys are P014–P015. The separate file-backed writer's stricter `intentId` convention is not widened into a payload refusal.

The exact `bytes` object is:

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `file` | text | required | Non-empty (P027). Its value is **not** used to locate the archive entry and need not end in `.tx`. |
| `sha256` | hex32 | required | SHA-256 of the decoded `archive.tx` bytes (P028, P031). |
| `length` | integer | **required JSON integer** | Byte length of decoded `archive.tx`, not its hex-string length (P029, P032). |

Unknown/missing descriptor keys are P025–P026. For every record carrying `bytes`, the reader constructs `<keyId>.<intentId>` **from the ledger fields**, finds exactly that archive `id`, and compares both SHA-256 and byte length. A missing entry is P030; either mismatch is P031–P032. `bytes.file` is descriptive only.

### 2.6 Line record

| Field | Type | Presence | Exact rule and what refuses |
|---|---|---|---|
| `boxId` | hex32 or `null` | required; state-dependent | `bound`: hex32. `issued`/`excluded`: `null` (P038, P040–P041). |
| `index` | integer | required | `0..2^32-1`, strictly ascending and strictly below `nextLine` (P036, P046, P048). |
| `keyIds` | array of hex32 | required | No length, uniqueness or relation-to-`receiveKeyId` check (P042–P043). By writer convention `keyIds[k-1]` names `K(index,k)`. |
| `label` | text | required | Any length. The store writes `""` for an excluded line, but the payload validator does not require it (P044). |
| `receiveKeyId` | hex32 | required | By writer convention the key ID of `K(index,0)` (P045). |
| `startGen` | integer or `null` | required; state-dependent | `bound`: `0..2^53-1`. `issued`/`excluded`: `null` (P039–P041). |
| `state` | enum | required | `issued`, `bound`, `excluded` (P037). |

Unknown/missing line keys are P034–P035. For non-`bound` states the combined refusal is `lines[i] is <state> and carries neither a Box nor a start generation` when either `boxId` or `startGen` is non-null.

## 3. Ordering, counters and cross-record invariants

- **Strictly ascending, no duplicates:** `archive.id` by string `<`, `ledger.keyId` by string `<`, `registry.boxId` by string `<`, and `lines.index` by numeric `<`. Non-decreasing order is insufficient: an equal adjacent pair fails at position `i` with `<array> is not strictly ascending at position i: it must be ascending, without duplicates` (P013, P033, P048, P074).
- **Counter:** `nextLine` is `0..2^32`; each line `index` is `0..2^32-1` and `index < nextLine`. The list need not start at zero, be contiguous, or have `nextLine = lastIndex + 1`: restored/caught-up wallets can contain gaps and a counter ahead of every stored line.
- **Revision:** the payload reader requires only a non-negative safe integer. The store starts at zero and increments on persisted state changes such as receive-ID issue, non-idempotent line binding and registry/ledger/archive updates. Re-sealing or making another backup of unchanged state does **not** increment it.
- **Line state:** only `bound` carries a Box ID and start generation. No validator rule derives or recomputes Lamport IDs, proves Box ownership, binds a registry Box to a line, or limits the number of `keyIds`.
- **Archive:** every ledger `bytes` descriptor must match an archive entry as §2.5 specifies. Unreferenced archive entries are allowed. There is no reverse requirement that every archive entry have a ledger record.
- **Writer-only excluded-run bound:** the store permits at most 4,096 trailing `excluded` lines when issuing receive IDs; another exclusion refuses `receiveId` before a write. This operational bound is not a payload-validation rule and does not make an older backup with such a run unreadable.

## 4. Canonical JSON and decrypted-payload parsing

After authentication, the production reader applies these steps in order: strict UTF-8; no UTF-8 BOM; `JSON.parse`; the schemas above; then canonical serialisation and a byte-for-byte string comparison. Thus a semantically valid payload can still be refused for its spelling.

Canonical JSON has no whitespace or trailing newline, sorts object keys by UTF-16 code unit, emits arrays in their existing order, writes only safe integers as plain decimal, uses `true`, `false` and `null`, and serialises `bigint` as a decimal string. Strings follow ECMAScript `JSON.stringify`: quote, reverse solidus and controls are escaped, other characters are literal UTF-8, and lone surrogates are forbidden. Duplicate keys, a differently ordered object, an unnecessary escape, or an alternate number spelling fails the final comparison even when `JSON.parse` accepted it.

The exact decoding refusals are C01–C10 in §9.3. An empty decrypted payload never reaches this parser: the clear header's `payloadLength >= 1` rule refuses it first (H05).

## 5. Opening, password and share-form precedence

The container checks the clear header before deriving a key: minimum length, magic, format version, wrap count, payload-length range and exact total length; then wrap kind, KDF identifier and scrypt parameters. `N` must be a power of two in `2^15..2^20`, `r = 8`, `p = 1`. The production writer defaults to `N = 2^17`. A password-form open then checks the password argument, derives the KEK using NFKC password normalisation and UTF-8, authenticates the wrap, authenticates/decrypts the payload, and parses it. Every failure throws `WalletContainerError` and returns no payload.

**Empty password:** opening and sealing require a non-empty string (H15); this is not the setup-strength rule. Setup separately requires at least 12 Unicode code points **or** at least six whitespace-separated words (S01). A legacy/backup password that satisfies only the non-empty opening rule is not re-graded by the opener.

**Damage and password sentences:** H01–H26 give the exact production messages and error codes. In particular, wrap authentication says `wrong password or damaged file: the sealed data key does not open` (H14, H16), while payload authentication says `damaged file: the payload does not authenticate` (H17–H19, H22). Header truncation/padding, unsupported version and malformed parameters have their own earlier messages.

**Share-form precedence:** the core first requires the exact length implied by `wrapCount`. For a structurally valid `wrapCount = 0` file, `openWalletContainer` then refuses with the share-form sentence **before checking even an empty password** (H20); it opens only through `openWalletContainerWithKey`. Conversely a password-form file refuses a data key (H21), and a wrong-length key is an argument error (H23). Merely flipping a password file's count byte to zero without removing its 93-byte wrap leaves an inconsistent length and is damage (H24), not a valid share file.

The independent Python CLI in `tools/boxw-reader/` intentionally exposes a smaller public vocabulary. Its order is: fewer than 63 bytes → `truncated`; bad magic → `not a wallet file`; unsupported version → `unknown format version`; then `wrapCount = 0` → `sealed-share form: not supported by this reader`, before payload-length, KDF or password work. For the password form, a declared-length underrun is `truncated`; invalid wrap/KDF fields, padding, an empty or wrong password, tag failures and invalid payloads are all `wrong password or damaged file`. The production H cases and this CLI mapping must not be confused: H24, for example, is core damage but takes the Python reader's early sealed-share branch.

The store recognises `wrapCount = 0` from the public header and, after its own non-empty-argument check, refuses with `SHARE_FORM_NOT_BUILT` before KDF work (S02). Its public marker file is `wallet-store.json`; its device file is `wallet.boxw`. It imposes a 512 MiB pre-read file limit (S03), independently of the container format's theoretical `2^32-1` payload-byte bound. The idle-lock choices are 15 or 60 minutes, default 15; these do not alter payload validity.

## 6. What open code does—and does not—promise about memory

“Always readable by open code” means the container and payload have no secret algorithm or single-vendor reader: an independent implementation can authenticate, decrypt and validate them with the owner's credential. It is **not** a promise that a JavaScript or Python runtime can erase every secret. The production module explicitly zeroes the mutable `Uint8Array` buffers it owns, including plaintext and session-key copies, and the session caller owns and must zero the returned data key; however JSON strings (including the seed hex and WIF), immutable Python `bytes`, cryptographic-library temporaries, garbage-collector copies and JIT/runtime internals cannot all be reliably overwritten. The honest guarantee is therefore no deliberate clear-text persistence or secret output plus explicit wiping where the language permits it—not forensic erasure of every intermediate, and not protection from malware or a compromised runtime.

## 7. Store constants relevant to this appendix

| Constant / behaviour | Value at `447d74e` |
|---|---|
| `WALLET_FILE_NAME`, `WALLET_MARKER_NAME` | `wallet.boxw`, `wallet-store.json` |
| `FILE_ID_BYTES`, `SEED_BYTES`, `BSV_KEY_BYTES` | 16, 32, 32 |
| `PASSWORD_MIN_CHARACTERS`, `PASSWORD_MIN_WORDS` | 12 Unicode code points, or 6 whitespace-separated words, setup only |
| `MAX_WALLET_FILE_BYTES` | `512 * 2^20` bytes, checked before the store reads a file |
| `LOCK_MINUTES`, `DEFAULT_LOCK_MINUTES` | `[15, 60]`, default `15` |
| `MAX_EXCLUDED_RUN` | 4,096 trailing excluded lines, writer-only |
| `MAX_PAYLOAD_BYTES` (container) | `2^32-1`, not the store's smaller file limit |

## 8. Differences from earlier prose or the first independent reader

These are documented code-follows-prose differences, not additional validator rules:

1. §4.1 says revision rises “every time the container is written.” The validator cannot enforce that, and the production re-seal preserves an unchanged payload's revision; state-changing store operations increment it. The fixture proves the re-seal behaviour.
2. The archive-ID and `bytes.file` prose suggests fixed filenames. The reader checks archive `id` only for 1–200 text characters, ignores `bytes.file` for lookup, and reconstructs the lookup ID from ledger `keyId` and `intentId` without `.tx`.
3. §4.2's broad “no unknown key” has exactly one nested exception: arbitrary content inside `pending.watch`. All other fixed records are exact-key checked. The new optional `handoffOutcome` is a known key at this pin.
4. The first Python reader predates `handoffOutcome` and lists only `watch` as optional on a pending move; it therefore refuses E01 as an unknown field until its optional set is updated. It also implements a strict calendar/time check, while the production validator uses the `Date.parse` behaviour specified here. Production is the source of truth for this appendix.
5. “Larger numbers as decimal strings” was not a complete field rule. The exact split is now in every table: satoshis, fees, seal number, generation and price are strings even when small; byte counts, output indices, phase codes, network, counters and revisions are JSON integers.
6. The validator permits sparse lines and does not infer contiguity from “highest issued index + 1.” Nor does it enforce the store's excluded-line empty-label convention, the file ledger's stricter intent alphabet, action-specific claim nulls, phase/phaseCode equality, history ordering, or timestamp ordering.
7. §9.1's 16 container refusals are illustrative, not exhaustive. H01–H26 include the previously omitted wrap-kind, KDF-ID, scrypt-r and scrypt-p checks and both opening forms.
8. Earlier wording that every buffer can always be zeroed is narrowed by §6: mutable owned buffers are wiped, but immutable strings and runtime-internal copies are outside that promise. The actual public marker name is `wallet-store.json`, not the older `settings.json` placeholder.

## 9. Fixtures

### 9.1 E01 — one minimal payload containing every record kind

E01 has one archive entry, one signed ledger record with `reason` and `bytes`, one bound line, and one registry Box with its outpoint, pending move, successor, history entry and lost record. It includes every optional field: `watch` with an intentionally unknown nested key, `handoffOutcome: "unclear"`, `lost`, `via`, `signingKey` and ledger `reason`. It is one line of canonical JSON with no final newline:

```json
{"archive":[{"id":"2222222222222222222222222222222222222222222222222222222222222222.fixture-intent","tx":"01000000"}],"boxSeed":"000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f","bsv":{"address":"1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH","wif":"KwDiBf89QgGbjEhKnhXJuH7LrciVrZi3qYjgd9M7rFU73sVHnoWn"},"createdAt":"2026-12-08T00:00:00.000Z","ledger":[{"bytes":{"file":"2222222222222222222222222222222222222222222222222222222222222222.fixture-intent.tx","length":4,"sha256":"67abdd721024f0ff4e0b3f4c2fc13bc5bad42d0b7851d456d88d203d15aaa450"},"created":"2026-12-08T00:00:00.000Z","intentId":"fixture-intent","keyId":"2222222222222222222222222222222222222222222222222222222222222222","reason":"fixture reason","state":"signed","updated":"2026-12-08T00:00:00.000Z","version":1}],"lines":[{"boxId":"1111111111111111111111111111111111111111111111111111111111111111","index":0,"keyIds":["3333333333333333333333333333333333333333333333333333333333333333"],"label":"Caja nº 7 — ☑","receiveKeyId":"2222222222222222222222222222222222222222222222222222222222222222","startGen":0,"state":"bound"}],"nextLine":1,"payloadVersion":1,"registry":[{"boxId":"1111111111111111111111111111111111111111111111111111111111111111","collectionId":"6666666666666666666666666666666666666666666666666666666666666666","history":[{"action":"seal","at":"2026-12-08T00:00:00.000Z","fromTxid":"5555555555555555555555555555555555555555555555555555555555555555","fromVout":0,"signingKey":"2222222222222222222222222222222222222222222222222222222222222222","toKeyId":"3333333333333333333333333333333333333333333333333333333333333333","txid":"5555555555555555555555555555555555555555555555555555555555555555","via":"owner"}],"holder":"self","importedAt":"2026-12-08T00:00:00.000Z","issuerId":"4444444444444444444444444444444444444444444444444444444444444444","label":"Caja nº 7 — ☑","lost":{"at":"2026-12-08T00:00:00.000Z","byTxid":"5555555555555555555555555555555555555555555555555555555555555555","kind":"raced","outpoint":{"txid":"5555555555555555555555555555555555555555555555555555555555555555","vout":0},"reason":"fixture only","spentBy":null},"network":0,"official":false,"officialReasons":["fixture only"],"outpoint":{"satoshis":"1","txid":"5555555555555555555555555555555555555555555555555555555555555555","vout":0},"pending":{"action":"seal","broadcastAt":"2026-12-08T00:00:00.000Z","bytes":4,"claimTxHex":null,"exportedAt":"2026-12-08T00:00:00.000Z","exportedTo":"fixture path","feeSats":"1","handoffOutcome":"unclear","intentId":"fixture-intent","keyId":"2222222222222222222222222222222222222222222222222222222222222222","planDigest":"4444444444444444444444444444444444444444444444444444444444444444","signedAt":"2026-12-08T00:00:00.000Z","successor":{"contentRef":"4444444444444444444444444444444444444444444444444444444444444444","gen":"1","owner":"3333333333333333333333333333333333333333333333333333333333333333","phase":"SEALED","phaseCode":1,"price":"0","sealNo":"1","sellerHash":"0000000000000000000000000000000000000000"},"targetKeyId":"3333333333333333333333333333333333333333333333333333333333333333","txid":"5555555555555555555555555555555555555555555555555555555555555555","watch":{"futureField":{"arbitrary":"value"},"status":"pending","version":1}},"scriptHex":"00","updatedAt":"2026-12-08T00:00:00.000Z"}],"revision":7}
```

The production fixture test opens E01 through both the password-form and data-key-form container readers and checks the payload digest without printing secret fixture material. Positive variants prove that `handoffOutcome: "accepted"` opens; optional keys may be absent; documented nullable fields and `watch: null` open; leading-zero decimals, sparse counters, arbitrary non-empty `bytes.file`, unconventional archive IDs when unreferenced, and the two `Date.parse`-normalised times described above open.

### 9.2 Schema counter-examples P001–P134

Apply each single change to E01, serialise the result canonically, authenticate it as a payload, and open it with the production container. Every row must throw `CONTAINER_PAYLOAD` with the schema prefix from §1 followed by exactly the listed suffix.

| Id | Change from E01 | Exact suffix after `wallet container: the payload is not valid: ` |
|---|---|---|
| P001 | payloadVersion is 2 | `payloadVersion must be 1, not 2` |
| P002 | an unknown top-level key | `owner is an unknown field` |
| P003 | the top-level lines key is missing | `the payload is missing the field lines` |
| P004 | archive is not an array | `archive must be an array` |
| P005 | an archive entry is not an object | `archive[0] must be an object` |
| P006 | an unknown archive-entry key | `archive[0].extra is an unknown field` |
| P007 | an archive-entry key is missing | `archive[0] is missing the field tx` |
| P008 | an empty archive id | ``archive[0].id must be `<keyId>.<intentId>``` |
| P009 | a 201-character archive id | ``archive[0].id must be `<keyId>.<intentId>``` |
| P010 | empty variable-length hex | `archive[0].tx must be an even number of lowercase hex digits` |
| P011 | uppercase variable-length hex | `archive[0].tx must be an even number of lowercase hex digits` |
| P012 | odd-length variable-length hex | `archive[0].tx must be an even number of lowercase hex digits` |
| P013 | a duplicate archive id | `archive is not strictly ascending at position 1: it must be ascending, without duplicates` |
| P014 | an unknown ledger-record key | `ledger[0].extra is an unknown field` |
| P015 | a ledger-record key is missing | `ledger[0] is missing the field created` |
| P016 | ledger version 2 | `ledger[0].version must be 1` |
| P017 | a short ledger keyId | `ledger[0].keyId must be 32 bytes of lowercase hex` |
| P018 | an empty ledger intentId | `ledger[0].intentId must be 1..128 characters` |
| P019 | a 129-character ledger intentId | `ledger[0].intentId must be 1..128 characters` |
| P020 | an unknown ledger state | `ledger[0].state must be one of reserved, signed, released, quarantined` |
| P021 | a non-text ledger reason | `ledger[0].reason must be text` |
| P022 | signed ledger record without bytes | `ledger[0].bytes is required while the key is signed` |
| P023 | released ledger record without bytes | `ledger[0].bytes is required while the key is released` |
| P024 | null ledger bytes | `ledger[0].bytes must be an object` |
| P025 | an unknown ledger-bytes key | `ledger[0].bytes.extra is an unknown field` |
| P026 | a ledger-bytes key is missing | `ledger[0].bytes is missing the field file` |
| P027 | an empty ledger bytes.file | `ledger[0].bytes.file must not be empty` |
| P028 | a short ledger bytes.sha256 | `ledger[0].bytes.sha256 must be 32 bytes of lowercase hex` |
| P029 | a negative ledger bytes.length | `ledger[0].bytes.length must be an integer` |
| P030 | ledger bytes naming no archive entry | `ledger[0].bytes names the archive entry 2222222222222222222222222222222222222222222222222222222222222222.fixture-intent, which the archive does not carry` |
| P031 | ledger bytes with the wrong archive SHA-256 | `ledger[0].bytes does not describe the archived transaction 2222222222222222222222222222222222222222222222222222222222222222.fixture-intent: its SHA-256 or length differs` |
| P032 | ledger bytes with the wrong archive length | `ledger[0].bytes does not describe the archived transaction 2222222222222222222222222222222222222222222222222222222222222222.fixture-intent: its SHA-256 or length differs` |
| P033 | a duplicate ledger keyId | `ledger is not strictly ascending at position 1: it must be ascending, without duplicates` |
| P034 | an unknown line-record key | `lines[0].extra is an unknown field` |
| P035 | a line-record key is missing | `lines[0] is missing the field label` |
| P036 | line index 2^32 | `lines[0].index must be an integer` |
| P037 | an unknown line state | `lines[0].state must be one of issued, bound, excluded` |
| P038 | a bound line with null boxId | `lines[0].boxId must be 32 bytes of lowercase hex` |
| P039 | a bound line with null startGen | `lines[0].startGen must be an integer` |
| P040 | an issued line carrying a Box | `lines[0] is issued and carries neither a Box nor a start generation` |
| P041 | an excluded line carrying a start generation | `lines[0] is excluded and carries neither a Box nor a start generation` |
| P042 | line keyIds is not an array | `lines[0].keyIds must be an array` |
| P043 | a short line keyIds entry | `lines[0].keyIds[0] must be 32 bytes of lowercase hex` |
| P044 | a non-text line label | `lines[0].label must be text` |
| P045 | a short receiveKeyId | `lines[0].receiveKeyId must be 32 bytes of lowercase hex` |
| P046 | a line index equal to nextLine | `lines[0].index is not below the key counter nextLine = 0` |
| P047 | nextLine above 2^32 | `nextLine must be an integer` |
| P048 | a duplicate line index | `lines is not strictly ascending at position 1: it must be ascending, without duplicates` |
| P049 | a negative revision | `revision must be an integer` |
| P050 | an unknown registry-record key | `registry[0].extra is an unknown field` |
| P051 | a registry-record key is missing | `registry[0] is missing the field outpoint` |
| P052 | a short registry boxId | `registry[0].boxId must be 32 bytes of lowercase hex` |
| P053 | a non-text registry label | `registry[0].label must be text` |
| P054 | a negative network | `registry[0].network must be an integer` |
| P055 | a short issuerId | `registry[0].issuerId must be 32 bytes of lowercase hex` |
| P056 | a short collectionId | `registry[0].collectionId must be 32 bytes of lowercase hex` |
| P057 | a null registry outpoint | `registry[0].outpoint must be an object` |
| P058 | an unknown registry-outpoint key | `registry[0].outpoint.extra is an unknown field` |
| P059 | a registry-outpoint key is missing | `registry[0].outpoint is missing the field satoshis` |
| P060 | a short outpoint txid | `registry[0].outpoint.txid must be 32 bytes of lowercase hex` |
| P061 | a negative outpoint vout | `registry[0].outpoint.vout must be an integer` |
| P062 | numeric outpoint satoshis | `registry[0].outpoint.satoshis must be a whole number written as decimal digits` |
| P063 | 21-digit outpoint satoshis | `registry[0].outpoint.satoshis must be a whole number written as decimal digits` |
| P064 | empty scriptHex | `registry[0].scriptHex must be an even number of lowercase hex digits` |
| P065 | numeric official flag | `registry[0].official must be true or false` |
| P066 | officialReasons is not an array | `registry[0].officialReasons must be an array` |
| P067 | a non-text officialReasons entry | `registry[0].officialReasons[0] must be text` |
| P068 | an unknown holder | `registry[0].holder must be one of self, external, unverified` |
| P069 | an array pending move | `registry[0].pending must be an object` |
| P070 | null lost instead of an absent lost key | `registry[0].lost must be an object` |
| P071 | history is not an array | `registry[0].history must be an array` |
| P072 | importedAt with an offset instead of Z | `registry[0].importedAt must be an ISO-8601 UTC time` |
| P073 | updatedAt outside Date.parse | `registry[0].updatedAt must be an ISO-8601 UTC time` |
| P074 | a duplicate registry boxId | `registry is not strictly ascending at position 1: it must be ascending, without duplicates` |
| P075 | an unknown pending-move key | `registry[0].pending.extra is an unknown field` |
| P076 | a pending-move key is missing | `registry[0].pending is missing the field planDigest` |
| P077 | an unknown pending action | `registry[0].pending.action must be one of seal, transfer, open, withdraw, reseal, addValue, list, delist, claim` |
| P078 | a short planDigest | `registry[0].pending.planDigest must be 32 bytes of lowercase hex` |
| P079 | a non-null short pending keyId | `registry[0].pending.keyId must be 32 bytes of lowercase hex` |
| P080 | a non-text non-null pending intentId | `registry[0].pending.intentId must be text` |
| P081 | a short pending txid | `registry[0].pending.txid must be 32 bytes of lowercase hex` |
| P082 | pending bytes as a decimal string | `registry[0].pending.bytes must be an integer` |
| P083 | numeric pending feeSats | `registry[0].pending.feeSats must be a whole number written as decimal digits` |
| P084 | a short targetKeyId | `registry[0].pending.targetKeyId must be 32 bytes of lowercase hex` |
| P085 | a null successor | `registry[0].pending.successor must be an object` |
| P086 | an unknown successor key | `registry[0].pending.successor.extra is an unknown field` |
| P087 | a successor key is missing | `registry[0].pending.successor is missing the field owner` |
| P088 | a short successor owner | `registry[0].pending.successor.owner must be 32 bytes of lowercase hex` |
| P089 | an unknown successor phase | `registry[0].pending.successor.phase must be one of PACKED, SEALED, OPENED` |
| P090 | successor phaseCode as a decimal string | `registry[0].pending.successor.phaseCode must be an integer` |
| P091 | numeric successor sealNo | `registry[0].pending.successor.sealNo must be a whole number written as decimal digits` |
| P092 | numeric successor gen | `registry[0].pending.successor.gen must be a whole number written as decimal digits` |
| P093 | numeric successor price | `registry[0].pending.successor.price must be a whole number written as decimal digits` |
| P094 | a short contentRef | `registry[0].pending.successor.contentRef must be 32 bytes of lowercase hex` |
| P095 | a 32-byte sellerHash | `registry[0].pending.successor.sellerHash must be 20 bytes of lowercase hex` |
| P096 | empty non-null claimTxHex | `registry[0].pending.claimTxHex must be an even number of lowercase hex digits` |
| P097 | an invalid signedAt | `registry[0].pending.signedAt must be an ISO-8601 UTC time` |
| P098 | a non-text non-null exportedTo | `registry[0].pending.exportedTo must be text` |
| P099 | an invalid non-null exportedAt | `registry[0].pending.exportedAt must be an ISO-8601 UTC time` |
| P100 | an invalid non-null broadcastAt | `registry[0].pending.broadcastAt must be an ISO-8601 UTC time` |
| P101 | an array watch record | `registry[0].pending.watch must be a watch record or null` |
| P102 | an unknown handoffOutcome | `registry[0].pending.handoffOutcome must be one of accepted, unclear` |
| P103 | null handoffOutcome | `registry[0].pending.handoffOutcome must be one of accepted, unclear` |
| P104 | an unknown history-entry key | `registry[0].history[0].extra is an unknown field` |
| P105 | a history-entry key is missing | `registry[0].history[0] is missing the field at` |
| P106 | an unknown history action | `registry[0].history[0].action must be one of seal, transfer, open, withdraw, reseal, addValue, list, delist, claim` |
| P107 | a short history txid | `registry[0].history[0].txid must be 32 bytes of lowercase hex` |
| P108 | a short history fromTxid | `registry[0].history[0].fromTxid must be 32 bytes of lowercase hex` |
| P109 | a negative history fromVout | `registry[0].history[0].fromVout must be an integer` |
| P110 | a short history toKeyId | `registry[0].history[0].toKeyId must be 32 bytes of lowercase hex` |
| P111 | an invalid history time | `registry[0].history[0].at must be an ISO-8601 UTC time` |
| P112 | an unknown history via | `registry[0].history[0].via must be one of owner, chain` |
| P113 | a non-null short signingKey | `registry[0].history[0].signingKey must be 32 bytes of lowercase hex` |
| P114 | an unknown lost-record key | `registry[0].lost.extra is an unknown field` |
| P115 | a lost-record key is missing | `registry[0].lost is missing the field reason` |
| P116 | a lost kind other than raced | `registry[0].lost.kind must be "raced"` |
| P117 | a non-text lost reason | `registry[0].lost.reason must be text` |
| P118 | an invalid lost time | `registry[0].lost.at must be an ISO-8601 UTC time` |
| P119 | a null lost outpoint | `registry[0].lost.outpoint must be an object` |
| P120 | an unknown lost-outpoint key | `registry[0].lost.outpoint.extra is an unknown field` |
| P121 | a lost-outpoint key is missing | `registry[0].lost.outpoint is missing the field vout` |
| P122 | a short lost-outpoint txid | `registry[0].lost.outpoint.txid must be 32 bytes of lowercase hex` |
| P123 | a negative lost-outpoint vout | `registry[0].lost.outpoint.vout must be an integer` |
| P124 | a short byTxid | `registry[0].lost.byTxid must be 32 bytes of lowercase hex` |
| P125 | a non-null short spentBy | `registry[0].lost.spentBy must be 32 bytes of lowercase hex` |
| P126 | a 31-byte boxSeed | `boxSeed must be 32 bytes of lowercase hex` |
| P127 | an all-zero boxSeed | `boxSeed must not be all zero` |
| P128 | an unknown bsv key | `bsv.extra is an unknown field` |
| P129 | a bsv key is missing | `bsv is missing the field address` |
| P130 | a malformed WIF | `bsv.wif is not a wallet import format key` |
| P131 | a testnet WIF and its own address | `bsv.wif is not a mainnet WIF of a compressed key` |
| P132 | an address that does not match the fixture key | `bsv.address is not the address of bsv.wif` |
| P133 | createdAt with 10 fractional digits | `createdAt must be an ISO-8601 UTC time` |
| P134 | payloadVersion is missing | `payloadVersion must be 1, not undefined` |

### 9.3 Decoding and canonicalisation counter-examples C01–C10

These replace or edit the decrypted bytes rather than the E01 object. Every row throws `CONTAINER_PAYLOAD`; the expected text follows `wallet container: `.

| Id | Counter-example | Exact suffix after `wallet container: ` |
|---|---|---|
| C01 | decrypted bytes are not UTF-8 | `the decrypted payload is not well-formed UTF-8` |
| C02 | decrypted payload starts with a BOM | `the decrypted payload starts with a byte order mark` |
| C03 | decrypted payload is not JSON | `the decrypted payload is not JSON` |
| C04 | a duplicate JSON key | `the decrypted payload is not canonical JSON: it has a duplicate or unsorted key, whitespace, or a number or string written in another form` |
| C05 | object keys out of canonical order | `the decrypted payload is not canonical JSON: it has a duplicate or unsorted key, whitespace, or a number or string written in another form` |
| C06 | insignificant JSON whitespace | `the decrypted payload is not canonical JSON: it has a duplicate or unsorted key, whitespace, or a number or string written in another form` |
| C07 | a trailing newline | `the decrypted payload is not canonical JSON: it has a duplicate or unsorted key, whitespace, or a number or string written in another form` |
| C08 | a literal character written as a Unicode escape | `the decrypted payload is not canonical JSON: it has a duplicate or unsorted key, whitespace, or a number or string written in another form` |
| C09 | a lone surrogate in an otherwise valid payload | `the decrypted payload is not canonical JSON (canonical JSON: string is not well-formed UTF-16)` |
| C10 | an integer written with a fractional JSON suffix | `the decrypted payload is not canonical JSON: it has a duplicate or unsorted key, whitespace, or a number or string written in another form` |

### 9.4 Container and opening counter-examples H01–H26

These start from the existing C1 password-form fixture at the reader's minimum allowed scrypt cost unless the row constructs a share form. Every expected text follows `wallet container: `.

| Id | Counter-example | Error code | Exact suffix after `wallet container: ` |
|---|---|---|---|
| H01 | empty input | CONTAINER_NOT_BACKUP | `not a wallet backup: 0 bytes is too short for one` |
| H02 | foreign magic | CONTAINER_NOT_BACKUP | `not a wallet backup: the file does not start with DOGFOODW` |
| H03 | format version 2 | CONTAINER_VERSION | `format version 2 is not supported: this wallet reads version 1` |
| H04 | wrap count 2 | CONTAINER_FORMAT | `the wrap count 2 is not 1 (the password form) or 0 (the sealed share form)` |
| H05 | zero payload length | CONTAINER_FORMAT | `the payload length 0 is outside 1..2^32-1` |
| H06 | one-byte truncation | CONTAINER_DAMAGED | `the file is 483 bytes but its header describes 484: it is truncated or padded` |
| H07 | one-byte padding | CONTAINER_DAMAGED | `the file is 485 bytes but its header describes 484: it is truncated or padded` |
| H08 | wrap kind 2 | CONTAINER_FORMAT | `the wrap kind 2 is not supported: this wallet reads 1 (scrypt password)` |
| H09 | KDF identifier 2 | CONTAINER_FORMAT | `the KDF identifier 2 is not supported: this wallet reads 1 (scrypt)` |
| H10 | scrypt N below the floor | CONTAINER_FORMAT | `the scrypt cost N = 16384 is outside 32768..1048576 and must be a power of two` |
| H11 | scrypt N not a power of two | CONTAINER_FORMAT | `the scrypt cost N = 32769 is outside 32768..1048576 and must be a power of two` |
| H12 | scrypt r = 9 | CONTAINER_FORMAT | `scrypt r must be 8, not 9` |
| H13 | scrypt p = 2 | CONTAINER_FORMAT | `scrypt p must be 1, not 2` |
| H14 | wrong password | CONTAINER_PASSWORD | `wrong password or damaged file: the sealed data key does not open` |
| H15 | empty password | CONTAINER_ARGUMENT | `a non-empty password is required` |
| H16 | changed KDF salt | CONTAINER_PASSWORD | `wrong password or damaged file: the sealed data key does not open` |
| H17 | changed authenticated fileId | CONTAINER_DAMAGED | `damaged file: the payload does not authenticate` |
| H18 | changed payload tag | CONTAINER_DAMAGED | `damaged file: the payload does not authenticate` |
| H19 | changed ciphertext | CONTAINER_DAMAGED | `damaged file: the payload does not authenticate` |
| H20 | valid share form with an empty password (share refusal precedes password checking) | CONTAINER_FORMAT | `this backup is sealed under shares (wrap count 0): it opens with its data key, not with a password` |
| H21 | password form opened with a data key | CONTAINER_FORMAT | `this backup is sealed by a password (wrap count 1): it opens with the password, not with a data key` |
| H22 | share form with the wrong data key | CONTAINER_DAMAGED | `damaged file: the payload does not authenticate` |
| H23 | 31-byte data key | CONTAINER_ARGUMENT | `the data key must be 32 bytes` |
| H24 | password-form wrapCount flipped to 0 without removing its wrap | CONTAINER_DAMAGED | `the file is 484 bytes but its header describes 391: it is truncated or padded` |
| H25 | payload length 2^32 | CONTAINER_FORMAT | `the payload length 4294967296 is outside 1..2^32-1` |
| H26 | scrypt N above the ceiling | CONTAINER_FORMAT | `the scrypt cost N = 2097152 is outside 32768..1048576 and must be a power of two` |

### 9.5 Store counter-examples S01–S03

| Id | Counter-example | Store code | Exact sentence |
|---|---|---|---|
| S01 | Setup password below both minima | `PASSWORD_TOO_SHORT` | `At least 12 characters, or 6 words.` |
| S02 | Store unlock/restore of a header-valid share form with a non-empty password | `SHARE_FORM_NOT_BUILT` | `This file is sealed under two-of-three shares. That form is not built in this version: use the backup file that opens with the password.` |
| S03 | Device file of `MAX_WALLET_FILE_BYTES + 1` bytes | `WRONG_PASSWORD` | `the wallet file on this computer is 536870913 bytes long, more than any wallet file. Nothing was changed.` |

**Totals: 1 full example and 173 counter-examples (134 schema + 10 decoding/canonicalisation + 26 container/opening + 3 store).** In dogfood-wallet, `src/boxsv/core/test-support/wallet-payload-appendix.ts` holds E01 and the P/C/H fixture metadata, `src/boxsv/core/wallet-payload-appendix.test.ts` opens E01 and proves all P/C/H refusals through the production container, and `desktop/test/wallet-payload-appendix.test.ts` proves the constants and S01–S03. No production file is changed by the fixture pull request.
