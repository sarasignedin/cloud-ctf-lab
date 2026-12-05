# Getting started — a one-page checklist

New here? Follow this top to bottom. You can start today with no AWS account
and nothing to pay.

---

## Track A — Stage 1 offline (5 minutes, no AWS, no cost)

Prove the lab works and get the first flag without touching the cloud.

- [ ] Clone the repo and enter it:
  ```bash
  git clone https://github.com/sarasignedin/cloud-ctf-lab.git
  cd cloud-ctf-lab
  ```
- [ ] Install Ghidra + Java 21 (see [docs/setup.md](docs/setup.md#3-install-ghidra)),
      and a C compiler if you don't have one.
- [ ] Build the practice binary (uses a fake key, so no AWS needed):
  ```bash
  make binary-example
  ```
- [ ] Reverse it in Ghidra: open [docs/stage1-ghidra.md](docs/stage1-ghidra.md)
      and work the hints one at a time.
- [ ] Check your flag:
  ```bash
  make check FLAG='FLAG{ghidra-found-me-...}'
  ```
- [ ] **Bonus:** do it again with an AI agent driving Ghidra —
      [docs/pyghidra-mcp.md](docs/pyghidra-mcp.md).

Stuck? [solutions/WALKTHROUGH.md](solutions/WALKTHROUGH.md) has every answer.

---

## Track B — the full cloud lab (set aside ~1 hour)

### One-time setup

- [ ] Create a **brand-new AWS account** on the **Free plan**.
      Not a work account. Do **not** add it to an AWS Organization.
- [ ] Turn on MFA for the root user. Don't make root access keys.
- [ ] Create an IAM user named `ctf-admin` with AdministratorAccess, give it
      an access key, and run:
  ```bash
  aws configure --profile ctf-admin
  aws sts get-caller-identity --profile ctf-admin   # should print your account number
  ```
- [ ] Install the remaining tools: Terraform, AWS CLI v2, Python + boto3, jq.
      Details in [docs/setup.md](docs/setup.md).

### Deploy

- [ ] Set your email for the budget alert:
  ```bash
  cp terraform/terraform.tfvars.example terraform/terraform.tfvars
  # edit the file, set alert_email
  ```
- [ ] Build the lab:
  ```bash
  make init
  make up          # type "yes" when asked
  make binary      # rebuilds Stage 1 with the real lab key
  ```
- [ ] **Click the confirmation link** in the AWS Budgets email.

### Play

- [ ] Stages 2–4, attacker side: [docs/red-team.md](docs/red-team.md)
- [ ] Switch sides and hunt yourself: [docs/blue-team.md](docs/blue-team.md)
- [ ] Bonus AWS hunting on free data: [splunk/botsv3.md](splunk/botsv3.md)

### Clean up (important)

- [ ] When you're done for good:
  ```bash
  make down
  ```
  This deletes everything from AWS. Want to play again later? `make up` and
  `make binary` give you fresh flags.

---

## Will this cost money?

Almost nothing — well under one cent. No EC2, no NAT gateway, nothing that
runs by the hour. A $1 budget alert emails you if anything ever climbs. Full
breakdown: [docs/safety-and-cost.md](docs/safety-and-cost.md).

## Safety reminders

- The binary in `challenge/build/` holds a **real key** to your lab. Never
  upload it anywhere (not even VirusTotal).
- Only attack the account this lab created.

---

## Quick command reference

| Command | What it does |
|---|---|
| `make help` | list every command |
| `make binary-example` | build Stage 1 with a fake key (offline) |
| `make binary` | build Stage 1 with your real lab key |
| `make easy` | easier-to-read build for Ghidra beginners |
| `make mcp` | start pyghidra-mcp for AI-assisted reversing |
| `make check FLAG='...'` | check a flag |
| `make up` / `make down` | build / destroy the AWS lab |
| `make logs` | pull CloudTrail logs for the blue team |
