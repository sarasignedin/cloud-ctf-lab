#!/usr/bin/env bash
# Start pyghidra-mcp over streamable HTTP on 127.0.0.1:8000 with the
# challenge binary loaded into a lab-local Ghidra project.
#
#   export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.x_PUBLIC
#   scripts/start_pyghidra_mcp.sh            # headless
#   GUI=1 scripts/start_pyghidra_mcp.sh      # also opens the Ghidra GUI
#
# Then, in another terminal:
#   claude mcp add --transport http pyghidra-mcp http://127.0.0.1:8000/mcp
set -euo pipefail
cd "$(dirname "$0")/.."

: "${GHIDRA_INSTALL_DIR:?set GHIDRA_INSTALL_DIR to your Ghidra install folder}"
BIN="challenge/build/pk-updater"
[[ -f "$BIN" ]] || { echo "build the binary first: make binary (or make binary-example)"; exit 1; }
command -v uvx >/dev/null || { echo "install uv first: https://docs.astral.sh/uv/"; exit 1; }

mkdir -p ghidra/projects
EXTRA=()
[[ "${GUI:-0}" == "1" ]] && EXTRA+=(--gui)

exec uvx pyghidra-mcp \
  --transport streamable-http \
  --host 127.0.0.1 --port 8000 \
  --project-path "$PWD/ghidra/projects" \
  --project-name cloud-ctf-lab \
  "${EXTRA[@]}" \
  "$PWD/$BIN"
