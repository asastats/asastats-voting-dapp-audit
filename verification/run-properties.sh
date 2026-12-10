#!/usr/bin/env bash
# properties.py; needs algorand-python-testing and hypothesis.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export VOTING_DAPP="${VOTING_DAPP:-$HERE/../../frontend/website/votingdapp}" PYTHONDONTWRITEBYTECODE=1
cd "${TMPDIR:-/tmp}"
exec env -u DJANGO_SETTINGS_MODULE python3 -m pytest -p no:django -p no:cacheprovider \
  -c /dev/null --rootdir "$HERE" -v "$HERE/properties.py" "$@"
