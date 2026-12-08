'use strict'
// QPS-01 RESEARCH HARNESS — LOCAL ONLY. Synthetic UTXOs, disposable test scalars
// (key(1)/key(2) ... NEVER FUND), serialized Script VM. No network/broadcast.
// Mirrors vault/src/ordinal-pair.js mechanics (roundtrip + parent-map UTXO boundary).
// v3 (Kimi R2 finding 1): post-Chronicle RULE ERA. All spending txs pinned to
// version 2; verify() uses RULE_FLAGS (853638 = 870366 & ~16728) with the policy
// flags Chronicle removed CLEARED (MINIMALDATA/CLEANSTACK/NULLFAIL/LOW_S/NULLDUMMY/
// MINIMALIF). policyVerify() is a LABELED WALLET-POLICY gate (stricter, NOT
// consensus) retaining those flags — it mitigates the disclosed push-level
// malleability residual that in-Script value-level canonicality cannot pin
// (shipped scryptc 1.20.0 exposes no inline-asm/OP_DEPTH).
const path = require('path')
// [qps2-research copy, BoxSV #42 / G2 contract task 2a] The ONLY edits vs the research
// original (qps-research/harness.js @ 9ed1dcd) are the two require paths marked here.
// This copy lives INSIDE vault/, so the package root (node_modules/scryptlib) is one
// level up instead of ../vault.
const VAULT = path.resolve(__dirname, '..')
const S = require(path.join(VAULT, 'node_modules', 'scryptlib'))
const { bsv } = S
bsv.Script.Interpreter.MAX_SCRIPT_ELEMENT_SIZE = Number.MAX_SAFE_INTEGER
bsv.Script.Interpreter.MAXIMUM_ELEMENT_SIZE = Number.MAX_SAFE_INTEGER
const I = bsv.Script.Interpreter
const RULE_FLAGS = S.DEFAULT_FLAGS & ~(I.SCRIPT_VERIFY_MINIMALDATA | I.SCRIPT_VERIFY_CLEANSTACK | I.SCRIPT_VERIFY_NULLFAIL | I.SCRIPT_VERIFY_LOW_S | I.SCRIPT_VERIFY_NULLDUMMY | (I.SCRIPT_VERIFY_MINIMALIF || 0))
const POLICY_FLAGS = S.DEFAULT_FLAGS

const key = n => new bsv.PrivateKey(new bsv.crypto.BN(n), bsv.Networks.testnet)
const output = (script, satoshis = 1) => new bsv.Transaction.Output({ script, satoshis })
const pay = pub => bsv.Script.buildPublicKeyHashOut(bsv.PublicKey.fromString(pub).toAddress())
const sha256 = hex => bsv.crypto.Hash.sha256(Buffer.from(hex, 'hex')).toString('hex')
const hash256 = hex => bsv.crypto.Hash.sha256sha256(Buffer.from(hex, 'hex')).toString('hex')
const outpoint = (tx, i) => Buffer.from(tx.id, 'hex').reverse().toString('hex') + Buffer.from([i, 0, 0, 0]).toString('hex')
const prevouts = tx => tx.inputs.map(i => Buffer.from(i.prevTxId).reverse().toString('hex') + (() => { const n = Buffer.alloc(4); n.writeUInt32LE(i.outputIndex); return n.toString('hex') })()).join('')
function add(tx, parent, index) { tx.addInput(new bsv.Transaction.Input({ prevTxId: parent.id, outputIndex: index, script: '', output: parent.outputs[index] })); return tx }
function seed(script, tag, satoshis = 1) { const t = new bsv.Transaction(); t.version = 2; t.addInput(new bsv.Transaction.Input({ prevTxId: tag.repeat(32), outputIndex: 0, script: '', output: output(bsv.Script.empty()) })).addOutput(output(script, satoshis)); return t }

function makeHarness(artifactRel) {
  // [qps2-research copy] second require-path edit: the QPS artifacts are vendored as
  // read-only copies under ./artifacts/qps (vault/artifacts/* is gitignored except
  // vault.json, so they cannot live there).
  const C = S.buildContractClass(require(path.join(__dirname, artifactRel)))
  // Local UTXO boundary: roundtrip serialize; parent map supplies actual spent
  // outputs (never attacker-selected locking script); per-input serialized VM.
  // flags defaults to the post-Chronicle RULE era; policyVerify passes POLICY_FLAGS.
  function verify(tx, parents, flags = RULE_FLAGS) {
    tx = new bsv.Transaction(tx.uncheckedSerialize())
    const seen = new Set(); let incoming = 0
    for (let i = 0; i < tx.inputs.length; i++) {
      const input = tx.inputs[i], id = input.prevTxId.toString('hex'), ref = id + ':' + input.outputIndex
      if (seen.has(ref)) return { success: false, error: 'duplicate input' }
      seen.add(ref)
      const p = parents.find(p => p.id === id), o = p && p.outputs[input.outputIndex]
      if (!o) return { success: false, error: 'unknown outpoint' }
      incoming += o.satoshis
      const vm = new bsv.Script.Interpreter()
      if (!vm.verify(input.script, o.script, tx, i, flags, new bsv.crypto.BN(o.satoshis))) return { success: false, error: vm.errstr, input: i }
    }
    if (tx.outputs.reduce((n, o) => n + o.satoshis, 0) > incoming) return { success: false, error: 'overspend' }
    return { success: true }
  }
  // LABELED WALLET-POLICY gate (NOT consensus): stricter pre-Chronicle policy flags.
  function policyVerify(tx, parents) { return verify(tx, parents, POLICY_FLAGS) }
  // Single-input spend. methodCall(instance, pre, prevoutsHex) -> contract call.
  function spend(box, outScript, outSats, methodCall, opts = {}) {
    const tx = new bsv.Transaction(); tx.version = opts.version || 2
    add(tx, box, 0)
    tx.addOutput(output(outScript, outSats))
    if (opts.mutate) opts.mutate(tx)
    const o = box.outputs[0]
    const instance = C.fromHex(o.script.toHex())
    const pre = S.getLowSPreimage(tx, o.script, o.satoshis, 0)
    const call = methodCall(instance, pre, prevouts(tx))
    tx.inputs[0].setScript(call.toScript())
    return { tx, result: verify(tx, [box]), pre }
  }
  function lockTx(instance, satoshis = 1, tag = '22') { return seed(instance.lockingScript, tag, satoshis) }
  return { C, S, bsv, verify, policyVerify, spend, lockTx, key, pay, output, seed, prevouts, outpoint, sha256, hash256, add, RULE_FLAGS, POLICY_FLAGS }
}
module.exports = { makeHarness, S, bsv, key, pay, output, seed, prevouts, outpoint, sha256, hash256, add, VAULT, RULE_FLAGS, POLICY_FLAGS }
