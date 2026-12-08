'use strict'
// VAULT-0004 CLASSIC HARNESS — BoxSV #42, design/issue42/G2.md slice 5 (the Classic `upgrade` transition).
// LOCAL ONLY. Synthetic UTXOs, the suite's own disposable deterministic scalars and Lamport fixtures
// (NEVER FUND), serialized Script VM. No network, no broadcast, no funded keys.
//
// The VM boundary (flags, interpreter, UTXO handling, the traced verify that reports the failing opcode),
// the QPS2 builders (importGenesis, spend), the QPS2 fixtures and the sabotage locator (removedChecks)
// are vault/qps2/lib.js, REQUIRED HERE UNCHANGED. Added in this file: the Classic mint and spend
// builders, the QPS2 output builders the upgrade vectors need (any identity, any state, the shapes a
// negative uses), the QPS2 layout as published by vault/qps2/template.js and cross-checked against the
// QPS2 artifact and the constants compiled into vault-classic.ts, and the shared chain.
const path = require('path')
const fs = require('fs')
const crypto = require('crypto')
const Q = require('../qps2/lib') // the QPS2 harness: S, bsv, verify, verifyTraced, spend, importGenesis, ...
const { S, bsv } = Q
const CL = __dirname

const sha256Hex = buf => crypto.createHash('sha256').update(buf).digest('hex')
const md5Hex = p => crypto.createHash('md5').update(fs.readFileSync(p)).digest('hex')
const toStr = o => JSON.parse(JSON.stringify(o, (k, v) => (typeof v === 'bigint' ? v.toString() : v)))
const h = s => Buffer.from(s, 'hex')

function loadClassic(artifactRel = 'artifacts/vault-classic.json') {
  return S.buildContractClass(require(path.join(CL, artifactRel)))
}

// ---- the QPS2 layout: template.js evidence, the QPS2 artifact, and the constants in vault-classic.ts -------------
// Three sources that must agree before any upgrade vector is trusted:
//   evidence  vault/qps2/evidence/qps2-template.json (written by vault/qps2/template.js from the bytes)
//   artifact  a continuation-form QPS2 output built by vault/qps2/lib.js (deposit): its code region
//   contract  the layout constants compiled into vault/src/contracts/vault-classic.ts
const TPL_PATH = path.join(CL, '..', 'qps2', 'evidence', 'qps2-template.json')
const CONTRACT_SRC = path.join(CL, '..', 'src', 'contracts', 'vault-classic.ts')
const QPS_ARTIFACT = path.join(CL, '..', 'qps2', 'artifacts', 'qps2box.json')
const ZERO32 = Q.ZERO32
const ZERO33 = '00'.repeat(33)
const CANONICAL_GENESIS = '20' + '00'.repeat(32) + '000000' + '20' + '00'.repeat(32) + '00' + '14' + '00'.repeat(20)

