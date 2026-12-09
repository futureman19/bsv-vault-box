'use strict'
// probe-build.js — builds the regtest policy/limit probe transactions for bsv-vault-box#42 node-check.
// Shape-equivalent synthetic probes (NOT the covenant itself — the vectors' synthetic parents cannot
// exist on a real chain). Construction/signing uses scryptlib's bundled bsv.js purely as a transaction
// builder; all VERDICTS in this task come from the independent engine (@bsv/sdk) and the BSV node.
//
// inputs:  ncheck-keys/key.wif, ncheck-keys/funding.json ([{txid, vout, satoshis}, ...] mature coinbases)
// outputs: probes/*.hex + probes/manifest.json
const fs = require('fs')
const path = require('path')
const S = require('C:/Users/futur/Desktop/bsv-vault-box/.worktrees/node-check-42/vault/node_modules/scryptlib')
const bsv = S.bsv
const dir = __dirname
const kdir = path.join(__dirname, 'ncheck-keys')
const key = bsv.PrivateKey.fromWIF(fs.readFileSync(path.join(kdir, 'key.wif'), 'utf8').trim())
const funding = JSON.parse(fs.readFileSync(path.join(kdir, 'funding.json'), 'utf8'))
const addr = key.toAddress()
const p2pkh = bsv.Script.buildPublicKeyHashOut(addr)
let fundIdx = 0
function nextFunding () {
  const f = funding[fundIdx++]
  if (!f) throw new Error('out of funding inputs')
  return f
}
function signP2PKH (tx, i, satoshis, scriptHex) {
  const script = bsv.Script.fromHex(scriptHex)
  tx.inputs[i].setScript(bsv.Script.fromASM(S.signTx(tx, key, script, satoshis, i) + ' ' + key.publicKey.toString()))
  return tx
}
function out (scriptHex, satoshis) { return new bsv.Transaction.Output({ script: bsv.Script.fromHex(scriptHex), satoshis }) }
function input (f) {
  return new bsv.Transaction.Input({ prevTxId: f.txid, outputIndex: f.vout, script: '', output: out(p2pkh.toHex(), f.satoshis) })
}
// --- script builders (raw hex) ---
const OP_DROP = '75', OP_TRUE = '51'
function pushdata2 (payloadHex) {
  const n = payloadHex.length / 2
  const len = Buffer.alloc(2); len.writeUInt16LE(n)
  return '4d' + len.toString('hex') + payloadHex
}
// lock script of EXACTLY targetBytes: k junk pushes (each later dropped) + OP_TRUE
function lockJunk (targetBytes, k = 29) {
  // k*(3+N) + k*1(drop) + 1(true) = target  =>  sum(N) = target - 4k - 1
  const totalPayload = targetBytes - 4 * k - 1
  const base = Math.floor(totalPayload / k)
  let rem = totalPayload - base * k
  let hex = ''
  for (let i = 0; i < k; i++) {
    const n = base + (i < rem ? 1 : 0)
    hex += pushdata2('ab'.repeat(n))
  }
  hex += OP_DROP.repeat(k) + OP_TRUE
  if (hex.length / 2 !== targetBytes) throw new Error(`lockJunk size ${hex.length / 2} != ${targetBytes}`)
  return hex
}
// lock script: n OP_DROPs then OP_TRUE (spend needs n pushed items)
function lockDrops (n) { return OP_DROP.repeat(n) + OP_TRUE }
// unlocking script: `count` pushes totalling exactly `totalBytes` (2-byte headers, payloads 76..255)
function unlockFixed (count, totalBytes) {
  const payloadTotal = totalBytes - 2 * count
  if (payloadTotal < 76 * count || payloadTotal > 255 * count) throw new Error('unlockFixed payload out of range')
  const base = Math.floor(payloadTotal / count)
  let rem = payloadTotal - base * count
  let hex = ''
  for (let i = 0; i < count; i++) {
    const n = base + (i < rem ? 1 : 0)
    hex += '4c' + n.toString(16).padStart(2, '0') + 'cd'.repeat(n)
  }
  if (hex.length / 2 !== totalBytes) throw new Error(`unlockFixed size ${hex.length / 2} != ${totalBytes}`)
  return hex
}
// unlocking script: n one-byte pushes (2 bytes per chunk)
function unlockSmall (n) { return '0100'.repeat(n) }
function buildAndWrite (name, tx, meta) {
  const hex = tx.uncheckedSerialize()
  fs.writeFileSync(path.join(dir, name + '.hex'), hex)
  return Object.assign({ id: name, hexFile: name + '.hex', sizeBytes: hex.length / 2 }, meta)
}
function feeOf (tx, inSat) { return inSat - tx.outputs.reduce((a, o) => a + o.satoshis, 0) }
function mkTx () { const t = new bsv.Transaction(); t.version = 2; return t }

