'use strict'
// VAULT-0004 VECTOR SUITE — BoxSV #42, design/issue42/G2.md slice 5 (the Classic `upgrade` transition).
// LOCAL ONLY. Synthetic UTXOs and the suite's own disposable deterministic scalars and Lamport fixtures
// (NEVER FUND), serialized Script VM. No network, no broadcast, no funded keys.
//
//   node vectors.js                 positives + negatives + the layout facts + the sabotage differential
//                                   (recompiles each variant; one child run per rule)
//   node vectors.js --fast          positives + negatives + the layout facts (no variant compile; a rule
//                                   check is then located from the last full run's evidence when the artifact
//                                   is unchanged, otherwise only the error class is asserted). Writes
//                                   evidence/vault-classic-vectors.fast.json (git-ignored), never the
//                                   committed evidence
//   node vectors.js --sabotage X    internal: child run against artifacts/sabotage/X (one named check reverted)
//
// A negative passes when the Script VM rejects it with the expected error AT the expected on-chain check.
// A RULE check is named by the sabotage differential itself (vault/qps2 discipline): compile.js --sabotage <id>
// deletes exactly that assert, the child run compares the two lock scripts, release and variant, which must
// differ by exactly one deleted run of chunks, and the check opcode in that run (lib.js removedChecks of
// vault/qps2) is the opcode the vector must fail at in the release. The same child run then shows:
//   rule vector       the vector is ACCEPTED by the variant (that check, and nothing else, catches it)
//   redundant vector  the vector is STILL REJECTED by the variant: a second, independent guard exists
//   sig / outputs     the signature check / the outputs rebuild is replaced (not deleted); no location is
//                     needed, the vectors are accepted by the variant
// STRUCTURE names (owner signature, OP_PUSH_TX gadget, outputs rebuild) are read from the compiled script.
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const cp = require('child_process')
const L = require('./lib')
const Q = L.Q
const OP = L.bsv.Opcode
const { SABOTAGE } = require('./compile.js')

const argv = process.argv.slice(2)
const arg = k => (argv.includes(k) ? argv[argv.indexOf(k) + 1] : null)
const sabotage = arg('--sabotage')
const fast = argv.includes('--fast')
const RULE_FLAGS = Q.RULE_FLAGS
const POLICY_FLAGS = Q.POLICY_FLAGS
const artRel = sabotage ? path.join('artifacts', 'sabotage', sabotage, 'vault-classic.json') : path.join('artifacts', 'vault-classic.json')
const C = L.loadClassic(artRel)
const QC = Q.loadContract() // the QPS2 release artifact: the cross-contract moves are verified against it
const K = L.FIX.KEYS
const QK = L.FIX.QK
const ID = L.FIX.ID
const METHODS = ['transfer', 'open', 'upgrade']

const toStr = L.toStr
const sha256Hex = L.sha256Hex
const md5 = p => crypto.createHash('md5').update(fs.readFileSync(p)).digest('hex')

