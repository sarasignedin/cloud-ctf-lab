# Stage 1: reverse `pk-updater`

**The story.** A company's build server leaked a little program called
`pk-updater`. It's a "fleet updater" that quietly logs in to AWS to upload
some data. Word is that it has an AWS login baked right into it. Your job is
to open the program up, pull out that login, and find a hidden flag along
the way.

**Your target:** `challenge/build/pk-updater`, which you built with
`make binary` (or `make binary-example` for the offline version).

**What you're trying to find:**

- an AWS **access key ID** (starts with `AKIA`)
- its 40-character **secret access key**
- `FLAG{ghidra-found-me-...}`

---

## First, a word on what "reverse engineering" means here

The program is a **binary**: compiled machine code, not readable source.
Ghidra's job is to turn that back into something close to C code so you can
read what it does. You won't get the original source back exactly, but you
get enough to follow the logic.

Two ground rules for this stage:

- **Don't peek at the answer.** The file `cloud-sim/state.json` holds the
  key and flags directly. Opening it is cheating yourself out of the exercise.
- **`strings` is allowed.** `strings challenge/build/pk-updater` lists the
  readable text inside the program. Try it and see how far it gets you.
  (Spoiler: not far, and one of the things it shows is a deliberate trap.)

---

## Getting oriented in Ghidra

If you've never opened Ghidra, here's the five-minute version:

1. Launch it: `"$GHIDRA_INSTALL_DIR/ghidraRun"`.
2. **File → New Project → Non-Shared Project.** Name it anything.
3. **File → Import File**, pick `challenge/build/pk-updater`, accept the
   defaults.
4. Double-click the file in your project. Ghidra asks to **analyze** it.
   Say yes and accept the default options. Give it a minute.
5. On the left, the **Symbol Tree** lists functions. The middle is the
   disassembly; the panel on the right is the **Decompiler**, which shows
   the C-like version. The Decompiler is where you'll spend your time.

When you rename something (select it and press `L`) or retype a variable
(press `Ctrl+L`), the Decompiler updates everywhere. Renaming things as you
figure them out is how you keep your bearings.

New to this? Build the easier version with `make easy` first. It keeps the
function names and turns off optimizations, so the decompiled code is much
closer to the original `updater.c`.

---

## Hints

Open these one at a time. Try the step yourself before opening the next one.

<details><summary>Hint 1: where does the program start?</summary>

Ghidra marks the real start as `entry`. It calls a system function
`__libc_start_main`, and the first thing passed to that call is the actual
`main` function. Double-click into it and rename it `main` so you don't lose it.
</details>

<details><summary>Hint 2: that AKIA string from `strings`</summary>

The `AKIAIOSFODNN7EXAMPLE` you can see in plain text is AWS's public
documentation example key, not a real one. The program even prints that it's
"disabled." Real credentials are never left sitting in plain text, so keep
looking. This string is there to catch lazy hunters.
</details>

<details><summary>Hint 3: find the unscrambler</summary>

Look for a small loop that reads one byte from a fixed array, combines it
with `something[i & 3]` using XOR, and writes the result into a buffer.
`i & 3` means "cycle through 4 values," so this is a **4-byte repeating XOR
key**. Rename that function `xor_decode`, then find everywhere it's called
and note which arrays get passed in.
</details>

<details><summary>Hint 4: the secret comes in two halves</summary>

Two separate 20-byte arrays get unscrambled and then copied next to each
other with `memcpy` to form the 40-character secret. The **order of the two
`memcpy` calls** decides which half comes first. Don't assume it's the order
the arrays happen to sit in memory. Get this backwards and AWS will later
reject the key with `SignatureDoesNotMatch`.
</details>

<details><summary>Hint 5: the flag</summary>

One path through `main` only runs when the program is given a specific
command-line option, and even that option is XOR-scrambled. Two ways to get
the flag: unscramble the option and run the program with it, or just read
the function that builds the flag (it writes it one character at a time). In
the Decompiler, pressing `R` on a number shows its character, which makes
these easier to read.
</details>

<details><summary>Hint 6: let the computer do it</summary>

You already know the first 4 characters of any AWS key ID: `AKIA`. If you
XOR those against the first 4 scrambled bytes, you recover the key. Then try
that key at every position in the program's data. That's a "known-plaintext"
attack, and it's a great little Ghidra script to write. (If you want to see
one already written, that's the next page, and `solutions/`.)
</details>

---

## Check your work

Found the flag? Verify it:

```bash
make check FLAG='FLAG{ghidra-found-me-...}'
```

It tells you if it's right without revealing the others.

## Next

- **Do it again, but let an AI agent drive Ghidra:**
  [pyghidra-mcp.md](pyghidra-mcp.md). This is the part you specifically
  wanted to try.
- **Use the key you just found:** [red-team.md](red-team.md).
