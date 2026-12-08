# #42 · Collection identity — issuerId, collectionId, boxId, the network byte and the template rule (G3 prep)

Status: **design slice of G3 prep**, written by the glm lane on 2026-12-08. Extends `G2.md` §2 (codePart), §7 (official identity, CoA) and D4; byte contract as reproduced in G2 §3 (`G1.md` is on `design/42-g1-buyer-keys`, commit `73ce6ec`; it is not on master). Tool: `vault/qps2/collection.js`; descriptors: `vault/qps2/artifacts/collections/`. **Nothing here is funded, deployed, minted or sold, and nothing here creates the issuer identity**: that is an owner-approved key action (§2.1). The derivation rules were **approved by the owner on 2026-12-08 (D7)** and launch collections are **named by theme (D8)**; the launch collection of §5 still awaits its exact name. The only templates derived today are the local fixture and a testnet rehearsal.

## 0. What this fixes, and what it leaves open

Fixed, byte-exactly: how `issuerId`, `collectionId` and `boxId(n)` are derived; which identities may exist on which network; what "the template hash of a collection" is and that the Classic pin equals it; the two collections that exist now (the `lib.js` fixture and the G3 testnet rehearsal) with their masked template hashes.

Open: the BoxSV issuer identity key (does not exist), the launch collection's ids and pin (cannot exist before the key), the owner's confirmation of the collection's exact name, and every wallet / checker / `check.html` wiring of the pins (§8).

## 1. Notation

- `SHA-256(x)`: the digest of the byte string `x`, written as 64 lowercase hex digits.
- `ascii("…")`: the ASCII bytes of the literal — no terminator, no length prefix. `utf8(s)`: the UTF-8 bytes of `s`. `u32(n)`: `n` as 4 bytes little-endian (`7` = `07000000`), never a variable-length integer. `‖`: concatenation.
- `pubkey`: a 33-byte compressed secp256k1 public key — `02` or `03`, then `x` as 32 bytes big-endian.
- `size` and `n`: unsigned 32-bit integers; `1 ≤ size ≤ 2^32−1`, `1 ≤ n ≤ size`.

## 2. The derivations

| Value | Preimage (bytes) | Length |
|---|---|---|
| `issuerId` (§2.1) | `ascii("BoxSV/issuer/v1") ‖ pubkey` | 48 B |
| `issuerId` of a **test** identity (§2.2) | `ascii("BoxSV/test-issuer/v1") ‖ utf8(label)` | 20 B + label |
| `collectionId` (§2.3) | `ascii("BoxSV/collection/v1") ‖ issuerId ‖ utf8(name) ‖ u32(size)` | 19 + 32 + name + 4 B |
| `boxId(n)` (§2.4) | `ascii("BoxSV/box/v1") ‖ collectionId ‖ u32(n)` | 48 B |

The domain tags, as hashed:

