# Stages 2–4: use the key

You've got an AWS access key out of the program. Now you play the attacker
who found it: log in, see what it can do, and work your way deeper.

## First, set up the stolen key as its own login

Keep the stolen key separate from your admin login so you never mix them up.
Make a second profile called `leaked`:

```bash
aws configure --profile leaked      # region us-east-1, output json
```

Paste the access key ID and secret you recovered in Stage 1. Then confirm
AWS accepts them:

```bash
aws sts get-caller-identity --profile leaked
```

If you get `SignatureDoesNotMatch`, the two halves of the secret are in the
wrong order. Go back to Stage 1, hint 4.

**Write down the current time and your public IP** (search "what is my IP").
Later, as the defender, you'll want to recognize your own activity in the logs.

> From here on, add `--profile leaked` to every command so you're acting as
> the attacker, not your admin user.

---

## Stage 2: what can this key do?

**Goal:** `FLAG{lambda-code-tells-all-...}`

The attacker's first question is always "who am I and what am I allowed to
do?" AWS often lets a user read their own permissions.

<details><summary>Hint 1</summary>

Find out your user name (`aws iam get-user`), then list and read the
policies attached directly to that user. The commands are `list-user-policies`
and `get-user-policy`.
</details>

<details><summary>Hint 2</summary>

The policy mentions a Lambda function (a small piece of cloud code). You
can't run it, but you're allowed to **get** it. Look at everything that
comes back, not just the download link.
</details>

<details><summary>Hint 3</summary>

Download the code package from the `Code.Location` link (it expires in about
10 minutes, so be quick) and read the comments in it. Developers leave a lot
in comments.
</details>

---

## Stage 3: move to something more powerful

**Goal:** `FLAG{role-chained-...}`

A **role** is a set of permissions you can temporarily switch into. Doing so
gives you fresh, short-lived keys (they start with `ASIA`).

<details><summary>Hint 1</summary>

The Lambda's code and settings hand you three things: a role to assume, an
`ExternalId` it needs, and a storage bucket. Your own permissions already
allow you to assume that role.
</details>

<details><summary>Hint 2</summary>

`aws sts assume-role` needs a `--role-session-name` (you make one up) and,
here, an `--external-id`. The session name shows up in the logs, so think
about what a real attacker might name it to blend in.
</details>

<details><summary>Hint 3</summary>

You can't list every bucket, but you already know this one's name. List its
contents (there are decoy files to ignore) and read the interesting one.
</details>

---

## Stage 4: grab the prize

**Goal:** `FLAG{secure-string-not-so-secure-...}`

<details><summary>Hint 1</summary>

The notes you just read point to where a "break-glass" secret was moved.
</details>

<details><summary>Hint 2</summary>

That secret is a `SecureString`, meaning it's encrypted at rest. But if your
role is allowed to decrypt it, you just ask for it with decryption turned on
(`--with-decryption`).
</details>

---

## Done?

Check each flag with `make check FLAG=...`. Then **wait about 15 minutes**
(AWS needs time to write the logs) and switch sides:
[blue-team.md](blue-team.md).

---

## Want more after this?

These go beyond the lab. All optional:

- Run the whole chain again from a **different IP or user agent** (for
  example, a small Python script instead of the CLI) and see whether your
  detections can tell the two runs apart.
- Try [Stratus Red Team](https://github.com/DataDog/stratus-red-team),
  which safely performs individual attack techniques so you can study what
  they leave in the logs. Read each one's notes and run its cleanup.
- Point [CloudGoat](https://github.com/RhinoSecurityLabs/cloudgoat) at the
  same sandbox for more scenarios. Some create billable resources like EC2,
  so run `cloudgoat destroy` the moment you finish.
