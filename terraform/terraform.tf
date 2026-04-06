terraform {
  backend "s3" {
    encrypt = true
    key     = "hr-attrition-agent.tfstate"
    # Pass bucket, region, dynamodb_table via -backend-config or backend.hcl
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.18"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "HR-Attrition-Agent"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}
