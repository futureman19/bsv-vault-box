'use strict'
// QPS2 TEMPLATE CORE — BoxSV #42, design/issue42/G2.md section 7 (the template-hash rule). LOCAL ONLY.
// The PURE functions of template.js, kept in one place so that every tool locates a code region with the same
// code: template.js (the fixture evidence) and collection.js (collection identity,
// design/issue42/collection-identity.md). No network; nothing here builds a transaction.
//
//   continuation(C, network, identity, state)  a continuation-form lock script built from the CANONICAL-ZERO
//                                              constructor, the state written into the tail
//   parseStateTail(b, state)                   the state tail of a continuation script, located by its layout
//   codeRegion(C, network, identity, state)    that script split into code region and state tail; the boundary
//                                              found by the layout must equal scryptlib's own codePart length
//   offsets / mask / diffBytes / inSlot        byte helpers; mask(code, [[offset, length]]) is the mask the
//                                              masked template hash is taken over (the boxId slot zeroed)
//
// These are template.js's functions as they were (template.js requires this file); `node template.js` prints
// the same bytes as before they moved here.
const L = require('./lib')

const ZERO_STATE = { owner: L.ZERO32, phase: 0n, sealNo: 0n, gen: 0n, contentRef: L.ZERO32, price: 0n, sellerHash: L.ZERO20 }
// a continuation-form lock script for the given identity and state: constructor = canonical zeros + identity,
// then the state is written into the tail (what lib.js deposit() and importGenesis() produce).
// `network` is the constructor's network literal (G2.md section 2: 0n fixture, 1n testnet, 2n mainnet).
function continuation(C, network, identity, state) {
  const inst = new C(network, identity.issuerId, identity.collectionId, identity.boxId, ZERO_STATE.owner, ZERO_STATE.phase, ZERO_STATE.sealNo, ZERO_STATE.gen, ZERO_STATE.contentRef, ZERO_STATE.price, ZERO_STATE.sellerHash)
  return C.fromHex(inst.lockingScript.toHex()).getNewStateScript(state)
}
// The state tail of a continuation script, parsed by its layout. Every candidate start near the end of the
// script is tried; exactly one must parse completely and carry exactly `state`. Returns its byte offset.
function parseStateTail(b, state) {
  const found = []
  for (let s = Math.max(0, b.length - 200); s <= b.length - 40; s++) {
    let p = s
    const byteVal = n => { if (b[p] !== n) return null; const v = b.slice(p + 1, p + 1 + n); p += 1 + n; return v }
    const intVal = () => { const n = b[p]; if (n > 8) return null; let v = 0n; for (let i = 0; i < n; i++) v |= BigInt(b[p + 1 + i]) << BigInt(8 * i); p += 1 + n; return v }
    if (b[p] !== 0x00) continue // isGenesis = false
    p++
    const owner = byteVal(32), phase = intVal(), sealNo = intVal(), gen = intVal(), contentRef = byteVal(32), price = intVal(), seller = byteVal(20)
    if (!owner || !contentRef || !seller || phase === null || sealNo === null || gen === null || price === null) continue
    if (p + 5 !== b.length) continue // length (4 B LE) + format version (1 B) must end the script
    const stateLen = b.readUInt32LE(p), version = b[p + 4]
    if (stateLen !== p - s) continue
    if (owner.toString('hex') !== state.owner || contentRef.toString('hex') !== state.contentRef || seller.toString('hex') !== state.sellerHash) continue
    if (phase !== state.phase || sealNo !== state.sealNo || gen !== state.gen || price !== state.price) continue
    found.push({ start: s, stateLen, version })
  }
  return found.length === 1 ? found[0] : null
}
function offsets(buf, needle) { const out = []; for (let i = buf.indexOf(needle); i >= 0; i = buf.indexOf(needle, i + 1)) out.push(i); return out }
function mask(code, slots) { const m = Buffer.from(code); for (const [o, n] of slots) m.fill(0, o, o + n); return m }
function diffBytes(x, y) { const c = []; for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) c.push(i); return c }
const inSlot = (i, off) => i >= off && i < off + 32

// The code region of a continuation script is everything before its state tail. The tail is located by its
// layout for the known state (parseStateTail) and the boundary must equal scryptlib's own codePart length;
// `code` is null when the tail does not parse or the two disagree.
function codeRegion(C, network, identity, state) {
  const script = continuation(C, network, identity, state)
  const buf = script.toBuffer()
  const tail = parseStateTail(buf, state)
  const scryptlibEnd = C.fromHex(script.toHex()).codePart.toBuffer().length
  const ok = !!tail && tail.start === scryptlibEnd
  return { script, buf, tail, scryptlibEnd, ok, code: ok ? Buffer.from(buf.slice(0, tail.start)) : null }
}

module.exports = { ZERO_STATE, continuation, parseStateTail, offsets, mask, diffBytes, inSlot, codeRegion }
