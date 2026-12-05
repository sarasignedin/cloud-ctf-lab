# Stage 1: reverse `pk-updater`

**Scenario.** A build server leaked `pk-updater`, a little fleet updater.
Rumor says it phones home to AWS with baked-in credentials. Get them, and
find the hidden build tag (flag 1) while you're in there.

**Target.** `challenge/build/pk-updater` (stripped, -O1). Use `make easy`
for a version with symbols if you're new to Ghidra.

**Goal.** Recover:

- the AWS access key ID (starts with `AKIA`)
- the 40-character secret access key
- `FLAG{ghidra-found-me-...}`

## Rules

- Don't read `terraform output`. That's the answer key.
- `strings` is allowed. See how far it gets you. (Not far, and one thing it
  finds is a trap.)

## Hints (open one at a time)

<details><summary>Hint 1: where to start</summary>

Ghidra's auto-analysis finds `entry`, which calls `__libc_start_main`. The
first argument to that call is `main`. Rename it.
</details>

<details><summary>Hint 2: the AKIA string in strings output</summary>

That's AWS's public documentation example key. The program even prints
that it's disabled. The real one is never stored in plain text.
</details>

<details><summary>Hint 3: shape of the decoder</summary>

Look for a small loop that reads one byte from a constant array, XORs it
with `something[i & 3]`, and writes to a stack buffer. That's a 4-byte
repeating XOR key. Find every caller and note which arrays they pass.
</details>

<details><summary>Hint 4: the secret is in two pieces</summary>

Two 20-byte arrays get decoded and `memcpy`'d next to each other. The order
of the `memcpy` calls decides which half comes first. Don't trust the order
the arrays sit in memory.
</details>

<details><summary>Hint 5: the flag</summary>

One path through `main` only runs for a specific command-line argument, and
that argument is XOR'd too. Either decode the argument and run the binary,
or read the function that writes the tag one character at a time. In the
decompiler, press `R` on the constants or set the buffer type to `char[]`.
</details>

<details><summary>Hint 6: automate it</summary>

You know the first 4 plaintext bytes of an access key ID (`AKIA`). If you
XOR them with the right 4 encrypted bytes, you get the key. Write a Ghidra
script that tries this at every offset in `.rodata`.
</details>

## Then

Check your flag with `make check FLAG='FLAG{...}'`, then:

- Do it again with an AI agent driving Ghidra: [pyghidra-mcp.md](pyghidra-mcp.md)
- Use the key: [red-team.md](red-team.md)
