"""
DukaanSaathi Phase 5 Udhaar & Customer Management Tests.
Covers:
1. record_udhaar with post-write verification
2. record_payment with post-write verification
3. get_customer_balance
4. Fuzzy customer matching and ambiguity handling (e.g. 'Ali' vs 'Ali Raza')
5. draft_reminder (polite Roman Urdu and Urdu script generation)
6. End-to-end sequence:
   - 'Ali ne 500 ka udhaar liya' -> balance 1300
   - 'Ali ne 200 de diye' -> balance 1100
   - 'Ali ka kitna baqaya hai' -> returns 1100
"""

import unittest
from backend.tools import (
    reset_local_store,
    resolve_customer,
    record_udhaar,
    record_payment,
    get_customer_balance,
    draft_reminder,
    get_all_customers
)
from backend.agent import DukaanAgent

class TestUdhaarPhase5(unittest.TestCase):

    def setUp(self):
        reset_local_store()

    def test_record_udhaar_with_verify(self):
        """Test udhaar creation, ledger entry, and post-write verification."""
        res = record_udhaar("Ali", 500.0, "Ghee and sugar credit")
        self.assertTrue(res["success"])
        self.assertTrue(res["verified"])
        self.assertEqual(res["amount_added"], 500.0)
        self.assertEqual(res["old_balance"], 800.0)
        self.assertEqual(res["new_balance"], 1300.0)
        self.assertIn("1,300", res["message"])

        # Verify ledger history
        bal_res = get_customer_balance("Ali")
        self.assertEqual(bal_res["current_balance"], 1300.0)
        self.assertGreaterEqual(len(bal_res["history"]), 2)
        last_tx = bal_res["history"][-1]
        self.assertEqual(last_tx["type"], "udhaar")
        self.assertEqual(last_tx["amount"], 500.0)

    def test_record_payment_with_verify(self):
        """Test customer payment/wasooli, balance reduction, and post-write verification."""
        # First add 500 to reach 1300
        record_udhaar("Ali", 500.0)

        # Pay 200
        res = record_payment("Ali", 200.0, "Cash payment")
        self.assertTrue(res["success"])
        self.assertTrue(res["verified"])
        self.assertEqual(res["amount_paid"], 200.0)
        self.assertEqual(res["old_balance"], 1300.0)
        self.assertEqual(res["new_balance"], 1100.0)
        self.assertIn("1,100", res["message"])

        # Verify balance
        bal_res = get_customer_balance("Ali")
        self.assertEqual(bal_res["current_balance"], 1100.0)
        last_tx = bal_res["history"][-1]
        self.assertEqual(last_tx["type"], "payment")
        self.assertEqual(last_tx["amount"], 200.0)

    def test_get_customer_balance(self):
        """Test querying customer balance."""
        res = get_customer_balance("Ali")
        self.assertTrue(res["success"])
        self.assertTrue(res["verified"])
        self.assertEqual(res["name"], "Ali")
        self.assertEqual(res["current_balance"], 800.0)
        self.assertIn("800", res["message"])

    def test_fuzzy_customer_matching_exact(self):
        """Test exact customer resolution for both Ali and Ali Raza."""
        res_ali = resolve_customer("Ali")
        self.assertEqual(res_ali["status"], "matched")
        self.assertEqual(res_ali["customer"]["name"], "Ali")

        res_ali_raza = resolve_customer("Ali Raza")
        self.assertEqual(res_ali_raza["status"], "matched")
        self.assertEqual(res_ali_raza["customer"]["name"], "Ali Raza")

        res_usman = resolve_customer("usman bhai")
        self.assertEqual(res_usman["status"], "matched")
        self.assertEqual(res_usman["customer"]["name"], "Usman")

    def test_fuzzy_customer_matching_ambiguity(self):
        """Test that when two names are close without an exact match, the agent asks."""
        # 'Ali R' matches both 'Ali' and 'Ali Raza'
        res = resolve_customer("Ali R")
        self.assertEqual(res["status"], "ambiguous")
        self.assertIn("Ali", res["candidates"])
        self.assertIn("Ali Raza", res["candidates"])
        self.assertIn("Koun sa customer", res["message"])

    def test_draft_reminder_roman_urdu(self):
        """Test drafting polite reminder in Roman Urdu."""
        res = draft_reminder("Ali", "roman_urdu")
        self.assertTrue(res["success"])
        self.assertTrue(res["verified"])
        self.assertIn("Assalam-o-Alaikum Ali bhai", res["reminder_text"])
        self.assertIn("Rs. 800", res["reminder_text"])
        self.assertIn("DukaanSaathi Kiryana Store", res["reminder_text"])

    def test_draft_reminder_urdu_script(self):
        """Test drafting polite reminder in Urdu script."""
        res = draft_reminder("Ali", "urdu")
        self.assertTrue(res["success"])
        self.assertTrue(res["verified"])
        self.assertIn("السلام علیکم", res["reminder_text"])
        self.assertIn("800", res["reminder_text"])
        self.assertIn("دکان ساتھی کریانہ اسٹور", res["reminder_text"])

    def test_draft_reminder_cleared_balance(self):
        """Test reminder when balance is zero."""
        res = draft_reminder("Tariq", "roman_urdu")
        self.assertTrue(res["success"])
        self.assertIn("koi baqaya nahi hai", res["reminder_text"])

    def test_phase5_three_queries_end_to_end(self):
        """
        Test the 3 core queries required for Phase 5 completion:
        1. 'Ali ne 500 ka udhaar liya' -> 800 + 500 = 1300
        2. 'Ali ne 200 de diye' -> 1300 - 200 = 1100
        3. 'Ali ka kitna baqaya hai' -> 1100
        """
        agent = DukaanAgent()

        # Step 1: Ali takes 500 udhaar
        ans1, act1 = agent._rule_based_agent_loop("Ali ne 500 ka udhaar liya")
        self.assertTrue(any(a["tool"] == "record_udhaar" and a["verified"] is True for a in act1))
        self.assertTrue("1,300" in ans1 or "1300" in ans1)

        # Verify intermediate balance
        bal1 = get_customer_balance("Ali")
        self.assertEqual(bal1["current_balance"], 1300.0)

        # Step 2: Ali pays 200
        ans2, act2 = agent._rule_based_agent_loop("Ali ne 200 de diye")
        self.assertTrue(any(a["tool"] == "record_payment" and a["verified"] is True for a in act2))
        self.assertTrue("1,100" in ans2 or "1100" in ans2)

        # Verify intermediate balance
        bal2 = get_customer_balance("Ali")
        self.assertEqual(bal2["current_balance"], 1100.0)

        # Step 3: Check Ali's balance
        ans3, act3 = agent._rule_based_agent_loop("Ali ka kitna baqaya hai")
        self.assertTrue(any(a["tool"] == "get_customer_balance" and a["verified"] is True for a in act3))
        self.assertTrue("1,100" in ans3 or "1100" in ans3)

    def test_ambiguity_in_agent_loop(self):
        """Test that agent loop asks when a query is ambiguous (e.g. 'Ali R ka kitna baqaya hai')."""
        agent = DukaanAgent()
        ans, act = agent._rule_based_agent_loop("Ali R ka kitna baqaya hai")
        self.assertIn("Koun sa customer", ans)
        self.assertTrue("Ali" in ans and "Ali Raza" in ans)

    def test_dukaan_agent_run_full_story_and_screen_sync(self):
        """
        Test the full end-to-end integration via dukaan_agent.run:
        1. 'Ali ne 500 ka udhaar liya'
        2. 'Ali ne 200 de diye'
        3. 'Ali ka kitna baqaya hai'
        4. Verifies screen data via get_all_customers matches exactly.
        """
        from backend.agent import dukaan_agent
        from backend.tools import get_all_customers

        # Initial state check
        all_c_init = {c["id"]: c for c in get_all_customers()}
        self.assertEqual(all_c_init["cust_ali"]["current_balance"], 800.0)

        # 1. Ali ne 500 ka udhaar liya
        res1 = dukaan_agent.run("Ali ne 500 ka udhaar liya")
        self.assertTrue(any(a["tool"] == "record_udhaar" and a["verified"] is True for a in res1["activities"]))
        self.assertTrue("1,300" in res1["reply"] or "1300" in res1["reply"])

        # 2. Ali ne 200 de diye
        res2 = dukaan_agent.run("Ali ne 200 de diye")
        self.assertTrue(any(a["tool"] == "record_payment" and a["verified"] is True for a in res2["activities"]))
        self.assertTrue("1,100" in res2["reply"] or "1100" in res2["reply"])

        # 3. Ali ka kitna baqaya hai
        res3 = dukaan_agent.run("Ali ka kitna baqaya hai")
        self.assertTrue(any(a["tool"] == "get_customer_balance" and a["verified"] is True for a in res3["activities"]))
        self.assertTrue("1,100" in res3["reply"] or "1100" in res3["reply"])

        # 4. Verify Screen State (get_all_customers)
        all_c = {c["id"]: c for c in get_all_customers()}
        ali = all_c["cust_ali"]
        self.assertEqual(ali["current_balance"], 1100.0)
        self.assertEqual(len(ali["history"]), 3)
        self.assertEqual(ali["history"][0]["amount"], 800.0)
        self.assertEqual(ali["history"][1]["type"], "udhaar")
        self.assertEqual(ali["history"][1]["amount"], 500.0)
        self.assertEqual(ali["history"][1]["new_balance"], 1300.0)
        self.assertEqual(ali["history"][2]["type"], "payment")
        self.assertEqual(ali["history"][2]["amount"], 200.0)
        self.assertEqual(ali["history"][2]["new_balance"], 1100.0)

        # 5. Disambiguation
        res_amb = dukaan_agent.run("Ali R ka kitna baqaya hai")
        self.assertIn("Koun sa customer", res_amb["reply"])
        self.assertTrue("Ali" in res_amb["reply"] and "Ali Raza" in res_amb["reply"])

        # 6. Draft reminder action
        res_rem = dukaan_agent.run("Ali ka reminder draft karo")
        self.assertIn("Assalam-o-Alaikum Ali bhai", res_rem["reply"])
        self.assertIn("Rs. 1,100", res_rem["reply"])

if __name__ == "__main__":
    unittest.main()
