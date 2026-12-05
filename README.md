# cloud-ctf-lab

**A free, hands-on cloud security game that runs entirely on your own
machine.** No AWS account, no credit card, no phone number. Clone it, start
it with Docker, play. Share it with anyone the same way.

You play both sides of a real-world style breach:

- **Attacker (red team):** you find a password hidden inside a program,
  then use it to break deeper into a cloud account.
- **Defender (blue team):** you go back through the logs and catch
  yourself, the same way a security analyst would.

No prior reverse-engineering or cloud-hacking experience is needed. Every
stage has hints you can open one at a time, and there's a full walkthrough
if you get stuck.

> **New here? Start with [GETTING_STARTED.md](GETTING_STARTED.md)** — a
> one-page checklist. The first stage takes about 5 minutes.

### Two ways to run it

- **Local track (default, free):** the whole cloud runs on your own machine
  as a tiny **mini-cloud** simulator that speaks the same API shapes,
  enforces the same permissions, and writes the same CloudTrail-style logs.
  Runs in Docker or plain Python. No account, no card — ideal for sharing.
- **Real-AWS track (optional, pennies):** deploy the same chain into a real
  AWS account with Terraform and use the real `aws` CLI and real CloudTrail.
  See [docs/aws-track.md](docs/aws-track.md).

The attack techniques and the log-hunting are identical either way; only the
backend differs. Stage 1 (Ghidra) is the same on both.

---

## Contents

