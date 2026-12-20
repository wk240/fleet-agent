import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/qiguanche-fleet/scripts"


class FleetSkillTests(unittest.TestCase):
    def run_check(self, name, payload):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / name)], input=json.dumps(payload),
            capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)

    def test_expiry_counts_future_categories_together_and_checks_dates(self):
        result = self.run_check("check-expiry-records.py", {
            "as_of": "2026-12-19",
            "result": {
                "days_ahead": 30, "expired": [],
                "urgent_7_days": [{"warning_type": "insurance", "expire_date": "2026-12-21", "days_left": 3}],
                "upcoming": [{"warning_type": "insurance", "expire_date": "2026-12-29", "days_left": 10}] * 49,
            },
        })
        self.assertEqual(result["possible_truncation"], [{"warning_type": "insurance", "window": "future", "returned": 50}])
        self.assertIn("days_left_mismatch", [issue["code"] for issue in result["issues"]])
        recheck = self.run_check("check-expiry-records.py", {"result": {"days_ahead": 15}})
        self.assertIn("missing_as_of", [issue["code"] for issue in recheck["issues"]])

    def test_fuel_keeps_candidate_and_checks_both_odometer_neighbors(self):
        record = {"plate_number": "粤B12345", "occur_time": "2026-12-19 12:00:00", "amount": "320.00", "fuel_liters": 40, "odometer_km": 8800}
        history = [
            {"id": 1, "plate_number": "粤B12345", "occur_time": "2026-12-19 09:00:00", "amount": 320, "receipt_code": "SYS-1", "odometer_km": 8900},
            {"id": 2, "plate_number": "粤B12345", "occur_time": "2026-12-19 17:00:00", "amount": 400, "odometer_km": 9000},
            {"id": 3, "plate_number": "粤B123450", "occur_time": "2026-12-19 12:00:00", "amount": 320, "odometer_km": 9999},
        ]
        result = self.run_check("check-fuel-record.py", {"record": record, "history": history})
        self.assertEqual(result["unit_price"], "8.00")
        self.assertEqual(result["duplicate_candidates"], [{"id": 1, "receipt_code": "SYS-1", "matched": ["date", "amount"]}])
        self.assertEqual([(issue["code"], issue["id"]) for issue in result["issues"]], [("odometer_out_of_order", 1)])
        record["odometer_km"] = 9050
        result = self.run_check("check-fuel-record.py", {"record": record, "history": history})
        self.assertIn({"code": "odometer_out_of_order", "id": 2}, result["issues"])

    def test_cost_only_compares_confirmed_scopes_and_nonzero_mileage(self):
        current = {"period": "2026-12-01 ~ 2026-12-15", "total_cost": 1300, "total_km": 100, "caliber_note": "same", "breakdown": {"refuel": 800, "repair": 500}}
        prior = {"period": "2026-11-01 ~ 2026-11-15", "total_cost": 1000, "caliber_note": "same", "breakdown": {"refuel": 400, "repair": 600}}
        result = self.run_check("check-cost-comparison.py", {"current": current, "baseline": prior, "same_scope": True})
        self.assertEqual(result["cost_delta"], "300.00")
        self.assertEqual(result["category_deltas"][0], {"category": "refuel", "delta": "400.00"})
        self.assertNotIn("cost_per_100km_delta", result)
        self.assertIn("missing_or_zero_mileage", result["issues"])
        prior["total_km"] = 100
        payload = {"current": current, "baseline": prior, "same_scope": True}
        self.assertEqual(self.run_check("check-cost-comparison.py", payload)["cost_per_100km_delta"], "300.00")
        payload["same_scope"] = False
        self.assertNotIn("cost_delta", self.run_check("check-cost-comparison.py", payload))

    def test_fuel_missing_history_fields_are_evidence_gaps(self):
        record = {"plate_number": "粤B12345", "occur_time": "2026-12-19", "amount": 320, "fuel_liters": 0, "odometer_km": 8800}
        history = [{"id": 1, "plate_number": "粤B12345", "occur_time": "2026-12-19", "amount": 320}]
        result = self.run_check("check-fuel-record.py", {"record": record, "history": history})
        self.assertIsNone(result["unit_price"])
        self.assertIn("history_odometer_unavailable", [issue["code"] for issue in result["issues"]])
        self.assertEqual(result["duplicate_candidates"][0]["matched"], ["date", "amount"])


if __name__ == "__main__":
    unittest.main()
