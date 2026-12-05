# Bonus: hunting AWS in BOTS v3

Splunk's Boss of the SOC v3 dataset is free and ships with AWS data
(CloudTrail and more). It's the zero-cost way to practice cloud hunting
before or after the lab.

1. Download BOTS v3 from Splunk's `botsv3` GitHub repo and install the
   dataset app plus the add-ons its README lists (the Splunk Add-on for AWS
   is the important one here).
2. Confirm what you have:

```spl
index=botsv3 sourcetype=aws:*
| stats count BY sourcetype
```

## Practice prompts

These are open-ended on purpose. Use the same queries you built for the lab
in `detections.spl`, swapping the macro for `index=botsv3 sourcetype=aws:cloudtrail`.

1. Which IAM users made API calls, and which of them used access keys versus
   the console? (`userIdentity.type`, `userIdentity.accessKeyId`, `eventName=ConsoleLogin`)
2. Did any console logins happen without MFA? (`additionalEventData.MFAUsed`)
3. Find any change that made an S3 bucket readable by the public
   (`PutBucketAcl`, `PutBucketPolicy`) and when it was reverted.
4. Which source IPs and user agents are unusual for each user?
5. Look for EC2 activity from an unexpected region or instance type.
6. Run D6 (AccessDenied burst) and D7 (risk rollup) against BOTS. What
   surfaces that the lab didn't teach you?

Write each finding as a saved search with a short "why this matters" note.
That folder of searches is portfolio material.
