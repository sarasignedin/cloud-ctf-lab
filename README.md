# cloud-ctf-lab

**A free, hands-on cloud security game you run in your own AWS account.**

You play both sides of a real-world style breach:

- **Attacker (red team):** you find a password hidden inside a program,
  then use it to break deeper into a cloud account.
- **Defender (blue team):** you go back through the logs and catch
  yourself, the same way a security analyst would.

No prior reverse-engineering or AWS hacking experience is needed. Every
stage has hints you can open one at a time, and there's a full walkthrough
if you get stuck.

> **New here? Start with [GETTING_STARTED.md](GETTING_STARTED.md)** — a
> one-page checklist. You can do the first stage in 5 minutes with no AWS
> account and nothing to pay.

---

## Contents

1. [What you'll learn](#what-youll-learn)
2. [How the game works](#how-the-game-works)
3. [Words you'll see a lot](#words-youll-see-a-lot)
4. [Is this safe? Will it cost money?](#is-this-safe-will-it-cost-money)
5. [What you need before starting](#what-you-need-before-starting)
6. [Step-by-step: your first run](#step-by-step-your-first-run)
7. [Where to go for each stage](#where-to-go-for-each-stage)
8. [Cleaning up when you're done](#cleaning-up-when-youre-done)
9. [Troubleshooting](#troubleshooting)
10. [What's in this repo](#whats-in-this-repo)
11. [Rules of the road](#rules-of-the-road)
12. [License](#license)

---

## What you'll learn

- **Reverse engineering basics** with Ghidra, the free tool the NSA released
  for taking compiled programs apart.
- **AI-assisted reverse engineering** with pyghidra-mcp, which lets an AI
  agent such as Claude drive Ghidra for you.
- **How cloud attackers think:** "who am I, what can I do, where can I go next."
- **How defenders catch them** with AWS CloudTrail logs, Splunk searches,
  and detection rules.
- **How to fix it:** you write the remediation and prove it works.

Plan on roughly 1–2 hours for the attacker side and 1–2 hours for the
defender side. Stage 1 can take longer if Ghidra is new to you, and that's normal.

---

## How the game works

There are **four flags** to find. A flag is a secret text that looks like
`FLAG{something-here}`. Each new deployment generates its own flags, so
nobody can copy answers from this repo.

```
 ┌──────────── RED (attacker) ─────────────────────────────────────────────┐
 │ Stage 1  Ghidra / pyghidra-mcp   pk-updater binary -> XOR'd AWS key     │
 │ Stage 2  Enumeration             key reads its own policy, pulls Lambda │
 │ Stage 3  Pivot                   Lambda leaks role ARN + ExternalId     │
 │ Stage 4  Loot                    role reads S3 notes + SecureString     │
 └─────────────────────────────────────────────────────────────────────────┘
                 every API call ──► CloudTrail ──► S3 ──► Splunk / jq
 ┌──────────── BLUE (defender) ────────────────────────────────────────────┐
 │ Build the timeline, write detections D1–D7, RBA-style risk rollup       │
 └─────────────────────────────────────────────────────────────────────────┘
```

The story in plain English:

| Stage | What happens | Flag you get |
|---|---|---|
| **1. Reverse the program** | A company's "updater" program was leaked. It has an AWS key hidden (scrambled) inside it. You open it in Ghidra and un-scramble the key. | `FLAG{ghidra-found-me-...}` |
| **2. Look around** | You log in to AWS with the stolen key and ask what it's allowed to do. It can download the code of a cloud function (Lambda). | `FLAG{lambda-code-tells-all-...}` |
| **3. Move sideways** | That function's settings reveal how to switch into a more powerful role. You switch, then read a private storage bucket. | `FLAG{role-chained-...}` |
| **4. Grab the prize** | Notes in the bucket point you to an "encrypted" secret. Your new role can decrypt it. | `FLAG{secure-string-not-so-secure-...}` |
| **Blue team** | AWS recorded everything you did. You search those logs, rebuild the attack timeline, and write detection rules. | Your own detections |

To check a flag, run `make check FLAG='FLAG{...}'`. It tells you which stage
the flag belongs to without showing you the answers.

---

## Words you'll see a lot

| Word | What it means here |
|---|---|
| **AWS** | Amazon Web Services, Amazon's cloud. You rent computers, storage, and so on. |
| **AWS account** | Your own private space in AWS. This lab uses a brand-new one made just for practice. |
| **Access key** | A username-and-password pair for programs. The ID starts with `AKIA`, and there's a 40-character secret. Whoever has both can act as that user. |
| **IAM** | AWS's permission system: who can do what. |
| **Role** | A set of permissions you can temporarily "switch into" (assume). It gives you short-lived keys starting with `ASIA`. |
| **ExternalId** | An extra value some roles require before you can assume them. |
| **Lambda** | A small piece of code that AWS runs for you, with no server to manage. |
| **S3 / bucket** | AWS file storage. A bucket is like a folder in the cloud. |
| **SSM Parameter / SecureString** | AWS's place to store settings. A SecureString is encrypted, but anyone allowed to decrypt it can read it. |
| **CloudTrail** | AWS's security camera. It logs every action taken in the account. |
| **Terraform** | A tool that builds cloud resources from text files. One command sets up the whole lab, and one command removes it. |
| **Ghidra** | A free reverse-engineering tool. It turns a compiled program back into readable, C-like code. |
| **Binary** | A compiled program, the file you actually run. |
| **XOR** | A simple way to scramble bytes. Scrambling again with the same key unscrambles them. |
| **MCP / pyghidra-mcp** | MCP lets AI tools use other programs. pyghidra-mcp lets an AI agent drive Ghidra. |
| **Splunk** | A log search tool security teams use. It has a free license. |
| **SPL** | Splunk's search language. |
| **jq** | A small command-line tool for searching JSON. It's the no-Splunk option. |
| **Red team / blue team** | Attacker side / defender side. |

---

## Is this safe? Will it cost money?

**Short answer: it's built to be safe and almost free, if you follow the setup.**

- Everything runs in **one brand-new AWS account** used only for this lab.
  **Never use a work account** or an account with anything else in it.
- **Don't add that account to an AWS Organization.** Doing so ends the
  free credits.
- The lab has no virtual machines (EC2), no NAT gateways, and nothing else
  that runs around the clock and bills by the hour. Expect pennies, or nothing.
- The deploy creates a **$1 budget alert** that emails you if anything
  starts costing money.
- The "stolen" key can only reach this lab's own resources. Even if it
  leaked, someone could only see the lab's flags.
- One command, `make down`, deletes everything.

The full details are in [docs/safety-and-cost.md](docs/safety-and-cost.md).

---

## What you need before starting

You need a computer running **macOS, Linux, or Windows with WSL2** (Windows
users: run everything inside WSL2 Ubuntu). [docs/setup.md](docs/setup.md)
covers installing each tool.

| Tool | What it's for | Needed for |
|---|---|---|
| A new AWS account (Free plan) | where the lab runs | stages 2–4, blue team |
| AWS CLI v2 | talk to AWS from the terminal | stages 2–4 |
| Terraform 1.5 or newer | build and remove the lab | setup |
| Python 3.10+ and `boto3` | helper scripts | setup, blue team |
| A C compiler (`gcc` or `clang`) | build the Stage 1 program | stage 1 |
| `make` | short commands like `make up` | everything |
| Ghidra 12.x + Java (JDK) 21 | reverse engineering | stage 1 |
| `uv` | runs pyghidra-mcp | stage 1b (optional) |
| `jq` | search logs without Splunk | blue team |
| Splunk Enterprise (free license) | search logs like a SOC analyst | blue team (optional) |

**No AWS account yet?** You can still do all of Stage 1 offline. Run
`make binary-example` and skip ahead to the Stage 1 guide.

---

## Step-by-step: your first run

Run these from a terminal. Lines starting with `#` are comments. You don't
type those.

**1. Get the code.**

```bash
git clone https://github.com/sarasignedin/cloud-ctf-lab.git
cd cloud-ctf-lab
```

**2. Set up AWS and the tools.** Follow [docs/setup.md](docs/setup.md). When
you're done, this command should print your account number instead of an error:

```bash
aws sts get-caller-identity --profile ctf-admin
```

**3. Tell the lab your email** (for the budget alert):

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# open terraform/terraform.tfvars in any text editor and change the email
```

**4. Build the lab in AWS.** This takes about a minute. Type `yes` when
Terraform asks.

```bash
make init
make up
```

Then check your inbox and **click the confirmation link from AWS
Budgets**. Otherwise the alert can't reach you.

**5. Build the Stage 1 program.**

```bash
make binary
```

You should see `built challenge/build/pk-updater (stripped)`. New to Ghidra?
Run `make easy` instead. It builds a version that's easier to read.

**6. Play.** Start with [Stage 1](docs/stage1-ghidra.md) and keep going.

---

## Where to go for each stage

| Stage | Guide |
|---|---|
| 1. Reverse the program in Ghidra | [docs/stage1-ghidra.md](docs/stage1-ghidra.md) |
| 1b. Do it again with an AI agent using **pyghidra-mcp** | [docs/pyghidra-mcp.md](docs/pyghidra-mcp.md) |
| 2–4. Use the stolen key in AWS | [docs/red-team.md](docs/red-team.md) |
| Blue team: catch yourself in the logs | [docs/blue-team.md](docs/blue-team.md) |
| Bonus: practice AWS hunting on Splunk's free BOTS v3 data | [splunk/botsv3.md](splunk/botsv3.md) |
| Stuck? Full answers (spoilers!) | [solutions/WALKTHROUGH.md](solutions/WALKTHROUGH.md) |

**Tip:** open hints one at a time. Struggling a bit is where the learning happens.

### Handy commands

| Command | What it does |
|---|---|
| `make help` | list all commands |
| `make binary` | build the Stage 1 program with your lab's real key |
| `make binary-example` | build it with a fake key (works offline, no AWS) |
| `make easy` | beginner build that's easier to read in Ghidra |
| `make mcp` | start pyghidra-mcp so an AI agent can use Ghidra |
| `make check FLAG='FLAG{...}'` | check whether a flag is correct |
| `make logs` | download the CloudTrail logs for the blue team |
| `make down` | **delete everything** from AWS |

---

## Cleaning up when you're done

```bash
make down
```

Type `yes` when asked. This deletes everything the lab created in AWS,
plus the Stage 1 program on your computer. Want to play again later? Run
`make up` and `make binary`. You'll get brand-new flags.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Unable to locate credentials` or `profile not found` | Finish the AWS CLI step in [docs/setup.md](docs/setup.md). The profile must be named `ctf-admin`, or change `aws_profile` in `terraform.tfvars`. |
| `make: command not found` | Install `make` (macOS: `xcode-select --install`; Ubuntu/WSL: `sudo apt install build-essential`). |
| `cc: command not found` | Same as above. It installs a C compiler. |
| `terraform output` errors when running `make binary` | Run `make up` first. Or use `make binary-example` to practice offline. |
| Ghidra won't start | Install JDK 21 and make sure `java -version` shows 21. |
| pyghidra-mcp seems to hang | The first start analyzes the program and takes a minute or two. In stdio mode it prints nothing while it waits, which is normal. Check that `GHIDRA_INSTALL_DIR` is set. |
| `SignatureDoesNotMatch` when using the stolen key | The two halves of the secret are in the wrong order. Check which part the program copies first. |
| No logs from `make logs` | CloudTrail takes about 15 minutes to deliver logs. Wait and try again. |
| Budget email says you're spending money | Something outside the lab is running. Check AWS Billing → Cost Explorer, grouped by service. |

---

## What's in this repo

```
terraform/        builds the vulnerable AWS setup, CloudTrail logging, and the $1 budget
challenge/        updater.c, the Stage 1 program (its secrets are generated, never saved here)
scripts/          build, flag checker, log downloader, pyghidra-mcp launcher
.mcp.json         connects pyghidra-mcp to Claude Code automatically
splunk/           Splunk settings, detection searches D1–D7, jq versions, BOTS v3 practice
docs/             step-by-step player guides (no spoilers)
solutions/        SPOILERS: full walkthrough, key-recovery scripts for Python, PyGhidra and Ghidra
```

---

## Rules of the road

- `challenge/build/` holds a program with a **real, working key** to your
  lab. Git is set to ignore it. **Never upload that program anywhere**
  (including VirusTotal, chat apps, or public sandboxes).
- Terraform's state files also contain the key and flags. Git ignores them too.
- Only attack the AWS account this lab created. Using these techniques on
  accounts you don't own is illegal.

---

## License

Released under the [MIT License](LICENSE). You're free to use, change, and
share it.
