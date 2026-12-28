terraform {
  required_version = ">= 1.7.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.50, < 7.0"
    }
  }
}

variable "name" {
  type        = string
  description = "Unique monthly budget name in the target account."
  nullable    = false
  validation {
    condition     = can(regex("^[A-Za-z0-9_-]{1,80}$", var.name))
    error_message = "Use 1 to 80 letters, numbers, underscores or hyphens."
  }
}

variable "monthly_usd" {
  type        = number
  description = "Monthly cost target in USD, with at most two decimal places."
  nullable    = false
  validation {
    condition     = var.monthly_usd > 0 && floor(var.monthly_usd * 100) == var.monthly_usd * 100
    error_message = "Enter a positive dollar amount in whole cents."
  }
}

variable "alert_emails" {
  type        = set(string)
  description = "One to ten email addresses for budget notifications."
  nullable    = false
  sensitive   = true
  validation {
    condition = length(var.alert_emails) >= 1 && length(var.alert_emails) <= 10 && alltrue([
      for e in var.alert_emails :
      length(e) <= 254 &&
      !can(regex("[.][.]", e)) &&
      can(regex("^[^@[:space:]]+@[^@[:space:].]+([.][^@[:space:].]+)+$", e))
    ])
    error_message = "Provide one to ten valid notification addresses of at most 254 characters."
  }
}

resource "aws_budgets_budget" "monthly" {
  name         = var.name
  budget_type  = "COST"
  limit_amount = format("%.2f", var.monthly_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  dynamic "notification" {
    for_each = { ACTUAL = 80, FORECASTED = 100 }
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      notification_type          = notification.key
      subscriber_email_addresses = var.alert_emails
    }
  }
}

output "budget_name" {
  description = "Name of the monthly budget."
  value       = aws_budgets_budget.monthly.name
}

output "budget_id" {
  description = "Provider ID of the budget."
  value       = aws_budgets_budget.monthly.id
}
