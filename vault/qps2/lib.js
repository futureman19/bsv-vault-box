'use strict'
// QPS2 HARNESS — BoxSV #42, design/issue42/G2.md slice 2b (one-output launch template). LOCAL ONLY.
// Synthetic UTXOs, the suite's own disposable deterministic scalars and Lamport fixtures (NEVER FUND),
// serialized Script VM. No network, no broadcast, no funded keys.
//
// VM boundary, flags and UTXO handling are the research harness's (qps2-research/harness.js), copied with the
// require paths adjusted; verify() is that function. Added here: the template fixtures, the G1 message and
// MSB-first Lamport signer, the genesis (deposit) builder, the Box spend builder, and an observed verify that
// reports the failing opcode so a negative can be attributed to one on-chain check.
const path = require('path')
const crypto = require('crypto')
const VAULT = path.resolve(__dirname, '..')
const S = require(path.join(VAULT, 'node_modules', 'scryptlib'))
const { bsv } = S
bsv.Script.Interpreter.MAX_SCRIPT_ELEMENT_SIZE = Number.MAX_SAFE_INTEGER
bsv.Script.Interpreter.MAXIMUM_ELEMENT_SIZE = Number.MAX_SAFE_INTEGER
const I = bsv.Script.Interpreter
const RULE_FLAGS = S.DEFAULT_FLAGS & ~(I.SCRIPT_VERIFY_MINIMALDATA | I.SCRIPT_VERIFY_CLEANSTACK | I.SCRIPT_VERIFY_NULLFAIL | I.SCRIPT_VERIFY_LOW_S | I.SCRIPT_VERIFY_NULLDUMMY | (I.SCRIPT_VERIFY_MINIMALIF || 0))
const POLICY_FLAGS = S.DEFAULT_FLAGS

const key = n => new bsv.PrivateKey(new bsv.crypto.BN(n), bsv.Networks.testnet)
const output = (script, satoshis = 1) => new bsv.Transaction.Output({ script, satoshis })
const pay = pub => bsv.Script.buildPublicKeyHashOut(bsv.PublicKey.fromString(pub).toAddress())
const sha256 = hex => bsv.crypto.Hash.sha256(Buffer.from(hex, 'hex')).toString('hex')
const hash256 = hex => bsv.crypto.Hash.sha256sha256(Buffer.from(hex, 'hex')).toString('hex')
const outpoint = (tx, i) => Buffer.from(tx.id, 'hex').reverse().toString('hex') + Buffer.from([i, 0, 0, 0]).toString('hex')
const prevouts = tx => tx.inputs.map(i => Buffer.from(i.prevTxId).reverse().toString('hex') + (() => { const n = Buffer.alloc(4); n.writeUInt32LE(i.outputIndex); return n.toString('hex') })()).join('')
function add(tx, parent, index) { tx.addInput(new bsv.Transaction.Input({ prevTxId: parent.id, outputIndex: index, script: '', output: parent.outputs[index] })); return tx }
function seed(script, tag, satoshis = 1) { const t = new bsv.Transaction(); t.version = 2; t.addInput(new bsv.Transaction.Input({ prevTxId: tag.repeat(32), outputIndex: 0, script: '', output: output(bsv.Script.empty()) })).addOutput(output(script, satoshis)); return t }

const hash160 = pub => bsv.crypto.Hash.sha256ripemd160(bsv.PublicKey.fromString(pub).toBuffer()).toString('hex')
const p2pkh = h160 => bsv.Script.fromHex('76a914' + h160 + '88ac')
// sign a P2PKH input of tx (ALL|FORKID, low-S) and set its scriptSig
function signP2PKH(tx, k, i) {
  const o = tx.inputs[i].output
  const script = bsv.Script.fromHex(o.script.toHex())
  tx.inputs[i].setScript(bsv.Script.fromASM(S.signTx(tx, k, script, o.satoshis, i) + ' ' + k.publicKey.toString()))
  return tx
}

