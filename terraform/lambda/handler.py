"""
telemetry-sync: copies updater telemetry into the audit bucket every night.

TODO(platform): stop passing the audit role details through env vars.
TODO(platform): the updater fleet still uses the svc-updater key baked into
                the binary. Rotation ticket is still open.
"""

import json
import os

import boto3

AUDIT_ROLE_ARN = os.environ["AUDIT_ROLE_ARN"]
AUDIT_EXTERNAL_ID = os.environ["AUDIT_EXTERNAL_ID"]
REPORT_BUCKET = os.environ["REPORT_BUCKET"]


def _audit_session():
    sts = boto3.client("sts")
    creds = sts.assume_role(
        RoleArn=AUDIT_ROLE_ARN,
        RoleSessionName="telemetry-sync",
        ExternalId=AUDIT_EXTERNAL_ID,
    )["Credentials"]
    return boto3.Session(
        aws_access_key_id=creds["AccessKeyId"],
        aws_secret_access_key=creds["SecretAccessKey"],
        aws_session_token=creds["SessionToken"],
    )


def lambda_handler(event, context):
    # NOTE: the execution role is not actually trusted by the audit role,
    # only the svc-updater user is. This job has been failing since Q3.
    session = _audit_session()
    s3 = session.client("s3")
    listing = s3.list_objects_v2(Bucket=REPORT_BUCKET, Prefix="reports/")
    keys = [o["Key"] for o in listing.get("Contents", [])]
    return {"statusCode": 200, "body": json.dumps({"reports": keys})}