function readEvidence() {
  const ev = JSON.parse(fs.readFileSync(TPL_PATH, 'utf8'))
  const r = ev.release
  const g = r.genesisStateLiterals
  const genesisAt = g.phase - 33 // the push32 of the owner literal precedes phase, sealNo, gen
  const sellerEnd = Number(/(\d+)\.\.(\d+) \(push20\)/.exec(g.sellerHash)[2]) // inclusive
  return {
    artifactMd5: ev.artifactMd5,
    codeBytes: r.codeRegionBytes,
    network: r.identity.network, issuerAt: r.identity.issuerId, collectionAt: r.identity.collectionId,
    boxIdAt: r.identity.boxId, boxIdOccurrences: r.identity.boxIdOccurrences,
    genesisAt, genesisLen: sellerEnd + 1 - genesisAt,
    maskedTemplateHash: r.maskedTemplateHash,
  }
}
// the layout constants as compiled into the contract (read from its source, so a drift fails here)
function readContractLayout() {
  const src = fs.readFileSync(CONTRACT_SRC, 'utf8')
  const num = name => {
    const m = new RegExp('const ' + name + ': bigint = (\\d+)n').exec(src)
    if (!m) throw new Error('vault-classic.ts: constant ' + name + ' not found')
    return Number(m[1])
  }
  const lit = /slice\(qpsScript, QPS_GENESIS_AT, QPS_GENESIS_AT \+ (\d+)n\)/.exec(src)
  const canon = /toByteString\(\s*'([0-9a-f]+)',?\s*\),?\s*'upgrade: QPS2 genesis literals must be canonical zero'/.exec(src)
  return {
    codeBytes: num('QPS_CODE'), issuerAt: num('QPS_ISSUER_AT'), collectionAt: num('QPS_COLLECTION_AT'),
    boxIdAt: num('QPS_BOXID_AT'), genesisAt: num('QPS_GENESIS_AT'), genesisLen: lit ? Number(lit[1]) : NaN,
    canonicalGenesis: canon ? canon[1] : null,
  }
}
// The facts template.js establishes, re-derived here from a real output of vault/qps2/lib.js and compared
// with the evidence and with the contract constants. Returns one row per fact; `ok` false = a mismatch.
function layoutFacts(QC, boxId = Q.BOX_ID) {
  const ev = readEvidence()
  const con = readContractLayout()
  const payer = Q.makePayer(20000, 'd1')
  const script = Q.deposit(QC, Q.FIX.K.A0.keyId, Q.FIX.V, { tag: 'd2', payer }).tx.outputs[0].script
  const buf = script.toBuffer()
  const code = buf.slice(0, ev.codeBytes)
  const at = n => buf.slice(n, n + 32).toString('hex')
  const masked = Buffer.from(code)
  masked.fill(0, ev.boxIdAt, ev.boxIdAt + 32)
  const count = (hay, needle) => { let n = 0; for (let i = hay.indexOf(needle); i >= 0; i = hay.indexOf(needle, i + 1)) n++; return n }
  const rows = [
    ['the QPS2 artifact is the one template.js measured (md5)', md5Hex(QPS_ARTIFACT) === ev.artifactMd5],
    ['scryptlib codePart == evidence code region length', QC.fromHex(script.toHex()).codePart.toBuffer().length === ev.codeBytes],
    ['the code region ends with the OP_RETURN separator', code[code.length - 1] === 0x6a],
    ['network literal at the evidence offset', buf[ev.network] === 0x00 && buf[ev.network + 1] === 0x20],
    ['issuerId literal at the evidence offset', at(ev.issuerAt) === Q.ISSUER_ID],
    ['collectionId literal at the evidence offset', at(ev.collectionAt) === Q.COLLECTION_ID],
    ['boxId literal at the evidence offset', at(ev.boxIdAt) === boxId],
    ['boxId occurs exactly once in the code region', count(code, h(boxId)) === ev.boxIdOccurrences],
    ['the genesis-state literals are canonical zero', buf.slice(ev.genesisAt, ev.genesisAt + ev.genesisLen).toString('hex') === CANONICAL_GENESIS],
    ['masked template hash recomputed from the bytes == evidence', sha256Hex(masked) === ev.maskedTemplateHash],
    ['contract constant code region length == evidence', con.codeBytes === ev.codeBytes],
    ['contract constant issuerId offset == evidence', con.issuerAt === ev.issuerAt],
    ['contract constant collectionId offset == evidence', con.collectionAt === ev.collectionAt],
    ['contract constant boxId offset == evidence', con.boxIdAt === ev.boxIdAt],
    ['contract constant genesis offset == evidence', con.genesisAt === ev.genesisAt],
    ['contract constant genesis block length == evidence', con.genesisLen === ev.genesisLen],
    ['contract constant canonical-zero block == the bytes of the artifact', con.canonicalGenesis === CANONICAL_GENESIS],
    ['another Box of the collection shares the masked template hash', (() => {
      const b = Q.deposit(QC, Q.FIX.K.A0.keyId, Q.FIX.V, { tag: 'd3', boxId: sha256Hex(Buffer.from('boxsv42-classic-another-box', 'utf8')) }).tx.outputs[0].script.toBuffer()
      const m = Buffer.from(b.slice(0, ev.codeBytes)); m.fill(0, ev.boxIdAt, ev.boxIdAt + 32)
      return sha256Hex(m) === ev.maskedTemplateHash
    })()],
  ]
  return { evidence: ev, contract: con, rows: rows.map(([what, ok]) => ({ what, ok })) }
}