// Same UTXO boundary as the research harness: roundtrip serialize, duplicate-input check, parent map supplies
// the spent outputs (never an attacker-selected locking script), one fresh Interpreter per input, overspend
// check. `observe(vm, i)`, when given, runs before vm.verify() and may instrument that interpreter.
function verifyObserved(tx, parents, flags = RULE_FLAGS, observe = null) {
  tx = new bsv.Transaction(tx.uncheckedSerialize())
  const inputs = []
  const seen = new Set(); let incoming = 0
  for (let i = 0; i < tx.inputs.length; i++) {
    const input = tx.inputs[i], id = input.prevTxId.toString('hex'), ref = id + ':' + input.outputIndex
    if (seen.has(ref)) return { success: false, error: 'duplicate input', inputs }
    seen.add(ref)
    const p = parents.find(p => p.id === id), o = p && p.outputs[input.outputIndex]
    if (!o) return { success: false, error: 'unknown outpoint', inputs }
    incoming += o.satoshis
    const vm = new bsv.Script.Interpreter()
    const rec = { input: i, lockBytes: o.script.toBuffer().length, unlockBytes: input.script.toBuffer().length, unlockChunks: input.script.chunks.length }
    if (observe) observe(vm, i, rec, o)
    const ok = vm.verify(input.script, o.script, tx, i, flags, new bsv.crypto.BN(o.satoshis))
    rec.ok = ok; rec.error = ok ? null : vm.errstr
    inputs.push(rec)
    if (!ok) return { success: false, error: vm.errstr, input: i, inputs }
  }
  if (tx.outputs.reduce((n, o) => n + o.satoshis, 0) > incoming) return { success: false, error: 'overspend', inputs }
  return { success: true, inputs }
}
function verify(tx, parents, flags = RULE_FLAGS) { return verifyObserved(tx, parents, flags, null) }

// verify + the opcode the script died on. evaluate() calls _callbackStep for the failing step too, so the
// last step seen in the lock script is the failing opcode (pc = chunk index of the lock script).
function verifyTraced(tx, parents, flags = RULE_FLAGS) {
  const r = verifyObserved(tx, parents, flags, (vm, i, rec, o) => {
    const last = { unlock: null, lock: null }
    rec.steps = 0
    vm._callbackStep = s => {
      rec.steps++
      const phase = vm.script === o.script ? 'lock' : 'unlock'
      last[phase] = { pc: s.pc, opcode: opName(s.opcode), exec: s.fExec }
    }
    rec.lastStep = () => last.lock || last.unlock
  })
  if (!r.success && r.inputs) {
    const f = r.inputs[r.input]
    r.at = { input: r.input, ...(f.lastStep ? f.lastStep() : {}), steps: f.steps }
  }
  return r
}
function opName(op) { try { return op.toString() } catch (e) { return 'OP_' + op.toNumber() } }

// ---- QPS2 template fixtures -----------------------------------------------------------------------
const NETWORK = 0n // 00 = fixture (G1: network byte 00=fixture only, 01=testnet, 02=mainnet)
const TAG = Buffer.from('BoxSV/QPS2', 'ascii') // ASCII("BoxSV/QPS2"), hashed as the 10 raw bytes
const RESEARCH_TAG = Buffer.from('QPS-01-BOXSV-V1-TESTNET', 'ascii') // wrong-domain negative only
const ZERO32 = '00'.repeat(32)
const ISSUER_ID = sha256(Buffer.from('boxsv42-g2-slice2b-issuer', 'utf8').toString('hex'))
const COLLECTION_ID = sha256(Buffer.from('boxsv42-g2-slice2b-collection', 'utf8').toString('hex'))
const BOX_ID = sha256(Buffer.from('boxsv42-g2-slice2b-box-0001', 'utf8').toString('hex'))
const PHASE = { PACKED: 0n, SEALED: 1n, OPENED: 2n }
const ACTION = { SEAL: 1n, TRANSFER: 2n, OPEN: 3n }
const TX_VERSION = 2

function loadContract(artifactRel = 'artifacts/qps2box.json') {
  return S.buildContractClass(require(path.join(__dirname, artifactRel)))
}

