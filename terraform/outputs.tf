output "region" {
  value = var.region
}

output "lab_name" {
  value = local.name
}

output "trail_bucket" {
  description = "Where CloudTrail writes logs. Used by scripts/collect_cloudtrail.py."
  value       = aws_s3_bucket.trail.id
}

output "leaked_access_key_id" {
  description = "Baked into the challenge binary. Players should NOT read this output."
  value       = aws_iam_access_key.updater.id
  sensitive   = true
}

output "leaked_secret_access_key" {
  value     = aws_iam_access_key.updater.secret
  sensitive = true
}

output "flags" {
  description = "Answer key. Used by scripts/check_flag.sh."
  value       = local.flags
  sensitive   = true
}
