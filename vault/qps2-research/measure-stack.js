'use strict'
// QPS2 — BoxSV #42, design/issue42/G2.md section 8, contract task 2a: PEAK-STACK MEASUREMENT.
// LOCAL ONLY: synthetic UTXOs and the suites' own disposable deterministic scalars. No network,
// no broadcast, no funded keys, no new contract logic; the only file written is
// evidence/stack-measurement.json.
//
// Measures, for (a) the single-role QpsLock `migrate` unlock and (b) the two-role QpsPair `move`
// unlock on every protected input: lock bytes, unlock bytes, tx bytes, op counts, PEAK STACK in
// items and in bytes, and whether the unlock passes at the harness rule flags (853638) and at the
// policy flags (870366). Prints one JSON line per case, VM_LIMIT lines for the interpreter
// probes, a GO/NO-GO line against the 950-of-1000 threshold of G2.md section 8 and a PROJECTION
// line. Detail: evidence/stack-measurement.json
//
// METHOD — the research harness's own; no second VM:
//  * Same interpreter: bsv.Script.Interpreter from @scrypt-inc/bsv (as bundled by scryptlib),
//    driven exactly like harness.js verify(): roundtrip-serialized tx, parent-map UTXO boundary,
//    one fresh Interpreter per input, MAX_SCRIPT_ELEMENT_SIZE raised by harness.js on load.
//  * Primary numbers use bench.js `instrumentedVerify`: the Interpreter's per-step callback
//    (_callbackStep, run by evaluate() after EVERY opcode) sampling stack.length + altstack.length
//    and the summed byte length of all stack + altstack items.
//  * Cross-check: for the same verify the stack object's own push / splice / write methods are
//    wrapped, so every stack growth is observed even inside an opcode. The ITEM peaks must be
//    equal (tracePeakStackItems), which shows the step callback misses no stack growth. The BYTE
//    trace is >= the step-callback figure because this bsv build's OP_CAT overwrites the lower
//    operand with the concatenation BEFORE popping the upper one (dist/main.js L9257-L9261), a
//    transient extra buffer the post-opcode sample never sees (intraOpTransientBytes).
//  * Vectors are byte-identical rebuilds of lock-test.js P1 and pair-test.js P1..P7. The fixture
//    and builder code is copied VERBATIM from the suite copies in this directory and the copy is
//    asserted at startup; tx byte sizes are asserted against the suites' evidence files.
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const { makeHarness, key, sha256, hash256, output, add, pay, seed, prevouts, outpoint } = require('./harness')

const STACK_LIMIT = 1000 // stack + altstack item limit the research harness budgets against
const GO_THRESHOLD = 950 // design/issue42/G2.md section 8: "GO/NO-GO at 950"
const EVIDENCE_FILE = path.join(__dirname, 'evidence', 'stack-measurement.json')

const HL = makeHarness('artifacts/qps/QpsLock.json')
const HP = makeHarness('artifacts/qps/QpsPair.json')
const { bsv, S } = HL
if (HP.bsv !== bsv || HP.S !== S) throw new Error('harness instances do not share one bsv / scryptlib module')
const RULE_FLAGS = HL.RULE_FLAGS, POLICY_FLAGS = HL.POLICY_FLAGS
if (RULE_FLAGS !== 853638 || POLICY_FLAGS !== 870366) throw new Error(`unexpected harness flags rule=${RULE_FLAGS} policy=${POLICY_FLAGS}`)

// ---- verbatim-copy guard -----------------------------------------------------------------------
// The two fixture/builder blocks below must stay identical (modulo CRLF/LF) to the suite lines they
// were copied from. If either file is edited, this throws instead of silently measuring a drift.
function assertVerbatim(tag, suiteFile, fromLine, toLine, selfText) {
  const norm = s => s.replace(/\r\n/g, '\n')
  const suite = norm(fs.readFileSync(path.join(__dirname, suiteFile), 'utf8')).split('\n')
  const want = suite.slice(fromLine - 1, toLine).join('\n')
  const self = norm(selfText === undefined ? fs.readFileSync(__filename, 'utf8') : selfText)
  const b = `// ---- BEGIN VERBATIM ${tag} ----\n`, e = `\n// ---- END VERBATIM ${tag} ----`
  const i = self.indexOf(b), j = self.indexOf(e)
  if (i < 0 || j < 0 || j < i) throw new Error('verbatim markers missing for ' + tag)
  const got = self.slice(i + b.length, j)
  if (got !== want) {
    const gl = got.split('\n'), wl = want.split('\n')
    let k = 0
    while (k < gl.length && k < wl.length && gl[k] === wl[k]) k++
    throw new Error(`verbatim copy "${tag}" drifted at block line ${k + 1} (suite line ${fromLine + k})\n  suite: ${JSON.stringify(wl[k])}\n  here : ${JSON.stringify(gl[k])}`)
  }
  return true
}

