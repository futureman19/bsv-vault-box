'use strict'
// QPS-01 Gate 2a benchmark — LOCAL ONLY. Disposable deterministic scalars.
// Measures op-count / script bytes / peak stack / wall time for:
//   (a) QpsWots: one representative WOTS+-style hash chain (w=16, depth<=15)
//   (b) QpsLock: full minimal candidate lock (Lamport-256 + binding + consume-once registry)
// Then extrapolates analytically to full WOTS+ / FORS / SLH-DSA 128s/192s/256s.
// No network, no broadcast. Evidence: evidence/bench.json
const fs = require('fs')
const path = require('path')
const { makeHarness, key, sha256, hash256, output, add } = require('./harness')
const HW = makeHarness('artifacts/qps/QpsWots.json')
const HL = makeHarness('artifacts/qps/QpsLock.json')
const { bsv, S } = HL
const sha256s = s => sha256(Buffer.from(s, 'utf8').toString('hex'))

// ---- instrumented verify (same boundary as harness.verify + step callback) ----
function instrumentedVerify(tx, parents) {
  tx = new bsv.Transaction(tx.uncheckedSerialize())
  const stats = { ops: 0, execOps: 0, sha256Ops: 0, peakStack: 0, peakStackBytes: 0, opHist: {} }
  const seen = new Set(); let incoming = 0
  for (let i = 0; i < tx.inputs.length; i++) {
    const input = tx.inputs[i], id = input.prevTxId.toString('hex'), ref = id + ':' + input.outputIndex
    if (seen.has(ref)) return { success: false, error: 'duplicate input', stats }
    seen.add(ref)
    const p = parents.find(p => p.id === id), o = p && p.outputs[input.outputIndex]
    if (!o) return { success: false, error: 'unknown outpoint', stats }
    incoming += o.satoshis
    const vm = new bsv.Script.Interpreter()
    vm._callbackStep = (s) => {
      stats.ops++
      let num = -1
      try { num = s.opcode.toNumber() } catch (e) {}
      let name
      try { name = s.opcode.toString() } catch (e) { name = 'OP_' + num }
      if (s.fExec) { stats.execOps++; stats.opHist[name] = (stats.opHist[name] || 0) + 1 }
      if (num === 0xa8 && s.fExec) stats.sha256Ops++ // OP_SHA256
      const depth = vm.stack.length + vm.altstack.length
      if (depth > stats.peakStack) stats.peakStack = depth
      // Kimi R3 finding 4: numeric stack MEMORY metric (bytes, not just item count).
      // This bsv build wraps items in a Stack class; the Buffer/Uint8Array items
      // live in the inner .stack array (varStack is parallel metadata, not items).
      let sb = 0
      const stArr = (Array.isArray(vm.stack) ? vm.stack : vm.stack.stack) || []
      const altArr = (Array.isArray(vm.altstack) ? vm.altstack : vm.altstack.stack) || []
      for (const it of stArr) sb += it.length
      for (const it of altArr) sb += it.length
      if (sb > stats.peakStackBytes) stats.peakStackBytes = sb
    }
    const heap0 = process.memoryUsage().heapUsed
    const t0 = process.hrtime.bigint()
    const ok = vm.verify(input.script, o.script, tx, i, HL.RULE_FLAGS, new bsv.crypto.BN(o.satoshis))
    stats.ms = Number(process.hrtime.bigint() - t0) / 1e6
    // JS-VM heapUsed delta around verify: GC-noisy PROXY metric, NOT native-node memory
    stats.heapUsedDeltaBytes = process.memoryUsage().heapUsed - heap0
    if (!ok) return { success: false, error: vm.errstr, input: i, stats }
  }
  if (tx.outputs.reduce((n, o) => n + o.satoshis, 0) > incoming) return { success: false, error: 'overspend', stats }
  return { success: true, stats }
}
function chain(startHex, n) { let c = startHex; for (let i = 0; i < n; i++) c = sha256(c); return c }

