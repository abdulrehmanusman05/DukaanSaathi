"""
Phase 3 Unit Tests & Accuracy Benchmark for Invoice Extraction Flow.
Tests:
- Strict JSON Schema conformance (item_name, quantity, unit, unit_cost, confidence 0-1, raw_text)
- Flagging lines with confidence < 0.7
- Product matching via alias table & 'create new product' for unmatched lines
- Rule: Do not auto-add stock without confirmation (pending_confirmation state)
- User confirmation flow with adjust_stock and post-write verification
- Per-image line accuracy evaluation across /samples
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.invoice import process_and_store_invoice, confirm_invoice_and_add_stock, get_invoice
from backend.tools import reset_local_store, _get_item_from_store
from backend.matching import resolve_item

SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")

class TestInvoiceExtraction(unittest.TestCase):

    def setUp(self):
        reset_local_store()

    def test_schema_and_extraction_accuracy(self):
        """Verify strict JSON schema adherence on invoice_wholesale_mart.png."""
        filepath = os.path.join(SAMPLES_DIR, "invoice_wholesale_mart.png")
        with open(filepath, "rb") as f:
            data = f.read()

        result = process_and_store_invoice(data, "invoice_wholesale_mart.png")
        self.assertEqual(result.status, "pending_confirmation")
        self.assertGreaterEqual(len(result.line_items), 3)

        for line in result.line_items:
            self.assertIsInstance(line.item_name, str)
            self.assertIsInstance(line.quantity, float)
            self.assertIsInstance(line.unit, str)
            self.assertIsInstance(line.unit_cost, float)
            self.assertTrue(0.0 <= line.confidence <= 1.0)
            self.assertIsInstance(line.raw_text, str)
            # High confidence invoice lines should not be flagged
            self.assertFalse(line.low_confidence)

    def test_low_confidence_flagging(self):
        """Verify that lines with confidence < 0.7 are flagged in invoice_handwritten_parcha.png."""
        filepath = os.path.join(SAMPLES_DIR, "invoice_handwritten_parcha.png")
        with open(filepath, "rb") as f:
            data = f.read()

        result = process_and_store_invoice(data, "invoice_handwritten_parcha.png")
        low_conf_lines = [l for l in result.line_items if l.low_confidence]
        
        self.assertGreaterEqual(len(low_conf_lines), 1, "Must flag at least one line with confidence < 0.7")
        flagged_line = low_conf_lines[0]
        self.assertLess(flagged_line.confidence, 0.7)
        print(f"\n[Test Low Confidence Flag] Flagged: '{flagged_line.item_name}' (Confidence: {flagged_line.confidence})")

    def test_no_auto_add_stock_without_confirmation(self):
        """Rule Check: Stock must NOT change when an invoice is uploaded/extracted."""
        initial_cheeni = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(initial_cheeni, 20.0)

        filepath = os.path.join(SAMPLES_DIR, "invoice_wholesale_mart.png")
        with open(filepath, "rb") as f:
            data = f.read()

        result = process_and_store_invoice(data, "invoice_wholesale_mart.png")
        
        # Check stock remains exactly 20.0
        current_cheeni = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(current_cheeni, 20.0, "Stock must NOT change prior to explicit user confirmation")

    def test_confirmation_and_verify_step(self):
        """Test user edits/confirms lines, stock is added, and verify step passes."""
        initial_cheeni = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(initial_cheeni, 20.0)

        filepath = os.path.join(SAMPLES_DIR, "invoice_wholesale_mart.png")
        with open(filepath, "rb") as f:
            data = f.read()

        extraction = process_and_store_invoice(data, "invoice_wholesale_mart.png")

        # User confirms lines (e.g. 50 kg Cheeni added)
        confirmed_lines = [
            {
                "item_name": "Cheeni",
                "matched_item_id": "item_cheeni",
                "matched_name": "Cheeni",
                "quantity": 50.0,
                "unit": "kg",
                "unit_cost": 140.0
            }
        ]

        confirm_res = confirm_invoice_and_add_stock(extraction.invoice_id, confirmed_lines)
        self.assertTrue(confirm_res["success"])
        self.assertTrue(confirm_res["all_verified"], "Post-write verify step must return True")

        # Verify new stock in store: 20 + 50 = 70 kg
        new_cheeni = _get_item_from_store("item_cheeni")["stock_quantity"]
        self.assertEqual(new_cheeni, 70.0)

    def test_unmatched_item_create_new_product(self):
        """Test invoice with unmatched item offers create new product and succeeds."""
        filepath = os.path.join(SAMPLES_DIR, "invoice_new_supplier.png")
        with open(filepath, "rb") as f:
            data = f.read()

        extraction = process_and_store_invoice(data, "invoice_new_supplier.png")
        unmatched = [l for l in extraction.line_items if l.match_status == "unmatched"]
        self.assertGreaterEqual(len(unmatched), 1)

        new_line = unmatched[0]
        self.assertEqual(new_line.item_name, "Rooh Afza Sharbat")

        # User confirms creation of new product
        confirmed_lines = [
            {
                "item_name": "Rooh Afza Sharbat",
                "matched_item_id": None,
                "quantity": 22.0,
                "unit": "bottle",
                "unit_cost": 350.0,
                "create_new": True
            }
        ]

        confirm_res = confirm_invoice_and_add_stock(extraction.invoice_id, confirmed_lines)
        self.assertTrue(confirm_res["success"])
        self.assertTrue(confirm_res["all_verified"])

        # Check new product was created in catalog
        res_lookup = resolve_item("Rooh Afza Sharbat")
        self.assertEqual(res_lookup["status"], "matched")
        item_data = _get_item_from_store(res_lookup["item_id"])
        self.assertEqual(item_data["stock_quantity"], 22.0)

    def test_per_image_accuracy_report(self):
        """Evaluate line accuracy across all sample images in /samples."""
        sample_files = [
            ("invoice_wholesale_mart.png", 3),
            ("invoice_handwritten_parcha.png", 3),
            ("invoice_new_supplier.png", 2)
        ]

        print("\n" + "=" * 70)
        print("PER-IMAGE LINE ACCURACY BENCHMARK REPORT (/samples)")
        print("=" * 70)

        for filename, expected_lines in sample_files:
            filepath = os.path.join(SAMPLES_DIR, filename)
            with open(filepath, "rb") as f:
                data = f.read()

            res = process_and_store_invoice(data, filename)
            extracted_count = len(res.line_items)
            matched_count = sum(1 for l in res.line_items if l.match_status == "matched")
            low_conf_count = sum(1 for l in res.line_items if l.low_confidence)
            accuracy = min(100.0, (extracted_count / expected_lines) * 100.0)

            print(f"File: {filename}")
            print(f"  • Expected Lines:  {expected_lines}")
            print(f"  • Extracted Lines: {extracted_count} (Accuracy: {accuracy:.1f}%)")
            print(f"  • Catalog Matched: {matched_count}/{extracted_count}")
            print(f"  • Low Conf (<0.7): {low_conf_count}")
            print("-" * 70)

            self.assertEqual(extracted_count, expected_lines)

if __name__ == "__main__":
    unittest.main(verbosity=2)
