# Blue team: catch yourself

You just broke into the account. Now switch hats and become the security
analyst who has to figure out what happened, using only the logs. This is
what a lot of real cloud security work actually looks like.

The only evidence you have is **CloudTrail**, AWS's record of every action
taken in the account.

---

## Step 1: get the logs

```bash
# wait ~15 minutes after your attack so AWS has delivered the logs
make logs
```

That saves them to `logs/cloudtrail.ndjson` (one event per line).

**If you installed Splunk:** upload that file with source type
`ctf:cloudtrail` and index `ctf` (see
[setup.md](setup.md#5-splunk-only-for-the-defender-side)). Then search using
`splunk/detections.spl`.

**If you skipped Splunk:** use the `jq` version, which needs no setup:

```bash
splunk/jq-hunts.sh logs/cloudtrail.ndjson
```

---

## Step 2: investigate

Answer each question with a search, not from memory of what you did. That's
the discipline: the logs are your only source of truth.

1. Which long-term key (`AKIA...`) was used by someone other than the admin?
   What was its very **first** action, and when?
2. What source IP and user agent did it use? Did either ever change?
3. List every "looking around" call it made, in order. Which failed?
4. Which Lambda function was pulled, and did the attacker get the actual
   **code**, or only the configuration?
5. Which role was assumed? What session name did the attacker pick? Was an
   ExternalId used?
6. What temporary key (`ASIA...`) did that role hand back? List everything
   done with it.
7. Which files in S3 were read? Were the decoys read too?
8. Which secret parameter was decrypted?
9. How many minutes passed between the first use of the stolen key and the
   secret being read?
10. Write a one-paragraph incident summary: how they got in, what they
    looked at, how they gained more access, what they took, and what to fix.

The `jq-hunts.sh` output is grouped to help with most of these. In Splunk,
each detection below answers some of them.

---

## Step 3: the detection rules

`splunk/detections.spl` has seven saved searches, D1 through D7. For each one:

- Run it and confirm it catches your attack.
- Think of **one false alarm** it might cause in a real company, and adjust
  it so that wouldn't trip it.
- Map it to a technique in MITRE ATT&CK for Cloud (for example T1552.001
  "credentials in files," T1087.004 "cloud account discovery," T1078.004
  "valid cloud accounts"). ATT&CK is the industry's shared vocabulary for
  attacker behavior.

**D4 is the one worth mastering.** It follows the temporary `ASIA` key from
the moment the role was assumed through every single thing that session did.
Connecting "this user assumed this role and then did these things" is the
heart of investigating this kind of attack.

**D7 is a mini version of risk-based alerting (RBA).** Instead of firing on
any single event, it adds up risk points for each suspicious behavior by the
same user, and only alerts when the total crosses a line. That's how modern
SOCs cut down on noise. If you have Splunk Enterprise Security, try
rebuilding D7 with its real risk framework.

---

## Step 4: fix it (the remediation report)

Finding the attack is half the job. Now prevent it. Write down the three
changes that would each have broken the chain, then **prove it**: change the
Terraform, re-run your attack, and watch it fail.

1. **A key hidden in a program.** Rotate it, and switch to short-lived
   credentials handed out at runtime instead of a permanent key.
2. **Secrets in Lambda environment variables.** Anyone who can read the
   function's config can read them. Move them to Secrets Manager and limit
   who can call `GetFunction`.
3. **Using ExternalId like a password.** That's not what it's for. Trust the
   specific role that should assume it, not anyone who knows the value.

Writing this report, with before/after proof, is the single most portfolio-
worthy thing you'll produce here.
