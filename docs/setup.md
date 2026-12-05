# Setup

This page gets your computer and a practice AWS account ready. Take it one
section at a time. By the end, a single command will build the whole lab.

**Windows users:** do everything inside **WSL2 Ubuntu**, not PowerShell. If
you don't have WSL2 yet, open PowerShell as administrator, run
`wsl --install`, restart, and open the "Ubuntu" app. From there you're on
Linux and the commands below work as written.

---

## 1. A sandbox AWS account

An AWS account is your own private space in Amazon's cloud. Use a
**brand-new account just for this lab**, never a work or personal account
that has real things in it.

1. Go to aws.amazon.com and create a new account. Choose the **Free plan**
   when asked. New accounts get free credits for up to 6 months.
2. **Do not** add this account to an AWS Organization or set up Control
   Tower. Those end the free credits. If you don't know what those are,
   good: just don't turn them on.
3. Turn on **MFA** (two-step login) for the root user. AWS walks you through
   it. Never create "access keys" for the root user.
4. Create a day-to-day admin user for yourself:
   - In the AWS Console, open **IAM → Users → Create user**.
   - Name it `ctf-admin`.
   - Give it the **AdministratorAccess** permission.
   - After it's made, open it, turn on MFA, then go to
     **Security credentials → Create access key → Command Line Interface (CLI)**.
   - Copy the **Access key ID** and **Secret access key**. You'll paste them
     in the next step. (You can only see the secret once.)

> The name `ctf-admin` matters: the Splunk defender rules expect it. If you
> use a different name, change `aws_profile` in your `terraform.tfvars` later.

---

## 2. Install the tools

A "profile" is just a saved login for the AWS command-line tool. Set yours up:

```bash
aws configure --profile ctf-admin
```

It asks four things. Paste your access key ID and secret from step 1, set
the region to `us-east-1`, and set output to `json`.

Check it worked. This should print your account number, not an error:

```bash
aws sts get-caller-identity --profile ctf-admin
```

Now the rest of the tools. Install whichever you're missing:

| Tool | What it's for | How to check it's installed |
|---|---|---|
| AWS CLI v2 | talk to AWS | `aws --version` |
| Terraform ≥ 1.5 | build/remove the lab | `terraform version` |
| Python 3.10+ and `boto3` | helper scripts | `python3 -c "import boto3"` (no output = good) |
| A C compiler (gcc/clang) | build the Stage 1 program | `cc --version` |
| `make` | run the short commands | `make --version` |
| Ghidra 12.x + Java (JDK) 21 | Stage 1 reverse engineering | `java -version` shows 21 |
| `uv` | runs pyghidra-mcp (optional stage) | `uvx --version` |
| `jq` | search logs without Splunk | `jq --version` |
| Splunk Enterprise (free license) | defender side (optional) | opens at localhost:8000 |

**macOS:** install [Homebrew](https://brew.sh), then:

```bash
brew install terraform awscli jq uv python
xcode-select --install          # gives you a C compiler and make
```

For Java 21, install a JDK (such as Temurin 21 from adoptium.net). If you
need `boto3`: `pip3 install boto3`.

**Ubuntu / WSL2:**

```bash
sudo apt update
sudo apt install -y build-essential python3-pip jq unzip default-jdk
pip3 install boto3
curl -LsSf https://astral.sh/uv/install.sh | sh     # installs uv
```

Install Terraform and the AWS CLI v2 from their official pages if `apt`
doesn't have current versions.

---

## 3. Install Ghidra

Ghidra is the reverse-engineering tool for Stage 1.

1. Download the latest release from
   github.com/NationalSecurityAgency/ghidra (the "PUBLIC" zip).
2. Unzip it somewhere you'll remember, such as `~/tools/`.
3. Tell your computer where it lives. Both pyghidra-mcp and one of the
   solver scripts need this. Add this line to your shell profile
   (`~/.zshrc` on macOS, `~/.bashrc` on Ubuntu/WSL), then open a new terminal:

```bash
export GHIDRA_INSTALL_DIR="$HOME/tools/ghidra_12.0_PUBLIC"
```

Adjust the folder name to match what you unzipped. Test it:
`ls "$GHIDRA_INSTALL_DIR"` should list Ghidra's files.

To launch Ghidra's window later, run `"$GHIDRA_INSTALL_DIR/ghidraRun"`.

> You also have your own fork at `sarasignedin/ghidra`. You can build that
> instead (`gradle buildGhidra`, then unzip the result and point
> `GHIDRA_INSTALL_DIR` at it), but the official release zip is faster unless
> you're changing Ghidra itself.

---

## 4. Build the lab

From the repo folder:

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Open `terraform/terraform.tfvars` in any text editor and set your email
address. That's where the budget alert goes.

Then:

```bash
make init      # downloads the AWS plugin for Terraform (one time)
make up         # builds the lab; type "yes" when asked
make binary     # builds the Stage 1 program
```

**Important:** AWS emails you to confirm the budget alert. Click the link in
that email, or the alert can't reach you.

You're ready. Head to [stage1-ghidra.md](stage1-ghidra.md).

---

## 5. Splunk (only for the defender side)

You can skip this until you reach the blue team, and you can skip it
entirely by using the `jq` option instead. If you want the real
analyst experience:

1. Download and install Splunk Enterprise. On first run, switch to the
   **Free license** (Settings → Licensing) if you don't have a dev license.
   The free tier handles 500 MB/day, far more than this lab makes.
2. Create an index named `ctf` (Settings → Indexes → New Index).
3. Make an app folder called `cloud_ctf_lab` under Splunk's `apps` directory,
   and copy `splunk/props.conf` and `splunk/macros.conf` into its `local/`
   subfolder. Restart Splunk.
4. After you've done the attack, wait about 15 minutes, then run `make logs`
   and upload `logs/cloudtrail.ndjson` (Settings → Add Data → Upload) with
   source type `ctf:cloudtrail` and index `ctf`.

The blue team guide explains what to search for once the data is in.
