terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.70"
    }
  }

  # Remote state is recommended for any shared environment. Left commented so `terraform init` works with local state
  # (use_lockfile needs Terraform 1.11 or newer):
  #
  # backend "s3" {
  #   bucket       = "YOUR-tf-state-bucket"
  #   key          = "ai-reliability-platform/terraform.tfstate"
  #   region       = "us-east-1"
  #   use_lockfile = true
  #   encrypt      = true
  # }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project     = "ai-reliability-platform"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}
