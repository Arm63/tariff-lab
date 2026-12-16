import json
import tempfile
import unittest
from pathlib import Path

from api.plans import get_plans
from app import build


class CatalogTests(unittest.TestCase):
    def test_catalog_contract(self):
        plans = get_plans()["plans"]
        self.assertGreaterEqual(len(plans), 3)
        self.assertEqual(plans, sorted(plans, key=lambda plan: plan["price_amd"]))
        for plan in plans:
            for key in ("id", "name", "name_hy"):
                self.assertTrue(plan[key])
            for key in ("price_amd", "data_gb", "minutes", "roaming_gb"):
                self.assertIsInstance(plan[key], int)
                self.assertGreaterEqual(plan[key], 0)

    def test_sevan_plan_present(self):
        ids = [plan["id"] for plan in get_plans()["plans"]]
        self.assertIn("sevanx", ids)

    def test_pages_matches_live_api(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            build(site)
            self.assertEqual(json.loads((site / "api/plans.json").read_bytes()), get_plans())
            self.assertIn('id="offline"', (site / "index.html").read_text(encoding="utf-8"))
            for plan in get_plans()["plans"]:
                self.assertTrue((site / (plan["id"] + ".svg")).is_file())
            self.assertFalse((site / "db").exists())
