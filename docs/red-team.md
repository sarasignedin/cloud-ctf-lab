# Stages 2–4: use the key

Put what you recovered in its own profile. Keep it apart from your admin
profile:

```bash
aws configure --profile leaked     # region us-east-1, output json
aws sts get-caller-identity --profile leaked
```

Write down the time and your public IP. The blue team (you, later) will want
to know.

## Stage 2: what can this key do?

**Goal:** flag 2, `FLAG{lambda-code-tells-all-...}`

<details><summary>Hint 1</summary>

IAM users can often read their **own** policies. Find your user name, then
list and read its inline policies.
</details>

<details><summary>Hint 2</summary>

The policy names a Lambda function. You can't invoke it, but you can *get*
it. What comes back besides the code download URL?
</details>

<details><summary>Hint 3</summary>

Download the package from `Code.Location` (the presigned URL expires in
about 10 minutes) and read the comments.
</details>

## Stage 3: pivot

**Goal:** flag 3, `FLAG{role-chained-...}`

<details><summary>Hint 1</summary>

The Lambda's code and configuration tell you a role, an ExternalId, and a
bucket. Your own policy already allows `sts:AssumeRole` on that role.
</details>

<details><summary>Hint 2</summary>

`aws sts assume-role` needs `--role-session-name`. Pick something. The blue
team will see it, so think about what a real attacker would choose.
</details>

<details><summary>Hint 3</summary>

You can't list all buckets, but you already know the bucket name. List it
recursively. There are decoys.
</details>

## Stage 4: loot

**Goal:** flag 4, `FLAG{secure-string-not-so-secure-...}`

<details><summary>Hint 1</summary>

The incident notes tell you where the break-glass value went.
</details>

<details><summary>Hint 2</summary>

`SecureString` is encrypted at rest. If you have `ssm:GetParameter` plus
KMS decrypt through SSM, you just ask for `--with-decryption`.
</details>

## Done?

`make check FLAG=...` for each one. Then wait ~15 minutes and go to
[blue-team.md](blue-team.md).

## Stretch goals

- Do the whole chain again from a different IP or user agent (for example
  with `AWS_EXECUTION_ENV=` or a boto3 script) and see whether your
  detections tell the two runs apart.
- Try [Stratus Red Team](https://github.com/DataDog/stratus-red-team)
  techniques in the same account. Most are free to detonate. Read each one's
  cost notes first and run its cleanup.
- Point [CloudGoat](https://github.com/RhinoSecurityLabs/cloudgoat) at
  this sandbox for more scenarios. Some create EC2 instances, so
  `cloudgoat destroy` the moment you finish.
