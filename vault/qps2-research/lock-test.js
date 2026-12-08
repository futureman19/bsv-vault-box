'use strict'
// QPS-01 Gate-1 QpsLock vector suite — v4 CONSUME-ONCE successor registry. LOCAL ONLY.
// Serialized real Script VM (post-Chronicle rule era 853638), roundtrip + parent-map
// UTXO boundary, version-2 txs. Every negative is an ISOLATED single-field mutation so
// the failure is attributable to the targeted check. No network/broadcast. Disposable
// keys only. v4 (Kimi R3 finding 1) empties BOTH the target slot AND any slot holding
// the CURRENT owner, closing genesis-owner reactivation/reuse that v3 (target-only)
// allowed. v3 replaced the v2 Merkle-set + pathBits with a fixed 4-slot consume-once
// registry (templateSetRoot rotatable state); the pathBits alias surface is ELIMINATED.
// Kimi R3 finding 2: N11 is now a GENUINE surplus item PREPENDED at the stack bottom
// (ABI decode intact) — accepted at rule era, CLEANSTACK-rejected at the wallet-policy
// gate; the old APPEND vector is relabeled N24 (ABI-shape failure, NOT surplus evidence).
const fs = require('fs'), path = require('path')
const { makeHarness, key, sha256, hash256, output, add } = require('./harness')
const H = makeHarness('artifacts/qps/QpsLock.json')
const { S, bsv } = H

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
const rogue = sha256(Buffer.from('rogue-not-committed', 'utf8').toString('hex'))

const results = []
function record(name, expectPass, res, note, expectedCause) {
  let pass = res && res.success === expectPass
  // Kimi R4 finding 3: when an expected failure cause is given, the vector only
  // passes if the VM rejects at THAT exact error (not merely any rejection).
  if (pass && expectedCause) pass = (res.error || null) === expectedCause
  results.push({ name, expectPass, actual: res ? res.success : null, ok: pass, cause: res ? (res.error || null) : null, expectedCause: expectedCause || null, note: note || '' })
  console.log((pass ? 'ok  ' : 'FAIL') + ' ' + name + (note ? '  [' + note + ']' : '') + (!pass && res && res.error ? '  err=' + res.error : '') + (expectedCause && !pass ? '  expectedCause=' + expectedCause : ''))
}
function recordBool(name, expectPass, cond, note) {
  const pass = cond === expectPass
  results.push({ name, expectPass, actual: cond, ok: pass, note: note || '' })
  console.log((pass ? 'ok  ' : 'FAIL') + ' ' + name)
}

// P1 — authorized migration K0 -> K1 (consume slot 0), value preserved, one output
const t0 = Date.now()
const p1 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre))
const verifyMs = Date.now() - t0
record('P1 authorized PQ migration to fresh committed key K1', true, p1.result)

// P2 — different committed leaf K3 (slot 2)
const p2 = H.spend(box, succOf(inst, slots0, K[3].pkHash), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[3].pkHash, slots0))
record('P2 authorized migration to committed leaf K3', true, p2.result)

// P3 — continuity: codePart identical (template+boxId+sealState immutable); state rotates owner+root
const bc = H.C.fromHex(box.outputs[0].script.toHex())
const sc = H.C.fromHex(p1.tx.outputs[0].script.toHex())
const csHex = bc.codePart.toHex(), psHex = sc.codePart.toHex()
const stateSuffix = p1.tx.outputs[0].script.toHex().substr(csHex.length)
recordBool('P3 codePart identical (verifier+boxId+sealState immutable)', true, csHex === psHex)
recordBool('P3 boxId committed in codePart', true, csHex.includes(boxId))
recordBool('P3 state carries rotated owner K1', true, stateSuffix.includes(K[1].pkHash))
recordBool('P3 state carries rotated registry root', true, stateSuffix.includes(consume(slots0, K[1].pkHash).newRoot))
recordBool('P3 prior owner K0 absent from successor state', true, !stateSuffix.includes(K[0].pkHash))

