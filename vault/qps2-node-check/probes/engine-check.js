'use strict'
// Independent-engine check for a BoxSV raw vector dump (vault/qps2-node-check/README.md step 2).
// Engine: @bsv/sdk (BSV Association TypeScript SDK) Spend evaluator - an implementation independent
// of scryptlib and of the bsv.js interpreter scryptlib bundles.
//
// usage: node run-sdk.js <dump.json> <harness-evidence.json> <out.json> [firstId] [lastId]
//
// Verdicts are taken at two flag sets mapped from the harness flags (rule 853638 / policy 870366):
//   RULE   = UTXO_AFTER_GENESIS SIGHASH_FORKID STRICTENC DERSIG DISCOURAGE_UPGRADABLE_NOPS
//            CHECKLOCKTIMEVERIFY CHECKSEQUENCEVERIFY
//   POLICY = RULE + LOW_S NULLDUMMY MINIMALDATA CLEANSTACK NULLFAIL
// memoryLimit: 100,000,000 bytes (the BSV node's post-Genesis consensus stack-memory default,
// -maxstackmemoryusageconsensus). For accepted protected inputs the peak main-stack item count and
// peak stack memory are measured by driving Spend.step() directly.
const fs = require('fs')
const path = require('path')
const sdkPkg = JSON.parse(fs.readFileSync(path.join(__dirname, 'node_modules', '@bsv', 'sdk', 'package.json'), 'utf8'))
const { Transaction, Spend } = require('@bsv/sdk')

const RULE_FLAGS = ['UTXO_AFTER_GENESIS', 'SIGHASH_FORKID', 'STRICTENC', 'DERSIG', 'DISCOURAGE_UPGRADABLE_NOPS', 'CHECKLOCKTIMEVERIFY', 'CHECKSEQUENCEVERIFY']
const POLICY_FLAGS = RULE_FLAGS.concat(['LOW_S', 'NULLDUMMY', 'MINIMALDATA', 'CLEANSTACK', 'NULLFAIL'])
const MEMORY_LIMIT = 100000000

const [, , dumpFile, harnessFile, outFile, firstId, lastId] = process.argv
if (!dumpFile || !harnessFile || !outFile) {
  console.error('usage: node run-sdk.js <dump.json> <harness-evidence.json> <out.json> [firstId] [lastId]')
  process.exit(2)
}
const dump = JSON.parse(fs.readFileSync(path.resolve(dumpFile), 'utf8'))
const harness = JSON.parse(fs.readFileSync(path.resolve(harnessFile), 'utf8'))
const crypto = require('crypto')
const dumpSha = crypto.createHash('sha256').update(fs.readFileSync(path.resolve(dumpFile))).digest('hex')

// harness per-vector records, keyed by id
const harnessById = {}
for (const k of ['positives', 'negatives']) for (const r of (harness[k] || [])) harnessById[r.id] = r

function makeSpend (tx, parents, i, flags) {
  const input = tx.inputs[i]
  const po = parents[i].outputs[input.sourceOutputIndex]
  if (po == null) throw new Error('unknown outpoint')
  return new Spend({
    sourceTXID: input.sourceTXID,
    sourceOutputIndex: input.sourceOutputIndex,
    lockingScript: po.lockingScript,
    sourceSatoshis: po.satoshis,
    transactionVersion: tx.version,
    otherInputs: [],
    allInputs: tx.inputs,
    unlockingScript: input.unlockingScript,
    inputSequence: input.sequence ?? 0xffffffff,
    inputIndex: i,
    outputs: tx.outputs,
    lockTime: tx.lockTime,
    memoryLimit: MEMORY_LIMIT,
    verifyFlags: flags
  })
}

function evalInput (tx, parents, i, flags) {
  const t0 = Date.now()
  try {
    makeSpend(tx, parents, i, flags).validateJavaScript()
    return { ok: true, ms: Date.now() - t0 }
  } catch (e) {
    const first = String(e.message || e).split('\n')[0]
    return {
      ok: false, ms: Date.now() - t0,
      errorType: e.constructor ? e.constructor.name : '',
      message: first,
      context: e.context ?? null,
      pc: e.programCounter ?? null
    }
  }
}

function peakStack (tx, parents, i, flags) {
  try {
    const s = makeSpend(tx, parents, i, flags)
    let maxItems = 0; let maxMem = 0; let steps = 0
    while (s.step()) {
      steps++
      if (s.stack.length > maxItems) maxItems = s.stack.length
      if (s.stackMem > maxMem) maxMem = s.stackMem
    }
    return { maxItems, maxMem, steps, finalStack: s.stack.length }
  } catch (e) { return { error: String(e.message || e) } }
}

