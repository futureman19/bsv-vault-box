'use strict'
// QPS2 COLLECTION IDENTITY — BoxSV #42, design/issue42/collection-identity.md (G3 prep). LOCAL ONLY.
// Derives a collection's identity (issuerId, collectionId, boxId(n)) and its masked template hash / Classic pin
// from the RELEASE ARTIFACT and compiles nothing: the constructor constants of the compiled template are
// placeholders filled at instantiation, so a new collection is a new instantiation of the same build, never a
// new build. No compiler, no network, no funded key, no transaction: the tool hashes bytes and builds lock
// scripts in memory.
//
//   node collection.js --network 00|01|02 (--issuer-key <33-byte hex> | --test-issuer <label>)
//                       --name <name> --size <n> --label <file-label> [--out artifacts/collections]
//       writes <out>/<label>.json and prints the Classic pin. --issuer-id <hex> --collection-id <hex> override
//       the derivations with the lib.js fixture constants (network 00 only: the known fixture collection).
//   node collection.js --verify <descriptor.json>
//       recomputes everything from the stored inputs and compares every field.
//   node collection.js --self-test
//       reproduces the known fixture hash, checks the invariance rules and the refusals, verifies the
//       committed descriptors and detects a tampered one.
//
// Exit code 0 = OK, 1 = a check failed, 2 = refused input / usage.
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const L = require('./lib')
const T = require('./template-core')

const ARTIFACT = path.join(__dirname, 'artifacts', 'qps2box.json')
// the release build the offsets and the known hash belong to (vault/qps2/README.md, G2.md section 7,
// vault/classic/lib.js). A new QPS2 build means: template.js re-run, this pin and the Classic contract re-pinned.
const RELEASE_ARTIFACT_MD5 = 'db24a72ba5f80c5209fef6f5fddbb1bd'
const KNOWN_FIXTURE_HASH = '217be4836f5d40fc21d5771c13cfaacf0aefbe019dd3f1d02352713a3a31e831'
const EVIDENCE = path.join(__dirname, 'evidence', 'qps2-template.json')
const OUT_DEFAULT = path.join(__dirname, 'artifacts', 'collections')
const FORMAT = 'boxsv-qps2-collection'
const VERSION = 1

// The release layout, as vault/qps2/template.js establishes it from the bytes (evidence/qps2-template.json):
// byte offsets into the lock script of a continuation-form Box.
const OFFSETS = { network: 117, issuerId: 119, collectionId: 152, boxId: 185, genesisState: 217, codeRegionBytes: 36992 }
const GENESIS_BYTES = 91 // 217..307: push32 owner, phase, sealNo, gen, push32 contentRef, price, push20 sellerHash
// the constructor's genesis-state literals of the canonical-zero constructor, every value zero (the block
// vault/classic/lib.js pins as CANONICAL_GENESIS)
const CANONICAL_GENESIS = '20' + '00'.repeat(32) + '000000' + '20' + '00'.repeat(32) + '00' + '14' + '00'.repeat(20)
// the compiler pushes `network` as a Script number: one byte at offset 117 for each of the three networks
const NETWORK_OP = { '00': 0x00, '01': 0x51, '02': 0x52 } // OP_0, OP_1, OP_2
const NETWORK_NAME = { '00': 'fixture', '01': 'testnet', '02': 'mainnet' }

// ---- the derivations (collection-identity.md section 2): domain-separated SHA-256 over bytes -------------------
const TAG = {
  issuer: Buffer.from('BoxSV/issuer/v1', 'ascii'),
  testIssuer: Buffer.from('BoxSV/test-issuer/v1', 'ascii'),
  collection: Buffer.from('BoxSV/collection/v1', 'ascii'),
  box: Buffer.from('BoxSV/box/v1', 'ascii'),
}
const sha256 = (...parts) => crypto.createHash('sha256').update(Buffer.concat(parts)).digest('hex')
const uint32LE = n => { const b = Buffer.alloc(4); b.writeUInt32LE(n); return b }
const h = s => Buffer.from(s, 'hex')
const HEX64 = /^[0-9a-f]{64}$/
const MAX_SIZE = 0xffffffff
const MAX_TEXT = 256 // bytes of UTF-8 the tool accepts for a name or a test label (a tool limit, not a rule)

const issuerIdOfKey = publicKey => sha256(TAG.issuer, h(publicKey))
const issuerIdOfTestLabel = label => sha256(TAG.testIssuer, Buffer.from(label, 'utf8'))
const collectionIdOf = (issuerId, name, size) => sha256(TAG.collection, h(issuerId), Buffer.from(name, 'utf8'), uint32LE(size))
const boxIdOf = (collectionId, n) => sha256(TAG.box, h(collectionId), uint32LE(n))

class Refusal extends Error {} // an input the rules do not allow (never a bug in the tool)
const refuse = msg => { throw new Refusal(msg) }
const utf8Length = s => Buffer.byteLength(s, 'utf8')
const canonical = x => JSON.stringify((function sort(v) { // key order independent, for a field-by-field compare
  if (Array.isArray(v)) return v.map(sort)
  if (v && typeof v === 'object') return Object.fromEntries(Object.keys(v).sort().map(k => [k, sort(v[k])]))
  return v
})(x))

