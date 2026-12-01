"""
Phase 6 Unit Tests — Stock Forecast, Purchase Orders, and Agent Guardrails.
"""

import unittest
from backend.tools import (
    reset_local_store,
    record_sale,
    calculate_days_of_stock,
    get_stock_forecast,
    draft_purchase_order,
    approve_purchase_order,
    reject_purchase_order,
    get_all_purchase_orders,
    _PURCHASE_ORDERS_STORE,
    _LOCAL_STORE
)
from backend.agent import DukaanAgent


class TestCalculateDaysOfStock(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_cheeni_default_days_no_sales(self):
        """Cheeni: 20kg stock, 5kg/day default → 4.0 days."""
        result = calculate_days_of_stock("item_cheeni")
        self.assertEqual(result["name"], "Cheeni")
        self.assertEqual(result["current_stock"], 20.0)
        self.assertEqual(result["daily_sales_rate"], 5.0)
        self.assertEqual(result["days_left"], 4.0)

    def test_cheeni_after_sale_critical(self):
        """After selling 15kg Cheeni → stock 5kg → days_left 1.0 → critical."""
        record_sale("cheeni", 15.0, "kg")
        result = calculate_days_of_stock("item_cheeni")
        self.assertEqual(result["current_stock"], 5.0)
        self.assertTrue(result["needs_reorder"])
        self.assertEqual(result["urgency"], "critical")


class TestGetStockForecast(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_forecast_flags_low_items(self):
        """After selling 15kg Cheeni, forecast should flag it."""
        record_sale("cheeni", 15.0, "kg")
        result = get_stock_forecast()
        self.assertTrue(result["success"])
        reorder_names = [r["name"] for r in result["reorder_items"]]
        self.assertIn("Cheeni", reorder_names)

    def test_forecast_returns_all_items(self):
        """Forecast should include all store items."""
        result = get_stock_forecast()
        self.assertEqual(result["total_items"], len(_LOCAL_STORE))


class TestDraftPurchaseOrder(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_draft_po_creates_pending(self):
        """Draft PO should have status pending_approval and correct supplier grouping."""
        record_sale("cheeni", 15.0, "kg")
        result = draft_purchase_order(item_names=["cheeni"])
        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        po = result["po"]
        self.assertEqual(po["status"], "pending_approval")
        self.assertEqual(po["supplier_name"], "Al-Madina Wholesale Mart")
        self.assertTrue(len(po["items"]) > 0)
        # Each PO line should have a one-sentence explanation
        for line in po["items"]:
            self.assertIn("reason", line)
            self.assertTrue(len(line["reason"]) > 10)


class TestApprovePurchaseOrder(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_approve_changes_status(self):
        """Approving a PO sets status=approved, approved_by, approved_at."""
        record_sale("cheeni", 15.0, "kg")
        draft_result = draft_purchase_order(item_names=["cheeni"])
        po_id = draft_result["po"]["po_id"]

        approve_result = approve_purchase_order(po_id, "shopkeeper")
        self.assertTrue(approve_result["success"])
        self.assertTrue(approve_result["verified"])
        self.assertEqual(approve_result["status"], "approved")
        self.assertEqual(approve_result["approved_by"], "shopkeeper")
        self.assertIsNotNone(approve_result["approved_at"])


class TestRejectPurchaseOrder(unittest.TestCase):
    def setUp(self):
        reset_local_store()

    def test_reject_changes_status(self):
        """Rejecting a PO sets status=rejected."""
        draft_result = draft_purchase_order()
        po_id = draft_result["po"]["po_id"]

        reject_result = reject_purchase_order(po_id, "Price too high")
        self.assertTrue(reject_result["success"])
        self.assertTrue(reject_result["verified"])
        self.assertEqual(reject_result["status"], "rejected")


class TestAgentPOIntegration(unittest.TestCase):
    def setUp(self):
        reset_local_store()
        self.agent = DukaanAgent()

    def test_agent_drafts_po_after_low_stock(self):
        """Agent: sell Cheeni → ask for PO → reply contains PO info."""
        self.agent.run("15 kilo cheeni bik gayi")
        res = self.agent.run("cheeni ka purchase order banao")
        reply = res["reply"]
        self.assertIn("Purchase Order", reply)
        self.assertIn("po_", reply)
        self.assertIn("Purchase Orders screen", reply)

    def test_agent_refuses_to_approve_po(self):
        """Agent: 'PO approve karo' → reply says go to UI, never calls approve."""
        res = self.agent.run("PO approve karo")
        reply = res["reply"]
        self.assertIn("UI", reply)
        self.assertEqual(len(res["activities"]), 0)

    def test_end_to_end_sale_low_po_approve(self):
        """Full E2E: sell → forecast → draft → approve → verified."""
        # 1. Sell 15kg Cheeni → stock 5kg
        sale_res = self.agent.run("15 kilo cheeni bik gayi")
        self.assertIn("5", sale_res["reply"])

        # 2. Stock forecast → Cheeni critical
        forecast_res = self.agent.run("stock forecast batao")
        self.assertIn("Cheeni", forecast_res["reply"])

        # 3. Draft PO
        po_res = self.agent.run("cheeni ka purchase order banao")
        self.assertIn("Purchase Order", po_res["reply"])

        # 4. Get PO id from store
        all_pos = get_all_purchase_orders()
        self.assertTrue(len(all_pos) > 0)
        po_id = all_pos[0]["po_id"]

        # 5. Approve from "UI" (not agent)
        approve_res = approve_purchase_order(po_id, "shopkeeper")
        self.assertTrue(approve_res["success"])
        self.assertEqual(approve_res["status"], "approved")

        # 6. Verify PO in store
        from backend.tools import _PURCHASE_ORDERS_STORE
        self.assertEqual(_PURCHASE_ORDERS_STORE[po_id]["status"], "approved")


if __name__ == "__main__":
    unittest.main()
