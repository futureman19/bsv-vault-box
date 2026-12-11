'use strict'
// QPS2 VECTOR SUITE — BoxSV #42, design/issue42/G2.md slices 2b + 2c (one-output launch template). LOCAL ONLY.
// Synthetic UTXOs and the suite's own disposable deterministic scalars and Lamport fixtures (NEVER FUND),
// serialized Script VM. No network, no broadcast, no funded keys.
//
//   node vectors.js                 positives + negatives + cross-language vectors + the sabotage differential
//                                   (recompiles each variant) + the alternative encoding
//   node vectors.js --fast          positives + negatives + cross-language vectors (no variant compile; a rule
//                                   check is then located from the last full run's evidence when the artifact
//                                   is unchanged, otherwise only the error class is asserted)
//   node vectors.js --xlang-write   as vectors.js, and (re)write xlang/vectors.json from xlang/sign.py
//   node vectors.js --sabotage X    internal: child run against artifacts/sabotage/X (one named check deleted)
//   node vectors.js --alt X         internal: child run against artifacts/alt/X (an alternative encoding, see README)
//
// A negative passes when the Script VM rejects it with the expected error AT the expected on-chain check.
// A RULE check (a vector with `expect: { rule }`) is named by the sabotage differential itself, not by reading
// the compiled script: compile.js --sabotage <id> deletes exactly that assert, and the child run compares the
// two lock scripts, release and variant, which must differ by exactly one deleted run of chunks. The check
// opcode in that run (lib.js removedChecks) is the opcode the vector must fail at in the release. The same
// child run then shows the vector is ACCEPTED by the variant. So the name of a rule check cannot drift from
// the code. (Executed-opcode traces cannot be compared: the spent script is inside the preimage, so the
// Lamport digest bits differ between release and variant.)
//   rule sabotage       (an assert deleted): the valid chain still passes, the vector is accepted, check located
//   binding sabotage    (a message field replaced by a constant): the valid chain is rejected at the Lamport
//                       loop (the binding is live) and the negative signed with that constant is accepted
//   transition sabotage (a state write changed): the valid chain no longer passes either
//   redundant rule       (value preserved): the assert is located, but the vector is still rejected, by the
//                       outputs rebuild: a second, independent guard
// STRUCTURE / ERROR names (Lamport bits, key ID, OP_PUSH_TX gadget, outputs rebuild) are positional, as in 2b.
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const cp = require('child_process')
const L = require('./lib')