// a 33-byte compressed secp256k1 public key: prefix 02 or 03, and x on the curve (x^3 + 7 is a square mod p).
// A rejected value is never echoed (it may be something else than a key).
function checkPublicKey(publicKey) {
  if (typeof publicKey !== 'string' || publicKey.length !== 66 || !/^[0-9a-f]+$/.test(publicKey)) refuse('--issuer-key must be a 33-byte compressed public key as 66 hex digits')
  if (publicKey.slice(0, 2) !== '02' && publicKey.slice(0, 2) !== '03') refuse('--issuer-key must be a COMPRESSED public key: prefix 02 or 03')
  const P = (1n << 256n) - (1n << 32n) - 977n
  const pow = (a, e, m) => { let r = 1n; for (a %= m; e > 0n; e >>= 1n, a = a * a % m) if (e & 1n) r = r * a % m; return r }
  const x = BigInt('0x' + publicKey.slice(2))
  const rhs = (x * x % P * x + 7n) % P
  if (pow(rhs, (P - 1n) / 2n, P) !== 1n) refuse('--issuer-key is not a point of the secp256k1 curve')
}

// a name or a test label is hashed as its UTF-8 bytes, exactly. Two spellings that look alike must not become
// two identities unnoticed, so the tool takes one spelling only: NFC, no leading or trailing whitespace, no
// control characters. (ASCII names, both defined collections included, are unchanged by the rule.)
function checkText(s, flag) {
  if (s !== s.normalize('NFC')) refuse(`${flag} must be in Unicode NFC (normalise it first): its UTF-8 bytes are hashed`)
  if (s !== s.trim()) refuse(`${flag} must not begin or end with whitespace: its UTF-8 bytes are hashed`)
  if (/[\u0000-\u001f\u007f]/.test(s)) refuse(`${flag} must not contain control characters`)
}

// The inputs of a descriptor, checked against the rules. Shared by the command line and by --verify.
//   issuer = { kind: 'key', publicKey }             the owner-approved BoxSV issuer identity (any network)
//          | { kind: 'test', label }                a test identity: network 00 and 01 only
//          | { kind: 'fixture', issuerId, collectionId }  the lib.js fixture constants: network 00 only
function validateInput(input) {
  const { network, issuer, name, size, label } = input
  if (!/^(00|01|02)$/.test(network == null ? '' : String(network))) refuse('--network must be 00 (fixture), 01 (testnet) or 02 (mainnet)')
  if (typeof label !== 'string' || !/^[a-z0-9][a-z0-9-]{0,39}$/.test(label)) refuse('--label must match /^[a-z0-9][a-z0-9-]{0,39}$/ (it names the descriptor file and nothing else)')
  if (typeof name !== 'string' || name.length === 0 || utf8Length(name) > MAX_TEXT) refuse(`--name must be 1 to ${MAX_TEXT} bytes of UTF-8`)
  if (typeof name === 'string') checkText(name, '--name') // the bytes that are hashed: no typo may pass silently
  if (!Number.isInteger(size) || size < 1 || size > MAX_SIZE) refuse(`--size must be an integer from 1 to 2^32-1 (${MAX_SIZE}): "#n of size" is a uint32`)
  if (!issuer || typeof issuer !== 'object') refuse('an issuer identity is required: --issuer-key or --test-issuer')
  if (issuer.kind === 'test') {
    if (network === '02') refuse('a TEST issuer identity is valid on network 00 and 01 only: network 02 (mainnet) needs --issuer-key, the owner-approved BoxSV issuer identity')
    if (typeof issuer.label !== 'string' || issuer.label.length === 0 || utf8Length(issuer.label) > MAX_TEXT) refuse(`--test-issuer must be 1 to ${MAX_TEXT} bytes of UTF-8`)
    checkText(issuer.label, '--test-issuer')
  } else if (issuer.kind === 'key') checkPublicKey(issuer.publicKey)
  else if (issuer.kind === 'fixture') {
    if (network !== '00') refuse('--issuer-id / --collection-id override the derivations with the lib.js fixture constants and are accepted on network 00 only')
    if (!HEX64.test(issuer.issuerId || '') || !HEX64.test(issuer.collectionId || '')) refuse('--issuer-id and --collection-id must be 32-byte hex values')
  } else refuse('unknown issuer kind ' + (issuer && issuer.kind))
  return true
}

