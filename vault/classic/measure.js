'use strict'
// VAULT-0004 STACK MEASUREMENT — BoxSV #42, design/issue42/G2.md slice 5 (the Classic `upgrade` transition).
// LOCAL Script VM only: synthetic UTXOs, the suite's own disposable fixtures (NEVER FUND), no network.
//
//   node measure.js     (run vectors.js first: the measured transactions must be byte-identical to its evidence)
//
// METHOD — vault/qps2/measure.js's, no second VM:
//  * Same interpreter (bsv.Script.Interpreter as bundled by scryptlib) and the same UTXO boundary as lib.js
//    verify(): roundtrip-serialized tx, parent map supplies the spent outputs, one fresh Interpreter per input.
//  * Primary numbers: the Interpreter's per-step callback (_callbackStep, run after EVERY opcode) sampling
//    stack + altstack item count and the summed byte length of all items.
//  * Cross-check: for the same verify the Stack prototype's push / splice / write are wrapped, so a stack
//    growth inside an opcode cannot be missed. The ITEM peaks must be equal.
//  * Measured: every Classic method (transfer of a sealed and of an opened box, of a box minted in the deploy
//    form; open; upgrade of a sealed and of an opened box; upgrade at every boundary of the seal-number
//    encoding) and, reported only, the QPS2 moves that spend an upgraded Box (owned by vault/qps2/measure.js).
//    The transactions are byte-identical rebuilds of the vectors.js suite, asserted against its evidence.
//  * The verdict is per Classic public method: the max item peak over its vectors, at rule and at policy flags.
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const L = require('./lib')
const { bsv } = L

const STACK_LIMIT = 1000 // stack + altstack item limit the research harness budgets against
const GO_THRESHOLD = 950 // design/issue42/G2.md section 8: "GO/NO-GO at 950"

