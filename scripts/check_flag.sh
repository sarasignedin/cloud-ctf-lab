#!/usr/bin/env bash
# Check a flag without revealing the answer key.
#   scripts/check_flag.sh 'FLAG{...}'
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# -eq 1 ]] || { echo "usage: $0 'FLAG{...}'"; exit 2; }

terraform -chdir=terraform output -json flags | python3 -I -c '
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
