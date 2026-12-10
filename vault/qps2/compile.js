'use strict'
// QPS2 — BoxSV #42, design/issue42/G2.md slices 2b + 2c: COMPILER for the one-output launch template.
// LOCAL ONLY. Same route as the research compile.js (qps-research/compile.js): drive
// scrypt-ts-transpiler.transformProgram programmatically (plain tsc here is not ts-patch'ed and
// would ignore the plugin), then scryptlib.compileContract on the emitted .scrypt with the
// native scryptc (node_modules/scryptlib/compiler/scryptc/win32/scryptc.exe).
// Nothing outside vault/qps2/ is written. No network: every socket connect is refused.
//
//   node compile.js                    -> artifacts/qps2box.json (+ the transpiled .scrypt listing)
//   node compile.js --sabotage <id>    -> artifacts/sabotage/<id>/qps2box.json  (one named check
//                                        reverted; used by vectors.js --sabotage to prove that each
//                                        negative is caught by THAT check and nothing else)
//   node compile.js --alt <id>          -> artifacts/alt/<id>/qps2box.json  (an alternative reading of a
//                                        rule the design text leaves open; vectors.js --alt verifies it)
const path = require('path')
const fs = require('fs')
const Q2 = __dirname
const VAULT = path.resolve(Q2, '..')
process.chdir(Q2)

let netCalls = 0
require('net').Socket.prototype.connect = function () {
  netCalls++
  throw new Error('network disabled: qps2/compile.js is offline')
}

const NM = path.join(VAULT, 'node_modules')
const ts = require(path.join(NM, 'typescript'))
const S = require(path.join(NM, 'scryptlib'))
const transformProgram = require(path.join(NM, 'scrypt-ts-transpiler')).default

