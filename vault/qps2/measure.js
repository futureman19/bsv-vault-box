'use strict'
// QPS2 PEAK-STACK MEASUREMENT — BoxSV #42, design/issue42/G2.md slice 2b (one-output launch template).
// LOCAL Script VM only: synthetic UTXOs, the suite's own disposable fixtures (NEVER FUND), no network.
//
//   node measure.js     (run vectors.js first: the measured transactions must be byte-identical to its evidence)
//
// METHOD — the research harness's own (qps2-research/measure-stack.js), no second VM:
//  * Same interpreter (bsv.Script.Interpreter as bundled by scryptlib) and the same UTXO boundary as lib.js
//    verify(): roundtrip-serialized tx, parent map supplies the spent outputs, one fresh Interpreter per input.
//  * Primary numbers: the Interpreter's per-step callback (_callbackStep, run by evaluate() after EVERY
//    opcode) sampling stack + altstack item count and the summed byte length of all items.
//  * Cross-check: for the same verify the Stack prototype's push / splice / write are wrapped, so a stack
//    growth inside an opcode cannot be missed. The ITEM peaks must be equal; the BYTE trace is >= the
//    step-callback figure because this bsv build's OP_CAT overwrites the lower operand before popping the
//    upper one (a transient buffer a post-opcode sample never sees): reported as intraOpTransientBytes.
//  * P1-P4 are byte-identical rebuilds of the vectors.js chain, asserted against evidence/qps2-vectors.json.
const fs = require('fs')
const path = require('path')
const L = require('./lib')
const { bsv } = L

