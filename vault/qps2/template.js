'use strict'
// QPS2 TEMPLATE HASH — BoxSV #42, design/issue42/G2.md slice 2c (the template-hash rule of section 7).
// LOCAL ONLY, no network: it reads the compiled artifact and builds genesis outputs, nothing is funded.
//
//   node template.js
//
// RULE. A Box's identity is its CODE REGION: the part of the lock script that never changes (the constructor
// literals and the contract code). Two Boxes of one collection must differ ONLY in the boxId literal. So a
// deposit is built from the CANONICAL-ZERO constructor — every genesis-state literal zero, real network /
// issuerId / collectionId / boxId — and the real first state is put in the state tail (the suffix that every
// Box transaction rewrites). With the boxId slot zeroed, the code region of every Box of the collection is the
// same bytes; its SHA-256 is the MASKED TEMPLATE HASH.
//
// Established here from the compiled artifact, not from a reading of the source:
//   1. where the code region ends. A continuation script is `code || state tail`, and the tail has a fixed
//      layout: 00 (not genesis) | push owner | phase | sealNo | gen | push contentRef | price | push sellerHash
//      | state length (4 B LE) | format version (1 B), every number as <length byte> <little-endian>. The tail
//      is located by parsing that layout for the known state (parseStateTail); scryptlib's own codePart is used
//      only as a cross-check of the boundary found;
//   2. the byte offsets of network, issuerId, collectionId and boxId and of the genesis-state literals in the
//      code region, that boxId occurs there exactly once, and that every genesis-state literal is zero;
//   3. the masked template hash; a second Box of the collection with a different boxId, first owner, value and
//      state has code regions differing only inside the boxId slot and the same masked template hash; a Box of
//      another collection differs only inside the three identity slots and nowhere else;
//   4. two other shapes do NOT satisfy the rule: the deploy form (constructor state executed from literal
//      pushes, isGenesis = 1) and the owner-literal continuation form (lib.js builds it by script surgery).
//      Both carry the first owner's key ID in the code region. Both are still spendable by the contract
//      (vectors P0S and P7L): the rule is a BUILDER rule, Script cannot see a dead literal.
// Writes evidence/qps2-template.json.
const fs = require('fs')
const path = require('path')
const crypto = require('crypto')
const L = require('./lib')

const C = L.loadContract()
const sha256 = buf => crypto.createHash('sha256').update(buf).digest('hex')
const toStr = o => JSON.parse(JSON.stringify(o, (k, v) => (typeof v === 'bigint' ? v.toString() : v)))
const failures = []
const check = (cond, msg) => { if (!cond) failures.push(msg) }
const h = s => Buffer.from(s, 'hex')