// ---- fixtures ------------------------------------------------------------------------------------------------------------
const EK = n => Q.key(n) // ECDSA, disposable test scalars — NEVER FUND
const lamport = seed => Q.lamportKey(seed.repeat(32))
const FIX = {
  V: 1000, // Classic Box value, sats
  ID: { // the Classic box of the suite: the QPS2 fixture collection, so lib.js importGenesis builds its output
    issuerId: Q.ISSUER_ID,
    collectionId: Q.COLLECTION_ID,
    boxId: Q.BOX_ID,
    contentRef: Q.FIX.CLASSIC.contentRef, // the manifest a Classic box is sealed with at mint
  },
  SEAL_NO: Q.FIX.CLASSIC.sealNo, // 3: "sealed at mint, seal #n"
  KEYS: { OWNER: EK(0x31), BUYER: EK(0x32), MALLORY: EK(0x33) }, // ordinary owner keys
  QK: { // Lamport keys: the QPS2 owners after an upgrade
    Q0: lamport('a7'), // first QPS2 owner
    Q1: lamport('b7'), // Q0's key after the first QPS2 move
    Q2: lamport('c7'), // a later QPS2 owner
  },
  MANIFEST2: Q.FIX.MANIFEST2, // the manifest of a QPS2 reseal
}
FIX.STATE = { boxState: 0n, sealNo: FIX.SEAL_NO, qpsTemplateHash: null, owner: null } // filled per box (pin, owner)
const ZERO_STATE = { boxState: 0n, sealNo: 0n, qpsTemplateHash: ZERO32, owner: ZERO33 } // the canonical-zero constructor
const SEALED = 0n // VAULT-0001 names: 0n = SEALED, 1n = OPENED
const OPENED = 1n

// unique funding tags: every payer of one build is its own coin, and every build of the suite is byte-identical
let tagN = 0x80
function resetTags() { tagN = 0x80 }
function payerOf(satoshis = 20000) {
  if (tagN > 0xff) throw new Error('payer tags exhausted')
  return Q.makePayer(satoshis, (tagN++).toString(16).padStart(2, '0'))
}

// ---- reading a Classic box from its SCRIPT (never from bookkeeping) ------------------------------------------------------
const pushNum = c => (c.opcodenum === 0 ? 0n : c.opcodenum >= 0x51 && c.opcodenum <= 0x60 ? BigInt(c.opcodenum - 0x50) : BigInt(new bsv.crypto.BN(c.buf).toString()))
// the deploy form carries its initial state as constructor pushes inside the codePart (the suffix holds
// placeholders). The pushes that follow the four identity literals are boxState, sealNo, qpsTemplateHash and
// owner (the constructor order). `id` = the identity as scryptlib reads it from the same script.
function readGenesisState(script, id) {
  const ch = script.chunks
  const isPush = (c, hex) => c.opcodenum > 0 && c.opcodenum <= 0x4e && c.buf && c.buf.toString('hex') === hex
  const i = ch.findIndex((c, k) => isPush(c, id.issuerId) && isPush(ch[k + 1], id.collectionId) && isPush(ch[k + 2], id.boxId) && isPush(ch[k + 3], id.contentRef))
  if (i < 0) throw new Error('readGenesisState: constructor constants not found in the script')
  const g = ch.slice(i + 4, i + 8)
  if (g[2].opcodenum !== 0x20 || g[3].opcodenum !== 0x21) throw new Error('readGenesisState: unexpected constructor layout')
  return { boxState: pushNum(g[0]), sealNo: pushNum(g[1]), qpsTemplateHash: g[2].buf.toString('hex'), owner: g[3].buf.toString('hex') }
}
function readClassic(C, script) {
  const c = C.fromHex(script.toHex())
  const ctor = Object.fromEntries(c.ctorArgs().map(a => [a.name, a.value]))
  const st = c.isGenesis
    ? readGenesisState(script, ctor)
    : { boxState: BigInt(c.boxState), sealNo: BigInt(c.sealNo), qpsTemplateHash: c.qpsTemplateHash, owner: c.owner }
  return { issuerId: ctor.issuerId, collectionId: ctor.collectionId, boxId: ctor.boxId, contentRef: ctor.contentRef, ...st, isGenesis: !!c.isGenesis }
}
// the four @prop(true) fields, in the state suffix order (what getNewStateScript writes)
const pickState = st => ({ boxState: st.boxState, sealNo: st.sealNo, qpsTemplateHash: st.qpsTemplateHash, owner: st.owner })

