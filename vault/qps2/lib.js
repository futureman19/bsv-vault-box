'use strict'
// QPS2 HARNESS — BoxSV #42, design/issue42/G2.md slices 2b + 2c (one-output launch template). LOCAL ONLY.
// Synthetic UTXOs, the suite's own disposable deterministic scalars and Lamport fixtures (NEVER FUND),
// serialized Script VM. No network, no broadcast, no funded keys.
//
// VM boundary, flags and UTXO handling are the research harness's (qps2-research/harness.js), copied with the
// require paths adjusted; verify() is that function. Added in 2b: the template fixtures, the G1 message and
// MSB-first Lamport signer, the genesis (deposit) builder, the Box spend builder, and an observed verify that
// reports the failing opcode so a negative can be attributed to one on-chain check. Added in 2c: price and
// sellerHash in the state, the value / sale / reseal transitions, the claim (no owner signature) and import
// genesis builders, the canonical-zero constructor for deposits, and the script comparison that locates
// the one check a sabotage variant lacks.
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
// check. `observe(vm, i, rec, o)`, when given, runs before vm.verify() and may instrument that interpreter.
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

// verify + the opcode the script died on, and the executed-opcode trace of the lock. evaluate() calls
// _callbackStep for the failing step too, so the last step seen in the lock script is the failing opcode
// (pc = chunk index of the lock script). rec.exec = pcs of the lock ops that EXECUTED (fExec), in order.
function verifyTraced(tx, parents, flags = RULE_FLAGS) {
  const r = verifyObserved(tx, parents, flags, (vm, i, rec, o) => {
    const last = { unlock: null, lock: null }
    rec.steps = 0
    rec.exec = []
    vm._callbackStep = s => {
      rec.steps++
      const phase = vm.script === o.script ? 'lock' : 'unlock'
      if (phase === 'lock' && s.fExec) rec.exec.push(s.pc)
      last[phase] = { pc: s.pc, opcode: opName(s.opcode), exec: s.fExec }
    }
    rec.lastStep = () => last.lock || last.unlock
  })
  const f = r.success ? null : (r.inputs || [])[r.input] // undefined for a tx-level failure (overspend, ...)
  if (f) r.at = { input: r.input, ...(f.lastStep ? f.lastStep() : {}), steps: f.steps }
  return r
}
function opName(op) { try { return op.toString() } catch (e) { return 'OP_' + op.toNumber() } }

// ---- QPS2 template fixtures -----------------------------------------------------------------------
const NETWORK = 0n // 00 = fixture (G1: network byte 00=fixture only, 01=testnet, 02=mainnet)
const TAG = Buffer.from('BoxSV/QPS2', 'ascii') // ASCII("BoxSV/QPS2"), hashed as the 10 raw bytes
const RESEARCH_TAG = Buffer.from('QPS-01-BOXSV-V1-TESTNET', 'ascii') // wrong-domain negative only
const ZERO32 = '00'.repeat(32)
const ZERO20 = '00'.repeat(20)
const ISSUER_ID = sha256(Buffer.from('boxsv42-g2-slice2b-issuer', 'utf8').toString('hex'))
const COLLECTION_ID = sha256(Buffer.from('boxsv42-g2-slice2b-collection', 'utf8').toString('hex'))
const BOX_ID = sha256(Buffer.from('boxsv42-g2-slice2b-box-0001', 'utf8').toString('hex'))
const PHASE = { PACKED: 0n, SEALED: 1n, OPENED: 2n }
const ACTION = { SEAL: 1n, TRANSFER: 2n, OPEN: 3n, WITHDRAW: 4n, RESEAL: 5n, ADD_VALUE: 6n, LIST: 7n, DELIST: 8n, CLAIM: 9n }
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
    Buffer.from(o.boxId != null ? o.boxId : m.boxId, 'hex'),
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

