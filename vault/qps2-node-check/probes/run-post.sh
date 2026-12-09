#!/bin/bash
# run-post.sh — sendrawtransaction over JSON-RPC HTTP (curl --data-binary @file), staged so dependent
# spends follow their mined funding. No argv size limit; exact reject reasons captured. Regtest only.
set -u
B=/mnt/c/Users/futur/.hermes/profiles/qwen/cache/scratch
RPCSH=$B/ncheck-node.sh
RES=$B/ncheck/results
REQ=$B/ncheck/reqs
PASS=$(cat /home/futureman19/ncheck42-node/rpcpass)
URL=http://127.0.0.1:18447/
MINER=$(cat "$RES/miner-address.txt")
mkdir -p "$RES"
RPC() { bash "$RPCSH" cli "$@"; }
post() { # post <name>
  local n="$1"
  curl -s --user "nc42:$PASS" -H 'Content-Type: application/json' --data-binary @"$REQ/$n.req.json" "$URL" > "$RES/post-$n.json" 2>"$RES/post-$n.curlerr"
  echo "$? $n" >> "$RES/post-order.log"
}
mine() { RPC generatetoaddress 1 "$MINER" > "$RES/mine-$1.json" 2>&1; }
: > "$RES/post-order.log"

# Stage A: funding + standalone + dust battery (each with its own input; dust ones get rejected, no mempool entry)
for n in P1 P2 P2b P3 P6 P4 P4b P5 P5b P5c \
         dustbisect-20000 dustbisect-25000 dustbisect-27000 dustbisect-27800 dustbisect-27850 \
         dustbisect-27900 dustbisect-27950 dustbisect-28000 dustbisect-29000 \
         deposit-dust; do
  post "$n"
done
mine stageA

# Stage B: dependent spends of the mined funding outputs (post-Genesis item/size/chunk probes)
for n in P1S P2S P2bS P3S P6S; do
  post "$n"
done
mine stageB

# Stage C: the REAL funded QPS2 owner move. Tampered FIRST (same Box input) so its rejection is a
# script/sighash failure, not a double-spend; then the valid move.
post move-tampered
post move
mine stageC

RPC getrawmempool > "$RES/mempool-final.json" 2>&1
RPC getblockchaininfo > "$RES/chaininfo-final.json" 2>&1
RPC getmempoolinfo > "$RES/mempoolinfo-final.json" 2>&1
echo DONE-A2