const argv = process.argv.slice(2)
const arg = k => (argv.includes(k) ? argv[argv.indexOf(k) + 1] : null)
const sabotage = arg('--sabotage')
const alt = arg('--alt') // an alternative encoding, not the release contract
const fast = argv.includes('--fast')
const xlangWrite = argv.includes('--xlang-write')
const ALTS = { 'bit-order-le': 'le-msb' } // compile.js ALT id -> lib.js lamportSign order
if (alt && !ALTS[alt]) throw new Error('unknown --alt ' + alt)
const bitOrder = alt ? ALTS[alt] : 'msb'
const BINDING = ['bit-order', 'domain', 'gen-binding', 'network-binding', 'action-binding', 'target-binding', 'role-binding']
const TRANSITION = ['contentref-seal', 'sealno-reseal', 'claim-price-reset', 'listing-ends-on-move']
// a rule enforced twice on chain: with the assert deleted the vector is still rejected, by the outputs rebuild
// (the successor Box output is rebuilt from the SPENT value, not from the witnessed one)
const REDUNDANT = ['value-preserved']
// sabotage id -> [the on-chain check it deletes, the error class of that check (asserted when no location is available)]
const RULE = {
  'target-not-owner': ['target32 != owner', 'SCRIPT_ERR_VERIFY'],
  'target-nonzero': ['target32 != 0', 'SCRIPT_ERR_VERIFY'],
  'tx-version': ['tx version 02000000', 'SCRIPT_ERR_EQUALVERIFY'],
  'phase-open': ['open: phase == SEALED', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'seal-fresh': ['seal: requires a fresh Box (PACKED, sealNo 0, contentRef 0)', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'phase-transfer': ['transfer: phase is SEALED or OPENED', 'SCRIPT_ERR_VERIFY'],
  'manifest-nonzero': ['seal: manifest != 0', 'SCRIPT_ERR_VERIFY'],
  'value-min': ['Box value >= 1 (spent and successor)', 'SCRIPT_ERR_VERIFY'],
  'value-preserved': ["value preserved (V' == V)", 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'withdraw-min': ['withdraw: R >= 1', 'SCRIPT_ERR_VERIFY'],
  'withdraw-value': ["withdraw: V' == V - R", 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'phase-withdraw': ['withdraw: phase is OPENED', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'addvalue-min': ['addValue: delta >= 1', 'SCRIPT_ERR_VERIFY'],
  'addvalue-value': ["addValue: V' == V + delta", 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'phase-list': ['list/delist: phase is SEALED or OPENED', 'SCRIPT_ERR_VERIFY'],
  'phase-reseal': ['reseal: phase is OPENED', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'manifest-reseal': ['reseal: manifest != 0', 'SCRIPT_ERR_VERIFY'],
  'price-positive': ['list: price > 0', 'SCRIPT_ERR_VERIFY'],
  'move-selector': ['owner path: action in 01..08', 'SCRIPT_ERR_VERIFY'],
  'claim-selector': ['claim path: selector == 09', 'SCRIPT_ERR_NUMEQUALVERIFY'],
  'claim-price': ['claim: price > 0', 'SCRIPT_ERR_VERIFY'],
  'claim-phase': ['claim: phase is SEALED or OPENED', 'SCRIPT_ERR_VERIFY'],
  'phase-max': ['state shape: phase <= 2', 'SCRIPT_ERR_VERIFY'],
  'claim-target-nonzero': ['claim: target != 0', 'SCRIPT_ERR_VERIFY'],
  'claim-target-not-owner': ['claim: target != seller key', 'SCRIPT_ERR_VERIFY'],
  'claim-tx-version': ['claim: tx version 02000000', 'SCRIPT_ERR_EQUALVERIFY'],
  'gen-overflow': ['generation overflow', 'SCRIPT_ERR_VERIFY'],
}
const artRel = sabotage ? path.join('artifacts', 'sabotage', sabotage, 'qps2box.json') : alt ? path.join('artifacts', 'alt', alt, 'qps2box.json') : path.join('artifacts', 'qps2box.json')
const C = L.loadContract(artRel)
const K = L.FIX.K
const Vn = BigInt(L.FIX.V)
const MANIFEST = L.FIX.MANIFEST
const MANIFEST2 = L.FIX.MANIFEST2

const toStr = o => JSON.parse(JSON.stringify(o, (k, v) => (typeof v === 'bigint' ? v.toString() : v)))
const sha256Hex = buf => crypto.createHash('sha256').update(buf).digest('hex')
const S_ = (owner, phase, sealNo, gen, contentRef, price = 0n, sellerHash = L.ZERO20) => ({ owner, phase, sealNo, gen, contentRef, price, sellerHash })

// ---- positives: the shared suite (lib.js buildSuite) ---------------------------------------------------------
const suite = L.buildSuite(C, { bitOrder })
const dep = suite.dep0 // the deploy-form lock: same codePart layout as every continuation script
const loc = L.makeLocator(dep.tx.outputs[0].script) // the deploy-form lock has the same codePart as every continuation
const POS = []
// Raw fixtures for an independent (non-scryptlib) Script engine: `QPS2_DUMP=<file> node vectors.js` in a
// release run writes every positive and negative as raw bytes - the signed tx, its parent txs and the
// expected verdict. The vectors trust nothing here; it is only an export of exactly what they ran.
const DUMP = process.env.QPS2_DUMP && !sabotage && !alt ? [] : null
function dump(expect, r, extra) {
  if (!DUMP) return
  DUMP.push({ expect, id: extra.id, name: extra.name, txid: r.tx.id, tx: r.tx.uncheckedSerialize(), parents: r.parents.map(p => p.uncheckedSerialize()), inputs: r.tx.inputs.map((i, n) => ({ input: n, outputIndex: i.outputIndex, lockBytes: r.parents[n].outputs[i.outputIndex].script.toBuffer().length })) })
}
function stateOf(script) { return L.readState(C.fromHex(script.toHex())) }
function sizes(r) {
  const hex = r.tx.uncheckedSerialize()
  return { txBytes: hex.length / 2, txSha256: sha256Hex(Buffer.from(hex, 'hex')), inputs: r.tx.inputs.map((i, n) => ({ input: n, lockBytes: r.parents[n].outputs[r.tx.inputs[n].outputIndex].script.toBuffer().length, unlockBytes: i.script.toBuffer().length })) }
}
function positive(id, name, r, successor, state, opts = {}) {
  const t0 = process.hrtime.bigint()
  const rule = L.verifyTraced(r.tx, r.parents, L.RULE_FLAGS)
  const verifyMs = Number(process.hrtime.bigint() - t0) / 1e6
  const policy = rule.success ? L.verify(r.tx, r.parents, L.POLICY_FLAGS) : { success: false, error: 'skipped' }
  const st = rule.success ? (state || stateOf(r.tx.outputs[0].script)) : null
  const ok = rule.success && policy.success && JSON.stringify(toStr(st)) === JSON.stringify(toStr(successor))
  const check = rule.success ? null : loc.label(rule.at.pc, rule.error)
  // the protected input: the one with the contract as its lock (all others are ordinary P2PKH fee inputs)
  const prot = (rule.inputs || []).find(i => i.lockBytes > 1000) || null
  let ops = null
  if (prot) ops = r.parents[0].outputs[r.tx.inputs[prot.input].outputIndex].script.chunks.map(c => c.opcodenum)
  POS.push({
    id, name, method: opts.method || 'move', ok, state: st, successorLockBytes: r.tx.outputs[0].script.toBuffer().length, ...sizes(r), txid: r.tx.id,
    rule: rule.success ? 'OK' : `${rule.error} @${rule.at.pc} [${check}]`, check,
    policy: policy.success ? 'OK' : policy.error, steps: rule.inputs[0].steps, verifyMs: Math.round(verifyMs),
    protected: !!prot, unlockChunks: prot ? prot.unlockChunks : null, exec: prot ? prot.exec : null, ops,
  })
  dump('accept', r, { id, name })
  return r
}

// slice 2b (unchanged vectors; the state now carries price 0 and sellerHash 0)
const P0 = positive('P0', 'deposit (genesis): plain P2PKH-funded tx creating the PACKED Box, deploy form (never funded: per-box literals in the code region)', dep, S_(K.A0.keyId, L.PHASE.PACKED, 0n, 0n, L.ZERO32), dep.state)
const P0S = positive('P0S', 'seal of the deploy-form Box: the contract spends it too (state read from the constructor literals)', suite.P0S, S_(K.A1.keyId, L.PHASE.SEALED, 1n, 1n, MANIFEST))
const P1 = positive('P1', 'seal: PACKED -> SEALED, sealNo 1, contentRef := manifest, owner A0 -> A1', suite.P1, S_(K.A1.keyId, L.PHASE.SEALED, 1n, 1n, MANIFEST))
const P2 = positive('P2', 'transfer sealed: A1 -> B0, state otherwise unchanged', suite.P2, S_(K.B0.keyId, L.PHASE.SEALED, 1n, 2n, MANIFEST))
const P3 = positive('P3', 'open: SEALED -> OPENED, B0 -> B1', suite.P3, S_(K.B1.keyId, L.PHASE.OPENED, 1n, 3n, MANIFEST))
const P4 = positive('P4', 'transfer opened: B1 -> C', suite.P4, S_(K.C.keyId, L.PHASE.OPENED, 1n, 4n, MANIFEST))
const P6 = positive('P6', 'deposit in continuation form (canonical-zero constructor): the initial state is in the suffix from genesis', suite.P6, S_(K.A0.keyId, L.PHASE.PACKED, 0n, 0n, L.ZERO32), suite.P6.state)
const P7 = positive('P7', 'seal of the continuation-form deposit', suite.P7, S_(K.A1.keyId, L.PHASE.SEALED, 1n, 1n, MANIFEST))
const P6L = positive('P6L', 'deposit in the owner-literal continuation shape (script surgery: the code region carries the first owner key ID, as a naive builder would emit): does not satisfy the template rule, recorded for comparison', suite.P6L, S_(K.A0.keyId, L.PHASE.PACKED, 0n, 0n, L.ZERO32), suite.P6L.state)
const P7L = positive('P7L', 'seal of the owner-literal deposit: the contract spends it too (the state is read from the tail, the dead literal is never read), so the canonical-zero rule is a builder rule', suite.P7L, S_(K.A1.keyId, L.PHASE.SEALED, 1n, 1n, MANIFEST))
const P5 = positive('P5', 'seal of a Box funded at 2^31 sats (above the 2^31-1 launch limit the design assumes): accepted', suite.P5, S_(K.A1.keyId, L.PHASE.SEALED, 1n, 1n, MANIFEST))
// slice 2c lifecycle on the same Box
const P8 = positive('P8', 'reseal: OPENED -> SEALED, sealNo 2, contentRef := new manifest, C -> C1', suite.P8, S_(K.C1.keyId, L.PHASE.SEALED, 2n, 5n, MANIFEST2))
const P9 = positive('P9', 'transfer the resealed Box (seal #2): C1 -> D', suite.P9, S_(K.D.keyId, L.PHASE.SEALED, 2n, 6n, MANIFEST2))
const P10 = positive('P10', 'list: price := 700, sellerHash := the payout hash160, D -> D1', suite.P10, S_(K.D1.keyId, L.PHASE.SEALED, 2n, 7n, MANIFEST2, L.FIX.PRICE, L.FIX.SELLER_HASH160))
const P11 = positive('P11', 'claim by a buyer, NO owner signature: 700 sats paid to sellerHash, owner := E0, gen + 1, listing cleared', suite.P11, S_(K.E0.keyId, L.PHASE.SEALED, 2n, 8n, MANIFEST2), null, { method: 'claim' })
const P12 = positive('P12', 'open after the claim: E0 -> E1', suite.P12, S_(K.E1.keyId, L.PHASE.OPENED, 2n, 9n, MANIFEST2))
const P13 = positive('P13', 'withdraw 250 sats: V 1000 -> 750, exact P2PKH exit to the owner-chosen hash160, E1 -> E2', suite.P13, S_(K.E2.keyId, L.PHASE.OPENED, 2n, 10n, MANIFEST2))
const P14 = positive('P14', 'addValue 500 sats from a P2PKH payer: V 750 -> 1250, E2 -> E3', suite.P14, S_(K.E3.keyId, L.PHASE.OPENED, 2n, 11n, MANIFEST2))
const P15 = positive('P15', 'delist the listed Box (branch of P10): price := 0, sellerHash := 0, D1 -> D2', suite.P15, S_(K.D2.keyId, L.PHASE.SEALED, 2n, 8n, MANIFEST2))
const P18 = positive('P18', 'addValue while PACKED (any phase): the deposit itself, V 1000 -> 1500, A0 -> A1', suite.P18, S_(K.A1.keyId, L.PHASE.PACKED, 0n, 1n, L.ZERO32))
// import (0A): genesis from a Classic box (builder path), then the first QPS2 move of that Box
const CL = L.FIX.CLASSIC
const P16 = positive('P16', 'import: genesis from a Classic box - continuation-form output carrying boxId/contentRef/sealNo 3/SEALED, gen 0, owner := target32', suite.P16, S_(K.G0.keyId, L.PHASE.SEALED, CL.sealNo, 0n, CL.contentRef), suite.P16.state)
const P17 = positive('P17', 'transfer of the imported Box (its first QPS2 move: gen 0 -> 1), G0 -> G1', suite.P17, S_(K.G1.keyId, L.PHASE.SEALED, CL.sealNo, 1n, CL.contentRef))

// G4 fix 1 (#51): a listing lives on one state only — the one its owner listed. Every later owner move ends it.
const p19 = L.spend(C, { parent: suite.P10.tx, action: L.ACTION.TRANSFER, keys: K.D1, target: { keyId: K.D2.keyId }, payer: L.makePayer(20000, '7b'), tamper: { bitOrder } })
const P19 = positive('P19', 'list -> transfer: the move ends the listing, successor price 0 and sellerHash zero20, D1 -> D2', p19, S_(K.D2.keyId, L.PHASE.SEALED, 2n, 8n, MANIFEST2))
const relist51 = L.spend(C, { parent: suite.P15.tx, action: L.ACTION.LIST, keys: K.D2, target: { keyId: K.E0.keyId }, amount: L.FIX.PRICE, payHash160: L.FIX.SELLER_HASH160, payer: L.makePayer(20000, '7c'), tamper: { bitOrder } })
const P20 = positive('P20', 'list -> delist -> list: the new owner re-lists, price := 700 and sellerHash := the payout hash160 again, D2 -> E0', relist51, S_(K.E0.keyId, L.PHASE.SEALED, 2n, 9n, MANIFEST2, L.FIX.PRICE, L.FIX.SELLER_HASH160))
const p21 = L.claim(C, { parent: relist51.tx, target: { keyId: K.E1.keyId }, payer: L.makePayer(20000, '7d') })
const P21 = positive('P21', 'claim of the re-listed Box: 700 sats to sellerHash, owner := E1, gen + 1, listing cleared', p21, S_(K.E1.keyId, L.PHASE.SEALED, 2n, 10n, MANIFEST2), null, { method: 'claim' })
// the three G4 fix 1 positives are built here, not by buildSuite: registered so the code-region check (which is keyed by id) sees them
suite.P19 = p19
suite.P20 = relist51
suite.P21 = p21

// ---- code regions: every release-shape output shares ONE codePart (the canonical-zero constructor) --------------------
const RELEASE_OUTPUTS = ['P1', 'P2', 'P3', 'P4', 'P6', 'P7', 'P5', 'P8', 'P9', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P19', 'P20', 'P21']
const codeParts = new Map()
for (const id of RELEASE_OUTPUTS) {
  const hex = C.fromHex(suite[id].tx.outputs[0].script.toHex()).codePart.toHex()
  if (!codeParts.has(hex)) codeParts.set(hex, id)
}
const one = [...codeParts.keys()][0] || ''
const template = {
  deployLockBytes: dep.tx.outputs[0].script.toBuffer().length, continuationLockBytes: suite.P1.tx.outputs[0].script.toBuffer().length,
  chunks: dep.tx.outputs[0].script.chunks.length, codeParts: codeParts.size, codePartBytes: one.length / 2,
  artifactMd5: crypto.createHash('md5').update(fs.readFileSync(path.join(__dirname, artRel))).digest('hex'),
  codePartSha256: one ? sha256Hex(Buffer.from(one, 'hex')) : null,
  deployCodePartSha256: sha256Hex(C.fromHex(dep.tx.outputs[0].script.toHex()).codePart.toBuffer()),
  // the owner-literal shape has no scryptlib codePart of its own: its code region is the script minus the
  // (identical) state tail of the canonical deposit
  ownerLiteralCodeRegionSha256: sha256Hex(suite.P6L.tx.outputs[0].script.toBuffer().subarray(0, suite.P6L.tx.outputs[0].script.toBuffer().length - (suite.P6.tx.outputs[0].script.toBuffer().length - one.length / 2))),
  constantsInCodePart: [L.ISSUER_ID, L.COLLECTION_ID, L.BOX_ID].every(c => one.includes(c)),
}
for (const p of POS) console.log(`${p.id} ${p.ok ? 'OK  ' : 'FAIL'} ${p.name} | tx ${p.txBytes} B, txid ${p.txid}, Box out ${p.successorLockBytes} B, ${p.method}${p.protected ? ` unlock ${p.unlockChunks} pushes` : ''}, rule ${p.rule}, policy ${p.policy}${p.state ? `, state owner ${String(p.state.owner).slice(0, 8)} phase ${p.state.phase} sealNo ${p.state.sealNo} gen ${p.state.gen} price ${p.state.price} seller ${String(p.state.sellerHash).slice(0, 6)}` : ''}`)

// structure / error names (positional, as in slice 2b)
const BIT = { error: 'SCRIPT_ERR_EQUALVERIFY', check: /^Lamport bit \d+$/ }
const GADGET = { error: 'SCRIPT_ERR_VERIFY', check: 'OP_PUSH_TX gadget (preimage binding)' }
const OUTPUTS = { error: 'SCRIPT_ERR_EVAL_FALSE_IN_STACK', check: 'outputs rebuild (hashOutputs)' }
const KEYID = { error: 'SCRIPT_ERR_EQUALVERIFY', check: 'Lamport key id' }

// ---- cross-language vectors: signatures made by xlang/sign.py, verified by the compiled contract in the VM -------------
const XL_PATH = path.join(__dirname, 'xlang', 'vectors.json')
const XL_FILE = path.join('xlang', 'vectors.json')
const XL_SEEDS = { P1: 'boxsv42-g2-xlang-key-1-NEVER-FUND', P2: 'boxsv42-g2-xlang-key-2-NEVER-FUND' }
const ZEROSIG = new Array(256).fill(L.ZERO32), ZEROPK = new Array(512).fill(L.ZERO32)
const DUMMY = { secrets: [], pk: [] }
const XLANG = { results: [], notes: [], python: null, selftest: null, verify: null, identical: null, ok: true }
function python(args, input) {
  const r = cp.spawnSync('python', ['xlang/sign.py', ...args], { cwd: __dirname, encoding: 'utf8', input, maxBuffer: 64 << 20 })
  if (r.error) return { ok: false, stdout: '', stderr: String(r.error.message) }
  return { ok: r.status === 0, stdout: r.stdout, stderr: r.stderr }
}
// the transactions the Python-made signatures are checked in. Each entry: skel = the spend with a zero
// signature (fixes the preimage; the preimage does not depend on the witness), build(sig) = the same
// transaction with a real signature and the Python public key, truth = the message inputs of that transaction.
function xlangSkeletons(xkeys) {
  let tagN = 0x70
  const payer = () => L.makePayer(20000, (tagN++).toString(16))
  const msg = (st, action, target, pre) => ({ network: 0, boxId: L.BOX_ID, gen: String(st.gen), action: Number(action), role: 0, target, preimage: pre })
  const mk = (cfg) => sig => L.spend(C, Object.assign({}, cfg, { tamper: Object.assign({}, cfg.tamper, { sig: sig || ZEROSIG }) }))
  // X1: seal at gen 0 by Python key P1, on a canonical-zero deposit owned by P1
  const dep1 = L.deposit(C, xkeys.P1.keyId, L.FIX.V, { tag: (tagN++).toString(16) })
  const p1 = payer()
  const c1 = { parent: dep1.tx, action: L.ACTION.SEAL, keys: DUMMY, target: { keyId: K.A1.keyId }, manifest: MANIFEST, payer: p1, tamper: { bitOrder, pk: xkeys.P1.public } }
  // X2: transfer at gen 1 by Python key P2, on a Box deposited and sealed by the JS fixtures with P2 as target
  const dep2 = L.deposit(C, K.A0.keyId, L.FIX.V, { tag: (tagN++).toString(16) })
  const seal2 = L.spend(C, { parent: dep2.tx, action: L.ACTION.SEAL, keys: K.A0, target: { keyId: xkeys.P2.keyId }, manifest: MANIFEST, payer: payer(), tamper: { bitOrder } })
  const p2 = payer()
  const c2 = { parent: seal2.tx, action: L.ACTION.TRANSFER, keys: DUMMY, target: { keyId: K.B0.keyId }, payer: p2, tamper: { bitOrder, pk: xkeys.P2.public } }
  const t = {
    X1: { key: 'P1', build: mk(c1), expect: 'accept', alters: [], name: 'seal at gen 0, Python key P1' },
    X2: { key: 'P2', build: mk(c2), expect: 'accept', alters: [], name: 'transfer at gen 1, Python key P2' },
    X3: { key: 'P2', build: mk(c2), expect: 'reject', alters: ['gen'], name: 'Python signature over a stale generation (gen 0 on a gen-1 Box)' },
    X4: { key: 'P2', build: mk(c2), expect: 'reject', alters: ['preimage'], name: 'Python signature over other outputs (hashOutputs rewritten), true preimage presented' },
    X5: { key: 'P1', build: mk(c1), expect: 'reject', alters: ['action'], name: 'Python signature issued for "transfer", used to call "seal"' },
  }
  for (const id of Object.keys(t)) {
    const skel = t[id].build(null)
    const st = skel.state
    t[id].skel = skel
    t[id].truth = msg(st, id === 'X1' || id === 'X5' ? L.ACTION.SEAL : L.ACTION.TRANSFER, skel.target, skel.pre)
  }
  t.X3.request = Object.assign({}, t.X2.truth, { gen: String(t.X2.skel.state.gen - 1n) })
  t.X4.request = Object.assign({}, t.X2.truth, { preimage: L.tamperPreimage(t.X2.skel.pre, { field: 'hashOutputs', with: L.sha256(Buffer.from('boxsv42-xlang-other-outputs', 'utf8').toString('hex')) }) })
  t.X5.request = Object.assign({}, t.X1.truth, { action: Number(L.ACTION.TRANSFER) })
  for (const id of ['X1', 'X2']) t[id].request = t[id].truth
  return t
}
function xlang() {
  const file = fs.existsSync(XL_PATH) ? fs.readFileSync(XL_PATH, 'utf8') : null
  const py = cp.spawnSync('python', ['--version'], { encoding: 'utf8' })
  const hasPy = py.status === 0
  let doc = null
  if (hasPy) {
    XLANG.python = (py.stdout || py.stderr).trim()
    const st = python(['selftest'])
    XLANG.selftest = st.ok ? st.stderr.trim() : 'FAILED ' + st.stderr.trim()
    if (!st.ok) XLANG.ok = false
    if (file && !alt) {
      const vf = python(['verify', XL_FILE])
      XLANG.verify = vf.ok ? vf.stdout.trim() : 'FAILED ' + vf.stderr.trim()
      if (!vf.ok) XLANG.ok = false
    }
    // regenerate: keys, then the skeletons (they fix the preimages), then every signature in one call
    const keys = []
    for (const id of Object.keys(XL_SEEDS)) {
      const k = python(['key', '--seed', XL_SEEDS[id]])
      if (!k.ok) { XLANG.notes.push('sign.py key failed: ' + k.stderr.trim()); XLANG.ok = false; return }
      keys.push(Object.assign({ id }, JSON.parse(k.stdout)))
    }
    const xkeys = Object.fromEntries(keys.map(k => [k.id, k]))
    const sk = xlangSkeletons(xkeys)
    const req = { keys: keys.map(k => ({ id: k.id, seed: XL_SEEDS[k.id] })), messages: Object.keys(sk).map(id => Object.assign({ id, key: sk[id].key, expect: sk[id].expect, note: sk[id].name }, sk[id].request)) }
    const sg = python(['sign'], JSON.stringify(req))
    if (!sg.ok) { XLANG.notes.push('sign.py sign failed: ' + sg.stderr.trim()); XLANG.ok = false; return }
    const text = sg.stdout
    doc = JSON.parse(text)
    if (!alt) {
      if (file !== text) {
        if (xlangWrite) { fs.writeFileSync(XL_PATH, text); XLANG.identical = file === null ? 'written' : 'rewritten'; XLANG.notes.push(`xlang/vectors.json ${XLANG.identical} from xlang/sign.py`) }
        else { XLANG.ok = false; XLANG.notes.push(file === null ? 'xlang/vectors.json is missing: run node vectors.js --xlang-write' : 'xlang/vectors.json is stale for this artifact: run node vectors.js --xlang-write') }
      } else XLANG.identical = true
    }
    verifyXlang(doc, xkeys, sk)
  } else {
    XLANG.notes.push('python not found on PATH: the committed xlang/vectors.json is verified against the contract; regeneration, selftest and sign.py verify are skipped')
    if (!file) { XLANG.ok = false; XLANG.notes.push('xlang/vectors.json is missing'); return }
    doc = JSON.parse(file)
    verifyXlang(doc, null, null)
  }
}
function verifyXlang(doc, xkeysRegen, skRegen) {
  const xkeys = xkeysRegen || Object.fromEntries(doc.keys.map(k => [k.id, k]))
  for (const k of doc.keys) if (sha256Hex(Buffer.from(k.public.join(''), 'hex')) !== k.keyId) { XLANG.ok = false; XLANG.notes.push(`key ${k.id}: key ID is not SHA256(public || public)`) }
  const sk = skRegen || xlangSkeletons(xkeys)
  for (const v of doc.vectors) {
    const t = sk[v.id]
    if (!t) { XLANG.results.push({ id: v.id, ok: false, why: 'unknown vector' }); continue }
    const diff = Object.keys(t.truth).filter(f => String(v.message[f]) !== String(t.truth[f]))
    const bound = JSON.stringify(diff) === JSON.stringify(t.alters)
    const r = t.build(v.signature)
    const rule = L.verifyTraced(r.tx, r.parents, L.RULE_FLAGS)
    const policy = rule.success ? L.verify(r.tx, r.parents, L.POLICY_FLAGS) : { success: false, error: 'skipped' }
    const check = rule.success ? null : loc.label(rule.at.pc, rule.error)
    const wantAccept = v.expect === 'accept' && !alt
    const st = rule.success ? stateOf(r.tx.outputs[0].script) : null
    const expectState = v.id === 'X1' ? S_(K.A1.keyId, L.PHASE.SEALED, 1n, 1n, MANIFEST) : v.id === 'X2' ? S_(K.B0.keyId, L.PHASE.SEALED, 1n, 2n, MANIFEST) : null
    const ok = bound && (wantAccept
      ? rule.success && policy.success && JSON.stringify(toStr(st)) === JSON.stringify(toStr(expectState))
      : !rule.success && BIT.check.test(check || ''))
    XLANG.results.push({ id: v.id, name: t.name, ok, txBytes: r.tx.uncheckedSerialize().length / 2, txid: r.tx.id, verdict: rule.success ? 'ACCEPTED' : `rejected [${check}]`, policy: policy.success ? 'OK' : policy.error, alters: diff, why: ok ? null : `${bound ? '' : 'message inputs differ from the transaction in ' + JSON.stringify(diff) + '; '}${rule.success ? 'ACCEPTED' : 'rejected [' + check + ']'} (want ${wantAccept ? 'accepted' : 'rejected at the Lamport loop'})` })
    if (!ok) XLANG.ok = false
  }
}
if (!sabotage) xlang()

// ---- negatives: each is an ISOLATED single-field mutation of an otherwise valid spend ----------------------------
const PARENT = { dep: dep.tx, seal: suite.P1.tx, xfer: suite.P2.tx, open: suite.P3.tx, xfer2: suite.P4.tx, resealed: suite.P8.tx, listed: suite.P10.tx, claimed: suite.P11.tx, opened2: suite.P12.tx, withdrawn: suite.P13.tx, added: suite.P14.tx }
let tagN = 0x50
const payer = () => L.makePayer(20000, (tagN++).toString(16))
// N74-N78: the release parent must be delisted by its move. In the transition-sabotage child the same
// parent must instead carry the listing forward, so its claim really exercises a listed Box and is accepted.
const listingParentTamper = () => sabotage === 'listing-ends-on-move' ? { bitOrder, keepsListing: true } : { bitOrder }
const R_ = id => ({ rule: id })
const XFER = ['seal', 'TRANSFER', 'A1', 'B0'] // a sealed Box, one move after the seal
const ADDV = ['seal', 'ADD_VALUE', 'A1', 'B0']
const LISTED = ['seal', 'LIST', 'A1', 'B0']
// a continuation Box whose state no valid transition can reach (the suffix is rewritten off chain)
function withState(parentTx, patch) {
  const inst = C.fromHex(parentTx.outputs[0].script.toHex())
  const tx = new L.bsv.Transaction(parentTx.uncheckedSerialize())
  tx.outputs[0].setScript(inst.getNewStateScript({ ...L.readState(inst), ...patch }))
  return tx
}
const third = () => L.output(L.bsv.Script.fromHex('6a04deadbeef'), 1) // an OP_RETURN output: not P2PKH
const NEG = [
  // ---- slice 2b (36 vectors, unchanged except N31's byte: 0x04 is withdraw now) ----
  { id: 'N01', name: 'LSB-first Lamport signature (research bit order, not G1)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { bitOrder: 'lsb' }, expect: BIT, sabotage: 'bit-order' },
  { id: 'N02', name: 'wrong domain: signature over the research tag QPS-01-BOXSV-V1-TESTNET', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { tag: L.RESEARCH_TAG }, expect: BIT, sabotage: 'domain' },
  { id: 'N03', name: 'stale generation: signature over gen 0 on a gen-1 Box', base: ['seal', 'TRANSFER', 'A1', 'B0'], tamper: { gen: 0n }, expect: BIT, sabotage: 'gen-binding' },
  { id: 'N04', name: 'skipped generation: signature over gen 2 on a gen-1 Box', base: ['seal', 'TRANSFER', 'A1', 'B0'], tamper: { gen: 2n }, expect: BIT },
  { id: 'N05', name: 'target32 equals the current owner (reusing the key)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { target: K.A0.keyId }, expect: R_('target-not-owner'), sabotage: 'target-not-owner' },
  { id: 'N06', name: 'former owner (A1) signs after transferring to B', base: ['xfer', 'TRANSFER', 'B0', 'C'], tamper: { keys: K.A1 }, expect: KEYID, sabotage: 'owner-binding' },
  { id: 'N07', name: 'genesis owner (A0) signs two moves later', base: ['xfer', 'TRANSFER', 'B0', 'C'], tamper: { keys: K.A0 }, expect: KEYID },
  { id: 'N08', name: 'open twice', base: ['open', 'OPEN', 'B1', 'C'], expect: R_('phase-open'), sabotage: 'phase-open' },
  { id: 'N09', name: 'preimage tampered: input value rewritten', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'value' } }, expect: GADGET },
  { id: 'N10', name: 'preimage tampered: sighash type 01 instead of 41', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'sighashType' } }, expect: GADGET },
  { id: 'N11', name: 'preimage tampered: nVersion 1 inside the preimage', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'nVersion', with: 1 } }, expect: GADGET },
  { id: 'N12', name: 'preimage tampered: sequence rewritten', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'sequence', with: 0xfffffffe } }, expect: GADGET },
  { id: 'N13', name: 'network mismatch: signature over network 01', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { network: 1 }, expect: BIT, sabotage: 'network-binding' },
  { id: 'N14', name: 'zero target32', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { target: L.ZERO32 }, expect: R_('target-nonzero'), sabotage: 'target-nonzero' },
  { id: 'N15', name: 'transaction version 1 with a valid signature', base: ['dep', 'SEAL', 'A0', 'A1'], version: 1, expect: R_('tx-version'), sabotage: 'tx-version' },
  { id: 'N16', name: 'signature issued for different outputs, presented with the true preimage', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { signPreimage: { field: 'hashOutputs', with: L.sha256(Buffer.from('other-outputs', 'utf8').toString('hex')) } }, expect: BIT },
  { id: 'N17', name: 'Box value not preserved (1000 -> 999 sats in the output), properly re-signed', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { boxValue: Vn - 1n }, expect: OUTPUTS, sabotage: 'outputs' },
  { id: 'N18', name: 'successor built by a fresh constructor (deploy-form suffix)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { successor: 'fresh-constructor' }, expect: OUTPUTS },
  { id: 'N19', name: 'seal twice (the Box is already SEALED)', base: ['seal', 'SEAL', 'A1', 'B0'], expect: R_('seal-fresh'), sabotage: 'seal-fresh' },
  { id: 'N20', name: 'transfer while PACKED', base: ['dep', 'TRANSFER', 'A0', 'A1'], expect: R_('phase-transfer'), sabotage: 'phase-transfer' },
  { id: 'N21', name: 'action not bound: signature over "seal" used to call "transfer"', base: ['seal', 'TRANSFER', 'A1', 'B0'], tamper: { action: 1 }, expect: BIT, sabotage: 'action-binding' },
  { id: 'N22', name: 'target32 not bound: signature over a different target32 than the one supplied', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { signTarget: L.ZERO32 }, expect: BIT, sabotage: 'target-binding' },
  { id: 'N23', name: 'role not bound: signature over role 01', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { role: 1 }, expect: BIT, sabotage: 'role-binding' },
  { id: 'N24', name: 'seal that leaves contentRef empty (manifest not recorded in the successor)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { sealKeepsContentRef: true }, expect: OUTPUTS, sabotage: 'contentref-seal' },
  { id: 'N25', name: 'successor state differs from the transition (gen + 2)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { stateOverride: { gen: 2n } }, expect: OUTPUTS },
  { id: 'N26', name: 'one corrupted signature element (bit 7)', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { sigElement: 7 }, expect: { error: 'SCRIPT_ERR_EQUALVERIFY', check: 'Lamport bit 7' } },
  { id: 'N27', name: 'a non-owner Lamport key signs', base: ['dep', 'SEAL', 'R', 'A1'], expect: KEYID },
  { id: 'N28', name: 'surplus stack item prepended: accepted at rule flags, rejected by CLEANSTACK', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { afterSign: surplus }, gate: 'SCRIPT_ERR_CLEANSTACK' },
  { id: 'N29', name: 'non-minimal push: accepted at rule flags, rejected by MINIMALDATA', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { afterSign: nonMinimal }, gate: 'SCRIPT_ERR_MINIMALDATA' },
  { id: 'N30', name: 'unknown action byte 0x00 (deposit is a genesis, not an owner action)', base: ['dep', 'SEAL', 'A0', 'A1'], action: 0n, expect: R_('move-selector') },
  { id: 'N31', name: 'unknown action byte 0x0B (downgrade: not built, pending owner confirmation)', base: ['dep', 'SEAL', 'A0', 'A1'], action: 0x0b, expect: R_('move-selector') },
  { id: 'N32', name: 'seal with an empty manifest', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { manifest: L.ZERO32 }, expect: R_('manifest-nonzero'), sabotage: 'manifest-nonzero' },
  { id: 'N33', name: 'spent Box in unknown phase 3 (constructed state)', parentTx: () => withState(suite.P1.tx, { phase: 3n }), base: ['x', 'TRANSFER', 'A1', 'B0'], expect: R_('phase-max') },
  { id: 'N34', name: 'generation at 2^64-1 cannot advance (constructed state)', parentTx: () => withState(suite.P1.tx, { gen: 0xffffffffffffffffn }), base: ['x', 'TRANSFER', 'A1', 'B0'], expect: R_('gen-overflow'), sabotage: 'gen-overflow' },
  { id: 'N35', name: 'preimage hash-type field 41000100 (low byte still 0x41), owner-signed over that preimage', base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { preimage: { field: 'hashType', with: '41000100' } }, expect: GADGET },
  { id: 'N36', name: 'zero-value Box output (constructed with 0 sats)', parentTx: () => L.deposit(C, K.A0.keyId, 0, { tag: '6e' }).tx, base: ['x', 'SEAL', 'A0', 'A1'], expect: R_('value-min'), sabotage: 'value-min' },
  // ---- slice 2c: value rules (G2.md section 5) ----
  { id: 'N37', name: 'withdraw while SEALED', base: ['resealed', 'WITHDRAW', 'C1', 'D'], amount: L.FIX.R, payHash160: L.FIX.EXIT_HASH160, expect: R_('phase-withdraw'), sabotage: 'phase-withdraw' },
  { id: 'N38', name: 'withdraw with R > V-1 (R = V, the whole Box value: V\' would be 0)', base: ['opened2', 'WITHDRAW', 'E1', 'E2'], amount: Vn, payHash160: L.FIX.EXIT_HASH160, expect: R_('value-min'), sabotage: 'value-min' },
  { id: 'N39', name: 'withdraw with R = 0', base: ['opened2', 'WITHDRAW', 'E1', 'E2'], amount: 0n, payHash160: L.FIX.EXIT_HASH160, expect: R_('withdraw-min'), sabotage: 'withdraw-min' },
  { id: 'N40', name: "withdraw with V' != V - R (witness R = 250, Box output V - 249)", base: ['opened2', 'WITHDRAW', 'E1', 'E2'], amount: L.FIX.R, payHash160: L.FIX.EXIT_HASH160, tamper: { newValue: Vn - L.FIX.R + 1n, boxValue: Vn - L.FIX.R + 1n }, expect: R_('withdraw-value'), sabotage: 'withdraw-value' },
  { id: 'N41', name: 'withdraw with the exit output amount off by one (R + 1 sats paid out)', base: ['opened2', 'WITHDRAW', 'E1', 'E2'], amount: L.FIX.R, payHash160: L.FIX.EXIT_HASH160, tamper: { exitValue: L.FIX.R + 1n }, expect: OUTPUTS, sabotage: 'outputs' },
  { id: 'N42', name: 'withdraw exit to a different hash160 than the witnessed one', base: ['opened2', 'WITHDRAW', 'E1', 'E2'], amount: L.FIX.R, payHash160: L.FIX.EXIT_HASH160, tamper: { exitHash: L.FIX.OTHER_HASH160 }, expect: OUTPUTS, sabotage: 'outputs' },
  { id: 'N43', name: "addValue with a wrong delta (witness delta = 500, Box output V + 499)", base: ADDV, amount: L.FIX.DELTA, tamper: { newValue: Vn + L.FIX.DELTA - 1n, boxValue: Vn + L.FIX.DELTA - 1n }, expect: R_('addvalue-value'), sabotage: 'addvalue-value' },
  { id: 'N44', name: "addValue with delta 0 (V' == V)", base: ADDV, amount: 0n, expect: R_('addvalue-min'), sabotage: 'addvalue-min' },
  { id: 'N45', name: 'addValue creating a third, non-P2PKH output (OP_RETURN)', base: ADDV, amount: L.FIX.DELTA, tamper: { extraOutput: third() }, expect: OUTPUTS, sabotage: 'outputs' },
  { id: 'N46', name: "value leaving while SEALED: sealed transfer with V' = V - 1 (witness and output agree); the outputs rebuild is a second guard", base: XFER, tamper: { newValue: Vn - 1n, boxValue: Vn - 1n }, expect: R_('value-preserved'), sabotage: 'value-preserved' },
  { id: 'N47', name: 'value leaving while SEALED: sealed transfer pays 1 sat of the Box into the change output', base: XFER, tamper: { boxValue: Vn - 1n }, expect: OUTPUTS, sabotage: 'outputs' },
  { id: 'N48', name: "addValue with a negative delta (V' = V - 1)", base: ADDV, amount: -1n, expect: R_('addvalue-min'), sabotage: 'addvalue-min' },
  // ---- slice 2c: reseal ----
  { id: 'N49', name: 'reseal while SEALED', base: ['resealed', 'RESEAL', 'C1', 'D'], expect: R_('phase-reseal'), sabotage: 'phase-reseal' },
  { id: 'N50', name: 'reseal with an empty manifest', base: ['open', 'RESEAL', 'B1', 'C'], tamper: { manifest: L.ZERO32 }, expect: R_('manifest-reseal'), sabotage: 'manifest-reseal' },
  { id: 'N51', name: 'reseal that keeps sealNo in the successor (seal # not incremented)', base: ['open', 'RESEAL', 'B1', 'C'], tamper: { resealKeepsSealNo: true }, expect: OUTPUTS },
  { id: 'N52', name: 'reseal that keeps the old manifest in the successor', base: ['open', 'RESEAL', 'B1', 'C'], manifest: MANIFEST2, tamper: { stateOverride: { contentRef: MANIFEST } }, expect: OUTPUTS },
  // ---- slice 2c: list / delist ----
  { id: 'N53', name: 'list with price 0', base: LISTED, amount: 0n, payHash160: L.FIX.SELLER_HASH160, expect: R_('price-positive'), sabotage: 'price-positive' },
  { id: 'N54', name: 'list while PACKED', base: ['dep', 'LIST', 'A0', 'A1'], amount: L.FIX.PRICE, payHash160: L.FIX.SELLER_HASH160, expect: R_('phase-list'), sabotage: 'phase-list' },
  { id: 'N55', name: 'delist by a non-owner', base: ['listed', 'DELIST', 'R', 'D2'], expect: KEYID, sabotage: 'owner-binding' },
  { id: 'N56', name: 'delist while PACKED', base: ['dep', 'DELIST', 'A0', 'A1'], expect: R_('phase-list'), sabotage: 'phase-list' },
  { id: 'N57', name: 'list successor carrying a different price than the witness (700 -> 701)', base: LISTED, amount: L.FIX.PRICE, payHash160: L.FIX.SELLER_HASH160, tamper: { listPrice: L.FIX.PRICE + 1n }, expect: OUTPUTS },
  // ---- slice 2c: claim (no owner signature) and the selector rule ----
  { id: 'N58', name: 'claim with no payout (the claimant keeps the price)', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, tamper: { noPayout: true }, expect: OUTPUTS, sabotage: 'claim-outputs' },
  { id: 'N59', name: 'claim with a wrong payout amount (price - 1)', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, tamper: { payout: L.FIX.PRICE - 1n }, expect: OUTPUTS, sabotage: 'claim-outputs' },
  { id: 'N60', name: 'claim paying a hash160 other than sellerHash', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, tamper: { payoutHash: L.FIX.OTHER_HASH160 }, expect: OUTPUTS, sabotage: 'claim-outputs' },
  { id: 'N61', name: 'claim while price == 0 (the Box is not for sale)', kind: 'claim', base: ['seal', 'CLAIM', 'R', 'R'], target: K.R.keyId, expect: R_('claim-price'), sabotage: 'claim-price' },
  { id: 'N62', name: 'claim again after a claim (the listing was reset)', kind: 'claim', base: ['claimed', 'CLAIM', 'R', 'R'], target: K.R.keyId, expect: R_('claim-price') },
  { id: 'N63', name: 'claim that changes the Box value (V + 1 taken from the claimant)', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, tamper: { boxValue: Vn + 1n }, expect: OUTPUTS, sabotage: 'claim-outputs' },
  { id: 'N64', name: 'price not reset after claim (successor keeps price 700 and sellerHash)', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, tamper: { claimKeepsListing: true }, expect: OUTPUTS, sabotage: 'claim-outputs' },
  { id: 'N65', name: 'claim selector 09 presented to the OWNER path as a plain rotation, owner-signed over action 09', kind: 'claim', base: ['listed', 'CLAIM', 'D1', 'E0'], tamper: { viaMove: true, action: 9n, noPayout: true, keys: K.D1 }, expect: R_('move-selector'), sabotage: 'move-selector' },
  { id: 'N66', name: 'claim attempted through the OWNER path by a non-owner (selector 09, zero key material)', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'E0'], tamper: { viaMove: true, action: 9n, noPayout: true }, expect: R_('move-selector') },
  { id: 'N67', name: 'an OWNER action byte (02 transfer) presented through the CLAIM path, no signature, payment included', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'E0'], tamper: { action: 2n }, expect: R_('claim-selector'), sabotage: 'claim-selector' },
  { id: 'N68', name: 'former owner after claim: the seller (D1) signs a transfer of the Box the buyer claimed', base: ['claimed', 'TRANSFER', 'D1', 'D2'], expect: KEYID, sabotage: 'owner-binding' },
  { id: 'N69', name: 'claim with target32 == 0', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], tamper: { target: L.ZERO32 }, expect: R_('claim-target-nonzero'), sabotage: 'claim-target-nonzero' },
  { id: 'N70', name: 'claim with target32 == the seller key (no rotation)', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.D1.keyId, expect: R_('claim-target-not-owner'), sabotage: 'claim-target-not-owner' },
  { id: 'N71', name: 'claim in a version-1 transaction', kind: 'claim', base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, version: 1, expect: R_('claim-tx-version'), sabotage: 'claim-tx-version' },
  { id: 'N72', name: 'addValue on a Box in unknown phase 3 (constructed state; the one action with no phase rule of its own)', parentTx: () => withState(suite.P1.tx, { phase: 3n }), base: ['x', 'ADD_VALUE', 'A1', 'B0'], amount: L.FIX.DELTA, expect: R_('phase-max'), sabotage: 'phase-max' },
  { id: 'N73', name: 'claim of a Box that is listed but PACKED (constructed state: no valid path lists a PACKED Box)', kind: 'claim', parentTx: () => withState(suite.P10.tx, { phase: L.PHASE.PACKED }), base: ['listed', 'CLAIM', 'R', 'R'], target: K.E0.keyId, expect: R_('claim-phase'), sabotage: 'claim-phase' },

  // G4 fix 1 (#51): a listing must not survive an owner move. Each owner move below zeroes price and
  // sellerHash in the successor, so the claim that follows fails at 'claim requires price > 0'. Under the
  // listing-ends-on-move sabotage the zeroing block is gone, the listing rides through the move, and the
  // same claim is accepted — the differential that names this transition rule.
  { id: 'N74', name: 'claim after list -> transfer: the move ended the listing (successor price 0)', kind: 'claim',
    parentTx: () => L.spend(C, { parent: suite.P10.tx, action: L.ACTION.TRANSFER, keys: K.D1, target: { keyId: K.D2.keyId }, payer: payer(), tamper: listingParentTamper() }).tx,
    base: ['x', 'CLAIM', 'R', 'R'], target: K.E0.keyId, expect: R_('claim-price'), sabotage: 'listing-ends-on-move' },
  { id: 'N75', name: 'claim after list -> open: the move ended the listing (successor price 0)', kind: 'claim',
    parentTx: () => L.spend(C, { parent: suite.P10.tx, action: L.ACTION.OPEN, keys: K.D1, target: { keyId: K.D2.keyId }, payer: payer(), tamper: listingParentTamper() }).tx,
    base: ['x', 'CLAIM', 'R', 'R'], target: K.E0.keyId, expect: R_('claim-price'), sabotage: 'listing-ends-on-move' },
  { id: 'N76', name: 'claim after list -> open -> reseal: the move ended the listing (successor price 0)', kind: 'claim',
    parentTx: () => {
      const opened = L.spend(C, { parent: suite.P10.tx, action: L.ACTION.OPEN, keys: K.D1, target: { keyId: K.D2.keyId }, payer: payer(), tamper: listingParentTamper() }).tx
      return L.spend(C, { parent: opened, action: L.ACTION.RESEAL, keys: K.D2, target: { keyId: K.E0.keyId }, manifest: MANIFEST2, payer: payer(), tamper: listingParentTamper() }).tx
    },
    base: ['x', 'CLAIM', 'R', 'R'], target: K.E1.keyId, expect: R_('claim-price'), sabotage: 'listing-ends-on-move' },
  { id: 'N77', name: 'claim after list -> addValue: the move ended the listing (successor price 0)', kind: 'claim',
    parentTx: () => L.spend(C, { parent: suite.P10.tx, action: L.ACTION.ADD_VALUE, keys: K.D1, target: { keyId: K.D2.keyId }, amount: L.FIX.DELTA, payer: payer(), tamper: listingParentTamper() }).tx,
    base: ['x', 'CLAIM', 'R', 'R'], target: K.E0.keyId, expect: R_('claim-price'), sabotage: 'listing-ends-on-move' },
  { id: 'N78', name: 'claim after list -> open -> withdraw: the move ended the listing (successor price 0)', kind: 'claim',
    parentTx: () => {
      const opened = L.spend(C, { parent: suite.P10.tx, action: L.ACTION.OPEN, keys: K.D1, target: { keyId: K.D2.keyId }, payer: payer(), tamper: listingParentTamper() }).tx
      return L.spend(C, { parent: opened, action: L.ACTION.WITHDRAW, keys: K.D2, target: { keyId: K.E0.keyId }, amount: L.FIX.R, payHash160: L.FIX.EXIT_HASH160, payer: payer(), tamper: listingParentTamper() }).tx
    },
    base: ['x', 'CLAIM', 'R', 'R'], target: K.E1.keyId, expect: R_('claim-price'), sabotage: 'listing-ends-on-move' },
]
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
const SAB_IDS = id => NEG.filter(n => n.sabotage === id).map(n => n.id)
// rule check -> the opcode(s) the sabotage variant lacks (release coordinates). Filled by the differential, or
// in --fast from the last full run's evidence when the artifact is unchanged.
let pcOf = {}
if (fast && !sabotage && !alt) {
  const prev = path.join(__dirname, 'evidence', 'qps2-vectors.json')
  if (fs.existsSync(prev)) {
    const e = JSON.parse(fs.readFileSync(prev, 'utf8'))
    if (e.template && e.checkPcs && e.template.artifactMd5 === crypto.createHash('md5').update(fs.readFileSync(path.join(__dirname, artRel))).digest('hex')) pcOf = e.checkPcs
    else console.log('NOTE --fast: evidence/qps2-vectors.json was produced by another artifact; rule checks are asserted by error class only')
  } else console.log('NOTE --fast: no evidence from a full run; rule checks are asserted by error class only')
}
for (const [id, pcs] of Object.entries(pcOf)) for (const pc of pcs) if (RULE[id]) loc.setName(pc, RULE[id][0])

function build(n) {
  const bit = { bitOrder }
  const parent = n.parentTx ? n.parentTx() : PARENT[n.base[0]]
  if (n.kind === 'claim') return L.claim(C, { parent, target: { keyId: n.target || K[n.base[3]].keyId }, payer: payer(), version: n.version, tamper: Object.assign({}, bit, n.tamper) })
  return L.spend(C, { parent, action: n.action != null ? n.action : L.ACTION[n.base[1]], keys: K[n.base[2]], target: { keyId: n.target || K[n.base[3]].keyId }, manifest: n.manifest != null ? n.manifest : MANIFEST, amount: n.amount, payHash160: n.payHash160, payer: payer(), version: n.version, tamper: Object.assign({}, bit, n.tamper) })
}
function runNegative(n) {
  const r = build(n)
  dump(n.gate ? 'reject-policy' : 'reject', r, { id: n.id, name: n.name })
  const rule = L.verifyTraced(r.tx, r.parents, L.RULE_FLAGS)
  const at = rule.at || {}
  const rec = { id: n.id, name: n.name, kind: n.kind === 'claim' ? 'claim' : 'move', sabotage: n.sabotage || null, gate: n.gate || null, ...sizes(r), txid: r.tx.id, rule: { success: rule.success, error: rule.error || null, pc: at.pc != null ? at.pc : null, opcode: at.opcode || null, steps: at.steps != null ? at.steps : null } }
  if (n.gate) {
    const policy = L.verify(r.tx, r.parents, L.POLICY_FLAGS)
    rec.policy = { success: policy.success, error: policy.error || null }
    rec.ok = rule.success && !policy.success && policy.error === n.gate
    rec.why = rec.ok ? null : `rule ${rule.success} (want accepted), policy ${policy.error} (want ${n.gate})`
    return rec
  }
  rec.check = rule.success ? null : loc.label(at.pc, rule.error)
  if (sabotage) { // child run: with that one rule reverted the vector must now be ACCEPTED
    rec.ok = rule.success
    rec.why = rec.ok ? null : `still rejected: ${rule.error} @${at.pc} [${rec.check}]`
    return rec
  }
  if (n.expect.rule) {
    const want = pcOf[n.expect.rule]
    rec.derived = alt ? 'n/a (--alt)' : !!want
    if (want) rec.ok = !rule.success && want.includes(at.pc)
    else rec.ok = !rule.success && rule.error === RULE[n.expect.rule][1]
    rec.why = rec.ok ? null : `got ${rule.success ? 'ACCEPTED' : `${rule.error} @${at.pc} [${rec.check}]`}, want ${want ? `${RULE[n.expect.rule][0]} (pc ${want.join('/')})` : RULE[n.expect.rule][0]} by error class ${RULE[n.expect.rule][1]}`
  } else {
    rec.ok = !rule.success && rule.error === n.expect.error && (n.expect.check instanceof RegExp ? n.expect.check.test(rec.check) : rec.check === n.expect.check)
    rec.why = rec.ok ? null : `got ${rule.success ? 'ACCEPTED' : `${rule.error} @${at.pc} [${rec.check}]`}, want ${n.expect.error} [${n.expect.check}]`
  }
  return rec
}
let negs = []

// ---- child run: one sabotage variant -----------------------------------------------------------------------------
if (sabotage) {
  negs = NEG.filter(n => n.sabotage === sabotage).map(runNegative)
  // locate the check this variant lacks: the same lock script, release vs variant (lib.js removedChecks)
  let pcs = []
  try {
    const rel = L.loadContract() // the release artifact
    const a = L.deposit(rel, K.A0.keyId, L.FIX.V, { tag: '66' }).tx.outputs[0].script
    const b = suite.P6.tx.outputs[0].script // the same deposit built against the variant
    pcs = L.removedChecks(a, b)
    if (RULE[sabotage] && pcs.length === 0) throw new Error('the variant is not the release script minus one assert block')
  } catch (e) {
    console.log(`SABOTAGE ${sabotage} FAILED locate: ${e.message}`)
    process.exit(1)
  }
  const ids = SAB_IDS(sabotage)
  const binding = BINDING.includes(sabotage), transition = TRANSITION.includes(sabotage), redundant = REDUNDANT.includes(sabotage)
  const moves = POS.filter(p => p.protected)
  // a binding constant may still match one action (seal = 01) or gen 0, so ONE move rejected at the loop is enough
  const chainOk = binding ? moves.some(p => !p.ok && BIT.check.test(p.check || '')) : transition ? moves.some(p => !p.ok) : moves.every(p => p.ok)
  // a redundant rule: the vector must still be rejected, by the second guard (the outputs rebuild)
  if (redundant) for (const n of negs) {
    n.ok = !n.rule.success && n.rule.error === OUTPUTS.error && n.check === OUTPUTS.check
    n.why = n.ok ? null : `want still rejected at the outputs rebuild, got ${n.rule.success ? 'ACCEPTED' : n.rule.error + ' [' + n.check + ']'}`
  }
  const vectorsOk = negs.every(n => n.ok)
  const good = ids.length > 0 && chainOk && vectorsOk
  const what = binding ? 'accepted as expected; valid moves are now rejected at the Lamport loop' : transition ? 'accepted as expected; the valid chain no longer passes either' : redundant ? 'located as expected; the vector is still rejected by the second guard, the outputs rebuild' : 'accepted as expected; the valid chain still passes'
  const locationNote = transition && pcs.length === 0 ? ' state write: no removed check to locate;' : ''
  console.log(`SABOTAGE ${sabotage} ${good ? 'OK' : 'FAILED'} ${ids.join(',')} ${good ? what : 'NOT all accepted'}${locationNote} removedCheck ${pcs.join(',') || '-'}`)
  if (!good) {
    for (const p of POS) console.log(`   ${p.id} ok=${p.ok} ${p.rule}`)
    for (const n of negs) console.log(`   ${n.id} ok=${n.ok} ${n.why}`)
    process.exit(1)
  }
  process.exit(0)
}

// ---- child run: an alternative encoding ---------------------------------------------------------------------------
if (alt) {
  negs = NEG.map(runNegative)
  const releaseOrder = runNegative({ id: 'X01', name: `release bit order (msb) signature against the ${alt} contract`, base: ['dep', 'SEAL', 'A0', 'A1'], tamper: { bitOrder: 'msb' }, expect: BIT })
  const xlangRejected = XLANG.results.filter(x => x.id === 'X1' || x.id === 'X2')
  const xlangOk = xlangRejected.length === 2 && xlangRejected.every(x => x.ok) && XLANG.results.filter(x => !['X1', 'X2'].includes(x.id)).every(x => x.ok)
  const good = POS.every(p => p.ok) && negs.every(n => n.ok) && releaseOrder.ok && codeParts.size === 1 && xlangOk
  console.log(`ALT ${alt} ${good ? 'OK' : 'FAILED'} positives ${POS.filter(p => p.ok).length}/${POS.length} (rule and policy flags), negatives ${negs.filter(n => n.ok).length}/${negs.length} (rule checks by error class), release-order signature ${releaseOrder.ok ? 'rejected' : 'NOT rejected'} [${releaseOrder.check}], python MSB-first signature ${xlangOk ? 'rejected at the Lamport loop' : 'NOT verified'}${XLANG.python ? '' : ' (python not found)'}`)
  if (!good) { for (const p of POS) if (!p.ok) console.log(`   ${p.id} ${p.rule}`); for (const n of negs) if (!n.ok) console.log(`   ${n.id} ${n.why}`); console.log(`   ${releaseOrder.id} ${releaseOrder.why}`); for (const x of XLANG.results) if (!x.ok) console.log(`   ${x.id} ${x.why}`) }
  process.exit(good ? 0 : 1)
}

// ---- main run: the sabotage differential locates every rule check, then the negatives are judged ----------------------
const sab = [], alternatives = []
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
    if (c1.status === 0 && c2.status === 0 && pcs.length) pcOf[id] = pcs
    sab.push({ id, vectors: SAB_IDS(id), removedCheckPc: pcs.length ? pcs : null, ok: c1.status === 0 && c2.status === 0, line, ms: Date.now() - t0 })
    console.log(line ? `${line} (${Date.now() - t0} ms)` : `SABOTAGE ${id} FAILED\n${c1.stderr}${c2.stderr}`)
    // on failure, the child's own detail lines (the failing vectors), never the passing positives
    const detail = c2.stdout.split('\n').filter(l => l.startsWith('   ') && !l.includes(' ok=true ')).slice(0, 12).join('\n')
    if (detail) console.log(detail)
  }
  for (const [id, pcs] of Object.entries(pcOf)) for (const pc of pcs) if (RULE[id]) loc.setName(pc, RULE[id][0])
}
negs = NEG.map(runNegative)

