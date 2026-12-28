terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.50, < 7.0"
    }
  }
}

provider "aws" {}

module "cloudops" {
  source = "../.."

  name         = "example-monthly"
  monthly_usd  = 100
  alert_emails = ["replace-with-a-real-address@example.org"]
}

output "budget_name" {
  description = "Name of the created budget."
  value       = module.cloudops.budget_name
}

output "budget_id" {
  description = "Provider ID of the created budget."
  value       = module.cloudops.budget_id
}