// ---- the template of a collection, from the bytes ----------------------------------------------------------------
// identity = { issuerId, collectionId }; boxes = [{ what, boxId }]. One code region per entry, built with the
// CANONICAL-ZERO initial state (gen 0, PACKED, sealNo 0, contentRef 0, price 0, sellerHash 0, owner 0), plus
// the first Box again with a non-zero state: the code region must not depend on the state tail. Returns the
// masked template hash and the regions; throws when a rule of the release shape does not hold.
function templateOf(C, network, identity, boxes) {
  const net = BigInt(network)
  const first = boxes[0].boxId
  const probeState = { ...T.ZERO_STATE, owner: first, phase: 1n, sealNo: 1n, gen: 1n, contentRef: identity.issuerId, price: 1n, sellerHash: identity.collectionId.slice(0, 40) }
  const builds = boxes.map(b => ({ what: b.what, boxId: b.boxId, state: { ...T.ZERO_STATE } }))
  builds.push({ what: 'Box #1 with another state', boxId: first, state: probeState })
  const regions = builds.map(b => Object.assign(b, T.codeRegion(C, net, { issuerId: identity.issuerId, collectionId: identity.collectionId, boxId: b.boxId }, b.state)))
  const fail = []
  const check = (cond, msg) => { if (!cond) fail.push(msg) }
  regions.forEach(r => check(r.ok, `${r.what}: the state tail does not parse at the scryptlib codePart boundary (tail ${r.tail ? r.tail.start : 'none'}, codePart ${r.scryptlibEnd})`))
  if (fail.length) throw new Error('the release shape does not parse:\n  ' + fail.join('\n  '))
  const primary = regions[0].code
  const maskedOf = code => sha256(T.mask(code, [[OFFSETS.boxId, 32]]))
  const at = name => `byte ${OFFSETS[name]}`
  // the release layout: template.js's offsets, for this network and identity
  check(primary.length === OFFSETS.codeRegionBytes, `the code region is ${primary.length} B, not ${OFFSETS.codeRegionBytes}`)
  check(primary[primary.length - 1] === 0x6a, 'the code region does not end with the OP_RETURN separator')
  check(primary[OFFSETS.network] === NETWORK_OP[network] && primary[OFFSETS.network + 1] === 0x20,
    `the network literal at ${at('network')} is 0x${primary[OFFSETS.network].toString(16).padStart(2, '0')}, not 0x${NETWORK_OP[network].toString(16)} (network ${network}, ${NETWORK_NAME[network]})`)
  check(T.offsets(primary, h(identity.issuerId)).join() === String(OFFSETS.issuerId), `the issuerId literal is not exactly once at ${at('issuerId')}`)
  check(T.offsets(primary, h(identity.collectionId)).join() === String(OFFSETS.collectionId), `the collectionId literal is not exactly once at ${at('collectionId')}`)
  regions.forEach(r => check(T.offsets(r.code, h(r.boxId)).join() === String(OFFSETS.boxId), `${r.what}: the boxId literal is not exactly once at ${at('boxId')}`))
  check(primary.slice(OFFSETS.genesisState, OFFSETS.genesisState + GENESIS_BYTES).toString('hex') === CANONICAL_GENESIS, `the constructor genesis-state literals at ${at('genesisState')} are not canonical zero`)
  // the rule: one masked template hash per (network, issuerId, collectionId)
  const masked = maskedOf(primary)
  regions.forEach(r => {
    check(r.code.length === primary.length, `${r.what}: the code region length depends on the Box (${r.code.length} B)`)
    check(maskedOf(r.code) === masked, `${r.what}: another masked template hash`)
    const d = T.diffBytes(primary, r.code), outside = d.filter(i => !T.inSlot(i, OFFSETS.boxId)).length
    if (r.boxId === first) check(d.length === 0, `${r.what}: the code region depends on the state tail (${d.length} bytes)`)
    // every differing byte inside the boxId slot (32 at most: bytes may coincide, as template.js records)
    else check(d.length >= 1 && outside === 0, `${r.what}: the code regions differ in ${d.length} bytes, ${outside} of them outside the boxId slot ${at('boxId')}..+32`)
  })
  for (let i = 1; i < boxes.length; i++) check(boxes[i].boxId !== first, `${boxes[i].what} has the boxId of Box #1`)
  if (fail.length) throw new Error('the collection does not satisfy the template rule:\n  ' + fail.join('\n  '))
  return { masked, regions, lockBytes: regions[0].buf.length, tailBytes: regions[0].buf.length - OFFSETS.codeRegionBytes }
}