// P4 — multi-hop chain K0 -> K1 -> K2 with registry state rotation (consume-once across hops)
const s1 = consume(slots0, K[1].pkHash); const st1 = boxAt(1, s1.newSlots, '25')
const p4 = H.spend(st1.box, succOf(st1.inst, st1.slots, K[2].pkHash), 1000,
  (i, pre) => st1.inst.migrate(lamportSig(String(pre), K[1].secrets), K[1].pk, K[2].pkHash, st1.slots, pre))
record('P4 multi-hop K0->K1->K2 authorized (registry rotates, slot1 consumed)', true, p4.result)

// N1 — successor owner outside committed registry, fully re-signed
const n1 = H.spend(box, succOf(inst, slots0, rogue), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, rogue, slots0))
record('N1 successor owner outside committed registry (re-signed)', false, n1.result)

// N2 — changed value 999 vs 1000, re-signed
const n2 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 999, (i, pre) => callFor(pre))
record('N2 value not preserved (re-signed)', false, n2.result)

// N3 — extra change output, re-signed
const n3 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre), { mutate: tx => tx.addOutput(output(H.pay(alice.publicKey.toString()), 0)) })
record('N3 extra change output (re-signed)', false, n3.result)

// N4 — wrong coin: sig bound to box A, spend attempted on box B (same lock)
const boxB = H.lockTx(inst, 1000, '23')
const txB = new bsv.Transaction(); txB.version = 2; add(txB, boxB, 0); txB.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const preA = S.getLowSPreimage(p1.tx, box.outputs[0].script, 1000, 0)
txB.inputs[0].setScript(callFor(preA).toScript())
record('N4 wrong coin / changed input (sig bound to other parent)', false, H.verify(txB, [boxB]))

// N5 — wrong PQ key: valid Lamport sig but different one-time keypair
const n5 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre, K[1].secrets, K[1].pk))
record('N5 wrong PQ key (pk commitment mismatch)', false, n5.result)

// N6 — altered signature element
const n6 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => {
  const sig = lamportSig(String(pre), K[0].secrets); sig[7] = sha256('ff'.repeat(32))
  return inst.migrate(sig, K[0].pk, K[1].pkHash, slots0, pre)
})
record('N6 altered sig element', false, n6.result)

// N7 — zeroed registry slots (root mismatch)
const n7 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[1].pkHash, [ZERO32, ZERO32, ZERO32, ZERO32]))
record('N7 zeroed registry slots (root mismatch)', false, n7.result)

// N8 — ordinary ECDSA signature alone (no PQ data)
const tx8 = new bsv.Transaction(); tx8.version = 2; add(tx8, box, 0); tx8.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const sighash8 = bsv.crypto.Hash.sha256sha256(Buffer.from(String(S.getLowSPreimage(tx8, box.outputs[0].script, 1000, 0)), 'hex'))
const sig8 = new bsv.crypto.ECDSA({ hashbuf: sighash8, privkey: alice }).sign().sig
tx8.inputs[0].setScript(new bsv.Script().add(Buffer.from(sig8.toDER())).add(alice.publicKey.toBuffer()))
record('N8 ordinary signature alone', false, H.verify(tx8, [box]))

// N9 — ISOLATED wrong sighash scope: nHashType first byte 0x41 -> 0x01, re-signed
const n9 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => {
  const hex = String(pre); const L = hex.length
  const bad = hex.substr(0, L - 8) + '01' + hex.substr(L - 6)
  const badPre = S.SigHashPreimage(bad)
  return inst.migrate(lamportSig(bad, K[0].secrets), K[0].pk, K[1].pkHash, slots0, badPre)
})
record('N9 wrong sighash scope (nHashType first byte 0x01, isolated)', false, n9.result)