// ---- genesis: deposit (00) and import (0A), plain transactions with no covenant input --------------------
// G2.md section 4: deposit creates the output with gen=0, sealNo=0, contentRef=0, price=0, phase PACKED,
// owner = key ID. import carries boxId/contentRef/sealNo/phase of a Classic box, gen 0, owner = target32.
// Two shapes carry a state, and the contract spends either:
//   'continuation' (RELEASE)        built from the CANONICAL-ZERO constructor (every genesis-state literal is
//                                    zero) with the real state written into the suffix (isGenesis = 0). The code
//                                    region is therefore identical for every Box of a collection except the boxId
//                                    slot: template.js measures it. This is the shape of every Box output.
//                                    scryptlib zeroes the state literals itself for any instance restored from
//                                    a genesis script (fromHex), which is how slice 2b's continuation deposit
//                                    (its vector P6) already got a canonical-zero code region, unestablished.
//   'continuation-owner-literal'    NOT a scryptlib product: the deploy form's code (first owner's key ID
//                                    included) with a state tail appended, built by script surgery. It is what a
//                                    builder that compiles the owner into the code would produce. Kept to show
//                                    that the contract spends it too (P6L, the dead literal is never read), i.e.
//                                    that the canonical-zero rule is a BUILDER rule, not something Script checks.
//   'deploy'                        new C(...).lockingScript with the initial state in the constructor, what
//                                    scryptlib produces for a constructor call: the state is executed from
//                                    literal pushes inside the code and the suffix holds placeholders (isGenesis
//                                    = 1). Per-box literals in the code region; recorded as P0, never funded.
function genesisState(ownerKeyId) {
  return { owner: ownerKeyId, phase: PHASE.PACKED, sealNo: 0n, gen: 0n, contentRef: ZERO32, price: 0n, sellerHash: ZERO20 }
}
const ZERO_STATE = genesisState(ZERO32)
function ctorScript(C, boxId, st) {
  return new C(NETWORK, ISSUER_ID, COLLECTION_ID, boxId, st.owner, st.phase, st.sealNo, st.gen, st.contentRef, st.price, st.sellerHash).lockingScript
}
function boxScript(C, ownerKeyId, form = 'continuation', boxId = BOX_ID) {
  if (form === 'deploy') return ctorScript(C, boxId, genesisState(ownerKeyId))
  const canonical = C.fromHex(ctorScript(C, boxId, ZERO_STATE).toHex()).getNewStateScript(genesisState(ownerKeyId))
  if (form !== 'continuation-owner-literal') return canonical
  // script surgery: the deploy form's code region, then the canonical form's state tail (same state, so the
  // tail is identical; only the code's owner literal differs)
  const codeBytes = C.fromHex(canonical.toHex()).codePart.toBuffer().length
  return bsv.Script.fromBuffer(Buffer.concat([ctorScript(C, boxId, genesisState(ownerKeyId)).toBuffer().slice(0, codeBytes), canonical.toBuffer().slice(codeBytes)]))
}
// The deploy-form script carries its initial state as constructor pushes inside the codePart; its suffix is the
// initial-state marker with placeholder values, so neither fromHex nor the JS instance exposes that state.
// Read it back from the bytes: the pushes that follow issuerId, collectionId and boxId are owner, phase,
// sealNo, gen, contentRef, price and sellerHash (the constructor order).
function readGenesisState(script) {
  const chunks = script.chunks
  const isPush = (c, hex) => c.opcodenum > 0 && c.opcodenum <= 0x4e && c.buf && c.buf.toString('hex') === hex
  const num = c => (c.opcodenum === 0 ? 0n : c.opcodenum >= 0x51 && c.opcodenum <= 0x60 ? BigInt(c.opcodenum - 0x50) : BigInt(new bsv.crypto.BN(c.buf).toString()))
  const i = chunks.findIndex((c, k) => isPush(c, ISSUER_ID) && isPush(chunks[k + 1], COLLECTION_ID) && isPush(chunks[k + 2], BOX_ID))
  if (i < 0) throw new Error('readGenesisState: constructor constants not found in the script')
  const g = chunks.slice(i + 3, i + 10)
  if (!g[0].buf || g[0].buf.length !== 32 || !g[4].buf || g[4].buf.length !== 32 || !g[6].buf || g[6].buf.length !== 20) throw new Error('readGenesisState: unexpected constructor layout')
  return { owner: g[0].buf.toString('hex'), phase: num(g[1]), sealNo: num(g[2]), gen: num(g[3]), contentRef: g[4].buf.toString('hex'), price: num(g[5]), sellerHash: g[6].buf.toString('hex') }
}
function makePayer(satoshis, tag = '44') {
  const k = key(2) // disposable test scalar — NEVER FUND
  const script = pay(k.publicKey.toString())
  const tx = seed(script, tag, satoshis)
  return { tx, key: k, script, satoshis, hash160: hash160(k.publicKey.toString()) }
}
// a genesis transaction: one P2PKH input, the Box output (value `satoshis`, state `opts.state` or the deposit
// state), optional P2PKH change
function genesisTx(C, ownerKeyId, satoshis, opts = {}) {
  const fee = opts.fee == null ? 500 : opts.fee
  const payer = opts.payer || makePayer(satoshis + fee, opts.tag || '44')
  const form = opts.form || 'continuation'
  const boxId = opts.boxId || BOX_ID
  const script = form === 'deploy' || form === 'continuation-owner-literal' ? boxScript(C, ownerKeyId, form, boxId) : C.fromHex(ctorScript(C, boxId, ZERO_STATE).toHex()).getNewStateScript(opts.state || genesisState(ownerKeyId))
  const tx = new bsv.Transaction(); tx.version = TX_VERSION
  add(tx, payer.tx, 0)
  tx.addOutput(output(script, satoshis))
  if (payer.satoshis - satoshis - fee > 0) tx.addOutput(output(p2pkh(payer.hash160), payer.satoshis - satoshis - fee))
  signP2PKH(tx, payer.key, 0)
  const state = form === 'deploy' ? readGenesisState(script) : readState(C.fromHex(script.toHex()))
  return { tx, parents: [payer.tx], payer, state }
}
function deposit(C, ownerKeyId, satoshis, opts = {}) { return genesisTx(C, ownerKeyId, satoshis, opts) }
// import (0A): genesis from a Classic box. The output carries the Classic box's boxId, contentRef, sealNo and
// phase with gen 0 and owner = target32. Builder path only on the QPS2 side: nothing on chain can see the
// Classic box, the binding is made by the Classic `upgrade` transition (slice 5). `classic` = { boxId,
// contentRef, sealNo, phase, parentOutpoint? }; a Classic Box is sealed, so phase is SEALED (or OPENED once a
// Classic open exists), sealNo >= 1 and contentRef non-zero.
function importGenesis(C, classic, ownerKeyId, satoshis, opts = {}) {
  if (classic.boxId !== (opts.boxId || BOX_ID)) throw new Error('import: the Classic boxId does not match the template boxId')
  if (classic.phase !== PHASE.SEALED && classic.phase !== PHASE.OPENED) throw new Error('import: a Classic box is SEALED (or OPENED), not ' + classic.phase)
  if (classic.sealNo < 1n || classic.contentRef === ZERO32) throw new Error('import: a Classic box has sealNo >= 1 and a non-zero contentRef')
  const state = { owner: ownerKeyId, phase: classic.phase, sealNo: classic.sealNo, gen: 0n, contentRef: classic.contentRef, price: 0n, sellerHash: ZERO20 }
  const g = genesisTx(C, ownerKeyId, satoshis, Object.assign({}, opts, { state }))
  g.classic = classic
  return g
}