// the descriptor of a collection: the ids from the inputs, the template hash from the release artifact bytes
function buildCollection(C, input) {
  validateInput(input)
  const md5 = crypto.createHash('md5').update(fs.readFileSync(ARTIFACT)).digest('hex')
  if (md5 !== RELEASE_ARTIFACT_MD5) throw new Error(`the QPS2 artifact is not the release build: md5 ${md5}, pinned ${RELEASE_ARTIFACT_MD5}`)
  const network = input.network, fixture = input.issuer.kind === 'fixture', size = input.size
  const issuerId = fixture ? input.issuer.issuerId : input.issuer.kind === 'key' ? issuerIdOfKey(input.issuer.publicKey) : issuerIdOfTestLabel(input.issuer.label)
  const collectionId = fixture ? input.issuer.collectionId : collectionIdOf(issuerId, input.name, size)
  // Box #1 and Box #size (one Box when size is 1). The fixture's is the suite's literal (lib.js BOX_ID, box 0001).
  const sampleBoxIds = fixture ? [{ n: 1, boxId: L.BOX_ID }]
    : [{ n: 1, boxId: boxIdOf(collectionId, 1) }].concat(size === 1 ? [] : [{ n: size, boxId: boxIdOf(collectionId, size) }])
  // a boxId that is no Box of the collection: n = 0 is outside 1..size (the fixture: the suite's second Box literal)
  const probe = fixture ? sha256(Buffer.from('boxsv42-g2-another-box-0002', 'utf8')) : boxIdOf(collectionId, 0)
  const boxes = sampleBoxIds.map(s => ({ what: `Box #${s.n}`, boxId: s.boxId }))
  boxes.push({ what: 'the probe boxId', boxId: probe })
  const tpl = templateOf(C, network, { issuerId, collectionId }, boxes)
  const desc = {
    format: FORMAT, version: VERSION, label: input.label, network,
    issuer: { kind: input.issuer.kind, publicKey: input.issuer.publicKey, label: input.issuer.label, issuerId: input.issuer.issuerId, collectionId: input.issuer.collectionId },
    issuerId, collectionId, name: input.name, size,
    maskedTemplateHash: tpl.masked, classicPin: tpl.masked, artifactMd5: RELEASE_ARTIFACT_MD5,
    offsets: { network: OFFSETS.network, issuerId: OFFSETS.issuerId, collectionId: OFFSETS.collectionId, boxId: OFFSETS.boxId, genesisState: OFFSETS.genesisState, codeRegionBytes: OFFSETS.codeRegionBytes },
    sampleBoxIds,
  }
  Object.keys(desc.issuer).forEach(k => { if (desc.issuer[k] === undefined) delete desc.issuer[k] }) // only the fields of the kind
  return { desc, tpl, probe }
}

// ---- commands ---------------------------------------------------------------------------------------------------------
function usage() {
  console.error([
    'usage: node collection.js --network 00|01|02 (--issuer-key <33-byte hex> | --test-issuer <label>) --name <name> --size <n> --label <file-label> [--out artifacts/collections]',
    '       node collection.js --network 00 --issuer-id <hex> --collection-id <hex> --name <name> --size <n> --label <file-label>   (the lib.js fixture constants)',
    '       node collection.js --verify <descriptor.json>',
    '       node collection.js --self-test',
  ].join('\n'))
}

function parseArgs(argv) {
  const TAKES = ['--network', '--issuer-key', '--test-issuer', '--issuer-id', '--collection-id', '--name', '--size', '--label', '--out', '--verify']
  const a = { selfTest: false }, seen = new Set()
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i]
    if (k === '--self-test') { a.selfTest = true; seen.add(k); continue }
    if (!TAKES.includes(k)) refuse('unknown argument ' + k)
    if (seen.has(k)) refuse(k + ' is given twice')
    seen.add(k)
    const v = argv[i + 1]
    if (v == null || v.startsWith('--')) refuse(k + ' needs a value')
    a[k.slice(2)] = v; i++
  }
  return a
}

function inputFromArgs(a) {
  const issuer = a['issuer-key'] ? { kind: 'key', publicKey: a['issuer-key'].toLowerCase() }
    : a['test-issuer'] ? { kind: 'test', label: a['test-issuer'] }
      : a['issuer-id'] || a['collection-id'] ? { kind: 'fixture', issuerId: (a['issuer-id'] || '').toLowerCase(), collectionId: (a['collection-id'] || '').toLowerCase() }
        : null
  if ((a['issuer-key'] ? 1 : 0) + (a['test-issuer'] ? 1 : 0) + (a['issuer-id'] || a['collection-id'] ? 1 : 0) > 1) refuse('give ONE issuer identity: --issuer-key, --test-issuer, or --issuer-id with --collection-id')
  if (issuer && issuer.kind === 'fixture' && !(a['issuer-id'] && a['collection-id'])) refuse('--issuer-id and --collection-id are given together')
  const m = /^(0|[1-9]\d{0,9})$/.exec(a.size || '')
  return { network: a.network, issuer, name: a.name, size: m ? Number(m[0]) : NaN, label: a.label }
}

const ROOT = path.join(__dirname, '..', '..')
const rel = p => { const r = path.relative(ROOT, p).replace(/\\/g, '/'); return r.startsWith('../') ? path.resolve(p).replace(/\\/g, '/') : r } // repo-relative, for the log