// sabotage id -> [the on-chain check it deletes, the error class of that check (asserted when no location is available)]
const RULE = {
  'upgrade-boxstate': ['upgrade: boxState is SEALED or OPENED', 'SCRIPT_ERR_VERIFY'],
  'upgrade-sealno-min': ['upgrade: sealNo >= 1', 'SCRIPT_ERR_VERIFY'],
  'upgrade-contentref': ['upgrade: contentRef != 0', 'SCRIPT_ERR_VERIFY'],
  'qps-owner-nonzero': ['upgrade: QPS2 owner key ID != 0', 'SCRIPT_ERR_VERIFY'],
  'qps-script-length': ['QPS2 script length', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'qps-issuer': ['QPS2 issuerId literal == the Classic issuerId', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-collection': ['QPS2 collectionId literal == the Classic collectionId', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-boxid': ['QPS2 boxId literal == the Classic boxId', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-genesis-zero': ['QPS2 genesis literals canonical zero', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-template-hash': ['QPS2 template hash (code region, boxId slot zeroed)', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-owner-phase': ['QPS2 tail: owner key ID == qpsOwner and the phase mapping', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-sealno': ['QPS2 tail: sealNo carried', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-gen-zero': ['QPS2 tail: gen 0', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-contentref': ['QPS2 tail: contentRef carried', 'SCRIPT_ERR_EQUALVERIFY'],
  'qps-tail-canonical': ['QPS2 tail: unlisted (price 0, sellerHash 0), state length, version', 'SCRIPT_ERR_EQUALVERIFY'],
  'open-phase': ['open: boxState == SEALED', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'transfer-boxstate': ['transfer: boxState is SEALED or OPENED', 'SCRIPT_ERR_VERIFY'],
}
for (const id of Object.keys(RULE)) if (SABOTAGE[id].kind) throw new Error('RULE lists a non-rule sabotage ' + id)
const KIND = Object.fromEntries(Object.entries(SABOTAGE).map(([id, s]) => [id, s.kind || 'rule']))
const SIG_ERR = 'SCRIPT_ERR_CHECKSIGVERIFY'
const OUTPUTS_ERR = 'SCRIPT_ERR_EVAL_FALSE_IN_STACK'

// ---- the layout: the template.js evidence, the QPS2 artifact and the contract constants must agree -------------------
const facts = L.layoutFacts(QC)
const layoutOk = facts.rows.every(r => r.ok)
const PIN = facts.evidence.maskedTemplateHash
const EV = facts.evidence

// ---- locator: the structure of the compiled Classic lock ---------------------------------------------------------------
// sCrypt compiles the three public methods as
//   <constants and argument re-ordering> <selector> OP_0 OP_EQUAL OP_IF <transfer> OP_ELSE
//     <selector> OP_1 OP_NUMEQUAL OP_IF <open> OP_ELSE <selector> OP_2 OP_NUMEQUAL OP_IF <upgrade>
//     OP_ELSE OP_0 OP_ENDIF OP_ENDIF OP_ENDIF OP_RETURN <state suffix>
// Each method runs its OP_PUSH_TX gadget first (an OP_CHECKSIG of the interpreter's own sighash against
// hash256 of the given preimage), then verifies the owner signature (OP_CHECKSIGVERIFY), then its asserts and,
// last, the outputs rebuild as one trailing boolean. Failures are attributed to a method by the executed
// position (before OP_RETURN) and by the selector (after it).
function makeLocator(lock) {
  const chunks = lock.chunks
  const pcs = op => chunks.map((c, i) => (c.opcodenum === op ? i : -1)).filter(i => i >= 0)
  const sig = pcs(OP.OP_CHECKSIGVERIFY) // one per public method, in method order
  const sigCalc = pcs(OP.OP_CHECKSIG) // the sighash check inside each method's OP_PUSH_TX gadget
  const enc = [] // for OP_IF / OP_ELSE: the nesting depth around them
  let depth = 0
  chunks.forEach((c, i) => {
    const n = c.opcodenum
    if (n === OP.OP_IF || n === OP.OP_NOTIF) { enc[i] = depth; depth++ } else if (n === OP.OP_ELSE) enc[i] = depth - 1; else if (n === OP.OP_ENDIF) depth--
  })
  const body = [chunks.findIndex(c => c.opcodenum === OP.OP_IF) + 1] // first chunk of each method's body
  const elseAt = [] // the OP_ELSE that ends the body of method m
  for (const m of [0, 1, 2]) {
    const e = chunks.findIndex((c, i) => i > sig[m] && c.opcodenum === OP.OP_ELSE && enc[i] === m)
    elseAt.push(e)
    if (m < 2) body.push(chunks.findIndex((c, i) => i > e && c.opcodenum === OP.OP_IF) + 1)
  }
  const end = pcs(OP.OP_RETURN)[0]
  const inBody = (j, pc) => pc >= body[j] && pc < elseAt[j]
  // each method's OP_PUSH_TX gadget ends at the OP_VERIFY that consumes the result of its sighash check
  const gadgetEnd = sigCalc.map(pc => { const i = chunks.findIndex((c, j) => j > pc && c.opcodenum === OP.OP_VERIFY); return i < 0 ? pc : i })
  const names = new Map()
  const methodOf = (pc, selector) => {
    if (selector != null && selector >= 0 && selector < METHODS.length && pc >= end) return selector
    let m = 0
    for (let j = 0; j < body.length; j++) if (pc >= body[j]) m = j
    return m
  }
  const wellFormed = sig.length === 3 && sigCalc.length === 3 && elseAt.every((e, i) => e > sig[i]) && body.every((b, i) => b > 0 && (i === 0 || b > elseAt[i - 1]) && b < sigCalc[i] && elseAt[i] > b && gadgetEnd[i] < sig[i]) && body[0] < body[1] && body[1] < body[2]
  return {
    sig, sigCalc, body, elseAt, gadgetEnd, end, chunks: chunks.length, wellFormed,
    setName(pc, name) { names.set(pc, name) },
    label(pc, error, selector) {
      if (names.has(pc)) return names.get(pc)
      if (selector != null && selector >= METHODS.length) return `dispatch: no public method for selector ${selector} (the trailing result is false)`
      const m = methodOf(pc, selector)
      if (error === OUTPUTS_ERR) return `outputs rebuild (hashOutputs) of ${METHODS[m]}`
      if (sig.includes(pc)) return `owner signature (OP_CHECKSIGVERIFY) of ${METHODS[m]}`
      if (pc >= body[m] && pc <= gadgetEnd[m]) return `OP_PUSH_TX gadget (preimage binding) of ${METHODS[m]}`
      if (pc > gadgetEnd[m] && pc < sig[m]) return `witness argument access before the signature check of ${METHODS[m]}`
      if (pc < body[0]) return `dispatch prologue (before ${METHODS[0]})`
      return `unnamed check (${pc}) in ${METHODS[m]}`
    },
    // a valid transaction of method m never executes another method's body: the bodies above are the bodies the
    // dispatch really selects (the shared prologue and the dispatch comparisons execute for every method)
    executedOnlyIn(m, exec) { return exec.every(pc => METHODS.every((_, j) => j === m || !inBody(j, pc))) },
  }
}

// ---- positives: the shared suite (lib.js buildSuite) ---------------------------------------------------------------------
const suite = L.buildSuite(C, QC)
const lockOf = r => r.tx.outputs[0].script
const loc = makeLocator(suite.M.tx.outputs[0].script)
const POS = []
// Raw fixtures for an independent (non-scryptlib) Script engine: `CLASSIC_DUMP=<file> node vectors.js` in a
// release run writes every positive and negative as raw bytes - the signed tx, its parent txs and the
// expected verdict. The vectors trust nothing here; it is only an export of exactly what they ran.
const DUMP = process.env.CLASSIC_DUMP && !sabotage ? [] : null
function dump(expect, r, extra) {
  if (!DUMP) return
  DUMP.push({ expect, id: extra.id, name: extra.name, txid: r.tx.id, tx: r.tx.uncheckedSerialize(), parents: r.parents.map(p => p.uncheckedSerialize()), inputs: r.tx.inputs.map((i, n) => ({ input: n, outputIndex: i.outputIndex, lockBytes: r.parents[n].outputs[i.outputIndex].script.toBuffer().length })) })
}
function stateOf(script, contract) {
  return contract === 'qps2' ? Q.readState(QC.fromHex(script.toHex())) : L.readClassic(C, script)
}
function sizes(r) {
  const hex = r.tx.uncheckedSerialize()
  return {
    txBytes: hex.length / 2, txSha256: sha256Hex(Buffer.from(hex, 'hex')), txid: r.tx.id,
    inputs: r.tx.inputs.map((i, n) => ({ input: n, lockBytes: r.parents[n].outputs[r.tx.inputs[n].outputIndex].script.toBuffer().length, unlockBytes: i.script.toBuffer().length })),
    outputLockBytes: r.tx.outputs.map(o => o.script.toBuffer().length),
  }
}
// `expect` is a subset of the successor state's fields, read back from the output SCRIPT.
function positive(id, name, r, expect, opts = {}) {
  const rule = Q.verifyTraced(r.tx, r.parents, RULE_FLAGS)
  const policy = rule.success ? Q.verify(r.tx, r.parents, POLICY_FLAGS) : { success: false, error: 'skipped' }
  const st = rule.success ? stateOf(lockOf(r), opts.contract) : null
  const diff = st ? Object.keys(expect).filter(k => String(st[k]) !== String(expect[k])) : Object.keys(expect)
  const ok = rule.success && policy.success && diff.length === 0
  const prot = (rule.inputs || []).find(i => i.lockBytes > 1000) || null
  POS.push({
    id, name, contract: opts.contract || 'classic', method: opts.method || null, ok, state: st, stateMismatch: diff,
    ...sizes(r), rule: rule.success ? 'OK' : `${rule.error} @${rule.at ? rule.at.pc : '-'} [${rule.success ? '' : loc.label(rule.at.pc, rule.error)}]`,
    policy: policy.success ? 'OK' : policy.error, protected: !!prot, unlockChunks: prot ? prot.unlockChunks : null, steps: rule.inputs[0].steps,
  })
  dump('accept', r, { id, name })
  return r
}
const sealed = owner => ({ issuerId: ID.issuerId, collectionId: ID.collectionId, boxId: ID.boxId, contentRef: ID.contentRef, boxState: 0n, sealNo: L.FIX.SEAL_NO, qpsTemplateHash: PIN, owner })
const opened = owner => ({ ...sealed(owner), boxState: 1n })
const qps = (phase, sealNo, gen, owner, contentRef = ID.contentRef) => ({ owner, phase, sealNo, gen, contentRef, price: 0n, sellerHash: L.ZERO32.slice(0, 40) })
const CONTENT = ID.contentRef
const S1 = QK.Q0.keyId, S2 = QK.Q1.keyId, S3 = QK.Q2.keyId

positive('P1', 'mint: P2PKH-funded transaction creating the SEALED Classic box (release shape: canonical-zero constructor, state in the tail), sealNo 3, template pinned', suite.M, sealed(K.OWNER.publicKey.toString()), { method: 'mint' })
positive('P2', 'transfer sealed: OWNER -> BUYER, state, sealNo and the template pin preserved', suite.T1, sealed(K.BUYER.publicKey.toString()), { method: 'transfer' })
positive('P3', 'open by BUYER: SEALED -> OPENED, irreversible', suite.O1, opened(K.BUYER.publicKey.toString()), { method: 'open' })
positive('P4', 'transfer opened: BUYER -> OWNER', suite.T2, opened(K.OWNER.publicKey.toString()), { method: 'transfer' })
positive('P5', 'upgrade of the transferred SEALED box, signed by the current owner (BUYER): ONE QPS2 output, continuation form, phase SEALED, sealNo 3 and contentRef carried, gen 0, owner := Q0, value 1000 carried whole', suite.U1, qps(Q.PHASE.SEALED, L.FIX.SEAL_NO, 0n, S1, CONTENT), { method: 'upgrade', contract: 'qps2' })
positive('P6', 'cross-contract: QPS2 transfer of the upgraded sealed Box (Qps2Box.move, built with vault/qps2/lib.js), Q0 -> Q1, gen 0 -> 1', suite.X1, qps(Q.PHASE.SEALED, L.FIX.SEAL_NO, 1n, S2), { method: 'move', contract: 'qps2' })
positive('P7', 'upgrade of the OPENED box: phase mapped to QPS2 OPENED, sealNo 3 and contentRef carried, gen 0, owner := Q0', suite.U2, qps(Q.PHASE.OPENED, L.FIX.SEAL_NO, 0n, S1, CONTENT), { method: 'upgrade', contract: 'qps2' })
positive('P8', 'cross-contract: QPS2 transfer of the upgraded OPENED Box, Q0 -> Q1', suite.X2, qps(Q.PHASE.OPENED, L.FIX.SEAL_NO, 1n, S2), { method: 'move', contract: 'qps2' })
positive('P9', 'cross-contract: QPS2 open of the upgraded sealed Box (seal broken by the QPS2 contract), Q0 -> Q1', suite.X3, qps(Q.PHASE.OPENED, L.FIX.SEAL_NO, 1n, S2), { method: 'move', contract: 'qps2' })
positive('P10', 'cross-contract: QPS2 reseal continues the Classic seal number (3 -> 4), Q1 -> Q2', suite.X4, qps(Q.PHASE.SEALED, L.FIX.SEAL_NO + 1n, 2n, S3, L.FIX.MANIFEST2), { method: 'move', contract: 'qps2' })
positive('P11', 'mint in the deploy form (constructor state as literal pushes; recorded, never funded)', suite.MD, sealed(K.OWNER.publicKey.toString()), { method: 'mint' })
positive('P12', 'transfer of the deploy-form box: the contract spends it too (the state is read from the suffix)', suite.TD, sealed(K.BUYER.publicKey.toString()), { method: 'transfer' })
suite.B.forEach((b, i) => positive(`B${i + 1}`, `upgrade of a box minted with sealNo ${b.n} (a boundary of the seal-number encoding)`, b.up, qps(Q.PHASE.SEALED, b.n, 0n, S1), { method: 'upgrade', contract: 'qps2' }))

for (const p of POS) console.log(`${p.id} ${p.ok ? 'OK  ' : 'FAIL'} ${p.name} | ${p.contract} ${p.method} | tx ${p.txBytes} B, txid ${p.txid}, out ${p.outputLockBytes.join('/')} B, rule ${p.rule}, policy ${p.policy}${p.state ? `, state ${JSON.stringify(toStr(p.state)).slice(0, 150)}` : ''}${p.stateMismatch.length ? ` MISMATCH ${p.stateMismatch}` : ''}`)

// the cross-contract lifecycle, one Box: mint -> transfer -> upgrade -> QPS2 transfer -> QPS2 open -> QPS2 reseal,
// and the opened branch: mint -> transfer -> open -> transfer -> upgrade (OPENED) -> QPS2 transfer
const ok = id => (POS.find(p => p.id === id) || {}).ok === true
const LIFECYCLE = [
  { line: 'Classic mint -> transfer -> upgrade (SEALED) -> QPS2 transfer -> QPS2 open -> QPS2 reseal', ids: ['P1', 'P2', 'P5', 'P6', 'P9', 'P10'] },
  { line: 'Classic mint -> transfer -> open -> transfer -> upgrade (OPENED) -> QPS2 transfer', ids: ['P1', 'P2', 'P3', 'P4', 'P7', 'P8'] },
].map(x => ({ ...x, ok: x.ids.every(ok) }))
for (const x of LIFECYCLE) console.log(`LIFECYCLE ${x.ok ? 'ACCEPTED' : 'BROKEN'} ${x.line} [${x.ids.join(' ')}] (rule and policy flags)`)

// ---- negatives: each is an ISOLATED single mutation of an otherwise valid spend ---------------------------------------------
const Vn = BigInt(L.FIX.V)
const boxOf = r => L.readClassic(C, lockOf(r))
const SEALED_BOX = boxOf(suite.M) // owner OWNER
const OPEN_BOX = boxOf(suite.T2) // OPENED, owner OWNER
const OTHER = {
  boxId: sha256Hex(Buffer.from('boxsv42-classic-another-box', 'utf8')),
  issuerId: sha256Hex(Buffer.from('boxsv42-classic-another-issuer', 'utf8')),
  collectionId: sha256Hex(Buffer.from('boxsv42-classic-another-collection', 'utf8')),
  contentRef: Q.FIX.MANIFEST, // another manifest hash
  pin: sha256Hex(Buffer.from('boxsv42-classic-not-the-template', 'utf8')),
  hash160: Q.hash160(K.MALLORY.publicKey.toString()),
}
// the QPS2 output an upgrade of this box produces: import state per G2.md section 4, built by lib.js importGenesis
const good = box => L.qpsOutput(QC, box, QK.Q0.keyId)
// the same state, but built for ANY identity / state (negatives): equal to good() on the fixture identity (checked below)
const script = (box, patch = {}, id = ID) => L.qpsScript(QC, id, Object.assign(L.qpsImportState(box, QK.Q0.keyId), patch))
const UP = (parent, signer, tamper = {}, qpsScript) => {
  const out = tamper.qpsScript ? tamper.qpsScript : (qpsScript ? qpsScript : good(boxOf({ tx: parent })))
  return L.spend(C, { parent, method: 'upgrade', signer: signer || K.OWNER, qpsScript: out, qpsOwner: QK.Q0.keyId, tamper })
}
const TR = (parent, signer, nextOwner, tamper = {}) => L.spend(C, { parent, method: 'transfer', signer, nextOwner, tamper })
const OPN = (parent, signer, tamper = {}) => L.spend(C, { parent, method: 'open', signer, tamper })
const MUT = (K.MALLORY.publicKey.toString())
const mutate = (s, at, fn) => L.bsv.Script.fromBuffer(Buffer.from(s.toBuffer().map((b, i) => (i >= at[0] && i < at[1] ? fn(b, i) : b))))
const flip = at => s => mutate(s, [at, at + 1], b => b ^ 0xff)
const minted = (pin, patch = {}, id = ID) => L.mint(C, id, L.classicState(K.OWNER, { qpsTemplateHash: pin, ...patch }), L.FIX.V).tx
// a continuation output whose state no valid transition can reach (the suffix is rewritten off chain)
const withState = (parentTx, patch) => {
  const inst = C.fromHex(parentTx.outputs[0].script.toHex())
  const tx = new L.bsv.Transaction(parentTx.uncheckedSerialize())
  tx.outputs[0].setScript(inst.getNewStateScript(Object.assign(L.pickState(L.readClassic(C, parentTx.outputs[0].script)), patch)))
  return tx
}
const deployForm = (id, state) => new QC(Q.NETWORK, id.issuerId, id.collectionId, id.boxId, state.owner, state.phase, state.sealNo, state.gen, state.contentRef, state.price, state.sellerHash).lockingScript
const setVersionByte = s => { const b = Buffer.from(s.toBuffer()); b[b.length - 1] = 0x01; return L.bsv.Script.fromBuffer(b) }
const bumpStateLen = s => { const b = Buffer.from(s.toBuffer()); b.writeUInt32LE(b.readUInt32LE(b.length - 5) + 1, b.length - 5); return L.bsv.Script.fromBuffer(b) }
const truncate = s => L.bsv.Script.fromBuffer(s.toBuffer().slice(0, -1))
const extend = s => L.bsv.Script.fromBuffer(Buffer.concat([s.toBuffer(), Buffer.from([0x00])]))
const ownerLiteral = (id, state) => L.qpsOwnerLiteralScript(QC, id, state)
// another collection's template, with THIS box's boxId: what a mis-pinned Classic box (pin = that template's
// masked hash) could otherwise be upgraded into
const ID_OTHER_ISSUER = { ...ID, issuerId: OTHER.issuerId }
const ID_OTHER_COLLECTION = { ...ID, collectionId: OTHER.collectionId }
const R_ = id => ({ rule: id })
const SIG = m => ({ sig: m })
const OUT = m => ({ outputs: m })
const GADGET = m => ({ gadget: m })
const surplus = tx => { tx.inputs[0].setScript(Buffer.concat([Buffer.from([0x00]), tx.inputs[0].script.toBuffer()])) }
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

const NEG = [
  // ---- template pin ----
  { id: 'U01', name: 'wrong pin: the Classic box was minted with another template hash', build: () => UP(minted(OTHER.pin)), expect: R_('qps-template-hash'), sabotage: 'qps-template-hash' },
  { id: 'U02', name: 'modified QPS2 code region (one byte of the code flipped outside the identity and genesis slots), right pin', build: () => UP(suite.M.tx, null, { qpsScript: flip(6000)(good(SEALED_BOX)) }), expect: R_('qps-template-hash'), sabotage: 'qps-template-hash' },
  { id: 'U03', name: 'boxId mismatch: the QPS2 output carries another boxId (same collection, so the same masked template hash)', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, {}, { ...ID, boxId: OTHER.boxId }) }), expect: R_('qps-boxid'), sabotage: 'qps-boxid' },
  { id: 'U04', name: 'issuer mismatch, mis-pinned box: pin = the masked hash of another issuer\'s template; that template carries this box\'s boxId', build: () => UP(minted(L.maskedTemplateHash(script(SEALED_BOX, {}, ID_OTHER_ISSUER), EV)), null, { qpsScript: script(SEALED_BOX, {}, ID_OTHER_ISSUER) }), expect: R_('qps-issuer'), sabotage: 'qps-issuer' },
  { id: 'U05', name: 'issuer mismatch, right pin: the output of another issuer\'s template (the template hash is the second guard)', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, {}, ID_OTHER_ISSUER) }), expect: R_('qps-issuer'), sabotage: 'qps-issuer', redundant: true },
  { id: 'U06', name: 'collection mismatch, mis-pinned box: pin = the masked hash of another collection\'s template', build: () => UP(minted(L.maskedTemplateHash(script(SEALED_BOX, {}, ID_OTHER_COLLECTION), EV)), null, { qpsScript: script(SEALED_BOX, {}, ID_OTHER_COLLECTION) }), expect: R_('qps-collection'), sabotage: 'qps-collection' },
  { id: 'U07', name: 'collection mismatch, right pin (second guard: the template hash)', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, {}, ID_OTHER_COLLECTION) }), expect: R_('qps-collection'), sabotage: 'qps-collection', redundant: true },
  { id: 'U08', name: 'non-canonical genesis literals, mis-pinned box: pin = the masked hash of the OWNER-LITERAL shape (first owner key ID in the code region)', build: () => UP(minted(L.maskedTemplateHash(ownerLiteral(ID, L.qpsImportState(SEALED_BOX, QK.Q0.keyId)), EV)), null, { qpsScript: ownerLiteral(ID, L.qpsImportState(SEALED_BOX, QK.Q0.keyId)) }), expect: R_('qps-genesis-zero'), sabotage: 'qps-genesis-zero' },
  { id: 'U09', name: 'non-canonical genesis literals, right pin: the owner-literal shape (second guard: the template hash)', build: () => UP(suite.M.tx, null, { qpsScript: ownerLiteral(ID, L.qpsImportState(SEALED_BOX, QK.Q0.keyId)) }), expect: R_('qps-genesis-zero'), sabotage: 'qps-genesis-zero', redundant: true },
  // ---- witness key ID and script shape ----
  { id: 'U10', name: 'zero QPS2 owner key ID (witness and tail)', build: () => L.spend(C, { parent: suite.M.tx, method: 'upgrade', signer: K.OWNER, qpsScript: script(SEALED_BOX, { owner: L.ZERO32 }), qpsOwner: L.ZERO32 }), expect: R_('qps-owner-nonzero'), sabotage: 'qps-owner-nonzero' },
  { id: 'U11', name: 'script length: the QPS2 DEPLOY form as the upgrade output (genesis tail, not a continuation)', build: () => UP(suite.M.tx, null, { qpsScript: deployForm(ID, L.qpsImportState(SEALED_BOX, QK.Q0.keyId)) }), expect: R_('qps-script-length'), sabotage: 'qps-script-length', redundant: true },
  { id: 'U12', name: 'script length: the QPS2 script truncated by one byte', build: () => UP(suite.M.tx, null, { qpsScript: truncate(good(SEALED_BOX)) }), expect: R_('qps-script-length'), sabotage: 'qps-script-length', redundant: true },
  { id: 'U13', name: 'script length: one byte appended to the QPS2 script', build: () => UP(suite.M.tx, null, { qpsScript: extend(good(SEALED_BOX)) }), expect: R_('qps-script-length'), sabotage: 'qps-script-length', redundant: true },
  // ---- carried state ----
  { id: 'U14', name: 'witnessed key ID (Q1) differs from the owner in the tail (Q0)', build: () => L.spend(C, { parent: suite.M.tx, method: 'upgrade', signer: K.OWNER, qpsScript: good(SEALED_BOX), qpsOwner: QK.Q1.keyId }), expect: R_('qps-owner-phase'), sabotage: 'qps-owner-phase' },
  { id: 'U15', name: 'phase mapping: an OPENED Classic box upgraded with phase SEALED in the tail', build: () => UP(suite.T2.tx, null, { qpsScript: script(OPEN_BOX, { phase: Q.PHASE.SEALED }) }), expect: R_('qps-owner-phase'), sabotage: 'qps-owner-phase' },
  { id: 'U16', name: 'phase mapping: a SEALED Classic box upgraded with phase OPENED in the tail', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, { phase: Q.PHASE.OPENED }) }), expect: R_('qps-owner-phase'), sabotage: 'qps-owner-phase' },
  { id: 'U17', name: 'sealNo not carried (Classic 3, tail 4)', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, { sealNo: L.FIX.SEAL_NO + 1n }) }), expect: R_('qps-sealno'), sabotage: 'qps-sealno' },
  { id: 'U18', name: 'contentRef not carried (another manifest hash in the tail)', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, { contentRef: OTHER.contentRef }) }), expect: R_('qps-contentref'), sabotage: 'qps-contentref' },
  { id: 'U19', name: 'gen 1 in the tail (not a genesis)', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, { gen: 1n }) }), expect: R_('qps-gen-zero'), sabotage: 'qps-gen-zero' },
  { id: 'U20', name: 'a listed Box in the tail (price 700, sellerHash set): the price encoding lengthens the tail, so the length check is the first guard and the unlisted rule the second', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, { price: Q.FIX.PRICE, sellerHash: Q.FIX.SELLER_HASH160 }) }), expect: R_('qps-script-length'), sabotage: 'qps-script-length', redundant: true },
  { id: 'U21', name: 'sellerHash set while price is 0', build: () => UP(suite.M.tx, null, { qpsScript: script(SEALED_BOX, { sellerHash: Q.FIX.SELLER_HASH160 }) }), expect: R_('qps-tail-canonical'), sabotage: 'qps-tail-canonical' },
  { id: 'U22', name: 'state tail format version 01', build: () => UP(suite.M.tx, null, { qpsScript: setVersionByte(good(SEALED_BOX)) }), expect: R_('qps-tail-canonical'), sabotage: 'qps-tail-canonical' },
  { id: 'U23', name: 'state length field of the tail off by one', build: () => UP(suite.M.tx, null, { qpsScript: bumpStateLen(good(SEALED_BOX)) }), expect: R_('qps-tail-canonical'), sabotage: 'qps-tail-canonical' },
  // ---- the Classic box itself ----
  { id: 'U24', name: 'Classic box with sealNo 0 (constructed state) cannot be upgraded', build: () => UP(withState(suite.M.tx, { sealNo: 0n }), null, { qpsScript: script({ ...SEALED_BOX, sealNo: 0n }) }), expect: R_('upgrade-sealno-min'), sabotage: 'upgrade-sealno-min' },
  { id: 'U25', name: 'Classic box without a content commitment (minted with contentRef 0)', build: () => { const tx = minted(PIN, {}, { ...ID, contentRef: L.ZERO32 }); return UP(tx, null, { qpsScript: script(boxOf({ tx })) }) }, expect: R_('upgrade-contentref'), sabotage: 'upgrade-contentref' },
  { id: 'U26', name: 'Classic box in unknown state 2 (constructed)', build: () => UP(withState(suite.M.tx, { boxState: 2n }), null, { qpsScript: script({ ...SEALED_BOX, boxState: 2n }) }), expect: R_('upgrade-boxstate'), sabotage: 'upgrade-boxstate' },
  // ---- owner signature ----
  { id: 'U27', name: 'upgrade without the owner signature: signed by another key', build: () => UP(suite.M.tx, K.MALLORY), expect: SIG('upgrade'), sabotage: 'sig-upgrade' },
  { id: 'U28', name: 'upgrade with an empty signature (also rejected by the non-empty-signature replacement the sabotage child compiles)', build: () => UP(suite.M.tx, null, { sig: '' }), expect: SIG('upgrade'), sabotage: 'sig-upgrade', redundant: true },
  { id: 'U29', name: 'former owner (OWNER) upgrades the box after transferring it to BUYER', build: () => UP(suite.T1.tx, K.OWNER), expect: SIG('upgrade'), sabotage: 'sig-upgrade' },
  // ---- outputs ----
  { id: 'U30', name: 'two QPS2 outputs (999 + 1 sats)', build: () => UP(suite.M.tx, null, { boxValue: Vn - 1n, extraOutput: Q.output(good(SEALED_BOX), 1) }), expect: OUT('upgrade'), sabotage: 'outputs-upgrade' },
  { id: 'U31', name: 'value not preserved: the QPS2 output carries 999 of 1000 sats, the rest paid into the change output', build: () => UP(suite.M.tx, null, { boxValue: Vn - 1n }), expect: OUT('upgrade'), sabotage: 'outputs-upgrade' },
  { id: 'U32', name: 'the QPS2 output plus an extra P2PKH output of 1 sat', build: () => UP(suite.M.tx, null, { boxValue: Vn - 1n, extraOutput: Q.output(Q.p2pkh(OTHER.hash160), 1) }), expect: OUT('upgrade'), sabotage: 'outputs-upgrade' },
  { id: 'U33', name: 'fee change output 1 sat larger than the change amount the contract rebuilds from its witness', build: () => { const c = UP(suite.M.tx).change; return UP(suite.M.tx, null, { change: c + 1n, changeArg: c }) }, expect: OUT('upgrade'), sabotage: 'outputs-upgrade' },
  { id: 'U34', name: 'the upgrade transaction presented through transfer (selector confusion: another argument order)', build: () => UP(suite.M.tx, null, { selector: 0 }), expect: { sigcheck: 'transfer' } },
  { id: 'U35', name: 'a transfer transaction presented through upgrade (selector confusion: fewer witness items than upgrade reads)', build: () => TR(suite.M.tx, K.OWNER, MUT, { selector: 2 }), expect: { stack: 'upgrade' } },
  // ---- OP_PUSH_TX and policy ----
  { id: 'U36', name: 'preimage tampered: input value rewritten', build: () => UP(suite.M.tx, null, { preimage: { field: 'value' } }), expect: GADGET('upgrade') },
  { id: 'U37', name: 'preimage tampered: sighash type 01 instead of 41', build: () => UP(suite.M.tx, null, { preimage: { field: 'sighashType' } }), expect: GADGET('upgrade') },
  { id: 'U38', name: 'preimage tampered: nVersion 1 inside the preimage', build: () => UP(suite.M.tx, null, { preimage: { field: 'nVersion', with: 1 } }), expect: GADGET('upgrade') },
  { id: 'U39', name: 'surplus stack item: accepted at rule flags, rejected by CLEANSTACK', build: () => UP(suite.M.tx, null, { afterSign: surplus }), gate: 'SCRIPT_ERR_CLEANSTACK' },
  { id: 'U40', name: 'non-minimal push: accepted at rule flags, rejected by MINIMALDATA', build: () => UP(suite.M.tx, null, { afterSign: nonMinimal }), gate: 'SCRIPT_ERR_MINIMALDATA' },
  { id: 'U41', name: 'unknown public-method selector 3', build: () => UP(suite.M.tx, null, { selector: 3 }), expect: { rejected: true } },
  // ---- VAULT-0001 lifecycle preserved ----
  { id: 'L01', name: 'transfer signed by a non-owner', build: () => TR(suite.M.tx, K.MALLORY, MUT), expect: SIG('transfer'), sabotage: 'sig-transfer' },
  { id: 'L02', name: 'open signed by a non-owner', build: () => OPN(suite.M.tx, K.MALLORY), expect: SIG('open'), sabotage: 'sig-open' },
  { id: 'L03', name: 'former owner (OWNER) transfers after transferring to BUYER', build: () => TR(suite.T1.tx, K.OWNER, MUT), expect: SIG('transfer'), sabotage: 'sig-transfer' },
  { id: 'L04', name: 'former owner (OWNER) opens after transferring to BUYER', build: () => OPN(suite.T1.tx, K.OWNER), expect: SIG('open'), sabotage: 'sig-open' },
  { id: 'L05', name: 'open twice', build: () => OPN(suite.O1.tx, K.BUYER), expect: R_('open-phase'), sabotage: 'open-phase' },
  { id: 'L06', name: 'reseal by a tampered transfer (successor boxState SEALED of an opened box)', build: () => TR(suite.O1.tx, K.BUYER, K.BUYER.publicKey.toString(), { stateOverride: { boxState: 0n } }), expect: OUT('transfer'), sabotage: 'outputs-transfer' },
  { id: 'L07', name: 'transfer that rewrites the template pin in the successor', build: () => TR(suite.M.tx, K.OWNER, K.BUYER.publicKey.toString(), { stateOverride: { qpsTemplateHash: OTHER.pin } }), expect: OUT('transfer'), sabotage: 'outputs-transfer' },
  { id: 'L08', name: 'transfer that rewrites sealNo in the successor (3 -> 4)', build: () => TR(suite.M.tx, K.OWNER, K.BUYER.publicKey.toString(), { stateOverride: { sealNo: L.FIX.SEAL_NO + 1n } }), expect: OUT('transfer'), sabotage: 'outputs-transfer' },
  { id: 'L09', name: 'transfer with the Box value not preserved (999 sats, the rest to change)', build: () => TR(suite.M.tx, K.OWNER, K.BUYER.publicKey.toString(), { boxValue: Vn - 1n }), expect: OUT('transfer'), sabotage: 'outputs-transfer' },
  { id: 'L10', name: 'open with the Box value not preserved', build: () => OPN(suite.M.tx, K.OWNER, { boxValue: Vn - 1n }), expect: OUT('open'), sabotage: 'outputs-open' },
  { id: 'L11', name: 'open creating a second Classic output (fan-out)', build: () => OPN(suite.M.tx, K.OWNER, { boxValue: Vn - 1n, extraOutput: Q.output(lockOf(suite.M), 1) }), expect: OUT('open'), sabotage: 'outputs-open' },
  { id: 'L12', name: 'transfer of a box in unknown state 2 (constructed)', build: () => TR(withState(suite.M.tx, { boxState: 2n }), K.OWNER, K.BUYER.publicKey.toString()), expect: R_('transfer-boxstate'), sabotage: 'transfer-boxstate' },
  { id: 'L13', name: 'a transfer transaction presented through open (selector confusion: another argument order)', build: () => TR(suite.M.tx, K.OWNER, MUT, { selector: 1 }), expect: { sigcheck: 'open' } },
]
const SAB_IDS = id => NEG.filter(n => n.sabotage === id).map(n => n.id)
for (const n of NEG) {
  if (n.sabotage && !SABOTAGE[n.sabotage]) throw new Error('negative ' + n.id + ': unknown sabotage ' + n.sabotage)
  if (n.expect && n.expect.rule && !RULE[n.expect.rule]) throw new Error('negative ' + n.id + ': rule ' + n.expect.rule + ' is not in RULE')
  if (n.expect && n.expect.rule && SABOTAGE[n.expect.rule].kind !== undefined) throw new Error('negative ' + n.id + ': a replaced check cannot be located')
}