// ---- mint (seal by deposit): a plain P2PKH-funded transaction creating the Classic box --------------------------------
// Two shapes exist and the contract spends both (as for QPS2):
//   'continuation' (RELEASE)  canonical-zero constructor (every state literal zero) + the state in the tail. The
//                              code region is then the same for every Box of a collection except the identity
//                              literals, and the state is where every later transaction reads it.
//   'deploy'                  new C(...).lockingScript: the initial state as literal pushes in the code region and
//                              a genesis-marker suffix. Recorded, never funded: per-box literals in the code region.
function classicScript(C, id, st, form = 'continuation') {
  const canonical = new C(id.issuerId, id.collectionId, id.boxId, id.contentRef, ZERO_STATE.boxState, ZERO_STATE.sealNo, ZERO_STATE.qpsTemplateHash, ZERO_STATE.owner).lockingScript
  if (form === 'deploy') return new C(id.issuerId, id.collectionId, id.boxId, id.contentRef, st.boxState, st.sealNo, st.qpsTemplateHash, st.owner).lockingScript
  return C.fromHex(canonical.toHex()).getNewStateScript(st)
}
function mint(C, id, st, satoshis, opts = {}) {
  const fee = opts.fee == null ? 500 : opts.fee
  const payer = opts.payer || payerOf(satoshis + fee)
  const script = classicScript(C, id, st, opts.form || 'continuation')
  const tx = new bsv.Transaction(); tx.version = Q.TX_VERSION
  Q.add(tx, payer.tx, 0)
  tx.addOutput(Q.output(script, satoshis))
  if (payer.satoshis - satoshis - fee > 0) tx.addOutput(Q.output(Q.p2pkh(payer.hash160), payer.satoshis - satoshis - fee))
  Q.signP2PKH(tx, payer.key, 0)
  return { tx, parents: [payer.tx], payer, script, state: readClassic(C, script) }
}
// a Classic state for a box of the suite: sealed at mint, owner = an ordinary key
function classicState(ownerKey, patch = {}) {
  return Object.assign({ boxState: SEALED, sealNo: FIX.SEAL_NO, qpsTemplateHash: null, owner: ownerKey.publicKey.toString() }, patch)
}