function generate(C, a) {
  const input = inputFromArgs(a)
  for (const k of ['network', 'name', 'label']) if (!input[k]) refuse('--' + k + ' is required')
  if (a.size == null) refuse('--size is required')
  const { desc, tpl } = buildCollection(C, input)
  const file = path.join(a.out ? path.resolve(a.out) : OUT_DEFAULT, desc.label + '.json')
  const text = JSON.stringify(desc, null, 1) + '\n'
  if (fs.existsSync(file) && fs.readFileSync(file, 'utf8') !== text) throw new Error(`${rel(file)} exists with different content: a label names one collection (delete the file deliberately to redefine it)`)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
  const who = desc.issuer.kind === 'key' ? `the issuer public key ${desc.issuer.publicKey}` : desc.issuer.kind === 'test' ? `a TEST identity, label "${desc.issuer.label}"` : 'the lib.js fixture constants'
  console.log(`collection "${desc.name}" (${desc.size} Box${desc.size === 1 ? '' : 'es'}), network ${desc.network} (${NETWORK_NAME[desc.network]}), issuerId from ${who}`)
  console.log(`issuerId     ${desc.issuerId}`)
  console.log(`collectionId ${desc.collectionId}`)
  desc.sampleBoxIds.forEach(s => console.log(`Box #${s.n}${fixtureNote(desc)} boxId ${s.boxId}`))
  console.log(`release shape: lock ${tpl.lockBytes} B = code region ${OFFSETS.codeRegionBytes} B + state tail ${tpl.tailBytes} B; network ${OFFSETS.network} (0x${NETWORK_OP[desc.network].toString(16).padStart(2, '0')}), issuerId ${OFFSETS.issuerId}, collectionId ${OFFSETS.collectionId}, boxId ${OFFSETS.boxId}`)
  console.log(`masked template hash, one for network ${desc.network} + this issuerId + this collectionId: ${tpl.regions.length} code regions (${tpl.regions.map(r => r.what).join('; ')}), all equal, differing only inside the boxId slot`)
  console.log(`CLASSIC PIN ${desc.maskedTemplateHash}`)
  console.log(`  Classic mint writes this value into the box's qpsTemplateHash (a new collection needs only a new pin, no recompilation); a wrong pin cannot be repaired by any transition`)
  console.log(`descriptor written: ${rel(file)} (verify: node collection.js --verify ${rel(file)})`)
  if (desc.network === '02') console.log('MAINNET: issuerId is SHA-256 of the given public key. Confirm it is the owner-approved BoxSV issuer identity before anything is minted with it.')
}
const fixtureNote = desc => (desc.issuer.kind === 'fixture' ? ' (lib.js BOX_ID, not derived)' : '')

// A descriptor verifies when EVERY field equals what its stored inputs (network, issuer, name, size, label)
// derive: the ids by the rules, the template hash from the release artifact bytes. A stored input that was
// changed makes the derived fields differ; a changed output differs itself. The label derives nothing, so
// `expectLabel` (the file name) is what pins it. Returns the fields that differ.
function verifyDescriptor(C, stored, name = 'descriptor', expectLabel = null) {
  if (!stored || stored.format !== FORMAT || stored.version !== VERSION) throw new Error(`${name}: not a ${FORMAT} v${VERSION} descriptor`)
  const input = { network: stored.network, issuer: stored.issuer, name: stored.name, size: stored.size, label: stored.label }
  const { desc } = buildCollection(C, input) // every rule of the release shape, from the stored inputs
  const bad = [...new Set([...Object.keys(stored), ...Object.keys(desc)])].filter(k => canonical(stored[k]) !== canonical(desc[k]))
  if (expectLabel != null && stored.label !== expectLabel) bad.push('label')
  return { desc, bad }
}
function verifyFile(C, file) {
  const r = verifyDescriptor(C, JSON.parse(fs.readFileSync(file, 'utf8')), rel(file), path.basename(file, '.json'))
  if (r.bad.length) throw new Error(`${rel(file)}: ${r.bad.length} field(s) differ from what the stored inputs derive (the label, from the file name): ${r.bad.join(', ')}`)
  return r
}

// ---- self-test --------------------------------------------------------------------------------------------------------
const VECTORS = { // worked examples of collection-identity.md section 7, computed with Python's hashlib from the rule text
  issuer: { label: 'g3-test', issuerId: 'c588e9c3efbea7445e8a72908670506aeb7d3c4f35a409ce9396f17e1c93980a' },
  collection: { issuerId: 'c588e9c3efbea7445e8a72908670506aeb7d3c4f35a409ce9396f17e1c93980a', name: 'Genesis (testnet rehearsal)', size: 201, collectionId: '47981964fd629511d9bec0b66dcaf6b80ae57119455e75526e778c8007c0f64b' },
  box: { collectionId: '47981964fd629511d9bec0b66dcaf6b80ae57119455e75526e778c8007c0f64b', 1: 'a569bb06ccfad7c08d34ff84edc690ba187524c41226ad491d037fe179315550', 201: 'f22de376d9e3902405c390ef25a5b46083de3c9c25e88ae6494f591cce3727b2' },
  key: { // the curve generator: its private key (1) is public knowledge, so it can never be an identity
    publicKey: '0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798', issuerId: '42549e7ddbc7385f576011cf867bc044510804268116ef37a6b84c5385810b4f',
    name: 'example', size: 7, collectionId: 'c231595442c1866b1747c74e3caf2a616900be1a97be7d8f6417171c4d1b3c67', box7: '60bf974c2cbe4d0b94bef4f58107dafa7dcee07361b619625ed89ec9b02afa90' },
}
const G3 = { network: '01', issuer: { kind: 'test', label: 'g3-test' }, name: 'Genesis (testnet rehearsal)', size: 201, label: 'g3-testnet' }
const FIXTURE = { network: '00', issuer: { kind: 'fixture', issuerId: L.ISSUER_ID, collectionId: L.COLLECTION_ID }, name: 'fixture', size: 1, label: 'fixture' }