// rule check -> the opcode(s) the sabotage variant lacks (release coordinates). Filled by the differential, or in
// --fast from the last full run's evidence when the artifact is unchanged.
let pcOf = {}
if (fast && !sabotage) {
  const prev = path.join(__dirname, 'evidence', 'vault-classic-vectors.json')
  if (fs.existsSync(prev)) {
    const e = JSON.parse(fs.readFileSync(prev, 'utf8'))
    if (e.template && e.checkPcs && e.template.artifactMd5 === md5(path.join(__dirname, artRel))) pcOf = e.checkPcs
    else console.log('NOTE --fast: evidence/vault-classic-vectors.json was produced by another artifact; rule checks are asserted by error class only')
  } else console.log('NOTE --fast: no evidence from a full run; rule checks are asserted by error class only')
}
for (const [id, pcs] of Object.entries(pcOf)) for (const pc of pcs) if (RULE[id]) loc.setName(pc, RULE[id][0])

function runNegative(n) {
  const r = n.build()
  dump(n.gate ? 'reject-policy' : 'reject', r, { id: n.id, name: n.name })
  const rule = Q.verifyTraced(r.tx, r.parents, RULE_FLAGS)
  const at = rule.at || {}
  const sel = r.tx.inputs[0].script.chunks.slice(-1)[0].opcodenum // the public-method selector: the last unlock item
  const selector = sel >= 0x51 && sel <= 0x60 ? sel - 0x50 : sel === 0 ? 0 : -1
  const method = METHODS[selector] === undefined ? 'selector ' + (selector < 0 ? sel : selector) : METHODS[selector]
  const m = METHODS.indexOf(method)
  const rec = { id: n.id, name: n.name, method, selector, sabotage: n.sabotage || null, redundant: !!n.redundant, gate: n.gate || null, ...sizes(r), rule: { success: rule.success, error: rule.error || null, pc: at.pc != null ? at.pc : null, opcode: at.opcode || null, steps: at.steps != null ? at.steps : null } }
  if (n.gate) {
    const policy = Q.verify(r.tx, r.parents, POLICY_FLAGS)
    rec.policy = { success: policy.success, error: policy.error || null }
    rec.ok = rule.success && !policy.success && policy.error === n.gate
    rec.why = rec.ok ? null : `rule ${rule.success} (want accepted), policy ${policy.error} (want ${n.gate})`
    return rec
  }
  rec.check = rule.success ? null : loc.label(at.pc, rule.error, selector)
  if (sabotage) { // child run: with that one check reverted the vector must now be ACCEPTED, or stay rejected (redundant)
    rec.ok = n.redundant ? !rule.success : rule.success
    rec.why = rec.ok ? null : (n.redundant ? 'no longer rejected by the second guard: ACCEPTED' : `still rejected: ${rule.error} @${at.pc} [${rec.check}]`)
    return rec
  }
  const e = n.expect
  const got = rule.success ? 'ACCEPTED' : `${rule.error} @${at.pc} [${rec.check}]`
  if (e.rule) {
    const want = pcOf[e.rule]
    rec.derived = !!want
    rec.ok = !rule.success && (want ? want.includes(at.pc) : rule.error === RULE[e.rule][1])
    rec.why = rec.ok ? null : `got ${got}, want ${RULE[e.rule][0]}${want ? ` (pc ${want.join('/')})` : ' by error class ' + RULE[e.rule][1]}`
  } else if (e.sig) {
    rec.ok = !rule.success && rule.error === SIG_ERR && at.pc === loc.sig[METHODS.indexOf(e.sig)]
    rec.why = rec.ok ? null : `got ${got}, want ${SIG_ERR} at the OP_CHECKSIGVERIFY of ${e.sig} (pc ${loc.sig[METHODS.indexOf(e.sig)]})`
  } else if (e.outputs) {
    rec.ok = !rule.success && rule.error === OUTPUTS_ERR && m === METHODS.indexOf(e.outputs)
    rec.why = rec.ok ? null : `got ${got}, want ${OUTPUTS_ERR} in ${e.outputs}`
  } else if (e.gadget) {
    rec.ok = !rule.success && m === METHODS.indexOf(e.gadget) && at.pc >= loc.body[m] && at.pc < loc.sig[m]
    rec.why = rec.ok ? null : `got ${got}, want a rejection inside the OP_PUSH_TX gadget of ${e.gadget} (pcs ${loc.body[m]}..${loc.sig[m] - 1})`
  } else if (e.sigcheck) {
    // the unlock of one method presented to another: the argument order does not fit, and the other method's
    // signature check is where it dies (a non-DER item where that method expects its signature argument)
    rec.ok = !rule.success && m === METHODS.indexOf(e.sigcheck) && at.pc === loc.sig[m] && /SIG|CHECKSIG/.test(rule.error)
    rec.why = rec.ok ? null : `got ${got}, want a signature-check failure at the OP_CHECKSIGVERIFY of ${e.sigcheck}`
  } else if (e.stack) {
    // fewer witness items than that method reads: the stack runs out before any check
    rec.ok = !rule.success && m === METHODS.indexOf(e.stack) && rule.error === 'SCRIPT_ERR_INVALID_STACK_OPERATION' && at.pc < loc.sig[m]
    rec.why = rec.ok ? null : `got ${got}, want SCRIPT_ERR_INVALID_STACK_OPERATION inside ${e.stack} before its signature check`
  } else {
    rec.ok = !rule.success
    rec.why = rec.ok ? null : 'ACCEPTED at rule flags'
  }
  return rec
}
let negs = []

