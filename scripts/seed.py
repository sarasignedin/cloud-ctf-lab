#!/usr/bin/env python3
"""
Generate the lab's randomized state: flags, the leaked key, the role, the
bucket contents, and the parameters. Writes cloud-sim/state.json.

Idempotent-ish: by default it won't overwrite an existing state (so your
flags stay stable across restarts). Pass --force to regenerate.

    python3 -I scripts/seed.py            # create if missing
    python3 -I scripts/seed.py --force    # new flags and keys
"""
import argparse
import json
import os
import secrets

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_PATH = os.path.join(ROOT, "cloud-sim", "state.json")


def akid():
    return "AKIA" + "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567") for _ in range(16))


def secret40():
    alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/+"
    return "".join(secrets.choice(alpha) for _ in range(40))


def rid(n=6):
    return secrets.token_hex(n)


def build_state():
    account = "".join(secrets.choice("0123456789") for _ in range(12))
    name = f"ctflab-{rid(3)}"
    flags = {
        "stage1": f"FLAG{{ghidra-found-me-{rid(6)}}}",
        "stage2": f"FLAG{{lambda-code-tells-all-{rid(6)}}}",
        "stage3": f"FLAG{{role-chained-{rid(6)}}}",
        "stage4": f"FLAG{{secure-string-not-so-secure-{rid(6)}}}",
    }
    external_id = secrets.token_urlsafe(15)
    role_arn = f"arn:aws:iam::{account}:role/{name}-audit-reader"
    assumed_arn = f"arn:aws:sts::{account}:assumed-role/{name}-audit-reader"
    bucket = f"{name}-audit-reports"
    fn_name = f"{name}-telemetry-sync"
    fn_arn = f"arn:aws:lambda:lab-local-1:{account}:function:{fn_name}"

    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {"Sid": "SelfDiscovery", "Effect": "Allow",
             "Action": ["iam:GetUser", "iam:ListUserPolicies", "iam:GetUserPolicy"],
             "Resource": f"arn:aws:iam::{account}:user/svc/{name}-svc-updater"},
            {"Sid": "ListFunctions", "Effect": "Allow",
             "Action": "lambda:ListFunctions", "Resource": "*"},
            {"Sid": "ReadTelemetryFunction", "Effect": "Allow",
             "Action": ["lambda:GetFunction", "lambda:GetFunctionConfiguration"],
             "Resource": fn_arn},
            {"Sid": "AssumeAuditRole", "Effect": "Allow",
             "Action": "sts:AssumeRole", "Resource": role_arn},
        ],
    }

    lambda_code = f'''\
"""
telemetry-sync: copies updater telemetry into the audit bucket every night.

TODO(platform): stop passing the audit role details through env vars.
TODO(platform): the updater fleet still uses the svc-updater key baked into
                the binary. Rotation ticket is still open.

The audit role is assumed with these values. BUILD_TAG below is from CI.
"""
import os, boto3

AUDIT_ROLE_ARN = os.environ["AUDIT_ROLE_ARN"]
AUDIT_EXTERNAL_ID = os.environ["AUDIT_EXTERNAL_ID"]
REPORT_BUCKET = os.environ["REPORT_BUCKET"]

def lambda_handler(event, context):
    sts = boto3.client("sts")
    creds = sts.assume_role(
        RoleArn=AUDIT_ROLE_ARN,
        RoleSessionName="telemetry-sync",
        ExternalId=AUDIT_EXTERNAL_ID,
    )["Credentials"]
    # ... copies reports/ from {bucket} ...
    return {{"ok": True}}
'''

    return {
        "account_id": account,
        "lab_name": name,
        "flags": flags,
        "leaked_user": {
            "access_key_id": akid(),
            "secret_access_key": secret40(),
            "user_name": f"{name}-svc-updater",
            "user_id": "AIDA" + rid(8).upper()[:16],
            "path": "/svc/",
            "arn": f"arn:aws:iam::{account}:user/svc/{name}-svc-updater",
            "policy_name": "updater-runtime",
            "policy_document": policy_document,
            "allow": ["iam:GetUser", "iam:ListUserPolicies", "iam:GetUserPolicy",
                      "lambda:ListFunctions", "lambda:GetFunction", "sts:AssumeRole"],
        },
        "lambda": {
            "name": fn_name,
            "arn": fn_arn,
            "runtime": "python3.12",
            "handler": "handler.lambda_handler",
            "description": "Nightly sync of updater telemetry to the audit bucket",
            "env": {
                "AUDIT_ROLE_ARN": role_arn,
                "AUDIT_EXTERNAL_ID": external_id,
                "REPORT_BUCKET": bucket,
                "BUILD_TAG": flags["stage2"],
            },
            "code": lambda_code,
        },
        "audit_role": {
            "arn": role_arn,
            "assumed_arn": assumed_arn,
            "role_name": f"{name}-audit-reader",
            "external_id": external_id,
            "allow": ["s3:ListBucket", "s3:GetObject", "ssm:DescribeParameters",
                      "ssm:GetParameter", "ssm:GetParametersByPath"],
        },
        "bucket": {
            "name": bucket,
            "objects": {
                "README.txt": "Audit exports. Ask platform team before deleting.\n",
                "reports/2026/q1/summary.csv": "host,checks,failures\nupd-01,412,0\n",
                "reports/2026/q2/summary.csv": "host,checks,failures\nupd-02,401,0\n",
                "reports/2026/q4/incident-notes.txt": (
                    "Q4 incident notes (internal)\n\n"
                    "- Rotated updater key after the build server leak. (Did we though?)\n"
                    f"- Break-glass value moved to Parameter Store under /{name}/\n"
                    f"{flags['stage3']}\n"
                ),
            },
        },
        "ssm_parameters": [
            {"name": f"/{name}/updater/channel", "type": "String", "value": "stable"},
            {"name": f"/{name}/breakglass/token", "type": "SecureString",
             "value": flags["stage4"]},
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="overwrite existing state")
    ap.add_argument("--print-key", action="store_true",
                    help="print the leaked key (for testing only; normally you reverse it)")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    if os.path.exists(STATE_PATH) and not args.force:
        print(f"state already exists at {STATE_PATH} (use --force to regenerate)")
        if args.print_key:
            s = json.load(open(STATE_PATH))
            print(s["leaked_user"]["access_key_id"], s["leaked_user"]["secret_access_key"])
        return

    state = build_state()
    fd = os.open(STATE_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(state, f, indent=2)
    print(f"wrote {STATE_PATH}  (lab {state['lab_name']})")
    if args.print_key:
        print(state["leaked_user"]["access_key_id"], state["leaked_user"]["secret_access_key"])


if __name__ == "__main__":
    main()
