'use strict'
// VAULT-0004 — BoxSV #42, design/issue42/G2.md slice 5 (the Classic `upgrade` transition): COMPILER.
// LOCAL ONLY. Same route as vault/qps2/compile.js: drive scrypt-ts-transpiler.transformProgram
// programmatically (plain tsc is not ts-patch'ed and would ignore the plugin), then
// scryptlib.compileContract on the emitted .scrypt with the native scryptc
// (node_modules/scryptlib/compiler/scryptc/win32/scryptc.exe).
//
// It compiles ONE source, vault/src/contracts/vault-classic.ts, and writes only inside vault/classic/.
// It never runs `npm run compile` (scrypt-cli), which would rewrite vault/artifacts/vault.json — the
// deployed VAULT-0001 artifact. No network: every socket connect is refused.
//
//   node compile.js                    -> artifacts/vault-classic.json (+ the transpiled .scrypt listing)
//   node compile.js --sabotage <id>    -> artifacts/sabotage/<id>/vault-classic.json  (one named check
//                                        reverted; used by vectors.js to prove that each negative is
//                                        caught by THAT check and nothing else)
const path = require('path')
const fs = require('fs')
const CL = __dirname
const VAULT = path.resolve(CL, '..')
process.chdir(CL)

let netCalls = 0
require('net').Socket.prototype.connect = function () {
  netCalls++
  throw new Error('network disabled: classic/compile.js is offline')
}

const NM = path.join(VAULT, 'node_modules')
const ts = require(path.join(NM, 'typescript'))
const S = require(path.join(NM, 'scryptlib'))
const transformProgram = require(path.join(NM, 'scrypt-ts-transpiler')).default

const SRC_NAME = 'vault-classic.ts'
const SRC = path.join(VAULT, 'src', 'contracts', SRC_NAME)