// Lamport-256 key (G1): 256 ordered pairs of 32-byte secrets; public = SHA256(secret) per element,
// serialized (i,0),(i,1); key ID = SHA256(all 512 public elements).
function lamportKey(seedHex) {
  const secrets = [], pk = []
  for (let i = 0; i < 256; i++) {
    const s0 = sha256(Buffer.from(seedHex + i.toString(16).padStart(4, '0') + '00', 'utf8').toString('hex'))
    const s1 = sha256(Buffer.from(seedHex + i.toString(16).padStart(4, '0') + '01', 'utf8').toString('hex'))
    secrets.push([s0, s1]); pk.push(sha256(s0), sha256(s1))
  }
  return { secrets, pk, keyId: sha256(pk.join('')) }
}

// G1 message. M = SHA256("BoxSV/QPS2" || 00 || network || boxId32 || genLE8 || action || role || target32
//                    || SHA256(SHA256(preimage))). `o` overrides single fields for the negatives.
function digestM(m, o = {}) {
  const buf = Buffer.concat([
    o.tag != null ? o.tag : TAG,
    Buffer.from([0x00]),
    Buffer.from([Number(o.network != null ? o.network : m.network)]),
    Buffer.from(m.boxId, 'hex'),
    leUInt64(o.gen != null ? o.gen : m.gen),
    Buffer.from([Number(o.action != null ? o.action : m.action)]),
    Buffer.from([Number(o.role != null ? o.role : m.role)]),
    Buffer.from(o.target != null ? o.target : m.target, 'hex'),
    Buffer.from(sha256(sha256(m.preimage)), 'hex'),
  ])
  return { hex: sha256(buf.toString('hex')), preimage: m.preimage }
}
function leUInt64(n) { const b = Buffer.alloc(8); b.writeBigUInt64LE(BigInt(n)); return b }

// Lamport signature: one 32-byte secret per digest bit.
//   'msb'    (release, "digest bit, MSB first" read over the 32 bytes as written):
//            bit i = bit (7 - i%8) of M[i//8]
//   'lsb'    (the research encoding, a negative): bit i = bit (i%8) of M[i//8]
//   'le-msb' (alternative reading, compile.js --alt bit-order-le: the digest as a little-endian integer):
//            bit i = bit (7 - i%8) of M[31 - i//8]
function lamportSign(digestHex, secrets, order = 'msb') {
  const M = Buffer.from(digestHex, 'hex'), sig = []
  for (let i = 0; i < 256; i++) {
    const byte = order === 'le-msb' ? M[31 - (i >> 3)] : M[i >> 3]
    const bit = order === 'lsb' ? (byte >> (i & 7)) & 1 : (byte >> (7 - (i & 7))) & 1
    sig.push(secrets[i][bit])
  }
  return sig
}