// ---- (a) QpsLock fixture: lock-test.js lines 18-82, verbatim ------------------------------------
const LOCK = (() => {
  const H = HL
// ---- BEGIN VERBATIM lock-test.js L18-L82 ----
const DOMAIN = '5150532d30312d424f5853562d56312d544553544e4554' // "QPS-01-BOXSV-V1-TESTNET" (network-specific, Kimi R4 finding 1)
const DOMAIN_MAINNET = '5150532d30312d424f5853562d56312d4d41494e4e4554' // "QPS-01-BOXSV-V1-MAINNET" (wrong-network negative only)
const ZERO32 = '00'.repeat(32)
function lamportKey(seedHex) {
  const secrets = [], pk = []
  for (let i = 0; i < 256; i++) {
    const s0 = sha256(Buffer.from(seedHex + i.toString(16).padStart(4, '0') + '00', 'utf8').toString('hex'))
    const s1 = sha256(Buffer.from(seedHex + i.toString(16).padStart(4, '0') + '01', 'utf8').toString('hex'))
    secrets.push([s0, s1]); pk.push(sha256(s0), sha256(s1))
  }
  return { secrets, pk, pkHash: sha256(pk.join('')) }
}
function parsePre(hex) {
  const version = hex.substr(0, 8), hashPrevouts = hex.substr(8, 64), hashSequence = hex.substr(72, 64)
  const txid = hex.substr(136, 64), outputIndex = hex.substr(200, 8)
  let p = 208; const b0 = parseInt(hex.substr(p, 2), 16); p += 2; let scLen
  if (b0 < 0xfd) scLen = b0; else if (b0 === 0xfd) { scLen = parseInt(hex.substr(p, 4).match(/../g).reverse().join(''), 16); p += 4 }
  else if (b0 === 0xfe) { scLen = parseInt(hex.substr(p, 8).match(/../g).reverse().join(''), 16); p += 8 }
  else throw new Error('scriptCode too long')
  const scriptCode = hex.substr(p, scLen * 2); p += scLen * 2
  const value = hex.substr(p, 16); p += 16
  const sequence = hex.substr(p, 8); p += 8
  const hashOutputs = hex.substr(p, 64); p += 64
  const locktime = hex.substr(p, 8); p += 8
  const sigHashType = hex.substr(p, 2) // 1-byte 0x41 — matches contract ctx.sigHashType (assert/M)
  return { version, hashPrevouts, hashSequence, txid, outputIndex, scriptCode, value, sequence, hashOutputs, locktime, sigHashType }
}
function messageM(preHex, dom = DOMAIN) {
  const p = parsePre(preHex)
  return sha256(dom + p.version + p.hashPrevouts + p.hashSequence + p.txid + p.outputIndex + sha256(p.scriptCode) + p.value + p.sequence + p.hashOutputs + p.locktime + p.sigHashType)
}
function lamportSig(preHex, secrets, dom = DOMAIN) {
  const M = Buffer.from(messageM(preHex, dom), 'hex'), sig = []
  for (let i = 0; i < 256; i++) { const bit = (M[i >> 3] >> (i & 7)) & 1; sig.push(secrets[i][bit]) }
  return sig
}

// consume-once registry: 4 fixed 32B slots; root = sha256(concat); consumed -> ZERO32
const regRoot = slots => sha256(slots.join(''))
// v4 (Kimi R3 finding 1): empty the TARGET slot AND any slot holding the CURRENT owner.
// occurrences of target must be exactly 1. current optional; when absent/not-in-registry
// only the target is emptied (main-chain fixtures, where the current owner is never a slot).
function consume(slots, target, current) {
  const occ = slots.filter(s => s === target).length
  const newSlots = slots.map(s => (s === target || (current && s === current)) ? ZERO32 : s)
  return { occ, newSlots, newRoot: regRoot(newSlots) }
}

const alice = key(1) // disposable test scalar — NEVER FUND
const K = [0, 1, 2, 3, 4].map(i => lamportKey(['aa', 'bb', 'cc', 'dd', 'ee'][i].repeat(32)))
const boxId = sha256(Buffer.from('box-01', 'utf8').toString('hex'))
const slots0 = [K[1].pkHash, K[2].pkHash, K[3].pkHash, K[4].pkHash]
const root0 = regRoot(slots0)
const inst = new H.C(boxId, K[0].pkHash, root0, 0n)
const box = H.lockTx(inst, 1000, '22')
// successor script rotates owner AND registry root (templateSetRoot is rotatable state)
const succOf = (instance, curSlots, target, current) =>
  instance.getNewStateScript({ ownerPkHash: target, templateSetRoot: consume(curSlots, target, current).newRoot })
function boxAt(ownerIdx, slots, tag) {
  const i2 = new H.C(boxId, K[ownerIdx].pkHash, regRoot(slots), 0n)
  return { inst: i2, box: H.lockTx(i2, 1000, tag), slots }
}
function callFor(pre, secrets = K[0].secrets, pk = K[0].pk, newOwner = K[1].pkHash, slots = slots0, dom = DOMAIN) {
  return inst.migrate(lamportSig(String(pre), secrets, dom), pk, newOwner, slots, pre)
}
// ---- END VERBATIM lock-test.js L18-L82 ----
  assertVerbatim('lock-test.js L18-L82', 'lock-test.js', 18, 82)
  // P1 = lock-test.js L102: authorized migration K0 -> K1, 1000 sats in and out, one output.
  const p1 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre))
  // N11 = lock-test.js L192-L194: the same unlock with ONE surplus item prepended at the stack
  // bottom. Accepted at the rule era (CLEANSTACK is off), rejected by the wallet-policy gate.
  const tx11 = new bsv.Transaction(); tx11.version = 2; add(tx11, box, 0); tx11.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
  const pre11 = S.getLowSPreimage(tx11, box.outputs[0].script, 1000, 0)
  tx11.inputs[0].setScript(bsv.Script.fromHex('01ff' + callFor(pre11).toScript().toHex()))
  return { p1, tx11, box }
})()

