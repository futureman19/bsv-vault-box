'use strict'
// QPS-01 QpsPair vectors — v6 CONSUME-ONCE successor registry over WHOLE 64-byte
// ownerCommits with CURRENT+TARGET consumption, per-half hygiene (Kimi R3
// finding 1: v3 target-only consumption allowed genesis-owner reactivation/reuse),
// UNCONDITIONAL in-Script current-half distinctness c0!=c1 (Kimi R6 finding 1:
// an accepted K||K current commit let one Lamport key sign two distinct role messages),
// and the v6 LAST-SLOT LIVENESS rule (Codex R7 finding 1 / manager probe: an action-2
// sealed transfer must preserve at least one GENUINELY USABLE opening successor after
// per-half cleanup — nonzero-but-partially-cleaned and duplicate remaining commits do
// not count; N32 family + N33/N33-ctrl + N34 below).
// REAL sponsored ordinalPair shape (3-in/3-out + change) and
// unsponsored 2-in/2-out zero-fee shape. LOCAL ONLY, serialized real Script VM,
// post-Chronicle RULE ERA (853638), version-2 txs, roundtrip + parent-map UTXO
// boundary. Disposable deterministic scalars; NEVER FUND. No network/broadcast.
// Per-action one-time-key rotation: every protected continuation spends a FRESH
// per-role Lamport key pair AND targets a pre-committed WHOLE commit occurring
// EXACTLY once (slot emptied, commitSetRoot recomputed). Blocks prior-commit
// reactivation AND partial-role (per-half) rotation. Withdrawal (action 4) is a
// disclosed P2PKH exit, exempt from the registry. Sponsor grammar UNCHANGED.
// Evidence: evidence/pair-vectors.json
const fs = require('fs')
const path = require('path')
const { makeHarness, key, sha256, hash256, output, add, pay, seed, prevouts, outpoint } = require('./harness')
const H = makeHarness('artifacts/qps/QpsPair.json')
const { bsv, S } = H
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

// ---- ledger (second-spend detection across txs) ----
const spent = new Set()
function ledgerSpend(r) {
  const refs = r.tx.inputs.map(i => i.prevTxId.toString('hex') + ':' + i.outputIndex)
  const dbl = refs.find(x => spent.has(x))
  if (dbl) return { success: false, error: 'ledger second-spend ' + dbl }
  if (r.result.success) refs.forEach(x => spent.add(x))
  return r.result
}

const vectors = []
function record(id, label, expect, r, extra) {
  const ok = expect === 'accept' ? r.result.success === true : r.result.success === false
  // Kimi R3 finding 3: ACTUAL local fee = sum(input satoshis) - sum(output satoshis)
  let actualFeeSats = null
  try { actualFeeSats = r.tx.inputs.reduce((a, i) => a + i.output.satoshis, 0) - r.tx.outputs.reduce((a, o) => a + o.satoshis, 0) } catch (e) { /* leave null */ }
  const v = { id, label, expect, success: r.result.success, error: r.result.error || null, ok, actualFeeSats, ...(extra || {}) }
  vectors.push(v)
  console.log((ok ? 'PASS' : 'FAIL') + ' ' + id + ' ' + label + ' -> ' + (r.result.success ? 'accept' : 'reject ' + (r.result.error || '')))
  return ok
}

// ================= Chain A: sponsored full lifecycle (consume-once registry) =================
const inscA = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '11')
const K = [freshGen(), freshGen(), freshGen(), freshGen(), freshGen()]
const commits = K.map(commitOf)
const slots0 = [commits[1], commits[2], commits[3], commits[4]]
const originA = outpoint(inscA, 0)
const boxA = seed(new H.C(originA, 0n, commits[0], regRoot(slots0)).lockingScript, '22')
const baseA = { origin: originA, inscriptionTx: inscA, boxGenesisTx: boxA, sponsored: true }

const dep = spend({ ...baseA, kind: 'deposit', phase: 0n, commit: commits[0], action: 0n, keys: K[0], nextKeys: K[1], slots: slots0 })
let allOK = record('P1', 'deposit sponsored 3-in/3-out fee=500 rotate K0->K1 (consume slot0)', 'accept', dep, { txBytes: dep.sizes.txBytes, fee: 500 })
ledgerSpend(dep)
const slots1 = consume(slots0, commits[1]).newSlots
const seal = spend({ ...baseA, kind: 'pair', sourceTx: dep.tx, phase: 1n, commit: commits[1], action: 1n, keys: K[1], nextKeys: K[2], slots: slots1 })
allOK = record('P2', 'seal sponsored rotate K1->K2 (consume slot1)', 'accept', seal, { txBytes: seal.sizes.txBytes }) && allOK
ledgerSpend(seal)
const slots2 = consume(slots1, commits[2]).newSlots
const xfer = spend({ ...baseA, kind: 'pair', sourceTx: seal.tx, phase: 2n, commit: commits[2], action: 2n, keys: K[2], nextKeys: K[3], slots: slots2 })
allOK = record('P3', 'transfer sponsored rotate K2->K3 (phase stays 2, consume slot2)', 'accept', xfer, { txBytes: xfer.sizes.txBytes }) && allOK
ledgerSpend(xfer)
const slots3 = consume(slots2, commits[3]).newSlots
const open = spend({ ...baseA, kind: 'pair', sourceTx: xfer.tx, phase: 2n, commit: commits[3], action: 3n, keys: K[3], nextKeys: K[4], slots: slots3 })
allOK = record('P4', 'open sponsored rotate K3->K4 (phase 2->3, consume slot3)', 'accept', open, { txBytes: open.sizes.txBytes }) && allOK
ledgerSpend(open)
const slots4 = consume(slots3, commits[4]).newSlots
const wd = spend({ ...baseA, kind: 'pair', sourceTx: open.tx, phase: 3n, commit: commits[4], action: 4n, keys: K[4], nextKeys: freshGen(), slots: slots4 })
allOK = record('P5', 'withdraw sponsored -> 2x P2PKH(exitHash) disclosed exit (registry exempt)', 'accept', wd, { txBytes: wd.sizes.txBytes }) && allOK
ledgerSpend(wd)