// ---- genesis (deposit): a plain transaction, no covenant input -----------------------------------
// G2.md section 4: creates the output with gen=0, sealNo=0, contentRef=0, phase PACKED, owner = key ID.
// Two shapes carry that state, and the contract spends either:
//   'deploy' (default)        new C(...).lockingScript, what scryptlib produces for a constructor call. The
//                             initial state is executed from literal pushes inside the code (after the boxId
//                             push); the data suffix after OP_RETURN holds only placeholders (isGenesis = 1).
//   'continuation'            the same code with the initial state written into the suffix (isGenesis = 0),
//                             i.e. getNewStateScript from genesis: the shape of every later Box output.
function boxScript(C, ownerKeyId, form) {
  const genesis = new C(NETWORK, ISSUER_ID, COLLECTION_ID, BOX_ID, ownerKeyId, PHASE.PACKED, 0n, 0n, ZERO32)
  if (form !== 'continuation') return genesis.lockingScript
  return C.fromHex(genesis.lockingScript.toHex()).getNewStateScript({ owner: ownerKeyId, phase: PHASE.PACKED, sealNo: 0n, gen: 0n, contentRef: ZERO32 })
}
// The deploy-form script carries its initial state as constructor pushes inside the codePart; its suffix is the
// initial-state marker with placeholder values, so neither fromHex nor the JS instance exposes that state.
// Read it back from the bytes: the pushes that follow issuerId, collectionId and boxId are owner, phase,
// sealNo, gen and contentRef (the constructor order).
function readGenesisState(script) {
  const chunks = script.chunks
  const isPush32 = (c, hex) => c.opcodenum === 0x20 && c.buf && c.buf.toString('hex') === hex
  const num = c => (c.opcodenum === 0 ? 0n : c.opcodenum >= 0x51 && c.opcodenum <= 0x60 ? BigInt(c.opcodenum - 0x50) : BigInt(new bsv.crypto.BN(c.buf).toString()))
  const i = chunks.findIndex((c, k) => isPush32(c, ISSUER_ID) && isPush32(chunks[k + 1], COLLECTION_ID) && isPush32(chunks[k + 2], BOX_ID))
  if (i < 0) throw new Error('readGenesisState: constructor constants not found in the script')
  const g = chunks.slice(i + 3, i + 9)
  if (g[0].opcodenum !== 0x20 || g[4].opcodenum !== 0x20) throw new Error('readGenesisState: unexpected constructor layout')
  return { owner: g[0].buf.toString('hex'), phase: num(g[1]), sealNo: num(g[2]), gen: num(g[3]), contentRef: g[4].buf.toString('hex') }
}
function makePayer(satoshis, tag = '44') {
  const k = key(2) // disposable test scalar — NEVER FUND
  const script = pay(k.publicKey.toString())
  const tx = seed(script, tag, satoshis)
  return { tx, key: k, script, satoshis, hash160: hash160(k.publicKey.toString()) }
}
function deposit(C, ownerKeyId, satoshis, opts = {}) {
  const fee = opts.fee == null ? 500 : opts.fee
  const payer = opts.payer || makePayer(satoshis + fee, opts.tag || '44')
  const script = boxScript(C, ownerKeyId, opts.form)
  const tx = new bsv.Transaction(); tx.version = TX_VERSION
  add(tx, payer.tx, 0)
  tx.addOutput(output(script, satoshis))
  if (payer.satoshis - satoshis - fee > 0) tx.addOutput(output(p2pkh(payer.hash160), payer.satoshis - satoshis - fee))
  signP2PKH(tx, payer.key, 0)
  const state = opts.form === 'continuation' ? readState(C.fromHex(script.toHex())) : readGenesisState(script)
  return { tx, parents: [payer.tx], payer, state }
}

// state as the contract reads it: from the spent script's suffix, never from bookkeeping
function readState(spent) {
  return {
    owner: spent.owner, phase: BigInt(spent.phase), sealNo: BigInt(spent.sealNo),
    gen: BigInt(spent.gen), contentRef: spent.contentRef,
  }
}
// successor state per G2.md section 4. Output-side construction only: the on-chain rules live in the
// contract, so this never enforces them (a negative may build any successor it likes).
function successorState(st, action, target, manifest, t = {}) {
  const n = { owner: target, phase: st.phase, sealNo: st.sealNo, gen: st.gen + 1n, contentRef: st.contentRef }
  if (action === ACTION.SEAL) {
    n.phase = PHASE.SEALED; n.sealNo = 1n
    n.contentRef = t.sealKeepsContentRef ? st.contentRef : manifest // the negative that keeps the old contentRef
  } else if (action === ACTION.OPEN) { n.phase = PHASE.OPENED }
  return Object.assign(n, t.stateOverride || {})
}
function successorScript(spent, st, action, target, manifest, how = 'getNewStateScript', t = {}) {
  const n = successorState(st, action, target, manifest, t)
  if (how === 'fresh-constructor') {
    // the known trap: a fresh constructor writes the deploy-form suffix, not the continuation suffix
    return new spent.constructor(NETWORK, ISSUER_ID, COLLECTION_ID, BOX_ID, n.owner, n.phase, n.sealNo, n.gen, n.contentRef).lockingScript
  }
  return spent.getNewStateScript(n)
}

