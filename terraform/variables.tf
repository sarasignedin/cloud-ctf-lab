variable "region" {
  description = "AWS region for the lab. Keep it to one region."
  type        = string
  default     = "us-east-1"
}

variable "aws_profile" {
  description = "Local AWS CLI profile with admin rights in your SANDBOX account (never a work account)."
  type        = string
  default     = "ctf-admin"
}

variable "lab_name" {
  description = "Prefix for every resource. A random suffix is added."
  type        = string
  default     = "ctflab"
}

variable "alert_email" {
  description = "Email that receives the budget alert. AWS sends a confirmation link first."
  type        = string
}

variable "budget_limit_usd" {
  description = "Monthly budget in USD. The lab should cost well under $1."
  type        = string
  default     = "1"
}
