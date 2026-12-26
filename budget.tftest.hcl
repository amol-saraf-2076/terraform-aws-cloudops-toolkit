mock_provider "aws" {}

variables {
  monthly_usd  = 250
  alert_emails = ["ops@example.org"]
}

run "monthly_alerts" {
  command = plan
  assert {
    condition     = aws_budgets_budget.monthly.time_unit == "MONTHLY" && aws_budgets_budget.monthly.limit_amount == "250.00"
    error_message = "Monthly limit differs from the requested target."
  }
  assert {
    condition     = { for n in aws_budgets_budget.monthly.notification : n.notification_type => n.threshold } == { ACTUAL = 80, FORECASTED = 100 }
    error_message = "Expected one actual and one forecast alert."
  }
}

run "reject_zero" {
  command = plan
  variables {
    monthly_usd = 0
  }
  expect_failures = [var.monthly_usd]
}

run "require_recipient" {
  command = plan
  variables {
    alert_emails = []
  }
  expect_failures = [var.alert_emails]
}