// ---- child run: one sabotage variant --------------------------------------------------------------------------------------
if (sabotage) {
  negs = NEG.filter(n => n.sabotage === sabotage).map(runNegative)
  let pcs = []
  try {
    const st = L.pickState(L.readClassic(C, lockOf(suite.M)))
    pcs = Q.removedChecks(L.classicScript(L.loadClassic(), ID, st), L.classicScript(C, ID, st))
    if (KIND[sabotage] === 'rule' && pcs.length === 0) throw new Error('the variant is not the release script minus one assert block')
  } catch (e) {
    console.log(`SABOTAGE ${sabotage} FAILED locate: ${e.message}`)
    process.exit(1)
  }
  const ids = SAB_IDS(sabotage)
  const chainOk = POS.every(p => p.ok)
  const vectorsOk = negs.every(n => n.ok)
  const goodRun = ids.length > 0 && chainOk && vectorsOk
  const nonRedundant = negs.filter(n => !n.redundant).length
  const vectors = nonRedundant === 0 ? 'every vector is still rejected by its second guard' : nonRedundant === negs.length ? 'the vectors are accepted' : 'the non-redundant vectors are accepted, the redundant ones still rejected'
  const what = (KIND[sabotage] === 'rule' ? 'located as expected; ' : '') + vectors + '; the valid chain still passes'
  console.log(`SABOTAGE ${sabotage} ${goodRun ? 'OK' : 'FAILED'} ${ids.join(',')} ${goodRun ? what : 'NOT as expected'} removedCheck ${pcs.join(',') || '-'}`)
  if (!goodRun) {
    for (const p of POS) if (!p.ok) console.log(`   ${p.id} ok=${p.ok} ${p.rule} ${p.stateMismatch.length ? 'STATE MISMATCH ' + p.stateMismatch : ''}`)
    for (const n of negs) console.log(`   ${n.id} ok=${n.ok} redundant=${n.redundant} ${n.why}`)
    process.exit(1)
  }
  process.exit(0)
}

