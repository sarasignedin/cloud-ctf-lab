#!/usr/bin/env python3
"""
mini-cloud: a tiny local stand-in for a few AWS services, just enough to run
the cloud-ctf-lab attack chain with no AWS account, no card, and no cost.

It deliberately mimics AWS's shapes:
  - identities authenticate with an access key id (AKIA... for the user,
    ASIA... for an assumed-role session)
  - permissions are scoped per identity and enforced server-side, so the
    puzzle holds (the leaked key can't skip ahead)
  - every request is written to logs/cloudtrail.ndjson in CloudTrail's JSON
    format, so the blue-team hunts in splunk/ work unchanged

It is NOT real AWS and speaks a simple JSON protocol, not the AWS wire
format. The included `labctl` client talks to it. The point is to learn the
concepts and the log analysis for free, not to emulate AWS perfectly.

Run:  python3 cloud-sim/server.py           # reads cloud-sim/state.json
      PORT=8099 python3 cloud-sim/server.py
"""
import json
import os
import secrets
import sys
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_PATH = os.environ.get("LAB_STATE", os.path.join(HERE, "state.json"))
LOG_PATH = os.environ.get("LAB_LOG", os.path.join(ROOT, "logs", "cloudtrail.ndjson"))
PORT = int(os.environ.get("PORT", "8099"))

# Sessions minted by AssumeRole live here for the server's lifetime.
SESSIONS = {}


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_state():
    if not os.path.exists(STATE_PATH):
        sys.exit(f"no state file at {STATE_PATH}. Run: make seed (or scripts/seed.py)")
    with open(STATE_PATH) as f:
        return json.load(f)


def log_event(state, ident, event_source, event_name, src_ip, user_agent,
              req_params, resp_elements, error_code=None):
    """Append one CloudTrail-format record."""
    rec = {
        "eventVersion": "1.09",
        "eventTime": now_iso(),
        "eventSource": event_source,
        "eventName": event_name,
        "awsRegion": "lab-local-1",
        "sourceIPAddress": src_ip,
        "userAgent": user_agent,
        "requestParameters": req_params or None,
        "responseElements": resp_elements or None,
        "userIdentity": ident["identity"],
        "recipientAccountId": state["account_id"],
    }
    if error_code:
        rec["errorCode"] = error_code
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(rec, separators=(",", ":")) + "\n")


def principal_for(state, access_key_id, session_token):
    """Return an identity dict for the presented credentials, or None."""
    user = state["leaked_user"]
    if access_key_id == user["access_key_id"]:
        return {
            "kind": "user",
            "allow": set(user["allow"]),
            "identity": {
                "type": "IAMUser",
                "principalId": user["user_id"],
                "arn": user["arn"],
                "accountId": state["account_id"],
                "accessKeyId": access_key_id,
                "userName": user["user_name"],
            },
        }
    sess = SESSIONS.get(access_key_id)
    if sess and sess["session_token"] == session_token:
        role = state["audit_role"]
        return {
            "kind": "assumed-role",
            "allow": set(role["allow"]),
            "identity": {
                "type": "AssumedRole",
                "principalId": sess["session_token"][:16],
                "arn": f"{role['assumed_arn']}/{sess['session_name']}",
                "accountId": state["account_id"],
                "accessKeyId": access_key_id,
                "sessionContext": {
                    "sessionIssuer": {
                        "type": "Role",
                        "arn": role["arn"],
                        "userName": role["role_name"],
                    }
                },
            },
        }
    return None


# Map labctl's parameter names onto the field names real CloudTrail uses, so
# the blue-team detections in splunk/ work against these logs unchanged.
AWS_PARAM_NAMES = {
    "Bucket": "bucketName", "Key": "key", "Prefix": "prefix",
    "RoleArn": "roleArn", "ExternalId": "externalId", "RoleSessionName": "roleSessionName",
    "FunctionName": "functionName", "PolicyName": "policyName",
    "Name": "name", "Path": "path", "WithDecryption": "withDecryption",
}


def aws_params(params):
    return {AWS_PARAM_NAMES.get(k, k): v for k, v in (params or {}).items()}


class Denied(Exception):
    def __init__(self, code="AccessDenied", message="not authorized"):
        self.code = code
        self.message = message