function selfTest(C) {
  const rows = []
  // a row passes when fn() returns true; a thrown error (refusal or failed check) is a failure with its message
  const t = (id, what, fn) => {
    try { const r = fn(); rows.push({ id, ok: r === true, what, note: r === true ? '' : String(r) }) }
    catch (e) { rows.push({ id, ok: false, what, note: e.message }) }
  }
  // fn must be REFUSED (a Refusal whose message matches); anything else is a failure
  const tRefuses = (id, what, fn, re) => t(id, what, () => {
    try { fn() } catch (e) { if (e instanceof Refusal && re.test(e.message)) return true; throw new Error('refused for another reason: ' + e.message) }
    return 'NOT refused'
  })
  const onlySlot = (a, b, slots) => { const d = T.diffBytes(a, b); return d.length > 0 && d.every(i => slots.some(([o, n]) => i >= o && i < o + n)) }

  // (a) the known fixture hash: the whole tool against the value template.js, G2.md and the Classic pin rest on
  const fx = buildCollection(C, FIXTURE)
  t('a1', 'network 00 + the lib.js fixture constants give the KNOWN masked template hash 217be483…', () => fx.desc.maskedTemplateHash === KNOWN_FIXTURE_HASH || fx.desc.maskedTemplateHash)
  t('a2', 'fixture descriptor: classicPin == maskedTemplateHash == 217be483…, artifact md5 db24a72b…', () => fx.desc.classicPin === KNOWN_FIXTURE_HASH && fx.desc.artifactMd5 === RELEASE_ARTIFACT_MD5 || JSON.stringify(fx.desc))
  t('a3', 'evidence/qps2-template.json (what vault/classic reads as its pin) carries the same hash and artifact', () => {
    const ev = JSON.parse(fs.readFileSync(EVIDENCE, 'utf8'))
    return ev.release.maskedTemplateHash === KNOWN_FIXTURE_HASH && ev.artifactMd5 === RELEASE_ARTIFACT_MD5 || JSON.stringify([ev.release.maskedTemplateHash, ev.artifactMd5])
  })
  t('a4', 'template.js offsets: network 117 (OP_0), issuerId 119, collectionId 152, boxId 185, code region 36992 B', () => fx.desc.sampleBoxIds[0].boxId === L.BOX_ID && fx.tpl.regions[0].code[117] === 0x00 && fx.desc.offsets.boxId === 185 && fx.tpl.regions[0].code.length === 36992 || 'mismatch')

  // (b) invariance
  const g3 = buildCollection(C, G3)
  t('b1', 'g3-testnet: Box #1, Box #201, the probe boxId and Box #1 with another state share one masked template hash and differ only inside the boxId slot', () => g3.tpl.regions.length === 4 && g3.tpl.regions.every(r => sha256(T.mask(r.code, [[185, 32]])) === g3.desc.maskedTemplateHash) && g3.tpl.regions.slice(1).every(r => r.code.equals(g3.tpl.regions[0].code) || onlySlot(g3.tpl.regions[0].code, r.code, [[185, 32]])) || 'not invariant')
  const cross = ['00', '01', '02'].map(n => templateOf(C, n, { issuerId: g3.desc.issuerId, collectionId: g3.desc.collectionId }, [{ what: 'Box #1', boxId: g3.desc.sampleBoxIds[0].boxId }]))
  t('b2', 'one hash per network: the g3 identity on 00 / 01 / 02 gives three different masked template hashes whose code regions differ in byte 117 only', () => {
    const hashes = cross.map(c => c.masked)
    return new Set(hashes).size === 3 && hashes[1] === g3.desc.maskedTemplateHash && cross[0].regions[0].code[117] === 0x00 && cross[1].regions[0].code[117] === 0x51 && cross[2].regions[0].code[117] === 0x52 && [1, 2].every(i => onlySlot(cross[0].regions[0].code, cross[i].regions[0].code, [[117, 1]]) && T.diffBytes(cross[0].regions[0].code, cross[i].regions[0].code).length === 1) || hashes.join(' ')
  })
  const base = g3.tpl.regions[0].code
  const box1 = g3.desc.sampleBoxIds[0].boxId
  const sameBox = (issuerId, collectionId) => templateOf(C, '01', { issuerId, collectionId }, [{ what: 'Box #1', boxId: box1 }]).regions[0].code // the SAME boxId in another template
  const otherName = buildCollection(C, { ...G3, name: G3.name + ' x' })
  const otherIssuer = buildCollection(C, { ...G3, issuer: { kind: 'test', label: 'g3-test-x' } })
  const I = [[119, 32], [152, 32]] // the issuerId and collectionId slots
  t('b3', 'another collection (same issuer, another name): another collectionId and masked template hash; with the same boxId the code regions differ inside the collectionId slot only', () => otherName.desc.issuerId === g3.desc.issuerId && otherName.desc.collectionId !== g3.desc.collectionId && otherName.desc.maskedTemplateHash !== g3.desc.maskedTemplateHash && onlySlot(base, sameBox(g3.desc.issuerId, otherName.desc.collectionId), [[152, 32]]) || 'not separated')
  t('b4', 'another issuer (another test label): another issuerId, collectionId and masked template hash; with the same boxId the code regions differ inside the issuerId and collectionId slots only', () => otherIssuer.desc.issuerId !== g3.desc.issuerId && otherIssuer.desc.collectionId !== g3.desc.collectionId && otherIssuer.desc.maskedTemplateHash !== g3.desc.maskedTemplateHash && onlySlot(base, sameBox(otherIssuer.desc.issuerId, otherIssuer.desc.collectionId), I) || 'not separated')
  t('b5', 'Box IDs are bound to the collection: boxId(1) of another collection differs from Box #1 of g3-testnet, and Box #201 is not Box #1', () => otherName.desc.sampleBoxIds[0].boxId !== box1 && g3.desc.sampleBoxIds[1].boxId !== box1)

  // (c) a test issuer is never a mainnet template
  tRefuses('c1', 'REFUSED: a test issuer on network 02', () => buildCollection(C, { ...G3, network: '02' }), /TEST issuer identity is valid on network 00 and 01 only/)
  tRefuses('c2', 'REFUSED: the fixture overrides on network 01', () => buildCollection(C, { ...FIXTURE, network: '01' }), /network 00 only/)
  t('c3', 'network 02 takes an issuer key (the identity rule only: nothing is generated) and no mainnet descriptor is in artifacts/collections', () => {
    validateInput({ ...G3, network: '02', issuer: { kind: 'key', publicKey: VECTORS.key.publicKey } })
    const files = fs.existsSync(OUT_DEFAULT) ? fs.readdirSync(OUT_DEFAULT).filter(f => f.endsWith('.json')) : []
    return files.every(f => JSON.parse(fs.readFileSync(path.join(OUT_DEFAULT, f), 'utf8')).network !== '02') || 'a descriptor with network 02 exists'
  })
  tRefuses('c4', 'REFUSED: an issuer key that is not a curve point (33 zero bytes after the prefix)', () => validateInput({ ...G3, issuer: { kind: 'key', publicKey: '02' + '00'.repeat(32) } }), /not a point of the secp256k1 curve/)
  tRefuses('c5', 'REFUSED: a 32-byte (private-key shaped) value as --issuer-key', () => validateInput({ ...G3, issuer: { kind: 'key', publicKey: '11'.repeat(32) } }), /33-byte compressed public key/)

  // (d) size is a uint32 and at least 1
  tRefuses('d1', 'REFUSED: size 0', () => buildCollection(C, { ...G3, size: 0 }), /from 1 to 2\^32-1/)
  tRefuses('d2', 'REFUSED: size 2^32 (4294967296)', () => buildCollection(C, { ...G3, size: 4294967296 }), /from 1 to 2\^32-1/)
  tRefuses('d3', 'REFUSED: a non-integer size', () => buildCollection(C, { ...G3, size: 1.5 }), /from 1 to 2\^32-1/)

  // (e) the derivations against values computed with Python's hashlib from the rule text (collection-identity.md section 7)
  t('e1', 'issuerId of the test label "g3-test"', () => issuerIdOfTestLabel(VECTORS.issuer.label) === VECTORS.issuer.issuerId || issuerIdOfTestLabel(VECTORS.issuer.label))
  t('e2', 'collectionId of (that issuerId, "Genesis (testnet rehearsal)", 201)', () => collectionIdOf(VECTORS.collection.issuerId, VECTORS.collection.name, VECTORS.collection.size) === VECTORS.collection.collectionId || 'differs')
  t('e3', 'boxId(1) and boxId(201) of that collectionId', () => boxIdOf(VECTORS.box.collectionId, 1) === VECTORS.box[1] && boxIdOf(VECTORS.box.collectionId, 201) === VECTORS.box[201] || 'differs')
  t('e4', 'issuerId from a public key, collectionId and boxId(7): the documented example', () => issuerIdOfKey(VECTORS.key.publicKey) === VECTORS.key.issuerId && collectionIdOf(VECTORS.key.issuerId, VECTORS.key.name, VECTORS.key.size) === VECTORS.key.collectionId && boxIdOf(VECTORS.key.collectionId, 7) === VECTORS.key.box7 || 'differs')
  t('e5', 'g3-testnet is that collection: issuerId, collectionId, Box #1, Box #201', () => g3.desc.issuerId === VECTORS.issuer.issuerId && g3.desc.collectionId === VECTORS.collection.collectionId && g3.desc.sampleBoxIds[0].boxId === VECTORS.box[1] && g3.desc.sampleBoxIds[1].boxId === VECTORS.box[201] || 'differs')

  // (f) the committed descriptors
  for (const label of ['fixture', 'g3-testnet']) {
    const file = path.join(OUT_DEFAULT, label + '.json')
    t(`f-${label}`, `${rel(file)} verifies: every field is what its stored inputs derive`, () => {
      if (!fs.existsSync(file)) return 'MISSING'
      const v = verifyFile(C, file)
      return v.desc.label === label && v.desc.network === (label === 'fixture' ? '00' : '01') || 'another label or network'
    })
  }

  // (g) a tampered descriptor is detected: a changed stored input shows in the fields it derives, a changed
  // output in itself; the tampered field is never the one that differs when it is an input
  const tamper = (field, value, expectDiffers) => t(`g-${field}`, `tampered ${field}: detected (${expectDiffers.join(', ')} differ${expectDiffers.length === 1 ? 's' : ''})`, () => {
    const s = JSON.parse(JSON.stringify(g3.desc)); s[field] = value
    let bad
    try { bad = verifyDescriptor(C, s, 'tampered', 'g3-testnet').bad } catch (e) { return e instanceof Refusal ? true : e.message } // refused inputs are detected too
    return expectDiffers.every(f => bad.includes(f)) && bad.length === expectDiffers.length || 'differing fields: ' + (bad.join(', ') || 'none')
  })
  const OUTS = ['maskedTemplateHash', 'classicPin']
  tamper('collectionId', '00'.repeat(32), ['collectionId'])
  tamper('maskedTemplateHash', '00'.repeat(32), ['maskedTemplateHash'])
  tamper('classicPin', '00'.repeat(32), ['classicPin'])
  tamper('size', 200, ['collectionId', 'sampleBoxIds', ...OUTS])
  tamper('name', 'Genesis (testnet rehearsal) 2', ['collectionId', 'sampleBoxIds', ...OUTS])
  tamper('issuer', { kind: 'test', label: 'g3-tesu' }, ['issuerId', 'collectionId', 'sampleBoxIds', ...OUTS])
  tamper('network', '00', OUTS)
  tamper('sampleBoxIds', [{ n: 1, boxId: g3.desc.sampleBoxIds[1].boxId }, { n: 201, boxId: g3.desc.sampleBoxIds[0].boxId }], ['sampleBoxIds'])
  tamper('offsets', { network: 117, issuerId: 119, collectionId: 152, boxId: 186, genesisState: 217, codeRegionBytes: 36992 }, ['offsets'])
  tamper('artifactMd5', 'db24a72ba5f80c5209fef6f5fddbb1be', ['artifactMd5'])
  tamper('label', 'g3-testnet-x', ['label']) // pinned by the file name
  tRefuses('h1', 'REFUSED: a label that is not a file-safe word ("../x")', () => validateInput({ ...G3, label: '../x' }), /--label must match/)
  tRefuses('h2', 'REFUSED: a name with a trailing space (another collectionId would result)', () => validateInput({ ...G3, name: 'Genesis (testnet rehearsal) ' }), /begin or end with whitespace/)
  tRefuses('h3', 'REFUSED: a name that is not NFC ("\\u00e9" as e + combining acute)', () => validateInput({ ...G3, name: 'Ge\u0065\u0301nesis' }), /Unicode NFC/)

  let n = 0
  for (const r of rows) console.log(`${r.ok ? 'PASS' : 'FAIL'} ${r.id}  ${r.what}${r.ok ? '' : '\n      ' + r.note.replace(/\n/g, '\n      ')}`)
  n = rows.filter(r => !r.ok).length
  console.log(`fixture masked template hash     ${fx.desc.maskedTemplateHash}`)
  console.log(`g3-testnet masked template hash ${g3.desc.maskedTemplateHash}`)
  console.log(`${rows.length - n}/${rows.length} checks pass -> QPS2 COLLECTION SELF-TEST ${n ? 'FAIL' : 'PASS'}`)
  return n
}

