'use strict'
// QPS2 VECTOR SUITE — BoxSV #42, design/issue42/G2.md slice 2b (one-output launch template). LOCAL ONLY.
// Synthetic UTXOs and the suite's own disposable deterministic scalars and Lamport fixtures (NEVER FUND),
// serialized Script VM. No network, no broadcast, no funded keys.
//
//   node vectors.js               positives + negatives + the sabotage differential (recompiles each variant)
//   node vectors.js --fast        positives + negatives only
//   node vectors.js --sabotage X  internal: child run against artifacts/sabotage/X (one named check reverted)
//   node vectors.js --alt X       internal: child run against artifacts/alt/X (an alternative encoding, see README)
//
// A negative passes when the Script VM rejects it with the expected error AT the expected on-chain check.
// Because the optimizer reorders source checks, the check is named from the compiled lock's structure
// (lib.js makeLocator) and that naming is PROVEN by the sabotage differential: compile.js --sabotage <id>
// reverts exactly one rule and the vector attributed to that rule must then be ACCEPTED.
//   rule sabotage    (an assert compiled out): the valid chain still passes, the negative is accepted
//   binding sabotage (a message field replaced by a constant): the valid chain is rejected at the Lamport
//                    loop (the binding is live) and the negative signed with that constant is accepted
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const cp = require('child_process')
const L = require('./lib')

const argv = process.argv.slice(2)
const sabotage = argv.includes('--sabotage') ? argv[argv.indexOf('--sabotage') + 1] : null
const alt = argv.includes('--alt') ? argv[argv.indexOf('--alt') + 1] : null // an alternative encoding, not the release contract
const ALTS = { 'bit-order-le': 'le-msb' } // compile.js ALT id -> lib.js lamportSign order
const BINDING = ['bit-order', 'domain', 'gen-binding', 'network-binding', 'action-binding', 'target-binding', 'role-binding']
const TRANSITION = ['contentref-seal'] // changes what seal writes, so the valid chain no longer passes either
const artRel = sabotage ? path.join('artifacts', 'sabotage', sabotage, 'qps2box.json') : alt ? path.join('artifacts', 'alt', alt, 'qps2box.json') : path.join('artifacts', 'qps2box.json')
const C = L.loadContract(artRel)
if (alt && !ALTS[alt]) throw new Error('unknown --alt ' + alt)
const K = L.FIX.K
const V = L.FIX.V
const MANIFEST = L.FIX.MANIFEST

const toStr = o => JSON.parse(JSON.stringify(o, (k, v) => (typeof v === 'bigint' ? v.toString() : v)))
const sha256Hex = buf => crypto.createHash('sha256').update(buf).digest('hex')

// ---- the positive chain: deposit -> seal -> transfer -> open -> transfer (built by lib.js) ----------------
const ch = L.buildChain(C, { bitOrder: alt ? ALTS[alt] : 'msb' })
const dep = ch.dep
const loc = L.makeLocator(dep.tx.outputs[0].script, !sabotage)
const codeParts = new Set([C.fromHex(dep.tx.outputs[0].script.toHex()).codePart.toHex()])
function stateOf(script) {
  const inst = C.fromHex(script.toHex())
  codeParts.add(inst.codePart.toHex())
  return L.readState(inst)
}
function sizes(r) {
  const hex = r.tx.uncheckedSerialize()
  return { txBytes: hex.length / 2, txSha256: sha256Hex(Buffer.from(hex, 'hex')), inputs: r.tx.inputs.map((i, n) => ({ input: n, lockBytes: r.parents[n].outputs[r.tx.inputs[n].outputIndex].script.toBuffer().length, unlockBytes: i.script.toBuffer().length })) }
}
const POS = []
function positive(id, name, r, successor, state) {
  const t0 = process.hrtime.bigint()
  const rule = L.verifyTraced(r.tx, r.parents, L.RULE_FLAGS)
  const verifyMs = Number(process.hrtime.bigint() - t0) / 1e6
  const policy = rule.success ? L.verify(r.tx, r.parents, L.POLICY_FLAGS) : { success: false, error: 'skipped' }
  // the genesis state lives in the codePart's constructor pushes (deploy form), read back from the bytes
  const st = rule.success ? state || stateOf(r.tx.outputs[0].script) : null
  const ok = rule.success && policy.success && JSON.stringify(toStr(st)) === JSON.stringify(toStr(successor))
  const check = rule.success ? null : loc.label(rule.at.pc, rule.error)
  POS.push({
    id, name, ok, state: st, successorLockBytes: r.tx.outputs[0].script.toBuffer().length, ...sizes(r), txid: r.tx.id,
    rule: rule.success ? 'OK' : `${rule.error} @${rule.at.pc} [${check}]`, check,
    policy: policy.success ? 'OK' : policy.error, steps: rule.inputs[0].steps, verifyMs: Math.round(verifyMs),
  })
  return r
}

