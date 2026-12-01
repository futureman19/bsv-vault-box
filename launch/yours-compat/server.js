'use strict';
// Local-only harness for the live Yours Wallet no-send compatibility session.
//
// What it does: serves the harness page and the compiled adapter bundle on 127.0.0.1,
// binds synthetic prepared requests to the keys the REAL installed extension reports,
// verifies every returned signature twice (adapter/bsv ECDSA, then an independent
// @bsv/sdk ProtoWallet verifier constructed from the public key only) and writes
// evidence JSON. If a disposable seed file is supplied, it also re-derives the expected
// identity and BRC-42 keys from that seed and compares them with what the wallet reported.
//
// What it never does: outbound HTTP, wallet funding, createAction/signAction, broadcast.
const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { requestHash, verifyResponse, keyArgs } = require('../wallet-transport/adapter');
const { bsv } = require('../../vault/node_modules/scryptlib'); // same library the adapter and fixture use
const sdk = require('../wallet-transport/node_modules/@bsv/sdk');

const PUB = /^(02|03)[0-9a-f]{64}$/;
// Yours Wallet src/utils/constants.ts DEFAULT_IDENTITY_PATH at pinned revision ccdd6f4.
const YOURS_IDENTITY_PATH = "m/0'/236'/0'/0/0";
const ACTIONS = ['Reserve', 'Open', 'Withdraw'];
const REQUEST_TTL_MS = 180000;

const sha = x => crypto.createHash('sha256').update(x).digest('hex');
// Same canonical serializer the adapter uses for the signed envelope (adapter.js line 27).
const canonical = x => Array.isArray(x) ? '[' + x.map(canonical).join(',') + ']' : (x && typeof x === 'object') ? '{' + Object.keys(x).sort().map(k => JSON.stringify(k) + ':' + canonical(x[k])).join(',') + '}' : JSON.stringify(x);

function syntheticSpend(network, signingKey, tag) {
  const chain = network === 'mainnet' ? bsv.Networks.mainnet : bsv.Networks.testnet;
  const script = bsv.Script.buildPublicKeyHashOut(bsv.PublicKey.fromString(signingKey).toAddress(chain));
  // Synthetic, never-mined root: its 64-hex id is only a commitment inside the request.
  const rootId = sha('boxsv live compat synthetic root ' + tag);
  const parent = new bsv.Transaction()
    .addInput(new bsv.Transaction.Input({ prevTxId: rootId, outputIndex: 0, script: '', output: new bsv.Transaction.Output({ script: bsv.Script.empty(), satoshis: 1000 }) }))
    .addOutput(new bsv.Transaction.Output({ script, satoshis: 1000 }));
  const tx = new bsv.Transaction()
    .addInput(new bsv.Transaction.Input({ prevTxId: parent.id, outputIndex: 0, script: '', output: parent.outputs[0] }))
    .addOutput(new bsv.Transaction.Output({ script, satoshis: 900 }));
  // Same digest adapter.validate() computes: ALL|FORKID over input 0 with its parent output, big-endian.
  const digest = Buffer.from(bsv.Transaction.sighash.sighash(tx, 0x41, 0, parent.outputs[0].script, new bsv.crypto.BN(1000))).reverse();
  return { parent, tx, digest, outputScript: script.toHex() };
}

function preparedRequest(action, network, identityKey, signingKey) {
  const tag = crypto.randomBytes(8).toString('hex');
  const base = { version: 1, id: 'live-' + action.toLowerCase() + '-' + tag, expiresAt: Date.now() + REQUEST_TTL_MS, network, identityKey, signingKey, action };
  const binding = { manifestSha256: sha('boxsv live compat manifest ' + tag), designId: 'iceland', metadataSha256: sha('boxsv live compat metadata ' + tag), buyerPubkey: signingKey };
  if (action === 'Reserve') {
    return { request: { ...base, binding: { ...binding, origin: sha('boxsv live compat origin ' + tag) + '_0' } }, digest: null };
  }
  const { parent, tx, digest, outputScript } = syntheticSpend(network, signingKey, tag);
  return {
    request: { ...base, binding: { ...binding, origin: parent.id + '_0' }, transaction: { raw: tx.uncheckedSerialize(), parents: [parent.uncheckedSerialize()], inputIndex: 0 }, intent: { outputs: [{ script: outputScript, satoshis: 900 }], maxFee: 100 } },
    digest,
  };
}

