# The real-AWS track

Want to run the lab against genuine AWS instead of the local simulator? This
track deploys the same four-stage chain into a real AWS account with
Terraform, so you use the real `aws` CLI and real CloudTrail.

**Cost:** pennies. No EC2, no NAT gateway — just IAM, one Lambda (never
invoked), S3, SSM parameters, and CloudTrail. A $1 budget alert is deployed
too. See [safety-and-cost.md](safety-and-cost.md) for the line-by-line
breakdown. A new account's free credits cover it many times over.

**Prefer no account, no card?** Use the local track instead — it's the
default and it's free. See the main [README](../README.md).

---

## 1. A sandbox AWS account

Use a **brand-new account just for this lab**, never a work account.

1. Sign up at aws.amazon.com and choose the **Free plan** when asked.
2. Do **not** add the account to an AWS Organization or set up Control
   Tower — that ends the free credits. (If you don't know what those are,
   good — just don't turn them on.)
3. Turn on MFA (two-step login) for the root user; don't create root access
   keys.
4. Create your day-to-day admin user. In the AWS Console:
   - **IAM → Users → Create user**, name it `ctf-admin`.
   - Attach the **AdministratorAccess** permission.
   - Open the user, turn on MFA, then **Security credentials → Create access
     key → Command Line Interface (CLI)**. Copy the **Access key ID** and
     **Secret access key** (the secret is shown only once).
5. Point the CLI at it. Install the AWS CLI v2 and Terraform ≥ 1.5 first (see
   [setup.md](setup.md) for how), then:

```bash
aws configure --profile ctf-admin      # region: us-east-1   output: json
aws sts get-caller-identity --profile ctf-admin    # should print your account number
```

> **Keep the region as `us-east-1`** — it matches the lab's default. If you
> pick another region, set `region` in `terraform/terraform.tfvars` to match.

---

## 2. Deploy

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
$EDITOR terraform/terraform.tfvars      # set your alert email

make aws-init
make aws-up          # type "yes"; ~1 minute
make aws-binary      # builds Stage 1 with the real leaked key
```

Confirm the AWS Budgets email so the alert can reach you.

---

## 3. Play

- **Stage 1** is identical to the local track: reverse
  `challenge/build/pk-updater` in Ghidra ([stage1-ghidra.md](stage1-ghidra.md),
  [pyghidra-mcp.md](pyghidra-mcp.md)).
- **Stages 2–4** use the real `aws` CLI. Every command in
  [red-team.md](red-team.md) maps directly — swap `./labctl` for `aws` and add
  `--profile leaked`. The full command list is in
  [../solutions/WALKTHROUGH.md](../solutions/WALKTHROUGH.md) (it shows both
  forms). Put the recovered key in a `leaked` profile:

```bash
aws configure --profile leaked
aws sts get-caller-identity --profile leaked
```

---

## 4. Blue team

Real CloudTrail takes about 15 minutes to deliver the first logs to S3. Then:

```bash
make aws-logs        # pulls CloudTrail from S3 -> logs/cloudtrail.ndjson
```

From there the hunts are the same as the local track
([blue-team.md](blue-team.md)): `make hunt` for jq, or upload to Splunk.

---

## 5. Tear down (important)

```bash
make aws-down
```

This destroys everything Terraform created and deletes the built binary.
Leaving it up costs almost nothing, but tidy is better.