// ---- (b) QpsPair fixture + spend builder: pair-test.js lines 26-233, verbatim -------------------
const PAIR = (() => {
  const H = HP
// ---- BEGIN VERBATIM pair-test.js L26-L233 ----
const DOMAIN = '5150532d30312d424f5853562d504149522d56312d544553544e4554' // "QPS-01-BOXSV-PAIR-V1-TESTNET" (network-specific, Kimi R4 finding 1)
const DOMAIN_MAINNET = '5150532d30312d424f5853562d504149522d56312d4d41494e4e4554' // "QPS-01-BOXSV-PAIR-V1-MAINNET" (wrong-network negative only)
const EMPTY64 = '00'.repeat(64)

// ---- Lamport-256 helpers (pair domain; role = parent outpoint index) ----
function lamportKey(seedHex) {
  const secrets = [], pk = []
  for (let i = 0; i < 256; i++) {
    const a = sha256(seedHex + i.toString(16).padStart(4, '0') + '00')
    const b = sha256(seedHex + i.toString(16).padStart(4, '0') + '01')
    secrets.push([a, b]); pk.push(sha256(a), sha256(b))
  }
  return { secrets, pk, pkHash: sha256(pk.join('')) }
}
function parsePre(hex) {
  const version = hex.substr(0, 8), hashPrevouts = hex.substr(8, 64), hashSequence = hex.substr(72, 64)
  const txid = hex.substr(136, 64), outputIndex = hex.substr(200, 8)
  let p = 208; const b0 = parseInt(hex.substr(p, 2), 16); p += 2; let scLen
  if (b0 < 0xfd) scLen = b0
  else if (b0 === 0xfd) { scLen = parseInt(hex.substr(p, 4).match(/../g).reverse().join(''), 16); p += 4 }
  else if (b0 === 0xfe) { scLen = parseInt(hex.substr(p, 8).match(/../g).reverse().join(''), 16); p += 8 }
  else throw new Error('scriptCode too long')
  const scriptCode = hex.substr(p, scLen * 2); p += scLen * 2
  const value = hex.substr(p, 16); p += 16
  const sequence = hex.substr(p, 8); p += 8
  const hashOutputs = hex.substr(p, 64); p += 64
  const locktime = hex.substr(p, 8); p += 8
  const sigHashType = hex.substr(p, 2) // 1-byte 0x41 — matches contract ctx.sigHashType
  return { version, hashPrevouts, hashSequence, txid, outputIndex, scriptCode, value, sequence, hashOutputs, locktime, sigHashType }
}
function messageM(preHex, dom = DOMAIN) {
  const p = parsePre(preHex)
  return sha256(dom + p.version + p.hashPrevouts + p.hashSequence + p.txid + p.outputIndex + sha256(p.scriptCode) + p.value + p.sequence + p.hashOutputs + p.locktime + p.sigHashType)
}
function lamportSig(preHex, secrets, dom = DOMAIN) {
  const M = messageM(preHex, dom)
  const sig = []
  for (let i = 0; i < 256; i++) { const byte = parseInt(M.substr((i >> 3) << 1, 2), 16); sig.push(secrets[i][(byte >> (i & 7)) & 1]) }
  return sig
}
const commitOf = ks => ks[0].pkHash + ks[1].pkHash // WHOLE 64-byte ownerCommit
let seedCtr = 0
const freshGen = () => { const b = (0xa0 + (seedCtr++)).toString(16).padStart(2, '0'); return { 0: lamportKey(b.repeat(32)), 1: lamportKey((b + 'ff').repeat(32).slice(0, 64)) } }

// ---- consume-once registry over WHOLE 64-byte commits + per-half hygiene (v4) ----
const regRoot = slots => sha256(slots.join(''))
const EMPTY32 = '00'.repeat(32)
// Mirrors QpsPair.ts v4: empty the whole target slot AND any registry half matching
// a target (r0/r1) or current (c0/c1) half. `current` is the spent ownerCommit hex;
// omitted for the no-current-entry path. Main-chain commits share no halves, so this
// reduces to whole-target consumption there.
function consume(slots, target, current) {
  const occ = slots.filter(s => s === target).length
  const r0 = target.substr(0, 64), r1 = target.substr(64, 64)
  const c0 = current ? current.substr(0, 64) : null, c1 = current ? current.substr(64, 64) : null
  const newSlots = slots.map(s => {
    const base = s === target ? EMPTY64 : s
    const h0 = base.substr(0, 64), h1 = base.substr(64, 64)
    const kill0 = h0 === r0 || h0 === r1 || (c0 && h0 === c0) || (c1 && h0 === c1)
    const kill1 = h1 === r0 || h1 === r1 || (c0 && h1 === c0) || (c1 && h1 === c1)
    return (kill0 ? EMPTY32 : h0) + (kill1 ? EMPTY32 : h1)
  })
  return { occ, newSlots, newRoot: regRoot(newSlots) }
}

// ---- fixtures ----
const alice = key(1), sponsor = key(2), exitK = key(3), attacker = key(4)
const sponsorPub = sponsor.publicKey.toString()
const exitHash = bsv.crypto.Hash.sha256ripemd160(exitK.publicKey.toBuffer()).toString('hex')
const inscriptionScript = pk => pay(pk).toHex() + '0063036f7264010118746578742f706c61696e3b636861727365743d7574662d3800047465737468'
const exitPay = bsv.Script.fromHex('76a914' + exitHash + '88ac')

function mkFunding(fundingValue, padTo109) {
  const fundingScript = pay(sponsorPub)
  const root = seed(fundingScript, '44', fundingValue + 500)
  const f = add(new bsv.Transaction(), root, 0)
  f.addOutput(output(fundingScript, fundingValue))
  f.nLockTime = 700000
  f.inputs[0].setScript(bsv.Script.fromASM(S.signTx(f, sponsor, fundingScript, fundingValue + 500, 0) + ' ' + sponsorPub))
  if (padTo109) {
    let buf = f.inputs[0].script.toBuffer()
    while (buf.length < 109) buf = Buffer.concat([buf, Buffer.from([0x51])])
    f.inputs[0].setScript(bsv.Script.fromBuffer(buf))
  }
  const raw = Buffer.from(f.uncheckedSerialize(), 'hex')
  const unlockSize = raw[41]
  const prefix = raw.subarray(0, 47 + unlockSize).toString('hex')
  const locktime = raw.subarray(raw.length - 4).toString('hex')
  const fundingOutput = Buffer.from(f.outputs[0].toBufferWriter().toBuffer()).toString('hex')
  const fundingTxid = hash256(prefix + fundingOutput + locktime)
  return { tx: f, prefix, locktime, fundingTxid, unlockSize, fundingScript }
}

// nextPhase mirrors the contract: deposit->1, seal->2, transfer stays 2, open->3
const nextPhaseOf = (action, phase) => action === 2n ? phase : phase + 1n

// ---- generic pair spend builder (mirrors ordinal-pair.js transition; v3 registry) ----
function spend(cfg) {
  const t = cfg.tamper || {}
  const sponsored = cfg.sponsored !== false
  const fee = cfg.fee == null ? 500 : cfg.fee
  const fundingValue = cfg.fundingValue == null ? 20000 : cfg.fundingValue
  const change = sponsored ? fundingValue - fee : 0
  const funding = cfg.funding || (sponsored ? mkFunding(fundingValue, t.padFunding) : null)
  let recipientCommit = t.noRotation ? cfg.commit : commitOf(cfg.nextKeys)
  if (t.emptyTarget) recipientCommit = EMPTY64
  if (t.partialRole) recipientCommit = commitOf(cfg.nextKeys).substr(0, 64) + commitOf(cfg.keys).substr(64)
  // cross-half reuse: recipient origin half == current companion half (r0==c1) -> reject
  if (t.crossHalf) recipientCommit = commitOf(cfg.keys).substr(64) + commitOf(cfg.nextKeys).substr(0, 64)
  const origin = cfg.origin
  const tx = new bsv.Transaction(); tx.version = cfg.version || 2
  const principal = []
  if (cfg.kind === 'deposit') {
    add(tx, cfg.inscriptionTx, 0)
    add(tx, cfg.boxGenesisTx, 0)
    principal.push(1)
  } else {
    for (const idx of (t.swapOrder ? [1, 0] : [0, 1])) add(tx, cfg.sourceTx, idx)
    principal.push(0, 1)
  }
  if (sponsored) { add(tx, funding.tx, 0); tx.nLockTime = funding.tx.nLockTime }
  // continuation outputs (v4: rotate commitSetRoot, consume current+target halves)
  if (cfg.action === 4n) {
    tx.addOutput(output(exitPay, 1)); tx.addOutput(output(exitPay, 1))
  } else {
    const srcOut = cfg.kind === 'deposit' ? cfg.boxGenesisTx.outputs[0] : cfg.sourceTx.outputs[0]
    const c = H.C.fromHex(srcOut.script.toHex())
    const newState = { phase: nextPhaseOf(cfg.action, cfg.phase), ownerCommit: recipientCommit }
    newState.commitSetRoot = consume(cfg.slots, recipientCommit, cfg.commit).newRoot
    const script = c.getNewStateScript(newState)
    tx.addOutput(output(script, 1)); tx.addOutput(output(script, 1))
  }
  if (sponsored) {
    const changeAddr = t.changeToAttacker ? attacker.publicKey.toString() : sponsorPub
    tx.addOutput(output(pay(changeAddr), change))
  }
  // stabilize low-S preimages (sequences) before signing anything
  let prevSeq = ''
  for (let k = 0; k < 12; k++) {
    for (const i of principal) S.getLowSPreimage(tx, tx.inputs[i].output.script, 1, i)
    const now = tx.inputs.map(i => i.sequenceNumber).join(',')
    if (now === prevSeq) break
    prevSeq = now
  }
  const parentTx = cfg.kind === 'deposit' ? cfg.boxGenesisTx : cfg.sourceTx
  const parentW = sha256(parentTx.uncheckedSerialize())
  const sponsorPubW = sponsored ? (t.sponsorSubstitute ? attacker.publicKey.toString() : sponsorPub) : ''
  const fundPrefix = funding ? funding.prefix : ''
  const fundLocktime = funding ? funding.locktime : ''
  const fundValueW = sponsored ? (t.fundingValueWitness ? fundingValue + 1 : fundingValue) : 0
  // registry witness tamper (isolated single-field mutations)
  let slotsW = cfg.slots
  if (t.reorderSlots) slotsW = [cfg.slots[0], cfg.slots[1], cfg.slots[3], cfg.slots[2]]
  if (t.shortSlot) slotsW = [cfg.slots[0].substr(0, 126), cfg.slots[1], cfg.slots[2], cfg.slots[3]]
  let firstPre = ''
  for (const i of principal) {
    const o = tx.inputs[i].output
    const pre = S.getLowSPreimage(tx, o.script, 1, i)
    if (i === principal[0]) firstPre = String(pre)
    const role = tx.inputs[i].outputIndex
    let k = cfg.keys[role]
    if (t.swapRoleKey) k = cfg.keys[role === 0 ? 1 : 0]
    if (t.staleOwner) k = cfg.staleKeys[role]
    let signPre = String(pre)
    // FIRST byte of the 4-byte LE nHashType (hex chars L-8..L-6): genuine 41->01
  // no-FORKID scope change. (Kimi R2 finding 3: the old last-byte edit left the
  // first byte 0x41, so it was NOT a scope change.) PQ is re-signed over the
  // tampered preimage below, isolating the failure to the sighash binding.
  if (t.scopeTamper) { const L = signPre.length; signPre = signPre.substr(0, L - 8) + '01' + signPre.substr(L - 6) }
    const pqSig = lamportSig(signPre, k.secrets, cfg.domain || DOMAIN)
    let sponsorSig = sponsored ? S.signTx(tx, t.sponsorSubstitute ? attacker : sponsor, o.script, 1, i) : ''
    // Direct covenant-sponsorSig negative (Kimi R2 finding 3): flip a middle DER
    // byte of the sponsorSig ARGUMENT passed to move() (covenant sponsor auth),
    // NOT the funding input's P2PKH scriptSig. Last (sighash-scope) byte untouched
    // so the failure isolates to checkSig(sponsorSig, sponsor).
    if (t.covenantSponsorSigTamper && sponsored) { const b = Buffer.from(sponsorSig, 'hex'); b[10] ^= 0x01; sponsorSig = b.toString('hex') }
    const inst = H.C.fromHex(o.script.toHex())
    const call = inst.move(pqSig, k.pk, cfg.action, recipientCommit, slotsW, exitHash, parentW, sponsorPubW, sponsorSig, fundPrefix, fundLocktime, fundValueW, change, t.scopeTamper ? signPre : pre, prevouts(tx))
    tx.inputs[i].setScript(call.toScript())
  }
  if (cfg.kind === 'deposit') tx.inputs[0].setScript(bsv.Script.fromASM(S.signTx(tx, alice, tx.inputs[0].output.script, 1, 0) + ' ' + alice.publicKey.toString()))
  if (sponsored) tx.inputs[2].setScript(bsv.Script.fromASM(S.signTx(tx, sponsor, funding.tx.outputs[0].script, fundingValue, 2) + ' ' + sponsorPub))
  if (t.ecdsaAlone) {
    const i = principal[0]
    tx.inputs[i].setScript(bsv.Script.fromASM(S.signTx(tx, alice, tx.inputs[i].output.script, 1, i) + ' ' + alice.publicKey.toString()))
  }
  if (t.nonMinimal) {
    const i = principal[0]
    const b = Buffer.from(tx.inputs[i].script.toBuffer())
    for (let p = 0; p < b.length; p++) { if (b[p] === 0x20) { tx.inputs[i].setScript(bsv.Script.fromBuffer(Buffer.concat([b.subarray(0, p), Buffer.from([0x4c, 0x20]), b.subarray(p + 1)]))); break } }
  }
  // GENUINE surplus item PREPENDED at the stack bottom (Kimi R3 finding 2): ABI decode
  // of the expected stack is undisturbed; rule-era CLEANSTACK is OFF => accept;
  // the labeled wallet-policy gate (CLEANSTACK on) must reject.
  if (t.surplusPrepend) {
    const i = principal[0]
    tx.inputs[i].setScript(bsv.Script.fromHex('01ff' + tx.inputs[i].script.toHex()))
  }
  if (t.sponsorSigTamper && sponsored) {
    const b = Buffer.from(tx.inputs[2].script.toBuffer()); const pos = b.length - 60; b[pos] ^= 0x01
    tx.inputs[2].setScript(bsv.Script.fromBuffer(b))
  }
  if (t.extraOutput) tx.addOutput(output(pay(attacker.publicKey.toString()), 1))
  const parents = [cfg.inscriptionTx, cfg.boxGenesisTx, cfg.sourceTx, funding && funding.tx].filter(Boolean)
  const result = H.verify(tx, parents)
  const lockBytes = H.C.fromHex((cfg.kind === 'deposit' ? cfg.boxGenesisTx.outputs[0] : cfg.sourceTx.outputs[0]).script.toHex()).lockingScript.toBuffer().length
  return { tx, result, funding, parents, pre: firstPre, sizes: { lockBytes, txBytes: tx.toBuffer().length, unlockBytes: tx.inputs[principal[0]].script.toBuffer().length } }
}
// ---- END VERBATIM pair-test.js L26-L233 ----
  assertVerbatim('pair-test.js L26-L233', 'pair-test.js', 26, 233)
  // Chains A and B in the SAME call order as pair-test.js L258-L283 and L302-L313. freshGen is
  // stateful (seedCtr), so the order is what makes keys, signatures and tx bytes identical.
  const inscA = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '11')
  const K = [freshGen(), freshGen(), freshGen(), freshGen(), freshGen()]
  const commits = K.map(commitOf)
  const slots0 = [commits[1], commits[2], commits[3], commits[4]]
  const originA = outpoint(inscA, 0)
  const boxA = seed(new H.C(originA, 0n, commits[0], regRoot(slots0)).lockingScript, '22')
  const baseA = { origin: originA, inscriptionTx: inscA, boxGenesisTx: boxA, sponsored: true }
  const dep = spend({ ...baseA, kind: 'deposit', phase: 0n, commit: commits[0], action: 0n, keys: K[0], nextKeys: K[1], slots: slots0 })
  const slots1 = consume(slots0, commits[1]).newSlots
  const seal = spend({ ...baseA, kind: 'pair', sourceTx: dep.tx, phase: 1n, commit: commits[1], action: 1n, keys: K[1], nextKeys: K[2], slots: slots1 })
  const slots2 = consume(slots1, commits[2]).newSlots
  const xfer = spend({ ...baseA, kind: 'pair', sourceTx: seal.tx, phase: 2n, commit: commits[2], action: 2n, keys: K[2], nextKeys: K[3], slots: slots2 })
  const slots3 = consume(slots2, commits[3]).newSlots
  const open = spend({ ...baseA, kind: 'pair', sourceTx: xfer.tx, phase: 2n, commit: commits[3], action: 3n, keys: K[3], nextKeys: K[4], slots: slots3 })
  const slots4 = consume(slots3, commits[4]).newSlots
  const wd = spend({ ...baseA, kind: 'pair', sourceTx: open.tx, phase: 3n, commit: commits[4], action: 4n, keys: K[4], nextKeys: freshGen(), slots: slots4 })
  const inscB = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '13')
  const KB = [freshGen(), freshGen(), freshGen(), freshGen(), freshGen()]
  const commitsB = KB.map(commitOf)
  const slots0B = [commitsB[1], commitsB[2], commitsB[3], commitsB[4]]
  const originB = outpoint(inscB, 0)
  const boxB = seed(new H.C(originB, 0n, commitsB[0], regRoot(slots0B)).lockingScript, '24')
  const baseB = { origin: originB, inscriptionTx: inscB, boxGenesisTx: boxB, sponsored: false }
  const depB = spend({ ...baseB, kind: 'deposit', phase: 0n, commit: commitsB[0], action: 0n, keys: KB[0], nextKeys: KB[1], slots: slots0B })
  const slots1B = consume(slots0B, commitsB[1]).newSlots
  const sealB = spend({ ...baseB, kind: 'pair', sourceTx: depB.tx, phase: 1n, commit: commitsB[1], action: 1n, keys: KB[1], nextKeys: KB[2], slots: slots1B })
  // N25 = pair-test.js L317 + L384: the sealed-transfer shape with ONE surplus item prepended at
  // the stack bottom of input 0. Accepted at the rule era, rejected by the wallet-policy gate.
  const sealedState = { ...baseA, kind: 'pair', sourceTx: seal.tx, phase: 2n, commit: commits[2], keys: K[2], nextKeys: K[3], slots: slots2 }
  const surplus = spend({ ...sealedState, action: 2n, tamper: { surplusPrepend: true } })
  return { dep, seal, xfer, open, wd, depB, sealB, surplus }
})()
// The guard must be live, not vacuous: one changed digit inside a verbatim block has to throw.
{
  // built at run time so this self-test does not itself contain the line it mutates
  const needle = ['const', 'EMPTY64', '=', "'00'.repeat(64)"].join(' ')
  const self = fs.readFileSync(__filename, 'utf8')
  if (self.split(needle).length !== 2) throw new Error('guard self-test: needle not unique in this file')
  let threw = false
  try { assertVerbatim('pair-test.js L26-L233', 'pair-test.js', 26, 233, self.replace(needle, needle.replace('(64)', '(63)'))) } catch (e) { threw = true }
  if (!threw) throw new Error('verbatim guard is vacuous: a mutated block passed')
}

