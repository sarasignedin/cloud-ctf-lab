# cloud-ctf-lab

A self-hosted, open-source cloud CTF that starts in **Ghidra** and ends in
**Splunk**. You reverse a binary that leaked an AWS key, use the key to
pivot through a small, deliberately misconfigured AWS account, then switch
sides and hunt your own attack in CloudTrail.

```
 ┌──────────── RED ────────────────────────────────────────────────────────┐
 │ Stage 1  Ghidra / pyghidra-mcp   pk-updater binary -> XOR'd AWS key     │
 │ Stage 2  Enumeration             key reads its own policy, pulls Lambda │
 │ Stage 3  Pivot                   Lambda leaks role ARN + ExternalId     │
 │ Stage 4  Loot                    role reads S3 notes + SecureString     │
 └─────────────────────────────────────────────────────────────────────────┘
                 every API call ──► CloudTrail ──► S3 ──► Splunk / jq
 ┌──────────── BLUE ───────────────────────────────────────────────────────┐
 │ Build the timeline, write detections D1–D7, RBA-style risk rollup       │
 └─────────────────────────────────────────────────────────────────────────┘
```

Four flags, each `FLAG{...}`, randomized per deployment so this repo
doesn't spoil them. Check one with `make check FLAG='FLAG{...}'`.

## Cost and safety in one paragraph

Everything runs in **one standalone sandbox AWS account** (never a work
account, never inside an AWS Organization, which voids Free Tier credits).
There is no EC2, no NAT gateway, and no always-on compute. Expect pennies
or nothing. A $1 budget alert is part of the deploy. The leaked key can only
reach lab resources. `make down` removes all of it. Details in
[docs/safety-and-cost.md](docs/safety-and-cost.md).

## Quick start

```bash
# 0. prerequisites: docs/setup.md (AWS CLI profile "ctf-admin", Terraform,
#    a C compiler, Python 3.10+, Ghidra 12.x + JDK 21, uv, jq, Splunk optional)

cp terraform/terraform.tfvars.example terraform/terraform.tfvars   # set your email
make init up          # deploy (~1 min); confirm the budget email AWS sends
make binary           # builds challenge/build/pk-updater with the live key
```

Then play:

| Stage | Start here |
|---|---|
| 1. Reverse the binary | [docs/stage1-ghidra.md](docs/stage1-ghidra.md) |
| 1b. Same thing, agent-assisted with **pyghidra-mcp** | [docs/pyghidra-mcp.md](docs/pyghidra-mcp.md) |
| 2–4. Use the key | [docs/red-team.md](docs/red-team.md) |
| Blue team | [docs/blue-team.md](docs/blue-team.md) |
| Bonus: BOTS v3 AWS hunting | [splunk/botsv3.md](splunk/botsv3.md) |

When you're done: **`make down`**.

No AWS yet? `make binary-example` builds Stage 1 with AWS's documentation
example key so you can practice the Ghidra part fully offline.

## Repo layout

```
terraform/        the vulnerable account + CloudTrail + budget
challenge/        updater.c (Stage 1 source; secrets are generated, never committed)
scripts/          build, flag check, log collector, pyghidra-mcp launcher
.mcp.json         pyghidra-mcp wired up for Claude Code (stdio)
splunk/           props/macros, detections D1–D7, jq equivalents, BOTS v3 prompts
docs/             player guides, no spoilers
solutions/        SPOILERS: walkthrough, keyhunt solver, PyGhidra + Ghidra scripts
```

## Rules of the road

- `challenge/build/` holds a binary with a **live** key. It's gitignored.
  Don't upload it anywhere public, including VirusTotal.
- Terraform state holds the key and flags. It's gitignored too.
- Only attack the account this lab deployed.

## License

MIT (intended). Add the LICENSE file from GitHub: **Add file → Create new
file → name it `LICENSE` → Choose a license template → MIT**.