// ---- builder-level guards of the import genesis (not Script: nothing on chain can see the Classic box) ----------------
const BUILDERS = []
function builder(id, name, fn, want) {
  let got = null
  try { fn() } catch (e) { got = e.message }
  BUILDERS.push({ id, name, ok: got !== null && got.includes(want), error: got })
}
builder('B1', 'import with a mismatched boxId: the builder refuses', () => L.importGenesis(C, Object.assign({}, CL, { boxId: L.sha256(Buffer.from('another-classic-box', 'utf8').toString('hex')) }), K.G0.keyId, L.FIX.V, { tag: '7a' }), 'boxId does not match')
builder('B2', 'import of a PACKED Classic box: the builder refuses (a Classic box is sealed)', () => L.importGenesis(C, Object.assign({}, CL, { phase: L.PHASE.PACKED }), K.G0.keyId, L.FIX.V, { tag: '7a' }), 'SEALED')
builder('B3', 'import with sealNo 0 and an empty manifest: the builder refuses', () => L.importGenesis(C, Object.assign({}, CL, { sealNo: 0n, contentRef: L.ZERO32 }), K.G0.keyId, L.FIX.V, { tag: '7a' }), 'sealNo >= 1')

// ---- evidence ---------------------------------------------------------------------------------------------------
const artPath = path.join(__dirname, artRel)
const artMd5 = crypto.createHash('md5').update(fs.readFileSync(artPath)).digest('hex')
const out = {
  artifact: artRel.replace(/\\/g, '/'), flags: { rule: L.RULE_FLAGS, policy: L.POLICY_FLAGS }, template,
  positives: POS.map(p => Object.assign({}, p, { exec: undefined, ops: undefined })), negatives: negs, builders: BUILDERS,
  xlang: { python: XLANG.python, selftest: XLANG.selftest, signPyVerify: XLANG.verify, regeneratedIdentical: XLANG.identical, results: XLANG.results, notes: XLANG.notes },
  checkPcs: toStr(pcOf),
}
if (!fast) {
  // ---- alternative encodings: verified the same way, but NOT the release contract -------------------------
  fs.rmSync(path.join(__dirname, 'artifacts', 'alt'), { recursive: true, force: true })
  for (const id of Object.keys(ALTS)) {
    const t0 = Date.now()
    const c1 = cp.spawnSync(process.execPath, ['compile.js', '--alt', id], { cwd: __dirname, encoding: 'utf8', maxBuffer: 16 << 20 })
    const c2 = c1.status === 0 ? cp.spawnSync(process.execPath, ['vectors.js', '--alt', id], { cwd: __dirname, encoding: 'utf8', maxBuffer: 16 << 20 }) : { status: 1, stdout: '', stderr: c1.stderr }
    const line = c2.stdout.split('\n').find(l => l.startsWith('ALT ')) || null
    alternatives.push({ id, ok: c1.status === 0 && c2.status === 0, line, ms: Date.now() - t0 })
    console.log(line ? `${line} (${Date.now() - t0} ms)` : `ALT ${id} FAILED\n${c1.stderr}${c2.stderr}`)
  }
  const after = crypto.createHash('md5').update(fs.readFileSync(path.join(__dirname, 'artifacts', 'qps2box.json'))).digest('hex')
  if (after !== artMd5) throw new Error('release artifact changed during the variant runs')
}
const sabOk = fast || (sab.every(s => s.ok) && alternatives.every(a => a.ok))
out.sabotage = sab
out.alternatives = alternatives
const xlangOk = XLANG.ok && XLANG.results.every(x => x.ok)
const posOk = POS.every(p => p.ok) && template.codeParts === 1 && template.constantsInCodePart
const negOk = negs.every(n => n.ok)
const buildOk = BUILDERS.every(b => b.ok)
out.summary = {
  positives: `${POS.filter(p => p.ok).length}/${POS.length}`, negatives: `${negs.filter(n => n.ok).length}/${negs.length}`,
  ruleChecksLocated: `${Object.keys(pcOf).filter(id => RULE[id]).length}/${Object.keys(RULE).length}`,
  sabotage: fast ? 'skipped (--fast)' : `${sab.filter(s => s.ok).length}/${sab.length}`, alternatives: fast ? 'skipped (--fast)' : `${alternatives.filter(a => a.ok).length}/${alternatives.length}`,
  xlang: `${XLANG.results.filter(x => x.ok).length}/${XLANG.results.length}`, builders: `${BUILDERS.filter(b => b.ok).length}/${BUILDERS.length}`,
}
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'qps2-vectors.json'), JSON.stringify(toStr(out), null, 1) + '\n')
if (DUMP) {
  const target = path.resolve(process.env.QPS2_DUMP)
  fs.mkdirSync(path.dirname(target), { recursive: true })
  fs.writeFileSync(target, JSON.stringify({ format: 'boxsv-qps2-raw-vectors', version: 1, artifactMd5: artMd5, flags: { rule: L.RULE_FLAGS, policy: L.POLICY_FLAGS }, note: 'Raw bytes of what this run verified. expect: accept | reject (at the rule flags) | reject-policy (accepted at the rule flags, rejected at the policy flags). Each vector: tx (signed, hex), parents (hex, one per input), inputs (per-input outputIndex and lock size).', vectors: DUMP }) + '\n')
  console.log(`DUMP ${DUMP.length} vectors -> ${target}`)
}