// ---- instrumentation ----------------------------------------------------------------------------
const OP_SHA256 = bsv.Opcode.OP_SHA256, OP_CHECKSIG = bsv.Opcode.OP_CHECKSIG
function opName(op) { try { return op.toString() } catch (e) { return 'OP_' + op.toNumber() } } // bench.js L33-L34
function stackBytes(vm) { // bench.js L42-L47: summed byte length of stack + altstack items
  let sb = 0
  const stArr = (Array.isArray(vm.stack) ? vm.stack : vm.stack.stack) || []
  const altArr = (Array.isArray(vm.altstack) ? vm.altstack : vm.altstack.stack) || []
  for (const it of stArr) sb += it.length
  for (const it of altArr) sb += it.length
  return sb
}
function topSizes(vm, n) {
  const a = []
  const stArr = (Array.isArray(vm.stack) ? vm.stack : vm.stack.stack) || []
  for (const it of stArr) a.push(it.length)
  return a.sort((x, y) => y - x).slice(0, n)
}

// bench.js instrumentedVerify method: one sample after every opcode (evaluate() calls
// _callbackStep after step()). witnessItems = items originally pushed by the unlock script that
// are still on the stack untouched; workingItems = everything the lock itself put on top.
function instrument(vm, scriptSig, scriptPubKey) {
  const t = {
    ops: 0, execOps: 0, sha256Ops: 0, unlockPeak: 0,
    peakStack: 0, peakStackBytes: 0, truePeakStack: 0, truePeakStackBytes: 0,
    peakAt: null, peakBytesAt: null, checksigAt: null, postChecksigPeak: 0, opDepth: {},
  }
  let witness = new Set()
  vm._callbackStep = (s) => {
    t.ops++
    let num = -1
    try { num = s.opcode.toNumber() } catch (e) {}
    const name = opName(s.opcode)
    if (s.fExec) t.execOps++
    if (num === OP_SHA256 && s.fExec) t.sha256Ops++
    const phase = vm.script === scriptPubKey ? 'lock' : 'unlock'
    const items = vm.stack.stack, depth = items.length + vm.altstack.length
    if (phase === 'unlock') {
      if (depth > t.unlockPeak) t.unlockPeak = depth
      witness = new Set(items)
    } else {
      if (s.fExec) {
        const d = t.opDepth[name] || (t.opDepth[name] = { count: 0, first: null, last: null, maxDepth: 0 })
        const at = { pc: s.pc, depth, exec: t.execOps }
        d.count++; d.last = at
        if (!d.first) d.first = at
        if (depth > d.maxDepth) d.maxDepth = depth
        if (num === OP_CHECKSIG && !t.checksigAt) t.checksigAt = at // the OP_PUSH_TX gadget's checksig
      }
      if (t.checksigAt && depth > t.postChecksigPeak) t.postChecksigPeak = depth
    }
    if (depth > t.peakStack) {
      t.peakStack = depth
      let remaining = depth
      if (phase === 'lock') { remaining = 0; for (const it of items) if (witness.has(it)) remaining++ }
      t.peakAt = { phase, pc: s.pc, opcode: name, executedOps: t.execOps, witnessItems: remaining, workingItems: depth - remaining, altstackItems: vm.altstack.length, largestItems: topSizes(vm, 6) }
    }
    const bytes = stackBytes(vm)
    if (bytes > t.peakStackBytes) {
      t.peakStackBytes = bytes
      t.peakBytesAt = { phase, pc: s.pc, opcode: name, executedOps: t.execOps, items: depth, largestItems: topSizes(vm, 8) }
    }
  }
  return t
}