def require(ident, action):
    if action not in ident["allow"]:
        raise Denied(message=f"{action} is not allowed for {ident['identity']['arn']}")


# ---- service actions ---------------------------------------------------------

def act_get_caller_identity(state, ident, params):
    i = ident["identity"]
    return {"UserId": i["principalId"], "Account": state["account_id"], "Arn": i["arn"]}


def act_get_user(state, ident, params):
    require(ident, "iam:GetUser")
    u = state["leaked_user"]
    return {"User": {"UserName": u["user_name"], "Arn": u["arn"], "UserId": u["user_id"],
                     "Path": u["path"]}}


def act_list_user_policies(state, ident, params):
    require(ident, "iam:ListUserPolicies")
    return {"PolicyNames": [state["leaked_user"]["policy_name"]]}


def act_get_user_policy(state, ident, params):
    require(ident, "iam:GetUserPolicy")
    u = state["leaked_user"]
    if params.get("PolicyName") != u["policy_name"]:
        raise Denied("NoSuchEntity", "no such policy")
    return {"UserName": u["user_name"], "PolicyName": u["policy_name"],
            "PolicyDocument": u["policy_document"]}


def act_list_functions(state, ident, params):
    require(ident, "lambda:ListFunctions")
    fn = state["lambda"]
    return {"Functions": [{"FunctionName": fn["name"], "Runtime": fn["runtime"],
                           "Description": fn["description"]}]}


def act_get_function(state, ident, params):
    require(ident, "lambda:GetFunction")
    fn = state["lambda"]
    if params.get("FunctionName") not in (fn["name"], fn["arn"]):
        raise Denied("ResourceNotFoundException", "no such function")
    # a presigned-style URL the client can fetch from this same server
    return {
        "Configuration": {
            "FunctionName": fn["name"], "Runtime": fn["runtime"],
            "Handler": fn["handler"], "Description": fn["description"],
            "Environment": {"Variables": fn["env"]},
        },
        "Code": {"Location": f"/code/{fn['name']}"},
    }


def act_assume_role(state, ident, params):
    require(ident, "sts:AssumeRole")
    role = state["audit_role"]
    if params.get("RoleArn") != role["arn"]:
        raise Denied("AccessDenied", "cannot assume that role")
    if params.get("ExternalId") != role["external_id"]:
        raise Denied("AccessDenied", "ExternalId does not match")
    session_name = params.get("RoleSessionName") or "session"
    akid = "ASIA" + "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567") for _ in range(16))
    token = secrets.token_hex(24)
    SESSIONS[akid] = {"session_token": token, "session_name": session_name}
    return {"Credentials": {
        "AccessKeyId": akid,
        "SecretAccessKey": secrets.token_urlsafe(30),
        "SessionToken": token,
        "Expiration": "2099-01-01T00:00:00Z",
    }, "AssumedRoleUser": {"Arn": f"{role['assumed_arn']}/{session_name}"}}


def act_list_objects(state, ident, params):
    require(ident, "s3:ListBucket")
    b = state["bucket"]
    if params.get("Bucket") != b["name"]:
        raise Denied("NoSuchBucket", "no such bucket")
    prefix = params.get("Prefix", "")
    keys = [k for k in b["objects"] if k.startswith(prefix)]
    return {"Name": b["name"], "Contents": [{"Key": k} for k in sorted(keys)]}


def act_get_object(state, ident, params):
    require(ident, "s3:GetObject")
    b = state["bucket"]
    if params.get("Bucket") != b["name"]:
        raise Denied("NoSuchBucket", "no such bucket")
    key = params.get("Key")
    if key not in b["objects"]:
        raise Denied("NoSuchKey", "no such object")
    return {"Key": key, "Body": b["objects"][key]}


def act_describe_parameters(state, ident, params):
    require(ident, "ssm:DescribeParameters")
    return {"Parameters": [{"Name": p["name"], "Type": p["type"]}
                           for p in state["ssm_parameters"]]}


def _get_param(state, name, with_decryption):
    for p in state["ssm_parameters"]:
        if p["name"] == name:
            val = p["value"]
            if p["type"] == "SecureString" and not with_decryption:
                val = "AQICAHencrypted..."  # looks encrypted until you decrypt
            return {"Name": p["name"], "Type": p["type"], "Value": val}
    return None