const manifest = []
const FUND_SCRIPT = p2pkh.toHex()

// --- P1: 1-sat-value-free large bare script output (37,085 B lock, well-funded) + its spend ---
{
  const f = nextFunding()
  const tx = mkTx()
  tx.addInput(input(f))
  tx.addOutput(out(lockJunk(37085), 100000))
  tx.addOutput(out(p2pkh.toHex(), f.satoshis - 100000 - 5000))
  signP2PKH(tx, 0, f.satoshis, FUND_SCRIPT)
  manifest.push(buildAndWrite('P1', tx, { purpose: 'relay/mine a 37,085 B bare output script (well above dust), funded P2PKH input', fee: 5000, out0: { satoshis: 100000, scriptBytes: 37085 } }))
  const txid = tx.id
  const txs2 = mkTx()
  txs2.addInput(new bsv.Transaction.Input({ prevTxId: txid, outputIndex: 0, script: '', output: out(lockJunk(37085), 100000) }))
  txs2.inputs[0].setScript(bsv.Script.fromHex(unlockSmall(29)))
  txs2.addOutput(out(p2pkh.toHex(), 95000))
  manifest.push(buildAndWrite('P1S', txs2, { purpose: 'spend the 37,085 B bare script with a 58 B push-only scriptSig', fee: 5000, dependsOn: 'P1' }))
}
// --- P2/P2b: stack item count probes (1001 vs 999) ---
function itemProbe (name, n, value, fee) {
  const f = nextFunding()
  const tx = mkTx()
  tx.addInput(input(f))
  tx.addOutput(out(lockDrops(n), value))
  tx.addOutput(out(p2pkh.toHex(), f.satoshis - value - fee))
  signP2PKH(tx, 0, f.satoshis, FUND_SCRIPT)
  manifest.push(buildAndWrite(name, tx, { purpose: `fund a locking script needing ${n} stack items`, fee, out0: { satoshis: value, scriptBytes: n + 1 } }))
  const txs = mkTx()
  txs.addInput(new bsv.Transaction.Input({ prevTxId: tx.id, outputIndex: 0, script: '', output: out(lockDrops(n), value) }))
  txs.inputs[0].setScript(bsv.Script.fromHex(unlockSmall(n)))
  txs.addOutput(out(p2pkh.toHex(), value - fee))
  manifest.push(buildAndWrite(name + 'S', txs, { purpose: `spend using ${n} stack items (${n * 2} B push-only scriptSig) — post-Genesis item-limit probe`, fee, dependsOn: name, scriptSigBytes: n * 2, stackItems: n }))
}
itemProbe('P2', 1001, 50000, 5000)
itemProbe('P2b', 999, 50000, 5000)
// --- P3: exact VAULT-0004-shape scriptSig: 778 chunks / 62,708 B ---
{
  const n = 778, total = 62708, value = 50000, fee = 5000
  const f = nextFunding()
  const tx = mkTx()
  tx.addInput(input(f))
  tx.addOutput(out(lockDrops(n), value))
  tx.addOutput(out(p2pkh.toHex(), f.satoshis - value - fee))
  signP2PKH(tx, 0, f.satoshis, FUND_SCRIPT)
  manifest.push(buildAndWrite('P3', tx, { purpose: 'fund a 779 B locking script for the 62,708 B scriptSig probe', fee }))
  const txs = mkTx()
  txs.addInput(new bsv.Transaction.Input({ prevTxId: tx.id, outputIndex: 0, script: '', output: out(lockDrops(n), value) }))
  txs.inputs[0].setScript(bsv.Script.fromHex(unlockFixed(n, total)))
  txs.addOutput(out(p2pkh.toHex(), value - fee))
  manifest.push(buildAndWrite('P3S', txs, { purpose: 'spend with a 62,708 B unlocking script in exactly 778 chunks (QPS2 owner-move scriptSig shape)', fee, dependsOn: 'P3', scriptSigBytes: total, chunks: n }))
}
// --- P4: exactly 100,074 B transaction at 1 sat/B; P4b: same shape, 1,000 sat fee ---
function sizedTx (name, targetBytes, fee, purpose) {
  const f = nextFunding()
  let pad = targetBytes - 260 // rough start
  for (let iter = 0; iter < 12; iter++) {
    const tx = mkTx()
    tx.addInput(input(f))
    tx.addOutput(out(p2pkh.toHex(), f.satoshis - fee - 10000))
    const payload = pad - 8 - 3 - 5 // value(8)+scriptlen varint(3)+OP_RETURN+PUSHDATA4 header(5)
    if (payload < 0) throw new Error('pad too small')
    const lenBuf = Buffer.alloc(4); lenBuf.writeUInt32LE(payload)
    const retScript = '6a' + '4e' + lenBuf.toString('hex') + 'ef'.repeat(payload)
    tx.addOutput(out(retScript, 0))
    signP2PKH(tx, 0, f.satoshis, FUND_SCRIPT)
    const hex = tx.uncheckedSerialize()
    const size = hex.length / 2
    if (size === targetBytes) {
      fs.writeFileSync(path.join(dir, name + '.hex'), hex)
      manifest.push({ id: name, hexFile: name + '.hex', sizeBytes: size, purpose, fee })
      return
    }
    pad += targetBytes - size
  }
  throw new Error('could not size tx exactly')
}
sizedTx('P4', 100074, 100074, 'exactly 100,074 B transaction (QPS2 owner-move size) at 1.00 sat/B fee')
sizedTx('P4b', 100074, 1000, 'exactly 100,074 B transaction at 0.01 sat/B fee — relay fee-rate probe (minrelaytxfee removed in v1.2.3)')
// --- P5: dust-shape probes — the real Box output shapes ---
function dustProbe (name, value, purpose) {
  const f = nextFunding()
  const fee = 5000
  const tx = mkTx()
  tx.addInput(input(f))
  tx.addOutput(out(lockJunk(37085), value))
  tx.addOutput(out(p2pkh.toHex(), f.satoshis - value - fee))
  signP2PKH(tx, 0, f.satoshis, FUND_SCRIPT)
  manifest.push(buildAndWrite(name, tx, { purpose, fee, out0: { satoshis: value, scriptBytes: 37085 } }))
}
dustProbe('P5', 1, 'EXACT launch Box shape: 1 sat in a 37,085 B script — dust-threshold probe')
dustProbe('P5b', 1000, 'harness fixture Box value: 1,000 sats in a 37,085 B script — dust-threshold probe')
dustProbe('P5c', 30000, '30,000 sats in a 37,085 B script — expected above the dust threshold')
// --- P6: very large stack-item count (100,001 items) ---
itemProbe('P6', 100001, 2000000, 200000)

fs.writeFileSync(path.join(dir, 'manifest.json'), JSON.stringify({ builtAt: new Date().toISOString(), key: 'disposable regtest probe key (WIF never printed)', probes: manifest }, null, 1))
console.log('built', manifest.length, 'probe txs; funding used', fundIdx, 'of', funding.length)
for (const m of manifest) console.log(' ', m.id, m.sizeBytes + ' B', m.purpose)