// ---- sabotage variants ------------------------------------------------------------------------------------------------
// Each entry names ONE assert of src by its message and the public method it sits in (`in`), and what
// replaces it:
//   rule     (default): the assert is deleted. The compiled variant is then the release script minus one
//            run of chunks, which is how vectors.js locates the check (lib.js removedChecks).
//   outputs: the trailing hashOutputs assert of a method is replaced by a tautology, so the outputs are
//            no longer constrained (the last statement of a method cannot simply be deleted).
//   sig:     the owner-signature assert is replaced by a length check: any non-empty signature is then
//            accepted (the signature must still be consumed, so this is not a pure deletion).
const METHODS = ['transfer', 'open', 'upgrade']
const SABOTAGE = {
  // ---- upgrade: state of the Classic box ----
  'upgrade-boxstate': { in: 'upgrade', msg: 'invalid boxState byte', why: 'drop boxState in {SEALED, OPENED} on upgrade (a constructed unknown phase is then upgraded)' },
  'upgrade-sealno-min': { in: 'upgrade', msg: 'upgrade: a Classic box has sealNo >= 1', why: 'drop sealNo >= 1 on upgrade (a QPS2 Box no valid transition can produce)' },
  'upgrade-contentref': { in: 'upgrade', msg: 'upgrade: a Classic box has a content commitment', why: 'drop contentRef != 0 on upgrade' },
  // ---- upgrade: witness and script shape ----
  'qps-owner-nonzero': { in: 'upgrade', msg: 'upgrade: the QPS2 owner key ID must be non-zero', why: 'drop qpsOwner != 0 (the Box would be owned by the zero key ID: nobody could ever spend it)' },
  'qps-script-length': { in: 'upgrade', msg: 'upgrade: QPS2 script length', why: 'drop the script length rule' },
  // ---- upgrade: identity literals and the official-Box rule ----
  'qps-issuer': { in: 'upgrade', msg: 'upgrade: QPS2 issuerId literal', why: 'drop issuerId literal == this.issuerId' },
  'qps-collection': { in: 'upgrade', msg: 'upgrade: QPS2 collectionId literal', why: 'drop collectionId literal == this.collectionId' },
  'qps-boxid': { in: 'upgrade', msg: 'upgrade: QPS2 boxId literal', why: 'drop boxId literal == this.boxId (the Box would be upgraded under another identity)' },
  'qps-genesis-zero': { in: 'upgrade', msg: 'upgrade: QPS2 genesis literals must be canonical zero', why: 'drop the canonical-zero genesis rule (the official-Box rule of G2.md section 7)' },
  // ---- upgrade: template pin ----
  'qps-template-hash': { in: 'upgrade', msg: 'upgrade: QPS2 template hash', why: 'drop the template hash (any QPS2-shaped script with the right identity literals and tail is then accepted)' },
  // ---- upgrade: carried state ----
  'qps-owner-phase': { in: 'upgrade', msg: 'upgrade: QPS2 owner key ID and phase', why: 'drop owner key ID == qpsOwner and the phase mapping' },
  'qps-sealno': { in: 'upgrade', msg: 'upgrade: sealNo must be carried', why: 'drop sealNo carried' },
  'qps-gen-zero': { in: 'upgrade', msg: 'upgrade: QPS2 gen must be 0', why: 'drop gen == 0 in the QPS2 tail' },
  'qps-contentref': { in: 'upgrade', msg: 'upgrade: contentRef must be carried', why: 'drop contentRef carried' },
  'qps-tail-canonical': { in: 'upgrade', msg: 'upgrade: QPS2 Box must be unlisted and the state tail canonical', why: 'drop price 0 / sellerHash 0 / state length / version of the QPS2 tail' },
  // ---- owner signature, per method ----
  'sig-transfer': { in: 'transfer', msg: 'owner signature required', kind: 'sig', why: 'transfer: any non-empty signature accepted' },
  'sig-open': { in: 'open', msg: 'owner signature required', kind: 'sig', why: 'open: any non-empty signature accepted' },
  'sig-upgrade': { in: 'upgrade', msg: 'owner signature required', kind: 'sig', why: 'upgrade: any non-empty signature accepted (no owner signature needed)' },
  // ---- outputs rebuild, per method ----
  'outputs-transfer': { in: 'transfer', msg: 'hashOutputs mismatch', kind: 'outputs', why: 'transfer: outputs no longer constrained' },
  'outputs-open': { in: 'open', msg: 'hashOutputs mismatch', kind: 'outputs', why: 'open: outputs no longer constrained' },
  'outputs-upgrade': { in: 'upgrade', msg: 'hashOutputs mismatch', kind: 'outputs', why: 'upgrade: outputs no longer constrained (two QPS2 outputs, value not preserved)' },
  // ---- VAULT-0001 state machine ----
  'open-phase': { in: 'open', msg: 'only a sealed box can be opened', why: 'drop boxState == SEALED on open (open twice)' },
  'transfer-boxstate': { in: 'transfer', msg: 'invalid boxState byte', why: 'drop boxState in {SEALED, OPENED} on transfer' },
}
for (const [id, s] of Object.entries(SABOTAGE)) if (!METHODS.includes(s.in)) throw new Error('sabotage ' + id + ': unknown method ' + s.in)

function parseArgs(argv) {
  const out = { sabotage: null }
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--sabotage') { out.sabotage = argv[++i]; continue }
    throw new Error('unknown argument ' + argv[i])
  }
  if (out.sabotage != null && !SABOTAGE[out.sabotage]) throw new Error('unknown sabotage id ' + out.sabotage)
  return out
}