// ---- main run: the sabotage differential locates every rule check, then the negatives are judged ----------------------
const sab = []
if (!fast) {
  fs.rmSync(path.join(__dirname, 'artifacts', 'sabotage'), { recursive: true, force: true }) // only the variants of this run remain
  fs.mkdirSync(path.join(__dirname, 'artifacts', 'sabotage'), { recursive: true })
  for (const id of [...new Set(NEG.filter(n => n.sabotage).map(n => n.sabotage))]) {
    const t0 = Date.now()
    const c1 = cp.spawnSync(process.execPath, ['compile.js', '--sabotage', id], { cwd: __dirname, encoding: 'utf8', maxBuffer: 16 << 20 })
    const c2 = c1.status === 0 ? cp.spawnSync(process.execPath, ['vectors.js', '--sabotage', id], { cwd: __dirname, encoding: 'utf8', maxBuffer: 16 << 20 }) : { status: 1, stdout: '', stderr: c1.stderr }
    const line = c2.stdout.split('\n').find(l => l.startsWith('SABOTAGE ')) || null
    const m = line ? /\bremovedCheck ([\d,]+|-)\s*$/.exec(line) : null
    const pcs = m && m[1] !== '-' ? m[1].split(',').map(Number) : []
    if (c1.status === 0 && c2.status === 0 && (KIND[id] !== 'rule' || pcs.length)) pcOf[id] = pcs
    // timings stay in the console line only: the committed evidence is reproducible byte for byte
    sab.push({ id, kind: KIND[id], vectors: SAB_IDS(id), removedCheckPc: pcs.length ? pcs : null, ok: c1.status === 0 && c2.status === 0, line })
    console.log(line ? `${line} (${Date.now() - t0} ms)` : `SABOTAGE ${id} FAILED\n${c1.stderr}${c2.stderr}`)
    const detail = c2.stdout.split('\n').filter(l => l.startsWith('   ')).slice(0, 12).join('\n')
    if (detail) console.log(detail)
  }
  for (const [id, pcs] of Object.entries(pcOf)) for (const pc of pcs) if (RULE[id]) loc.setName(pc, RULE[id][0])
}
negs = NEG.map(runNegative)