const evidence = { suite: 'QPS-01 Gate2a benchmark', vmLimits: {
  MAX_SCRIPT_SIZE: bsv.Script.Interpreter.MAX_SCRIPT_SIZE,
  MAX_SCRIPT_ELEMENT_SIZE: bsv.Script.Interpreter.MAX_SCRIPT_ELEMENT_SIZE,
  stackItemLimit: 1000,
}, wots: {}, lock: {}, extrapolation: {} }

// ================= (a) QpsWots representative chain =================
const s0 = sha256('cc'.repeat(32))
function wotsCase(steps, label, tamper) {
  const end = chain(s0, steps)
  const inst = new HW.C(sha256(end))
  const box = HW.lockTx(inst, 1000, '33')
  const digest = steps.toString(16).padStart(2, '0') + '00'.repeat(31)
  const r = HW.spend(box, HW.pay(key(2).publicKey.toString()), 1000, (i, pre) => {
    let start = s0, pk = end, dg = digest
    if (tamper === 'start') start = sha256('dd'.repeat(32))
    if (tamper === 'end') pk = chain(s0, steps + 1 > 15 ? 0 : steps + 1)
    if (tamper === 'digest') dg = ((steps + 1) % 16).toString(16).padStart(2, '0') + '00'.repeat(31)
    return i.verifyChain(start, pk, dg, pre)
  })
  // instrumented re-verify of the same tx
  const iv = instrumentedVerify(r.tx, [box])
  const out = {
    label, steps, expect: tamper ? 'reject' : 'accept',
    spendSuccess: r.result.success, ivSuccess: iv.success, error: iv.error || r.result.error || null,
    lockBytes: inst.lockingScript.toBuffer().length,
    lockChunks: inst.lockingScript.chunks.length,
    unlockBytes: r.tx.inputs[0].script.toBuffer().length,
    txBytes: r.tx.toBuffer().length,
    stats: iv.stats,
  }
  console.log('WOTS', label, JSON.stringify({ ok: iv.success, err: iv.error, ops: iv.stats.ops, sha256: iv.stats.sha256Ops, peak: iv.stats.peakStack, ms: iv.stats.ms && iv.stats.ms.toFixed(1), lockB: out.lockBytes, unlockB: out.unlockBytes }))
  return out
}
evidence.wots.depth7 = wotsCase(7, 'positive depth7')
evidence.wots.depth15 = wotsCase(15, 'positive depth15 (worst case)')
evidence.wots.depth0 = wotsCase(0, 'positive depth0')
evidence.wots.negStart = wotsCase(7, 'negative wrong start', 'start')
evidence.wots.negEnd = wotsCase(7, 'negative wrong endpoint', 'end')
evidence.wots.negDigest = wotsCase(7, 'negative steps tamper', 'digest')
// wrong commitment: lock commits to a different endpoint
{
  const inst = new HW.C(sha256(chain(s0, 8)))
  const box = HW.lockTx(inst, 1000, '34')
  const r = HW.spend(box, HW.pay(key(2).publicKey.toString()), 1000, (i, pre) => i.verifyChain(s0, chain(s0, 7), '07' + '00'.repeat(31), pre))
  evidence.wots.negCommit = { label: 'negative wrong pkCommit', expect: 'reject', success: r.result.success, error: r.result.error }
  console.log('WOTS negCommit', JSON.stringify(r.result))
}
const wotsOK = evidence.wots.depth7.ivSuccess && evidence.wots.depth15.ivSuccess && evidence.wots.depth0.ivSuccess &&
  !evidence.wots.negStart.ivSuccess && !evidence.wots.negEnd.ivSuccess && !evidence.wots.negDigest.ivSuccess && !evidence.wots.negCommit.success
evidence.wots.allPass = wotsOK

// marginal per-step cost: unrolled conditional loops execute a CONSTANT op count
// regardless of depth (branch ops run either way); only SHA256 count scales.
const d7 = evidence.wots.depth7.stats, d15 = evidence.wots.depth15.stats
evidence.wots.perStep = {
  sha256Ops: (d15.sha256Ops - d7.sha256Ops) / 8, // = 1: one extra SHA256 per chain step
  opsDelta: (d15.ops - d7.ops) / 8,              // = 0: constant unrolled op count
  note: 'wall-time delta is noise-dominated at this scale; per-op cost derived from QpsLock instead',
}