function opName(op) { try { return op.toString() } catch (e) { return 'OP_' + op.toNumber() } }
function stackBytes(vm) { // summed byte length of stack + altstack items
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
// one sample after every opcode. witnessItems = items originally pushed by the unlock script that are still
// on the stack untouched; workingItems = everything the lock itself put on top.
function instrument(vm, scriptPubKey) {
  const t = { ops: 0, execOps: 0, sha256Ops: 0, unlockPeak: 0, peakStack: 0, peakStackBytes: 0, truePeakStack: 0, truePeakStackBytes: 0, peakAt: null, peakBytesAt: null, checksigAt: null }
  let witness = new Set()
  vm._callbackStep = s => {
    t.ops++
    let num = -1
    try { num = s.opcode.toNumber() } catch (e) { /* not an opcode push */ }
    const name = opName(s.opcode)
    if (s.fExec) t.execOps++
    if (num === bsv.Opcode.OP_SHA256 && s.fExec) t.sha256Ops++
    const phase = vm.script === scriptPubKey ? 'lock' : 'unlock'
    const items = vm.stack.stack, depth = items.length + vm.altstack.length
    if (phase === 'unlock') {
      if (depth > t.unlockPeak) t.unlockPeak = depth
      witness = new Set(items)
    } else if (s.fExec && num === bsv.Opcode.OP_CHECKSIG && !t.checksigAt) t.checksigAt = { pc: s.pc, depth } // the OP_PUSH_TX gadget
    if (depth > t.peakStack) {
      t.peakStack = depth
      let remaining = 0
      if (phase === 'lock') { for (const it of items) if (witness.has(it)) remaining++ }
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
// Cross-check: hook the Stack class's own mutators for one verify (restored afterwards), sampling after every
// push / splice / write so a stack growth inside an opcode cannot be missed.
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
// vault/qps2/lib.js verifyObserved drives the UTXO boundary; the observer arms the instrumentation on each fresh Interpreter
function measureTx(r, flags) {
  return L.Q.verifyObserved(r.tx, r.parents, flags, (vm, i, rec, o) => {
    const t = instrument(vm, o.script)
    const verify = vm.verify.bind(vm)
    vm.verify = (...a) => withStackTrace(vm, t, () => verify(...a))
    rec.trace = t
  })
}

// ---- VM limit probe: where does THIS interpreter enforce the 1000-item limit? ------------------------
// evaluate() tests stack.length + altstack.length > 1000 only after the whole script has run, whereas a
// node's EvalScript tests it after every opcode. The probes make the difference explicit.
function limitProbe(label, nPush, nDrop) {
  const spk = bsv.Script.fromBuffer(Buffer.concat([Buffer.alloc(nPush, 0x00), Buffer.alloc(nDrop, 0x75), Buffer.from([0x51])]))
  const vm = new bsv.Script.Interpreter()
  const t = instrument(vm, spk)
  const ok = withStackTrace(vm, t, () => vm.verify(bsv.Script.empty(), spk, new bsv.Transaction(), 0, L.Q.RULE_FLAGS, new bsv.crypto.BN(0)))
  return { label, lockOps: spk.chunks.length, observedPeakItems: t.peakStack, finalItems: vm.stack.length, acceptedAtRuleFlags: ok, error: ok ? null : vm.errstr }
}

// ---- cases ---------------------------------------------------------------------------------------------------------------
const toStr = o => JSON.parse(JSON.stringify(o, (k, v) => (typeof v === 'bigint' ? v.toString() : v)))
const md5 = p => crypto.createHash('md5').update(fs.readFileSync(p)).digest('hex')
const failures = []
const check = (cond, msg) => { if (!cond) failures.push(msg) }

const evPath = path.join(__dirname, 'evidence', 'vault-classic-vectors.json')
if (!fs.existsSync(evPath)) { console.error('run vectors.js first: evidence/vault-classic-vectors.json is missing'); process.exit(1) }
const ev = JSON.parse(fs.readFileSync(evPath, 'utf8'))
const C = L.loadClassic()
const QC = L.Q.loadContract()
const suite = L.buildSuite(C, QC)
const again = L.buildSuite(C, QC) // a second build must be byte-identical
// [vectors id, contract, method, transaction]
const CASES = [
  ['P2', 'classic', 'transfer', suite.T1],
  ['P4', 'classic', 'transfer', suite.T2],
  ['P12', 'classic', 'transfer', suite.TD],
  ['P3', 'classic', 'open', suite.O1],
  ['P5', 'classic', 'upgrade', suite.U1],
  ['P7', 'classic', 'upgrade', suite.U2],
  ...suite.B.map((b, i) => ['B' + (i + 1), 'classic', 'upgrade', b.up]),
  ['P6', 'qps2', 'move', suite.X1],
  ['P8', 'qps2', 'move', suite.X2],
  ['P9', 'qps2', 'move', suite.X3],
  ['P10', 'qps2', 'move', suite.X4],
]
const same = (a, b) => a.tx.uncheckedSerialize() === b.tx.uncheckedSerialize()
const deterministic = ['M', 'T1', 'O1', 'T2', 'U1', 'U2', 'X1', 'X2', 'X3', 'X4', 'MD', 'TD'].every(k => same(suite[k], again[k])) && suite.B.every((b, i) => same(b.up, again.B[i].up) && same(b.mint, again.B[i].mint))
check(deterministic, 'a second build of the suite is not byte-identical (the fixtures are not deterministic)')
// the measured transactions are the vectors' transactions, byte for byte
for (const [id, , , r] of CASES) {
  const p = ev.positives.find(x => x.id === id)
  check(!!p && p.txid === r.tx.id && p.txBytes === r.tx.uncheckedSerialize().length / 2, `${id}: rebuilt transaction differs from evidence/vault-classic-vectors.json`)
}
const artMd5 = md5(path.join(__dirname, 'artifacts', 'vault-classic.json'))
const matchesEvidence = !!ev.template && ev.template.artifactMd5 === artMd5 && CASES.every(([id, , , r]) => (ev.positives.find(x => x.id === id) || {}).txid === r.tx.id)
check(matchesEvidence, 'artifact differs from the one vectors.js evaluated')

const runs = []
for (const [setName, flags] of [['rule', L.Q.RULE_FLAGS], ['policy', L.Q.POLICY_FLAGS]]) {
  for (const [id, contract, method, r] of CASES) {
    const res = measureTx(r, flags)
    check(res.success, `${setName} ${id}: ${res.error}`)
    const inputs = (res.inputs || []).map(x => ({
      input: x.input, lockBytes: x.lockBytes, unlockBytes: x.unlockBytes, unlockChunks: x.unlockChunks, ok: x.ok, error: x.error || null,
      ops: x.trace.ops, execOps: x.trace.execOps, sha256Ops: x.trace.sha256Ops, unlockPeak: x.trace.unlockPeak,
      peakStackItems: x.trace.peakStack, peakStackBytes: x.trace.peakStackBytes,
      truePeakStackItems: x.trace.truePeakStack, truePeakStackBytes: x.trace.truePeakStackBytes,
      intraOpTransientBytes: x.trace.truePeakStackBytes - x.trace.peakStackBytes,
      peakAt: x.trace.peakAt, peakBytesAt: x.trace.peakBytesAt, checksig: x.trace.checksigAt,
    }))
    for (const x of inputs) {
      check(x.truePeakStackItems === x.peakStackItems, `${setName} ${id} input ${x.input}: step-callback peak ${x.peakStackItems} != stack-trace peak ${x.truePeakStackItems}`)
      check(x.truePeakStackBytes >= x.peakStackBytes, `${setName} ${id} input ${x.input}: byte trace below the step-callback figure`)
    }
    runs.push({ flags: setName, flagValue: flags, case: id, contract, method, txBytes: r.tx.uncheckedSerialize().length / 2, inputs })
  }
}
const protectedInputs = runs.map(c => ({ ...c, box: c.inputs.find(i => i.lockBytes > 1000) }))
const verdict = n => (n < GO_THRESHOLD ? 'GO' : 'NO-GO')
const METHODS = ['transfer', 'open', 'upgrade']
// the peak of one Classic public method at one flag set: the max item peak over its vectors, and the max byte figures
const peakOf = (set, method, contract) => {
  const rows = protectedInputs.filter(c => c.flags === set && c.method === method && c.contract === contract)
  const top = rows.reduce((a, c) => (c.box.peakStackItems > a.box.peakStackItems ? c : a), rows[0])
  return {
    flagValue: set === 'rule' ? L.Q.RULE_FLAGS : L.Q.POLICY_FLAGS, vectors: rows.length, peakCase: top.case,
    peakStackItems: top.box.peakStackItems, peakStackBytes: Math.max(...rows.map(c => c.box.peakStackBytes)),
    truePeakStackBytes: Math.max(...rows.map(c => c.box.truePeakStackBytes)),
    headroomToThreshold: GO_THRESHOLD - top.box.peakStackItems, headroomToLimit: STACK_LIMIT - top.box.peakStackItems,
  }
}
const peaks = {}, verdicts = {}
for (const m of METHODS) { peaks[m] = { rule: peakOf('rule', m, 'classic'), policy: peakOf('policy', m, 'classic') }; verdicts[m] = { rule: verdict(peaks[m].rule.peakStackItems), policy: verdict(peaks[m].policy.peakStackItems) } }
peaks.qps2MoveOnAnUpgradedBox = { rule: peakOf('rule', 'move', 'qps2'), policy: peakOf('policy', 'move', 'qps2') }
const probes = [
  limitProbe('995 pushes then 1 (final stack 996 items, never above 1000)', 995, 0),
  limitProbe('1100 pushes then 105 drops (peak 1100 > 1000, final stack 996)', 1100, 105),
  limitProbe('1100 pushes, no drop (final stack 1101 > 1000)', 1100, 0),
]
const unlockOf = id => protectedInputs.find(c => c.flags === 'rule' && c.case === id).box
const u = { transfer: unlockOf('P2'), transferOpened: unlockOf('P4'), open: unlockOf('P3'), upgrade: unlockOf('P5'), upgradeOpened: unlockOf('P7') }
const cont = suite.M.tx.outputs[0].script.toBuffer()
const codeBytes = C.fromHex(suite.M.tx.outputs[0].script.toHex()).codePart.toBuffer().length
const sizes = {
  lock: {
    deploy: suite.MD.script.toBuffer().length, continuation: cont.length, codePart: codeBytes, stateTail: cont.length - codeBytes,
    chunks: suite.M.tx.outputs[0].script.chunks.length, deployChunks: suite.MD.script.chunks.length,
  },
  unlock: { transfer: u.transfer.unlockBytes, transferOpened: u.transferOpened.unlockBytes, open: u.open.unlockBytes, upgrade: u.upgrade.unlockBytes, upgradeOpened: u.upgradeOpened.unlockBytes, upgradePushes: u.upgrade.unlockChunks, transferPushes: u.transfer.unlockChunks, openPushes: u.open.unlockChunks },
  classicInput: { transfer: u.transfer.lockBytes + u.transfer.unlockBytes, open: u.open.lockBytes + u.open.unlockBytes, upgrade: u.upgrade.lockBytes + u.upgrade.unlockBytes },
  tx: Object.fromEntries(CASES.map(([id, , , r]) => [id, r.tx.uncheckedSerialize().length / 2])),
  mintTx: suite.M.tx.uncheckedSerialize().length / 2, mintTxDeployForm: suite.MD.tx.uncheckedSerialize().length / 2,
  qpsOutputLock: suite.U1.tx.outputs[0].script.toBuffer().length,
}
const out = {
  suite: 'VAULT-0004 (BoxSV #42 / G2 slice 5, the Classic upgrade) peak-stack measurement — LOCAL Script VM only; no relay/miner-policy or node result',
  artifactMd5: artMd5, deterministic, matchesEvidence,
  limits: { stackItems: STACK_LIMIT, goThreshold: GO_THRESHOLD, maxScriptElementSize: bsv.Script.Interpreter.MAX_SCRIPT_ELEMENT_SIZE, maxScriptSize: bsv.Script.Interpreter.MAX_SCRIPT_SIZE },
  sizes,
  runs: protectedInputs.map(c => ({ flags: c.flags, flagValue: c.flagValue, case: c.case, contract: c.contract, method: c.method, txBytes: c.txBytes, inputs: c.inputs })),
  peaks, verdict: verdicts, vmLimitProbe: probes,
  note: 'The item peaks are identical at rule and policy flags: policy flags only add CLEANSTACK/MINIMALDATA/LOW_S/NULLFAIL style checks that reject or accept, they do not change the execution path of an accepted vector.',
}
for (const m of METHODS) check(peaks[m].rule.peakStackItems === peaks[m].policy.peakStackItems, `${m} item peak differs between rule and policy flags`)
const allGo = METHODS.every(m => ['rule', 'policy'].every(s => verdicts[m][s] === 'GO'))
out.pass = allGo && matchesEvidence && failures.length === 0
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'vault-classic-stack.json'), JSON.stringify(toStr(out), null, 1) + '\n')

for (const c of protectedInputs) {
  const x = c.box
  console.log(`MEASURE ${c.case} ${c.contract} ${c.method} | flags ${c.flags} ${c.flagValue} | input ${x.input} lock ${x.lockBytes} B unlock ${x.unlockBytes} B (${x.unlockChunks} pushes) | peak ${x.peakStackItems} items / ${x.peakStackBytes} B${x.intraOpTransientBytes ? ` (+${x.intraOpTransientBytes} B transient inside one opcode)` : ''} at pc ${x.peakAt.pc} ${x.peakAt.opcode} (${x.peakAt.witnessItems} witness + ${x.peakAt.workingItems} working items, ${x.peakAt.altstackItems} altstack) | ops ${x.ops}, executed ${x.execOps}, OP_SHA256 ${x.sha256Ops} | tx ${c.txBytes} B`)
}
for (const p of probes) console.log(`VM limit probe: ${p.label} -> observed peak ${p.observedPeakItems}, final ${p.finalItems}, ${p.acceptedAtRuleFlags ? 'ACCEPTED' : p.error}`)
console.log(`VAULT-0004 lock: deploy ${sizes.lock.deploy} B, continuation ${sizes.lock.continuation} B (codePart ${sizes.lock.codePart} B + state tail ${sizes.lock.stateTail} B), ${sizes.lock.chunks} chunks`)
for (const m of METHODS) for (const s of ['rule', 'policy']) console.log(`GO/NO-GO VaultClassic.${m} peak stack ${peaks[m][s].peakStackItems}/${STACK_LIMIT} items per protected input (max over ${peaks[m][s].vectors} vectors, peak case ${peaks[m][s].peakCase}, ${peaks[m][s].peakStackBytes} B on the stack, ${s} flags ${peaks[m][s].flagValue}) vs G2.md section 8 threshold ${GO_THRESHOLD} -> ${verdicts[m][s]}`)
console.log(`reported, not judged here: Qps2Box.move on an upgraded Box peak stack ${peaks.qps2MoveOnAnUpgradedBox.rule.peakStackItems}/${STACK_LIMIT} items (owned by vault/qps2/measure.js)`)
console.log(`VAULT-0004 sizes: unlock transfer ${sizes.unlock.transfer} B (${sizes.unlock.transferPushes} pushes, opened ${sizes.unlock.transferOpened} B), open ${sizes.unlock.open} B (${sizes.unlock.openPushes} pushes), upgrade ${sizes.unlock.upgrade} B in ${sizes.unlock.upgradePushes} pushes (opened ${sizes.unlock.upgradeOpened} B); Classic input transfer ${sizes.classicInput.transfer} B, open ${sizes.classicInput.open} B, upgrade ${sizes.classicInput.upgrade} B; mint tx ${sizes.mintTx} B; transfer tx ${sizes.tx.P2} B, open tx ${sizes.tx.P3} B, upgrade tx ${sizes.tx.P5} B (opened ${sizes.tx.P7} B; sealNo 2^63-1 ${sizes.tx.B10} B); QPS2 output ${sizes.qpsOutputLock} B; QPS2 move after upgrade ${sizes.tx.P6} B`)
console.log(`SUMMARY cases ${protectedInputs.filter(c => c.box.ok).length}/${protectedInputs.length} flagRuns 2 deterministic ${deterministic} matchesVectorsEvidence ${matchesEvidence} verdicts ${METHODS.filter(m => verdicts[m].rule === 'GO' && verdicts[m].policy === 'GO').length}/${METHODS.length} GO stackLimit ${STACK_LIMIT} goThreshold ${GO_THRESHOLD}`)
if (failures.length) { for (const f of failures) console.error('FAIL ' + f); console.log('VAULT-0004 MEASUREMENT FAIL'); process.exit(1) }
console.log(`VAULT-0004 MEASUREMENT ${allGo && matchesEvidence ? 'PASS' : 'COMPLETE (NO-GO recorded)'}`)
process.exit(allGo && matchesEvidence ? 0 : 2)
