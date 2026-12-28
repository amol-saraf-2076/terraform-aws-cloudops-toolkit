# CloudOps Toolkit

Compare AWS service costs, investigate a release regression and run the example dashboard on Kubernetes. The Terraform module creates a monthly budget with email alerts. All examples use synthetic data unless a live CLI option is explicitly selected.

[GitHub](https://github.com/amol-saraf-2076/terraform-aws-cloudops-toolkit) · [GitLab pipelines](https://gitlab.com/amol-saraf-2076/terraform-aws-cloudops-toolkit/-/pipelines) · [MIT license](LICENSE)

## Run a five-minute incident review

```sh
python3 -m unittest -v
python3 toolkit.py
docker build -t cloudops-toolkit:1.0.0 .
docker run --rm --read-only -p 127.0.0.1:8080:8080 cloudops-toolkit:1.0.0
```

Open [the dashboard](http://127.0.0.1:8080) or fetch [/report](http://127.0.0.1:8080/report). Without Docker, run `python3 toolkit.py --serve` on a trusted local network. The demo server listens on port 8080 and has no authentication. Keep sample.json synthetic.

| Question | Example evidence | Next check |
| --- | --- | --- |
| What drove the increase? | Weekly spend rose from $239.20 to $309.90. EC2 accounted for $57.80 of the $70.70 increase. | Compare running hours, instance families and purchase options. |
| Is a new charge expected? | NAT Gateway appeared at $16.50. | Check cross-zone routes, processed bytes and endpoint options. |
| Should the release progress? | 120 of 2,500 requests failed. The p95 latency reached 960 ms. | Pause promotion and compare old and new revisions before rollback. |

## AWS cost optimization

With AWS CLI v2, configured credentials and ce:GetCostAndUsage, run `python3 toolkit.py --live-costs`. This compares the previous two seven-day periods ending at today's UTC boundary. The service totals use unblended USD cost. Recent AWS data can be estimated. An increase is an investigation lead, not guaranteed savings. No resources are modified.

## AI-assisted incident analysis

Copy sample.json outside the checkout and update the numeric metrics. Under 100 requests the tool reports insufficient data. Otherwise it flags an error rate of at least 2% or p95 of at least 750 ms. For an optional Bedrock summary, use an enabled text model that supports Converse and an IAM identity with bedrock:InvokeModel.

```sh
python3 toolkit.py --input ../case.json --region us-east-1 --model-id "$BEDROCK_MODEL_ID"
```

Only the structured triage result goes to Bedrock. Raw logs, cost rows and arbitrary event fields are excluded. Treat model suggestions as unverified and review them before acting. Live AWS calls can incur charges. The demo container has no AWS CLI or credentials.

## Terraform monthly budget

Terraform 1.7+ and hashicorp/aws 5.50 through 6.x. Configure the AWS provider in your root module. This account-wide budget sends actual spend alerts above 80% and forecast alerts above 100%. It does not stop spending. Forecasts require sufficient usage history.

```hcl
module "cloudops" {
  source       = "git::https://github.com/amol-saraf-2076/terraform-aws-cloudops-toolkit.git?ref=v1.0.0"
  name         = "sandbox-monthly"
  monthly_usd  = 100
  alert_emails = ["ops@example.org"]
}
```

The repository has a public `v1.0.0` release and is compatible with Terraform module conventions, but it is not currently published in the Terraform Registry. The verified public Registry API endpoint for `amol-saraf-2076/terraform-aws-cloudops-toolkit/aws` returns no module, so use the pinned Git release above until publication is completed. Replace the example address before deployment. Use a sandbox account and inspect `terraform plan` before applying. Protect Terraform state because it contains recipient addresses.

### Backward compatibility

Existing configurations that set `name` are compatible. `name` is now required to prevent independent module instances from sharing the default AWS budget name. Configurations that relied on `cloudops-monthly` must add `name = "cloudops-monthly"` or another account-unique name; it remains the v1.0.0 behavior but is no longer implicit. Pin `ref=v1.0.0` if a caller must preserve the old interface exactly.

| Input | Type | Default |
| --- | --- | --- |
| name | string | required, 1–80 letters, numbers, underscores or hyphens |
| monthly_usd | number | required, positive USD in whole cents |
| alert_emails | set(string) | required, 1–10 recipients |

Outputs are budget_name and budget_id. To test without AWS credentials, run `terraform init -backend=false`, `terraform validate` and `terraform test` in this checkout. Initialization needs provider registry access.

## Kubernetes deployment platform

Use a disposable local kind cluster. Verify your context first. This manifest uses a locally loaded image, two replicas, a rolling update, probes, resource limits and a disruption budget.

```sh
kind create cluster --name cloudops
kind load docker-image cloudops-toolkit:1.0.0 --name cloudops
kubectl --context kind-cloudops apply -f kubernetes.yaml
kubectl --context kind-cloudops rollout status deployment/cloudops --timeout=120s
kubectl --context kind-cloudops port-forward service/cloudops 8080:80
```

For a failed update, inspect events and logs. If a healthy prior revision exists, use `kubectl --context kind-cloudops rollout undo deployment/cloudops`. Remove the disposable cluster with `kind delete cluster --name cloudops`.

## DevSecOps pipeline

GitHub Actions and GitLab CI run Python tests, mock Terraform plans, Kubernetes schema checks, a read-only container smoke test and a Trivy vulnerability gate. GitLab also checks infrastructure configuration. The optional manual GitLab publish job requires protected, masked DOCKERHUB_TOKEN as a project variable on the default branch. It pushes the scanned image tagged with the short commit SHA and version 1.0.0. Change the version before a subsequent release. The pipelines never apply infrastructure.