// N10 — missing stack item (drop final data push)
const tx10 = new bsv.Transaction(); tx10.version = 2; add(tx10, box, 0); tx10.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const pre10 = S.getLowSPreimage(tx10, box.outputs[0].script, 1000, 0)
const chunks10 = callFor(pre10).toScript().chunks
const trimmed = new bsv.Script()
for (let i = 0; i < chunks10.length - 1; i++) trimmed.add(chunks10[i])
tx10.inputs[0].setScript(trimmed)
record('N10 missing stack item (dropped last push)', false, H.verify(tx10, [box]))

// N11 — GENUINE surplus stack item PREPENDED at the stack BOTTOM (extra item does not
// disturb ABI decoding of the expected stack). Post-Chronicle CLEANSTACK is OFF at the
// rule era, so the surplus item is ACCEPTED (disclosed txid-malleability residual; auth
// stays bound to the decoded values). The LABELED wallet-policy gate (CLEANSTACK on)
// must REJECT it. (Kimi R3 finding 2: the old APPEND vector below is an ABI-shape
// failure — INVALID_SPLIT_RANGE — NOT surplus evidence; relabeled N24.)
const tx11 = new bsv.Transaction(); tx11.version = 2; add(tx11, box, 0); tx11.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const pre11 = S.getLowSPreimage(tx11, box.outputs[0].script, 1000, 0)
tx11.inputs[0].setScript(bsv.Script.fromHex('01ff' + callFor(pre11).toScript().toHex()))
record('N11 genuine surplus item ACCEPTED at rule era (disclosed CLEANSTACK residual)', true, H.verify(tx11, [box]), 'post-Chronicle CLEANSTACK is not consensus; authorization stays bound to decoded values')
// Kimi R5 finding 3: assert the EXACT policy-gate cause (CLEANSTACK), not merely rejection.
{
  const pr11 = H.policyVerify(tx11, [box])
  const ok11 = pr11.success === false && (pr11.error || null) === 'SCRIPT_ERR_CLEANSTACK'
  results.push({ name: 'N11-policy labeled wallet-policy gate REJECTS surplus (exact cause CLEANSTACK asserted)', expectPass: true, actual: pr11.success, ok: ok11, cause: pr11.error || null, expectedCause: 'SCRIPT_ERR_CLEANSTACK', note: '' })
  console.log((ok11 ? 'ok  ' : 'FAIL') + ' N11-policy wallet gate cause=' + (pr11.error || null) + ' expectedCause=SCRIPT_ERR_CLEANSTACK')
}

// N24 — APPENDED item distorts ABI decode (INVALID_SPLIT_RANGE). This is an ABI-shape
// failure, NOT CLEANSTACK surplus evidence (Kimi R3 finding 2 correction of old N11).
const tx24 = new bsv.Transaction(); tx24.version = 2; add(tx24, box, 0); tx24.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const pre24 = S.getLowSPreimage(tx24, box.outputs[0].script, 1000, 0)
tx24.inputs[0].setScript(callFor(pre24).toScript().add(Buffer.from('deadbeef', 'hex')))
record('N24 appended item breaks ABI decode (INVALID_SPLIT_RANGE, not surplus)', false, H.verify(tx24, [box]))

// N12 — non-minimal push (PUSHDATA1 for 32 bytes). Post-Chronicle MINIMALDATA is OFF:
// ACCEPTED at rule era (disclosed push-level malleability residual; authorization stays
// preimage+Lamport bound). The LABELED wallet-policy gate must still REJECT it.
const tx12 = new bsv.Transaction(); tx12.version = 2; add(tx12, box, 0); tx12.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const pre12 = S.getLowSPreimage(tx12, box.outputs[0].script, 1000, 0)
const hex12 = callFor(pre12).toHex()
const idx12 = hex12.indexOf('20')
const nm = hex12.substr(0, idx12) + '4c20' + hex12.substr(idx12 + 2)
tx12.inputs[0].setScript(bsv.Script.fromHex(nm))
record('N12 non-minimal push ACCEPTED at rule era (disclosed residual)', true, H.verify(tx12, [box]), 'MINIMALDATA removed by Chronicle; value-level canonicality + sighash binding still hold')
// Kimi R5 finding 3: assert the EXACT policy-gate cause (MINIMALDATA), not merely rejection.
{
  const pr12 = H.policyVerify(tx12, [box])
  const ok12 = pr12.success === false && (pr12.error || null) === 'SCRIPT_ERR_MINIMALDATA'
  results.push({ name: 'N12-policy wallet-policy gate REJECTS non-minimal push (exact cause MINIMALDATA asserted)', expectPass: true, actual: pr12.success, ok: ok12, cause: pr12.error || null, expectedCause: 'SCRIPT_ERR_MINIMALDATA', note: '' })
  console.log((ok12 ? 'ok  ' : 'FAIL') + ' N12-policy wallet gate cause=' + (pr12.error || null) + ' expectedCause=SCRIPT_ERR_MINIMALDATA')
}