// ---- Box spend ----------------------------------------------------------------------------------------
// cfg: { parent, index?, action, keys (current owner's Lamport key), target (next key id), manifest?,
//        payer, fee, changeHash160?, version?, tamper? }
// Every tamper is an ISOLATED single-field mutation of an otherwise valid spend.
function spend(C, cfg) {
  const t = cfg.tamper || {}
  const index = cfg.index == null ? 0 : cfg.index
  const parent = cfg.parent
  const o = parent.outputs[index]
  const spent = C.fromHex(o.script.toHex())
  // the state as the contract reads it: from the spent script. The deploy form keeps its initial state in the
  // codePart's constructor pushes (the suffix holds placeholders), the continuation form in the suffix.
  const st = spent.isGenesis ? readGenesisState(o.script) : readState(spent)
  const value = o.satoshis
  const action = cfg.action
  const manifest = t.manifest != null ? t.manifest : (cfg.manifest || ZERO32)
  const target = t.target != null ? t.target : cfg.target.keyId
  const payer = cfg.payer || makePayer(20000, '45')
  const fee = cfg.fee == null ? 500 : cfg.fee
  const change = payer.satoshis - fee
  const changeHash160 = cfg.changeHash160 || payer.hash160

  const tx = new bsv.Transaction(); tx.version = cfg.version != null ? cfg.version : TX_VERSION
  add(tx, parent, index)
  if (!t.noFeeInput) add(tx, payer.tx, 0)
  const boxValue = t.boxValue != null ? t.boxValue : value
  tx.addOutput(output(successorScript(spent, st, action, target, manifest, t.successor, t), boxValue))
  if (change > 0 && !t.noFeeInput) tx.addOutput(output(p2pkh(changeHash160), change))

  // the preimage the contract is given: the true one, or one with a single field rewritten
  let pre = S.getLowSPreimage(tx, o.script, value, 0)
  let signPre = pre
  if (t.preimage) { signPre = tamperPreimage(pre, t.preimage); pre = signPre }
  if (t.signPreimage) signPre = tamperPreimage(pre, t.signPreimage) // signature over a stale/other tx state

  // the message the signer hashes: state fields read from the spent script, with the negative's override
  const keys = t.keys || cfg.keys
  const m = digestM(
    { network: NETWORK, boxId: BOX_ID, gen: st.gen, action, role: 0, target, preimage: signPre },
    { network: t.network, gen: t.gen, action: t.action, role: t.role, target: t.signTarget, tag: t.tag },
  )
  let sig = lamportSign(m.hex, keys.secrets, t.bitOrder || 'msb')
  if (t.sigElement != null) sig = sig.map((s, i) => (i === t.sigElement ? sha256(s + 'ff') : s))

  const call = spent.move(action, sig, t.pk || keys.pk, target, manifest, t.noFeeInput ? 0n : change, changeHash160, pre)
  tx.inputs[0].setScript(call.toScript())
  if (t.afterSign) t.afterSign(tx)
  if (!t.noFeeInput) signP2PKH(tx, payer.key, 1)
  return { tx, parents: [parent, payer.tx], pre, signPre, digest: m.hex, state: st, target, value, boxValue, change, manifest }
}

// ---- the shared chain: vectors.js proves it, measure.js measures the same bytes ---------------------
// Deterministic fixtures, so every run produces byte-identical transactions (measure.js asserts that).
const FIX = {
  V: 1000, // Box value, sats
  MANIFEST: sha256(Buffer.from('boxsv42-g2-slice2b-manifest-1', 'utf8').toString('hex')),
  K: { // Lamport keys, disposable: NEVER FUND
    A0: lamportKey('aa'.repeat(32)), // genesis owner
    A1: lamportKey('bb'.repeat(32)), // A0's key after seal
    B0: lamportKey('cc'.repeat(32)), // first buyer
    B1: lamportKey('dd'.repeat(32)), // B0's key after open
    C: lamportKey('ee'.repeat(32)), // second buyer
    R: lamportKey('11'.repeat(32)), // non-owner
  },
}
// deposit -> seal -> transfer -> open -> transfer (G2.md section 4, the four moves of slice 2b).
// opts.bitOrder signs the whole chain in another bit order (vectors.js --alt).
function buildChain(C, opts = {}) {
  let tagN = 0x40
  const payer = () => makePayer(20000, (tagN++).toString(16))
  const dep = deposit(C, FIX.K.A0.keyId, FIX.V, { tag: (tagN++).toString(16) })
  const step = (parent, action, keys, target) => spend(C, { parent: parent.tx, action, keys, target, manifest: FIX.MANIFEST, payer: payer(), tamper: opts.bitOrder ? { bitOrder: opts.bitOrder } : {} })
  const P1 = step(dep, ACTION.SEAL, FIX.K.A0, FIX.K.A1)
  const P2 = step(P1, ACTION.TRANSFER, FIX.K.A1, FIX.K.B0)
  const P3 = step(P2, ACTION.OPEN, FIX.K.B0, FIX.K.B1)
  const P4 = step(P3, ACTION.TRANSFER, FIX.K.B1, FIX.K.C)
  return { dep, P1, P2, P3, P4 }
}

