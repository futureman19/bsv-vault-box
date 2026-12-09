'use strict'
// real-move.js — build a REAL funded QPS2 deposit + owner move (seal, P1-shape) against regtest coinbases,
// a harness-value (FIX.V=1000 sat) deposit for the real-script dust probe, and a locktime-tampered move
// (pure OP_PUSH_TX sighash violation). Verifies each locally with the harness interpreter first.
// Construction uses the read-only harness builders (lib.js) unmodified; the node is the verdict engine here.
const fs = require('fs')
const path = require('path')
const WT = 'C:/Users/futur/Desktop/bsv-vault-box/.worktrees/node-check-42'
const L = require(path.join(WT, 'vault/qps2/lib.js'))
const { bsv } = L
const dir = 'C:/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/real'
fs.mkdirSync(dir, { recursive: true })
const C = L.loadContract()
const key = bsv.PrivateKey.fromWIF(fs.readFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/probes/ncheck-keys/key.wif', 'utf8').trim())
const h160 = L.hash160(key.publicKey.toString())
const real = JSON.parse(fs.readFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/real-funding.json', 'utf8'))
function payerFrom (f) {
  return { tx: new bsv.Transaction(f.raw), key, script: L.pay(key.publicKey.toString()), satoshis: f.satoshis, hash160: h160 }
}
const meta = { builtAt: new Date().toISOString(), funding: real.map(f => ({ height: f.height, txid: f.txid })), txs: {} }

// BOX value for the live probes: 100,000 sats — above the measured dust threshold (the harness fixture
// value 1,000 sats is itself probed separately as dep-dust). Recorded as a shape deviation in the report.
const BOX = 100000
const FEE = 1000

// 1) real deposit (continuation form = the release shape), Box = 100,000 sats
const dep = L.genesisTx(C, L.FIX.K.A0.keyId, BOX, { payer: payerFrom(real[0]), fee: FEE })
meta.txs.deposit = { txid: dep.tx.id, boxSatoshis: BOX, fee: FEE, sizeBytes: dep.tx.uncheckedSerialize().length / 2, lockBytes: dep.tx.outputs[0].script.toBuffer().length }
fs.writeFileSync(path.join(dir, 'deposit.hex'), dep.tx.uncheckedSerialize())

// 1b) same builder at the harness fixture value FIX.V = 1,000 sats — the real-script dust probe
const depDust = L.genesisTx(C, L.FIX.K.A0.keyId, L.FIX.V, { payer: payerFrom(real[2]), fee: FEE, tag: '46' })
meta.txs.depositDust = { txid: depDust.tx.id, boxSatoshis: L.FIX.V, sizeBytes: depDust.tx.uncheckedSerialize().length / 2, lockBytes: depDust.tx.outputs[0].script.toBuffer().length, note: 'real 37,085 B continuation script at the harness fixture value — dust probe via testmempoolaccept only, never broadcast if rejected' }
fs.writeFileSync(path.join(dir, 'deposit-dust.hex'), depDust.tx.uncheckedSerialize())

// local harness verdicts (rule + policy) for the deposit
for (const [n, t] of [['deposit', dep.tx], ['depositDust', depDust.tx]]) {
  const r = L.verify(t, n === 'deposit' ? [dep.payer.tx] : [depDust.payer.tx], L.RULE_FLAGS)
  const p = L.verify(t, n === 'deposit' ? [dep.payer.tx] : [depDust.payer.tx], L.POLICY_FLAGS)
  meta.txs[n].localRule = r.success; meta.txs[n].localPolicy = p.success
}

// 2) the real owner move: seal PACKED -> SEALED (the P1 vector's transition), real fee payer
const move = L.spend(C, { parent: dep.tx, index: 0, action: L.ACTION.SEAL, keys: L.FIX.K.A0, target: L.FIX.K.A1, manifest: L.FIX.MANIFEST, payer: payerFrom(real[1]), fee: FEE })
const moveHex = move.tx.uncheckedSerialize()
meta.txs.move = { txid: move.tx.id, sizeBytes: moveHex.length / 2, inputs: move.tx.inputs.length, outputs: move.tx.outputs.map(o => o.satoshis), unlockBytes: move.tx.inputs[0].script.toBuffer().length, unlockChunks: move.tx.inputs[0].script.chunks.length, lockBytes: move.tx.outputs[0].script.toBuffer().length }
const mr = L.verify(move.tx, move.parents, L.RULE_FLAGS)
const mp = L.verify(move.tx, move.parents, L.POLICY_FLAGS)
meta.txs.move.localRule = mr.success; meta.txs.move.localPolicy = mp.success
if (!mr.success || !mp.success) throw new Error('move fails locally: ' + JSON.stringify(mr) + JSON.stringify(mp))
fs.writeFileSync(path.join(dir, 'move.hex'), moveHex)

// 3) locktime tamper of the signed move: a pure post-signing mutation — every ALL|FORKID signature and the
// OP_PUSH_TX gadget preimage cover nLockTime, so input 0 must fail at the gadget.
// (bsv.js ignores a mutated .lockTime on re-serialize, so patch the trailing 4 lockTime bytes directly.)
if (!moveHex.endsWith('00000000')) throw new Error('expected lockTime 0 at the tail of the serialized move')
const tamHex = moveHex.slice(0, -8) + '01000000'
if (tamHex.length !== moveHex.length) throw new Error('tamper changed the tx size')
meta.txs.moveTampered = { sizeBytes: tamHex.length / 2, tamper: 'nLockTime 0 -> 1 after signing (covers sighash ALL|FORKID + OP_PUSH_TX preimage)' }
const tr = L.verify(new bsv.Transaction(tamHex), move.parents, L.RULE_FLAGS)
meta.txs.moveTampered.localRule = tr.success; meta.txs.moveTampered.localRuleError = tr.error || null
fs.writeFileSync(path.join(dir, 'move-tampered.hex'), tamHex)

// 4) dust bisection set on the exact 37,085 B real continuation script: reuse the deposit builder output
// script with plain P2PKH funding at chosen values (shape probes, quick to build here)
const lockHex = dep.tx.outputs[0].script.toHex()
meta.txs.dustBisect = { lockBytes: lockHex.length / 2, values: [20000, 27000, 27500, 28000, 28500, 29000] }
fs.writeFileSync(path.join(dir, 'dust-lock.hex'), lockHex)

fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify(meta, null, 1))
console.log(JSON.stringify(meta, null, 1))
