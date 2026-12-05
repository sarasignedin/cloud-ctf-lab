terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.60"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

provider "aws" {
  region  = var.region
  profile = var.aws_profile

  default_tags {
    tags = {
      Project   = "cloud-ctf-lab"
      ManagedBy = "terraform"
      Purpose   = "training-do-not-use-in-prod"
    }
  }
}

data "aws_caller_identity" "current" {}
data "aws_partition" "current" {}

resource "random_id" "suffix" {
  byte_length = 3
}

resource "random_id" "flag" {
  for_each    = toset(["stage1", "stage2", "stage3", "stage4"])
  byte_length = 6
}

locals {
  name       = "${var.lab_name}-${random_id.suffix.hex}"
  account_id = data.aws_caller_identity.current.account_id
  partition  = data.aws_partition.current.partition

  flags = {
    stage1 = "FLAG{ghidra-found-me-${random_id.flag["stage1"].hex}}"
    stage2 = "FLAG{lambda-code-tells-all-${random_id.flag["stage2"].hex}}"
    stage3 = "FLAG{role-chained-${random_id.flag["stage3"].hex}}"
    stage4 = "FLAG{secure-string-not-so-secure-${random_id.flag["stage4"].hex}}"
  }
}
