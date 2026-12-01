"""
Comprehensive Unit Tests for DukaanSaathi Phase 2.
Tests:
- Alias table and fuzzy item matching (including ambiguous queries)
- Each tool: record_sale, adjust_stock, get_low_stock, query_sales, get_product
- Post-write verification step for all modifying tools
- Agent logging to agent_logs
- End-to-end agent execution for the 3 specified user scenarios:
  1. "do kilo cheeni bik gayi"
  2. "atta kitna bacha hai?"
  3. "sab se kam stock kis cheez ka hai?"
"""

import os
import sys
import unittest

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.matching import resolve_item
from backend.tools import (
    record_sale,
    adjust_stock,
    get_low_stock,
    query_sales,
    get_product,
    get_agent_logs,
    reset_local_store,
    _get_item_from_store
)
from backend.agent import dukaan_agent

class TestDukaanSaathi(unittest.TestCase):

    def setUp(self):
        reset_local_store()

    # ---------------- 1. Matching & Alias Tests ----------------
    def test_alias_exact_matches(self):
        """Test exact alias resolutions across languages."""
        res_cheeni = resolve_item("cheeni")
        self.assertEqual(res_cheeni["status"], "matched")
        self.assertEqual(res_cheeni["item_id"], "item_cheeni")

        res_sugar = resolve_item("sugar")
        self.assertEqual(res_sugar["status"], "matched")
        self.assertEqual(res_sugar["item_id"], "item_cheeni")

        res_urdu = resolve_item("چینی")
        self.assertEqual(res_urdu["status"], "matched")
        self.assertEqual(res_urdu["item_id"], "item_cheeni")

        res_atta = resolve_item("آٹا")
        self.assertEqual(res_atta["status"], "matched")
        self.assertEqual(res_atta["item_id"], "item_atta")

    def test_fuzzy_matching(self):
        """Test misspelled or phonetic variants."""
        res_fuzzy_cheeni = resolve_item("chiny")
        self.assertEqual(res_fuzzy_cheeni["status"], "matched")
        self.assertEqual(res_fuzzy_cheeni["item_id"], "item_cheeni")

        res_fuzzy_atta = resolve_item("aata")
        self.assertEqual(res_fuzzy_atta["status"], "matched")
        self.assertEqual(res_fuzzy_atta["item_id"], "item_atta")

    def test_ambiguous_matching(self):
        """Test ambiguous query triggers clarification rather than guessing."""
        res_daal = resolve_item("daal")
        self.assertEqual(res_daal["status"], "ambiguous")
        self.assertIn("Daal Chana", res_daal["candidates"])
        self.assertIn("Daal Moong", res_daal["candidates"])

    def test_unknown_item(self):
        """Test non-existent item returns not_found."""
        res_unknown = resolve_item("unknown_gadget_xyz")
        self.assertEqual(res_unknown["status"], "not_found")

    # ---------------- 2. Tool Tests with Verify Step ----------------
    def test_record_sale_and_verify(self):
        """Test record_sale updates stock and verify step confirms read-back."""
        initial_stock = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(initial_stock, 20.0)

        # Sell 2 kg cheeni
        result = record_sale(item_name="cheeni", quantity=2.0, unit="kg")
        self.assertTrue(result["success"])
        self.assertTrue(result["verified"], "Post-write verify step must return True")
        self.assertEqual(result["new_stock"], 18.0)

        # Confirm read-back from store
        current = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(current, 18.0)

    def test_record_sale_insufficient_stock(self):
        """Test warning when attempting to sell more than stock on hand."""
        result = record_sale(item_name="cheeni", quantity=999.0, unit="kg")
        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result.get("warning"), "insufficient_stock")

    def test_adjust_stock_and_verify(self):
        """Test adjust_stock with reason and verification."""
        initial = _get_item_from_store("item_atta")["stock_quantity"]
        self.assertEqual(initial, 50.0)

        result = adjust_stock(item_name="atta", quantity_delta=10.0, unit="kg", reason="wholesaler_delivery")
        self.assertTrue(result["success"])
        self.assertTrue(result["verified"], "Verify step must confirm stock addition")
        self.assertEqual(result["new_stock"], 60.0)

        current = _get_item_from_store("item_atta")["stock_quantity"]
        self.assertEqual(current, 60.0)

    def test_get_product(self):
        """Test querying individual item info."""
        result = get_product("atta")
        self.assertTrue(result["success"])
        self.assertEqual(result["name"], "Atta")
        self.assertEqual(result["stock_quantity"], 50.0)
        self.assertEqual(result["unit"], "kg")

    def test_get_low_stock(self):
        """Test low stock identification."""
        result = get_low_stock(threshold=15.0)
        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        low_names = [item["name"] for item in result["low_stock_items"]]
        self.assertIn("Surkh Mirch", low_names)
        self.assertIn("Chai Patti", low_names)

    def test_query_sales(self):
        """Test sales log query and revenue aggregation."""
        record_sale(item_name="cheeni", quantity=2.0, unit="kg")
        record_sale(item_name="atta", quantity=5.0, unit="kg")

        sales_res = query_sales()
        self.assertTrue(sales_res["success"])
        self.assertGreaterEqual(sales_res["sales_count"], 2)
        self.assertGreater(sales_res["total_revenue_pkr"], 0)

    # ---------------- 3. Audit Logging Tests ----------------
    def test_agent_logs_recording(self):
        """Verify that every tool call creates an audit log entry in agent_logs."""
        record_sale(item_name="cheeni", quantity=1.0, unit="kg")
        logs = get_agent_logs(limit=5)
        self.assertGreater(len(logs), 0)
        latest_log = logs[0]
        self.assertEqual(latest_log["tool_name"], "record_sale")
        self.assertEqual(latest_log["verified"], True)
        self.assertIn("duration_ms", latest_log)

    # ---------------- 4. End-to-End Required Prompts ----------------
    def test_e2e_prompt_1_cheeni_sale(self):
        """Scenario 1: 'do kilo cheeni bik gayi'"""
        user_msg = "do kilo cheeni bik gayi"
        response = dukaan_agent.run(user_msg)

        # Verify activity tool call
        self.assertGreaterEqual(len(response["activities"]), 1)
        activity = response["activities"][0]
        self.assertEqual(activity["tool"], "record_sale")
        self.assertEqual(activity["args"]["quantity"], 2.0)
        self.assertTrue(activity["verified"], "Verification must be True")

        # Verify stock decreased from 20 to 18
        current_stock = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(current_stock, 18.0)

        # Verify response text adheres to system prompt style
        reply = response["reply"]
        self.assertTrue("2" in reply or "do" in reply.lower())
        self.assertIn("18", reply)
        print(f"\n[E2E Scenario 1] User: '{user_msg}'\n[Agent Response]: {reply}\n[Activity]: {activity}")

    def test_e2e_prompt_2_atta_stock(self):
        """Scenario 2: 'atta kitna bacha hai?'"""
        user_msg = "atta kitna bacha hai?"
        response = dukaan_agent.run(user_msg)

        self.assertGreaterEqual(len(response["activities"]), 1)
        activity = response["activities"][0]
        self.assertEqual(activity["tool"], "get_product")
        self.assertTrue(activity["verified"])

        reply = response["reply"]
        self.assertIn("50", reply)
        print(f"\n[E2E Scenario 2] User: '{user_msg}'\n[Agent Response]: {reply}\n[Activity]: {activity}")

    def test_e2e_prompt_3_low_stock(self):
        """Scenario 3: 'sab se kam stock kis cheez ka hai?'"""
        user_msg = "sab se kam stock kis cheez ka hai?"
        response = dukaan_agent.run(user_msg)

        self.assertGreaterEqual(len(response["activities"]), 1)
        activity = response["activities"][0]
        self.assertEqual(activity["tool"], "get_low_stock")
        self.assertTrue(activity["verified"])

        reply = response["reply"]
        # Lowest items are Surkh Mirch (12 kg) and Chai Patti (15 kg)
        self.assertTrue("Surkh Mirch" in reply or "Chai Patti" in reply)
        print(f"\n[E2E Scenario 3] User: '{user_msg}'\n[Agent Response]: {reply}\n[Activity]: {activity}")

if __name__ == "__main__":
    unittest.main(verbosity=2)