// ---- Classic spend: transfer / open / upgrade ---------------------------------------------------------------------------
// cfg: { parent, index?, method, signer (the key that signs input 0), nextOwner?, qpsScript? (bsv.Script, upgrade),
//        qpsOwner? (QPS2 key ID, upgrade), payer?, fee?, version?, tamper? }
// Every tamper is an ISOLATED mutation of an otherwise valid spend:
//   signer | sig (a signature made elsewhere) | nextOwner | qpsScript | qpsOwner | boxValue (the Box output) |
//   change (the actual change output) | changeArg (the witnessed change amount) | changeHash160 | extraOutput |
//   stateOverride (transfer/open successor) | preimage ({field, with}) | selector (another public method) |
//   afterSign (unlock script surgery) | noFeeInput
function spend(C, cfg) {
  const t = cfg.tamper || {}
  const index = cfg.index == null ? 0 : cfg.index
  const parent = cfg.parent
  const o = parent.outputs[index]
  const spent = C.fromHex(o.script.toHex())
  const st = spent.isGenesis ? readClassic(C, o.script) : readClassic(C, o.script)
  const value = BigInt(o.satoshis)
  const payer = cfg.payer || payerOf()
  const fee = cfg.fee == null ? 500 : cfg.fee
  const outValue = t.boxValue != null ? t.boxValue : value
  let outScript
  if (cfg.method === 'upgrade') {
    outScript = t.qpsScript != null ? t.qpsScript : cfg.qpsScript
  } else {
    const n = pickState(st)
    if (cfg.method === 'transfer') n.owner = t.nextOwner != null ? t.nextOwner : cfg.nextOwner
    else if (cfg.method === 'open') n.boxState = OPENED
    else throw new Error('unknown Classic method ' + cfg.method)
    Object.assign(n, t.stateOverride || {})
    outScript = spent.getNewStateScript(n)
  }
  const extra = t.extraOutput ? BigInt(t.extraOutput.satoshis) : 0n
  const tx = new bsv.Transaction(); tx.version = cfg.version == null ? Q.TX_VERSION : cfg.version
  Q.add(tx, parent, index)
  if (!t.noFeeInput) Q.add(tx, payer.tx, 0)
  tx.addOutput(Q.output(outScript, Number(outValue)))
  if (t.extraOutput) tx.addOutput(t.extraOutput)
  // the fee change balances the Box value change and any undeclared output: inputs = outputs + fee
  const change = t.change != null ? t.change : (t.noFeeInput ? 0n : BigInt(payer.satoshis) + value - BigInt(fee) - outValue - extra)
  if (change > 0n && !t.noFeeInput) tx.addOutput(Q.output(Q.p2pkh(t.changeHash160 || payer.hash160), Number(change)))

  // the preimage the contract is given: the true one, or one with a single field rewritten
  let pre = S.getLowSPreimage(tx, o.script, Number(value), index)
  if (t.preimage) pre = Q.tamperPreimage(pre, t.preimage)
  const sig = t.sig != null ? t.sig : S.signTx(tx, t.signer || cfg.signer, o.script, Number(value), index)
  const changeArg = t.changeArg != null ? t.changeArg : (t.noFeeInput ? 0n : change)
  const changeHash160 = t.changeHash160 || payer.hash160
  const call = cfg.method === 'upgrade'
    ? spent.upgrade(sig, outScript.toHex(), t.qpsOwner != null ? t.qpsOwner : cfg.qpsOwner, pre, changeArg, changeHash160)
    : cfg.method === 'transfer'
      ? spent.transfer(sig, t.nextOwner != null ? t.nextOwner : cfg.nextOwner, pre, changeArg, changeHash160)
      : spent.open(sig, pre, changeArg, changeHash160)
  let unlock = call.toScript()
  if (t.selector != null) unlock = withSelector(unlock, t.selector)
  tx.inputs[index].setScript(unlock)
  if (t.afterSign) t.afterSign(tx)
  if (!t.noFeeInput) Q.signP2PKH(tx, payer.key, 1)
  return { tx, parents: t.noFeeInput ? [parent] : [parent, payer.tx], pre, sig, state: st, value, outValue, change, payer }
}
// the public-method selector is the last unlock item (OP_0 transfer, OP_1 open, OP_2 upgrade)
function withSelector(script, n) {
  const chunks = script.chunks.slice(0, -1)
  chunks.push(bsv.Script.fromASM('OP_' + n).chunks[0])
  return bsv.Script.fromChunks(chunks)
}