// ---- guards of the harness itself (not Script) ----------------------------------------------------------------------------
// the generalized QPS2 builder used by the negatives is not a second implementation of the release shape
const BUILDERS = []
function builder(id, name, fn, want) {
  let got = null
  try { fn() } catch (e) { got = e.message }
  BUILDERS.push({ id, name, ok: got !== null && got.includes(want), error: got })
}
const SAME = L.qpsScript(QC, ID, L.qpsImportState(SEALED_BOX, QK.Q0.keyId))
BUILDERS.push({ id: 'H1', name: 'the generalized QPS2 builder equals vault/qps2/lib.js importGenesis byte for byte on the fixture identity', ok: SAME.toHex() === good(SEALED_BOX).toHex(), error: null })
BUILDERS.push({ id: 'H2', name: 'a second QPS2 boxId does not occur twice in the code region of a negative\'s output (the template hash alone could not tell it)', ok: (() => { const b = script(SEALED_BOX, {}, { ...ID, boxId: OTHER.boxId }).toBuffer().slice(0, EV.codeBytes); let n = 0; for (let i = b.indexOf(L.h(OTHER.boxId)); i >= 0; i = b.indexOf(L.h(OTHER.boxId), i + 1)) n++; return n === 1 })(), error: null })
builder('H3', 'import with a mismatched boxId: vault/qps2/lib.js refuses', () => L.qpsOutput(QC, { ...SEALED_BOX, boxId: OTHER.boxId }, QK.Q0.keyId), 'boxId does not match')
builder('H4', 'import with sealNo 0: vault/qps2/lib.js refuses', () => L.qpsOutput(QC, { ...SEALED_BOX, sealNo: 0n }, QK.Q0.keyId), 'sealNo >= 1')
builder('H5', 'import of a Classic box in an unknown phase: vault/qps2/lib.js refuses', () => L.qpsOutput(QC, { ...SEALED_BOX, boxState: 2n }, QK.Q0.keyId), 'SEALED')
// the Script encoder of the seal number against scryptlib's serialization: every boundary length
const enc = n => { const s = L.qpsScript(QC, ID, L.qpsImportState({ ...SEALED_BOX, sealNo: n }, QK.Q0.keyId)).toBuffer(); const t = s.slice(EV.codeBytes); return t.slice(36, 36 + 1 + t[36]).toString('hex') }
const intMin = n => { const bytes = n === 0n ? Buffer.from([0]) : Buffer.from(new L.bsv.crypto.BN(n).toSM({ endian: 'little' }).toString('hex'), 'hex'); return Buffer.concat([Buffer.from([bytes.length]), bytes]).toString('hex') }
const encOk = L.SEAL_BOUNDARIES.concat(L.SEAL_BOUNDARIES.map(n => n - 1n).filter(n => n > 0n)).every(n => enc(n) === intMin(n))
BUILDERS.push({ id: 'H6', name: 'scryptlib writes the seal number as <length><little-endian> (minimal, sign byte when the top bit is set), the encoding the contract rebuilds', ok: encOk, error: null })
// the locator's method regions are the regions the dispatch really selects: what the VM executes for a valid
// transfer, open and upgrade stays in the shared prologue and in that method's own body
const execOf = r => { const res = Q.verifyTraced(r.tx, r.parents, RULE_FLAGS); return res.success ? res.inputs[0].exec : [] }
BUILDERS.push({ id: 'H7', name: 'the compiled lock has the dispatch shape the locator reads (three methods, gadget, signature check, body order)', ok: loc.wellFormed, error: null })
BUILDERS.push({ id: 'H8', name: 'a valid transfer, open and upgrade executes no other method\'s body (the locator\'s body boundaries are the dispatch boundaries)', ok: ['T1', 'O1', 'U1'].every((k, m) => { const ex = execOf(suite[k]); return ex.length > 0 && loc.executedOnlyIn(m, ex) }), error: null })