// ================= (b) QpsLock full minimal lock =================
const DOMAIN = '5150532d30312d424f5853562d56312d544553544e4554' // QPS-01-BOXSV-V1-TESTNET (Kimi R4 finding 1)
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
  let o = 104
  const b0 = parseInt(hex.substr(o * 2, 2), 16); o += 1
  let scLen = b0
  if (b0 === 0xfd) { scLen = parseInt(Buffer.from(hex.substr(o * 2, 4), 'hex').reverse().toString('hex'), 16); o += 2 }
  const scriptCode = hex.substr(o * 2, scLen * 2); o += scLen
  return { version: hex.substr(0, 8), hashPrevouts: hex.substr(8, 64), hashSequence: hex.substr(72, 64), txid: hex.substr(136, 64), outputIndex: hex.substr(200, 8), scriptCode, value: hex.substr(o * 2, 16), sequence: hex.substr(o * 2 + 16, 8), hashOutputs: hex.substr(o * 2 + 24, 64), locktime: hex.substr(o * 2 + 88, 8), sigHashType: hex.substr(o * 2 + 96, 2) }
}
function lamportSig(preHex, secrets) {
  const p = parsePre(preHex)
  const M = sha256(DOMAIN + p.version + p.hashPrevouts + p.hashSequence + p.txid + p.outputIndex + sha256(p.scriptCode) + p.value + p.sequence + p.hashOutputs + p.locktime + p.sigHashType)
  const sig = []
  for (let i = 0; i < 256; i++) { const byte = parseInt(M.substr((i >> 3) << 1, 2), 16); sig.push(secrets[i][(byte >> (i & 7)) & 1]) }
  return sig
}
// v4 (consume-once registry): fixed 4-slot registry over committed successor
// Lamport pkHashes. K[0] current owner; K[1..4] pre-committed fresh successors.
// Successor reconstructed in-contract via getStateScript(); NO nextScript witness.
// v4 empties BOTH the target slot AND any slot holding the CURRENT owner (Kimi R3
// finding 1: genesis-owner reactivation/reuse). Bench fixture: K[0] not in slots0.
const K = [0, 1, 2, 3, 4].map(j => lamportKey((['aa', 'bb', 'cc', 'dd', 'ee'][j]).repeat(32)))
const regRoot = ss => sha256(ss.join(''))
const consumeReg = (ss, target, current) => { const ns = ss.map(s => (s === target || (current !== undefined && s === current)) ? '00'.repeat(32) : s); return { newSlots: ns, newRoot: regRoot(ns) } }
const slots0 = [K[1].pkHash, K[2].pkHash, K[3].pkHash, K[4].pkHash]
if (new Set(slots0).size !== 4) throw new Error('fixture bug: slots not distinct')
const root = regRoot(slots0)
const inst = new HL.C(sha256s('box-01'), K[0].pkHash, root, 0n)
const box = HL.lockTx(inst, 1000, '22')
const c0 = consumeReg(slots0, K[1].pkHash, K[0].pkHash)
const succScript = inst.getNewStateScript({ ownerPkHash: K[1].pkHash, templateSetRoot: c0.newRoot })
const r = HL.spend(box, succScript, 1000, (i, pre) => i.migrate(lamportSig(String(pre), K[0].secrets), K[0].pk, K[1].pkHash, slots0, pre))
const iv = instrumentedVerify(r.tx, [box])
// Kimi R3 finding 4: numeric signing-latency measurement (Lamport stand-in, this host)
const tKg0 = process.hrtime.bigint()
const Ksign = lamportKey('ff'.repeat(32))
const keygenMs = Number(process.hrtime.bigint() - tKg0) / 1e6
const tSig0 = process.hrtime.bigint()
lamportSig(String(r.pre), K[0].secrets)
const signMs = Number(process.hrtime.bigint() - tSig0) / 1e6
// Kimi R4 finding 2: off-chain signing cost basis = locally-measured Node-crypto
// SHA256 ms/hash. Signing happens in a wallet (native/Node), NOT in the Script VM,
// so this microbench — not verification work — is the defensible per-hash basis.
const crypto = require('crypto')
const HN = 200000
const hbuf = Buffer.alloc(32, 7)
const tH0 = process.hrtime.bigint()
for (let i = 0; i < HN; i++) crypto.createHash('sha256').update(hbuf).digest()
const msPerSha256 = Number(process.hrtime.bigint() - tH0) / 1e6 / HN
// Kimi R3 finding 3: ACTUAL local fee = consumed input value minus outputs (not a fee rate)
const localFeeSats = box.outputs[0].satoshis - r.tx.outputs.reduce((n, o) => n + o.satoshis, 0)
evidence.lock = {
  success: iv.success, error: iv.error || null,
  lockBytes: inst.lockingScript.toBuffer().length,
  lockChunks: inst.lockingScript.chunks.length,
  unlockBytes: r.tx.inputs[0].script.toBuffer().length,
  txBytes: r.tx.toBuffer().length,
  preimageBytes: String(r.pre).length / 2,
  localFeeSats,
  signing: { keygenMs, signMs, note: 'Lamport-256 stand-in measured on this host (JS); SLH-DSA signing NOT measured, analytic estimate only' },
  stats: iv.stats,
  unlockComposition: {
    pqSig: 256 * 33, pqPk: 512 * 33, newOwnerPkHash: 33,
    slots: 4 * 33, preimagePush: String(r.pre).length / 2 + 3, selector: 2,
    note: 'v4: consume-once 4-slot registry, current+target consumption (no Merkle proof/pathBits); successor reconstructed in-contract',
  },
}
console.log('LOCK', JSON.stringify({ ok: iv.success, ops: iv.stats.ops, exec: iv.stats.execOps, sha256: iv.stats.sha256Ops, peak: iv.stats.peakStack, ms: iv.stats.ms.toFixed(1), lockB: evidence.lock.lockBytes, unlockB: evidence.lock.unlockBytes, txB: evidence.lock.txBytes }))

