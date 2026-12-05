# Stage 1b: let an AI agent drive Ghidra (pyghidra-mcp)

This is the same puzzle as Stage 1, but instead of clicking around Ghidra
yourself, you let an AI agent do the reverse engineering while you check its
work.

**What pyghidra-mcp is.** Ghidra can run without its window (that's
"headless"). [pyghidra-mcp](https://github.com/clearbluejar/pyghidra-mcp)
wraps headless Ghidra and exposes it over **MCP**, the protocol that lets AI
tools like Claude use outside programs. So the agent gets real Ghidra
abilities: decompile a function, find where something is used, read bytes
and strings, and rename or comment on things.

**Do Stage 1 by hand first**, or at least get through hint 3. The whole
point of this stage is judging whether the agent is right, and you can't do
that if you don't know the answer yourself yet.

---

## What you need

- Ghidra 12.x and Java 21, with `GHIDRA_INSTALL_DIR` set (from
  [setup.md](setup.md#3-install-ghidra))
- `uv` installed (it provides the `uvx` command)
- Claude Code, or any other MCP client
- The built program: `make binary` (real key) or `make binary-example`
  (offline, fake key)

You don't install pyghidra-mcp yourself. `uvx` downloads and runs it on
demand.

---

## Option A: the zero-setup way (Claude Code)

This repo already includes a file called `.mcp.json` that tells Claude Code
how to start pyghidra-mcp. So you just:

```bash
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.x_PUBLIC
make binary
claude
```

When Claude Code starts, it asks permission to use the `pyghidra-mcp`
server. Approve it.

**The first start takes a minute or two** while Ghidra imports and analyzes
the program. In this mode the server prints nothing while it works. That
silence is normal, not a freeze.

---

## Option B: run it as a local server

Better if you want a long session, or want to watch Ghidra's window while
the agent works.

```bash
make mcp                    # starts the server on your machine
```

That runs it on `127.0.0.1:8000`. Then, in another terminal, connect Claude
Code to it:

```bash
claude mcp add --transport http pyghidra-mcp http://127.0.0.1:8000/mcp
```

To watch the agent work in a live Ghidra window, start it with
`GUI=1 scripts/start_pyghidra_mcp.sh` instead. You'll see its renames and
comments appear as it makes them.

---

## Prompts to try

Paste these to the agent one at a time. Each one asks it to **show its
evidence**, so you're learning, not just watching it finish.

1. *"List the binaries in the project and their metadata. What compiler and
   architecture is this, and is it stripped?"*
2. *"Search the strings for anything that looks like a credential. For each
   hit, show me where it's used and tell me whether it's actually used as a
   credential."* (A good agent will flag the `AKIA...EXAMPLE` string as the
   decoy.)
3. *"Find the function that unscrambles data with a repeating 4-byte XOR
   key. Decompile it, rename it `xor_decode`, and list every function that
   calls it along with the arrays passed in."*
4. *"Read the bytes of each array and the key, unscramble them, and show me
   the arithmetic for the first 4 bytes so I can check it by hand."*
5. *"Which order do the two `memcpy` calls use to build the 40-character
   secret? Quote the decompiled lines."*
6. *"Find the code that prints a build tag. What command-line option
   triggers it? Rename that function and add a comment with the unscrambled
   flag."*
7. *"Write a PyGhidra script that does steps 3–5 automatically for any
   rebuild of this program."* Then compare it to `solutions/pyghidra_solve.py`.

---

## Always verify the agent

AI agents are confident even when wrong, so check:

- Run `make check FLAG='FLAG{...}'` on the flag it reports.
- Confirm the key actually works (this is also how Stage 2 begins):
  `aws sts get-caller-identity` with the recovered ID and secret.
- If the agent put the two secret halves in the wrong order, AWS replies
  `SignatureDoesNotMatch`. That's a built-in lesson: don't trust an agent's
  output until it's verified.

---

## Running it without any agent

If you just want the answer computed for you, `make solve-pyghidra` runs
`solutions/pyghidra_solve.py`. It loads the program through PyGhidra, hunts
for the key across memory, labels what it finds, and saves an annotated
Ghidra project under `ghidra/projects/` that you can open afterward. **This
is a spoiler**, so use it to confirm, not to skip the learning.