// rewrite one field of a FORKID preimage hex string (layout per G1 / qps2-research parsePre)
function tamperPreimage(preHex, rule) {
  const h = String(preHex)
  const le = n => { const b = Buffer.alloc(4); b.writeUInt32LE(n >>> 0); return b.toString('hex') }
  if (rule.field === 'value') { // 8-byte LE value: locate it after the variable-length scriptCode
    const at = preimageValueOffset(h)
    return h.slice(0, at) + le(0x7fffffff) + le(0) + h.slice(at + 16)
  }
  if (rule.field === 'sighashType') { const L = h.length; return h.slice(0, L - 8) + '01' + h.slice(L - 6) }
  // the whole 4-byte hash-type field, e.g. 41000100 (low byte still 0x41, upper bytes non-zero)
  if (rule.field === 'hashType') { const L = h.length; return h.slice(0, L - 8) + rule.with + h.slice(L) }
  if (rule.field === 'hashOutputs') return h.slice(0, preimageHashOutputsOffset(h)) + rule.with + h.slice(preimageHashOutputsOffset(h) + 64)
  if (rule.field === 'sequence') { const at = preimageValueOffset(h) + 16; return h.slice(0, at) + le(rule.with >>> 0) + h.slice(at + 8) }
  if (rule.field === 'nVersion') return h.slice(0, 0) + le(rule.with >>> 0) + h.slice(8)
  throw new Error('unknown preimage tamper ' + rule.field)
}
function preimageScriptCodeLen(h) { // CompactSize prefix length in hex chars, and the scriptCode length in bytes
  const b0 = parseInt(h.substr(208, 2), 16)
  if (b0 < 0xfd) return { prefix: 2, len: b0 }
  if (b0 === 0xfd) return { prefix: 6, len: parseInt(h.substr(210, 4).match(/../g).reverse().join(''), 16) }
  if (b0 === 0xfe) return { prefix: 10, len: parseInt(h.substr(210, 8).match(/../g).reverse().join(''), 16) }
  throw new Error('scriptCode too long')
}
function preimageValueOffset(h) { const s = preimageScriptCodeLen(h); return 208 + s.prefix + s.len * 2 }
function preimageHashOutputsOffset(h) { return preimageValueOffset(h) + 16 + 8 }

