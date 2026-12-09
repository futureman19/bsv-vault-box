'use strict'
// assemble-evidence.js — build vault/qps2-node-check/evidence/node-check.json from the on-disk artifacts.
const fs = require('fs')
const path = require('path')
const WT = 'C:/Users/futur/Desktop/bsv-vault-box/.worktrees/node-check-42'
const S = 'C:/Users/futur/.hermes/profiles/qwen/cache/scratch'
const RES = path.join(S, 'ncheck/results')
const evDir = path.join(WT, 'vault/qps2-node-check/evidence')
fs.mkdirSync(path.join(evDir, 'engine'), { recursive: true })
fs.mkdirSync(path.join(evDir, 'node-probes'), { recursive: true })

const qps2 = JSON.parse(fs.readFileSync(path.join(S, 'engines/qps2-sdk.json'), 'utf8'))
const classic = JSON.parse(fs.readFileSync(path.join(S, 'engines/classic-sdk.json'), 'utf8'))
const real = JSON.parse(fs.readFileSync(path.join(S, 'ncheck/real/meta.json'), 'utf8'))
const postSummary = JSON.parse(fs.readFileSync(path.join(RES, 'post-summary.json'), 'utf8'))
const netinfo = JSON.parse(fs.readFileSync(path.join(RES, 'netinfo.json'), 'utf8'))
const binarySha = fs.readFileSync(path.join(RES, 'binary-sha256.txt'), 'utf8').trim()

// copy the full per-vector engine results as supporting evidence
fs.copyFileSync(path.join(S, 'engines/qps2-sdk.json'), path.join(evDir, 'engine/qps2-sdk.json'))
fs.copyFileSync(path.join(S, 'engines/classic-sdk.json'), path.join(evDir, 'engine/classic-sdk.json'))
fs.copyFileSync(path.join(S, 'engines/run-sdk.js'), path.join(evDir, 'engine/run-sdk.js'))
// copy the default-node probe summary + the std battery raw responses
fs.copyFileSync(path.join(RES, 'post-summary.json'), path.join(evDir, 'node-probes/default-node-post-summary.json'))
const stdNames = ['std-1sat-p2pkh','std-ok-p2pkh','std-1sat-bigscript','std-ok-bigscript','std-bs-26000','std-bs-27000','std-bs-27500','std-bs-27800','std-bs-27850','std-bs-27900','std-bs-28000','std-bs-28500']
const stdSummary = {}
for (const n of stdNames) {
  const r = JSON.parse(fs.readFileSync(path.join(RES, `post-${n}.json`), 'utf8'))
  stdSummary[n] = r.error ? { accepted: false, code: r.error.code, reason: r.error.message } : { accepted: true, txid: r.result }
}
fs.writeFileSync(path.join(evDir, 'node-probes/standardness-enforced-dust-summary.json'), JSON.stringify(stdSummary, null, 1))

const compact = arr => arr.map(v => ({ id: v.id, expect: v.expect, got: v.got, agree: v.agree, reason: v.reason || null }))

