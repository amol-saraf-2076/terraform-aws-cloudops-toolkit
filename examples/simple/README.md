# Simple monthly budget example

This example creates one account-wide monthly AWS budget. Replace the email address and budget name before use.

The module source is relative to this checkout (`../..`), so running it exercises the current review branch. In a separate deployment, pin a reviewed release or commit instead. `name` is required, so this example supplies it explicitly.

```sh
# Review and apply only in a sandbox account.
terraform init -backend=false
terraform fmt -check
terraform validate
terraform plan
```