// ---- evidence -------------------------------------------------------------------------------------------------------------
const artPath = path.join(__dirname, artRel)
const artMd5 = md5(artPath)
const deployLock = suite.MD.script.toBuffer().length
const contLock = lockOf(suite.M).toBuffer().length
const template = {
  artifactMd5: artMd5, deployLockBytes: deployLock, continuationLockBytes: contLock,
  codePartBytes: C.fromHex(lockOf(suite.M).toHex()).codePart.toBuffer().length,
  chunks: lockOf(suite.M).chunks.length, locator: { checksigVerify: loc.sig, gadgetStarts: loc.starts },
  deployCodePartSha256: sha256Hex(C.fromHex(suite.MD.script.toHex()).codePart.toBuffer()),
  continuationCodePartSha256: sha256Hex(C.fromHex(lockOf(suite.M).toHex()).codePart.toBuffer()),
}
const out = {
  artifact: artRel.replace(/\\/g, '/'), flags: { rule: RULE_FLAGS, policy: POLICY_FLAGS }, template, layout: facts,
  qps2: { artifactMd5: md5(L.QPS_ARTIFACT), maskedTemplateHash: PIN, codeRegionBytes: EV.codeBytes },
  positives: POS, lifecycle: LIFECYCLE, negatives: negs, builders: BUILDERS, checkPcs: toStr(pcOf),
}
if (!fast) {
  const after = md5(path.join(__dirname, 'artifacts', 'vault-classic.json'))
  if (after !== artMd5) throw new Error('release artifact changed during the variant runs')
}
out.sabotage = sab
const ruleIds = Object.keys(RULE)
const posOk = POS.every(p => p.ok) && LIFECYCLE.every(x => x.ok)
const negOk = negs.every(n => n.ok)
const located = ruleIds.filter(id => (pcOf[id] || []).length)
const sabOk = fast || (sab.every(s => s.ok) && located.length === ruleIds.length)
const buildOk = BUILDERS.every(b => b.ok)
out.summary = {
  positives: `${POS.filter(p => p.ok).length}/${POS.length}`, negatives: `${negs.filter(n => n.ok).length}/${negs.length}`,
  ruleChecksLocated: `${located.length}/${ruleIds.length}`, sabotage: fast ? 'skipped (--fast)' : `${sab.filter(s => s.ok).length}/${sab.length}`,
  layout: `${facts.rows.filter(r => r.ok).length}/${facts.rows.length}`, harness: `${BUILDERS.filter(b => b.ok).length}/${BUILDERS.length}`,
}
// the committed evidence is always from a full run: a --fast run (no variant compiles) writes its own file
const EV_FILE = fast && !sabotage ? 'vault-classic-vectors.fast.json' : 'vault-classic-vectors.json'
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', EV_FILE), JSON.stringify(toStr(out), null, 1) + '\n')
if (DUMP) {
  const target = path.resolve(process.env.CLASSIC_DUMP)
  fs.mkdirSync(path.dirname(target), { recursive: true })
  fs.writeFileSync(target, JSON.stringify({ format: 'boxsv-vault-0004-raw-vectors', version: 1, artifactMd5: artMd5, flags: { rule: RULE_FLAGS, policy: POLICY_FLAGS }, note: 'Raw bytes of what this run verified. expect: accept | reject (at the rule flags) | reject-policy (accepted at the rule flags, rejected at the policy flags). Each vector: tx (signed, hex), parents (hex, one per input), inputs (per-input outputIndex and lock size).', vectors: DUMP }) + '\n')
  console.log(`DUMP ${DUMP.length} vectors -> ${target}`)
}

