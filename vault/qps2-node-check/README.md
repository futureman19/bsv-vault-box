# Real-engine check for the QPS2 and VAULT-0004 vectors

Owner: the **Codex lane** (assigned on bsv-vault-box#42 on 2026-12-08). The glm lane owns the harnesses
under `vault/qps2/` and `vault/classic/`, which are **read-only** for this task.

## Why

Everything proven so far ran on scryptlib's local JavaScript Script interpreter. Two things were never
shown: (1) that a *real* BSV Script engine — an independent implementation — reaches the same verdict on
every vector, and (2) how a real node's limits behave for these transactions (the local interpreter
checks the 1,000-item stack limit only after a script has finished, and it does not model relay or miner
policy for a ~100 kB transaction with 37 kB pushes).

## Step 1 — raw fixtures (done by the harness; nothing to trust beyond the bytes)

A vector run can export exactly what it verified as raw bytes:

```
cd vault/qps2     && QPS2_DUMP=<file>     node vectors.js   # 22 positives + 73 negatives
cd vault/classic  && CLASSIC_DUMP=<file>  node vectors.js   # 22 positives + 54 negatives
```

Each dump is `{ format, version, artifactMd5, flags: { rule, policy }, note, vectors: [...] }`; a vector
is `{ expect, id, name, txid, tx (signed tx, hex), parents (one hex tx per input), inputs: [{ input,
outputIndex, lockBytes }] }`. `expect` is `accept` (accepted at the rule flags and at the policy flags),
`reject` (rejected at the rule flags), or `reject-policy` (accepted at the rule flags, rejected at the
policy flags). Keys are random per run, so a dump is not byte-stable; regenerate it and record its
SHA-256 and the artifact md5 in the report.

`node roundtrip.js <file>` rebuilds every transaction from the dump's bytes alone and re-runs the local
interpreter: it proves the dump is self-sufficient. It is **not** the independent check.

## Step 2 — the independent engine (the task)

Evaluate every input of every vector with a Script engine that is **not** scryptlib and **not** derived
from it — for example libbsv / python-bitcoinlib's native evaluator (`bsv.script`), or a BSV node's own
mempool acceptance on a private regtest node (`testmempoolaccept`). Report per vector:

- verdict at the consensus (rule) flags, and at the standard-policy flags where the engine exposes them;
- for rejects, the engine's own reason, and whether it is consistent with the check the harness names;
- anything the engine refuses to even parse (push size, script size, element size) — that is a finding,
  not a failure to hide.

Then answer, with the engine's own numbers or its source cited:

1. Is the 1,000-item stack limit enforced per opcode, and what is the highest stack the owner moves reach
   under that enforcement (the harness measured 855 items on QPS2 moves, 84 on the Classic upgrade)?
2. Which policy limits apply on relay to (a) a 37,085 B output script, (b) a 62,708 B unlocking script
   in 778 chunks, (c) a ~100 kB transaction — and are they standardness only or consensus?
3. Does the engine's ALL|FORKID sighash agree with what the OP_PUSH_TX gadget checks (every positive
   must pass for this to be true; a systematic failure there means the gadget or the dump, not the
   contract)?

## Deliverable

`vault/qps2-node-check/` (this directory): the tooling, `evidence/node-check.json` (per-vector verdicts,
engine name and version, flags, the dump's SHA-256, the artifact md5s) and `design/issue42/node-check.md`
—a short report answering the three questions and listing every divergence from the harness. A vector
set that does not fully agree is a result to report, not to fix: do not change the contracts or the
harnesses.

## Rules

No funded activity, no broadcast to a public network (regtest only), no edits outside this directory and
the one report file. Never print a private key.
