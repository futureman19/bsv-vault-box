#!/bin/bash
# Isolated disposable regtest node for bsv-vault-box#42 node-check probes.
# Safety: fresh datadir, regtest only, wallet disabled, no P2P (listen=0, dnsseed=0, connect=0),
# loopback-only RPC on a non-default port (18447). Never touches pre-existing nodes.
set -u
BIN=/home/futureman19/bitcoin-sv-1.2.3/bin
D=/home/futureman19/ncheck42-node
ACTION="${1:-start}"
EXTRA="${2:-}"
read_pass() { cat "$D/rpcpass"; }
RPC() { "$BIN/bitcoin-cli" -datadir="$D" -regtest -rpcport=18447 -rpcuser=nc42 -rpcpassword="$(read_pass)" "$@"; }

case "$ACTION" in
  start)
    rm -rf "$D"
    mkdir -p "$D"
    PASS="nc42-$(date +%s)-$RANDOM$RANDOM"
    printf '%s' "$PASS" > "$D/rpcpass"; chmod 600 "$D/rpcpass"
    sha256sum "$BIN/bitcoind" | tee "$D/binary-sha256.txt"
    "$BIN/bitcoind" -datadir="$D" -regtest -genesisactivationheight=1 \
      -txindex=1 -server -rpcuser=nc42 -rpcpassword="$PASS" \
      -rpcport=18447 -port=18448 \
      -listen=0 -dnsseed=0 -connect=0 \
      -excessiveblocksize=256000000 \
      -maxstackmemoryusageconsensus=100000000 -maxstackmemoryusagepolicy=100000000 \
      -minminingtxfee=0.00000001 \
      $EXTRA -daemon > "$D/boot.log" 2>&1
    sleep 3
    tail -3 "$D/boot.log"
    RPC getnetworkinfo | head -12
    ;;
  stop)
    RPC stop || true
    sleep 2
    pgrep -fa "datadir=$D" || echo "node process absent (OK)"
    ;;
  cli)
    shift 1
    RPC "$@"
    ;;
esac