// continuity: template codePart identical across a REAL state rotation; origin
// (collectible identity) preserved; only the @state suffix (phase/ownerCommit/commitSetRoot) rotates.
{
  const g0 = new H.C(originA, 0n, commits[0], regRoot(slots0))
  const succ = g0.getNewStateScript({ phase: 1n, ownerCommit: commits[1], commitSetRoot: consume(slots0, commits[1]).newRoot })
  const si = H.C.fromHex(succ.toHex())
  const sameTemplate = g0.codePart.toHex() === si.codePart.toHex()
  const sameOrigin = g0.ctorArgs().find(a => a.name === 'origin').value === si.ctorArgs().find(a => a.name === 'origin').value
  const rotated = String(si.ownerCommit) === commits[1] && si.phase === 1n && String(si.commitSetRoot) === consume(slots0, commits[1]).newRoot
  const ok = sameTemplate && sameOrigin && rotated
  vectors.push({ id: 'C1', label: 'template codePart + origin immutable across rotation; state rotates to fresh commit + consumed root', ok, sameTemplate, sameOrigin, rotated })
  console.log((ok ? 'PASS' : 'FAIL') + ' C1 template/origin immutable, state rotates (owner+root)')
  allOK = ok && allOK
}

// ================= Chain B: unsponsored zero-fee =================
const inscB = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '13')
const KB = [freshGen(), freshGen(), freshGen(), freshGen(), freshGen()]
const commitsB = KB.map(commitOf)
const slots0B = [commitsB[1], commitsB[2], commitsB[3], commitsB[4]]
const originB = outpoint(inscB, 0)
const boxB = seed(new H.C(originB, 0n, commitsB[0], regRoot(slots0B)).lockingScript, '24')
const baseB = { origin: originB, inscriptionTx: inscB, boxGenesisTx: boxB, sponsored: false }
const depB = spend({ ...baseB, kind: 'deposit', phase: 0n, commit: commitsB[0], action: 0n, keys: KB[0], nextKeys: KB[1], slots: slots0B })
allOK = record('P6', 'deposit UNSPONSORED 2-in/2-out zero fee (consume slot0)', 'accept', depB, { txBytes: depB.sizes.txBytes, fee: 0 }) && allOK
const slots1B = consume(slots0B, commitsB[1]).newSlots
const sealB = spend({ ...baseB, kind: 'pair', sourceTx: depB.tx, phase: 1n, commit: commitsB[1], action: 1n, keys: KB[1], nextKeys: KB[2], slots: slots1B })
allOK = record('P7', 'seal UNSPONSORED 2-in/2-out zero fee (consume slot1)', 'accept', sealB, { txBytes: sealB.sizes.txBytes }) && allOK

// ================= Negatives: sponsor / grammar / binding (UNCHANGED) =================
function neg(id, label, cfg) { return record(id, label, 'reject', spend(cfg)) }
const sealedState = { ...baseA, kind: 'pair', sourceTx: seal.tx, phase: 2n, commit: commits[2], keys: K[2], nextKeys: K[3], slots: slots2 }