// Cross-check: hook the Stack class's own mutators for one verify (restored afterwards), sampling
// after every push / splice / write so a stack growth inside an opcode cannot be missed.
function withStackTrace(vm, t, fn) {
  const proto = Object.getPrototypeOf(vm.stack)
  const names = ['push', 'splice', 'write'], orig = {}
  const hook = () => {
    const depth = vm.stack.length + vm.altstack.length
    if (depth > t.truePeakStack) t.truePeakStack = depth
    const bytes = stackBytes(vm)
    if (bytes > t.truePeakStackBytes) t.truePeakStackBytes = bytes
  }
  for (const n of names) {
    orig[n] = proto[n]
    proto[n] = function () { const r = orig[n].apply(this, arguments); hook(); return r }
  }
  try { return fn() } finally { for (const n of names) proto[n] = orig[n] }
}

// Same UTXO boundary as harness.js verify(): roundtrip serialize, duplicate-input check, parent map
// supplies the spent outputs, one fresh Interpreter per input, overspend check.
function measureTx(tx, parents, flags, instrumented) {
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
    const base = { input: i, lockBytes: o.script.toBuffer().length, unlockBytes: input.script.toBuffer().length, unlockChunks: input.script.chunks.length }
    let ok
    if (!instrumented) {
      ok = vm.verify(input.script, o.script, tx, i, flags, new bsv.crypto.BN(o.satoshis))
      inputs.push({ ...base, ok, error: ok ? null : vm.errstr, finalItems: vm.stack.length })
    } else {
      const t = instrument(vm, input.script, o.script)
      ok = withStackTrace(vm, t, () => vm.verify(input.script, o.script, tx, i, flags, new bsv.crypto.BN(o.satoshis)))
      inputs.push({ ...base, ...t, ok, error: ok ? null : vm.errstr, finalItems: vm.stack.length })
    }
    if (!ok) return { success: false, error: vm.errstr, input: i, inputs }
  }
  if (tx.outputs.reduce((n, o) => n + o.satoshis, 0) > incoming) return { success: false, error: 'overspend', inputs }
  return { success: true, inputs }
}