def act_get_parameter(state, ident, params):
    require(ident, "ssm:GetParameter")
    wd = bool(params.get("WithDecryption"))
    p = _get_param(state, params.get("Name"), wd)
    if not p:
        raise Denied("ParameterNotFound", "no such parameter")
    return {"Parameter": p}


def act_get_parameters_by_path(state, ident, params):
    require(ident, "ssm:GetParametersByPath")
    wd = bool(params.get("WithDecryption"))
    path = params.get("Path", "/")
    out = [_get_param(state, p["name"], wd) for p in state["ssm_parameters"]
           if p["name"].startswith(path)]
    return {"Parameters": out}


ACTIONS = {
    ("sts", "GetCallerIdentity"): ("sts.amazonaws.com", act_get_caller_identity),
    ("iam", "GetUser"): ("iam.amazonaws.com", act_get_user),
    ("iam", "ListUserPolicies"): ("iam.amazonaws.com", act_list_user_policies),
    ("iam", "GetUserPolicy"): ("iam.amazonaws.com", act_get_user_policy),
    ("lambda", "ListFunctions"): ("lambda.amazonaws.com", act_list_functions),
    ("lambda", "GetFunction"): ("lambda.amazonaws.com", act_get_function),
    ("sts", "AssumeRole"): ("sts.amazonaws.com", act_assume_role),
    ("s3", "ListObjectsV2"): ("s3.amazonaws.com", act_list_objects),
    ("s3", "GetObject"): ("s3.amazonaws.com", act_get_object),
    ("ssm", "DescribeParameters"): ("ssm.amazonaws.com", act_describe_parameters),
    ("ssm", "GetParameter"): ("ssm.amazonaws.com", act_get_parameter),
    ("ssm", "GetParametersByPath"): ("ssm.amazonaws.com", act_get_parameters_by_path),
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass  # keep the console quiet

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        state = self.server.state
        if self.path == "/healthz":
            return self._send(200, {"ok": True})
        if self.path.startswith("/code/"):
            # the Lambda "deployment package": its source, with the telling comments
            return self._send(200, {"handler.py": state["lambda"]["code"]})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        state = self.server.state
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad json"})

        service = payload.get("service")
        action = payload.get("action")
        params = payload.get("params", {})
        akid = self.headers.get("X-Lab-Access-Key-Id", "")
        token = self.headers.get("X-Lab-Session-Token", "")
        src_ip = self.headers.get("X-Lab-Source-Ip") or self.client_address[0]
        ua = self.headers.get("User-Agent", "labctl")

        ident = principal_for(state, akid, token)
        if ident is None:
            # unknown credentials: log as a failed call with a stub identity
            stub = {"identity": {"type": "Unknown", "accessKeyId": akid or "none",
                                 "arn": "unknown", "accountId": state["account_id"]}}
            src = ACTIONS.get((service, action), ("unknown.amazonaws.com", None))[0]
            log_event(state, stub, src, action or "Unknown", src_ip, ua, aws_params(params), None,
                      "AuthFailure")
            return self._send(403, {"error": "AuthFailure",
                                    "message": "unknown or missing credentials"})

        entry = ACTIONS.get((service, action))
        if not entry:
            return self._send(400, {"error": "UnknownAction",
                                    "message": f"{service}:{action}"})
        event_source, fn = entry
        event_name = action
        try:
            result = fn(state, ident, params)
        except Denied as d:
            log_event(state, ident, event_source, event_name, src_ip, ua, aws_params(params), None, d.code)
            return self._send(403, {"error": d.code, "message": d.message})

        # for AssumeRole, record the issued key id the way CloudTrail does
        resp_elements = None
        if action == "AssumeRole":
            resp_elements = {"credentials": {"accessKeyId": result["Credentials"]["AccessKeyId"]}}
        log_event(state, ident, event_source, event_name, src_ip, ua, aws_params(params), resp_elements)
        return self._send(200, {"result": result})


def main():
    state = load_state()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.state = state
    print(f"mini-cloud listening on http://127.0.0.1:{PORT}  (account {state['account_id']})")
    print(f"logging to {LOG_PATH}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