allOK = neg('N1', 'legacy ECDSA owner sig alone cannot move pair', { ...sealedState, action: 2n, tamper: { ecdsaAlone: true } }) && allOK
allOK = neg('N2', 'role-key swap (companion key on origin role)', { ...sealedState, action: 2n, tamper: { swapRoleKey: true } }) && allOK
allOK = neg('N3', 'transfer with NO rotation (recipientCommit==current, consumed slot)', { ...sealedState, action: 2n, tamper: { noRotation: true } }) && allOK
allOK = neg('N4', 'sponsor fee > 10000 (fee=10001)', { ...sealedState, action: 2n, fee: 10001 }) && allOK
allOK = neg('N5', 'sponsor change diverted to attacker', { ...sealedState, action: 2n, tamper: { changeToAttacker: true } }) && allOK
allOK = neg('N6', 'funding value witness mismatch (fundingTxid)', { ...sealedState, action: 2n, tamper: { fundingValueWitness: true } }) && allOK
allOK = neg('N7', 'non-canonical funding scriptSig (109B) -> prefix bounds', { ...sealedState, action: 2n, tamper: { padFunding: true } }) && allOK
allOK = neg('N8', 'pair input order swapped -> ordered provenance', { ...sealedState, action: 2n, tamper: { swapOrder: true } }) && allOK
allOK = neg('N9', 'wrong-phase action (withdraw at phase 2)', { ...sealedState, action: 4n }) && allOK
allOK = neg('N10', 'post-sign extra output -> binding SCRIPT_ERR_VERIFY (Kimi R5 finding 3: label corrected from NULLFAIL)', { ...sealedState, action: 2n, tamper: { extraOutput: true } }) && allOK
// N11 — non-minimal push: ACCEPTED at post-Chronicle RULE era (MINIMALDATA removed).
// Disclosed push-level residual; value-level canonicality + sighash binding still hold.
allOK = record('N11', 'non-minimal push ACCEPTED at rule era (disclosed residual)', 'accept', spend({ ...sealedState, action: 2n, tamper: { nonMinimal: true } })) && allOK
{
  const r = spend({ ...sealedState, action: 2n, tamper: { nonMinimal: true } })
  const pr = H.policyVerify(r.tx, r.parents)
  const ok = pr.success === false
  vectors.push({ id: 'N11-policy', label: 'LABELED wallet-policy gate REJECTS non-minimal push (NOT consensus)', expect: 'reject', success: pr.success, error: pr.error || null, ok })
  console.log((ok ? 'PASS' : 'FAIL') + ' N11-policy wallet-policy gate -> ' + (pr.success ? 'accept' : 'reject ' + (pr.error || '')))
  allOK = ok && allOK
}
allOK = neg('N12', 'sighash scope FIRST-byte 41->01 (re-signed PQ) -> rejected at Push-TX preimage binding (scope assert downstream)', { ...sealedState, action: 2n, tamper: { scopeTamper: true } }) && allOK
allOK = neg('N13', 'covenant sponsorSig ARGUMENT byte flipped -> sponsor checkSig assert fails (direct)', { ...sealedState, action: 2n, tamper: { covenantSponsorSigTamper: true } }) && allOK
allOK = neg('N14', 'sponsor substituted but change still to original sponsor', { ...sealedState, action: 2n, tamper: { sponsorSubstitute: true } }) && allOK
allOK = neg('N15', 'prior-owner K2 cannot spend K3-rotated successor', { ...baseA, kind: 'pair', sourceTx: xfer.tx, phase: 2n, commit: commits[3], action: 3n, keys: K[3], nextKeys: K[4], slots: slots3, staleKeys: K[2], tamper: { staleOwner: true } }) && allOK
{
  const again = spend({ ...sealedState, action: 2n })
  const lr = ledgerSpend(again)
  const ok = lr.success === false
  vectors.push({ id: 'N16', label: 'ledger second-spend of sealed pair rejected', expect: 'reject', success: lr.success, error: lr.error || null, ok })
  console.log((ok ? 'PASS' : 'FAIL') + ' N16 ledger second-spend -> ' + (lr.error || 'accept'))
  allOK = ok && allOK
}
{
  const boxBig = seed(new H.C(originA, 0n, commits[0], regRoot(slots0)).lockingScript, '26', 1000)
  const r = spend({ ...baseA, boxGenesisTx: boxBig, kind: 'deposit', phase: 0n, commit: commits[0], action: 0n, keys: K[0], nextKeys: K[1], slots: slots0 })
  allOK = record('N17', 'principal value != 1 sat rejected', 'reject', r) && allOK
}

// ==== Negatives: v3/v4 CONSUME-ONCE registry (Kimi R2 finding 2 + R3 finding 1) ====
// N18 — reactivation: target an ALREADY-CONSUMED whole commit (K1 consumed at deposit).
allOK = neg('N18', 'reactivation to consumed commit K1 (slot emptied) rejected', { ...sealedState, action: 2n, nextKeys: K[1] }) && allOK
// N19 — duplicate slot: registry commits the SAME whole commit twice -> occurrences==2.
{
  const dupSlots0 = [commits[1], commits[1], commits[2], commits[3]]
  const boxDup = seed(new H.C(originA, 0n, commits[0], regRoot(dupSlots0)).lockingScript, '27')
  const r = spend({ ...baseA, boxGenesisTx: boxDup, kind: 'deposit', phase: 0n, commit: commits[0], action: 0n, keys: K[0], nextKeys: K[1], slots: dupSlots0 })
  allOK = record('N19', 'duplicate slot (target commit occurs twice) rejected', 'reject', r) && allOK
}
// N20 — empty target slot (recipientCommit == 64 zero bytes).
allOK = neg('N20', 'empty target commit (64 zero bytes) rejected', { ...sealedState, action: 2n, tamper: { emptyTarget: true } }) && allOK
// N21 — PARTIAL-ROLE rotation: mix origin half of recipient + companion half of current
// (the v2 whole-commit inequality alone allowed this; v3 registry rejects it).
allOK = neg('N21', 'partial-role rotation (mixed origin/companion halves) rejected', { ...sealedState, action: 2n, tamper: { partialRole: true } }) && allOK
// N22 — slot length != 64 (value-level canonicality).
allOK = neg('N22', 'slot 63 bytes rejected (length check)', { ...sealedState, action: 2n, tamper: { shortSlot: true } }) && allOK
// N23 — registry root mismatch (reordered slots, same multiset).
allOK = neg('N23', 'registry root mismatch (reordered slots) rejected', { ...sealedState, action: 2n, tamper: { reorderSlots: true } }) && allOK
allOK = neg('N24', 'funding input P2PKH scriptSig byte flipped -> funding input validation fails', { ...sealedState, action: 2n, tamper: { sponsorSigTamper: true } }) && allOK
// N25 — GENUINE surplus stack item PREPENDED at the stack bottom (ABI decode intact).
// Post-Chronicle CLEANSTACK is OFF at the rule era => ACCEPTED (disclosed txid-malleability
// residual; authorization stays bound to the decoded values). The LABELED wallet-policy
// gate (CLEANSTACK on) must REJECT. (Kimi R3 finding 2: genuine surplus evidence, not an
// ABI-shape failure like N24's appended item.)
{
  const r = spend({ ...sealedState, action: 2n, tamper: { surplusPrepend: true } })
  allOK = record('N25', 'genuine surplus item PREPENDED accepted at rule era (disclosed CLEANSTACK residual)', 'accept', r) && allOK
  const pr = H.policyVerify(r.tx, r.parents)
  const ok = pr.success === false
  vectors.push({ id: 'N25-policy', label: 'LABELED wallet-policy gate REJECTS surplus (CLEANSTACK, NOT consensus)', expect: 'reject', success: pr.success, error: pr.error || null, ok })
  console.log((ok ? 'PASS' : 'FAIL') + ' N25-policy wallet-policy gate -> ' + (pr.success ? 'accept' : 'reject ' + (pr.error || '')))
  allOK = ok && allOK
}

