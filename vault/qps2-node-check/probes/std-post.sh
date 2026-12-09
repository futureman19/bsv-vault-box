#!/bin/bash
# std-post.sh — send the standardness-enforced dust battery via JSON-RPC HTTP; capture exact reasons.
set -u
B=/mnt/c/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck
RES=$B/results; REQ=$B/reqs
PASS=$(cat /home/futureman19/ncheck42-node/rpcpass)
URL=http://127.0.0.1:18447/
for n in std-1sat-p2pkh std-ok-p2pkh std-1sat-bigscript std-ok-bigscript \
         std-bs-26000 std-bs-27000 std-bs-27500 std-bs-27800 std-bs-27850 std-bs-27900 std-bs-28000 std-bs-28500; do
  curl -s --user "nc42:$PASS" -H 'Content-Type: application/json' --data-binary @"$REQ/$n.req.json" "$URL" > "$RES/post-$n.json" 2>&1
done
echo DONE-STD-POST