1. [What you'll learn](#what-youll-learn)
2. [How the game works](#how-the-game-works)
3. [Words you'll see a lot](#words-youll-see-a-lot)
4. [Quick start](#quick-start)
5. [Where to go for each stage](#where-to-go-for-each-stage)
6. [What's in this repo](#whats-in-this-repo)
7. [Sharing it with others](#sharing-it-with-others)
8. [Rules of the road](#rules-of-the-road)
9. [License](#license)

---

## What you'll learn

- **Reverse engineering basics** with Ghidra, the free tool the NSA released
  for taking compiled programs apart.
- **AI-assisted reverse engineering** with pyghidra-mcp, which lets an AI
  agent such as Claude drive Ghidra for you.
- **How cloud attackers think:** "who am I, what can I do, where can I go next."
- **How defenders catch them** with CloudTrail logs, Splunk searches, and
  detection rules.
- **How to fix it:** you write the remediation and prove it works.

Plan on roughly 1–2 hours for the attacker side and 1–2 hours for the
defender side. Stage 1 can take longer if Ghidra is new to you. That's normal.

---

## How the game works

There are **four flags** to find. A flag is a secret text that looks like
`FLAG{something-here}`. Each install generates its own flags, so nobody can
copy answers.

```
 ┌──────────── RED (attacker) ─────────────────────────────────────────────┐
 │ Stage 1  Ghidra / pyghidra-mcp   pk-updater binary -> XOR'd key          │
 │ Stage 2  Enumeration             key reads its own policy, pulls Lambda  │
 │ Stage 3  Pivot                   Lambda leaks role + ExternalId          │
 │ Stage 4  Loot                    role reads S3 notes + SecureString      │
 └─────────────────────────────────────────────────────────────────────────┘
          every call ──► mini-cloud ──► logs/cloudtrail.ndjson ──► Splunk / jq
 ┌──────────── BLUE (defender) ────────────────────────────────────────────┐
 │ Build the timeline, write detections D1–D7, RBA-style risk rollup       │
 └─────────────────────────────────────────────────────────────────────────┘
```

| Stage | What happens | Flag you get |
|---|---|---|
| **1. Reverse the program** | A company's "updater" program was leaked. It has a cloud key hidden (scrambled) inside it. You open it in Ghidra and un-scramble the key. | `FLAG{ghidra-found-me-...}` |
| **2. Look around** | You log in to the mini-cloud with the stolen key and ask what it can do. It can download the code of a cloud function (Lambda). | `FLAG{lambda-code-tells-all-...}` |
| **3. Move sideways** | That function's settings reveal how to switch into a more powerful role. You switch, then read a private storage bucket. | `FLAG{role-chained-...}` |
| **4. Grab the prize** | Notes in the bucket point you to an "encrypted" secret. Your new role can decrypt it. | `FLAG{secure-string-not-so-secure-...}` |
| **Blue team** | Every move was logged. You search those logs, rebuild the timeline, and write detection rules. | Your own detections |

Check a flag with `make check FLAG='FLAG{...}'`.

---

## Words you'll see a lot

| Word | What it means here |
|---|---|
| **The mini-cloud** | The local simulator this lab runs instead of real AWS. Starts with `make up`. |
| **labctl** | The lab's stand-in for the AWS command-line tool. Same commands, talks to the mini-cloud. |
| **Access key** | A username-and-password pair for programs. The ID starts with `AKIA`; a temporary one starts with `ASIA`. |
| **IAM** | The permission system: who can do what. |
| **Role** | A set of permissions you temporarily "switch into" (assume), giving short-lived keys. |
| **ExternalId** | An extra value some roles require before you can assume them. |
| **Lambda** | A small piece of cloud code that runs with no server to manage. |
| **S3 / bucket** | Cloud file storage. A bucket is like a folder. |
| **SSM Parameter / SecureString** | A place to store settings. A SecureString is encrypted, but anyone allowed to decrypt it can read it. |
| **CloudTrail** | The security camera: a log of every action taken. |
| **Docker** | A free tool that runs the mini-cloud in a container, so setup is one command. |
| **Ghidra** | A free reverse-engineering tool. It turns a compiled program back into readable, C-like code. |
| **Binary** | A compiled program, the file you actually run. |
| **XOR** | A simple way to scramble bytes. Scrambling again with the same key unscrambles them. |
| **MCP / pyghidra-mcp** | MCP lets AI tools use other programs. pyghidra-mcp lets an AI agent drive Ghidra. |
| **Splunk / SPL / jq** | A log search tool (free license) / its search language / a no-Splunk command-line alternative. |
| **Red team / blue team** | Attacker side / defender side. |

---

## Quick start

```bash
git clone https://github.com/sarasignedin/cloud-ctf-lab.git
cd cloud-ctf-lab

make up          # start the mini-cloud in Docker (no account, no cost)
make binary      # build the Stage 1 program
```

No Docker? Use `make up-local` instead (plain Python, keep it running in its
own terminal). Full details and the no-Docker path:
[docs/setup.md](docs/setup.md).

Then play, starting with [Stage 1](docs/stage1-ghidra.md).

When you're done: `make down` to stop, `make clean` to wipe generated files.

**Want to try Stage 1 right now with nothing installed but Ghidra?**
`make binary-example` builds it with a fake key, fully offline.

**Prefer real AWS?** `make aws-init && make aws-up && make aws-binary` — full
steps in [docs/aws-track.md](docs/aws-track.md).

---

## Where to go for each stage

| Stage | Guide |
|---|---|
| 1. Reverse the program in Ghidra | [docs/stage1-ghidra.md](docs/stage1-ghidra.md) |
| 1b. Do it again with an AI agent (**pyghidra-mcp**) | [docs/pyghidra-mcp.md](docs/pyghidra-mcp.md) |
| 2–4. Use the stolen key (with `labctl`) | [docs/red-team.md](docs/red-team.md) |
| Blue team: catch yourself in the logs | [docs/blue-team.md](docs/blue-team.md) |
| Optional: run the whole thing on real AWS | [docs/aws-track.md](docs/aws-track.md) |
| Bonus: practice on real AWS data (BOTS v3) | [splunk/botsv3.md](splunk/botsv3.md) |
| Stuck? Full answers (spoilers!) | [solutions/WALKTHROUGH.md](solutions/WALKTHROUGH.md) |

**Tip:** open hints one at a time. Struggling a bit is where the learning happens.

### Handy commands

| Command | What it does |
|---|---|
| `make up` / `make down` | start / stop the mini-cloud (Docker) |
| `make up-local` | start it with plain Python instead |
| `make binary` | build the Stage 1 program |
| `make binary-example` | build it with a fake key (fully offline) |
| `make easy` | beginner build that's easier to read in Ghidra |
| `make mcp` | start pyghidra-mcp for AI-assisted reversing |
| `make check FLAG='FLAG{...}'` | check a flag |
| `make hunt` | run the blue-team log hunts |
| `make playthrough` | self-test: play all four stages automatically |
| `make clean` | remove generated flags, logs, and build output |

---

## What's in this repo

```
cloud-sim/        LOCAL track: the mini-cloud server + its generated state (your flags)
labctl            the lab's AWS-CLI stand-in, used for stages 2–4 on the local track
terraform/        AWS track: the same chain as real AWS resources + CloudTrail + budget
challenge/        updater.c (Stage 1 source; the key is generated, never committed)
scripts/          seed, build, flag check, playthrough self-test, CloudTrail collector, mcp launcher
Dockerfile        }
docker-compose.yml } one-command local startup
.mcp.json         pyghidra-mcp wired up for Claude Code
splunk/           Splunk settings, detections D1–D7, jq versions, BOTS v3 prompts
docs/             step-by-step player guides (no spoilers), incl. aws-track.md
solutions/        SPOILERS: walkthrough, key-recovery scripts for Python, PyGhidra and Ghidra
```

---

## Sharing it with others

Because there's no cloud account or cost, sharing is just sharing the repo.
Anyone can:

```bash
git clone <your fork or this repo>
cd cloud-ctf-lab
make up && make binary
```

Each person gets their own randomized flags. Nothing they do touches any real
account or costs anyone money. Good for a study group, a class, or a team
lunch-and-learn.

---

## Rules of the road

- `challenge/build/` holds a program with the key to your lab, and
  `cloud-sim/state.json` holds the answer flags. Git is set to ignore both.
- The lab only ever talks to the simulator on your own machine. These
  techniques are for this lab — using them on systems you don't own is illegal.

---

## License

Released under the [MIT License](LICENSE). You're free to use, change, and
share it.