const STACK_LIMIT = 1000 // stack + altstack item limit the research harness budgets against
const GO_THRESHOLD = 950 // design/issue42/G2.md section 8: "GO/NO-GO at 950"
const OP_SHA256 = bsv.Opcode.OP_SHA256
const OP_CHECKSIG = bsv.Opcode.OP_CHECKSIG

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
  const t = {
    ops: 0, execOps: 0, sha256Ops: 0, unlockPeak: 0,
    peakStack: 0, peakStackBytes: 0, truePeakStack: 0, truePeakStackBytes: 0,
    peakAt: null, peakBytesAt: null, checksigAt: null, postChecksigPeak: 0,
  }
  let witness = new Set()
  vm._callbackStep = s => {
    t.ops++
    let num = -1
    try { num = s.opcode.toNumber() } catch (e) { /* not an opcode push */ }
    const name = opName(s.opcode)
    if (s.fExec) t.execOps++
    if (num === OP_SHA256 && s.fExec) t.sha256Ops++
    const phase = vm.script === scriptPubKey ? 'lock' : 'unlock'
    const items = vm.stack.stack, depth = items.length + vm.altstack.length
    if (phase === 'unlock') {
      if (depth > t.unlockPeak) t.unlockPeak = depth
      witness = new Set(items)
    } else {
      if (s.fExec && num === OP_CHECKSIG && !t.checksigAt) t.checksigAt = { pc: s.pc, depth } // the OP_PUSH_TX gadget
      if (t.checksigAt && depth > t.postChecksigPeak) t.postChecksigPeak = depth
    }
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

// lib.js verifyObserved drives the UTXO boundary; the observer arms the instrumentation on each fresh Interpreter
function measureTx(r, flags) {
  return L.verifyObserved(r.tx, r.parents, flags, (vm, i, rec, o) => {
    const t = instrument(vm, o.script)
    const verify = vm.verify.bind(vm)
    vm.verify = (...a) => withStackTrace(vm, t, () => verify(...a))
    rec.trace = t
    rec.finalItems = null
    const setFinal = () => { rec.finalItems = vm.stack.length }
    const origVerify = vm.verify
    vm.verify = (...a) => { const ok = origVerify(...a); setFinal(); return ok }
  })
}

// ---- VM limit probe: where does THIS interpreter enforce the 1000-item limit? ------------------------
// evaluate() tests stack.length + altstack.length > 1000 only after the whole script has run, whereas a
// node's EvalScript tests it after every opcode. The probes make the difference explicit.
function limitProbe(label, nPush, nDrop) {
  // lock = nPush x OP_0, nDrop x OP_DROP, OP_1  (final stack = 1 + (nPush - nDrop) items)
  const spk = bsv.Script.fromBuffer(Buffer.concat([Buffer.alloc(nPush, 0x00), Buffer.alloc(nDrop, 0x75), Buffer.from([0x51])]))
  const empty = bsv.Script.empty()
  const vm = new bsv.Script.Interpreter()
  const t = instrument(vm, spk)
  const ok = withStackTrace(vm, t, () => vm.verify(empty, spk, new bsv.Transaction(), 0, L.RULE_FLAGS, new bsv.crypto.BN(0)))
  return { label, lockOps: spk.chunks.length, observedPeakItems: t.peakStack, finalItems: vm.stack.length, acceptedAtRuleFlags: ok, error: ok ? null : vm.errstr }
}

// ---- cases ---------------------------------------------------------------------------------------------------------------
const toStr = o => JSON.parse(JSON.stringify(o, (k, v) => (typeof v === 'bigint' ? v.toString() : v)))
const failures = []
const check = (cond, msg) => { if (!cond) failures.push(msg) }

const evPath = path.join(__dirname, 'evidence', 'qps2-vectors.json')
if (!fs.existsSync(evPath)) { console.error('run vectors.js first: evidence/qps2-vectors.json is missing'); process.exit(1) }
const ev = JSON.parse(fs.readFileSync(evPath, 'utf8'))
const C = L.loadContract()
const ch = L.buildChain(C)
const CASES = [
  ['P1', 'seal', ch.P1],
  ['P2', 'transfer sealed', ch.P2],
  ['P3', 'open', ch.P3],
  ['P4', 'transfer opened', ch.P4],
]
// the measured transactions are the vectors' transactions, byte for byte
for (const [id, , r] of CASES) {
  const p = ev.positives.find(x => x.id === id)
  check(p && p.txid === r.tx.id && p.txBytes === r.tx.uncheckedSerialize().length / 2, `${id}: rebuilt transaction differs from evidence/qps2-vectors.json`)
}
check(ev.template.artifactMd5 === cryptoMd5(path.join(__dirname, 'artifacts', 'qps2box.json')), 'artifact differs from the one vectors.js evaluated')
function cryptoMd5(p) { return require('crypto').createHash('md5').update(fs.readFileSync(p)).digest('hex') }

const runs = []
for (const [setName, flags] of [['rule', L.RULE_FLAGS], ['policy', L.POLICY_FLAGS]]) {
  for (const [id, name, r] of CASES) {
    const res = measureTx(r, flags)
    check(res.success, `${setName} ${id}: ${res.error}`)
    const inputs = (res.inputs || []).map(x => ({
      input: x.input, lockBytes: x.lockBytes, unlockBytes: x.unlockBytes, unlockChunks: x.unlockChunks, ok: x.ok, error: x.error || null,
      ops: x.trace.ops, execOps: x.trace.execOps, sha256Ops: x.trace.sha256Ops, unlockPeak: x.trace.unlockPeak,
      peakStackItems: x.trace.peakStack, peakStackBytes: x.trace.peakStackBytes,
      truePeakStackItems: x.trace.truePeakStack, truePeakStackBytes: x.trace.truePeakStackBytes,
      intraOpTransientBytes: x.trace.truePeakStackBytes - x.trace.peakStackBytes,
      peakAt: x.trace.peakAt, peakBytesAt: x.trace.peakBytesAt, postChecksigPeakItems: x.trace.postChecksigPeak,
      checksig: x.trace.checksigAt, finalItems: x.finalItems,
    }))
    for (const x of inputs) {
      check(x.truePeakStackItems === x.peakStackItems, `${setName} ${id} input ${x.input}: step-callback peak ${x.peakStackItems} != stack-trace peak ${x.truePeakStackItems}`)
      check(x.truePeakStackBytes >= x.peakStackBytes, `${setName} ${id} input ${x.input}: byte trace below the step-callback figure`)
    }
    runs.push({ flags: setName, flagValue: flags, case: id, name, txBytes: r.tx.uncheckedSerialize().length / 2, inputs })
  }
}
const protectedInputs = runs.map(c => ({ ...c, box: c.inputs.find(i => i.lockBytes > 1000) }))
const maxItems = set => Math.max(...protectedInputs.filter(c => c.flags === set).map(c => c.box.peakStackItems))
const maxBytes = set => Math.max(...protectedInputs.filter(c => c.flags === set).map(c => c.box.peakStackBytes))
const maxTrueBytes = set => Math.max(...protectedInputs.filter(c => c.flags === set).map(c => c.box.truePeakStackBytes))
const verdict = n => (n <= GO_THRESHOLD ? 'GO' : 'NO-GO')
const probes = [
  limitProbe('995 pushes then 1 (final stack 996 items, never above 1000)', 995, 0),
  limitProbe('1100 pushes then 105 drops (peak 1100 > 1000, final stack 996)', 1100, 105),
  limitProbe('1100 pushes, no drop (final stack 1101 > 1000)', 1100, 0),
]
const lockBytes = { deploy: ch.dep.tx.outputs[0].script.toBuffer().length, continuation: ch.P1.tx.outputs[0].script.toBuffer().length }
const out = {
  suite: 'QPS2 (BoxSV #42 / G2 slice 2b) peak-stack measurement — LOCAL Script VM only; no relay/miner-policy or node result',
  artifactMd5: ev.template.artifactMd5,
  limits: { stackItems: STACK_LIMIT, goThreshold: GO_THRESHOLD, maxScriptElementSize: bsv.Script.Interpreter.MAX_SCRIPT_ELEMENT_SIZE, maxScriptSize: bsv.Script.Interpreter.MAX_SCRIPT_SIZE },
  lock: { ...lockBytes, chunks: ch.dep.tx.outputs[0].script.chunks.length },
  runs: protectedInputs.map(c => ({ flags: c.flags, flagValue: c.flagValue, case: c.case, name: c.name, txBytes: c.txBytes, inputs: c.inputs })),
  peaks: {
    rule: { flagValue: L.RULE_FLAGS, peakStackItems: maxItems('rule'), peakStackBytes: maxBytes('rule'), truePeakStackBytes: maxTrueBytes('rule'), headroomToThreshold: GO_THRESHOLD - maxItems('rule'), headroomToLimit: STACK_LIMIT - maxItems('rule') },
    policy: { flagValue: L.POLICY_FLAGS, peakStackItems: maxItems('policy'), peakStackBytes: maxBytes('policy'), truePeakStackBytes: maxTrueBytes('policy'), headroomToThreshold: GO_THRESHOLD - maxItems('policy'), headroomToLimit: STACK_LIMIT - maxItems('policy') },
  },
  verdict: { rule: verdict(maxItems('rule')), policy: verdict(maxItems('policy')) },
  vmLimitProbe: probes,
  note: 'The item peaks are identical at rule and policy flags: policy flags only add CLEANSTACK/MINIMALDATA/LOW-S/NULLFAIL style checks that reject or accept, they do not change the execution path of an accepted vector.',
}
check(out.peaks.rule.peakStackItems === out.peaks.policy.peakStackItems, 'item peak differs between rule and policy flags')
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'qps2-stack-measurement.json'), JSON.stringify(toStr(out), null, 1) + '\n')