// ---- VM limit probe: where does THIS interpreter enforce the 1000-item limit? -------------------
// evaluate() tests stack.length + altstack.length > 1000 only after the whole script has run
// (@scrypt-inc/bsv dist/main.js L8204), whereas bitcoind's EvalScript, which it is translated from,
// tests it after every opcode. The probes make the difference explicit.
function limitProbe(label, nPush, nDrop) {
  // lock = nPush x OP_0, nDrop x OP_DROP, OP_1  (final stack = 1 + (nPush - nDrop) items)
  const spk = bsv.Script.fromBuffer(Buffer.concat([Buffer.alloc(nPush, 0x00), Buffer.alloc(nDrop, 0x75), Buffer.from([0x51])]))
  const empty = bsv.Script.empty()
  const vm = new bsv.Script.Interpreter()
  const t = instrument(vm, empty, spk)
  const ok = withStackTrace(vm, t, () => vm.verify(empty, spk, new bsv.Transaction(), 0, RULE_FLAGS, new bsv.crypto.BN(0)))
  return { label, lockOps: spk.chunks.length, observedPeakItems: t.peakStack, finalItems: vm.stack.length, acceptedAtRuleFlags: ok, error: ok ? null : vm.errstr }
}

// ---- cases -------------------------------------------------------------------------------------------
const failures = []
function check(cond, msg) { if (!cond) failures.push(msg) }

function suiteEvidence(file) { try { return JSON.parse(fs.readFileSync(path.join(__dirname, 'evidence', file), 'utf8')) } catch (e) { return null } }
const lockEv = suiteEvidence('lock-vectors.json')
const pairEv = suiteEvidence('pair-vectors.json')
const pairTxBytes = id => { const v = pairEv && pairEv.vectors.find(v => v.id === id); return v ? v.txBytes : undefined }

