# Blue team: hunt yourself

You just attacked this account. Now pretend you didn't. All you have is
CloudTrail.

## Get the data

```bash
# wait ~15 min after the attack for CloudTrail delivery
make logs                                 # -> logs/cloudtrail.ndjson
```

Splunk: upload as sourcetype `ctf:cloudtrail`, index `ctf` (see
[setup.md](setup.md#4-splunk-blue-team)).
No Splunk: `splunk/jq-hunts.sh logs/cloudtrail.ndjson`.

## Investigation questions

Answer each with a query, not with your memory of the attack.

1. Which long-term access key was used by someone other than the admin?
   What was its **first** API call, and when?
2. What source IP and user agent did it use? Did they ever change?
3. List every enumeration call it made, in order. Which ones failed?
4. Which Lambda function was pulled, and did the attacker get the code or
   only the configuration?
5. Which role was assumed? What session name did the attacker choose? Was an
   ExternalId presented?
6. What temporary key (`ASIA...`) did that AssumeRole return? List
   everything done with it.
7. Which S3 objects were read? Were the decoys read too?
8. Which parameter was decrypted?
9. How many minutes passed between the first use of the leaked key and the
   SecureString read?
10. Write a one-paragraph incident summary: initial access, discovery,
    privilege escalation, collection, and what to fix.

## Detections

`splunk/detections.spl` has seven searches. For each one:

- Run it and confirm it fires on your attack.
- Write down **one false positive** it would hit in a real account, and
  tune it.
- Map it to MITRE ATT&CK for Cloud (for example T1552.001 Credentials In
  Files, T1087.004 Cloud Account discovery, T1078.004 Valid Accounts: Cloud).

D4 is the one to master. It follows the `ASIA` key from AssumeRole's
response to every call that session made. That join is how you prove a
role-chaining story from start to finish.

D7 is a home-made risk-based alerting rollup: each behavior adds points to
the principal, and the alert fires on the total, not on any single event. If
you have Enterprise Security, rebuild it with real risk rules and a risk
incident rule.

## Fix it (the remediation report)

Write the three changes that would have broken the chain, and prove them
by changing the Terraform and re-running your attack:

1. A long-term key in a binary (rotate it, and use short-lived credentials
   from the instance or workload instead).
2. Secrets passed through Lambda environment variables (move them to
   Secrets Manager with resource policies, and restrict `GetFunction`).
3. An ExternalId used as an internal "password" (that isn't what it's for;
   trust the specific role instead).