// N13 — altered unlocking data: flip one byte of newOwnerPkHash push
const tx13 = new bsv.Transaction(); tx13.version = 2; add(tx13, box, 0); tx13.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const pre13 = S.getLowSPreimage(tx13, box.outputs[0].script, 1000, 0)
const noHex = K[1].pkHash
const badNo = noHex.substr(0, 20) + (noHex[20] === '0' ? '1' : '0') + noHex.substr(21)
tx13.inputs[0].setScript(callFor(pre13, K[0].secrets, K[0].pk, badNo).toScript())
record('N13 altered unlocking data (newOwnerPkHash byte flip)', false, H.verify(tx13, [box]))

// N14 — tx mutated AFTER signing (extra output, signature unchanged)
const tx14 = new bsv.Transaction(); tx14.version = 2; add(tx14, box, 0); tx14.addOutput(output(succOf(inst, slots0, K[1].pkHash), 1000))
const pre14 = S.getLowSPreimage(tx14, box.outputs[0].script, 1000, 0)
tx14.inputs[0].setScript(callFor(pre14).toScript())
tx14.addOutput(output(H.pay(alice.publicKey.toString()), 0))
record('N14 tx mutated after signing (extra output)', false, H.verify(tx14, [box]))

// N15 — DUPLICATE slot: target occurs twice in registry -> occurrences==2 rejected
const dupSlots = [K[1].pkHash, K[1].pkHash, K[3].pkHash, K[4].pkHash]
const dupInst = new H.C(boxId, K[0].pkHash, regRoot(dupSlots), 0n)
const dupBox = H.lockTx(dupInst, 1000, '27')
const n15 = H.spend(dupBox, succOf(dupInst, dupSlots, K[1].pkHash), 1000,
  (i, pre) => dupInst.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[1].pkHash, dupSlots, pre))
record('N15 duplicate slot (target occurs twice) rejected', false, n15.result)

// N16 — unsealed state rejected (sealState=1)
const instOpen = new H.C(boxId, K[0].pkHash, root0, 1n)
const boxOpen = H.lockTx(instOpen, 1000, '24')
const n16 = H.spend(boxOpen, succOf(instOpen, slots0, K[1].pkHash), 1000,
  (i, pre) => instOpen.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[1].pkHash, slots0, pre))
record('N16 sealState != 0 rejected', false, n16.result)

// N17 — REACTIVATION: K0->K1->K2 then attempt K2->K1 (slot0 already consumed) rejected
const s2 = consume(st1.slots, K[2].pkHash); const st2 = boxAt(2, s2.newSlots, '26')
const n17 = H.spend(st2.box, succOf(st2.inst, st2.slots, K[1].pkHash), 1000,
  (i, pre) => st2.inst.migrate(lamportSig(String(pre), K[2].secrets), K[2].pk, K[1].pkHash, st2.slots, pre))
record('N17 reactivation K2->K1 after K0->K1->K2 (consumed slot) rejected', false, n17.result)

// N18 — EMPTY target slot (newOwner = 32 zero bytes) rejected
const n18 = H.spend(box, succOf(inst, slots0, ZERO32), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, ZERO32, slots0))
record('N18 empty target slot rejected', false, n18.result)

