# Stage 1b: agent-assisted reversing with pyghidra-mcp

[pyghidra-mcp](https://github.com/clearbluejar/pyghidra-mcp) runs Ghidra
headless through PyGhidra and exposes it to an AI agent as MCP tools:
decompiling, cross-references, string and byte reads, and renaming and
commenting. It works on whole projects, so you can load several binaries
at once.

Treat this as a **second pass**. Solve Stage 1 by hand first, or at least
get through hint 3, so you can judge whether the agent is right.

## Requirements

- Ghidra 12.x and JDK 21, with `GHIDRA_INSTALL_DIR` set
- `uv` (for `uvx`) and Python 3.10+
- Claude Code, or any MCP client
- The binary: `make binary` (live) or `make binary-example` (offline)

## Option A: stdio, zero setup (Claude Code)

This repo ships a project-scoped `.mcp.json`. Start Claude Code from the repo
root and approve the `pyghidra-mcp` server when it asks:

```bash
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.x_PUBLIC
make binary
claude
```

The first start takes a minute or two while Ghidra imports and analyzes
the binary. In stdio mode the server prints nothing while it waits. That's normal.

## Option B: HTTP server (better for long sessions, or with the GUI)

```bash
make mcp                       # or: GUI=1 scripts/start_pyghidra_mcp.sh
# in another terminal:
claude mcp add --transport http pyghidra-mcp http://127.0.0.1:8000/mcp
```

`GUI=1` opens a live Ghidra window that the agent drives, so you can watch
renames and comments show up as they happen.

## Prompts that teach instead of just solving

Paste these one at a time. Make the agent show its evidence.

1. *"List the binaries in the project and their metadata. What compiler and
   architecture? Is it stripped?"*
2. *"Search strings for anything credential-like. For each hit, list xrefs
   and tell me whether it's actually used as a credential."* (It should catch
   the decoy.)
3. *"Find the function that XOR-decodes data with a 4-byte key. Decompile
   it, rename it `xor_decode`, and list every caller with the arrays they
   pass in."*
4. *"Read the bytes of each array and of the key, decode them, and show
   the arithmetic for the first 4 bytes so I can check it."*
5. *"Which `memcpy` order builds the 40-character secret? Quote the
   decompiled lines."*
6. *"Find the code path that prints a build tag. What argument triggers it?
   Rename the function and add a comment with the decoded flag."*
7. *"Write a PyGhidra script that does steps 3–5 automatically for any
   rebuild of this binary."* Compare it with `solutions/pyghidra_solve.py`.

## Verify, don't trust

- Check flag 1 with `make check`.
- Confirm the key works: `aws sts get-caller-identity` with the recovered
  values (Stage 2 starts here anyway).
- If the agent got the secret halves backwards, the call fails with
  `SignatureDoesNotMatch`. That's a good lesson about checking LLM output.

## Headless without an agent

`make solve-pyghidra` runs `solutions/pyghidra_solve.py`. It loads the
binary through PyGhidra, runs the known-plaintext key hunt over every
memory block, labels the hits, and saves the annotated project under
`ghidra/projects/`. **Spoiler.**
