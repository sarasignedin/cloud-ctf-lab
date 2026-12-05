# Setup

## 1. A sandbox AWS account

Use a **brand-new account just for this lab**.

1. Sign up at aws.amazon.com and choose the **Free plan**. New accounts get
   Free Tier credits for up to 6 months.
2. Do **not** add the account to an AWS Organization or set up Control
   Tower. Doing that ends the Free plan and expires the credits.
3. Turn on MFA for the root user. Never create root access keys.
4. Create an IAM user `ctf-admin` with `AdministratorAccess`, turn on MFA,
   and create an access key for the CLI:

```bash
aws configure --profile ctf-admin      # region us-east-1
aws sts get-caller-identity --profile ctf-admin
```

The Splunk macro `ctf_expected_admins` assumes that name. If you pick a
different one, edit `splunk/macros.conf`.

## 2. Tools

| Tool | Why | Check |
|---|---|---|
| Terraform ≥ 1.5 | deploys the lab | `terraform version` |
| AWS CLI v2 | attacker + admin | `aws --version` |
| Python 3.10+ and `boto3` | log collector | `python3 -c "import boto3"` |
| C compiler (gcc/clang) | builds Stage 1 | `cc --version` |
| Ghidra 12.x + JDK 21 | Stage 1 | `ghidraRun` |
| uv | runs pyghidra-mcp | `uvx --version` |
| jq | log hunting without Splunk | `jq --version` |
| Splunk Enterprise (free license) | blue team | optional |

On macOS: `brew install terraform awscli jq uv` and a JDK 21 from Adoptium.

Set `GHIDRA_INSTALL_DIR` to the folder you unzipped Ghidra into. Add it to
your shell profile, because both pyghidra-mcp and the PyGhidra solver need it:

```bash
export GHIDRA_INSTALL_DIR="$HOME/tools/ghidra_12.0_PUBLIC"
```

Your own fork (`sarasignedin/ghidra`) works too. Build it with
`gradle buildGhidra`, unzip the result from `build/dist/`, and point
`GHIDRA_INSTALL_DIR` at it. The official release zip is the faster option
unless you're changing Ghidra itself.

## 3. Deploy

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
$EDITOR terraform/terraform.tfvars
make init up
make binary
```

Confirm the AWS Budgets email so the alert actually reaches you.

## 4. Splunk (blue team)

1. Install Splunk Enterprise locally and switch to the Free license if you
   don't have a dev license (500 MB/day is plenty).
2. Create index `ctf`.
3. Create an app folder `cloud_ctf_lab`, then copy `splunk/props.conf` and
   `splunk/macros.conf` into its `local/` folder. Restart Splunk.
4. After your attack run, wait ~15 minutes, then `make logs` and upload
   `logs/cloudtrail.ndjson` with sourcetype `ctf:cloudtrail`, index `ctf`.

To get logs in continuously instead, use the Splunk Add-on for AWS with an
SQS-based S3 input on the trail bucket. That takes more setup and isn't
needed for the lab.
