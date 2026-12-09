#!/bin/bash
# fetch.sh — pull mature coinbase txids+raw hex (heights 2..30) from the ncheck42 regtest node.
set -u
RPC() { bash /mnt/c/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck-node.sh cli "$@"; }
OUT=/mnt/c/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/coinbases
rm -rf "$OUT"; mkdir -p "$OUT"
for H in $(seq 2 30); do
  BH=$(RPC getblockhash "$H")
  TXID=$(RPC getblock "$BH" 2 | grep -m1 -oE '"txid": "[0-9a-f]{64}"' | grep -oE '[0-9a-f]{64}')
  RAW=$(RPC getrawtransaction "$TXID")
  printf '%s %s\n' "$H" "$TXID" >> "$OUT/index.txt"
  printf '%s' "$RAW" > "$OUT/$H.hex"
done
wc -l < "$OUT/index.txt"