const ZERO_STATE = { owner: L.ZERO32, phase: 0n, sealNo: 0n, gen: 0n, contentRef: L.ZERO32, price: 0n, sellerHash: L.ZERO20 }
// a continuation-form lock script for the given identity and state: constructor = canonical zeros + identity,
// then the state is written into the tail (what lib.js deposit() and importGenesis() produce)
function continuation(identity, state) {
  const inst = new C(L.NETWORK, identity.issuerId, identity.collectionId, identity.boxId, ZERO_STATE.owner, ZERO_STATE.phase, ZERO_STATE.sealNo, ZERO_STATE.gen, ZERO_STATE.contentRef, ZERO_STATE.price, ZERO_STATE.sellerHash)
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

// ---- 1: the code region of the release shape ---------------------------------------------------------------------
const ID = { issuerId: L.ISSUER_ID, collectionId: L.COLLECTION_ID, boxId: L.BOX_ID }
const stateA = { ...ZERO_STATE, owner: L.FIX.K.A0.keyId }
const stateB = { ...ZERO_STATE, owner: L.FIX.K.C.keyId, phase: 1n, sealNo: 3n, gen: 300n, contentRef: L.FIX.MANIFEST, price: 700n, sellerHash: L.FIX.SELLER_HASH160 }
const bufA = continuation(ID, stateA).toBuffer(), bufB = continuation(ID, stateB).toBuffer()
const tailA = parseStateTail(bufA, stateA), tailB = parseStateTail(bufB, stateB)
check(tailA && tailB, 'the state tail of a continuation script does not parse as the expected layout')
const end = tailA ? tailA.start : -1
const codeA = end > 0 ? bufA.slice(0, end) : Buffer.alloc(0), codeB = tailB ? bufB.slice(0, tailB.start) : Buffer.alloc(0)
const scryptlibEnd = C.fromHex(bufA.toString('hex')).codePart.toBuffer().length
check(end === scryptlibEnd, `code region ends at ${end} by the tail layout but at ${scryptlibEnd} by scryptlib codePart`)
check(codeA.equals(codeB), 'the code region is not the same for two states of one Box')
check(codeA.length > 0 && codeA[codeA.length - 1] === 0x6a, 'the code region does not end with the OP_RETURN separator')
check(L.readState(C.fromHex(bufA.toString('hex'))).owner === stateA.owner, 'the state of the release deposit does not read back from the tail')
// literal offsets in the code region
const issuerAt = offsets(codeA, h(ID.issuerId)), collAt = offsets(codeA, h(ID.collectionId)), boxAt = offsets(codeA, h(ID.boxId))
check(issuerAt.length === 1 && collAt.length === 1 && boxAt.length === 1, `identity literals in the code region: issuerId x${issuerAt.length}, collectionId x${collAt.length}, boxId x${boxAt.length} (want exactly one each)`)
const netAt = issuerAt.length ? issuerAt[0] - 2 : -1
check(netAt >= 0 && codeA[netAt] === 0x00 && codeA[netAt + 1] === 0x20, 'network is not OP_0 followed by the issuerId push')
// the genesis-state literals follow boxId: owner push32, phase, sealNo, gen, contentRef push32, price, sellerHash push20
const o = boxAt.length ? boxAt[0] + 32 : 0
const allZero = (off, len) => off >= 0 && off + len <= codeA.length && codeA.slice(off, off + len).every(b => b === 0)
const genesis = { owner: `${o + 1}..${o + 32} (push32)`, phase: o + 33, sealNo: o + 34, gen: o + 35, contentRef: `${o + 37}..${o + 68} (push32)`, price: o + 69, sellerHash: `${o + 71}..${o + 90} (push20)` }
const canonicalZeros = codeA[o] === 0x20 && allZero(o + 1, 32) && [codeA[o + 33], codeA[o + 34], codeA[o + 35], codeA[o + 69]].every(b => b === 0x00) && codeA[o + 36] === 0x20 && allZero(o + 37, 32) && codeA[o + 70] === 0x14 && allZero(o + 71, 20)
check(canonicalZeros, 'the constructor does not carry an all-zero genesis state')
check(!codeA.includes(h(stateA.owner)), 'the first owner key ID appears in the code region of a release deposit')
const maskedHash = sha256(mask(codeA, [[boxAt[0], 32]]))

// ---- 3: other Boxes --------------------------------------------------------------------------------------------
const ID2 = { ...ID, boxId: sha256(Buffer.from('boxsv42-g2-another-box-0002', 'utf8')) }
const ID3 = { issuerId: sha256(Buffer.from('boxsv42-g2-another-issuer', 'utf8')), collectionId: sha256(Buffer.from('boxsv42-g2-another-collection', 'utf8')), boxId: sha256(Buffer.from('boxsv42-g2-another-box-0003', 'utf8')) }
const buf2 = continuation(ID2, stateB).toBuffer(), buf3 = continuation(ID3, stateB).toBuffer()
const tail2 = parseStateTail(buf2, stateB), tail3 = parseStateTail(buf3, stateB)
check(tail2 && tail3, 'the state tail of another Box does not parse')
const code2 = tail2 ? buf2.slice(0, tail2.start) : Buffer.alloc(0), code3 = tail3 ? buf3.slice(0, tail3.start) : Buffer.alloc(0)
const sameCollection = diffBytes(codeA, code2), otherCollection = diffBytes(codeA, code3)
const box2 = offsets(code2, h(ID2.boxId)), box3 = offsets(code3, h(ID3.boxId)), iss3 = offsets(code3, h(ID3.issuerId)), col3 = offsets(code3, h(ID3.collectionId))
const sameOnlySlot = sameCollection.length > 0 && sameCollection.every(i => inSlot(i, boxAt[0]))
const otherOnlySlots = otherCollection.length > 0 && otherCollection.every(i => inSlot(i, boxAt[0]) || inSlot(i, issuerAt[0]) || inSlot(i, collAt[0]))
check(tail2 && tail2.start === end && tail3 && tail3.start === end, 'the code region length depends on the identity literals')
check(sameOnlySlot, `same collection: code regions differ outside the boxId slot (${sameCollection.length} differing bytes)`)
check(otherOnlySlots, `other collection: code regions differ outside the three identity slots (${otherCollection.length} differing bytes)`)
check(sameCollection.length === 32, `same collection: ${sameCollection.length} of the 32 boxId bytes differ (the identity is not replaced wholesale)`)
const masked2 = tail2 ? sha256(mask(code2, [[box2[0], 32]])) : null, masked3 = tail3 ? sha256(mask(code3, [[box3[0], 32]])) : null
check(masked2 === maskedHash, 'another Box of the collection has another masked template hash')
check(masked3 !== maskedHash, 'a Box of another collection shares the masked template hash')
const fullyA = sha256(mask(codeA, [[boxAt[0], 32], [issuerAt[0], 32], [collAt[0], 32]]))
const fully3 = tail3 ? sha256(mask(code3, [[box3[0], 32], [iss3[0], 32], [col3[0], 32]])) : null
check(fullyA === fully3, 'with boxId, issuerId and collectionId all zeroed the code regions still differ')

// ---- 4: the other shapes are not the release shape --------------------------------------------------------------
const ownerBytes = h(L.FIX.K.A0.keyId)
const shapes = {}
const deploy = L.deposit(C, L.FIX.K.A0.keyId, L.FIX.V, { tag: 'a3', form: 'deploy' })
{
  const b = deploy.tx.outputs[0].script.toBuffer()
  const code = C.fromHex(deploy.tx.outputs[0].script.toHex()).codePart.toBuffer() // ends with the OP_RETURN separator
  const ownerInCode = offsets(code, ownerBytes)
  shapes.deploy = { lockBytes: b.length, codeRegionBytes: code.length, genesisTailBytes: b.length - code.length, genesisMarker: b[code.length], firstOwnerKeyIdInCodeRegion: ownerInCode, satisfiesRule: ownerInCode.length === 0 }
  check(code.length < b.length && b[code.length] === 0x01 && b[code.length - 1] === 0x6a, 'deploy form: unexpected genesis tail')
}
const lit = L.deposit(C, L.FIX.K.A0.keyId, L.FIX.V, { tag: 'a4', form: 'continuation-owner-literal' })
{
  const b = lit.tx.outputs[0].script.toBuffer()
  const tail = parseStateTail(b, stateA)
  const code = tail ? b.slice(0, tail.start) : Buffer.alloc(0)
  const ownerInCode = offsets(code, ownerBytes)
  shapes.ownerLiteral = { lockBytes: b.length, codeRegionBytes: code.length, stateTailBytes: tail ? b.length - tail.start : 0, codeRegionSha256: code.length ? sha256(code) : null, firstOwnerKeyIdInCodeRegion: ownerInCode, satisfiesRule: ownerInCode.length === 0 }
  check(tail && tail.start === end, 'owner-literal shape: its state tail does not parse at the release boundary')
  // it differs from the release code region only where the owner literal stands
  const d = diffBytes(codeA, code)
  check(d.length > 0 && d.every(i => i >= o + 1 && i < o + 33), `owner-literal shape differs from the release code region outside the constructor owner literal (${d.length} bytes)`)
}
check(!shapes.deploy.satisfiesRule && !shapes.ownerLiteral.satisfiesRule, 'a non-release shape unexpectedly satisfies the rule')
const releaseDeposit = L.deposit(C, L.FIX.K.A0.keyId, L.FIX.V, { tag: 'a1' })
check(releaseDeposit.tx.outputs[0].script.toBuffer().equals(bufA), 'lib.js deposit() does not produce the canonical-zero continuation script')
const imp = L.importGenesis(C, L.FIX.CLASSIC, L.FIX.K.G0.keyId, L.FIX.V, { tag: 'a5' })
const bufI = imp.tx.outputs[0].script.toBuffer(), tailI = parseStateTail(bufI, { ...ZERO_STATE, owner: L.FIX.K.G0.keyId, phase: L.FIX.CLASSIC.phase, sealNo: L.FIX.CLASSIC.sealNo, contentRef: L.FIX.CLASSIC.contentRef })
check(tailI && bufI.slice(0, tailI.start).equals(codeA), 'an import genesis does not share the code region of the collection')

const out = {
  rule: 'G2.md section 7: two Boxes of one collection differ only in the boxId literal; the masked template hash is SHA-256 of the code region with the boxId slot zeroed',
  method: 'the code region is everything before the state tail; the tail is located by parsing its layout (00 | owner | phase | sealNo | gen | contentRef | price | sellerHash | length LE32 | version) for the known state, and cross-checked against scryptlib codePart. Offsets are byte offsets into the lock script',
  artifactMd5: crypto.createHash('md5').update(fs.readFileSync(path.join(__dirname, 'artifacts', 'qps2box.json'))).digest('hex'),
  release: {
    lockBytes: bufA.length, codeRegionBytes: end, stateTailBytes: bufA.length - end, stateTail: tailA, codeSha256: sha256(codeA),
    identity: { network: netAt, issuerId: issuerAt[0], collectionId: collAt[0], boxId: boxAt[0], boxIdOccurrences: boxAt.length },
    genesisStateLiterals: genesis, canonicalZeroConstructor: canonicalZeros, maskedTemplateHash: maskedHash,
  },
  sameCollection: { boxId: ID2.boxId, codeRegionsDifferInBytes: sameCollection.length, onlyInTheBoxIdSlot: sameOnlySlot, maskedTemplateHash: masked2 },
  otherCollection: { identity: ID3, codeRegionsDifferInBytes: otherCollection.length, onlyInTheThreeIdentitySlots: otherOnlySlots, maskedTemplateHash: masked3 },
  fullyMasked: { templateHash: fullyA, identicalForEveryBox: fullyA === fully3 },
  otherShapes: shapes,
  importSharesTheCodeRegion: !!(tailI && bufI.slice(0, tailI.start).equals(codeA)),
}
fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true })
fs.writeFileSync(path.join(__dirname, 'evidence', 'qps2-template.json'), JSON.stringify(toStr(out), null, 1) + '\n')

