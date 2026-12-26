import json
import unittest
from datetime import date
from unittest.mock import Mock
from toolkit import advise, ce_week, cost_delta, triage, report
from pathlib import Path

SAMPLE = json.loads(Path("sample.json").read_text())


class Toolkit(unittest.TestCase):
    def test_ranking(self):
        rows = report(SAMPLE)["costs"]
        self.assertEqual((rows[0]["service"], rows[0]["delta"]), ("EC2", "57.80"))
        self.assertTrue(rows[1]["new_charge"])

    def test_removed_and_zero(self):
        self.assertEqual(cost_delta({"a": 1}, {})[0]["delta"], "-1.00")
        self.assertEqual(cost_delta({}, {}), [])

    def test_finite(self):
        with self.assertRaises(ValueError):
            cost_delta({}, {"x": "NaN"})

    def test_page_merge(self):
        days = [{"TimePeriod": {"Start": f"2026-01-0{i}"}, "Groups": [
            {"Keys": ["EC2"], "Metrics": {"UnblendedCost": {"Amount": "1", "Unit": "USD"}}}
        ]} for i in range(1, 8)]
        run = Mock(side_effect=[json.dumps({"ResultsByTime": days[:2], "NextPageToken": "p"}),
                                json.dumps({"ResultsByTime": days[2:]})])
        self.assertEqual(ce_week(date(2026, 1, 8), run)["EC2"], 7)
        self.assertIn("p", run.call_args.args[0])

    def test_missing_day(self):
        with self.assertRaises(ValueError):
            ce_week(date(2026, 1, 8), Mock(return_value='{"ResultsByTime":[]}'))

    def test_event(self):
        self.assertEqual(triage(SAMPLE["incident"])["error_pct"], 4.8)
        self.assertEqual(triage(dict(SAMPLE["incident"], requests=0, errors=0))["state"],
                         "insufficient data")
        with self.assertRaises(ValueError):
            triage(dict(SAMPLE["incident"], errors=3000))

    def test_at_threshold(self):
        event = dict(SAMPLE["incident"], requests=100, errors=2, p95_ms=400)
        self.assertEqual(triage(event)["state"], "investigate")
        self.assertEqual(triage(dict(event, errors=1))["state"], "observe")

    def test_model_payload(self):
        run = Mock(return_value='{"output":{"message":{"content":[{"text":"review"}]}}}')
        summary = triage(dict(SAMPLE["incident"], logs="private-value"))
        self.assertEqual(advise(summary, "test", "us-east-1", run), "review")
        self.assertNotIn("private-value", str(run.call_args))