for (const n of negs) console.log(`${n.id} ${n.ok ? 'OK  ' : 'FAIL'} ${n.name} | ${n.method} | tx ${n.txBytes} B | ${n.gate ? `rule ${n.rule.success ? 'accepted' : n.rule.error}, policy ${n.policy.error}` : `${n.rule.error} at pc ${n.rule.pc} (${n.rule.opcode}) [${n.check}]${n.derived === true ? ' (located)' : n.derived === false ? ' (error class only)' : ''}`}${n.why ? ` | ${n.why}` : ''}`)
for (const b of BUILDERS) console.log(`${b.id} ${b.ok ? 'OK  ' : 'FAIL'} ${b.name}${b.error ? ` | refused: ${b.error}` : ''}`)
for (const r of facts.rows) console.log(`${r.ok ? 'ok  ' : 'FAIL'} layout ${r.what}`)
console.log(`VAULT-0004 lock: deploy ${deployLock} B, continuation ${contLock} B, codePart ${template.codePartBytes} B sha256 ${template.continuationCodePartSha256}; Classic input: transfer unlock ${POS.find(p => p.id === 'P2').inputs[0].unlockBytes} B, open unlock ${POS.find(p => p.id === 'P3').inputs[0].unlockBytes} B, upgrade unlock ${POS.find(p => p.id === 'P5').inputs[0].unlockBytes} B (${POS.find(p => p.id === 'P5').unlockChunks} pushes)`)
console.log(`SUMMARY positives ${out.summary.positives} negatives ${out.summary.negatives} ruleChecksLocated ${out.summary.ruleChecksLocated} sabotage ${out.summary.sabotage} layout ${out.summary.layout} harness ${out.summary.harness} ruleFlags ${RULE_FLAGS} policyFlags ${POLICY_FLAGS} artifactMd5 ${artMd5} lock(deploy) ${deployLock}B lock(continuation) ${contLock}B`)
const pass = posOk && negOk && sabOk && buildOk && layoutOk && loc.wellFormed
console.log(pass ? 'VAULT-0004 VECTORS PASS' : 'VAULT-0004 VECTORS FAIL')
process.exit(pass ? 0 : 1)