const results = []
let done = 0
const t00 = Date.now()
for (const v of dump.vectors) {
  if (firstId && done++ < dump.vectors.findIndex(x => x.id === firstId)) continue
  if (lastId && v.id === lastId) break
  const tx = Transaction.fromHex(v.tx)
  const parents = v.parents.map(h => Transaction.fromHex(h))
  // context checks the harness does before Script (lib.js verifyObserved)
  const outpointSet = new Set()
  let context = null
  let incoming = 0; let outgoing = 0
  for (let i = 0; i < tx.inputs.length; i++) {
    const ref = tx.inputs[i].sourceTXID + ':' + tx.inputs[i].sourceOutputIndex
    if (outpointSet.has(ref)) { context = 'duplicate input'; break }
    outpointSet.add(ref)
    const po = parents[i].outputs[tx.inputs[i].sourceOutputIndex]
    if (po == null) { context = 'unknown outpoint'; break }
    incoming += Number(po.satoshis)
  }
  for (const o of tx.outputs) outgoing += Number(o.satoshis)
  if (!context && outgoing > incoming) context = 'overspend'

  const rec = { id: v.id, name: v.name, expect: v.expect, context, inputs: [] }
  if (!context) {
    let ruleOk = true; let policyOk = true
    for (let i = 0; i < tx.inputs.length; i++) {
      const r = evalInput(tx, parents, i, RULE_FLAGS)
      const inp = { input: i, rule: r }
      if (!r.ok) ruleOk = false
      else {
        const p = evalInput(tx, parents, i, POLICY_FLAGS)
        inp.policy = p
        if (!p.ok) policyOk = false
        // peak-stack measurement on protected (covenant) inputs only
        if (v.inputs[i] && v.inputs[i].lockBytes > 1000) inp.peak = peakStack(tx, parents, i, RULE_FLAGS)
      }
      rec.inputs.push(inp)
    }
    rec.got = ruleOk ? (policyOk ? 'accept' : 'reject-policy') : 'reject'
  } else {
    rec.got = 'reject'
    rec.gotReason = 'context: ' + context + ' (pre-Script check, same boundary as harness lib.js)'
  }
  const h = harnessById[v.id]
  if (h) {
    const side = r => r == null ? null : (typeof r === 'string' ? r : { error: r.error ?? null, pc: r.pc ?? null, opcode: r.opcode ?? null, steps: r.steps ?? null })
    rec.harness = { rule: side(h.rule), check: h.check ?? null, policy: side(h.policy) }
    // failure-location agreement: harness pc/opcode vs engine pc/context on the same input
    const hr = h.rule, hp = h.policy
    const engineFail = rec.inputs.map(i => i.rule && !i.rule.ok ? { set: 'rule', ...i.rule } : (i.policy && !i.policy.ok ? { set: 'policy', ...i.policy } : null)).find(Boolean)
    if (engineFail) {
      const hSide = engineFail.set === 'rule' ? hr : hp
      rec.locationMatch = {
        enginePc: engineFail.pc, engineContext: engineFail.context,
        harnessPc: hSide && typeof hSide === 'object' ? hSide.pc ?? null : null,
        harnessOpcode: hSide && typeof hSide === 'object' ? hSide.opcode ?? null : null,
        harnessError: hSide && typeof hSide === 'object' ? hSide.error ?? null : hSide
      }
    }
  }
  rec.agree = rec.got === v.expect
  results.push(rec)
  const mark = rec.agree ? 'AGREE' : 'DIVERGE'
  console.log(`${mark} ${v.id} expect=${v.expect} got=${rec.got} ${rec.context || ''} (${Date.now() - t00}ms elapsed)`)
}

const agree = results.filter(r => r.agree).length
const doc = {
  engine: { name: '@bsv/sdk (BSV Association TypeScript SDK) Spend evaluator', package: '@bsv/sdk', version: sdkPkg.version, node: process.version },
  flags: { rule: RULE_FLAGS, policy: POLICY_FLAGS, harnessRule: dump.flags.rule, harnessPolicy: dump.flags.policy, memoryLimitBytes: MEMORY_LIMIT },
  dump: { file: path.basename(dumpFile), sha256: dumpSha, format: dump.format, version: dump.version, artifactMd5: dump.artifactMd5 },
  totals: { vectors: results.length, agree, diverge: results.length - agree },
  vectors: results
}
fs.writeFileSync(path.resolve(outFile), JSON.stringify(doc, null, 1) + '\n')
console.log(`SDK-CHECK ${agree}/${results.length} agree with the dump's expected verdicts -> ${outFile}`)
process.exit(agree === results.length ? 0 : 1)