// ==== Kimi R3 finding 1: genesis-owner reactivation/reuse (current+target consumption) ====
// Adversarial fixture: the genesis owner commit K0 is ALSO committed as a future registry
// slot. v3 emptied only the target, so K0->K1->K0 (reactivation) then K0 reuse on a second
// distinct message succeeded. v4 empties BOTH the target AND every registry half matching
// the current owner: after K0->K1 the K0 slot is consumed, reactivation fails occ==1, and
// K0 can never authorize a second message (prior-owner rejection).
const gSlotsP = [commits[0], commits[1], commits[2], commits[3]]
const boxG = seed(new H.C(originA, 0n, commits[0], regRoot(gSlotsP)).lockingScript, '29')
const baseG = { ...baseA, boxGenesisTx: boxG }
// step 1: deposit K0 -> K1 (legit; consumes current K0 halves AND target K1)
const gDep = spend({ ...baseG, kind: 'deposit', phase: 0n, commit: commits[0], action: 0n, keys: K[0], nextKeys: K[1], slots: gSlotsP })
allOK = record('N26a', 'genesis K0->K1 deposit authorized (current K0 + target K1 both consumed)', 'accept', gDep) && allOK
// step 2: seal K1 -> K0 reactivation, witnessing the ACTUAL consumed registry (K0 slot empty)
const gSlotsP1 = consume(gSlotsP, commits[1], commits[0]).newSlots
allOK = neg('N26b', 'reactivation K1->K0 rejected (genesis K0 slot consumed, occ==0)', { ...baseG, kind: 'pair', sourceTx: gDep.tx, phase: 1n, commit: commits[1], action: 1n, keys: K[1], nextKeys: K[0], slots: gSlotsP1 }) && allOK
// step 3: K0 reuse on a second DISTINCT message (fee 600 vs 500, target K2): after the
// valid rotation the owner is K1, so K0's Lamport key fails the commitment (prior owner).
{
  const r = spend({ ...baseG, kind: 'pair', sourceTx: gDep.tx, phase: 1n, commit: commits[1], action: 1n, keys: K[1], nextKeys: K[2], slots: gSlotsP1, staleKeys: K[0], tamper: { staleOwner: true }, fee: 600 })
  allOK = record('N26c', 'K0 reuse on second distinct message rejected (prior owner after rotation)', 'reject', r) && allOK
  const ok = messageM(gDep.pre) !== messageM(r.pre) && gDep.tx.id !== r.tx.id
  vectors.push({ id: 'N26-distinct', label: 'K0 authorizations bind distinct messages/txids', ok })
  console.log((ok ? 'PASS' : 'FAIL') + ' N26-distinct messages/txids')
  allOK = ok && allOK
}
// N27 — cross-half reuse: recipient origin half == current companion half (r0==c1).
// Whole-commit inequality alone (v2) allowed this; v4 per-half hygiene rejects it.
allOK = neg('N27', 'cross-half reuse (recipient origin half == current companion half) rejected', { ...sealedState, action: 2n, tamper: { crossHalf: true } }) && allOK
// N28 — legitimate no-current-entry path: the registry does NOT contain the current
// owner; consumption reduces to the target slot and the deposit is authorized.
{
  const KN = [freshGen(), freshGen()]
  const cN = KN.map(commitOf)
  const nSlotsP = [cN[1], commits[2], commits[3], commits[4]]
  const boxN = seed(new H.C(originA, 0n, cN[0], regRoot(nSlotsP)).lockingScript, '2b')
  const r = spend({ ...baseA, boxGenesisTx: boxN, kind: 'deposit', phase: 0n, commit: cN[0], action: 0n, keys: KN[0], nextKeys: KN[1], slots: nSlotsP })
  allOK = record('N28', 'legitimate no-current-entry deposit authorized (current owner absent from registry)', 'accept', r) && allOK
}

