'use strict'
// std-dust-build.js — dust/standardness battery for the -acceptnonstdtxn=0 regtest node.
// Controls isolate WHY a tx is rejected: dust (value) vs scriptpubkey (bare script type).
const fs = require('fs')
const path = require('path')
const WT = 'C:/Users/futur/Desktop/bsv-vault-box/.worktrees/node-check-42'
const L = require(path.join(WT, 'vault/qps2/lib.js'))
const { bsv } = L
const base = 'C:/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck'
const outdir = path.join(base, 'std'); fs.mkdirSync(outdir, { recursive: true })
const reqdir = path.join(base, 'reqs'); fs.mkdirSync(reqdir, { recursive: true })
const key = bsv.PrivateKey.fromWIF(fs.readFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/probes/ncheck-keys/key.wif', 'utf8').trim())
const p2pkh = L.pay(key.publicKey.toString())
const bigScript = fs.readFileSync(path.join(base, 'real/dust-lock.hex'), 'utf8').trim() // real 37,085 B QPS2 covenant
const idx = fs.readFileSync(path.join(base, 'std-coinbases/index.txt'), 'utf8').trim().split('\n')
const coins = idx.map(l => { const [h, txid] = l.split(' '); return { h: +h, txid, raw: fs.readFileSync(path.join(base, `std-coinbases/${h}.hex`), 'utf8').trim() } })
const FEE = 1000
let ci = 0
function build (name, scriptHex, value) {
  const c = coins[ci++]
  const tx = new bsv.Transaction(); tx.version = 2
  L.add(tx, new bsv.Transaction(c.raw), 0)
  tx.addOutput(L.output(bsv.Script.fromHex(scriptHex), value))
  tx.addOutput(L.output(p2pkh, c.satoshis ? c.satoshis - value - FEE : 5000000000 - value - FEE))
  L.signP2PKH(tx, key, 0)
  const hex = tx.uncheckedSerialize()
  fs.writeFileSync(path.join(outdir, name + '.hex'), hex)
  fs.writeFileSync(path.join(reqdir, name + '.req.json'), JSON.stringify({ jsonrpc: '1.0', id: 'std-' + name, method: 'sendrawtransaction', params: [hex] }))
  return { name, height: c.h, txid: tx.id, value, scriptBytes: scriptHex.length / 2, sizeBytes: hex.length / 2 }
}
const p2pkhHex = p2pkh.toHex()
const meta = []
meta.push(build('std-1sat-p2pkh', p2pkhHex, 1))          // control: dust on a STANDARD script -> reject "dust"
meta.push(build('std-ok-p2pkh', p2pkhHex, 100000))       // control: standard script, above dust -> accept
meta.push(build('std-1sat-bigscript', bigScript, 1))     // the real Box at 1 sat -> reject (dust?)
meta.push(build('std-ok-bigscript', bigScript, 100000))  // real Box well above dust -> accept? (proves bare script is standard, not scriptpubkey-rejected)
for (const v of [26000, 27000, 27500, 27800, 27850, 27900, 28000, 28500]) meta.push(build('std-bs-' + v, bigScript, v))
fs.writeFileSync(path.join(outdir, 'meta.json'), JSON.stringify(meta, null, 1))
console.log('built', meta.length, 'std probes; bigScript bytes', bigScript.length / 2)
meta.forEach(m => console.log(' ', m.name, m.value + 'sat', m.scriptBytes + 'B-script', 'h' + m.height))
