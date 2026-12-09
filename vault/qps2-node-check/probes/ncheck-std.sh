#!/bin/bash
# ncheck-std.sh — restart the SAME disposable regtest node with -acceptnonstdtxn=0 so the
# standardness/dust gate is enforced (mainnet-equivalent relay policy), mine fresh mature coinbases
# to the probe key, and fetch them. Regtest only, nothing funded with real value.
set -u
BIN=/home/futureman19/bitcoin-sv-1.2.3/bin
D=/home/futureman19/ncheck42-node
OUT=/mnt/c/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/std-coinbases
ADDR="$1"
PASS=$(cat "$D/rpcpass")
RPC() { "$BIN/bitcoin-cli" -datadir="$D" -regtest -rpcport=18447 -rpcuser=nc42 -rpcpassword="$PASS" "$@"; }

RPC stop >/dev/null 2>&1 || true
sleep 4
pgrep -fa "datadir=$D" >/dev/null && { echo "STILL RUNNING — abort"; exit 1; }
"$BIN/bitcoind" -datadir="$D" -regtest -genesisactivationheight=1 \
  -txindex=1 -server -rpcuser=nc42 -rpcpassword="$PASS" \
  -rpcport=18447 -port=18448 -listen=0 -dnsseed=0 -connect=0 \
  -excessiveblocksize=256000000 -maxstackmemoryusageconsensus=100000000 \
  -maxstackmemoryusagepolicy=100000000 -minminingtxfee=0.00000001 \
  -acceptnonstdtxn=0 -daemon > "$D/boot-std.log" 2>&1
sleep 5
echo "=== restarted (acceptnonstdtxn=0) ==="
RPC getblockcount
BEFORE=$(RPC getblockcount)
RPC generatetoaddress 120 "$ADDR" >/dev/null
B=$(RPC getblockcount)
echo "blockcount after mining 120: $B"
RPC getnetworkinfo | grep -iE '"version"|"subversion"' > /mnt/c/Users/futur/.hermes/profiles/qwen/cache/scratch/ncheck/results/std-netinfo.txt
rm -rf "$OUT"; mkdir -p "$OUT"
LO=$((B-119)); HI=$((B-100))
echo "fetching mature new coinbases heights $LO..$HI"
for H in $(seq $LO $HI); do
  BH=$(RPC getblockhash "$H")
  TXID=$(RPC getblock "$BH" 2 | grep -m1 -oE '"txid": "[0-9a-f]{64}"' | grep -oE '[0-9a-f]{64}')
  RAW=$(RPC getrawtransaction "$TXID")
  printf '%s %s\n' "$H" "$TXID" >> "$OUT/index.txt"
  printf '%s' "$RAW" > "$OUT/$H.hex"
done
wc -l < "$OUT/index.txt"
echo DONE-STD
