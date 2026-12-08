// Round-trip check for a raw vector dump (`QPS2_DUMP=<file> node ../qps2/vectors.js`, `CLASSIC_DUMP=<file>
// node ../classic/vectors.js`). It rebuilds every transaction and its parents from the dump's bytes ONLY
// and runs the local scryptlib interpreter again.
//
// This is NOT the independent check. scryptlib is the engine the vectors already used; this only proves
// the dump is self-sufficient - raw bytes plus the expected verdict, nothing else needed - so that an
// independent Script engine (the point of this directory) can be fed from it without touching the harness.
'use strict';
const fs = require('fs');
const path = require('path');
const L = require('../qps2/lib.js');

const file = process.argv[2];
if (!file) {
  console.error('usage: node roundtrip.js <raw-vectors.json>');
  process.exit(2);
}
const doc = JSON.parse(fs.readFileSync(path.resolve(file), 'utf8'));
let ok = 0;
let bad = 0;
const byExpect = {};
for (const v of doc.vectors) {
  const tx = new L.bsv.Transaction(v.tx);
  const parents = v.parents.map((h) => new L.bsv.Transaction(h));
  const idOk = tx.id === v.txid;
  const rule = L.verify(tx, parents, doc.flags.rule);
  const policy = rule.success ? L.verify(tx, parents, doc.flags.policy) : { success: false, error: 'skipped' };
  const got = rule.success ? (policy.success ? 'accept' : 'reject-policy') : 'reject';
  byExpect[v.expect] = (byExpect[v.expect] || 0) + 1;
  if (got === v.expect && idOk) ok++;
  else {
    bad++;
    console.log(`MISMATCH ${v.id} want ${v.expect} got ${got} (rule ${rule.success ? 'OK' : rule.error}, policy ${policy.success ? 'OK' : policy.error}, txid ${idOk ? 'OK' : 'DIFFERS'})`);
  }
}
console.log(`ROUNDTRIP ${ok}/${ok + bad} match the dump's expected verdicts ${JSON.stringify(byExpect)} artifactMd5 ${doc.artifactMd5}`);
process.exit(bad ? 1 : 0);
