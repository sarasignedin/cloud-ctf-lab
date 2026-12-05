# ---------------------------------------------------------------------------
# The attack chain
#
#   Stage 1  Ghidra   -> reverse the "updater" binary, recover the leaked key + flag
#   Stage 2  Enum     -> the key can read its own policy and download a Lambda's code
#   Stage 3  Pivot    -> the Lambda code reveals a role + external ID to assume
#   Stage 4  Loot     -> the role reads an S3 report and a SecureString parameter
#
# Every permission is scoped to lab resources. If the key leaks, the blast
# radius is this lab's flags and nothing else.
# ---------------------------------------------------------------------------

# ----- Stage 1/2: the leaked service user ------------------------------------

resource "aws_iam_user" "updater" {
  name          = "${local.name}-svc-updater"
  path          = "/svc/"
  force_destroy = true
}

resource "aws_iam_access_key" "updater" {
  user = aws_iam_user.updater.name
}

data "aws_iam_policy_document" "updater" {
  statement {
    sid = "SelfDiscovery"
    actions = [
      "iam:GetUser",
      "iam:ListUserPolicies",
      "iam:GetUserPolicy",
      "iam:ListAttachedUserPolicies",
    ]
    resources = [aws_iam_user.updater.arn]
  }

  statement {
    sid       = "ListFunctions"
    actions   = ["lambda:ListFunctions"]
    resources = ["*"]
  }

  statement {
    sid = "ReadTelemetryFunction"
    actions = [
      "lambda:GetFunction",
      "lambda:GetFunctionConfiguration",
    ]
    resources = [aws_lambda_function.telemetry.arn]
  }

  statement {
    sid       = "AssumeAuditRole"
    actions   = ["sts:AssumeRole"]
    resources = [aws_iam_role.audit.arn]
  }
}

resource "aws_iam_user_policy" "updater" {
  name   = "updater-runtime"
  user   = aws_iam_user.updater.name
  policy = data.aws_iam_policy_document.updater.json
}

# ----- Stage 2: the Lambda that over-shares ----------------------------------

resource "random_password" "external_id" {
  length  = 20
  special = false
}

data "archive_file" "telemetry" {
  type        = "zip"
  source_dir  = "${path.module}/lambda"
  output_path = "${path.module}/.build/telemetry.zip"
}

data "aws_iam_policy_document" "lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda_exec" {
  name               = "${local.name}-telemetry-exec"
  assume_role_policy = data.aws_iam_policy_document.lambda_trust.json
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda_exec.name
  policy_arn = "arn:${local.partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_lambda_function" "telemetry" {
  function_name    = "${local.name}-telemetry-sync"
  description      = "Nightly sync of updater telemetry to the audit bucket"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = "python3.12"
  handler          = "handler.lambda_handler"
  filename         = data.archive_file.telemetry.output_path
  source_code_hash = data.archive_file.telemetry.output_base64sha256
  timeout          = 5
  memory_size      = 128

  environment {
    variables = {
      AUDIT_ROLE_ARN    = aws_iam_role.audit.arn
      AUDIT_EXTERNAL_ID = random_password.external_id.result
      REPORT_BUCKET     = aws_s3_bucket.flags.id
      BUILD_TAG         = local.flags.stage2
    }
  }
}

# ----- Stage 3: the assumable audit role -------------------------------------
# Trusts the account root, narrowed by PrincipalArn + ExternalId. This avoids
# IAM "invalid principal" races on first apply and mirrors a common real-world
# pattern.

data "aws_iam_policy_document" "audit_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = ["arn:${local.partition}:iam::${local.account_id}:root"]
    }
    condition {
      test     = "ArnEquals"
      variable = "aws:PrincipalArn"
      values   = [aws_iam_user.updater.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "sts:ExternalId"
      values   = [random_password.external_id.result]
    }
  }
}

resource "aws_iam_role" "audit" {
  name                 = "${local.name}-audit-reader"
  assume_role_policy   = data.aws_iam_policy_document.audit_trust.json
  max_session_duration = 3600
}

data "aws_iam_policy_document" "audit" {
  statement {
    sid       = "ListReports"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.flags.arn]
  }

  statement {
    sid       = "ReadReports"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.flags.arn}/*"]
  }

  statement {
    sid       = "DescribeParams"
    actions   = ["ssm:DescribeParameters"]
    resources = ["*"]
  }

  statement {
    sid       = "ReadLabParams"
    actions   = ["ssm:GetParameter", "ssm:GetParametersByPath"]
    resources = ["arn:${local.partition}:ssm:${var.region}:${local.account_id}:parameter/${local.name}/*"]
  }

  statement {
    sid       = "DecryptViaSsm"
    actions   = ["kms:Decrypt"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["ssm.${var.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "audit" {
  name   = "audit-read"
  role   = aws_iam_role.audit.id
  policy = data.aws_iam_policy_document.audit.json
}

# ----- Stage 3/4: the loot ---------------------------------------------------

resource "aws_s3_bucket" "flags" {
  bucket        = "${local.name}-audit-reports"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "flags" {
  bucket                  = aws_s3_bucket.flags.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_object" "decoy" {
  for_each = {
    "reports/2026/q1/summary.csv" = "host,checks,failures\nupd-01,412,0\nupd-02,409,3\n"
    "reports/2026/q2/summary.csv" = "host,checks,failures\nupd-01,398,1\nupd-02,401,0\n"
    "README.txt"                  = "Audit exports. Ask platform team before deleting.\n"
  }
  bucket  = aws_s3_bucket.flags.id
  key     = each.key
  content = each.value
}

resource "aws_s3_object" "stage3" {
  bucket  = aws_s3_bucket.flags.id
  key     = "reports/2026/q4/incident-notes.txt"
  content = <<-EOT
    Q4 incident notes (internal)

    - Rotated updater key after the build server leak. (Did we though?)
    - Break-glass value moved to Parameter Store under /${local.name}/
    ${local.flags.stage3}
  EOT
}

resource "aws_ssm_parameter" "stage4" {
  name        = "/${local.name}/breakglass/token"
  description = "Break-glass token for the updater fleet"
  type        = "SecureString"
  value       = local.flags.stage4
}

resource "aws_ssm_parameter" "decoy" {
  name  = "/${local.name}/updater/channel"
  type  = "String"
  value = "stable"
}
