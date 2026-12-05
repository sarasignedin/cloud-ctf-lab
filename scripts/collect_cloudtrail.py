#!/usr/bin/env python3
"""
Pull the lab's CloudTrail logs from S3 into one NDJSON file for Splunk
(or jq). Run with your ADMIN sandbox profile, not the leaked key.

    pip install boto3
    python3 -I scripts/collect_cloudtrail.py --profile ctf-admin
    -> logs/cloudtrail.ndjson   (one event per line)

CloudTrail delivers files about every 5 minutes, so wait ~15 minutes after
your attack run before collecting.
"""
import argparse
import gzip
import json
import os
import subprocess
import sys


def tf_output(name):
    out = subprocess.run(
        ["terraform", "-chdir=terraform", "output", "-raw", name],
        check=True, capture_output=True, text=True)
    return out.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="ctf-admin")
    ap.add_argument("--bucket", help="defaults to terraform output trail_bucket")
    ap.add_argument("--out", default="logs/cloudtrail.ndjson")
    ap.add_argument("--lab-only", action="store_true",
                    help="keep only events that touch lab resources")
    args = ap.parse_args()

    import boto3

    bucket = args.bucket or tf_output("trail_bucket")
    lab = tf_output("lab_name") if args.lab_only else None
    s3 = boto3.Session(profile_name=args.profile).client("s3")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    files = events = 0
    with open(args.out, "w") as out:
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="AWSLogs/"):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if not key.endswith(".json.gz") or "/CloudTrail/" not in key:
                    continue
                body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
                for rec in json.loads(gzip.decompress(body)).get("Records", []):
                    if lab and lab not in json.dumps(rec):
                        continue
                    out.write(json.dumps(rec, separators=(",", ":")) + "\n")
                    events += 1
                files += 1
    print(f"{events} events from {files} files -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