// ============ Kimi R4 finding 1 / Kimi R5 finding 1: version + network ISOLATED controls (pair) ============
// R5 correction: the previous N29/N30 fixtures used kind=deposit with phase1/action1/K1
// against the chain-A genesis box (current owner K0), a shape that REJECTS with the same
// EQUALVERIFY even on parent f4b0593 — not a valid isolated control. Rebuilt as the
// PROPER P1 deposit shape (phase 0, action 0, current K0', target K1', original slots)
// on a FRESH genesis box with FRESH Lamport keys (no key reuse vs chain A), so the ONLY
// difference from an accepted deposit is the tx version (N29) or the signing domain
// (N30). N29-ctrl is the same-shape version-2/correct-domain positive control.
// Parent-overlay differential (evidence/version-network-differential.json) records that
// the proper version-1 vector is ACCEPTED on f4b0593 (the R4 hole) and REJECTED here.
const inscV = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '31')
const KV = [freshGen(), freshGen(), freshGen(), freshGen(), freshGen()]
const commitsV = KV.map(commitOf)
const slotsV = [commitsV[1], commitsV[2], commitsV[3], commitsV[4]]
const originV = outpoint(inscV, 0)
const boxV = seed(new H.C(originV, 0n, commitsV[0], regRoot(slotsV)).lockingScript, '32')
const baseV = { origin: originV, inscriptionTx: inscV, boxGenesisTx: boxV, sponsored: true, kind: 'deposit', phase: 0n, commit: commitsV[0], action: 0n, keys: KV[0], nextKeys: KV[1], slots: slotsV }
{
  const rCtrl = spend({ ...baseV })
  allOK = record('N29-ctrl', 'same-shape version-2 correct-TESTNET-domain deposit ACCEPTED (positive control)', 'accept', rCtrl, { preimageVersion: parsePre(String(rCtrl.pre)).version }) && allOK
  const rV1 = spend({ ...baseV, version: 1 })
  allOK = record('N29', 'otherwise-valid VERSION-1 deposit (P1 shape, fresh matching Lamport) rejected by in-Script version assert', 'reject', rV1, { preimageVersion: parsePre(String(rV1.pre)).version }) && allOK
  const rNet = spend({ ...baseV, domain: DOMAIN_MAINNET })
  allOK = record('N30', 'otherwise-valid version-2 deposit with wrong-network (MAINNET-domain) Lamport rejected on TESTNET template', 'reject', rNet, { preimageVersion: parsePre(String(rNet.pre)).version }) && allOK
  // isolation assertions: the three txs are distinct; N29's preimage really carries
  // version 01000000 while control/N30 carry 02000000 — the controls differ from the
  // accepted deposit ONLY in the tested field.
  const iso = parsePre(String(rV1.pre)).version === '01000000' &&
    parsePre(String(rCtrl.pre)).version === '02000000' &&
    parsePre(String(rNet.pre)).version === '02000000' &&
    rCtrl.tx.id !== rV1.tx.id && rCtrl.tx.id !== rNet.tx.id && rV1.tx.id !== rNet.tx.id &&
    rCtrl.result.success === true
  vectors.push({ id: 'N29-isolation', label: 'version/network controls are otherwise-valid P1-shape deposits differing ONLY in version/domain (distinct txids; preimage versions asserted)', ok: iso })
  console.log((iso ? 'PASS' : 'FAIL') + ' N29-isolation proper P1-shape controls, isolated single-field differences')
  allOK = iso && allOK
}

// ============ Kimi R6 finding 1 (HIGH): identical CURRENT role commitments ============
// A directly-constructed phase-1 pair whose CURRENT ownerCommit has identical halves
// (K||K) is an ACCEPTED template state whose seal spends BOTH role inputs. Role 0 and
// role 1 then authenticate against the SAME Lamport secret array while signing two
// DISTINCT messages M (M binds the role via outputIndex), disclosing both secret
// preimages at their differing bit positions — the exact one-message-per-key violation
// Kimi R6 reproduced (txid f05bbe9b…, 117 differing bits). v5 asserts c0 != c1 IN-SCRIPT
// UNCONDITIONALLY, so this state is now rejected. N31 reproduces the attack shape and
// asserts rejection + same-secret/distinct-message observation; N31-ctrl is the same-shape
// distinct-current positive control (ACCEPTED), proving the direct phase-1 shape itself is
// valid and only the duplicate current halves are rejected.
const insc31 = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '61')
{
  const shared = freshGen()[0]                 // ONE Lamport key pair
  const dupCommit = shared.pkHash + shared.pkHash // K||K : identical current role halves
  const next31 = freshGen()
  const slots31 = [commitOf(next31), commitOf(freshGen()), commitOf(freshGen()), commitOf(freshGen())]
  const origin31 = outpoint(insc31, 0)
  const pairScript31 = new H.C(origin31, 1n, dupCommit, regRoot(slots31)).lockingScript
  const sourceTx31 = seed(pairScript31, '62'); sourceTx31.addOutput(output(pairScript31, 1))
  // observe per-role messages + shared-secret use (reproduces the reviewer probe)
  const obs = []
  const origSig = lamportSig
  lamportSig = function (pre, secrets, dom) {
    obs.push({ role: parsePre(String(pre)).outputIndex, message: messageM(String(pre), dom || DOMAIN), usedSharedSecrets: secrets === shared.secrets })
    return origSig(pre, secrets, dom)
  }
  let r31
  try {
    r31 = spend({ origin: origin31, inscriptionTx: insc31, sourceTx: sourceTx31, sponsored: true,
      kind: 'pair', phase: 1n, commit: dupCommit, action: 1n, keys: { 0: shared, 1: shared }, nextKeys: next31, slots: slots31 })
  } finally { lamportSig = origSig }
  allOK = record('N31', 'identical CURRENT role halves (ownerCommit=K||K) direct phase-1 seal -> rejected by in-Script c0!=c1', 'reject', r31, { txid: r31.tx.id }) && allOK
  const distinctMsgs = obs.length === 2 && obs[0].message !== obs[1].message
  const bothShared = obs.length === 2 && obs.every(o => o.usedSharedSecrets)
  const iso31 = distinctMsgs && bothShared && r31.result.success === false
  vectors.push({ id: 'N31-isolation', label: 'both role signatures used the SAME Lamport secret array on DISTINCT messages (reviewer R6 attack shape reproduced); identical-current-halves state rejected in-Script', ok: iso31, observations: obs, distinctMessages: distinctMsgs, bothSharedSecrets: bothShared, rejected: r31.result.success === false })
  console.log((iso31 ? 'PASS' : 'FAIL') + ' N31-isolation same-secret/distinct-message attack shape reproduced and rejected')
  allOK = iso31 && allOK
}
{
  // N31-ctrl — SAME direct phase-1 shape but DISTINCT current halves (c0 != c1): ACCEPTED.
  const KA = freshGen()                        // two distinct Lamport keys
  const ctrlCommit = commitOf(KA)              // KA[0].pkHash || KA[1].pkHash, distinct
  const nextC = freshGen()
  const slotsC = [commitOf(nextC), commitOf(freshGen()), commitOf(freshGen()), commitOf(freshGen())]
  const originC = outpoint(insc31, 0)
  const pairScriptC = new H.C(originC, 1n, ctrlCommit, regRoot(slotsC)).lockingScript
  const sourceTxC = seed(pairScriptC, '64'); sourceTxC.addOutput(output(pairScriptC, 1))
  const rC = spend({ origin: originC, inscriptionTx: insc31, sourceTx: sourceTxC, sponsored: true,
    kind: 'pair', phase: 1n, commit: ctrlCommit, action: 1n, keys: KA, nextKeys: nextC, slots: slotsC })
  allOK = record('N31-ctrl', 'same-shape direct phase-1 seal with DISTINCT current halves (c0!=c1) -> ACCEPTED (positive control)', 'accept', rC, { txid: rC.tx.id }) && allOK
}

