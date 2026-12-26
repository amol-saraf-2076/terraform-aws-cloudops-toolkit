"""Offline by default. Only explicit CLI options contact AWS."""
import argparse
import json
import subprocess
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def cost_delta(before, after):
    rows = []
    for name in sorted(before.keys() | after.keys()):
        old, new = (Decimal(str(d.get(name, 0))) for d in (before, after))
        if not old.is_finite() or not new.is_finite():
            raise ValueError("Expected finite costs")
        rows.append(dict(service=name, previous=str(old), current=str(new),
                         delta=f"{new-old:.2f}", new_charge=old == 0 and new > 0))
    return sorted(rows, key=lambda r: Decimal(r["delta"]), reverse=True)


def ce_week(end, run=subprocess.check_output):
    start = end - timedelta(days=7)
    cmd = ["aws", "ce", "get-cost-and-usage", "--region", "us-east-1",
           "--time-period", f"Start={start},End={end}", "--granularity", "DAILY",
           "--metrics", "UnblendedCost", "--group-by", "Type=DIMENSION,Key=SERVICE",
           "--output", "json", "--no-cli-pager"]
    totals, seen, token = {}, set(), None
    while True:
        args = cmd + (["--next-page-token", token] if token else [])
        page = json.loads(run(args, timeout=45))
        for day in page["ResultsByTime"]:
            seen.add(day["TimePeriod"]["Start"])
            for group in day["Groups"]:
                amount = group["Metrics"]["UnblendedCost"]
                if amount["Unit"] != "USD":
                    raise ValueError("Expected USD")
                key = group["Keys"][0]
                totals[key] = totals.get(key, Decimal(0)) + Decimal(amount["Amount"])
        token = page.get("NextPageToken")
        if not token:
            break
    if seen != {str(start + timedelta(days=i)) for i in range(7)}:
        raise ValueError("Incomplete Cost Explorer week")
    return totals


def triage(event):
    n, failures, latency = (event[k] for k in ("requests", "errors", "p95_ms"))
    deployed = event["recent_deploy"]
    if (any(type(x) is not int for x in (n, failures, latency))
            or type(deployed) is not bool or not 0 <= failures <= n or latency < 0):
        raise ValueError("Invalid incident metrics")
    rate = 100 * failures / n if n else None
    state = ("insufficient data" if n < 100 else
             "investigate" if rate >= 2 or latency >= 750 else "observe")
    checks = []
    if state == "insufficient data":
        checks.append("Verify telemetry and widen the observation window.")
    if state == "investigate":
        if deployed:
            checks.append("Compare error rates by revision before deciding on rollback.")
        if rate >= 2:
            checks.append("Group failing requests by route and response class.")
        if latency >= 750:
            checks.append("Compare dependency latency with the previous window.")
    return dict(state=state, requests=n, errors=failures, p95_ms=latency,
                error_pct=round(rate, 3) if n else None, recent_deploy=deployed, checks=checks)


def advise(summary, model, region, run=subprocess.check_output):
    prompt = ("Summarize the evidence below. Offer two hypotheses with read-only checks. "
              "Explicitly identify uncertainty. No commands or automatic changes. "
              + json.dumps(summary))
    messages = [{"role": "user", "content": [{"text": prompt}]}]
    response = run(["aws", "bedrock-runtime", "converse", "--model-id", model,
                    "--region", region, "--messages", json.dumps(messages),
                    "--inference-config", "maxTokens=400", "--output", "json",
                    "--no-cli-pager"], timeout=60)
    return json.loads(response)["output"]["message"]["content"][0]["text"]


def report(data):
    return {"costs": cost_delta(*data["weeks"]), "incident": triage(data["incident"])}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        pages = {"/": ("text/html", Path("index.html").read_bytes()),
                 "/report": ("application/json", self.server.payload),
                 "/ready": ("text/plain", b"ready"), "/live": ("text/plain", b"ok")}
        kind, body = pages.get(self.path, ("text/plain", b"not found"))
        self.send_response(200 if self.path in pages else 404)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="sample.json")
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--live-costs", action="store_true")
    parser.add_argument("--model-id")
    parser.add_argument("--region", default="us-east-1")
    args = parser.parse_args()
    if args.serve and (args.input != "sample.json" or args.live_costs or args.model_id):
        parser.error("Demo server accepts synthetic sample data only")
    data = json.loads(Path(args.input).read_text())
    if args.live_costs:
        end = datetime.now(timezone.utc).date()
        data["weeks"] = [ce_week(end - timedelta(days=7)), ce_week(end)]
    result = report(data)
    if args.model_id:
        result["unverified_ai_advice"] = advise(result["incident"], args.model_id, args.region)
    if args.serve:
        with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
            server.payload = json.dumps(result).encode()
            server.serve_forever()
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
