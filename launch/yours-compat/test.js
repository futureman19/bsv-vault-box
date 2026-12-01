'use strict';
// Offline tests for the live-compat harness helpers. No browser, no extension, no network:
// a ProtoWallet plays the wallet so the prepared requests, adapter round trip, adapter
// verification and the independent @bsv/sdk verifier are all exercised against each other.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const sdk = require('../wallet-transport/node_modules/@bsv/sdk');
const { WalletTransport, verifyResponse, requestHash } = require('../wallet-transport/adapter');
const H = require('./server');

// Public, never-funded test mnemonic (BIP-39 'legal winner …' vector). Not the disposable wallet.
const MNEMONIC = 'legal winner thank year wave sausage worth useful legal winner thank yellow';
const EXPECTED = { identityKey: '037d21f09e14c6b2ae111afeca90725ac7a441d1b4523757d2fc24b818723617d3', signingKey: '03a522a1257b29815785442142de17c152137c74d34d55d973418e4a566852a361' };

async function playingWallet() {
  const identity = sdk.HD.fromSeed(sdk.Mnemonic.fromString(MNEMONIC).toSeed()).derive(H.YOURS_IDENTITY_PATH).privKey;
  const wallet = new sdk.ProtoWallet(identity);
  const provider = {
    waitForAuthentication: async () => ({ authenticated: true }),
    isAuthenticated: async () => ({ authenticated: true }),
    getNetwork: async () => ({ network: 'mainnet' }),
    getPublicKey: args => wallet.getPublicKey(args),
    createSignature: args => wallet.createSignature(args),
  };
  return provider;
}

test('independent derivation reproduces Yours identity + BRC-42 owner key for a known mnemonic', async () => {
  const d = await H.independentDerivation(MNEMONIC, 'mainnet');
  assert.equal(d.identityKey, EXPECTED.identityKey);
  assert.equal(d.signingKey, EXPECTED.signingKey);
  assert.notEqual(d.identityKey, d.signingKey);
});

for (const action of H.ACTIONS) {
  test(`prepared ${action} request round-trips through the adapter and both verifiers`, async () => {
    const provider = await playingWallet();
    const { identityKey, signingKey } = await H.independentDerivation(MNEMONIC, 'mainnet');
    const policy = { network: 'mainnet', identityKey, signingKey, allowSigning: true };
    const { request, digest } = H.preparedRequest(action, 'mainnet', identityKey, signingKey);
    const expectedRequestHash = requestHash(request);
    assert.equal(request.version, 1);
    assert.equal(request.action, action);
    assert.equal(request.network, 'mainnet');
    assert.ok(request.expiresAt > Date.now() && request.expiresAt <= Date.now() + 300000);
    const adapter = new WalletTransport(provider, { ...policy, timeoutMs: 20000 });
    const response = await adapter.request(request, { expectedRequestHash });
    assert.equal(verifyResponse(request, response, policy), true, 'adapter/page verifier');
    const sdk = H.sdkVerify('mainnet', signingKey, digest, request, response);
    assert.equal(sdk.envelopeSignatureValid, true);
    if (action === 'Reserve') {
      assert.equal(response.transactionSignature, null);
      assert.equal(digest, null);
    } else {
      assert.equal(sdk.transactionSignatureValid, true, 'independent verifier over hashToDirectlySign digest');
      assert.ok(response.transactionSignature.endsWith('41'));
    }
    assert.throws(() => adapter.send('00'), /SEND_DISABLED/);
  });
}

test('tampered signatures fail the adapter verifier and the independent verifier', async () => {
  const provider = await playingWallet();
  const { identityKey, signingKey } = await H.independentDerivation(MNEMONIC, 'mainnet');
  const policy = { network: 'mainnet', identityKey, signingKey, allowSigning: true };
  const { request, digest } = H.preparedRequest('Withdraw', 'mainnet', identityKey, signingKey);
  const adapter = new WalletTransport(provider, { ...policy, timeoutMs: 20000 });
  const response = await adapter.request(request, { expectedRequestHash: requestHash(request) });
  const flip = hex => (parseInt(hex[0], 16) ^ 1).toString(16) + hex.slice(1); // malformed DER
  // Valid DER, wrong value: change one nibble in the middle of the DER body (never the trailing 41 sighash byte).
  const flipMid = hex => { const i = Math.floor(hex.length / 2); return hex.slice(0, i) + ((parseInt(hex[i], 16) + 1) % 16).toString(16) + hex.slice(i + 1); };
  const badTx = { ...response, transactionSignature: flip(response.transactionSignature) };
  assert.throws(() => verifyResponse(request, badTx, policy), /SIGNATURE/);
  assert.equal(H.sdkVerify('mainnet', signingKey, digest, request, badTx).transactionSignatureValid, false);
  const badTx2 = { ...response, transactionSignature: flipMid(response.transactionSignature) };
  assert.throws(() => verifyResponse(request, badTx2, policy), /SIGNATURE/);
  assert.equal(H.sdkVerify('mainnet', signingKey, digest, request, badTx2).transactionSignatureValid, false);
  const badEnvelope = { ...response, signature: flipMid(response.signature) };
  assert.throws(() => verifyResponse(request, badEnvelope, policy), /SIGNATURE/);
  assert.equal(H.sdkVerify('mainnet', signingKey, digest, request, badEnvelope).envelopeSignatureValid, false);
});

test('server digest equals the digest the adapter signs (same sighash, big-endian)', async () => {
  const provider = await playingWallet();
  const { identityKey, signingKey } = await H.independentDerivation(MNEMONIC, 'mainnet');
  const { request, digest } = H.preparedRequest('Open', 'mainnet', identityKey, signingKey);
  const seen = [];
  const spy = { ...provider, createSignature: async args => { if (args.hashToDirectlySign) seen.push(Buffer.from(args.hashToDirectlySign).toString('hex')); return provider.createSignature(args); } };
  const adapter = new WalletTransport(spy, { network: 'mainnet', identityKey, signingKey, allowSigning: true, timeoutMs: 20000 });
  await adapter.request(request, { expectedRequestHash: requestHash(request) });
  assert.deepEqual(seen, [digest.toString('hex')]);
});