// ============ Codex R7 finding 1 / manager probe (HIGH): last-slot liveness ============
// Manager boundary shape (last-slot-manager-probe.js, reproduced:true on parent 1282a7b):
// branch from the authored valid P3 transfer and consume the FOURTH/LAST successor in
// another sealed transfer instead of opening. The parent ACCEPTED it, stranding the pair:
// the phase-2 successor had all registry slots empty, open and another transfer rejected
// SCRIPT_ERR_NUMEQUALVERIFY, sealed withdrawal rejected SCRIPT_ERR_VERIFY. QpsPair v6
// rejects the stranding transfer IN-SCRIPT ('sealed transfer must preserve one openable
// successor' -> SCRIPT_ERR_VERIFY). N32-open is the same-state action-3 OPEN positive
// control into the last successor (differs from N32 only in action/fee; ACCEPTED), and
// N32-withdraw proves the disclosed phase-3 exit after that open remains VALID.
const lastXfer = spend({ ...baseA, kind: 'pair', sourceTx: xfer.tx, phase: 2n, commit: commits[3], action: 2n, keys: K[3], nextKeys: K[4], slots: slots3 })
allOK = record('N32', 'LAST sealed transfer consuming the FINAL successor (exact manager-probe shape) rejected by v6 survivor rule', 'reject', lastXfer, { txid: lastXfer.tx.id }) && allOK
const openLast = spend({ ...baseA, kind: 'pair', sourceTx: xfer.tx, phase: 2n, commit: commits[3], action: 3n, keys: K[3], nextKeys: K[4], slots: slots3, fee: 600 })
allOK = record('N32-open', 'same-state action-3 OPEN into the LAST successor ACCEPTED (positive control; fee 600 => distinct tx from P4)', 'accept', openLast, { txid: openLast.tx.id }) && allOK
const slotsAfterOpen = consume(slots3, commits[4], commits[3]).newSlots
const wdAfterOpen = spend({ ...baseA, kind: 'pair', sourceTx: openLast.tx, phase: 3n, commit: commits[4], action: 4n, keys: K[4], nextKeys: freshGen(), slots: slotsAfterOpen })
allOK = record('N32-withdraw', 'withdraw after the last-successor open remains VALID (disclosed phase-3 P2PKH exit)', 'accept', wdAfterOpen, { txid: wdAfterOpen.tx.id }) && allOK
{
  const terminalSlots = consume(slots3, commits[4], commits[3]).newSlots
  const iso32 = lastXfer.result.success === false && lastXfer.result.error === 'SCRIPT_ERR_VERIFY' &&
    openLast.result.success === true && wdAfterOpen.result.success === true &&
    terminalSlots.every(s => s === EMPTY64) && openLast.tx.id !== lastXfer.tx.id && openLast.tx.id !== open.tx.id
  vectors.push({ id: 'N32-isolation', label: 'N32 terminal registry would be ALL-EMPTY (manager stranding state); same-state open control accepted with a distinct txid; withdrawal after open valid', ok: iso32, terminalSlotsAllEmpty: terminalSlots.every(s => s === EMPTY64), n32Txid: lastXfer.tx.id, openTxid: openLast.tx.id, withdrawTxid: wdAfterOpen.tx.id })
  console.log((iso32 ? 'PASS' : 'FAIL') + ' N32-isolation boundary shape isolates the survivor rule (all-empty terminal registry; open/withdraw controls valid)')
  allOK = iso32 && allOK
}
// N33 — per-half cleanup disabling ANOTHER raw slot: the cleaned registry still holds a
// NONZERO residual (Z||empty32), but a partially cleaned slot can never be an action-3
// target (recipient halves must be non-empty). v6 rejects the transfer even though a
// naive nonzero-slot count would pass — the survivor rule is deliberately stronger.
// Parent ACCEPTS this shape (evidence/last-slot-differential.json).
{
  const KT = freshGen(), KTgt = freshGen(), KZ = freshGen()
  const cT = commitOf(KT), T = commitOf(KTgt)
  const Z = KZ[0].pkHash                       // fresh 32-byte half, matches nothing else
  const S = Z + T.substr(0, 64)                // companion half == target origin half r0
  const nSlots = [EMPTY64, EMPTY64, T, S]
  const insc33 = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '71')
  const origin33 = outpoint(insc33, 0)
  const pairScript33 = new H.C(origin33, 2n, cT, regRoot(nSlots)).lockingScript
  const sourceTx33 = seed(pairScript33, '72'); sourceTx33.addOutput(output(pairScript33, 1))
  const r33 = spend({ origin: origin33, inscriptionTx: insc33, sourceTx: sourceTx33, sponsored: true,
    kind: 'pair', phase: 2n, commit: cT, action: 2n, keys: KT, nextKeys: KTgt, slots: nSlots })
  allOK = record('N33', 'transfer whose per-half cleanup disables the only remaining raw slot (nonzero Z||empty residual) rejected by v6 survivor rule', 'reject', r33, { txid: r33.tx.id }) && allOK
  const cleaned33 = consume(nSlots, T, cT).newSlots
  const residual = cleaned33[3]
  const iso33 = r33.result.success === false && residual !== EMPTY64 &&
    residual.substr(0, 64) === Z && residual.substr(64) === EMPTY32
  vectors.push({ id: 'N33-isolation', label: 'post-cleanup registry STILL holds a NONZERO 32-byte residual (Z||empty) — the rejection is not a nonzero-slot count', ok: iso33, residualSlot: residual, residualNonZero: residual !== EMPTY64 })
  console.log((iso33 ? 'PASS' : 'FAIL') + ' N33-isolation nonzero-but-unopenable residual slot')
  allOK = iso33 && allOK
}
// N33-ctrl — SAME shape plus one fully usable survivor slot: the transfer is ACCEPTED,
// proving N33's rejection isolates the absence of a genuinely openable survivor.
{
  const KT = freshGen(), KTgt = freshGen(), KZ = freshGen(), KS = freshGen()
  const cT = commitOf(KT), T = commitOf(KTgt)
  const S = KZ[0].pkHash + T.substr(0, 64)
  const Su = commitOf(KS)
  const nSlots = [EMPTY64, T, S, Su]
  const insc33c = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '73')
  const origin33c = outpoint(insc33c, 0)
  const pairScript33c = new H.C(origin33c, 2n, cT, regRoot(nSlots)).lockingScript
  const sourceTx33c = seed(pairScript33c, '74'); sourceTx33c.addOutput(output(pairScript33c, 1))
  const r33c = spend({ origin: origin33c, inscriptionTx: insc33c, sourceTx: sourceTx33c, sponsored: true,
    kind: 'pair', phase: 2n, commit: cT, action: 2n, keys: KT, nextKeys: KTgt, slots: nSlots })
  allOK = record('N33-ctrl', 'same shape WITH one fully usable survivor slot -> ACCEPTED (isolates the survivor rule)', 'accept', r33c, { txid: r33c.tx.id }) && allOK
}
// N34 — duplicate remaining WHOLE commit: cleaned registry [E,E,S,S]; S occurs twice so
// an action-3 open targeting S would fail occ==1 — NOT genuinely openable. v6 rejects the
// transfer; parent ACCEPTS (evidence/last-slot-differential.json).
{
  const KT = freshGen(), KTgt = freshGen(), KS = freshGen()
  const cT = commitOf(KT), T = commitOf(KTgt), S = commitOf(KS)
  const nSlots = [EMPTY64, T, S, S]
  const insc34 = seed(bsv.Script.fromHex(inscriptionScript(alice.publicKey.toString())), '75')
  const origin34 = outpoint(insc34, 0)
  const pairScript34 = new H.C(origin34, 2n, cT, regRoot(nSlots)).lockingScript
  const sourceTx34 = seed(pairScript34, '76'); sourceTx34.addOutput(output(pairScript34, 1))
  const r34 = spend({ origin: origin34, inscriptionTx: insc34, sourceTx: sourceTx34, sponsored: true,
    kind: 'pair', phase: 2n, commit: cT, action: 2n, keys: KT, nextKeys: KTgt, slots: nSlots })
  allOK = record('N34', 'transfer leaving DUPLICATE remaining whole commits (S twice, occ==2 at open) rejected by v6 survivor rule', 'reject', r34, { txid: r34.tx.id }) && allOK
  const cleaned34 = consume(nSlots, T, cT).newSlots
  const iso34 = r34.result.success === false && cleaned34[2] === S && cleaned34[3] === S && S !== EMPTY64
  vectors.push({ id: 'N34-isolation', label: 'cleaned registry keeps TWO nonzero identical whole commits — surviving bytes alone are not openness', ok: iso34, duplicateSurvivors: cleaned34[2] === cleaned34[3] })
  console.log((iso34 ? 'PASS' : 'FAIL') + ' N34-isolation duplicate remaining whole commits')
  allOK = iso34 && allOK
}