// Replace the ONE assert whose message is `msg` inside public method `method` of the contract source.
// Returns the variant source. The assert may span several lines (the formatter wraps it); it is replaced
// whole, from the start of its line to the end of the line its closing parenthesis is on.
function replaceAssert(src, method, msg, replacement) {
  const LF = String.fromCharCode(10)
  const at = src.indexOf('public ' + method + '(')
  if (at < 0) throw new Error('method ' + method + ' not found')
  const next = METHODS.map(m => src.indexOf('public ' + m + '(', at + 1)).filter(i => i > 0)
  const end = next.length ? Math.min(...next) : src.length
  const body = src.slice(at, end)
  const needle = "'" + msg + "'"
  const hits = body.split(needle).length - 1
  if (hits !== 1) throw new Error(`message ${needle} occurs ${hits} times in ${method} (need exactly 1)`)
  const msgAt = body.indexOf(needle)
  const open = body.lastIndexOf('assert(', msgAt)
  if (open < 0) throw new Error('assert( not found before ' + needle)
  // the matching closing parenthesis, skipping string literals
  let depth = 0, i = open, quote = null
  for (; i < body.length; i++) {
    const ch = body[i]
    if (quote) { if (ch === '\\') { i++; continue } if (ch === quote) quote = null; continue }
    if (ch === "'" || ch === '"') { quote = ch; continue }
    if (ch === '(') depth++
    else if (ch === ')') { depth--; if (depth === 0) break }
  }
  if (depth !== 0) throw new Error('unbalanced assert for ' + needle)
  const lineStart = body.lastIndexOf(LF, open) + 1
  let lineEnd = body.indexOf(LF, i)
  if (lineEnd < 0) lineEnd = body.length
  if (body.slice(i + 1, lineEnd).trim() !== '') throw new Error('unexpected text after the assert of ' + needle)
  const indent = body.slice(lineStart, open)
  if (indent.trim() !== '') throw new Error('the assert of ' + needle + ' is not at the start of its line')
  const text = replacement ? indent + replacement : indent + '// sabotaged: ' + msg
  return src.slice(0, at) + body.slice(0, lineStart) + text + body.slice(lineEnd) + src.slice(end)
}