// ================= (c) analytic extrapolation =================
// FIPS 205 SLH-DSA parameter sets (s = small signature variant)
const SUITES = {
  '128s': { n: 16, h: 63, d: 7, a: 12, k: 14, w: 16, sigBytes: 7856, pkBytes: 32, skBytes: 64, category: 1, nistSignHashes: 2186222,
    threatHorizon: 'NIST security category 1 (at least as hard as key search on AES-128). CLAIMED threat horizon: design-target resistance to quantum adversaries at the category-1 level only; a design claim, NOT a reviewed proof, and conditional on one-time-key discipline (Lamport/FORS keys never reused). No horizon beyond category 1 is claimed.' },
  '192s': { n: 24, h: 63, d: 7, a: 14, k: 17, w: 16, sigBytes: 16224, pkBytes: 48, skBytes: 96, category: 3, nistSignHashes: 3767275,
    threatHorizon: 'NIST security category 3 (at least as hard as key search on AES-192). CLAIMED threat horizon: design-target resistance to quantum adversaries at the category-3 level only; a design claim, NOT a reviewed proof, and conditional on one-time-key discipline. No horizon beyond category 3 is claimed.' },
  '256s': { n: 32, h: 64, d: 8, a: 14, k: 22, w: 16, sigBytes: 29792, pkBytes: 64, skBytes: 128, category: 5, nistSignHashes: 3280869,
    threatHorizon: 'NIST security category 5 (at least as hard as key search on AES-256). CLAIMED threat horizon: design-target resistance to quantum adversaries at the category-5 level only; a design claim, NOT a reviewed proof, and conditional on one-time-key discipline. No horizon beyond category 5 is claimed.' },
}
const perExecOpMs = evidence.lock.stats.ms / evidence.lock.stats.execOps // measured on QpsLock (ms per EXECUTED op)
// R8 CORRECTION (Codex R7 finding 2 — benchmark units): the measured TOTAL callback
// count is 621 for ONE FULL gadget execution, CONSTANT at depths 0/7/15 (unrolled
// loops execute the same callback count regardless of depth; perStep opsDelta == 0).
// Dividing by 15 gives 621/15 = 41.4 — an AMORTIZED total-callback COMPLEXITY metric
// at depth 15, NOT a measured marginal per-step cost. Kept solely as the complexity
// basis for estOps; NEVER multiply it by ms/executed-op (Kimi R2 finding 4). The
// measured MARGINAL per-step metric is execOpsPerChainStep = (618-551)/15 below.
const amortizedTotalOpsPerStepDepth15 = evidence.wots.depth15.stats.ops / 15
const totalCallbacksPerGadgetExecution = evidence.wots.depth15.stats.ops // = 621 at EVERY measured depth
// EXECUTED ops per chain step, measured marginally (depth15-depth0)/15 so the fixed
// binding/commit baseline is not double-counted per step; added once via bindingExecOps.
const execOpsPerChainStep = (evidence.wots.depth15.stats.execOps - evidence.wots.depth0.stats.execOps) / 15
const bindingExecOps = evidence.wots.depth0.stats.execOps // base gadget executed ops (Push-TX binding + commit)
const lockPerChainCodeBytes = evidence.wots.depth7.lockBytes // conservative: whole gadget per chain (incl. binding/commit overhead)
const ex = {}
for (const [name, p] of Object.entries(SUITES)) {
  const len1 = 8 * p.n / 4, len2 = 3, len = len1 + len2
  const wotsChains = p.d * len
  const avgSteps = (p.w - 1) / 2
  const wotsHashes = wotsChains * avgSteps
  const forsHashes = p.k * (p.a + 1) + (p.k - 1)
  const merkleHashes = p.h
  const miscHashes = 4
  const unkeyed = Math.round(wotsHashes + forsHashes + merkleHashes + miscHashes)
  const keyed = unkeyed * 2 // tweakable PRF ~2 SHA256 compressions per logical hash
  // script-size estimate: unrolled per-chain conditional code + FORS/Merkle selection logic (NOT measured)
  const wotsCodeBytes = wotsChains * lockPerChainCodeBytes
  const forsMerkleCodeBytes = (p.k * p.a + p.h) * 120 // ~120B per conditional hash/selection step, assumption
  const bindingCommitBytes = 2000 + p.k * 64 + wotsChains * 40 // binding + pk commitment concat loop, assumption
  const lockEst = wotsCodeBytes + forsMerkleCodeBytes + bindingCommitBytes
  const unlockEst = p.sigBytes + p.pkBytes + lockEst + 500 // preimage scriptCode = full lock
  const txEst = lockEst + unlockEst + 200
  // stack items if all witness elements pushed: FORS k*(a+1) + WOTS d*len + auth h + pk
  const stackItems = p.k * (p.a + 1) + wotsChains + p.h + 10
  ex[name] = {
    params: p, wotsLen: len, wotsChains,
    verifyHashes: { wots: Math.round(wotsHashes), fors: forsHashes, merkle: merkleHashes, unkeyedTotal: unkeyed, keyedTotal: keyed },
    estOps: Math.round(keyed * amortizedTotalOpsPerStepDepth15), // AMORTIZED total-callback complexity (keyed x 621/15); NOT measured marginal cost
    estOpsUpper: Math.round(keyed * amortizedTotalOpsPerStepDepth15 * 2), // FORS/Merkle selection logic overhead, unmeasured
    estExecOps: Math.round(keyed * execOpsPerChainStep + bindingExecOps), // EXECUTED ops (time basis)
    estVmMs: Math.round((keyed * execOpsPerChainStep + bindingExecOps) * perExecOpMs), // executed-ops x ms/executed-op (consistent)
    estVmMsUpper: Math.round((keyed * execOpsPerChainStep + bindingExecOps) * 2 * perExecOpMs),
    estLockBytes: lockEst, estUnlockBytes: unlockEst, estTxBytes: txEst,
    estStackItems: stackItems, stackLimitRisk: stackItems > 900,
    illustrativeFeeAt1satPerByte: txEst, illustrativeFeeAt1satPerKB: Math.ceil(txEst / 1000),
    feeRateNote: '1 sat/byte is ILLUSTRATIVE arithmetic only, NOT an asserted relay minimum; actual relay policy UNKNOWN (distinct from relay acceptance and mined status)',
    estSignHashes: p.nistSignHashes,
    signHashesSource: 'NIST "Smaller SLH-DSA" presentation (Quynh Dang, NIST Cryptographic Technology Group, September 25, 2025), BACKUP TABLE "Small Options in FIPS 205" (printed slide 32): signing hash counts 2,186,222 (128s) / 3,767,275 (192s) / 3,280,869 (256s); verification hashes 2,214 / 3,183 / 4,692. Kimi R5 finding 2: the previously cited "slide 11" values 3,772,128 (192s) / 3,284,154 (256s) were MIS-CITED and are corrected here. https://csrc.nist.gov/csrc/media/presentations/2025/sphincs-smaller-parameter-sets/sphincs-dang_2.2.pdf',
    estSignMs: Math.round(p.nistSignHashes * msPerSha256),
    estSignNote: 'ANALYTIC off-chain signing estimate = cited NIST FIPS-205 signing hash count (backup table "Small Options in FIPS 205", printed slide 32; Kimi R5-corrected values) x locally-measured Node-crypto SHA256 ms/hash (' + msPerSha256.toFixed(6) + ' ms). Kimi R4 finding 2: REPLACES the prior signing~verification-work model (which wrongly reused verify hashes); the withdrawn ~161/~230/~336 ms figures are NOT published anywhere in this freeze. NOT a native SLH-DSA implementation measurement; native optimized signing expected faster. Signing hash counts are average-case per the cited reference.',
    threatHorizon: p.threatHorizon,
    assumptions: [
      'per-executed-op cost measured from QpsLock (ms/execOps, JS VM, this host)',
      'estVmMs uses EXECUTED ops only: execOpsPerChainStep=(618-551)/15=4.467 measured MARGINAL executed ops per chain step + bindingExecOps once; estOps is a separate AMORTIZED total-callback complexity metric (total callbacks 621 per FULL gadget execution, constant at depths 0/7/15; 621/15=41.4 amortized at depth 15, NOT measured marginal cost), never multiplied by ms/executed-op (Kimi R2 finding 4; units corrected per Codex R7 finding 2)',
      'per-chain code bytes = whole 855B gadget (conservative, includes binding overhead once per chain)',
      'FORS/Merkle selection logic ~120B per step: UNMEASURED assumption; 2x ops upper bound covers it',
      'keyed PRF = 2x unkeyed SHA256 compressions',
      'average WOTS chain steps (w-1)/2; worst case w-1 doubles chain hash count',
      'preimage scriptCode carries the full locking script (BIP143), so unlock >= lock',
      'native node C++ verification expected faster than JS VM; NOT measured here',
      'estStackItems = total witness elements if all pushed up-front (scrypt FixedArray ABI); actual peak depends on script streaming structure',
    ],
  }
}
evidence.extrapolation = { perExecOpMs, totalCallbacksPerGadgetExecution, amortizedTotalOpsPerStepDepth15, amortizedUnitsNote: '621 total callbacks per FULL gadget execution (constant at depths 0/7/15); 621/15=41.4 is AMORTIZED total-callback complexity at depth 15, NOT measured marginal cost (Codex R7 finding 2)', execOpsPerChainStep, bindingExecOps, suites: ex }