// Kimi R4 finding 3: expected-error assertions for EVERY security-critical negative.
const PAIR_CAUSE = {
  N1: 'SCRIPT_ERR_INVALID_SPLIT_RANGE', N2: 'SCRIPT_ERR_EQUALVERIFY', N3: 'SCRIPT_ERR_VERIFY',
  N4: 'SCRIPT_ERR_VERIFY', N5: 'SCRIPT_ERR_EVAL_FALSE_IN_STACK', N6: 'SCRIPT_ERR_EQUALVERIFY',
  N7: 'SCRIPT_ERR_VERIFY', N8: 'SCRIPT_ERR_EQUALVERIFY', N9: 'SCRIPT_ERR_VERIFY',
  N10: 'SCRIPT_ERR_VERIFY', 'N11-policy': 'SCRIPT_ERR_MINIMALDATA', N12: 'SCRIPT_ERR_VERIFY',
  N13: 'SCRIPT_ERR_CHECKSIGVERIFY', N14: 'SCRIPT_ERR_EQUALVERIFY', N15: 'SCRIPT_ERR_EQUALVERIFY',
  N17: 'SCRIPT_ERR_VERIFY', N18: 'SCRIPT_ERR_NUMEQUALVERIFY', N19: 'SCRIPT_ERR_NUMEQUALVERIFY',
  N20: 'SCRIPT_ERR_VERIFY', N21: 'SCRIPT_ERR_VERIFY', N22: 'SCRIPT_ERR_NUMEQUALVERIFY',
  N23: 'SCRIPT_ERR_EQUALVERIFY', N24: 'SCRIPT_ERR_EVAL_FALSE_IN_STACK', 'N25-policy': 'SCRIPT_ERR_CLEANSTACK',
  N26b: 'SCRIPT_ERR_NUMEQUALVERIFY', N26c: 'SCRIPT_ERR_EQUALVERIFY', N27: 'SCRIPT_ERR_VERIFY',
  N29: 'SCRIPT_ERR_EQUALVERIFY', N30: 'SCRIPT_ERR_EQUALVERIFY', N31: 'SCRIPT_ERR_VERIFY',
  N32: 'SCRIPT_ERR_VERIFY', N33: 'SCRIPT_ERR_VERIFY', N34: 'SCRIPT_ERR_VERIFY'
}
for (const v of vectors) {
  if (v.id === 'N16') { // ledger second-spend cause embeds a dynamic txid: assert prefix
    v.expectedCause = 'ledger second-spend (prefix)'
    if (!(v.error || '').startsWith('ledger second-spend')) { v.ok = false; console.log('FAIL cause N16 expected ledger second-spend prefix got ' + v.error) }
    continue
  }
  const exp = PAIR_CAUSE[v.id]
  if (exp) {
    v.expectedCause = exp
    if (v.error !== exp) { v.ok = false; console.log('FAIL cause ' + v.id + ' expected ' + exp + ' got ' + v.error) }
  }
}

