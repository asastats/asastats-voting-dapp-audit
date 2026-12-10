#!/usr/bin/env bash
# A throwaway algod for attacks.py: ./node.sh start | stop. Touches no algokit localnet.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=votingdapp-audit-algod
T=$(printf 'a%.0s' {1..64})

answers() { for _ in $(seq 1 30); do curl -sf "$1" >/dev/null && return 0; sleep 1; done; return 1; }

case "${1:-}" in
  start)
    docker run -d --rm --name "$NAME" \
      -v "$HERE/algod-config.json:/etc/algorand/config.json:ro" -e DEV_MODE=1 -e START_KMD=1 \
      -e TOKEN="$T" -e KMD_TOKEN="$T" -p 127.0.0.1:4101:8080 -p 127.0.0.1:4102:7833 \
      algorand/algod:latest >/dev/null
    answers localhost:4101/health || { echo "algod did not answer" >&2; exit 1; }
    sleep 3
    # the image's own kmd can die at startup; starting it again is harmless
    docker exec "$NAME" goal kmd start -d /algod/data >/dev/null 2>&1 || true
    answers localhost:4102/versions || { echo "kmd did not answer" >&2; exit 1; } ;;
  stop) docker stop "$NAME" >/dev/null ;;
  *) echo "usage: node.sh start|stop" >&2; exit 2 ;;
esac