| Tag | Bytes | Hex |
|---|---|---|
| `BoxSV/issuer/v1` | 15 | `426f7853562f6973737565722f7631` |
| `BoxSV/test-issuer/v1` | 20 | `426f7853562f746573742d6973737565722f7631` |
| `BoxSV/collection/v1` | 19 | `426f7853562f636f6c6c656374696f6e2f7631` |
| `BoxSV/box/v1` | 12 | `426f7853562f626f782f7631` |
| `BoxSV/QPS2` (the signature message's domain, G2 §3 — not an identity tag) | 10 | `426f7853562f51505332` |

**Why no preimage is ambiguous.** The four identity tags differ in their 7th byte (`i` / `t` / `c` / `b`, right after `BoxSV/`), so a byte string parses under at most one rule. Every variable-length input is delimited by fixed-width fields, so it cannot be split two ways: `label` is the last field of its preimage; `name` sits between the 32-byte `issuerId` and the 4-byte `size`. A different `size` therefore gives a different `collectionId` for the same name (`…rehearsal` ‖ `201` is not `…rehearsal0` ‖ `20`), and `boxId` depends on nothing but the collection and the number.

**Text.** `utf8(name)` and `utf8(label)` are the UTF-8 bytes of the stored string, case-sensitive, hashed as they are: the rules apply no normalisation, so two spellings are two identities. The tool accepts one spelling only, to keep a typo from becoming a collection unnoticed: Unicode **NFC**, no leading or trailing whitespace, no control characters, 1–256 bytes of UTF-8 (a tool limit; the rule has no length field). ASCII names — both collections of §5 — are unaffected.

### 2.1 `issuerId` — the BoxSV issuer identity

`issuerId = SHA-256(ascii("BoxSV/issuer/v1") ‖ pubkey)`.

`pubkey` is the 33-byte compressed public key of the **BoxSV issuer identity**: an owner-approved key action, created **before G5**, never a test identity. The same key signs the Certificates of Authenticity (G2 §7: `issuer.pubkey`, `issuer.sig`), so the chain and the certificate name the same identity: a verifier checks `SHA-256(ascii("BoxSV/issuer/v1") ‖ issuer.pubkey) == collection.id`. There is no rotation in this version — a new key is a new issuer and a new collection namespace; that is deliberate, since `issuerId` is compiled into every Box. Only the public key is an input; the tool never needs the private key.

### 2.2 Test identities

`issuerId = SHA-256(ascii("BoxSV/test-issuer/v1") ‖ utf8(label))`. A different domain from §2.1, so a label can never collide with a key-derived identity. **Valid on network 00 and 01 only**; the tool refuses a test issuer on network 02.

A test identity has no key: nothing can sign a CoA for a test-issuer collection. Such a collection rehearses identity, template and pin — not the certificate signature. A rehearsal that includes signing uses `--issuer-key` with a disposable, never-funded testnet key on network 01.

### 2.3 `collectionId`

`collectionId = SHA-256(ascii("BoxSV/collection/v1") ‖ issuerId ‖ utf8(name) ‖ u32(size))`. One collection = one issuer, one exact name, one size. The size is part of the identity: "#n of size" is fixed when the collection is defined.

### 2.4 `boxId(n)`

`boxId(n) = SHA-256(ascii("BoxSV/box/v1") ‖ collectionId ‖ u32(n))`, `n = 1..size`. Every Box of a collection has a distinct `boxId` (collision resistance of SHA-256), and `n` is recoverable from it with the published descriptor: compute `boxId(n)` for the CoA's `number` and compare — one hash — or scan `n = 1..size` when no number is given — `size` hashes (201 for both collections below). `n = 0` is never a Box; the tool uses it as a probe value only.

### 2.5 The network byte

`network` is `00` fixture, `01` testnet, `02` mainnet (G2 §2). It is a constructor constant of the Box's code region, at byte 117 of the lock script, written as a Script number: `00` (`OP_0`), `51` (`OP_1`), `52` (`OP_2`). It is one byte for all three networks, so the identity offsets after it do not move: `network` 117, `issuerId` 119, `collectionId` 152, `boxId` 185, code region 36,984 B (established from the bytes by `collection.js`, self-test `b2`). In the signature message it is the one byte `00` / `01` / `02` (G2 §3). Network 00 exists only in the local vectors.

### 2.6 The exception: the `lib.js` fixture constants

`ISSUER_ID`, `COLLECTION_ID` and `BOX_ID` of `vault/qps2/lib.js` predate these rules and are **not** derived by them: `SHA-256(utf8("boxsv42-g2-slice2b-issuer"))`, `SHA-256(utf8("boxsv42-g2-slice2b-collection"))`, `SHA-256(utf8("boxsv42-g2-slice2b-box-0001"))`. They stay as they are (the vectors and the Classic suite rest on them), are valid on network 00 only, and the tool accepts them only through `--issuer-id` / `--collection-id` on network 00.

## 3. What the chain shows, and what a Certificate of Authenticity must match

The code region of a Box output carries `network` ‖ `issuerId` ‖ `collectionId` ‖ `boxId` and nothing else that identifies it (G2 §2). With the published descriptor of the collection, a checker verifies a CoA (G2 §7 JSON) field by field:

| CoA field | Must equal |
|---|---|
| `collection.id` | the descriptor's `collectionId`, and the `collectionId` literal of the Box's code region |
| `collection.name`, `collection.size` | the descriptor's `name` and `size` (so `collectionId` recomputes) |
| `number` | the `n` of which `box.id` = `boxId(n)`; `1 ≤ n ≤ size` |
| `box.id` | the `boxId` literal of the Box's code region |
| `box.genesis` | the outpoint whose output carries that code region |
| `issuer.pubkey` | `SHA-256(ascii("BoxSV/issuer/v1") ‖ issuer.pubkey) == collection.id`, and the issuer's signature verifies |

Officiality itself is G2 §7 / D4 and is not redefined here: the code region must equal the published masked template (§4). A Box whose `issuerId` is not the BoxSV issuer's is a Box of somebody else's deployment of the open protocol.

## 4. The template rule and the Classic pin

- **Masked template hash** = SHA-256 of the code region of a release-shape Box (canonical-zero constructor, continuation form) with the 32-byte `boxId` slot — bytes 185–216 — zeroed. Definition and locator: `vault/qps2/template.js` (its pure functions are in `vault/qps2/template-core.js`, shared with `collection.js`).
- **One masked template hash per (`network`, `issuerId`, `collectionId`)**, and per QPS2 build (artifact md5). Established from the bytes: across the Boxes of a collection the code regions differ only inside the `boxId` slot, and not at all with the state; with one `boxId` held fixed, across the three networks they differ in byte 117 only, across two collections of one issuer inside the `collectionId` slot only, across two issuers inside the `issuerId` and `collectionId` slots only — and each gives a different hash.
- **No recompilation per collection.** The constructor constants are placeholders in the compiled artifact (`artifacts/qps2box.json`, md5 `60ef81e5d2e34bff430588ecaba34dd0`): a collection is an instantiation of the same build. A new QPS2 *build* is a different matter: it needs `template.js` re-run, the tool's pinned md5 and offsets updated, and the Classic contract recompiled (`vault/classic/README.md`).
- **The Classic pin equals it.** A Classic box (VAULT-0004) carries `qpsTemplateHash` in its state, set at mint; `upgrade` requires `SHA-256(code region with the boxId slot zeroed) == qpsTemplateHash`, plus the identity literals and the canonical-zero block. So a Classic Box may upgrade only into the QPS2 collection whose masked template hash was written at its mint. **A wrong pin cannot be repaired by any transition** (fail closed, `vault/classic` U01): minting writes the descriptor's `classicPin`, which the tool prints.

What the tool asserts before it writes a descriptor: the artifact is the release build (md5); the state tail of every built lock parses at scryptlib's own `codePart` boundary; the code region is 36,984 B and ends with `OP_RETURN`; the network literal at 117 is the requested network's; `issuerId` and `collectionId` occur exactly once, at 119 and 152; `boxId` occurs exactly once, at 185; the genesis-state literals (bytes 217–307) are canonical zero; all code regions built — Box #1, Box #size, the probe `boxId(0)` and Box #1 under a non-zero state — have the same length, the same masked template hash, and differ only inside the `boxId` slot.

## 5. Collections

| | `fixture` | `g3-testnet` | launch collection — **rules approved, named by theme, exact name pending** |
|---|---|---|---|
| Status | the `lib.js` constants (§2.6), local vectors only | the **G3 rehearsal collection** | **D7 approved, D8 named by theme; exact name being confirmed** |
| `network` | `00` | `01` testnet | `02` mainnet |
| Issuer | `--issuer-id` / `--collection-id` overrides | test identity, label `g3-test` | the BoxSV issuer identity key — **not created** |
| `name` | `fixture` (metadata only; not hashed) | `Genesis (testnet rehearsal)` | `BoxSV Countries` (proposed, D8) |
| `size` | 1 (the suite's Box 0001) | 201 | 201 |
| `issuerId` | `1dd13ceebebb0dbcf150f6734dd1a8bed5a215fd4479b058cbac26f4a68d7570` | `c588e9c3efbea7445e8a72908670506aeb7d3c4f35a409ce9396f17e1c93980a` | pending the key |
| `collectionId` | `48485dcd7da84c86faed6e28b99e2aa25a98e9d6311e2d413f07d8e5a5970be5` | `47981964fd629511d9bec0b66dcaf6b80ae57119455e75526e778c8007c0f64b` | pending the key |
| `maskedTemplateHash` = `classicPin` | `ff8eac1a1643de27b37908a032f8673a67a93ae0f4a73a550dd0aaf5b8e8dfba` | `d7c7874a3ae86a3c9c5369f5dc3ec3b6fd8ab15c797f61b8703bc20e2e89a9ed` | pending the key |
| Descriptor | `vault/qps2/artifacts/collections/fixture.json` | `vault/qps2/artifacts/collections/g3-testnet.json` | **none — and none may exist before the issuer identity does** |

`g3-testnet`: Box #1 `a569bb06ccfad7c08d34ff84edc690ba187524c41226ad491d037fe179315550`, Box #201 `f22de376d9e3902405c390ef25a5b46083de3c9c25e88ae6494f591cce3727b2`. Its pin is for testnet Classic mints of the rehearsal only.

**The launch collection.** Decided on #42: the rules (D7), and that launch collections are **named by theme**, so that later launches each carry their own theme name (D8). The first theme is countries - which is what the 201 Boxes are. Proposed exact name: `BoxSV Countries`; size 201; network 02. Not fixed, because they derive from a key that does not exist: `issuerId`, `collectionId`, every `boxId`, the masked template hash and the Classic pin. When the owner has created the issuer identity (§2.1), the descriptor is produced — and reviewed — with:

```
node collection.js --network 02 --issuer-key <33-byte compressed public key of the issuer identity> --name "BoxSV Countries" --size 201 --label boxsv-countries
```

and its `collectionId` and `classicPin` published (boxsv.com, `check.html`, G2 §7) before the first Classic mint. Approved so far: (1) the rules (D7). Still to confirm or approve: (2) the exact name (`BoxSV Countries`) and the size; (3) the creation of the issuer identity key; (4) the resulting ids and pin.

## 6. The tool — `vault/qps2/collection.js`

No compiler, no network, no key with funds: it hashes bytes and builds lock scripts in memory from the release artifact.

```
node collection.js --network 00|01|02 (--issuer-key <33-byte hex> | --test-issuer <label>) --name <name> --size <n> --label <file-label> [--out artifacts/collections]
node collection.js --network 00 --issuer-id <hex> --collection-id <hex> --name <name> --size <n> --label <file-label>     # the lib.js fixture constants
node collection.js --verify <descriptor.json>
node collection.js --self-test
```

- It checks the artifact md5, derives the ids, instantiates continuation-form locks for `boxId(1)` and `boxId(size)` (one when `size` is 1) under the canonical-zero initial state (`gen 0`, PACKED, `sealNo 0`, `contentRef 0`, `price 0`, `sellerHash 0`, `owner` 0), computes the masked template hash with `template.js`'s own functions, asserts §4, writes `artifacts/collections/<label>.json` and prints the Classic pin. A label that already exists with other content is not overwritten: a label names one collection.
- `--verify` recomputes everything from the stored inputs and compares every field; the label is pinned by the file name. A changed stored input shows in the fields it derives (a changed `size` changes `collectionId`, the Box IDs and the pin), a changed output in itself.
- Refused (exit 2): a test issuer on network 02; the fixture overrides off network 00; `size` below 1 or above 2^32−1, or not an integer; a public key that is not a compressed secp256k1 point; a name or label that breaks the text rule of §2; an unsafe file label. Exit 1: a failed check. Exit 0: OK.
- `--self-test` (38 checks, all passing on the committed files): (a) network 00 plus the `lib.js` constants reproduces the known `ff8eac1a…`, equal to `evidence/qps2-template.json` — the value `vault/classic` reads as its pin; (b) invariance within a collection, and separation across networks, collections and issuers; (c) the network-02 refusal of a test issuer, the network-00-only fixture overrides, malformed issuer keys; (d) the size bounds; (e) the derivations against §7's independently computed values; (f) both committed descriptors verify; (g) eleven tampered descriptors are detected, each by the fields that differ; (h) the text and file-label rules.

Descriptor (the rehearsal collection, abbreviated):

```json
{ "format": "boxsv-qps2-collection", "version": 1, "label": "g3-testnet", "network": "01",
  "issuer": { "kind": "test", "label": "g3-test" },
  "issuerId": "c588e9c3…", "collectionId": "47981964…", "name": "Genesis (testnet rehearsal)", "size": 201,
  "maskedTemplateHash": "d7c7874a…", "classicPin": "d7c7874a…", "artifactMd5": "60ef81e5…",
  "offsets": { "network": 117, "issuerId": 119, "collectionId": 152, "boxId": 185, "genesisState": 217, "codeRegionBytes": 36984 },
  "sampleBoxIds": [ { "n": 1, "boxId": "a569bb06…" }, { "n": 201, "boxId": "f22de376…" } ] }
```

`issuer` is the stored input (`kind` `key` with `publicKey`, `test` with `label`, or `fixture` with the two constants); everything after it derives from `network`, `issuer`, `name` and `size`. `label` names the file and nothing else — it is not an identity.

## 7. Worked examples, computed independently

Values computed with Python's `hashlib` from the rules above (not a port of the tool); the tool's self-test (e) must reproduce them.

```python
import hashlib, struct
H = lambda b: hashlib.sha256(b).hexdigest()
issuer = lambda pub: H(b'BoxSV/issuer/v1' + pub)
test   = lambda label: H(b'BoxSV/test-issuer/v1' + label.encode('utf-8'))
coll   = lambda iss, name, size: H(b'BoxSV/collection/v1' + bytes.fromhex(iss) + name.encode('utf-8') + struct.pack('<I', size))
box    = lambda c, n: H(b'BoxSV/box/v1' + bytes.fromhex(c) + struct.pack('<I', n))
```

| Input | Output |
|---|---|
| test identity, label `g3-test` | `c588e9c3efbea7445e8a72908670506aeb7d3c4f35a409ce9396f17e1c93980a` |
| that issuerId, `Genesis (testnet rehearsal)`, 201 | `47981964fd629511d9bec0b66dcaf6b80ae57119455e75526e778c8007c0f64b` |
| that collectionId, n = 1 | `a569bb06ccfad7c08d34ff84edc690ba187524c41226ad491d037fe179315550` |
| that collectionId, n = 201 | `f22de376d9e3902405c390ef25a5b46083de3c9c25e88ae6494f591cce3727b2` |
| issuer key `0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798` | `42549e7ddbc7385f576011cf867bc044510804268116ef37a6b84c5385810b4f` |
| that issuerId, `example`, 7 | `c231595442c1866b1747c74e3caf2a616900be1a97be7d8f6417171c4d1b3c67` |
| that collectionId, n = 7 | `60bf974c2cbe4d0b94bef4f58107dafa7dcee07361b619625ed89ec9b02afa90` |

The key of the last three rows is the curve generator, whose private key (1) is public knowledge: it is a format example and can never be an identity. The masked template hashes cannot be computed this way — they need the compiled artifact — so they rest on the tool's checks (§4) and on the fixture value `ff8eac1a…` that the tool reproduces.

## 8. Not done · not verified · open

- **Issuer identity**: not created. Owner-approved key action before G5; until it exists the launch collection has no ids, no template hash and no pin.
- **Launch collection**: rules approved and named by theme (D7, D8); exact name being confirmed (§5). No mainnet descriptor is generated or committed; the tool's network-02 path takes `--issuer-key` only and is exercised in memory (self-test `b2`, `c3`), never written.
- **Not wired**: the wallet's and `check.html`'s pins (G2 §7, §10 — the desktop shell ships a network-0 fixture pin), the CoA builder and verifier, the Classic mint that writes `classicPin`, and a recogniser that maps an on-chain lock script to its descriptor. `template-core.js` has the locator such a checker needs.
- **Test-issuer collections cannot sign certificates** (§2.2); the rehearsal collection rehearses identity, template and pin.
- **Not verified**: nothing on this page was run against a node or a network — the template hashes are properties of the compiled artifact under the local build; the artifact itself carries the G2 caveats (local JS interpreter, relay policy unverified).
