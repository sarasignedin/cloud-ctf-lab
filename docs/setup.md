# Setup

This page covers the **local track**: the whole cloud runs on your own
machine as a small simulator, so you (and anyone you share this with) can
play for free — no AWS account, no credit card, no phone number.

> Prefer to run against **real AWS**? That option is back too — see
> [aws-track.md](aws-track.md). It costs pennies. This page's Ghidra, `jq`,
> and Splunk steps apply to both tracks.

**Windows users:** run everything inside **WSL2 Ubuntu**. If you don't have
it, open PowerShell as administrator, run `wsl --install`, restart, and open
the "Ubuntu" app. From there the commands below work as written.

---

## The fast path: Docker

If you have Docker, this is all you need to start the lab backend:

```bash
git clone https://github.com/sarasignedin/cloud-ctf-lab.git
cd cloud-ctf-lab
make up
```

`make up` creates your randomized flags and starts the mini-cloud at
`http://127.0.0.1:8099`. Stop it later with `make down`.

**Installing Docker** (free):
- macOS / Windows: install Docker Desktop from docker.com. It's free for
  personal use, small businesses, and education.
- Linux: `sudo apt install docker.io docker-compose-v2` (or follow Docker's
  Engine install guide). Docker Engine is fully free and open source.

That's the only "infrastructure" this lab needs.

---

## The no-Docker path: plain Python

Don't want Docker? The simulator is a single Python file with no external
packages. In one terminal:

```bash
make up-local        # starts the mini-cloud, keeps running (Ctrl-C to stop)
```

Leave that running and use a second terminal to play. You need **Python
3.10 or newer** (`python3 --version`).

---

## Tools for each part of the lab

You don't need everything at once. Install what the stage you're on calls for.

| Tool | What it's for | Needed for | Check |
|---|---|---|---|
| Docker *or* Python 3.10+ | runs the mini-cloud | stages 2–4, blue team | `docker --version` or `python3 --version` |
| A C compiler (gcc/clang) | builds the Stage 1 program | stage 1 | `cc --version` |
| `make` | the short commands | everything | `make --version` |
| Ghidra 12.x + Java (JDK) 21 | reverse engineering | stage 1 | `java -version` shows 21 |
| `uv` | runs pyghidra-mcp | stage 1b (optional) | `uvx --version` |
| `jq` | the no-Splunk log hunts | blue team | `jq --version` |
| Splunk Enterprise (free license) | full analyst experience | blue team (optional) | opens at localhost:8000 |

**macOS:** install [Homebrew](https://brew.sh), then
`brew install jq uv python` and `xcode-select --install` (C compiler + make).
Install a JDK 21 (Temurin from adoptium.net) for Ghidra.

**Ubuntu / WSL2:**

```bash
sudo apt update
sudo apt install -y build-essential jq unzip default-jdk python3
curl -LsSf https://astral.sh/uv/install.sh | sh     # uv, for pyghidra-mcp
```

---

## Install Ghidra (for Stage 1)

1. Download the latest release from
   github.com/NationalSecurityAgency/ghidra (the "PUBLIC" zip).
2. Unzip it somewhere you'll remember, such as `~/tools/`.
3. Add this to your shell profile (`~/.zshrc` on macOS, `~/.bashrc` on
   Ubuntu/WSL), adjusting the folder name, then open a new terminal:

```bash
export GHIDRA_INSTALL_DIR="$HOME/tools/ghidra_12.0_PUBLIC"
```

Test with `ls "$GHIDRA_INSTALL_DIR"`. Launch Ghidra's window later with
`"$GHIDRA_INSTALL_DIR/ghidraRun"`.

> You also have your own fork at `sarasignedin/ghidra`. You can build and use
> that instead, but the official release zip is faster unless you're changing
> Ghidra itself.

---

## That's it

```bash
make up         # start the lab (Docker)
make binary     # build the Stage 1 program
```

Head to [stage1-ghidra.md](stage1-ghidra.md).

When you're done playing, `make down` stops the lab and `make clean` removes
the generated flags, logs, and build output.

---

## Splunk (optional, for the defender side)

You can do the whole blue team with `jq` and skip this. For the real analyst
experience:

1. Install Splunk Enterprise and switch to the **Free license**
   (Settings → Licensing). 500 MB/day is far more than this lab makes.
2. Create an index named `ctf`.
3. Make an app folder `cloud_ctf_lab`, copy `splunk/props.conf` and
   `splunk/macros.conf` into its `local/` subfolder, and restart Splunk.
4. Upload `logs/cloudtrail.ndjson` (Settings → Add Data → Upload) with
   source type `ctf:cloudtrail` and index `ctf`.

Unlike real AWS, the logs here are written instantly as you play, so there's
no 15-minute wait.