for (const c of protectedInputs) {
  for (const x of c.inputs) {
    console.log(`${c.case} ${c.name} | flags ${c.flags} ${c.flagValue} | input ${x.input} lock ${x.lockBytes} B unlock ${x.unlockBytes} B (${x.unlockChunks} pushes) | peak ${x.peakStackItems} items / ${x.peakStackBytes} B${x.intraOpTransientBytes ? ` (+${x.intraOpTransientBytes} B intra-op) ` : ' '}at ${x.peakAt ? `${x.peakAt.phase} pc ${x.peakAt.pc} ${x.peakAt.opcode}` : '-'}${x.peakAt && x.peakAt.phase === 'lock' ? ` (witness ${x.peakAt.witnessItems} + working ${x.peakAt.workingItems}, altstack ${x.peakAt.altstackItems})` : ''} | steps ${x.execOps}, sha256 ${x.sha256Ops}`)
  }
}
for (const p of probes) console.log(`VM limit probe: ${p.label} -> observed peak ${p.observedPeakItems}, final ${p.finalItems}, ${p.acceptedAtRuleFlags ? 'ACCEPTED' : p.error}`)
console.log(`QPS2 lock: deploy ${lockBytes.deploy} B, continuation ${lockBytes.continuation} B, ${out.lock.chunks} chunks`)
console.log(`GO/NO-GO one-output Qps2Box.move peak stack ${out.peaks.rule.peakStackItems}/${STACK_LIMIT} items per protected input (max over P1-P4, rule flags ${L.RULE_FLAGS}) vs G2.md section 8 threshold ${GO_THRESHOLD} -> ${out.verdict.rule} (headroom ${out.peaks.rule.headroomToThreshold} items to the threshold, ${out.peaks.rule.headroomToLimit} to the limit); peak bytes ${out.peaks.rule.peakStackBytes} B (+${out.peaks.rule.truePeakStackBytes - out.peaks.rule.peakStackBytes} B intra-op)`)
console.log(`GO/NO-GO one-output Qps2Box.move peak stack ${out.peaks.policy.peakStackItems}/${STACK_LIMIT} items per protected input (max over P1-P4, policy flags ${L.POLICY_FLAGS}) vs G2.md section 8 threshold ${GO_THRESHOLD} -> ${out.verdict.policy} (headroom ${out.peaks.policy.headroomToThreshold} items to the threshold, ${out.peaks.policy.headroomToLimit} to the limit); peak bytes ${out.peaks.policy.peakStackBytes} B`)
if (failures.length) { for (const f of failures) console.error('FAIL ' + f); console.log('QPS2 MEASUREMENT FAIL'); process.exit(1) }
console.log(`QPS2 MEASUREMENT ${out.verdict.rule === 'GO' && out.verdict.policy === 'GO' ? 'PASS' : 'COMPLETE (NO-GO recorded)'}`)
process.exit(out.verdict.rule === 'GO' && out.verdict.policy === 'GO' ? 0 : 2)