// full WOTS+ (67 chains, n=32) standalone estimate
const wotsFull = {
  chains: 67, avgSteps: 7.5,
  hashes: Math.round(67 * 7.5) + 67 + 4,
  estLockBytes: 67 * lockPerChainCodeBytes + 2000 + 67 * 40,
  sigBytes: 67 * 32, pkBytes: 67 * 32,
}
wotsFull.estTxBytes = wotsFull.estLockBytes * 2 + wotsFull.sigBytes + wotsFull.pkBytes + 700
evidence.extrapolation.fullWotsPlus = wotsFull

// ================= verdict inputs =================
// Kimi R3 finding 3: ACTUAL input-minus-output local fees; 1 sat/B is ILLUSTRATIVE
// arithmetic only; relay policy UNKNOWN; NO cap increase (decision__1796353961).
let pairFeeSats = null, pairTxBytes = null
try {
  const pe = JSON.parse(fs.readFileSync(path.join(__dirname, 'evidence', 'pair-vectors.json'), 'utf8'))
  pairTxBytes = pe.sponsoredTxBytes
  const p1 = pe.vectors.find(v => v.id === 'P1') // sponsored deposit = intended Box shape
  pairFeeSats = p1 ? p1.actualFeeSats : null
} catch (e) { /* pair suite not yet run; lock-only figures still reported */ }
evidence.findings = {
  probeFeeCapConflict: {
    capSats: 1000,
    capIncreaseRequested: false,
    probeStatus: 'DEFERRED / NOT RUN (decision__1796353961 option 1); no broadcast attempted',
    measuredTxBytesLock: evidence.lock.txBytes,
    measuredTxBytesSponsoredPair: pairTxBytes,
    actualLocalFeeSatsLock: evidence.lock.localFeeSats,
    actualLocalFeeSatsSponsoredPair: pairFeeSats,
    illustrativeFeeAt1satPerByteLock: evidence.lock.txBytes,
    illustrativeFeeAt1satPerBytePair: pairTxBytes,
    maxFeeRateWithinCap: 1000 / evidence.lock.txBytes,
    maxFeeRateWithinCapPair: pairTxBytes ? 1000 / pairTxBytes : null,
    relayPolicy: 'UNKNOWN. 1 sat/byte is ILLUSTRATIVE arithmetic only, NOT an asserted conventional relay minimum. Relay policy, relay acceptance, and mined status are three DISTINCT things; none is verified locally.',
    note: `Actual local fees are input-minus-output: the lock migrate tx pays ${evidence.lock.localFeeSats} sats (1000 in / 1000 out) and the sponsored QpsPair tx pays ${pairFeeSats} sats. The 1,000-sat probe cap is UNCHANGED and NO cap increase is requested or offered (decision__1796353961). At an ILLUSTRATIVE 1 sat/byte the real-shape lock tx (${evidence.lock.txBytes} B) would cost ~${evidence.lock.txBytes} sats and the sponsored Box (${pairTxBytes} B) ~${pairTxBytes} sats — arithmetic only; whether any relay/miner would accept such transactions at any fee rate is UNKNOWN and untested. Probe remains deferred; the cap conflict is recorded as a finding, not a request.`,
  },
  stackLimit: 'Interpreter enforces stack+altstack <= 1000 items. QpsLock peak measured below; full SLH-DSA witness element counts approach the limit (see estStackItems).',
  elementSize: 'Harness raises MAX_SCRIPT_ELEMENT_SIZE (post-Genesis BSV removes the 520-byte element cap at consensus); pkConcat is 16KB. Relay/miner policy on large elements/scripts is UNVERIFIED locally — this is the riskiest relay assumption the probe would test.',
  scriptSize: 'Harness MAX_SCRIPT_SIZE=' + bsv.Script.Interpreter.MAX_SCRIPT_SIZE + '; ' + (evidence.lock.lockBytes / 1000).toFixed(1) + 'KB lock executes locally. Standard relay policy on >10KB scripts UNVERIFIED locally.',
}
// Kimi R3 finding 4: numeric memory / signing-latency / threat-horizon deliverables.
// ALL budgets below are PROPOSED engineering limits for manager review — NOT owner-approved.
evidence.budgets = {
  status: 'PROPOSED engineering limits for manager review; NOT owner-approved release thresholds',
  memory: {
    measured: {
      peakStackItems: evidence.lock.stats.peakStack,
      peakStackBytes: evidence.lock.stats.peakStackBytes,
      heapUsedDeltaBytes: evidence.lock.stats.heapUsedDeltaBytes,
      metricNote: 'peakStackBytes = max summed byte length of stack+altstack items during verify; heapUsedDeltaBytes = JS-VM heapUsed delta around verify (GC-noisy PROXY, NOT native-node memory)',
    },
    proposed: { maxPeakStackItems: 900, maxPeakStackBytes: 1048576, maxHeapUsedDeltaBytesPerVerify: 268435456 },
  },
  signingLatency: {
    measured: { lamportKeygenMs: keygenMs, lamportSignMs: signMs, msPerSha256NodeCrypto: msPerSha256, basis: 'Lamport-256 stand-in + Node-crypto SHA256 microbench (200k hashes), this host, JS' },
    proposed: { maxLamportKeygenMs: 250, maxLamportSignMs: 50, maxSlhDsaSignMs: 2000 },
    slhDsaEstSignMs: { '128s': ex['128s'].estSignMs, '192s': ex['192s'].estSignMs, '256s': ex['256s'].estSignMs },
    slhDsaSignHashes: { '128s': SUITES['128s'].nistSignHashes, '192s': SUITES['192s'].nistSignHashes, '256s': SUITES['256s'].nistSignHashes },
    budgetComparison: {
      '128s': ex['128s'].estSignMs <= 2000 ? 'WITHIN proposed 2000ms' : 'EXCEEDS proposed 2000ms',
      '192s': ex['192s'].estSignMs <= 2000 ? 'WITHIN proposed 2000ms' : 'EXCEEDS proposed 2000ms',
      '256s': ex['256s'].estSignMs <= 2000 ? 'WITHIN proposed 2000ms' : 'EXCEEDS proposed 2000ms',
    },
    note: 'Kimi R4 finding 2 + Kimi R5 finding 2: signing work uses the CORRECTED cited NIST FIPS-205 signing hash counts from the backup table "Small Options in FIPS 205" (printed slide 32): 2,186,222 / 3,767,275 / 3,280,869 (NOT verification work; the previously printed 3,772,128 / 3,284,154 were mis-cited and the ~161/~230/~336 ms model is WITHDRAWN). estSignMs = signHashes x measured Node-crypto ms/SHA256; ANALYTIC, not a native SLH-DSA measurement. The PROPOSED maxSlhDsaSignMs=2000ms budget is re-evaluated against these figures (budgetComparison): on this JS host the analytic estimate EXCEEDS 2000ms for all three suites, so 2000ms is an engineering proposal for manager review (NOT owner-approved) and native optimized implementations may differ materially. Do not treat the JS analytic figure as a native signing-latency verdict.',
  },
  threatHorizons: { '128s': SUITES['128s'].threatHorizon, '192s': SUITES['192s'].threatHorizon, '256s': SUITES['256s'].threatHorizon },
}
evidence.allPass = wotsOK && iv.success

fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'bench.json'), JSON.stringify(evidence, null, 2))
console.log('COST BASIS', JSON.stringify({ perExecOpMs: perExecOpMs.toFixed(5), totalCallbacksPerGadgetExecution, amortizedTotalOpsPerStepDepth15: amortizedTotalOpsPerStepDepth15.toFixed(1), execOpsPerChainStep: execOpsPerChainStep.toFixed(3), bindingExecOps, lockPeakStack: evidence.lock.stats.peakStack }))
console.log('EXTRAPOLATION', Object.entries(ex).map(([k, v]) => `${k}: hashes=${v.verifyHashes.keyedTotal} ops~${v.estOps}-${v.estOpsUpper} execOps~${v.estExecOps} vmMs~${v.estVmMs}-${v.estVmMsUpper} signMs~${v.estSignMs}(analytic) lock~${v.estLockBytes}B tx~${v.estTxBytes}B illustrativeFee1sat/B=${v.illustrativeFeeAt1satPerByte} stack~${v.estStackItems}`).join('\n'))
console.log('BUDGETS', JSON.stringify({ memMeasured: evidence.budgets.memory.measured, memProposed: evidence.budgets.memory.proposed, signMeasured: evidence.budgets.signingLatency.measured, signProposed: evidence.budgets.signingLatency.proposed }))
console.log(evidence.allPass ? 'BENCH PASS' : 'BENCH FAIL')
process.exit(evidence.allPass ? 0 : 1)
