#!/usr/bin/env bash
# Build the Stage 1 binary.
#
#   scripts/build_challenge.sh            # local track: key from cloud-sim/state.json
#   AWS=1 scripts/build_challenge.sh      # real-AWS track: key from terraform output
#   scripts/build_challenge.sh --example  # AWS doc example key, safe offline
#   EASY=1 scripts/build_challenge.sh     # -O0, symbols kept (beginner mode)
#
# Output: challenge/build/pk-updater  (gitignored; holds the lab's key)
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p challenge/build
chmod 700 challenge/build

if [[ "${1:-}" == "--example" ]]; then
  python3 -I scripts/gen_secrets.py --example --out challenge/build/secrets.h
elif [[ "${AWS:-0}" == "1" ]]; then
  terraform -chdir=terraform output -json \
    | python3 -I scripts/gen_secrets.py --from-terraform --out challenge/build/secrets.h
else
  python3 -I scripts/gen_secrets.py --out challenge/build/secrets.h
fi

CFLAGS=(-std=c11 -Wall -Wextra -fno-stack-protector -Ichallenge/build)
if [[ "${EASY:-0}" == "1" ]]; then
  CFLAGS+=(-O0 -g)
else
  CFLAGS+=(-O1 -s)
fi

cc "${CFLAGS[@]}" -o challenge/build/pk-updater challenge/updater.c
rm -f challenge/build/secrets.h   # the binary is the only copy you get
echo "built challenge/build/pk-updater ($([[ "${EASY:-0}" == "1" ]] && echo easy || echo stripped))"