// N19 — non-canonical slot length (31 bytes) rejected
const badSlots = [K[1].pkHash.substr(0, 62), K[2].pkHash, K[3].pkHash, K[4].pkHash]
const n19 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[1].pkHash, badSlots))
record('N19 slot 31 bytes rejected (length check)', false, n19.result)

// N20 — prior-owner rejection: spend rotated successor (owner K1) with K0's key
const n20 = H.spend(st1.box, succOf(st1.inst, st1.slots, K[2].pkHash), 1000,
  (i, pre) => st1.inst.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[2].pkHash, st1.slots, pre))
record('N20 prior owner K0 cannot spend rotated successor (K1)', false, n20.result)

// N21 — second-spend rejection: a ledger refuses two conflicting spends of the same box.
// Kimi R5 finding 3: the ledger rejection now carries an explicit cause string and the
// vector asserts its 'ledger second-spend' PREFIX (mirrors pair N16).
const spent = new Set()
function ledgerAccept(tx) {
  const refs = tx.inputs.map(i => i.prevTxId.toString('hex') + ':' + i.outputIndex)
  const dbl = refs.find(r => spent.has(r))
  if (dbl) return { ok: false, error: 'ledger second-spend ' + dbl }
  refs.forEach(r => spent.add(r)); return { ok: true, error: null }
}
const first = ledgerAccept(p1.tx)
const secondTx = H.spend(box, succOf(inst, slots0, K[2].pkHash), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[2].pkHash, slots0)).tx
const second = ledgerAccept(secondTx)
{
  const ok21 = first.ok === true && second.ok === false && (second.error || '').startsWith('ledger second-spend')
  results.push({ name: 'N21 second spend of same box rejected by ledger (cause prefix asserted)', expectPass: true, actual: second.ok, ok: ok21, cause: second.error, expectedCause: 'ledger second-spend (prefix)', note: '' })
  console.log((ok21 ? 'ok  ' : 'FAIL') + ' N21 ledger second-spend cause=' + second.error)
}

// N22 — rotation to the SAME owner key rejected (one-time-key policy / freshness)
const n22 = H.spend(box, succOf(inst, slots0, K[0].pkHash), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[0].pkHash, slots0))
record('N22 rotation to same owner key rejected (fresh key required)', false, n22.result)

// N23 — registry ROOT mismatch (reordered slots hash to a different root) rejected
const reorder = [K[2].pkHash, K[3].pkHash, K[4].pkHash, K[1].pkHash]
const n23 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[1].pkHash, reorder))
record('N23 registry root mismatch (reordered slots) rejected', false, n23.result)

// ============ Kimi R3 finding 1: genesis-owner reactivation/reuse (current+target consumption) ============
// Adversarial fixture: the genesis owner K0 is ALSO committed as a future registry slot.
// v3 emptied only the target, so K0->K1->K0 (reactivation) then K0->K2 (reuse on a second
// distinct message) all succeeded. v4 empties BOTH the target AND the current-owner slot,
// so after K0->K1 the K0 slot is consumed: reactivation and reuse are rejected at occ==1.
// Successor roots here are built with the CORRECT v4 consume (current+target).
const gSlots = [K[0].pkHash, K[1].pkHash, K[2].pkHash, K[3].pkHash]
const gInst = new H.C(boxId, K[0].pkHash, regRoot(gSlots), 0n)
const gBox = H.lockTx(gInst, 1000, '28')
// step 1: K0 -> K1 (legit; consumes current K0 AND target K1)
const g1 = H.spend(gBox, succOf(gInst, gSlots, K[1].pkHash, K[0].pkHash), 1000,
  (i, pre) => gInst.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[1].pkHash, gSlots, pre))