const pass = vectors.filter(v => v.ok).length
const evidence = {
  suite: 'QPS-01 QpsPair v6 consume-once sponsored-shape vectors (current+target consumption, per-half hygiene, current-half distinctness, last-slot liveness)',
  artifact: 'vault/artifacts/qps/QpsPair.json',
  compiler: 'scryptc 1.20.0+commit.693498a',
  ruleFlags: H.RULE_FLAGS, policyFlags: H.POLICY_FLAGS, txVersion: 2,
  vectors, pass, total: vectors.length, allPass: pass === vectors.length,
  sponsoredTxBytes: dep.sizes.txBytes, lockBytes: dep.sizes.lockBytes,
  note: 'LOCAL serialized real Script VM only (post-Chronicle rule era 853638); not native-node consensus, not relay, not mined, not a quantum-security claim. v5 consume-once WHOLE-commit registry: occ==1 on the target PLUS per-half hygiene emptying every registry half matching a target/current half (no reactivation incl. genesis-owner N26, no partial-role/cross-half reuse N19/N27); PLUS UNCONDITIONAL in-Script current-half distinctness c0!=c1 (Kimi R6 finding 1 — closes an accepted K||K phase-1 state whose seal would sign two distinct role messages with the SAME Lamport key; N31 reproduces the attack shape and is rejected SCRIPT_ERR_VERIFY, N31-isolation confirms same-secret/distinct-message, N31-ctrl distinct-current control accepted). v6 LAST-SLOT LIVENESS (Codex R7 finding 1 / manager probe last-slot-manager-probe.js reproduced:true on parent 1282a7b): every action-2 sealed transfer must preserve at least one GENUINELY USABLE opening successor AFTER per-half cleanup (whole non-empty slot, both halves non-empty and distinct, disjoint from the new current halves, occurring exactly once) — N32 exact manager-probe boundary rejected SCRIPT_ERR_VERIFY, N32-open same-state open into the last successor ACCEPTED, N32-withdraw disclosed exit after open VALID, N32-isolation all-empty terminal registry asserted; N33 nonzero-but-partially-cleaned residual rejected (not a nonzero-slot count) + N33-ctrl accepted with one usable survivor; N34 duplicate remaining whole commits rejected + N34-isolation. Deposit/seal/open/withdraw semantics UNCHANGED; opening may consume the last slot. Legitimate no-current-entry path preserved (P1/N28). Sponsor grammar UNCHANGED (ECDSA fee-payer, not custody). Push-level malleability residual DISCLOSED (N11 non-minimal push + N25 genuine PREPEND surplus accepted at rule era; labeled wallet-policy gate rejects; N24 appended item is ABI-shape failure, NOT surplus). Withdrawal action4 is a disclosed P2PKH exit.'
}
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'pair-vectors.json'), JSON.stringify(evidence, null, 2))
console.log(`\nPAIR ${pass}/${vectors.length} ${evidence.allPass ? 'PASS' : 'FAIL'} | ruleFlags=${H.RULE_FLAGS} sponsoredTxBytes=${dep.sizes.txBytes} lockBytes=${dep.sizes.lockBytes}`)
process.exit(evidence.allPass ? 0 : 1)
