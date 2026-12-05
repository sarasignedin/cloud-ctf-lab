#!/usr/bin/env bash
# Check a flag without revealing the answer key.
# Works on both tracks: local (cloud-sim/state.json) or AWS (terraform output).
#   scripts/check_flag.sh 'FLAG{...}'
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# -eq 1 ]] || { echo "usage: $0 'FLAG{...}'"; exit 2; }

if [[ -f cloud-sim/state.json ]]; then
  FLAGS_JSON=$(python3 -I -c 'import json;print(json.dumps(json.load(open("cloud-sim/state.json"))["flags"]))')
elif terraform -chdir=terraform output -json flags >/dev/null 2>&1; then
  FLAGS_JSON=$(terraform -chdir=terraform output -json flags)
else
  echo "no lab state found. Start a track first: make up  (or: make aws-up)"; exit 1
fi

printf '%s' "$FLAGS_JSON" | python3 -I -c '
import json, sys
flags = json.load(sys.stdin)
guess = sys.argv[1].strip()
for stage, value in sorted(flags.items()):
    if guess == value:
        print(f"correct: {stage}")
        sys.exit(0)
print("not a flag in this deployment")
sys.exit(1)
' "$1"
