# Safety and cost

New to AWS and worried about a surprise bill? That's a healthy instinct.
This page lays out exactly what the lab creates, why it costs almost
nothing, and how little the stolen key can actually reach. The one rule that
matters most: **use a brand-new AWS account that has nothing else in it.**

## What gets deployed

| Resource | Cost |
|---|---|
| IAM user, roles, policies | free |
| 1 Lambda (never invoked by the lab) | free |
| 2 SSM standard parameters (aws/ssm key) | free |
| 2 small S3 buckets | fractions of a cent |
| 1 CloudTrail trail, management events | first copy free |
| S3 data events on the flags bucket only | a few dozen events, fractions of a cent |
| 1 AWS Budget | the first two budgets per account are free |

No EC2, NAT gateways, load balancers, GuardDuty, or Config. If your budget
email ever fires, something outside this lab is running. Check Cost
Explorer → by service.

## Blast radius of the leaked key

The `svc-updater` user can read its own policy, list Lambda functions, get
**one** function, and assume **one** role. That role can read **one**
bucket and parameters under **one** prefix. Nothing can write, delete, or
create anything. If the key ends up public, an attacker gets the lab flags.
Destroy and redeploy (`make down up binary`) to rotate everything.

## Hygiene

- `challenge/build/`, Terraform state, `logs/`, and Ghidra projects are
  gitignored. CI runs gitleaks on every push as a backstop.
- Don't upload the built binary to VirusTotal, public sandboxes, or chat
  tools. It holds a live key.
- Use this lab's account only. Don't point it at an account that has
  anything else in it.

## Teardown

```bash
make down
```

This removes everything Terraform created, including both buckets (with
`force_destroy`) and the access key, then deletes `challenge/build/`.
CloudTrail logs expire after 30 days through a lifecycle rule if you skip
the teardown.

The Free plan account closes on its own when it reaches its end date or
uses up its credits, unless you upgrade.
