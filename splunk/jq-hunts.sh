#!/usr/bin/env bash
# Same hunts as detections.spl, with jq only. No Splunk needed.
#   splunk/jq-hunts.sh logs/cloudtrail.ndjson
set -euo pipefail
F="${1:-logs/cloudtrail.ndjson}"
command -v jq >/dev/null || { echo "install jq"; exit 1; }

echo "== IAM user activity (who used a long-term key, from where)"
jq -r 'select(.userIdentity.type=="IAMUser")
       | [.eventTime, .userIdentity.userName, .userIdentity.accessKeyId, .sourceIPAddress, .eventName, (.errorCode // "")]
       | @tsv' "$F" | sort

echo; echo "== Lambda code pulls"
jq -r 'select(.eventSource=="lambda.amazonaws.com" and (.eventName|test("^GetFunction")))
       | [.eventTime, .userIdentity.arn, .requestParameters.functionName] | @tsv' "$F"

echo; echo "== AssumeRole with ExternalId by IAM users"
jq -r 'select(.eventName=="AssumeRole" and .userIdentity.type=="IAMUser")
       | [.eventTime, .userIdentity.userName, .requestParameters.roleArn,
          .requestParameters.roleSessionName, (.requestParameters.externalId // "-"),
          (.responseElements.credentials.accessKeyId // "-")] | @tsv' "$F"

echo; echo "== What each assumed-role session did"
jq -r 'select(.userIdentity.type=="AssumedRole")
       | [.userIdentity.accessKeyId, .eventTime, .eventName,
          (.requestParameters.bucketName // .requestParameters.name // .requestParameters.path // ""),
          (.requestParameters.key // "")] | @tsv' "$F" | sort

echo; echo "== Decrypted parameter reads"
jq -r 'select(.eventSource=="ssm.amazonaws.com" and .requestParameters.withDecryption==true)
       | [.eventTime, .userIdentity.arn, (.requestParameters.name // .requestParameters.path)] | @tsv' "$F"