// ---- failure attribution -------------------------------------------------------------------------------
// Names the on-chain check a failing opcode belongs to, from the structure of the compiled lock (the optimizer
// emits source checks out of order, so source order cannot be used). The order-sensitive names are proven by
// the sabotage differential in vectors.js: each named check is compiled out once and its vector must then pass.
const HEADER_CHECKS = [
  'sighash type 0x41', 'tx version 02000000', 'state shape: owner/contentRef 32 bytes', 'state shape: phase <= 2',
  'action in 1..3', 'target32 length', 'target32 != 0', 'target32 != owner', 'manifest length',
  'change amount >= 0', 'change hash160 length',
]
const STATE_CHECKS = [
  'seal: requires a fresh Box (sealNo == 0)', 'seal: requires a fresh Box (phase == PACKED)', 'seal: contentRef == 0', 'seal: manifest != 0',
  'transfer: phase is SEALED or OPENED', 'open: phase == SEALED', 'generation overflow', 'Box value >= 1',
]
function makeLocator(spk, strict = true) {
  const chunks = spk.chunks
  const idx = op => chunks.map((c, i) => c.opcodenum === op ? i : -1).filter(i => i >= 0)
  const isCheck = n => n === 0x69 || n === 0x9d || n === 0x88
  const eqv = idx(0x88), cats = idx(0x7e)
  const gadgetEnd = idx(0x69).find(i => i > idx(0xac)[0])
  // the Lamport section opens with the first large gap between EQUALVERIFYs; the check right after it is the
  // key-ID comparison when an OP_CAT (the last pkConcat concatenation) sits just before it
  const gapAt = eqv.findIndex((p, k) => k > 0 && p - eqv[k - 1] > 500)
  const hasKeyId = gapAt > 0 && cats.some(c => c < eqv[gapAt] && eqv[gapAt] - c <= 12)
  const keyId = hasKeyId ? eqv[gapAt] : -1
  const loop = eqv.slice(gapAt + (hasKeyId ? 1 : 0), gapAt + (hasKeyId ? 1 : 0) + 256)
  const loopLast = loop.length ? loop[loop.length - 1] : -1
  const lamportStart = hasKeyId ? keyId : (loop.length ? loop[0] : chunks.length)
  // the header checks all precede the G1 message assembly, which opens with the domain tag push
  const tagAt = chunks.findIndex(c => c.buf && c.buf.length === 10 && c.buf.toString('ascii') === 'BoxSV/QPS2')
  const msgStart = tagAt > 0 ? tagAt : cats.find(i => i > gadgetEnd && i < lamportStart)
  const header = chunks.map((c, i) => isCheck(c.opcodenum) && i > gadgetEnd && i < msgStart ? i : -1).filter(i => i >= 0)
  const state = chunks.map((c, i) => isCheck(c.opcodenum) && i > loopLast ? i : -1).filter(i => i >= 0)
  if (strict && !(eqv.length === 260 && keyId === eqv[2] && loop.length === 256 && header.length === HEADER_CHECKS.length)) {
    throw new Error(`makeLocator: unexpected lock structure (${eqv.length} EQUALVERIFY, ${header.length} header checks)`)
  }
  return {
    gadgetEnd, keyId, loopFirst: loop.length ? loop[0] : -1, loopLast, header, state,
    label(pc, error) {
      if (error === 'SCRIPT_ERR_EVAL_FALSE_IN_STACK') return 'outputs rebuild (hashOutputs)'
      if (pc <= gadgetEnd) return 'OP_PUSH_TX gadget (preimage binding)'
      if (pc < lamportStart) {
        const k = header.indexOf(pc)
        return k >= 0 ? HEADER_CHECKS[k] : `header (${pc})`
      }
      if (pc === keyId) return 'Lamport key id'
      const li = loop.indexOf(pc)
      if (li >= 0) return `Lamport bit ${li}`
      if (pc > loopLast) {
        const k = state.indexOf(pc)
        return k >= 0 ? STATE_CHECKS[k] || `stdlib range check (${pc})` : `tail (${pc})`
      }
      const k = loop.findIndex(p => p > pc)
      return k >= 0 && loop[k] - pc <= 30 ? `pqSig element length at bit ${k}` : `pqPk element length (${pc})`
    },
  }
}

module.exports = {

  S, bsv, RULE_FLAGS, POLICY_FLAGS, TX_VERSION,
  key, pay, output, sha256, hash256, outpoint, prevouts, add, seed, p2pkh, hash160, signP2PKH,
  verify, verifyObserved, verifyTraced, opName, makeLocator,
  NETWORK, TAG, RESEARCH_TAG, ZERO32, ISSUER_ID, COLLECTION_ID, BOX_ID, PHASE, ACTION,
  loadContract, lamportKey, digestM, lamportSign, leUInt64,
  boxScript, readGenesisState, makePayer, deposit, readState, successorState, successorScript, spend, tamperPreimage,
  FIX, buildChain,
}
