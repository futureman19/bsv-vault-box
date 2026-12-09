'use strict'
// dust-bisect.js — testmempoolaccept dust probes: the REAL 37,085 B QPS2 continuation locking script at
// a range of output values, each a plain P2PKH-funded tx (shape probe; verdicts come from the node).
const fs = require('fs')
const path = require('path')
const WT = 'C:/Users/futur/Desktop/bsv-vault-box/.worktrees/node-check-42'
const L = require(path.join(WT, 'vault/qps2/lib.js'))
const { bsv } = L
const dir = 'C:/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/real'
const key = bsv.PrivateKey.fromWIF(fs.readFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/probes/ncheck-keys/key.wif', 'utf8').trim())
const real = JSON.parse(fs.readFileSync('C:/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/spare-funding.json', 'utf8'))
const lockHex = fs.readFileSync(path.join(dir, 'dust-lock.hex'), 'utf8')
const values = [20000, 25000, 27000, 27800, 27850, 27900, 27950, 28000, 29000]
const p2pkh = L.pay(key.publicKey.toString())
const FEE = 1000
const out = {}
for (let i = 0; i < values.length; i++) {
  const v = values[i]
  const f = real[i] // its own funding input per probe: an ACCEPTED probe must not collide with the next one
  const tx = new bsv.Transaction(); tx.version = 2
  L.add(tx, new bsv.Transaction(f.raw), 0)
  tx.addOutput(L.output(bsv.Script.fromHex(lockHex), v))
  tx.addOutput(L.output(p2pkh, f.satoshis - v - FEE))
  L.signP2PKH(tx, key, 0)
  fs.writeFileSync(path.join(dir, `dustbisect-${v}.hex`), tx.uncheckedSerialize())
  out[v] = tx.id
}
console.log(JSON.stringify(out, null, 1))