record('N25a genesis K0->K1 authorized (current K0 + target K1 both consumed)', true, g1.result)
// step 2: K1 -> K0 reactivation, witnessing the ACTUAL consumed registry (K0 slot empty)
const gSlots1 = consume(gSlots, K[1].pkHash, K[0].pkHash).newSlots
const gInst1 = H.C.fromHex(g1.tx.outputs[0].script.toHex())
const g2 = H.spend(g1.tx, succOf(gInst1, gSlots1, K[0].pkHash, K[1].pkHash), 1000,
  (i, pre) => gInst1.migrate(lamportSig(String(pre), K[1].secrets), K[1].pk, K[0].pkHash, gSlots1, pre))
record('N25b reactivation K1->K0 rejected (genesis K0 slot consumed, occ==0)', false, g2.result)
// step 3: K0 reuse on a second distinct message. After the valid K0->K1 rotation the
// owner is K1; K0's Lamport key cannot authorize ANY further spend of that successor
// (prior-owner rejection), so K0 never signs a second distinct transaction in-chain.
const g3 = H.spend(g1.tx, succOf(gInst1, gSlots1, K[2].pkHash, K[1].pkHash), 1000,
  (i, pre) => gInst1.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[2].pkHash, gSlots1, pre))
record('N25c K0 reuse on second distinct message rejected (prior owner after rotation)', false, g3.result)
recordBool('N25-distinct K0 authorizations bind distinct messages/txids', true,
  messageM(String(g1.pre)) !== messageM(String(g3.pre)) && g1.tx.id !== g3.tx.id)
// legitimate no-current-entry path: registry does NOT contain the current owner K0
const nSlots = [K[1].pkHash, K[2].pkHash, K[3].pkHash, K[4].pkHash]
const nInst = new H.C(boxId, K[0].pkHash, regRoot(nSlots), 0n)
const nBox = H.lockTx(nInst, 1000, '2a')
const n26 = H.spend(nBox, succOf(nInst, nSlots, K[1].pkHash), 1000,
  (i, pre) => nInst.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[1].pkHash, nSlots, pre))
record('N26 legitimate no-current-entry migration K0->K1 authorized', true, n26.result)

// ============ Kimi R4 finding 1: required version + network domain ============
// N27 — otherwise-valid VERSION-1 spend with fresh matching Lamport authorization.
// The harness builds the preimage from a version-1 tx, so binding + Lamport match;
// only the new in-Script version assert rejects it (was ACCEPTED before R4).
const n27 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000, (i, pre) => callFor(pre), { version: 1 })
record('N27 version-1 spend with fresh matching Lamport rejected (in-Script version assert)', false, n27.result, 'Kimi R4 finding 1')
// N28 — wrong-network authorization: Lamport signed over the MAINNET domain while
// the compiled template commits the TESTNET domain. M differs => preimage mismatch.
const n28 = H.spend(box, succOf(inst, slots0, K[1].pkHash), 1000,
  (i, pre) => callFor(pre, K[0].secrets, K[0].pk, K[1].pkHash, slots0, DOMAIN_MAINNET))
record('N28 wrong-network (MAINNET-domain) authorization rejected on TESTNET template', false, n28.result, 'Kimi R4 finding 1 / Draft 0.2 §2.1')

// ============ Kimi R4 finding 3: continuous second-spend + prior-owner regression ============
// P5 — a SECOND valid migration K1->K2 spending the ACTUAL P1 successor output
// (real consumed registry), proving the continuous K0->K1->K2 lifecycle in-suite.
const p1Inst = H.C.fromHex(p1.tx.outputs[0].script.toHex())
const p1Slots = consume(slots0, K[1].pkHash, K[0].pkHash).newSlots
const p5 = H.spend(p1.tx, succOf(p1Inst, p1Slots, K[2].pkHash, K[1].pkHash), 1000,
  (i, pre) => p1Inst.migrate(lamportSig(String(pre), K[1].secrets), K[1].pk, K[2].pkHash, p1Slots, pre))