const P0 = positive('P0', 'deposit (genesis): plain P2PKH-funded tx creating the PACKED Box, deploy form', dep, { owner: K.A0.keyId, phase: L.PHASE.PACKED, sealNo: 0n, gen: 0n, contentRef: L.ZERO32 }, dep.state)
const P1 = positive('P1', 'seal: PACKED -> SEALED, sealNo 1, contentRef := manifest, owner A0 -> A1', ch.P1, { owner: K.A1.keyId, phase: L.PHASE.SEALED, sealNo: 1n, gen: 1n, contentRef: MANIFEST })
const P2 = positive('P2', 'transfer sealed: A1 -> B0, state otherwise unchanged', ch.P2, { owner: K.B0.keyId, phase: L.PHASE.SEALED, sealNo: 1n, gen: 2n, contentRef: MANIFEST })
const P3 = positive('P3', 'open: SEALED -> OPENED, B0 -> B1', ch.P3, { owner: K.B1.keyId, phase: L.PHASE.OPENED, sealNo: 1n, gen: 3n, contentRef: MANIFEST })
const P4 = positive('P4', 'transfer opened: B1 -> C', ch.P4, { owner: K.C.keyId, phase: L.PHASE.OPENED, sealNo: 1n, gen: 4n, contentRef: MANIFEST })
// The deploy form keeps its initial state in literal pushes inside the code; its data suffix holds placeholders.
// G2.md section 2 makes the suffix authoritative, so the same genesis is also built in continuation form (state in
// the suffix from the first output), and sealed: the contract spends either shape.
const depC = L.deposit(C, K.A0.keyId, V, { tag: '46', form: 'continuation' })
const P6 = positive('P6', 'deposit in continuation form: the initial state is in the suffix from genesis', depC, { owner: K.A0.keyId, phase: L.PHASE.PACKED, sealNo: 0n, gen: 0n, contentRef: L.ZERO32 }, depC.state)
const P7 = positive('P7', 'seal of the continuation-form deposit', L.spend(C, { parent: depC.tx, action: L.ACTION.SEAL, keys: K.A0, target: K.A1, manifest: MANIFEST, payer: L.makePayer(20000, '47'), tamper: { bitOrder: alt ? ALTS[alt] : 'msb' } }), { owner: K.A1.keyId, phase: L.PHASE.SEALED, sealNo: 1n, gen: 1n, contentRef: MANIFEST })
// value boundary: G2.md section 5 assumes a 2^31-1 launch limit because "arithmetic uses sCrypt int". This build
// copies the 8-byte value from the preimage into the rebuilt output without narrowing it, so the Box is spendable
// above that limit too: the limit is wallet/indexer policy, not Script. Recorded as a positive so it is a fact.
const sealOfValue = v => L.spend(C, { parent: L.deposit(C, K.A0.keyId, v, { tag: '6d' }).tx, action: L.ACTION.SEAL, keys: K.A0, target: K.A1, manifest: MANIFEST, payer: L.makePayer(20000, '4e'), tamper: { bitOrder: alt ? ALTS[alt] : 'msb' } })
const P5 = positive('P5', 'seal of a Box funded at 2^31 sats (above the 2^31-1 launch limit the design assumes): accepted', sealOfValue(2 ** 31), { owner: K.A1.keyId, phase: L.PHASE.SEALED, sealNo: 1n, gen: 1n, contentRef: MANIFEST })