// state as the contract reads it: from the spent script's suffix, never from bookkeeping
function readState(spent) {
  return {
    owner: spent.owner, phase: BigInt(spent.phase), sealNo: BigInt(spent.sealNo),
    gen: BigInt(spent.gen), contentRef: spent.contentRef, price: BigInt(spent.price), sellerHash: spent.sellerHash,
  }
}
// successor state per G2.md section 4. Output-side construction only: the on-chain rules live in the
// contract, so this never enforces rules (a negative may build any successor it likes).
// t.listPrice / t.payHash160 feed list; the `*Keeps*` flags build the negative that leaves a field unchanged.
function successorState(st, action, target, manifest, t = {}) {
  // Listing ends on every non-list move (mirrors the contract's non-list rule): the default successor carries
  // price 0 / sellerHash zero20. Only LIST sets a price; DELIST and CLAIM also clear it.
  const n = { owner: target, phase: st.phase, sealNo: st.sealNo, gen: st.gen + 1n, contentRef: st.contentRef, price: 0n, sellerHash: ZERO20 }
  if (action === ACTION.SEAL) {
    n.phase = PHASE.SEALED; n.sealNo = 1n
    n.contentRef = t.sealKeepsContentRef ? st.contentRef : manifest // the negative that keeps the old contentRef
  } else if (action === ACTION.OPEN) { n.phase = PHASE.OPENED }
  else if (action === ACTION.RESEAL) {
    n.phase = PHASE.SEALED; n.sealNo = t.resealKeepsSealNo ? st.sealNo : st.sealNo + 1n; n.contentRef = manifest
  } else if (action === ACTION.LIST) { n.price = t.listPrice != null ? t.listPrice : 0n; n.sellerHash = t.payHash160 || ZERO20 }
  else if (action === ACTION.CLAIM) {
    const keeps = !!t.claimKeepsListing // the negative that does not reset the listing
    n.price = keeps ? st.price : 0n; n.sellerHash = keeps ? st.sellerHash : ZERO20
  }
  // keepsListing: a successor that wrongly carries the spent listing forward (the pre-fix hole); used by the
  // list->transfer/open/withdraw/addValue/reseal negatives. LIST sets its own price above, so it is excluded.
  if (t.keepsListing && action !== ACTION.LIST) { n.price = st.price; n.sellerHash = st.sellerHash }
  return Object.assign(n, t.stateOverride || {})
}
function successorScript(spent, st, action, target, manifest, how = 'getNewStateScript', t = {}) {
  const n = successorState(st, action, target, manifest, t)
  const boxId = (t.boxId != null ? t.boxId : BOX_ID)
  if (how === 'fresh-constructor') {
    // the known trap: a fresh constructor writes the deploy-form suffix, not the continuation suffix
    return ctorScript(spent.constructor, boxId, n)
  }
  return spent.getNewStateScript(n)
}