const nodeCheck = {
  task: 'bsv-vault-box issue #42 — real-engine + real-node check of the QPS2 (VAULT-0002) and VAULT-0004 Classic-upgrade vector suites',
  lane: 'Codex lane (Qwen worker), assigned 2026-12-08',
  generatedAt: new Date().toISOString(),
  verdict: 'NODE-CHECK CLOSED',
  summary: {
    independentEngine: 'QPS2 95/95 agree, Classic 76/76 agree (0 divergences) under @bsv/sdk 4.2.2 at both rule and policy flag sets',
    realNodeLifecycle: 'A REAL funded QPS2 owner move (seal PACKED->SEALED) was accepted to mempool AND mined on Bitcoin SV 1.2.3 regtest (deposit 37,287 B; move 100,043 B, 62,712 B unlocking script in 778 chunks, 37,085 B output script)',
    dust: 'BSV v1.2.3 hardcodes the dust threshold to 1 satoshi/output; a 1-sat Box output is NOT dust and is relayed+mined (default AND standardness-enforced). Only a 0-sat spendable output is dust-rejected.',
    stackLimit: 'The 1,000-item stack limit is PRE-Genesis only; post-Genesis there is no item-count cap (100,001-item spend accepted). QPS2 owner moves peak at 855 items.',
    sighash: "The node's ALL|FORKID sighash agrees with the OP_PUSH_TX gadget (real funded move accepted+mined; independent engine agreed on all positives)."
  },

  independentEngine: {
    note: 'Engine independent of scryptlib and not derived from it. Drove Spend directly per input (not Transaction.verify, which queues synthetic parents). Full per-vector detail in engine/qps2-sdk.json and engine/classic-sdk.json.',
    qps2: { engine: qps2.engine, flags: qps2.flags, dump: qps2.dump, totals: qps2.totals, perVector: compact(qps2.vectors) },
    classic: { engine: classic.engine, flags: classic.flags, dump: classic.dump, totals: classic.totals, perVector: compact(classic.vectors) }
  },

  roundtrip: { qps2: '95/95', classic: '76/76', note: 'roundtrip.js rebuilds every tx from dump bytes alone and re-runs the local interpreter — proves each dump is self-sufficient (not the independent check).' },

  node: {
    software: 'Bitcoin SV', version: netinfo.version, subversion: netinfo.subversion, protocolVersion: netinfo.protocolversion,
    binarySha256: binarySha, network: 'regtest', genesisActivationHeight: 1,
    launchFlags: ['-regtest','-genesisactivationheight=1','-txindex=1','-listen=0','-dnsseed=0','-connect=0','-excessiveblocksize=256000000','-maxstackmemoryusageconsensus=100000000','-maxstackmemoryusagepolicy=100000000','-minminingtxfee=0.00000001'],
    isolation: 'Fresh disposable datadir /home/futureman19/ncheck42-node, no P2P, loopback-only RPC on non-default port 18447. Nothing funded with real value; regtest only.',
    rpcMethodNote: 'testmempoolaccept is NOT implemented in BSV v1.2.3 (Core-only RPC; returns -32601 Method not found). Mempool acceptance probed via sendrawtransaction. The 100 kB move hex (200,086 chars) exceeds Linux MAX_ARG_STRLEN (128 KB) for a single argv argument, so sendrawtransaction was issued as JSON-RPC over HTTP (curl --data-binary @file).'
  },

  realLifecycle: {
    note: 'Real QPS2 covenant in the release continuation form, funded by actual regtest coinbases and executed by the node. Built with the read-only harness builders (lib.js) unmodified; the node is the verdict engine. Box value 100,000 sats (above the 1-sat dust floor; the harness fixture value 1,000 sats is probed separately).',
    deposit: Object.assign({}, real.txs.deposit, { txidConfirmed: '01f18d5e18c0925371f089cae61d88932328c81ef6be7cb76e47d2ab7a3c4af2', blockhash: '287736f13a787997a514ec98f76df5f15a62dc8dcd9797e22f35395df29c688b', confirmationsAtQuery: 125, nodeAccepted: true, mined: true }),
    ownerMove_seal: Object.assign({}, real.txs.move, { action: 'SEAL (PACKED -> SEALED), gen 0 -> 1, owner A0 -> A1', txidConfirmed: '74066b57d9df1f731e52c302d8b655e29cc0c96297ba7d699a55edd0435160e7', blockhash: '01d7fae656610e2f0c40aa48ba998114791028fc8abe39bac62821491514b816', confirmationsAtQuery: 121, nodeAccepted: true, mined: true }),
    ownerMove_tampered: Object.assign({}, real.txs.moveTampered, { nodeAccepted: false, rejectReason: postSummary['move-tampered'].reason, rejectCode: postSummary['move-tampered'].code, interpretation: 'nLockTime is covered by every ALL|FORKID sighash; mutating it after signing invalidates the fee-payer P2PKH signature (NULLFAIL: a failed CHECKSIG must push an empty sig) and the covenant OP_PUSH_TX preimage. The node rejected the mutated tx (mandatory script failure).' })
  },

  limitProbes: {
    note: 'Shape-equivalent funded regtest probes (synthetic bare scripts sized/chunked like the real covenant). Verdicts from the node. See node-probes/default-node-post-summary.json.',
    stackItems_postGenesis: {
      P2bS_999: postSummary['P2bS'].accepted ? 'accept' : postSummary['P2bS'].reason,
      P2S_1001: postSummary['P2S'].accepted ? 'accept' : postSummary['P2S'].reason,
      P6S_100001: postSummary['P6S'].accepted ? 'accept' : postSummary['P6S'].reason,
      conclusion: 'A 100,001-item spend was ACCEPTED post-Genesis → there is no 1,000-item stack cap after Genesis (only the byte budget, set to 100 MB here). The QPS2 owner-move peak of 855 items is far under any limit.'
    },
    unlockingScript: { P3S_62708B_778chunks: postSummary['P3S'].accepted ? 'accept' : postSummary['P3S'].reason },
    txSize: { P4_100074B_at_1satB: postSummary['P4'].accepted ? 'accept' : postSummary['P4'].reason, P4b_100074B_low_feerate: postSummary['P4b'].accepted ? 'accept' : postSummary['P4b'].reason },
    peakStackOwnerMove_items: 855
  },

  dust: {
    question: 'Does a default-policy node reject a 1-sat Box output?',
    answer: 'NO — not in Bitcoin SV v1.2.3.',
    sourceCitation: {
      file: 'src/primitives/transaction.h:203-213 (v1.2.3)',
      code: 'Amount GetDustThreshold(ProtocolEra era) const { /* dust threshold is now hardcoded to 1 satoshi per output */ if (scriptPubKey.IsUnspendable(era)) return Amount{0}; return Amount{1}; }  bool IsDust(ProtocolEra era) const { return (nValue < GetDustThreshold(era)); }',
      supporting: 'src/script/standard.cpp:481 IsStandardTx() rejects an output only if txout.IsDust(era); init.cpp:3100-3156 logs "-dustlimitfactor was removed" / "-dustrelayfee was removed" and hard-sets DEFAULT_DUST_LIMIT_FACTOR=300 / DUST_RELAY_TX_FEE=250, but those values no longer feed the threshold — it is the flat 1-sat floor.',
      meaning: 'An output is dust only if nValue < 1 sat (i.e. 0 sats) for a spendable output. The size-proportional formula (3 x 250 sat/kB x ~37 kB ≈ 27,850 sats) that older BSV/Bitcoin used no longer applies in v1.2.3.'
    },
    empirical: {
      defaultRegtestNode: {
        P5_1sat_in_37085B: postSummary['P5'].accepted ? 'accept (mined)' : postSummary['P5'].reason,
        P5b_1000sat_in_37085B: postSummary['P5b'].accepted ? 'accept (mined)' : postSummary['P5b'].reason,
        P5c_30000sat_in_37085B: postSummary['P5c'].accepted ? 'accept (mined)' : postSummary['P5c'].reason,
        depositDust_1000sat_realCovenantScript: postSummary['deposit-dust'].accepted ? 'accept (mined)' : postSummary['deposit-dust'].reason
      },
      standardnessEnforced_acceptnonstdtxn0: Object.assign({}, stdSummary, {
        config: 'Same node restarted with -acceptnonstdtxn=0 (forces the IsStandardTx/dust gate; mainnet-equivalent relay policy).',
        conclusion: 'Every probe ACCEPTED, including the 1-sat P2PKH control and the 1-sat real-covenant-script output. There is NO value threshold above 1 sat — confirming the flat 1-sat dust floor. A 0-sat spendable output would be the only dust rejection.'
      })
    }
  },

  sighashQuestion: {
    question: "Does the engine's ALL|FORKID sighash agree with what the OP_PUSH_TX gadget checks?",
    answer: 'YES',
    evidence: [
      'Independent @bsv/sdk 4.2.2 agreed on all 22 QPS2 positives (whose unlocking scripts carry the Lamport signature over the FORKID preimage and the OP_PUSH_TX gadget) and on every reject/reject-policy negative.',
      'The REAL funded owner move — whose covenant input spends a 37,085 B script via the OP_PUSH_TX gadget over a node-computed ALL|FORKID sighash — was accepted to the mempool AND mined by Bitcoin SV 1.2.3. The node recomputed the sighash itself and the gadget passed.',
      'The lockTime-tampered move was rejected with a mandatory script-verify failure (NULLFAIL on CHECKSIG), confirming post-signing mutation of any sighash-covered field is caught.'
    ]
  },

  stackLimitQuestion: {
    question: 'Is the 1,000-item stack limit enforced per opcode, and what is the highest stack the owner moves reach?',
    answer: 'The 1,000-item limit (MAX_STACK_ELEMENTS_BEFORE_GENESIS, src/script/script.h) is PRE-Genesis only and is enforced per-opcode at the end of each step (src/script/interpreter.cpp). Post-Genesis there is NO item-count limit — LimitedStack enforces a byte budget instead (each element counts its size + 32 B overhead), refused before the push.',
    nodeProof: '100,001-item spend ACCEPTED post-Genesis (P6S); 1,001-item and 999-item spends ACCEPTED (P2S/P2bS).',
    peakStack: '855 items on the QPS2 owner moves (harness measurement, re-confirmed by the independent engine stack walk).',
    caveat: 'The local interpreter checks the 1,000-item cap only after the script ends, so a local pass does not prove the node per-opcode behavior — the live-node probes above do.'
  },

  divergences: [
    { item: 'Dust expectation (reference note vs node)', reference: 'The lane reference predicted a default-policy node rejects the real Box shape as dust (size-proportional threshold ~28k sats).', node: 'BSV v1.2.3 hardcodes the dust threshold to 1 sat/output; the 1-sat Box output was ACCEPTED and MINED (default and standardness-enforced).', resolution: 'The reference expectation is STALE for v1.2.3 — the size-proportional dust formula was replaced by a flat 1-sat floor. This is a launch-relevant correction, not a contract bug.' },
    { item: 'Real-move byte sizes vs dump fixture', harness: 'Dump P1 owner-move shape: 62,708 B unlocking script, ~100,074 B tx.', node: 'Real funded move: 62,712 B unlocking script (778 chunks), 100,043 B tx.', resolution: 'Byte differences come from real coinbase funding (5e9-sat inputs, large change output) vs the harness synthetic 20,000-sat fixture payers; the unlocking chunk count (778) and verdicts are unchanged.' },
    { item: 'P1S shape probe rejection', node: "P1S (synthetic 37,085 B bare lock spent by a 29-push scriptSig) was rejected 'non-mandatory-script-verify-flag (Script did not clean its stack)'.", resolution: 'Artifact of the synthetic shape probe (lockJunk pushes 29 items + scriptSig pushes 29 = 30 items left at CLEANSTACK), NOT a contract result. The REAL covenant owner move (P3S shape + the funded move) is accepted and mined and supersedes P1S.' },
    { item: 'testmempoolaccept availability', readme: 'README suggested testmempoolaccept as a node acceptance route.', node: 'Not implemented in BSV v1.2.3 (-32601 Method not found).', resolution: 'Used sendrawtransaction (JSON-RPC over HTTP for the >128 KB move) instead; rejection reasons are returned identically.' }
  ],

  files: {
    engineDetail: ['engine/qps2-sdk.json', 'engine/classic-sdk.json', 'engine/run-sdk.js'],
    nodeProbes: ['node-probes/default-node-post-summary.json', 'node-probes/standardness-enforced-dust-summary.json'],
    dumps: ['dumps/qps2-dump.json (sha256 9f030cded5774d762c87a7e13847746885b208f9772499062b27820ca19f5c49, artifactMd5 60ef81e5d2e34bff430588ecaba34dd0)', 'dumps/classic-dump.json (sha256 4a3ce8293f5e2e1a5a86f33eebdeb4799f2ce2b18184271c220fc64f31b4da3e, artifactMd5 a3dc1bba73b155825ac3362b32baa939)']
  }
}

fs.writeFileSync(path.join(evDir, 'node-check.json'), JSON.stringify(nodeCheck, null, 1))
console.log('wrote node-check.json', fs.statSync(path.join(evDir, 'node-check.json')).size, 'bytes')
console.log('verdict:', nodeCheck.verdict)
console.log('engine qps2', qps2.totals.agree + '/' + qps2.totals.vectors, 'classic', classic.totals.agree + '/' + classic.totals.vectors)