// Independent from the extension: re-derive what Yours Wallet should report from the disposable seed.
async function independentDerivation(mnemonic, network) {
  const identity = sdk.HD.fromSeed(sdk.Mnemonic.fromString(mnemonic).toSeed()).derive(YOURS_IDENTITY_PATH).privKey;
  const proto = new sdk.ProtoWallet(identity);
  const identityKey = (await proto.getPublicKey({ identityKey: true })).publicKey;
  const signingKey = (await proto.getPublicKey({ ...keyArgs(network), forSelf: true })).publicKey;
  return { identityKey, signingKey };
}

// Independent from the adapter's bsv path: @bsv/sdk ECDSA over the SHA-256 digest with the
// reported derived public key only (no private key, no derivation, no ProtoWallet involved).
function sdkVerify(network, signingKey, digest, request, response) {
  const key = sdk.PublicKey.fromString(signingKey);
  const check = (hashHex, derHex) => { try { return sdk.ECDSA.verify(new sdk.BigNumber(hashHex, 16), sdk.Signature.fromDER(derHex, 'hex'), key) === true; } catch (e) { out.errors = out.errors || []; out.errors.push(String(e && e.message || e)); return false; } };
  const out = { verifier: '@bsv/sdk ' + sdkVersion + ' ECDSA.verify(SHA-256 digest, DER, reported derived public key)', keyArgs: keyArgs(network) };
  if (digest) {
    out.transactionSignatureValid = check(digest.toString('hex'), response.transactionSignature.slice(0, -2));
  }
  const envelope = { version: 1, kind: 'VERIFIED_SIGNATURES_NOT_SENT', requestHash: requestHash(request), network: request.network, identityKey: request.identityKey, signingKey: request.signingKey, transactionSignature: response.transactionSignature };
  const envelopeHash = sdk.Utils.toHex(sdk.Hash.sha256(Array.from(Buffer.from(canonical(envelope)))));
  out.envelopeSha256 = envelopeHash;
  out.envelopeSignatureValid = check(envelopeHash, response.signature);
  return out;
}

const sdkVersion = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'wallet-transport', 'node_modules', '@bsv', 'sdk', 'package.json'), 'utf8')).version;

function parseArgs(argv) {
  const out = { port: 8792 };
  for (let i = 2; i < argv.length; i += 2) {
    const k = argv[i].replace(/^--/, '');
    out[k] = argv[i + 1];
    if (k === 'port') out[k] = Number(argv[i + 1]);
  }
  if (!out.evidence) throw Error('--evidence <dir> required');
  return out;
}

