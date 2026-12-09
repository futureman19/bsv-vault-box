'use strict'
// make-funding.js — parse fetched coinbase hexes, verify they pay the probe key, write funding files.
const fs = require('fs')
const path = require('path')
const S = require('C:/Users/futur/Desktop/bsv-vault-box/.worktrees/node-check-42/vault/node_modules/scryptlib')
const bsv = S.bsv
const dir = 'C:/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck'
const key = bsv.PrivateKey.fromWIF(fs.readFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/probes/ncheck-keys/key.wif', 'utf8').trim())
const addr = key.toAddress().toString()
const index = fs.readFileSync(path.join(dir, 'coinbases/index.txt'), 'utf8').trim().split('\n')
const all = []
for (const line of index) {
  const [h, txid] = line.split(' ')
  const raw = fs.readFileSync(path.join(dir, `coinbases/${h}.hex`), 'utf8').trim()
  const tx = new bsv.Transaction(raw)
  if (tx.id !== txid) throw new Error(`height ${h}: txid mismatch ${tx.id} != ${txid}`)
  const o = tx.outputs[0]
  const oaddr = o.script.toAddress(bsv.Networks.testnet) ? o.script.toAddress(bsv.Networks.testnet).toString() : null
  if (oaddr !== addr) throw new Error(`height ${h}: pays ${oaddr}, not the probe key`)
  all.push({ height: Number(h), txid, vout: 0, satoshis: o.satoshis, raw })
}
if (all[0].satoshis !== 5000000000) throw new Error('unexpected coinbase value ' + all[0].satoshis)
// probe-build.js consumes funding in order; reserve the last 4 for the real-move flow + spares
const probes = all.slice(0, 14).map(f => ({ txid: f.txid, vout: f.vout, satoshis: f.satoshis }))
const real = all.slice(14, 18)
fs.writeFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/probes/ncheck-keys/funding.json', JSON.stringify(probes, null, 1))
fs.writeFileSync(path.join(dir, 'real-funding.json'), JSON.stringify(real.map(f => ({ height: f.height, txid: f.txid, vout: f.vout, satoshis: f.satoshis, raw: f.raw })), null, 1))
fs.writeFileSync(path.join(dir, 'spare-funding.json'), JSON.stringify(all.slice(18).map(f => ({ height: f.height, txid: f.txid, vout: f.vout, satoshis: f.satoshis, raw: f.raw })), null, 1))
console.log(`funding.json: ${probes.length} inputs; real-funding.json: ${real.length} inputs (heights ${real.map(f => f.height).join(',')}); spare: ${all.slice(18).length}`)
