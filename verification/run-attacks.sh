#!/usr/bin/env bash
# attacks.py against the node started by ./node.sh start.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export VOTING_DAPP="${VOTING_DAPP:-$HERE/../../frontend/website/votingdapp}"
export ALGOD_SERVER=http://localhost ALGOD_PORT=4101 KMD_PORT=4102 PYTHONDONTWRITEBYTECODE=1
ALGOD_TOKEN=$(printf 'a%.0s' {1..64}); export ALGOD_TOKEN KMD_TOKEN="$ALGOD_TOKEN"
cd "$HERE"
exec env -u DJANGO_SETTINGS_MODULE python3 -m pytest -p no:django -p no:cacheprovider \
  -c /dev/null --rootdir "$HERE" -v "$HERE/attacks.py" "$@"