console.log(`QPS2 release deposit (continuation form): lock ${bufA.length} B = code region ${end} B + state tail ${bufA.length - end} B (tail located by its layout; scryptlib codePart ${scryptlibEnd} B${end === scryptlibEnd ? ', equal' : ', DIFFERENT'})`)
console.log(`identity literals (byte offsets in the lock script): network ${netAt} (OP_0), issuerId ${issuerAt[0]}..+32, collectionId ${collAt[0]}..+32, boxId ${boxAt[0]}..+32 (${boxAt.length} occurrence in the code region)`)
console.log(`constructor genesis-state literals (all zero = canonical-zero constructor: ${canonicalZeros}): owner ${genesis.owner}, phase ${genesis.phase}, sealNo ${genesis.sealNo}, gen ${genesis.gen}, contentRef ${genesis.contentRef}, price ${genesis.price}, sellerHash ${genesis.sellerHash}`)
console.log(`MASKED TEMPLATE HASH ${maskedHash} = SHA-256 of the ${end} B code region with the boxId slot zeroed`)
console.log(`another Box of the collection (other boxId, owner, value, state): code regions differ in ${sameCollection.length} bytes, all inside the boxId slot: ${sameOnlySlot}; same masked template hash: ${masked2 === maskedHash}`)
console.log(`a Box of another collection (other issuerId, collectionId, boxId): code regions differ in ${otherCollection.length} bytes, all inside the three identity slots: ${otherOnlySlots}; with all three zeroed both code regions hash to ${fullyA}`)
console.log(`deploy form: lock ${shapes.deploy.lockBytes} B = code region ${shapes.deploy.codeRegionBytes} B + genesis tail ${shapes.deploy.genesisTailBytes} B; first owner key ID in the code region at byte ${shapes.deploy.firstOwnerKeyIdInCodeRegion.join(',')} -> ${shapes.deploy.satisfiesRule ? 'satisfies' : 'does NOT satisfy'} the rule (never funded)`)
console.log(`owner-literal continuation shape (script surgery): lock ${shapes.ownerLiteral.lockBytes} B = code region ${shapes.ownerLiteral.codeRegionBytes} B + state tail ${shapes.ownerLiteral.stateTailBytes} B; first owner key ID in the code region at byte ${shapes.ownerLiteral.firstOwnerKeyIdInCodeRegion.join(',')} -> ${shapes.ownerLiteral.satisfiesRule ? 'satisfies' : 'does NOT satisfy'} the rule`)
for (const f of failures) console.error('FAIL ' + f)
console.log(failures.length ? 'QPS2 TEMPLATE FAIL' : 'QPS2 TEMPLATE PASS')
process.exit(failures.length ? 1 : 0)
