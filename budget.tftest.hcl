mock_provider "aws" {}

variables {
  name         = "sandbox-monthly"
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
  assert {
    condition     = aws_budgets_budget.monthly.name == "sandbox-monthly"
    error_message = "The budget name was not passed through."
  }
  assert {
    condition     = output.budget_name == "sandbox-monthly"
    error_message = "Budget outputs differ from the planned resource."
  }
}

run "reject_zero" {
  command = plan
  variables {
    monthly_usd = 0
  }
  expect_failures = [var.monthly_usd]
}

run "reject_fractional_cent" {
  command = plan
  variables {
    monthly_usd = 10.001
  }
  expect_failures = [var.monthly_usd]
}

run "reject_negative" {
  command = plan
  variables {
    monthly_usd = -1
  }
  expect_failures = [var.monthly_usd]
}

run "reject_empty_name" {
  command = plan
  variables {
    name = ""
  }
  expect_failures = [var.name]
}

run "reject_invalid_name" {
  command = plan
  variables {
    name = "sandbox monthly"
  }
  expect_failures = [var.name]
}

run "reject_name_over_eighty_characters" {
  command = plan
  variables {
    name = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
  expect_failures = [var.name]
}

run "accept_name_eighty_characters" {
  command = plan
  variables {
    name = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
  assert {
    condition     = length(output.budget_name) == 80
    error_message = "Expected an eighty-character name to be accepted."
  }
}

run "require_recipient" {
  command = plan
  variables {
    alert_emails = []
  }
  expect_failures = [var.alert_emails]
}

run "reject_invalid_recipient" {
  command = plan
  variables {
    alert_emails = ["not-an-email"]
  }
  expect_failures = [var.alert_emails]
}

run "reject_recipient_with_empty_domain_part" {
  command = plan
  variables {
    alert_emails = ["ops@.example.org"]
  }
  expect_failures = [var.alert_emails]
}

run "reject_recipient_with_consecutive_dots" {
  command = plan
  variables {
    alert_emails = ["ops..team@example.org"]
  }
  expect_failures = [var.alert_emails]
}

run "reject_too_many_recipients" {
  command = plan
  variables {
    alert_emails = [
      "one@example.org",
      "two@example.org",
      "three@example.org",
      "four@example.org",
      "five@example.org",
      "six@example.org",
      "seven@example.org",
      "eight@example.org",
      "nine@example.org",
      "ten@example.org",
      "eleven@example.org",
    ]
  }
  expect_failures = [var.alert_emails]
}

run "accept_ten_recipients" {
  command = plan
  variables {
    alert_emails = [
      "one@example.org",
      "two@example.org",
      "three@example.org",
      "four@example.org",
      "five@example.org",
      "six@example.org",
      "seven@example.org",
      "eight@example.org",
      "nine@example.org",
      "ten@example.org",
    ]
  }
}