// ---- main -------------------------------------------------------------------------------------------------------------
function main() {
  const a = parseArgs(process.argv.slice(2))
  const others = Object.keys(a).filter(k => k !== 'selfTest')
  if (a.verify != null && (a.selfTest || others.length > 1)) refuse('--verify takes one file and nothing else')
  if (a.selfTest && others.length) refuse('--self-test takes no other argument')
  const C = L.loadContract()
  if (a.verify != null) {
    const v = verifyFile(C, a.verify)
    console.log(`VERIFY OK ${rel(path.resolve(a.verify))}`)
    console.log(`  "${v.desc.name}" (${v.desc.size} Box${v.desc.size === 1 ? '' : 'es'}), network ${v.desc.network} (${NETWORK_NAME[v.desc.network]}), issuer ${v.desc.issuer.kind}`)
    console.log(`  issuerId ${v.desc.issuerId}`)
    console.log(`  collectionId ${v.desc.collectionId}`)
    console.log(`  masked template hash == Classic pin ${v.desc.maskedTemplateHash}`)
    console.log(`  Box IDs ${v.desc.sampleBoxIds.map(s => `#${s.n} ${s.boxId}`).join(' | ')}${fixtureNote(v.desc)}`)
    return 0
  }
  if (a.selfTest) return selfTest(C) ? 1 : 0
  generate(C, a)
  return 0
}

if (require.main === module) {
  try {
    process.exitCode = main()
  } catch (e) {
    if (e instanceof Refusal) { console.error('collection.js: REFUSED - ' + e.message); usage(); process.exitCode = 2 }
    else if (e.code === 'ENOENT') { console.error('collection.js: ' + e.message); process.exitCode = 2 }
    else { console.error('collection.js: FAIL - ' + e.message); process.exitCode = 1 }
  }
}

module.exports = { TAG, OFFSETS, RELEASE_ARTIFACT_MD5, KNOWN_FIXTURE_HASH, NETWORK_OP, NETWORK_NAME, Refusal,
  issuerIdOfKey, issuerIdOfTestLabel, collectionIdOf, boxIdOf, validateInput, templateOf, buildCollection, verifyDescriptor, verifyFile }