const cases = []
function measureCase(spec) {
  const txBytes = spec.tx.toBuffer().length
  const rule = measureTx(spec.tx, spec.parents, RULE_FLAGS, true)
  const policy = measureTx(spec.tx, spec.parents, POLICY_FLAGS, false)
  const pi = spec.protected
  const per = f => pi.map(i => f(rule.inputs[i]))
  const maxOf = f => Math.max(...per(f))
  const c = {
    case: `${spec.contract}.${spec.method}.${spec.id}${spec.variant ? '+' + spec.variant : ''}`,
    contract: spec.contract, method: spec.method, vector: spec.id, variant: spec.variant || null,
    label: spec.label, shape: spec.shape,
    txBytes, inputs: spec.tx.inputs.length, outputs: spec.tx.outputs.length, protectedInputs: pi,
    lockBytes: per(x => x.lockBytes), unlockBytes: per(x => x.unlockBytes), unlockChunks: per(x => x.unlockChunks),
    ops: per(x => x.ops), execOps: per(x => x.execOps), sha256Ops: per(x => x.sha256Ops),
    txOpsAllInputs: rule.inputs.reduce((n, x) => n + (x.ops || 0), 0),
    peakStackItems: per(x => x.peakStack), peakStackBytes: per(x => x.peakStackBytes),
    tracePeakStackItems: per(x => x.truePeakStack), tracePeakStackBytes: per(x => x.truePeakStackBytes),
    intraOpTransientBytes: per(x => x.truePeakStackBytes - x.peakStackBytes),
    txPeakStackItems: maxOf(x => x.peakStack), txPeakStackBytes: maxOf(x => x.peakStackBytes),
    postGadgetPeakItems: maxOf(x => x.postChecksigPeak),
    headroomToThreshold: GO_THRESHOLD - maxOf(x => x.peakStack), headroomToLimit: STACK_LIMIT - maxOf(x => x.peakStack),
    rule: { flags: RULE_FLAGS, result: rule.success ? 'pass' : 'fail', error: rule.success ? null : rule.error },
    policy: { flags: POLICY_FLAGS, result: policy.success ? 'pass' : 'fail', error: policy.success ? null : policy.error },
    peakAt: per(x => x.peakAt), peakBytesAt: per(x => x.peakBytesAt),
    pushTxGadget: per(x => (x.checksigAt ? { checksigAt: x.checksigAt, peakAfterGadget: x.postChecksigPeak, finalItems: x.finalItems } : null)),
    suiteEvidenceTxBytes: spec.suiteTxBytes == null ? null : spec.suiteTxBytes,
  }
  if (spec.canonical) c.opDepth = per(x => x.opDepth)

  // expectations
  check(rule.success === spec.expect.rule, `${c.case}: rule flags ${RULE_FLAGS} expected ${spec.expect.rule ? 'accept' : 'reject'}, got ${rule.success ? 'accept' : rule.error}`)
  check(policy.success === spec.expect.policy, `${c.case}: policy flags ${POLICY_FLAGS} expected ${spec.expect.policy ? 'accept' : 'reject'}, got ${policy.success ? 'accept' : policy.error}`)
  if (!spec.expect.policy) check(policy.error === spec.expect.policyError, `${c.case}: policy error expected ${spec.expect.policyError}, got ${policy.error}`)
  for (const i of pi) {
    const x = rule.inputs[i]
    check(x.peakStack === x.truePeakStack, `${c.case} input ${i}: step-callback peak ${x.peakStack} != stack-trace peak ${x.truePeakStack}`)
    check(x.peakStackBytes <= x.truePeakStackBytes, `${c.case} input ${i}: step-callback peak bytes ${x.peakStackBytes} > stack-trace peak bytes ${x.truePeakStackBytes}`)
  }
  if (spec.suiteTxBytes != null) check(spec.suiteTxBytes === txBytes, `${c.case}: tx bytes ${txBytes} != suite evidence ${spec.suiteTxBytes}`)
  cases.push(c)
  console.log('CASE ' + JSON.stringify(c))
  return c
}

const SPONSORED_PAIR = '2 protected inputs (role 0 origin, role 1 companion) + sponsor P2PKH input / 3 outputs / fee 500'
const ACCEPT = { rule: true, policy: true }
const SURPLUS = { rule: true, policy: false, policyError: 'SCRIPT_ERR_CLEANSTACK' }

measureCase({
  contract: 'QpsLock', method: 'migrate', id: 'P1', label: 'authorized PQ migration to fresh committed key K1',
  shape: '1 protected input (single owner role) / 1 output, 1000 sats in and out, zero fee',
  tx: LOCK.p1.tx, parents: [LOCK.box], protected: [0], expect: ACCEPT, canonical: true,
  suiteTxBytes: lockEv ? lockEv.txBytes : undefined,
})
measureCase({
  contract: 'QpsLock', method: 'migrate', id: 'N11', variant: 'surplus-prepend', label: 'genuine surplus item ACCEPTED at rule era (disclosed CLEANSTACK residual)',
  shape: 'P1 + one surplus push prepended at the stack bottom', tx: LOCK.tx11, parents: [LOCK.box], protected: [0], expect: SURPLUS,
})
const P = PAIR
const PAIR_POSITIVES = [
  ['P1', 'deposit sponsored 3-in/3-out fee=500 rotate K0->K1 (consume slot0)', P.dep, [1], '1 protected input (role 0, box genesis) + inscription P2PKH + sponsor P2PKH input / 3 outputs / fee 500'],
  ['P2', 'seal sponsored rotate K1->K2 (consume slot1)', P.seal, [0, 1], SPONSORED_PAIR],
  ['P3', 'transfer sponsored rotate K2->K3 (phase stays 2, consume slot2)', P.xfer, [0, 1], SPONSORED_PAIR],
  ['P4', 'open sponsored rotate K3->K4 (phase 2->3, consume slot3)', P.open, [0, 1], SPONSORED_PAIR],
  ['P5', 'withdraw sponsored -> 2x P2PKH(exitHash) disclosed exit (registry exempt)', P.wd, [0, 1], SPONSORED_PAIR],
  ['P6', 'deposit UNSPONSORED 2-in/2-out zero fee (consume slot0)', P.depB, [1], '1 protected input (role 0, box genesis) + inscription P2PKH input / 2 outputs / zero fee'],
  ['P7', 'seal UNSPONSORED 2-in/2-out zero fee (consume slot1)', P.sealB, [0, 1], '2 protected inputs (role 0 origin, role 1 companion) / 2 outputs / zero fee'],
]
for (const [id, label, r, prot, shape] of PAIR_POSITIVES) {
  measureCase({ contract: 'QpsPair', method: 'move', id, label, shape, tx: r.tx, parents: r.parents, protected: prot, expect: ACCEPT, canonical: id === 'P3', suiteTxBytes: pairTxBytes(id) })
}
measureCase({
  contract: 'QpsPair', method: 'move', id: 'N25', variant: 'surplus-prepend', label: 'genuine surplus item PREPENDED accepted at rule era (disclosed CLEANSTACK residual)',
  shape: 'P3 shape + one surplus push prepended at the stack bottom of input 0', tx: P.surplus.tx, parents: P.surplus.parents, protected: [0, 1], expect: SURPLUS,
})