// ---- Box spend: every owner action through `move` --------------------------------------------------------------
// cfg: { parent, index?, action, keys (current owner's Lamport key), target (next key id), manifest?,
//        newValue? (default: the value the action prescribes), amount? (withdraw R / addValue delta / list price),
//        payHash160? (withdraw exit / list sellerHash), payer, fee, changeHash160?, version?, tamper? }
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
  const value = BigInt(o.satoshis) // all Box value arithmetic in BigInt (sats are numbers in bsv)
  const action = cfg.action
  const manifest = t.manifest != null ? t.manifest : (cfg.manifest || ZERO32)
  const target = t.target != null ? t.target : cfg.target.keyId
  const amount = t.amount != null ? t.amount : (cfg.amount || 0n)
  const payHash160 = t.payHash160 != null ? t.payHash160 : (cfg.payHash160 || ZERO20)
  const payer = cfg.payer || makePayer(20000, '45')
  const fee = cfg.fee == null ? 500 : cfg.fee
  const changeHash160 = cfg.changeHash160 || payer.hash160
  const boxId = t.boxId || cfg.boxId || BOX_ID

  // the value the action prescribes, unless the vector says otherwise
  const fair = action === ACTION.ADD_VALUE ? value + amount : action === ACTION.WITHDRAW ? value - amount : value
  const newValue = t.newValue != null ? t.newValue : (cfg.newValue != null ? cfg.newValue : fair) // the witness value
  const boxValue = t.boxValue != null ? t.boxValue : fair // the actual Box output of the transaction
  const exitValue = t.exitValue != null ? t.exitValue : amount // the actual exit output of a withdraw
  const exitHash = t.exitHash || payHash160
  const extra = t.extraOutput // an undeclared extra output (addValue negative)
  // the fee change balances the Box value change and any undeclared extra output: inputs = outputs + fee
  const change = BigInt(payer.satoshis) + value - BigInt(fee) - boxValue - (action === ACTION.WITHDRAW ? exitValue : 0n) - (extra ? BigInt(extra.satoshis) : 0n)

  const tx = new bsv.Transaction(); tx.version = cfg.version != null ? cfg.version : TX_VERSION
  add(tx, parent, index)
  if (!t.noFeeInput) add(tx, payer.tx, 0)
  // the successor is built from the same amount / hash160 the witness carries (a tamper may override them)
  const succ = Object.assign({}, t, { listPrice: t.listPrice != null ? t.listPrice : amount, payHash160: t.payHash160 || payHash160 })
  tx.addOutput(output(successorScript(spent, st, action, target, manifest, t.successor, succ), Number(boxValue)))
  if (action === ACTION.WITHDRAW) tx.addOutput(output(p2pkh(exitHash), Number(exitValue)))
  if (change > 0n && !t.noFeeInput) tx.addOutput(output(p2pkh(changeHash160), Number(change)))
  if (extra) tx.addOutput(extra)

  // the preimage the contract is given: the true one, or one with a single field rewritten
  let pre = S.getLowSPreimage(tx, o.script, Number(value), 0)
  let signPre = pre
  if (t.preimage) { signPre = tamperPreimage(pre, t.preimage); pre = signPre }
  if (t.signPreimage) signPre = tamperPreimage(pre, t.signPreimage) // signature over a stale/other tx state

  // the message the signer hashes: state fields read from the spent script, with the negative's override
  const keys = t.keys || cfg.keys
  const m = digestM(
    { network: NETWORK, boxId, gen: st.gen, action, role: 0, target, preimage: signPre },
    { network: t.network, gen: t.gen, action: t.action, role: t.role, target: t.signTarget, tag: t.tag, boxId: t.signBoxId },
  )
  let sig = t.sig || lamportSign(m.hex, keys.secrets, t.bitOrder || 'msb') // t.sig: a signature made elsewhere (xlang)
  if (t.sigElement != null) sig = sig.map((s, i) => (i === t.sigElement ? sha256(s + 'ff') : s))

  const call = spent.move(action, sig, t.pk || keys.pk, target, manifest, newValue, amount, payHash160, t.noFeeInput ? 0n : change, changeHash160, pre)
  tx.inputs[0].setScript(call.toScript())
  if (t.afterSign) t.afterSign(tx)
  if (!t.noFeeInput) signP2PKH(tx, payer.key, 1)
  return { tx, parents: [parent, payer.tx], pre, signPre, digest: m.hex, state: st, target, value, newValue, boxValue, amount, payHash160, exitValue, change, manifest }
}

