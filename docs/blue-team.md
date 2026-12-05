# Blue team: catch yourself

You just broke into the (simulated) account. Now switch hats and become the
security analyst who has to reconstruct it from the logs alone. This is what
a lot of real cloud security work looks like.

Your evidence is the CloudTrail-format log the mini-cloud wrote as you
played: **`logs/cloudtrail.ndjson`**, one event per line. Unlike real AWS,
it's written instantly, so there's nothing to wait for and nothing to
download.

> **On the real-AWS track?** Run `make aws-logs` first to pull CloudTrail
> from S3 into that same file (allow ~15 minutes after your attack for AWS to
> deliver the logs). Everything below then works the same.

---

## Step 1: open the logs

**With `jq` (no setup):**

```bash
make hunt
# same as: splunk/jq-hunts.sh logs/cloudtrail.ndjson
```

**With Splunk:** upload `logs/cloudtrail.ndjson` as source type
`ctf:cloudtrail`, index `ctf` (see
[setup.md](setup.md#splunk-optional-for-the-defender-side)), then use the
searches in `splunk/detections.spl`.

---

## Step 2: investigate

Answer each with a search, not from memory of what you did.

1. Which key was used by someone other than the normal admin? What was its
   very **first** action, and when?
2. What source IP did it use? (The attacker was at a fixed address.)
3. List every "looking around" call it made, in order. Which ones were
   **denied**?
4. Which Lambda function was pulled, and did the attacker get the code or
   only the configuration?
5. Which role was assumed? What session name did the attacker pick, and was
   an ExternalId used?
6. What temporary key (`ASIA...`) did that role hand back? List everything
   done with it.
7. Which S3 objects were read? Were the decoys read too?
8. Which parameter was decrypted?
9. How many steps passed between the first use of the stolen key and the
   secret being read?
10. Write a one-paragraph incident summary: how they got in, what they
    looked at, how they gained more access, what they took.

The denied calls (from the boundary the leaked key kept hitting) are a gift
to a defender — they show an attacker probing for what works.

---

## Step 3: the detection rules

`splunk/detections.spl` has seven saved searches, D1–D7. For each:

- Run it and confirm it catches your attack.
- Think of **one false alarm** it might cause in a real company, and tune it.
- Map it to a technique in MITRE ATT&CK for Cloud (for example T1552.001
  "credentials in files," T1087.004 "cloud account discovery," T1078.004
  "valid cloud accounts").

**D4 is the one to master.** It follows the temporary `ASIA` key from the
moment the role was assumed through everything that session did. Connecting
"this user assumed this role and then did these things" is the heart of
investigating this kind of attack.

**D7 is a mini risk-based-alerting (RBA) rollup.** Instead of firing on any
single event, it adds risk points per suspicious behavior by the same
identity and alerts on the total. That's how modern SOCs cut noise. With
Splunk Enterprise Security, rebuild it with the real risk framework.

> The `jq` hunts in `splunk/jq-hunts.sh` cover the same ground without Splunk.

---

## Step 4: fix it (the remediation report)

Finding the attack is half the job. Now prevent it. Write the three changes
that would each have broken the chain, and — because the lab is just data in
`cloud-sim/state.json` and logic in `cloud-sim/server.py` — you can even
tweak the simulator and replay to prove it:

1. **A key hidden in a program.** Rotate it; use short-lived credentials
   handed out at runtime instead of a permanent key.
2. **Secrets in Lambda environment variables.** Anyone who can read the
   function's config can read them. Move them to a secrets manager and limit
   who can call `GetFunction`.
3. **Using ExternalId like a password.** That's not its purpose. Trust the
   specific role that should assume it, not anyone who knows the value.

Writing this report, with before/after proof, is the most portfolio-worthy
thing you'll produce here.

---

## Bonus: practice on real AWS data

Want to hunt genuine AWS CloudTrail (not simulated)? Splunk's free Boss of
the SOC v3 dataset ships with real AWS logs. See [../splunk/botsv3.md](../splunk/botsv3.md).