// ---- verdict ------------------------------------------------------------------------------------------------
const positives = cases.filter(c => !c.variant)
const lockCases = positives.filter(c => c.contract === 'QpsLock'), pairCases = positives.filter(c => c.contract === 'QpsPair')
const lockMax = Math.max(...lockCases.flatMap(c => c.peakStackItems))
const pairMax = Math.max(...pairCases.flatMap(c => c.peakStackItems))
const pairPostGadget = Math.max(...pairCases.flatMap(c => c.postGadgetPeakItems))
const verdict = pairMax <= GO_THRESHOLD ? 'GO' : 'NO-GO'
console.log(`GO/NO-GO two-role QpsPair.move peak stack ${pairMax}/${STACK_LIMIT} items per input (max over both protected inputs of P1-P7) vs G2.md section 8 threshold ${GO_THRESHOLD} -> ${verdict} (headroom ${GO_THRESHOLD - pairMax} to threshold, ${STACK_LIMIT - pairMax} to limit) | post-gadget peak ${pairPostGadget} | single-role QpsLock.migrate re-measured ${lockMax} (research bench.json: 850)`)

// Arithmetic projections from the measured decomposition — NOT re-measurements. At the item peak
// every witness push is still on the stack (peakAt.witnessItems == unlockChunks) and the peak sits
// in the OP_PUSH_TX gadget, so removing k witness pushes lowers the peak by exactly k as long as
// the gadget is left unchanged. Each needs a recompiled contract and a re-run before use.
const canonicalPair = pairCases.find(c => c.vector === 'P3'), canonicalLock = lockCases[0]
const allWitnessAtPeak = c => c.peakAt.every((p, k) => p.phase === 'lock' && p.witnessItems === c.unlockChunks[k])
check(allWitnessAtPeak(canonicalPair) && allWitnessAtPeak(canonicalLock), 'projection precondition: every witness push is still on the stack at the item peak')
const project = c => ({
  measuredPeakItems: c.txPeakStackItems,
  pqPkAsOneBytesPush: c.txPeakStackItems - 511, // 512 pushes -> 1 (lock unchanged; tx -512 B per input)
  pqSigAndPqPkAsTwoBytesPushes: c.txPeakStackItems - 766, // 768 pushes -> 2
  pqPkMovedIntoLock: c.txPeakStackItems - 512, // G2.md section 8 fallback: lock +512 x 33 = +16896 B per output
})
const projections = {
  note: 'ARITHMETIC PROJECTIONS from the measured peak = witness pushes + gadget working items; not re-measured, not compiled. Valid while the OP_PUSH_TX gadget is unchanged and all witness pushes precede it.',
  qpsPair: project(canonicalPair), qpsLock: project(canonicalLock),
}
console.log('PROJECTION ' + JSON.stringify(projections))

// ---- evidence ------------------------------------------------------------------------------------------------
const nm = path.join(__dirname, '..', 'node_modules')
const ver = n => JSON.parse(fs.readFileSync(path.join(nm, n, 'package.json'), 'utf8')).version
const vmFile = path.join(nm, '@scrypt-inc', 'bsv', 'dist', 'main.js')
const probes = [
  limitProbe('transient 1100 items then back to one item', 1100, 1100),
  limitProbe('final stack exactly 1000 items', 999, 0),
  limitProbe('final stack 1001 items', 1000, 0),
]
for (const p of probes) console.log('VM_LIMIT ' + JSON.stringify(p))
check(probes[0].observedPeakItems === 1100 && probes[0].finalItems === 1, 'probe 0 shape')
check(probes[1].finalItems === 1000, 'probe 1 shape')
check(probes[2].finalItems === 1001, 'probe 2 shape')

const evidence = {
  suite: 'QPS2 (BoxSV #42 / G2 contract task 2a) peak-stack measurement — LOCAL Script VM only',
  generatedBy: 'node measure-stack.js (offline)',
  environment: { node: process.version, bsv: ver('@scrypt-inc/bsv'), scryptlib: ver('scryptlib'), 'scrypt-ts': ver('scrypt-ts'), vmFileMd5: crypto.createHash('md5').update(fs.readFileSync(vmFile)).digest('hex') },
  vmLimits: {
    stackPlusAltstackItems: STACK_LIMIT,
    MAX_SCRIPT_SIZE: bsv.Script.Interpreter.MAX_SCRIPT_SIZE,
    MAX_OPCODE_COUNT: bsv.Script.Interpreter.MAX_OPCODE_COUNT,
    MAX_SCRIPT_ELEMENT_SIZE: bsv.Script.Interpreter.MAX_SCRIPT_ELEMENT_SIZE,
    note: 'This JS interpreter checks stack+altstack > 1000 only on the stack left AFTER each script (unlock, then lock) has fully run (dist/main.js L8204), not after every opcode. See vmLimitProbe: a lock that transiently holds 1100 items and ends with one is ACCEPTED locally. "Pass at rule flags" therefore does not prove consensus stack compliance; the measured peak is the only local evidence.',
  },
  vmLimitProbe: probes,
  flags: { rule: RULE_FLAGS, policy: POLICY_FLAGS },
  method: 'bench.js instrumentedVerify step callback sampled after every opcode (peakStackItems / peakStackBytes), cross-checked by wrapping the Stack prototype push/splice/write for the same verify (tracePeak*): item peaks must be equal; the byte trace is >= because of the intra-OP_CAT transient',
  thresholds: { goNoGo: GO_THRESHOLD, stackLimit: STACK_LIMIT },
  cases,
  projections,
  verdict: {
    twoRoleQpsPair: verdict, pairPeakStackItems: pairMax, singleRoleQpsLockPeakStackItems: lockMax,
    headroomToThreshold: GO_THRESHOLD - pairMax, headroomToLimit: STACK_LIMIT - pairMax,
    pairPeakComposition: canonicalPair.peakAt.map((p, k) => ({ input: canonicalPair.protectedInputs[k], witnessPushes: p.witnessItems, gadgetWorkingItems: p.workingItems, peakInsidePushTxGadget: p.phase === 'lock' && p.executedOps <= canonicalPair.pushTxGadget[k].checksigAt.exec })),
    pairPostGadgetPeakItems: pairPostGadget,
    postGadgetDepthBudgetToThreshold: GO_THRESHOLD - pairPostGadget,
    postGadgetDepthBudgetToLimit: STACK_LIMIT - pairPostGadget,
    note: 'The item peak sits inside the compiler OP_PUSH_TX gadget with every witness push still on the stack. Logic added AFTER the gadget (state, registry, output rebuild) can deepen the post-gadget phase up to pairPeakStackItems before it becomes the new peak, and up to the threshold / limit beyond that (postGadgetDepthBudget*).',
  },
}
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(EVIDENCE_FILE, JSON.stringify(evidence, null, 2) + '\n')
console.log(failures.length ? 'MEASURE FAIL' : 'MEASURE PASS')
for (const f of failures) console.log('FAIL ' + f)
process.exit(failures.length ? 1 : 0)