// ---- claim (09): no owner signature. Inputs: the Box and the claimant's P2PKH input. Outputs: the Box
// (value unchanged, owner := claimant, gen+1, listing cleared), the payout of exactly `price` sats to
// sellerHash, and the claimant's change. cfg: { parent, target (claimant key id), payer, fee, changeHash160?,
// version?, tamper? }. tamper.viaMove presents the same transaction to the owner path instead (selector
// confusion): tamper.action is then the action byte handed to `move`, tamper.keys the (non-)owner key used.
function claim(C, cfg) {
  const t = cfg.tamper || {}
  const index = cfg.index == null ? 0 : cfg.index
  const parent = cfg.parent
  const o = parent.outputs[index]
  const spent = C.fromHex(o.script.toHex())
  const st = spent.isGenesis ? readGenesisState(o.script) : readState(spent)
  const value = BigInt(o.satoshis)
  const target = t.target != null ? t.target : cfg.target.keyId
  const payer = cfg.payer || makePayer(20000, '4b')
  const fee = cfg.fee == null ? 500 : cfg.fee
  const changeHash160 = cfg.changeHash160 || payer.hash160
  const boxValue = t.boxValue != null ? t.boxValue : value
  const payout = t.payout != null ? t.payout : st.price // the actual payout output (wrong-amount negative)
  const payoutHash = t.payoutHash || st.sellerHash // the actual payout address (wrong-seller negative)
  const change = BigInt(payer.satoshis) - BigInt(fee) - payout - boxValue + value
  const action = t.action != null ? t.action : ACTION.CLAIM

  const tx = new bsv.Transaction(); tx.version = cfg.version != null ? cfg.version : TX_VERSION
  add(tx, parent, index)
  if (!t.noFeeInput) add(tx, payer.tx, 0)
  // viaMove + noPayout builds what `move` would write for a no-op rotation: the selector-confusion vectors
  const succAction = t.viaMove && t.noPayout ? ACTION.TRANSFER : ACTION.CLAIM
  tx.addOutput(output(successorScript(spent, st, succAction, target, ZERO32, t.successor, t), Number(boxValue)))
  if (!t.noPayout) tx.addOutput(output(p2pkh(payoutHash), Number(payout)))
  if (change > 0n && !t.noFeeInput) tx.addOutput(output(p2pkh(changeHash160), Number(change)))
  const pre = S.getLowSPreimage(tx, o.script, Number(value), 0)

  let call
  if (t.viaMove) {
    const keys = t.keys || { secrets: [], pk: [] }
    const m = digestM({ network: NETWORK, boxId: BOX_ID, gen: st.gen, action, role: 0, target, preimage: pre })
    const sig = keys.secrets.length ? lamportSign(m.hex, keys.secrets, t.bitOrder || 'msb') : new Array(256).fill(ZERO32)
    const pk = keys.pk.length ? keys.pk : new Array(512).fill(ZERO32)
    call = spent.move(action, sig, pk, target, ZERO32, t.newValue != null ? t.newValue : value, 0n, ZERO20, t.noFeeInput ? 0n : change, changeHash160, pre)
  } else {
    call = spent.claim(action, target, t.noFeeInput ? 0n : change, changeHash160, pre)
  }
  tx.inputs[0].setScript(call.toScript())
  if (t.afterSign) t.afterSign(tx)
  if (!t.noFeeInput) signP2PKH(tx, payer.key, 1)
  return { tx, parents: [parent, payer.tx], pre, state: st, target, value, boxValue, payout, change }
}