// ---- negatives: each is an ISOLATED single-field mutation of an otherwise valid spend --------------------
const PARENT = { dep: dep.tx, seal: ch.P1.tx, xfer: ch.P2.tx, open: ch.P3.tx, xfer2: ch.P4.tx }
let tagN = 0x50
const payer = () => L.makePayer(20000, (tagN++).toString(16))
const BIT = { error: 'SCRIPT_ERR_EQUALVERIFY', check: /^Lamport bit \d+$/ }
const GADGET = { error: 'SCRIPT_ERR_VERIFY', check: 'OP_PUSH_TX gadget (preimage binding)' }
const OUTPUTS = { error: 'SCRIPT_ERR_EVAL_FALSE_IN_STACK', check: 'outputs rebuild (hashOutputs)' }
const KEYID = { error: 'SCRIPT_ERR_EQUALVERIFY', check: 'Lamport key id' }
// non-minimal push: rewrite the first direct push of input 0's scriptSig as OP_PUSHDATA1
function nonMinimal(tx) {
  const s = tx.inputs[0].script
  let off = 0, hit = -1
  for (const c of s.chunks) {
    if (hit < 0 && c.opcodenum > 0 && c.opcodenum <= 0x4b && c.buf && c.buf.length > 0) hit = off
    off += c.len
  }
  if (hit < 0) throw new Error('nonMinimal: no direct push found')
  const b = s.toBuffer()
  tx.inputs[0].setScript(Buffer.concat([b.slice(0, hit), Buffer.from([0x4c, b[hit]]), b.slice(hit + 1)]))
}
function surplus(tx) {
  tx.inputs[0].setScript(Buffer.concat([Buffer.from([0x00]), tx.inputs[0].script.toBuffer()]))
}
const NEG = [
  { id: 'N01', name: 'LSB-first Lamport signature (research bit order, not G1)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { bitOrder: 'lsb' }, expect: BIT, sabotage: 'bit-order' },
  { id: 'N02', name: 'wrong domain: signature over the research tag QPS-01-BOXSV-V1-TESTNET', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { tag: L.RESEARCH_TAG }, expect: BIT, sabotage: 'domain' },
  { id: 'N03', name: 'stale generation: signature over gen 0 on a gen-1 Box', base: ['seal', 'TRANSFER', 'A1', 'B0'], tamper: { gen: 0n }, expect: BIT, sabotage: 'gen-binding' },
  { id: 'N04', name: 'skipped generation: signature over gen 2 on a gen-1 Box', base: ['seal', 'TRANSFER', 'A1', 'B0'], tamper: { gen: 2n }, expect: BIT },
  { id: 'N05', name: 'target32 equals the current owner (reusing the key)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { target: K.A0.keyId }, expect: { error: 'SCRIPT_ERR_VERIFY', check: 'target32 != owner' }, sabotage: 'target-not-owner' },
  { id: 'N06', name: 'former owner (A1) signs after transferring to B', base: ['xfer', 'TRANSFER', 'B0', 'C'], tamper: { keys: K.A1 }, expect: KEYID, sabotage: 'owner-binding' },
  { id: 'N07', name: 'genesis owner (A0) signs two moves later', base: ['xfer', 'TRANSFER', 'B0', 'C'], tamper: { keys: K.A0 }, expect: KEYID },
  { id: 'N08', name: 'open twice', base: ['open', 'OPEN', 'B1', 'C'], expect: { error: 'SCRIPT_ERR_NUMEQUALVERIFY', check: 'open: phase == SEALED' }, sabotage: 'phase-open' },
  { id: 'N09', name: 'preimage tampered: input value rewritten', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'value' } }, expect: GADGET },
  { id: 'N10', name: 'preimage tampered: sighash type 01 instead of 41', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'sighashType' } }, expect: GADGET },
  { id: 'N11', name: 'preimage tampered: nVersion 1 inside the preimage', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'nVersion', with: 1 } }, expect: GADGET },
  { id: 'N12', name: 'preimage tampered: sequence rewritten', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'sequence', with: 0xfffffffe } }, expect: GADGET },
  { id: 'N13', name: 'network mismatch: signature over network 01', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { network: 1 }, expect: BIT, sabotage: 'network-binding' },
  { id: 'N14', name: 'zero target32', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { target: L.ZERO32 }, expect: { error: 'SCRIPT_ERR_VERIFY', check: 'target32 != 0' }, sabotage: 'target-nonzero' },
  { id: 'N15', name: 'transaction version 1 with a valid signature', base: ['dep', 'SEAL', 'A0', 'A1'], version: 1, expect: { error: 'SCRIPT_ERR_EQUALVERIFY', check: 'tx version 02000000' }, sabotage: 'tx-version' },
  { id: 'N16', name: 'signature issued for different outputs, presented with the true preimage', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { signPreimage: { field: 'hashOutputs', with: L.sha256(Buffer.from('other-outputs', 'utf8').toString('hex')) } }, expect: BIT },
  { id: 'N17', name: 'Box value not preserved (1000 -> 999 sats), properly re-signed', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { boxValue: V - 1 }, expect: OUTPUTS, sabotage: 'outputs' },
  { id: 'N18', name: 'successor built by a fresh constructor (deploy-form suffix)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { successor: 'fresh-constructor' }, expect: OUTPUTS },
  { id: 'N19', name: 'seal twice (the Box is already SEALED)', base: ['seal', 'SEAL', 'A1', 'B0'], expect: { error: 'SCRIPT_ERR_NUMEQUALVERIFY', check: 'seal: requires a fresh Box (sealNo == 0)' }, sabotage: 'seal-fresh' },
  { id: 'N20', name: 'transfer while PACKED', base: ['dep', 'TRANSFER', 'A0', 'A1'], expect: { error: 'SCRIPT_ERR_VERIFY', check: 'transfer: phase is SEALED or OPENED' }, sabotage: 'phase-transfer' },
  { id: 'N21', name: 'action not bound: signature over "seal" used to call "transfer"', base: ['seal', 'TRANSFER', 'A1', 'B0'], tamper: { action: 1 }, expect: BIT, sabotage: 'action-binding' },
  { id: 'N22', name: 'target32 not bound: signature over a different target32 than the one supplied', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { signTarget: L.ZERO32 }, expect: BIT, sabotage: 'target-binding' },
  { id: 'N23', name: 'role not bound: signature over role 01', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { role: 1 }, expect: BIT, sabotage: 'role-binding' },
  { id: 'N24', name: 'seal that leaves contentRef empty (manifest not recorded in the successor)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { sealKeepsContentRef: true }, expect: OUTPUTS, sabotage: 'contentref-seal' },
  { id: 'N25', name: 'successor state differs from the transition (gen + 2)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { stateOverride: { gen: 2n } }, expect: OUTPUTS },
  { id: 'N26', name: 'one corrupted signature element (bit 7)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { sigElement: 7 }, expect: { error: 'SCRIPT_ERR_EQUALVERIFY', check: 'Lamport bit 7' } },
  { id: 'N27', name: 'a non-owner Lamport key signs', base: ['dep', 'SEAL', 'R', 'A1'], expect: KEYID },
  { id: 'N28', name: 'surplus stack item prepended: accepted at rule flags, rejected by CLEANSTACK', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { afterSign: surplus }, gate: 'SCRIPT_ERR_CLEANSTACK' },
  { id: 'N29', name: 'non-minimal push: accepted at rule flags, rejected by MINIMALDATA', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { afterSign: nonMinimal }, gate: 'SCRIPT_ERR_MINIMALDATA' },
  { id: 'N30', name: 'unknown action byte 0x00', base: ['dep', 'SEAL', 'A0', 'A1'], action: 0n, expect: { error: 'SCRIPT_ERR_VERIFY', check: 'action in 1..3' } },
  { id: 'N31', name: 'unknown action byte 0x04', base: ['dep', 'SEAL', 'A0', 'A1'], action: 4n, expect: { error: 'SCRIPT_ERR_VERIFY', check: 'action in 1..3' } },
  { id: 'N32', name: 'seal with an empty manifest', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { manifest: L.ZERO32 }, expect: { error: 'SCRIPT_ERR_VERIFY', check: 'seal: manifest != 0' }, sabotage: 'manifest-nonzero' },
  { id: 'N33', name: 'spent Box in unknown phase 3 (constructed state)', parentTx: () => withState(ch.P1.tx, { phase: 3n }), base: ['x', 'TRANSFER', 'A1', 'B0'], expect: { error: 'SCRIPT_ERR_VERIFY', check: 'state shape: phase <= 2' } },
  { id: 'N34', name: 'generation at 2^64-1 cannot advance (constructed state)', parentTx: () => withState(ch.P1.tx, { gen: 0xffffffffffffffffn }), base: ['x', 'TRANSFER', 'A1', 'B0'], expect: { error: 'SCRIPT_ERR_VERIFY', check: 'generation overflow' } },
  { id: 'N35', name: 'preimage hash-type field 41000100 (low byte still 0x41), owner-signed over that preimage', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'hashType', with: '41000100' } }, expect: GADGET },
  { id: 'N36', name: 'zero-value Box output (constructed with 0 sats)', parentTx: () => L.deposit(C, K.A0.keyId, 0, { tag: '6e' }).tx, base: ['x', 'SEAL', 'A0', 'A1'], expect: { error: 'SCRIPT_ERR_VERIFY', check: 'Box value >= 1' } },
]
// a continuation Box whose state no valid transition can reach (the suffix is rewritten off chain)
function withState(parentTx, patch) {
  const inst = C.fromHex(parentTx.outputs[0].script.toHex())
  const tx = new L.bsv.Transaction(parentTx.uncheckedSerialize())
  tx.outputs[0].setScript(inst.getNewStateScript({ ...L.readState(inst), ...patch }))
  return tx
}
const SAB_IDS = id => NEG.filter(n => n.sabotage === id).map(n => n.id)

function runNegative(n) {
  const [parent, action, keys, target] = n.base
  // negatives are signed in the contract's own bit order unless the vector is about the bit order itself
  const r = L.spend(C, { parent: n.parentTx ? n.parentTx() : PARENT[parent], action: n.action != null ? n.action : L.ACTION[action], keys: K[keys], target: K[target], manifest: MANIFEST, payer: payer(), version: n.version, tamper: Object.assign({ bitOrder: alt ? ALTS[alt] : 'msb' }, n.tamper) })
  const rule = L.verifyTraced(r.tx, r.parents, L.RULE_FLAGS)
  const at = rule.at || {}
  const rec = { id: n.id, name: n.name, gate: n.gate || null, ...sizes(r), txid: r.tx.id, rule: { success: rule.success, error: rule.error || null, pc: at.pc != null ? at.pc : null, opcode: at.opcode || null, steps: at.steps != null ? at.steps : null } }
  if (n.gate) {
    const policy = L.verify(r.tx, r.parents, L.POLICY_FLAGS)
    rec.policy = { success: policy.success, error: policy.error || null }
    rec.ok = rule.success && !policy.success && policy.error === n.gate
    rec.why = rec.ok ? null : `rule ${rule.success} (want accepted), policy ${policy.error} (want ${n.gate})`
  } else {
    rec.check = rule.success ? null : loc.label(at.pc, rule.error)
    rec.ok = !rule.success && rule.error === n.expect.error && (n.expect.check instanceof RegExp ? n.expect.check.test(rec.check) : rec.check === n.expect.check)
    rec.why = rec.ok ? null : `got ${rule.success ? 'ACCEPTED' : `${rule.error} @${at.pc} [${rec.check}]`}, want ${n.expect.error} [${n.expect.check}]`
    if (sabotage) { // child run: with that one rule reverted the vector must now be ACCEPTED
      rec.ok = rule.success
      rec.why = rec.ok ? null : `still rejected: ${rule.error} @${at.pc} [${rec.check}]`
    }
  }
  return rec
}
const negs = NEG.filter(n => !sabotage || SAB_IDS(sabotage).includes(n.id)).map(runNegative)

// ---- an alternative encoding: the whole suite must hold, and the release bit order must now be rejected ------
if (alt) {
  const releaseOrder = runNegative({ id: 'X01', name: `release bit order (msb) signature against the ${alt} contract`, base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { bitOrder: 'msb' }, expect: BIT })
  const good = POS.every(p => p.ok) && negs.every(n => n.ok) && releaseOrder.ok && codeParts.size === 1
  console.log(`ALT ${alt} ${good ? 'OK' : 'FAILED'} positives ${POS.filter(p => p.ok).length}/${POS.length} (rule and policy flags), negatives ${negs.filter(n => n.ok).length}/${negs.length} with their release causes, release-order signature ${releaseOrder.ok ? 'rejected' : 'NOT rejected'} [${releaseOrder.check}]`)
  if (!good) { for (const p of POS) if (!p.ok) console.log(`   ${p.id} ${p.rule}`); for (const n of negs) if (!n.ok) console.log(`   ${n.id} ${n.why}`); console.log(`   ${releaseOrder.id} ${releaseOrder.why}`) }
  process.exit(good ? 0 : 1)
}

// ---- evidence ---------------------------------------------------------------------------------------------------
const artPath = path.join(__dirname, artRel)
const artMd5 = crypto.createHash('md5').update(fs.readFileSync(artPath)).digest('hex')
const lock = dep.tx.outputs[0].script
const one = [...codeParts][0] || ''
const template = {
  deployLockBytes: lock.toBuffer().length, continuationLockBytes: ch.P1.tx.outputs[0].script.toBuffer().length,
  chunks: lock.chunks.length, codeParts: codeParts.size,
  codePartSha256: codeParts.size ? sha256Hex(Buffer.from(one, 'hex')) : null,
  constantsInCodePart: [L.ISSUER_ID, L.COLLECTION_ID, L.BOX_ID].every(c => one.includes(c)),
  artifactMd5: artMd5,
}
const out = { artifact: artRel.replace(/\\/g, '/'), flags: { rule: L.RULE_FLAGS, policy: L.POLICY_FLAGS }, template, positives: POS, negatives: negs }

if (sabotage) {
  const ids = SAB_IDS(sabotage)
  const binding = BINDING.includes(sabotage)
  const moves = POS.slice(1) // P0 is the plain deposit transaction and does not run the contract
  const chainOk = binding
    ? moves.some(p => !p.ok && BIT.check.test(p.check || '')) // a constant may still match one action (seal = 01) or gen 0
    : TRANSITION.includes(sabotage) ? moves.some(p => !p.ok) : POS.every(p => p.ok)
  const good = ids.length > 0 && negs.every(n => n.ok) && chainOk
  console.log(`SABOTAGE ${sabotage} ${good ? 'OK' : 'FAILED'} ${ids.join(',')} ${good ? (binding ? 'accepted as expected; valid moves are now rejected at the Lamport loop' : TRANSITION.includes(sabotage) ? 'accepted as expected; the valid chain no longer passes either' : 'accepted as expected; the valid chain still passes') : 'NOT all accepted'}`)
  if (!good) {
    for (const p of POS) console.log(`   ${p.id} ok=${p.ok} ${p.rule}`)
    for (const n of negs) console.log(`   ${n.id} ok=${n.ok} ${n.why}`)
    process.exit(1)
  }
  process.exit(0)
}

const posOk = POS.every(p => p.ok) && template.codeParts === 1 && template.constantsInCodePart
const negOk = negs.every(n => n.ok)
for (const p of POS) console.log(`${p.id} ${p.ok ? 'OK  ' : 'FAIL'} ${p.name} | tx ${p.txBytes} B, txid ${p.txid}, Box out ${p.successorLockBytes} B, rule ${p.rule}, policy ${p.policy}${p.state ? `, state owner ${String(p.state.owner).slice(0, 8)} phase ${p.state.phase} sealNo ${p.state.sealNo} gen ${p.state.gen} contentRef ${String(p.state.contentRef).slice(0, 8)}` : ''}`)
for (const n of negs) console.log(`${n.id} ${n.ok ? 'OK  ' : 'FAIL'} ${n.name} | tx ${n.txBytes} B | ${n.gate ? `rule ${n.rule.success ? 'accepted' : n.rule.error}, policy ${n.policy.error}` : `${n.rule.error} at pc ${n.rule.pc} (${n.rule.opcode}) [${n.check}]`}${n.why ? ` | ${n.why}` : ''}`)

// ---- sabotage differential: revert each named rule once; its vector must then be accepted ------------------
const sab = [], alternatives = []
if (!argv.includes('--fast')) {
  fs.rmSync(path.join(__dirname, 'artifacts', 'sabotage'), { recursive: true, force: true }) // only the variants of this run remain
  for (const id of [...new Set(NEG.filter(n => n.sabotage).map(n => n.sabotage))]) {
    const t0 = Date.now()
    const c1 = cp.spawnSync(process.execPath, ['compile.js', '--sabotage', id], { cwd: __dirname, encoding: 'utf8' })
    const c2 = c1.status === 0 ? cp.spawnSync(process.execPath, ['vectors.js', '--sabotage', id], { cwd: __dirname, encoding: 'utf8' }) : { status: 1, stdout: '', stderr: c1.stderr }
    const line = c2.stdout.split('\n').find(l => l.startsWith('SABOTAGE ')) || null
    sab.push({ id, vectors: SAB_IDS(id), ok: c1.status === 0 && c2.status === 0, line, ms: Date.now() - t0 })
    console.log(line ? `${line} (${Date.now() - t0} ms)` : `SABOTAGE ${id} FAILED\n${c1.stderr}${c2.stderr}`)
  }
  // ---- alternative encodings: verified the same way, but NOT the release contract -------------------------
  fs.rmSync(path.join(__dirname, 'artifacts', 'alt'), { recursive: true, force: true })
  for (const id of Object.keys(ALTS)) {
    const t0 = Date.now()
    const c1 = cp.spawnSync(process.execPath, ['compile.js', '--alt', id], { cwd: __dirname, encoding: 'utf8' })
    const c2 = c1.status === 0 ? cp.spawnSync(process.execPath, ['vectors.js', '--alt', id], { cwd: __dirname, encoding: 'utf8' }) : { status: 1, stdout: '', stderr: c1.stderr }
    const line = c2.stdout.split('\n').find(l => l.startsWith('ALT ')) || null
    alternatives.push({ id, ok: c1.status === 0 && c2.status === 0, line, ms: Date.now() - t0 })
    console.log(line ? `${line} (${Date.now() - t0} ms)` : `ALT ${id} FAILED\n${c1.stderr}${c2.stderr}`)
  }
  const after = crypto.createHash('md5').update(fs.readFileSync(path.join(__dirname, 'artifacts', 'qps2box.json'))).digest('hex')
  if (after !== artMd5) throw new Error('release artifact changed during the variant runs')
}
const sabOk = argv.includes('--fast') || (sab.every(s => s.ok) && alternatives.every(a => a.ok))
out.sabotage = sab
out.alternatives = alternatives
out.summary = { positives: `${POS.filter(p => p.ok).length}/${POS.length}`, negatives: `${negs.filter(n => n.ok).length}/${negs.length}`, sabotage: argv.includes('--fast') ? 'skipped (--fast)' : `${sab.filter(s => s.ok).length}/${sab.length}`, alternatives: argv.includes('--fast') ? 'skipped (--fast)' : `${alternatives.filter(a => a.ok).length}/${alternatives.length}` }
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'qps2-vectors.json'), JSON.stringify(toStr(out), null, 1) + '\n')

console.log(`QPS2 box lock: deploy ${template.deployLockBytes} B, continuation ${template.continuationLockBytes} B, ${template.chunks} chunks, codePart sha256 ${template.codePartSha256}`)
console.log(`SUMMARY positives ${out.summary.positives} negatives ${out.summary.negatives} sabotage ${out.summary.sabotage} alternatives ${out.summary.alternatives} ruleFlags ${L.RULE_FLAGS} policyFlags ${L.POLICY_FLAGS} artifactMd5 ${artMd5} lock(deploy) ${template.deployLockBytes}B lock(continuation) ${template.continuationLockBytes}B`)
console.log(posOk && negOk && sabOk ? 'QPS2 VECTORS PASS' : 'QPS2 VECTORS FAIL')
process.exit(posOk && negOk && sabOk ? 0 : 1)