// ---- QPS2 output builders for the upgrade vectors ----------------------------------------------------------------------
// The state of the upgraded Box, G2.md section 4 `import`: phase mapped (Classic SEALED -> QPS2 SEALED,
// Classic OPENED -> QPS2 OPENED), sealNo and contentRef carried, gen 0, owner = the key ID, unlisted.
function qpsImportState(box, ownerKeyId, phase = box.boxState + 1n) {
  return { owner: ownerKeyId, phase, sealNo: box.sealNo, gen: 0n, contentRef: box.contentRef, price: 0n, sellerHash: Q.ZERO20 }
}
// The RELEASE output: vault/qps2/lib.js importGenesis builds it (it refuses another boxId, a phase that is not
// SEALED/OPENED, sealNo 0 and an empty contentRef). Only its output script is used: an upgrade spends the Classic
// box, it has no P2PKH-funded genesis input of its own.
function qpsOutput(QC, box, ownerKeyId, opts = {}) {
  const phase = opts.phase != null ? opts.phase : box.boxState + 1n
  const g = Q.importGenesis(QC, { boxId: box.boxId, contentRef: opts.contentRef != null ? opts.contentRef : box.contentRef, sealNo: opts.sealNo != null ? opts.sealNo : box.sealNo, phase }, ownerKeyId, FIX.V, { tag: opts.tag || 'e1', fee: 0 })
  return g.tx.outputs[0].script
}
// The same construction as lib.js (canonical-zero constructor, then the state written into the tail) for ANY
// identity and state — what the negatives need. layoutFacts()/vectors.js checks that it equals qpsOutput() byte
// for byte on the fixture identity, so it is not a second implementation of the release shape.
function qpsScript(QC, id, state) {
  const canonical = new QC(Q.NETWORK, id.issuerId, id.collectionId, id.boxId, ZERO32, 0n, 0n, 0n, ZERO32, 0n, Q.ZERO20).lockingScript
  return QC.fromHex(canonical.toHex()).getNewStateScript(state)
}
// the owner-literal shape (not a release shape): the deploy form's code region (first owner key ID included) with
// the canonical form's state tail appended, by script surgery, as lib.js boxScript(..., 'continuation-owner-literal')
function qpsOwnerLiteralScript(QC, id, state) {
  const canonical = qpsScript(QC, id, state)
  const codeBytes = QC.fromHex(canonical.toHex()).codePart.toBuffer().length
  const deploy = new QC(Q.NETWORK, id.issuerId, id.collectionId, id.boxId, state.owner, state.phase, state.sealNo, state.gen, state.contentRef, state.price, state.sellerHash).lockingScript
  return bsv.Script.fromBuffer(Buffer.concat([deploy.toBuffer().slice(0, codeBytes), canonical.toBuffer().slice(codeBytes)]))
}
// SHA-256 of the code region with the boxId slot zeroed (template.js's masked template hash), for any shape
function maskedTemplateHash(script, ev) {
  const code = Buffer.from(script.toBuffer().slice(0, ev.codeBytes))
  code.fill(0, ev.boxIdAt, ev.boxIdAt + 32)
  return sha256Hex(code)
}