// ---- the shared chain: vectors.js proves it, measure.js measures the same bytes ---------------------
// Deterministic fixtures, so every run produces byte-identical transactions (measure.js asserts that).
const FIX = {
  V: 1000, // Box value, sats
  MANIFEST: sha256(Buffer.from('boxsv42-g2-slice2b-manifest-1', 'utf8').toString('hex')),
  MANIFEST2: sha256(Buffer.from('boxsv42-g2-slice2c-manifest-2', 'utf8').toString('hex')), // seal #2 (reseal)
  PRICE: 700n, // list price, sats
  R: 250n, // withdrawn, sats
  DELTA: 500n, // added, sats
  SELLER_HASH160: hash160(key(5).publicKey.toString()), // the seller's payout address while listed
  EXIT_HASH160: hash160(key(6).publicKey.toString()), // the owner's withdraw exit address
  OTHER_HASH160: hash160(key(7).publicKey.toString()), // a bystander's address (wrong-seller / wrong-exit negatives)
  K: { // Lamport keys, disposable: NEVER FUND
    A0: lamportKey('aa'.repeat(32)), // genesis owner
    A1: lamportKey('bb'.repeat(32)), // A0's key after seal
    B0: lamportKey('cc'.repeat(32)), // first buyer
    B1: lamportKey('dd'.repeat(32)), // B0's key after open
    C: lamportKey('ee'.repeat(32)), // second buyer
    C1: lamportKey('0c'.repeat(32)), // C's key after reseal
    D: lamportKey('0d'.repeat(32)), // owner who lists
    D1: lamportKey('1d'.repeat(32)), // D's key after list
    D2: lamportKey('2d'.repeat(32)), // D1's key after delist
    E0: lamportKey('0e'.repeat(32)), // the buyer who claims
    E1: lamportKey('1e'.repeat(32)), // E0's key after open
    E2: lamportKey('2e'.repeat(32)), // E1's key after withdraw
    E3: lamportKey('3e'.repeat(32)), // E2's key after addValue
    R: lamportKey('11'.repeat(32)), // non-owner
    G0: lamportKey('0f'.repeat(32)), // first owner of an imported (Classic) Box
    G1: lamportKey('1f'.repeat(32)), // G0's key after the first QPS2 move of the imported Box
  },
  CLASSIC: { // the Classic box an import carries (VAULT-0001: sealed at mint, seal #n)
    boxId: BOX_ID,
    contentRef: sha256(Buffer.from('boxsv42-classic-manifest-0001', 'utf8').toString('hex')),
    sealNo: 3n,
    phase: PHASE.SEALED,
  },
}
// deposit -> seal -> transfer -> open -> transfer (the four moves of slice 2b, P1-P4), then the slice 2c
// lifecycle on the same Box: reseal -> transfer -> list -> claim (buyer) -> open -> withdraw -> addValue
// (P8-P14), and delist on a branch of the listed Box (P15).
// opts.bitOrder signs the whole chain in another bit order (vectors.js --alt).
function buildChain(C, opts = {}) {
  let tagN = 0x40
  const payer = () => makePayer(20000, (tagN++).toString(16))
  const bo = opts.bitOrder ? { bitOrder: opts.bitOrder } : {}
  const dep = deposit(C, FIX.K.A0.keyId, FIX.V, { tag: (tagN++).toString(16) }) // the release genesis shape
  const step = (parent, action, keys, target, extra = {}) => spend(C, Object.assign({ parent: parent.tx, action, keys, target, manifest: FIX.MANIFEST, payer: payer(), tamper: Object.assign({}, bo, extra.tamper || {}) }, extra))
  const P1 = step(dep, ACTION.SEAL, FIX.K.A0, FIX.K.A1)
  const P2 = step(P1, ACTION.TRANSFER, FIX.K.A1, FIX.K.B0)
  const P3 = step(P2, ACTION.OPEN, FIX.K.B0, FIX.K.B1)
  const P4 = step(P3, ACTION.TRANSFER, FIX.K.B1, FIX.K.C)
  const P8 = step(P4, ACTION.RESEAL, FIX.K.C, FIX.K.C1, { manifest: FIX.MANIFEST2 })
  const P9 = step(P8, ACTION.TRANSFER, FIX.K.C1, FIX.K.D)
  const P10 = step(P9, ACTION.LIST, FIX.K.D, FIX.K.D1, { amount: FIX.PRICE, payHash160: FIX.SELLER_HASH160 })
  const P11 = claim(C, { parent: P10.tx, target: FIX.K.E0, payer: payer() })
  const P12 = step(P11, ACTION.OPEN, FIX.K.E0, FIX.K.E1)
  const P13 = step(P12, ACTION.WITHDRAW, FIX.K.E1, FIX.K.E2, { amount: FIX.R, payHash160: FIX.EXIT_HASH160 })
  const P14 = step(P13, ACTION.ADD_VALUE, FIX.K.E2, FIX.K.E3, { amount: FIX.DELTA })
  const P15 = step(P10, ACTION.DELIST, FIX.K.D1, FIX.K.D2)
  const P18 = step(dep, ACTION.ADD_VALUE, FIX.K.A0, FIX.K.A1, { amount: FIX.DELTA }) // addValue in phase PACKED
  return { dep, P1, P2, P3, P4, P8, P9, P10, P11, P12, P13, P14, P15, P18 }
}
// every positive of the suite: the chain plus the deposits, the seal at 2^31 sats and the import genesis.
// vectors.js proves these transactions, measure.js rebuilds the same bytes. Deterministic (same tags every run).
function buildSuite(C, opts = {}) {
  const bo = opts.bitOrder ? { bitOrder: opts.bitOrder } : {}
  const ch = buildChain(C, opts)
  let tagN = 0x60
  const payer = () => makePayer(20000, (tagN++).toString(16))
  const step = (parent, action, keys, target, extra = {}) => spend(C, Object.assign({ parent: parent.tx, action, keys, target, manifest: FIX.MANIFEST, payer: payer(), tamper: Object.assign({}, bo, extra.tamper || {}) }, extra))
  // the deploy form (constructor literals in the code; never funded) and its seal, then the continuation-form
  // deposits: the release shape (canonical-zero constructor) and the 2b shape (owner literal)
  const dep0 = deposit(C, FIX.K.A0.keyId, FIX.V, { tag: (tagN++).toString(16), form: 'deploy' })
  const depC = deposit(C, FIX.K.A0.keyId, FIX.V, { tag: (tagN++).toString(16) })
  const depL = deposit(C, FIX.K.A0.keyId, FIX.V, { tag: (tagN++).toString(16), form: 'continuation-owner-literal' })
  // import (0A): genesis from a Classic box, then the first QPS2 move of that Box (gen 0 -> 1)
  const imp = importGenesis(C, FIX.CLASSIC, FIX.K.G0.keyId, FIX.V, { tag: (tagN++).toString(16) })
  return Object.assign({}, ch, {
    dep0, P0: dep0, P0S: step(dep0, ACTION.SEAL, FIX.K.A0, FIX.K.A1),
    depC, P6: depC, P7: step(depC, ACTION.SEAL, FIX.K.A0, FIX.K.A1),
    depL, P6L: depL, P7L: step(depL, ACTION.SEAL, FIX.K.A0, FIX.K.A1),
    P5: step(deposit(C, FIX.K.A0.keyId, 2 ** 31, { tag: (tagN++).toString(16) }), ACTION.SEAL, FIX.K.A0, FIX.K.A1),
    imp, P16: imp, P17: step(imp, ACTION.TRANSFER, FIX.K.G0, FIX.K.G1),
  })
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
  if (rule.field === 'sequence') { // the true nSequence is 0xffffffff minus the low-S retries (scryptlib getLowSPreimage), so a literal can coincide with it:
    // a rewrite that changes nothing would make the vector pass or fail by hash luck. Such a rewrite is replaced by 1 (or 2), never by the true value.
    const at = preimageValueOffset(h) + 16
    const cur = h.substr(at, 8)
    let w = le(rule.with >>> 0)
    if (w === cur) w = le(1)
    if (w === cur) w = le(2)
    return h.slice(0, at) + w + h.slice(at + 8)
  }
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
// A failing opcode is named in one of three ways, in this order:
//   1. DERIVED (the rule checks): a negative that carries a `sabotage` id is expected to fail at exactly the
//      opcode that the sabotage variant lacks. That opcode is located by removedChecks() from the two lock
//      scripts (release, and the variant = the release with one assert block deleted), so the name cannot
//      drift from the code; the child run then shows the vector is ACCEPTED by the variant.
//   2. STRUCTURE / ERROR: Lamport bits and the key ID (position in the lock), the OP_PUSH_TX gadget (before the
//      first gadget check), the outputs rebuild (the false final stack item), as in slice 2b.
const isCheckOp = n => n === 0x69 || n === 0x9d || n === 0x88 // OP_VERIFY, OP_NUMEQUALVERIFY, OP_EQUALVERIFY
function makeLocator(spk) {
  const chunks = spk.chunks
  const idx = op => chunks.map((c, i) => c.opcodenum === op ? i : -1).filter(i => i >= 0)
  const eqv = idx(0x88), cats = idx(0x7e), cs = idx(0xac)
  const gadgetEnd = idx(0x69).find(i => i > cs[0])
  // the Lamport section opens with the first large gap between EQUALVERIFYs; the check right after it is the
  // key-ID comparison when an OP_CAT (the last pkConcat concatenation) sits just before it
  const gapAt = eqv.findIndex((p, k) => k > 0 && p - eqv[k - 1] > 500)
  const hasKeyId = gapAt > 0 && cats.some(c => c < eqv[gapAt] && eqv[gapAt] - c <= 12)
  const keyId = hasKeyId ? eqv[gapAt] : -1
  const loop = eqv.slice(gapAt + (hasKeyId ? 1 : 0), gapAt + (hasKeyId ? 1 : 0) + 256)
  const loopLast = loop.length ? loop[loop.length - 1] : -1
  const names = new Map()
  return {
    gadgetEnd, keyId, loopFirst: loop.length ? loop[0] : -1, loopLast, gadgets: cs.length, checksig: cs[0],
    chunks: chunks.length,
    setName(pc, name) { names.set(pc, name) },
    name(pc) { return names.has(pc) ? names.get(pc) : null },
    label(pc, error) {
      if (names.has(pc)) return names.get(pc)
      if (error === 'SCRIPT_ERR_EVAL_FALSE_IN_STACK') return 'outputs rebuild (hashOutputs)'
      if (pc <= gadgetEnd) return 'OP_PUSH_TX gadget (preimage binding)'
      if (pc === keyId) return 'Lamport key id'
      const li = loop.indexOf(pc)
      if (li >= 0) return `Lamport bit ${li}`
      return `unnamed check (${pc})`
    },
  }
}
// The checks a sabotage variant lacks, found in the SCRIPTS. `a` = one lock script of the release contract,
// `b` = the same lock script (same constructor, same state) of a variant with exactly one assert deleted.
// Comparing executed opcodes cannot do this: the spent script is inside the sighash preimage, so M and the
// Lamport digest bits differ between release and variant and the verifier loop takes different branches.
// The compiler deletes an assert as a whole run of consecutive chunks, so `b` must be `a` with k consecutive
// chunks removed. The removal starts at the first difference (lo) or earlier, wherever identical neighbours let
// the same window slide left; every window s in [smin, lo] for which `a` minus a[s..s+k) IS `b` is a candidate.
// Consecutive asserts share their leading chunks (`<depth> OP_PICK` fetches a hoisted constant), so the window
// can slide: an assert ENDS with its check opcode and never starts with one, which rules a window that begins
// with the previous assert's VERIFY out. Returns the pc(s) of the check opcodes (OP_VERIFY, OP_NUMEQUALVERIFY,
// OP_EQUALVERIFY) inside the deleted assert, release coordinates; [] when `b` is not `a` minus one assert.
function removedChecks(scriptA, scriptB) {
  const key = c => c.opcodenum + ':' + (c.buf ? c.buf.toString('hex') : '')
  const A = scriptA.chunks.map(key), B = scriptB.chunks.map(key)
  const k = A.length - B.length
  if (k <= 0 || k > 2000) return []
  let lo = 0 // chunkwise longest common prefix: no deletion can start after it
  while (lo < B.length && A[lo] === B[lo]) lo++
  if (lo === B.length || lo + k > A.length) return []
  for (let i = lo; i < B.length; i++) if (A[i + k] !== B[i]) return [] // not a pure deletion
  let smin = lo // the window slides left through identical chunks: A[s - 1 + k] === B[s - 1]
  while (smin > 0 && A[smin - 1 + k] === B[smin - 1]) smin--
  const isCheck = pc => isCheckOp(scriptA.chunks[pc].opcodenum)
  const shaped = []
  for (let s = smin; s <= lo; s++) if (isCheck(s + k - 1) && !isCheck(s)) shaped.push(s)
  const from = s => (shaped.length ? Math.max(...shaped) : lo), to = s => (shaped.length ? Math.min(...shaped) + k : smin + k)
  const pcs = []
  for (let pc = from(); pc < to(); pc++) if (isCheck(pc)) pcs.push(pc)
  return pcs
}

module.exports = {
  S, bsv, RULE_FLAGS, POLICY_FLAGS, TX_VERSION,
  key, pay, output, sha256, hash256, outpoint, prevouts, add, seed, p2pkh, hash160, signP2PKH,
  verify, verifyObserved, verifyTraced, opName, makeLocator, removedChecks, isCheckOp,
  NETWORK, TAG, RESEARCH_TAG, ZERO32, ZERO20, ISSUER_ID, COLLECTION_ID, BOX_ID, PHASE, ACTION,
  loadContract, lamportKey, digestM, lamportSign, leUInt64,
  genesisState, ZERO_STATE, ctorScript, boxScript, readGenesisState, makePayer, genesisTx, deposit, importGenesis,
  readState, successorState, successorScript, spend, claim, tamperPreimage,
  FIX, buildChain, buildSuite,
}