function main() {
  const args = parseArgs(process.argv);
  const evidence = path.resolve(args.evidence);
  fs.mkdirSync(evidence, { recursive: true });
  const session = { startedAt: new Date().toISOString(), origin: 'http://127.0.0.1:' + args.port, providerCalls: [], enroll: null, results: [], status: 'waiting-for-enroll' };
  const save = () => fs.writeFileSync(path.join(evidence, 'session.json'), JSON.stringify(session, null, 2));
  save();

  const adapterBundle = fs.readFileSync(path.join(__dirname, '..', 'wallet-transport', 'browser', 'adapter.js'));
  const adapterInfo = { bytes: adapterBundle.length, sha256: sha(adapterBundle) };

  const json = (res, code, body) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store' }); res.end(JSON.stringify(body)); };
  const readBody = req => new Promise((resolve, reject) => { let data = ''; req.on('data', c => { data += c; if (data.length > 2e6) reject(Error('BODY_TOO_LARGE')); }); req.on('end', () => { try { resolve(JSON.parse(data || '{}')); } catch (e) { reject(Error('BAD_JSON')); } }); req.on('error', reject); });

  const server = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://127.0.0.1');
      if (req.method === 'GET' && url.pathname === '/') {
        res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' });
        return res.end(fs.readFileSync(path.join(__dirname, 'index.html')));
      }
      if (req.method === 'GET' && url.pathname === '/adapter.js') {
        res.writeHead(200, { 'content-type': 'application/javascript; charset=utf-8', 'cache-control': 'no-store' });
        return res.end(adapterBundle);
      }
      if (req.method === 'GET' && url.pathname === '/manifest.json') {
        return json(res, 200, { name: 'BoxSV live Yours compatibility harness (no-send)', short_name: 'BoxSV compat', start_url: '/', display: 'standalone', background_color: '#0b0e14', theme_color: '#0b0e14', icons: [] });
      }
      if (req.method === 'GET' && url.pathname === '/api/session') return json(res, 200, session);
      if (req.method === 'POST' && url.pathname === '/api/log') {
        const body = await readBody(req);
        session.providerCalls.push({ at: new Date().toISOString(), ...body });
        save();
        return json(res, 200, { ok: true });
      }
      if (req.method === 'POST' && url.pathname === '/api/enroll') {
        const body = await readBody(req);
        const { network, identityKey, signingKey } = body;
        if (!['mainnet', 'testnet'].includes(network)) return json(res, 400, { error: 'NETWORK' });
        if (typeof identityKey !== 'string' || !PUB.test(identityKey)) return json(res, 400, { error: 'IDENTITY_KEY' });
        if (typeof signingKey !== 'string' || !PUB.test(signingKey)) return json(res, 400, { error: 'SIGNING_KEY' });
        if (identityKey === signingKey) return json(res, 400, { error: 'DERIVED_KEY_EQUALS_IDENTITY' });
        let derivation = null;
        if (args['seed-file'] && fs.existsSync(args['seed-file'])) {
          const seed = JSON.parse(fs.readFileSync(args['seed-file'], 'utf8'));
          const expected = await independentDerivation(seed.mnemonic, network);
          derivation = { method: 'Mnemonic.toSeed → HD.fromSeed → ' + YOURS_IDENTITY_PATH + ' → ProtoWallet BRC-42 ' + JSON.stringify(keyArgs(network)), expectedIdentityKey: expected.identityKey, expectedSigningKey: expected.signingKey, identityMatches: expected.identityKey === identityKey, signingKeyMatches: expected.signingKey === signingKey };
        }
        const policy = { network, identityKey, signingKey, allowSigning: true };
        const requests = ACTIONS.map(action => { const p = preparedRequest(action, network, identityKey, signingKey); return { action, request: p.request, expectedRequestHash: requestHash(p.request), digestHex: p.digest ? p.digest.toString('hex') : null }; });
        session.enroll = { at: new Date().toISOString(), reported: body, policy: { ...policy, allowSigning: undefined }, independentDerivation: derivation, requests: requests.map(r => ({ action: r.action, id: r.request.id, requestHash: r.expectedRequestHash, digestHex: r.digestHex, transactionSignatureRequested: r.action !== 'Reserve' })) };
        session.status = 'enrolled';
        save();
        return json(res, 200, { policy, requests, independentDerivation: derivation });
      }
      if (req.method === 'POST' && url.pathname === '/api/result') {
        const body = await readBody(req);
        const { action, request, response } = body;
        const enrolled = session.enroll;
        const prepared = enrolled && enrolled.requests.find(r => r.action === action);
        if (!prepared || !request || !response) return json(res, 400, { error: 'SHAPE' });
        if (requestHash(request) !== prepared.requestHash) return json(res, 400, { error: 'REQUEST_HASH_MISMATCH' });
        const policy = { network: enrolled.reported.network, identityKey: enrolled.reported.identityKey, signingKey: enrolled.reported.signingKey };
        let adapterVerified = false, adapterError = null;
        try { adapterVerified = verifyResponse(request, response, policy) === true; } catch (e) { adapterError = e.message; }
        let sdkResult = null, sdkError = null;
        if (adapterVerified) {
          try { sdkResult = await sdkVerify(policy.network, policy.signingKey, prepared.digestHex ? Buffer.from(prepared.digestHex, 'hex') : null, request, response); } catch (e) { sdkError = e.message; }
        }
        const allVerified = adapterVerified && !!sdkResult && (prepared.digestHex ? sdkResult.transactionSignatureValid === true : true) && sdkResult.envelopeSignatureValid === true;
        const record = { action, at: new Date().toISOString(), requestHash: prepared.requestHash, adapterVerified, adapterError, sdk: sdkResult, sdkError, allVerified, transactionSignature: response.transactionSignature, envelopeSignature: response.signature, sendAttempted: false, broadcast: false };
        session.results.push(record);
        session.status = session.results.length === ACTIONS.length ? 'all-results-received' : session.status;
        save();
        return json(res, allVerified ? 200 : 409, { ...record, evidence: 'session.json' });
      }
      json(res, 404, { error: 'NOT_FOUND' });
    } catch (e) {
      json(res, 500, { error: String(e && e.message || e) });
    }
  });
  server.listen(args.port, '127.0.0.1', () => {
    process.stdout.write(JSON.stringify({ listening: 'http://127.0.0.1:' + args.port, evidence, adapter: adapterInfo, sdk: sdkVersion, actions: ACTIONS }) + '\n');
  });
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
  process.on('SIGINT', () => server.close(() => process.exit(0)));
}

if (require.main === module) main();
module.exports = { preparedRequest, syntheticSpend, independentDerivation, sdkVerify, canonical, YOURS_IDENTITY_PATH, ACTIONS };
