"""
Phase 7 Unit Tests — Executive Dashboard, Shop PIN, Demo Data, and Agent Daily Summary.
"""

import unittest
from backend.tools import (
    reset_local_store,
    record_sale,
    get_dashboard_summary,
    load_demo_data,
    verify_shop_pin,
    _SALES_LOGS,
    _LOCAL_STORE
)
from backend.agent import DukaanAgent


class TestDashboardSummary(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_dashboard_summary_default(self):
        """Default store with no sales has 0 sales, 0 profit, valid daily summary."""
        dash = get_dashboard_summary()
        self.assertTrue(dash["success"])
        self.assertEqual(dash["today_sales"], 0.0)
        self.assertEqual(dash["estimated_profit"], 0.0)
        self.assertEqual(len(dash["top_sellers"]), 0)
        self.assertIn("roman_urdu", dash["daily_summary"])
        self.assertIn("urdu", dash["daily_summary"])

    def test_dashboard_summary_with_sales(self):
        """Selling 2kg Cheeni: revenue=320, cost=280, profit=40."""
        record_sale("cheeni", 2.0, "kg")
        dash = get_dashboard_summary()
        self.assertEqual(dash["today_sales"], 320.0)
        self.assertEqual(dash["estimated_profit"], 40.0)
        self.assertEqual(len(dash["top_sellers"]), 1)
        top = dash["top_sellers"][0]
        self.assertEqual(top["name"], "Cheeni")
        self.assertEqual(top["quantity"], 2.0)
        self.assertEqual(top["revenue"], 320.0)
        self.assertEqual(top["profit"], 40.0)


class TestShopPin(unittest.TestCase):
    def test_valid_pin(self):
        res = verify_shop_pin("1234")
        self.assertTrue(res["valid"])

    def test_invalid_pin(self):
        res = verify_shop_pin("9999")
        self.assertFalse(res["valid"])


class TestDemoDataLoader(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_load_demo_data_sets_rich_scenario(self):
        """load_demo_data should seed sales, set Cheeni critical, draft PO, and update udhaar."""
        res = load_demo_data()
        self.assertTrue(res["success"])
        dash = res["dashboard"]
        
        # Verify sales exist
        self.assertGreater(dash["today_sales"], 0)
        self.assertGreater(dash["estimated_profit"], 0)
        self.assertGreater(len(dash["top_sellers"]), 0)

        # Verify Cheeni stock was reduced to 5kg and is critical
        cheeni = _LOCAL_STORE["item_cheeni"]
        self.assertEqual(cheeni["stock_quantity"], 5.0)
        self.assertGreater(dash["low_stock_count"], 0)

        # Verify customer udhaar was recorded
        self.assertGreater(dash["total_udhaar"], 0)


class TestAgentDailySummaryIntent(unittest.TestCase):
    def setUp(self):
        reset_local_store()
        self.agent = DukaanAgent()

    def test_agent_daily_summary_query(self):
        """Asking 'aaj ka hisaab' invokes get_dashboard_summary and returns daily summary."""
        record_sale("cheeni", 5.0, "kg")
        res = self.agent.run("aaj ka hisaab")
        reply = res["reply"]
        self.assertIn("bikri", reply.lower())
        self.assertIn("munafa", reply.lower())
        self.assertTrue(len(res["activities"]) > 0)
        self.assertEqual(res["activities"][0]["tool"], "get_dashboard_summary")


if __name__ == "__main__":
    unittest.main()