for (const n of negs) console.log(`${n.id} ${n.ok ? 'OK  ' : 'FAIL'} ${n.name} | ${n.kind} | tx ${n.txBytes} B | ${n.gate ? `rule ${n.rule.success ? 'accepted' : n.rule.error}, policy ${n.policy.error}` : `${n.rule.error} at pc ${n.rule.pc} (${n.rule.opcode}) [${n.check}]${n.derived === true ? ' (located)' : n.derived === false ? ' (error class only)' : ''}`}${n.why ? ` | ${n.why}` : ''}`)
for (const b of BUILDERS) console.log(`${b.id} ${b.ok ? 'OK  ' : 'FAIL'} ${b.name} | builder refused: ${b.error}`)
for (const x of XLANG.results) console.log(`XLANG ${x.id} ${x.ok ? 'OK  ' : 'FAIL'} ${x.name} | tx ${x.txBytes} B | ${x.verdict}, policy ${x.policy}${x.alters.length ? ` | Python signed: ${x.alters.join(', ')} altered` : ''}${x.why ? ` | ${x.why}` : ''}`)
console.log(`XLANG python ${XLANG.python || 'not found'} | selftest ${XLANG.selftest || 'skipped'} | ${XLANG.verify || 'sign.py verify skipped'} | committed xlang/vectors.json ${XLANG.identical === true ? 'byte-identical to a fresh sign.py run' : XLANG.identical || 'not regenerated'}${XLANG.notes.length ? ' | ' + XLANG.notes.join('; ') : ''}`)
console.log(`QPS2 box lock: deploy ${template.deployLockBytes} B, continuation ${template.continuationLockBytes} B, ${template.chunks} chunks, codePart ${template.codePartBytes} B sha256 ${template.codePartSha256} (deploy form ${template.deployCodePartSha256}, owner-literal shape ${template.ownerLiteralCodeRegionSha256})`)
console.log(`SUMMARY positives ${out.summary.positives} negatives ${out.summary.negatives} ruleChecksLocated ${out.summary.ruleChecksLocated} sabotage ${out.summary.sabotage} alternatives ${out.summary.alternatives} xlang ${out.summary.xlang} builders ${out.summary.builders} ruleFlags ${L.RULE_FLAGS} policyFlags ${L.POLICY_FLAGS} artifactMd5 ${artMd5} lock(deploy) ${template.deployLockBytes}B lock(continuation) ${template.continuationLockBytes}B`)
const pass = posOk && negOk && sabOk && xlangOk && buildOk
console.log(pass ? 'QPS2 VECTORS PASS' : 'QPS2 VECTORS FAIL')
process.exit(pass ? 0 : 1)