record('P5 continuous second valid spend K1->K2 of the ACTUAL P1 successor output', true, p5.result, 'Kimi R4 finding 3')
// N29 — prior owner K0 cannot authorize a spend of the continuous K1 successor.
const n29 = H.spend(p1.tx, succOf(p1Inst, p1Slots, K[2].pkHash, K[1].pkHash), 1000,
  (i, pre) => p1Inst.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[2].pkHash, p1Slots, pre))
record('N29 prior-owner K0 cannot spend the continuous K1 successor', false, n29.result, 'Kimi R4 finding 3')

// Kimi R4 finding 3: expected-error assertions for EVERY security-critical negative.
// Each listed vector must reject at the exact named VM error (aligns source/evidence/report).
const SECURITY_CAUSE = {
  N1: 'SCRIPT_ERR_NUMEQUALVERIFY', N2: 'SCRIPT_ERR_EVAL_FALSE_IN_STACK', N3: 'SCRIPT_ERR_EVAL_FALSE_IN_STACK',
  N4: 'SCRIPT_ERR_VERIFY', N5: 'SCRIPT_ERR_EQUALVERIFY', N6: 'SCRIPT_ERR_EQUALVERIFY', N7: 'SCRIPT_ERR_EQUALVERIFY',
  N8: 'SCRIPT_ERR_INVALID_SPLIT_RANGE', N9: 'SCRIPT_ERR_VERIFY', N10: 'SCRIPT_ERR_INVALID_SPLIT_RANGE',
  N13: 'SCRIPT_ERR_NUMEQUALVERIFY', N14: 'SCRIPT_ERR_VERIFY', N15: 'SCRIPT_ERR_NUMEQUALVERIFY',
  N16: 'SCRIPT_ERR_NUMEQUALVERIFY', N17: 'SCRIPT_ERR_NUMEQUALVERIFY', N18: 'SCRIPT_ERR_VERIFY',
  N19: 'SCRIPT_ERR_NUMEQUALVERIFY', N20: 'SCRIPT_ERR_EQUALVERIFY', N22: 'SCRIPT_ERR_VERIFY',
  N23: 'SCRIPT_ERR_EQUALVERIFY', N24: 'SCRIPT_ERR_INVALID_SPLIT_RANGE',
  N25b: 'SCRIPT_ERR_NUMEQUALVERIFY', N25c: 'SCRIPT_ERR_EQUALVERIFY',
  N27: 'SCRIPT_ERR_EQUALVERIFY', N28: 'SCRIPT_ERR_EQUALVERIFY', N29: 'SCRIPT_ERR_EQUALVERIFY'
}
for (const r of results) {
  const id = (r.name || '').split(' ')[0]
  const exp = SECURITY_CAUSE[id]
  if (exp) {
    r.expectedCause = exp
    const cok = r.cause === exp
    if (!cok) { r.ok = false; console.log('FAIL cause ' + id + ' expected ' + exp + ' got ' + r.cause) }
  }
}

const okCount = results.filter(r => r.ok).length
const summary = {
  suite: 'QPS-01 Gate1 QpsLock vectors (v4 consume-once registry: current+target consumption)', total: results.length, ok: okCount,
  allPass: okCount === results.length,
  ruleFlags: H.RULE_FLAGS, policyFlags: H.POLICY_FLAGS, txVersion: 2,
  lockScriptBytes: inst.lockingScript.toBuffer().length,
  unlockScriptBytes: p1.tx.inputs[0].script.toBuffer().length,
  txBytes: p1.tx.toBuffer().length,
  positiveVerifyMs: verifyMs,
  results,
}
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'lock-vectors.json'), JSON.stringify(summary, null, 2))
console.log('SUMMARY', okCount + '/' + results.length, 'ruleFlags', H.RULE_FLAGS, 'lockBytes', summary.lockScriptBytes, 'unlockBytes', summary.unlockScriptBytes, 'txBytes', summary.txBytes, 'verifyMs', verifyMs.toFixed(1))
console.log(summary.allPass ? 'LOCK VECTORS PASS' : 'LOCK VECTORS FAIL')
process.exit(summary.allPass ? 0 : 1)