function compileOne(srcDir, include, outDir) {
  // tsconfig lives inside vault/classic (never in vault/): extends the vault compiler options only.
  // `include` names exactly ONE file: the release source next to VAULT-0001 in vault/src/contracts, or a
  // variant's copy under vault/classic/.variants/<id>/src.
  const cfgPath = path.join(CL, 'tsconfig.scryptTS.json')
  const cfg = {
    extends: '../tsconfig.json',
    include: [path.relative(CL, include).replace(/\\/g, '/')],
    compilerOptions: { noEmit: true, experimentalDecorators: true, target: 'ESNext', esModuleInterop: true, plugins: [], rootDir: srcDir },
  }
  fs.writeFileSync(cfgPath, JSON.stringify(cfg, null, 2))
  let scrypts = []
  try {
    const parsed = ts.getParsedCommandLineOfConfigFile(cfgPath, {}, {
      ...ts.sys, onUnRecoverableConfigFileDiagnostic: d => console.error('cfg:', ts.flattenDiagnosticMessageText(d.messageText, '\n')),
    })
    if (!parsed) throw new Error('cannot parse tsconfig')
    if (parsed.fileNames.length !== 1) throw new Error('expected exactly one source file, got ' + parsed.fileNames.join(', '))
    const program = ts.createProgram(parsed.fileNames, parsed.options)
    const typeErrors = ts.getPreEmitDiagnostics(program).filter(d => d.category === ts.DiagnosticCategory.Error)
    if (typeErrors.length) {
      throw new Error('typescript errors: ' + typeErrors.slice(0, 5).map(d => ts.flattenDiagnosticMessageText(d.messageText, ' ')).join(' || '))
    }
    transformProgram(program, ts.createCompilerHost(parsed.options), { outDir: path.relative(CL, outDir).replace(/\\/g, '/') }, { ts })
    const walk = (d, acc) => {
      for (const e of fs.readdirSync(d, { withFileTypes: true })) {
        const fp = path.join(d, e.name)
        // variant outputs live under artifacts/sabotage/<name>/ and must not be picked up by the release compile
        if (e.isDirectory()) { if (e.name !== 'sabotage') walk(fp, acc) }
        else if (e.name.endsWith('.scrypt')) acc.push(fp)
      }
      return acc
    }
    scrypts = walk(outDir, [])
  } finally {
    fs.rmSync(cfgPath, { force: true })
  }
  if (scrypts.length !== 1) throw new Error('expected exactly one .scrypt, got ' + scrypts.map(f => path.relative(CL, f)).join(', '))
  const full = scrypts[0]
  const base = path.basename(full, '.scrypt')
  const tj = path.join(outDir, base + '.transformer.json')
  if (fs.existsSync(tj)) {
    const t = JSON.parse(fs.readFileSync(tj, 'utf8'))
    if (!t.success) throw new Error('TRANSPILE FAIL ' + JSON.stringify(t.errors).slice(0, 1200))
  }
  // the transpiler's index (scrypt.index.json) lands in vault/classic/: a build by-product, not a deliverable
  fs.rmSync(path.join(CL, 'scrypt.index.json'), { force: true })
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
  if (!args.sabotage) {
    // rootDir is vault/src/contracts (the directory the transpiler resolves against), the compiled
    // file is vault-classic.ts ONLY: vault.ts (VAULT-0001) is never compiled here
    art = compileOne(path.join(VAULT, 'src', 'contracts'), SRC, path.join(CL, 'artifacts'))
  } else {
    const s = SABOTAGE[args.sabotage]
    const src = fs.readFileSync(SRC, 'utf8')
    const kind = s.kind || 'rule'
    const replacement = kind === 'outputs' ? "assert(this.ctx.hashOutputs == this.ctx.hashOutputs, 'sabotaged: outputs rebuild removed')"
      : kind === 'sig' ? "assert(len(sig) > 0n, 'sabotaged: owner signature not verified')" : null
    const variant = replaceAssert(src, s.in, s.msg, replacement)
    if (variant === src) throw new Error('variant ' + args.sabotage + ': nothing replaced')
    const variantRoot = path.join(CL, '.variants', args.sabotage)
    fs.rmSync(variantRoot, { recursive: true, force: true })
    fs.mkdirSync(path.join(variantRoot, 'src'), { recursive: true })
    fs.writeFileSync(path.join(variantRoot, 'src', SRC_NAME), variant)
    const variantSrc = variantRoot + path.sep + 'src'
    art = compileOne(variantSrc, path.join(variantSrc, '**', '*.ts'), path.join(CL, 'artifacts', 'sabotage', args.sabotage))
    fs.rmSync(variantRoot, { recursive: true, force: true })
    try { fs.rmdirSync(path.join(CL, '.variants')) } catch (e) { /* another variant's sources are still being built */ }
  }
  const outDir = args.sabotage ? path.join('artifacts', 'sabotage', args.sabotage) : 'artifacts'
  const ver = p => JSON.parse(fs.readFileSync(path.join(NM, p, 'package.json'), 'utf8')).version
  console.log([
    'COMPILE', args.sabotage ? 'OK sabotage=' + args.sabotage : 'OK',
    '-> classic/' + outDir.split(path.sep).join('/') + '/' + path.basename(SRC_NAME, '.ts') + '.json',
    'templateBytes', art.hex.replace(/<[^>]+>/g, '00').length / 2, 'placeholders', (art.hex.match(/<[^>]+>/g) || []).length,
    'compiler', art.compilerVersion,
    'ts', ts.version, 'scryptlib', ver('scryptlib'), 'scrypt-ts', ver('scrypt-ts'), 'transpiler', ver('scrypt-ts-transpiler'),
    'abi', art.abi.map(a => a.name).join(','),
    'netCalls', netCalls, 'ms', Date.now() - t0,
  ].join(' '))
  return 0
}

if (require.main === module) process.exit(main())

module.exports = { SABOTAGE, METHODS }