// ---- sabotage variants: each removes exactly one on-chain rule (see README "sabotage runs") ------
// `find` must occur exactly once in src/qps2box.ts; that line (or, with `end`, the whole block up to the
// marker line) is replaced by `replacement`. Slice 2c rule sabotages are PURE DELETIONS of one assert: the
// compiled script of the variant is then the release script minus one run of chunks, which is how
// vectors.js locates the check (lib.js removedChecks). The valid chain must still pass every rule variant;
// for a binding variant (a message field replaced by a constant) the valid chain is rejected at the Lamport
// loop and the negative signed with that constant is accepted instead; for a transition variant (a state
// write changed) the valid chain no longer passes either.
const SABOTAGE = {
  'owner-binding': {
    why: 'drop sha256(pkConcat) == this.owner: any Lamport key would be accepted as the owner',
    find: "        assert(sha256(pkConcat) == this.owner, 'Lamport key ID != committed owner')",
    replacement: "        // sabotaged: owner binding removed",
  },
  'bit-order': {
    why: 'read the digest LSB-first (the research encoding) instead of G1 MSB-first; whole-loop block swap',
    find: '        for (let b = 0; b < 32; b++) {',
    end: '        // @bit-loop-end',
    replacement: bitLoop('b', ['low', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7']),
  },
  'domain': {
    why: 'hash the research ASCII domain instead of the G1 tag "BoxSV/QPS2"',
    find: "        const tag = toByteString('426f7853562f51505332') // ASCII BoxSV/QPS2",
    replacement: "        const tag = toByteString('5150532d30312d424f5853562d56312d544553544e4554') // sabotaged: research domain",
  },
  'gen-binding': {
    why: 'bind a constant 0 in place of the spent generation',
    find: '            Utils.toLEUnsigned(this.gen, 8n) +',
    replacement: '            Utils.toLEUnsigned(0n, 8n) +',
  },
  'network-binding': {
    why: 'bind testnet (01) in place of the compiled network byte',
    find: '            Utils.toLEUnsigned(this.network, 1n) +',
    replacement: "            Utils.toLEUnsigned(1n, 1n) +",
  },
  'action-binding': {
    why: 'bind a constant seal (01) in place of the action byte',
    find: '            Utils.toLEUnsigned(action, 1n) +',
    replacement: "            Utils.toLEUnsigned(1n, 1n) +",
  },
  'target-binding': {
    why: 'bind 32 zero bytes in place of target32',
    find: '            target +',
    replacement: "            toByteString('0000000000000000000000000000000000000000000000000000000000000000') +",
  },
  'role-binding': {
    why: 'bind the constant role 01 into M instead of the role-00 byte',
    find: "            toByteString('00') + // role: always 0 in the one-output template",
    replacement: "            toByteString('01') + // sabotaged: role byte",
  },
  'target-not-owner': {
    why: 'drop target != this.owner (key reuse / no rotation)',
    find: "        assert(target != this.owner, 'target must differ from the current owner')",
    replacement: '        // sabotaged: rotation removed',
  },
  'target-nonzero': {
    why: 'drop target != 0',
    find: "        assert(target != ZERO32, 'target must be non-zero')",
    replacement: '        // sabotaged: zero target removed',
  },
  'phase-open': {
    why: 'drop phase == SEALED on open (open twice)',
    find: "            assert(this.phase == 1n, 'open requires SEALED')",
    replacement: '            // sabotaged: open phase rule removed',
  },
  'seal-fresh': {
    why: 'drop the fresh-Box rule on seal (phase PACKED, sealNo 0, contentRef 0), so a sealed Box can be re-sealed',
    find: "            assert(this.phase == 0n, 'seal requires PACKED')",
    end: "            assert(manifest != ZERO32, 'manifest must be non-zero')",
    replacement: '            // sabotaged: fresh-Box rule removed\n',
  },
  'phase-transfer': {
    why: 'drop phase in {SEALED, OPENED} on transfer (transfer while PACKED)',
    find: "            assert(this.phase == 1n || this.phase == 2n, 'transfer requires SEALED or OPENED')",
    replacement: '            // sabotaged: transfer phase rule removed',
  },
  'contentref-seal': {
    why: 'keep the old contentRef on seal instead of the witnessed manifest hash',
    find: '            this.contentRef = manifest // seal',
    replacement: '            this.contentRef = this.contentRef',
  },
  // ---- slice 2c: every rule of G2.md sections 4 and 5 that a vector fails on. Rule sabotages are PURE
  // DELETIONS of one assert, so vectors.js can locate the opcode the variant lacks (lib.js removedChecks). ----
  'value-min': {
    why: 'drop value >= 1 and newValue >= 1 (a zero-value Box, a withdraw of the whole Box value)',
    find: "        assert(value >= 1n && newValue >= 1n, 'Box value must be positive')",
    replacement: '        // sabotaged: positive value rule removed',
  },
  'value-preserved': {
    why: "drop V' == V on seal/transfer/open/reseal/list/delist (value could leave the Box while SEALED)",
    find: "            assert(newValue == value, 'value must be preserved')",
    replacement: '            // sabotaged: value preservation removed',
  },
  'withdraw-min': {
    why: 'drop R >= 1 on withdraw',
    find: "            assert(amount >= 1n, 'withdraw: R must be at least 1')",
    replacement: '            // sabotaged: withdraw minimum removed',
  },
  'withdraw-value': {
    why: "drop V' == V - R on withdraw",
    find: '            assert(newValue == value - amount, "withdraw: V\' must equal V - R")',
    replacement: '            // sabotaged: withdraw value rule removed',
  },
  'phase-withdraw': {
    why: 'drop phase == OPENED on withdraw (withdraw while SEALED)',
    find: "            assert(this.phase == 2n, 'withdraw requires OPENED')",
    replacement: '            // sabotaged: withdraw phase rule removed',
  },
  'addvalue-min': {
    why: 'drop delta >= 1 on addValue',
    find: "            assert(amount >= 1n, 'addValue: delta must be at least 1')",
    replacement: '            // sabotaged: addValue minimum removed',
  },
  'addvalue-value': {
    why: "drop V' == V + delta on addValue",
    find: '            assert(newValue == value + amount, "addValue: V\' must equal V + delta")',
    replacement: '            // sabotaged: addValue value rule removed',
  },
  'phase-list': {
    why: 'drop phase in {SEALED, OPENED} on list and delist (list or delist while PACKED)',
    find: "            assert(this.phase == 1n || this.phase == 2n, 'list and delist require SEALED or OPENED')",
    replacement: '            // sabotaged: list/delist phase rule removed',
  },
  'phase-reseal': {
    why: 'drop phase == OPENED on reseal (reseal while SEALED)',
    find: "            assert(this.phase == 2n, 'reseal requires OPENED')",
    replacement: '            // sabotaged: reseal phase rule removed',
  },
  'manifest-reseal': {
    why: 'drop manifest != 0 on reseal (reseal with an empty manifest)',
    find: "            assert(manifest != ZERO32, 'reseal manifest must be non-zero')",
    replacement: '            // sabotaged: non-zero reseal manifest rule removed',
  },
  'price-positive': {
    why: 'drop amount > 0 on list (list with price 0)',
    find: "            assert(amount > 0n, 'list requires a price above zero')",
    replacement: '            // sabotaged: list price rule removed',
  },
  'move-selector': {
    why: 'drop the action range 01..08 of the owner path (the claim selector 09 is then accepted as an owner action)',
    find: "        assert(action >= 1n && action <= 8n, 'unknown action')",
    replacement: '        // sabotaged: owner-path selector rule removed',
  },
  'claim-selector': {
    why: 'drop action == 09 on the claim path (an owner action byte is then accepted through claim)',
    find: "        assert(action == 9n, 'claim selector must be 09')",
    replacement: '        // sabotaged: claim selector rule removed',
  },
  'claim-price': {
    why: 'drop price > 0 on claim (an unlisted Box could be taken for free)',
    find: "        assert(this.price > 0n, 'claim requires price > 0')",
    replacement: '        // sabotaged: claim price rule removed',
  },
  'claim-phase': {
    why: 'drop phase in {SEALED, OPENED} on the claim path',
    find: "        assert(this.phase == 1n || this.phase == 2n, 'claim requires SEALED or OPENED')",
    replacement: '        // sabotaged: claim phase rule removed',
  },
  'claim-price-reset': {
    why: 'claim keeps the listing (price and sellerHash) instead of resetting it',
    find: "        this.price = 0n // claim",
    replacement: '        this.price = salePrice // sabotaged',
  },
  'sealno-reseal': {
    why: 'reseal does not increment sealNo',
    find: '            this.sealNo = this.sealNo + 1n',
    replacement: '            this.sealNo = this.sealNo',
  },
  'phase-max': {
    why: 'drop phase <= 2 in the state-shape check (a constructed unknown phase is then spendable by addValue)',
    find: "        assert(this.phase <= 2n, 'unknown phase')",
    replacement: '        // sabotaged: phase range removed',
  },
  'claim-target-nonzero': {
    why: 'drop target != 0 on the claim path',
    find: "        assert(target != ZERO32, 'claim: target must be non-zero')",
    replacement: '        // sabotaged: claim zero-target rule removed',
  },
  'claim-target-not-owner': {
    why: 'drop target != owner on the claim path (the buyer could keep the seller key)',
    find: "        assert(target != this.owner, 'claim: target must differ from the seller key')",
    replacement: '        // sabotaged: claim key rotation removed',
  },
  'claim-tx-version': {
    why: 'drop the nVersion == 02000000 assert of the claim path',
    find: "        assert(this.ctx.version == toByteString('02000000'), 'claim: tx version must be 02000000')",
    replacement: '        // sabotaged: claim tx version rule removed',
  },
  'gen-overflow': {
    why: 'drop the generation overflow assert (a gen 2^64-1 Box then advances: the successor carries gen 2^64, which the 8-byte genLE8 of the G1 message cannot encode)',
    find: "        assert(this.gen < 0xffffffffffffffffn, 'generation overflow')",
    replacement: '        // sabotaged: generation overflow rule removed',
  },
  'manifest-nonzero': {
    why: 'drop manifest != 0 on seal (a seal could record an empty manifest)',
    find: "            assert(manifest != ZERO32, 'manifest must be non-zero')",
    replacement: '            // sabotaged: non-zero manifest rule removed',
  },
  'outputs': {
    why: 'drop the hashOutputs rebuild (outputs no longer constrained)',
    find: "        assert(this.ctx.hashOutputs == hash256(outputs + change), 'outputs must be exactly the Box output plus the declared payout and change')",
    replacement: "        assert(this.ctx.sigHashType == toByteString('41'), 'sabotaged: outputs rebuild removed')",
  },
  'tx-version': {
    why: 'drop the nVersion == 02000000 assert',
    find: "        assert(this.ctx.version == toByteString('02000000'), 'tx version must be 02000000')",
    replacement: '        // sabotaged: tx version rule removed',
  },
  'claim-outputs': {
    why: 'drop the hashOutputs rebuild of the claim path (payout to sellerHash no longer constrained)',
    find: "        assert(this.ctx.hashOutputs == hash256(outputs + change), 'claim outputs must be exactly the Box output, the payout and the change')",
    replacement: "        assert(action == 9n, 'sabotaged: claim outputs rebuild removed')",
  },
  'listing-ends-on-move': {
    why: 'G4 fix 1 (#51): remove the generic non-list zeroing block, so transfer/open/reseal/withdraw/addValue/seal carry price and sellerHash into the successor unchanged (the pre-fix hole). A transition sabotage: the valid chain no longer passes either.',
    find: '        if (action != 7n) {',
    end: "        assert(this.gen < 0xffffffffffffffffn, 'generation overflow')",
    replacement: '        // sabotaged: the listing-ends-on-move rule is removed\n',
  },
}

// ---- alternative encodings: NOT the release contract ----------------------------------------------------
// The same variant mechanism, for a legitimate second reading of a rule the design text leaves open.
// `vectors.js --alt <id>` verifies the variant end to end, so switching is a one-line decision.
// G1 says "one secret per digest bit, MSB first" without saying how the 32-byte digest becomes a number.
//   bit-order-be (release): digest read as a big-endian 256-bit integer, the usual reading of a hash:
//                          bit i = bit (7 - i mod 8) of digest byte floor(i / 8)
//   bit-order-le        :  digest read as the little-endian integer the research contract holds
//                          (Utils.fromLEUnsigned(M)): bit i = bit (7 - i mod 8) of digest byte
//                          31 - floor(i / 8), i.e. exactly the research LSB-first order reversed
const ALT = {
  'bit-order-le': {
    why: 'digest as a little-endian integer (research representation), MSB first: bytes from 31 down to 0',
    find: '        for (let b = 0; b < 32; b++) {',
    end: '        // @bit-loop-end',
    replacement: bitLoop('31 - b', ['b7', 'b6', 'b5', 'b4', 'b3', 'b2', 'b1', 'low']),
  },
}

// Text of the per-byte Lamport loop for one bit order. startExpr: JS expression for the digest byte index.
// bits: names of the byte bits in DIGEST-BIT order (the order the signature reveals them). Bit k of the byte
// (k = 7 is its high bit) is v / 2^k % 2, named `low` for k = 0.
function bitLoop(startExpr, bits) {
  const name = k => (k === 0 ? 'low' : 'b' + k)
  const expr = k => (k === 0 ? 'v % 2n' : 'v / ' + 2 ** k + 'n % 2n')
  const t = [
    '        for (let b = 0; b < 32; b++) {',
    '            const v = Utils.fromLEUnsigned(slice(M, BigInt(' + startExpr + '), BigInt(' + startExpr + ') + 1n))',
  ]
  for (let k = 7; k >= 0; k--) t.push('            const ' + name(k) + ' = ' + expr(k))
  bits.forEach((bit, j) => {
    if (!['low', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7'].includes(bit)) throw new Error('bitLoop: unknown bit ' + bit)
    t.push('            const s' + j + ' = pqSig[b * 8 + ' + j + ']')
    t.push("            assert(len(s" + j + ") == 32n, 'pqSig element 32 bytes')")
    t.push("            assert(sha256(s" + j + ") == (" + bit + " == 0n ? pqPk[16 * b + " + 2 * j + "] : pqPk[16 * b + " + (2 * j + 1) + "]), 'Lamport preimage mismatch')")
  })
  t.push('        }', '')
  return t.join(String.fromCharCode(10))
}

function parseArgs(argv) {
  const out = { sabotage: null, alt: null }
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--sabotage') { out.sabotage = argv[++i]; continue }
    if (argv[i] === '--alt') { out.alt = argv[++i]; continue }
    throw new Error('unknown argument ' + argv[i])
  }
  if (out.sabotage != null && out.alt != null) throw new Error('--sabotage and --alt are exclusive')
  if (out.sabotage != null && !SABOTAGE[out.sabotage]) throw new Error('unknown sabotage id ' + out.sabotage)
  if (out.alt != null && !ALT[out.alt]) throw new Error('unknown alt id ' + out.alt)
  return out
}

function compileOne(srcDir, outDir) {
  // tsconfig lives inside vault/qps2 (never in vault/): extends the vault compiler options only.
  const cfgPath = path.join(Q2, 'tsconfig.scryptTS.json')
  const cfg = {
    extends: '../tsconfig.json',
    include: [path.relative(Q2, srcDir).replace(/\\/g, '/') + '/**/*.ts'],
    compilerOptions: { noEmit: true, experimentalDecorators: true, target: 'ESNext', esModuleInterop: true, plugins: [], rootDir: srcDir },
  }
  fs.writeFileSync(cfgPath, JSON.stringify(cfg, null, 2))
  let scrypts = []
  try {
    const parsed = ts.getParsedCommandLineOfConfigFile(cfgPath, {}, {
      ...ts.sys, onUnRecoverableConfigFileDiagnostic: d => console.error('cfg:', ts.flattenDiagnosticMessageText(d.messageText, '\n')),
    })
    if (!parsed) throw new Error('cannot parse tsconfig')
    const program = ts.createProgram(parsed.fileNames, parsed.options)
    const typeErrors = ts.getPreEmitDiagnostics(program).filter(d => d.category === ts.DiagnosticCategory.Error)
    if (typeErrors.length) {
      throw new Error('typescript errors: ' + typeErrors.slice(0, 5).map(d => ts.flattenDiagnosticMessageText(d.messageText, ' ')).join(' || '))
    }
    transformProgram(program, ts.createCompilerHost(parsed.options), { outDir: path.relative(Q2, outDir).replace(/\\/g, '/') }, { ts })
    const walk = (d, acc) => {
      for (const e of fs.readdirSync(d, { withFileTypes: true })) {
        const fp = path.join(d, e.name)
        // variant outputs live under artifacts/<sabotage|alt>/<name>/ and must not be picked up by the release compile
        if (e.isDirectory()) { if (e.name !== 'sabotage' && e.name !== 'alt') walk(fp, acc) }
        else if (e.name.endsWith('.scrypt')) acc.push(fp)
      }
      return acc
    }
    scrypts = walk(outDir, [])
  } finally {
    fs.rmSync(cfgPath, { force: true })
  }
  if (scrypts.length !== 1) throw new Error('expected exactly one .scrypt, got ' + scrypts.map(f => path.relative(Q2, f)).join(', '))
  const full = scrypts[0]
  const base = path.basename(full, '.scrypt')
  const tj = path.join(outDir, base + '.transformer.json')
  if (fs.existsSync(tj)) {
    const t = JSON.parse(fs.readFileSync(tj, 'utf8'))
    if (!t.success) throw new Error('TRANSPILE FAIL ' + JSON.stringify(t.errors).slice(0, 1200))
  }
  // the transpiler's index (scrypt.index.json) lands in vault/qps2/: a build by-product, not a deliverable
  fs.rmSync(path.join(Q2, 'scrypt.index.json'), { force: true })
  let res
  try {
    res = S.compileContract(full, { out: outDir, artifact: true, optimize: true, asm: true })
  } catch (e) {
    throw new Error('COMPILE THROW ' + String(e && e.message ? e.message : e).slice(0, 1500))
  }
  if (res.errors && res.errors.length) throw new Error('COMPILE FAIL ' + JSON.stringify(res.errors).slice(0, 2000))
  // readable listing of the compiled script (one opcode per line); not loaded at run time
  if (typeof res.asm === 'string' && res.asm.length) fs.writeFileSync(path.join(outDir, base + '.asm'), res.asm)
  const artPath = path.join(outDir, base + '.json')
  return JSON.parse(fs.readFileSync(artPath, 'utf8'))
}

function main() {
  const args = parseArgs(process.argv.slice(2))
  const t0 = Date.now()
  let art
  if (!args.sabotage && !args.alt) {
    art = compileOne(path.join(Q2, 'src'), path.join(Q2, 'artifacts'))
  } else {
    // a variant source: `find` must occur exactly once in src/qps2box.ts; that line is replaced by
    // `replacement`, or with `end` the whole block up to the marker line is
    const s = args.sabotage ? SABOTAGE[args.sabotage] : ALT[args.alt]
    const name = args.sabotage || args.alt
    const src = fs.readFileSync(path.join(Q2, 'src', 'qps2box.ts'), 'utf8')
    const n = src.split(s.find).length - 1
    if (n !== 1) throw new Error(`variant ${name}: anchor occurs ${n} times in src/qps2box.ts (need exactly 1)`)
    let variant
    if (s.end) {
      const LF = String.fromCharCode(10)
      const lines = src.split(LF)
      const i = lines.findIndex(l => l.includes(s.find)), j = lines.findIndex(l => l.includes(s.end))
      if (i < 0 || j < 0 || j <= i || lines.slice(j + 1).some(l => l.includes(s.end))) throw new Error(`variant ${name}: bad block markers`)
      variant = lines.slice(0, i).concat(s.replacement.split(LF).slice(0, -1), lines.slice(j)).join(LF)
    } else {
      variant = src.replace(s.find, s.replacement)
    }
    const kind = args.sabotage ? 'sabotage' : 'alt'
    const variantRoot = path.join(Q2, '.variants', name)
    fs.rmSync(variantRoot, { recursive: true, force: true })
    fs.mkdirSync(path.join(variantRoot, 'src'), { recursive: true })
    fs.writeFileSync(path.join(variantRoot, 'src', 'qps2box.ts'), variant)
    art = compileOne(path.join(variantRoot, 'src'), path.join(Q2, 'artifacts', kind, name))
    fs.rmSync(variantRoot, { recursive: true, force: true })
    try { fs.rmdirSync(path.join(Q2, '.variants')) } catch (e) { /* another variant's sources are still being built */ }
  }
  const kind = args.sabotage ? 'sabotage' : args.alt ? 'alt' : ''
  const outDir = kind ? path.join('artifacts', kind, args.sabotage || args.alt) : 'artifacts'
  const ver = p => JSON.parse(fs.readFileSync(path.join(NM, p, 'package.json'), 'utf8')).version
  console.log([
    'COMPILE', kind ? 'OK ' + kind + '=' + (args.sabotage || args.alt) : 'OK',
    '-> qps2/' + outDir.split(path.sep).join('/') + '/qps2box.json',
    'templateBytes', art.hex.replace(/<[^>]+>/g, '00').length / 2, 'placeholders', (art.hex.match(/<[^>]+>/g) || []).length,
    'compiler', art.compilerVersion,
    'ts', ts.version, 'scryptlib', ver('scryptlib'), 'scrypt-ts', ver('scrypt-ts'), 'transpiler', ver('scrypt-ts-transpiler'),
    'abi', art.abi.map(a => a.name).join(','),
    'netCalls', netCalls, 'ms', Date.now() - t0,
  ].join(' '))
  return 0
}

process.exit(main())