// ---- the shared chain: vectors.js proves it, measure.js measures the same bytes ---------------------------------------
// Deterministic fixtures and tags: every run produces byte-identical transactions (measure.js asserts that).
//   M  mint (release shape)      T1 transfer sealed, OWNER -> BUYER       O1 open by BUYER (a branch of T1)
//   T2 transfer opened, BUYER -> OWNER
//   U1 upgrade of the transferred sealed box (T1), signed by BUYER  -> QPS2 SEALED, sealNo carried, owner Q0
//   U2 upgrade of the opened box (T2)                                 -> QPS2 OPENED, sealNo carried, owner Q0
// The QPS2 moves that follow are built with vault/qps2/lib.js spend() against the UPGRADE TRANSACTION as parent:
//   X1 QPS2 transfer of the upgraded sealed Box, Q0 -> Q1
//   X3 QPS2 open of the upgraded sealed Box, Q0 -> Q1          X4 QPS2 reseal of it, Q1 -> Q2 (sealNo 3 -> 4)
//   X2 QPS2 transfer of the upgraded opened Box, Q0 -> Q1
function buildChain(C, QC) {
  resetTags()
  const ev = readEvidence()
  const id = FIX.ID
  const pin = ev.maskedTemplateHash
  const M = mint(C, id, classicState(FIX.KEYS.OWNER, { qpsTemplateHash: pin }), FIX.V)
  const T1 = spend(C, { parent: M.tx, method: 'transfer', signer: FIX.KEYS.OWNER, nextOwner: FIX.KEYS.BUYER.publicKey.toString() })
  const O1 = spend(C, { parent: T1.tx, method: 'open', signer: FIX.KEYS.BUYER })
  const T2 = spend(C, { parent: O1.tx, method: 'transfer', signer: FIX.KEYS.BUYER, nextOwner: FIX.KEYS.OWNER.publicKey.toString() })
  const up = (parent, signer) => spend(C, { parent, method: 'upgrade', signer, qpsScript: qpsOutput(QC, readClassic(C, parent.outputs[0].script), FIX.QK.Q0.keyId), qpsOwner: FIX.QK.Q0.keyId })
  const U1 = up(T1.tx, FIX.KEYS.BUYER) // the current owner (the buyer), not the minter, upgrades the transferred sealed box
  const U2 = up(T2.tx, FIX.KEYS.OWNER)
  const q = (parent, action, keys, target, extra = {}) => Q.spend(QC, Object.assign({ parent, action, keys, target, manifest: FIX.MANIFEST2, payer: payerOf() }, extra))
  const X1 = q(U1.tx, Q.ACTION.TRANSFER, FIX.QK.Q0, { keyId: FIX.QK.Q1.keyId })
  const X3 = q(U1.tx, Q.ACTION.OPEN, FIX.QK.Q0, { keyId: FIX.QK.Q1.keyId })
  const X4 = q(X3.tx, Q.ACTION.RESEAL, FIX.QK.Q1, { keyId: FIX.QK.Q2.keyId })
  const X2 = q(U2.tx, Q.ACTION.TRANSFER, FIX.QK.Q0, { keyId: FIX.QK.Q1.keyId })
  return { M, T1, O1, T2, U1, U2, X1, X2, X3, X4 }
}

// every positive of the suite: the chain, the deploy-form mint and its transfer, and one upgrade per boundary
// of the seal-number encoding (the Script encoder of the state tail against scryptlib's own serialization).
// vectors.js proves these transactions, measure.js rebuilds the same bytes. Deterministic (same tags every run).
const SEAL_BOUNDARIES = [1n, 127n, 128n, 255n, 256n, 32767n, 32768n, 4294967295n, 4294967296n, 9223372036854775807n]
function buildSuite(C, QC) {
  const ch = buildChain(C, QC)
  const id = FIX.ID
  const pin = readEvidence().maskedTemplateHash
  // the deploy form (constructor state executed from literal pushes; never funded) and its transfer
  const MD = mint(C, id, classicState(FIX.KEYS.OWNER, { qpsTemplateHash: pin }), FIX.V, { form: 'deploy' })
  const TD = spend(C, { parent: MD.tx, method: 'transfer', signer: FIX.KEYS.OWNER, nextOwner: FIX.KEYS.BUYER.publicKey.toString() })
  const B = SEAL_BOUNDARIES.map(n => {
    const m = mint(C, id, classicState(FIX.KEYS.OWNER, { qpsTemplateHash: pin, sealNo: n }), FIX.V)
    const box = readClassic(C, m.tx.outputs[0].script)
    return { n, mint: m, up: spend(C, { parent: m.tx, method: 'upgrade', signer: FIX.KEYS.OWNER, qpsScript: qpsOutput(QC, box, FIX.QK.Q0.keyId), qpsOwner: FIX.QK.Q0.keyId }) }
  })
  return Object.assign({}, ch, { MD, TD, B })
}

module.exports = {
  Q, S, bsv, CL, sha256Hex, md5Hex, toStr, h,
  loadClassic, TPL_PATH, CONTRACT_SRC, QPS_ARTIFACT, ZERO32, ZERO33, CANONICAL_GENESIS, readEvidence, readContractLayout, layoutFacts,
  FIX, ZERO_STATE, SEALED, OPENED, resetTags, payerOf, readGenesisState, readClassic, pickState, classicScript, mint, classicState, spend, withSelector,
  qpsImportState, qpsOutput, qpsScript, qpsOwnerLiteralScript, maskedTemplateHash, buildChain, buildSuite, SEAL_BOUNDARIES,
}
