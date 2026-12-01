"""
Transcript Generator for DukaanSaathi Phase 2.
Runs the three core user queries end-to-end through the /chat endpoint:
1. "do kilo cheeni bik gayi"
2. "atta kitna bacha hai?"
3. "sab se kam stock kis cheez ka hai?"
along with ambiguous and edge-case handling.
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import chat_endpoint, ChatRequest
from backend.tools import reset_local_store, _get_item_from_store

def run_transcript():
    reset_local_store()

    test_queries = [
        "do kilo cheeni bik gayi",
        "atta kitna bacha hai?",
        "sab se kam stock kis cheez ka hai?",
        "daal kitni hai?",  # Ambiguous test case
        "100 kilo cheeni bik gayi"  # Insufficient stock test case
    ]

    print("=" * 80)
    print("DUKAANSAATHI AGENT - PHASE 2 TEST TRANSCRIPT")
    print("=" * 80)

    for i, query in enumerate(test_queries, 1):
        print(f"\n[TURN {i}]")
        print(f"USER PROMPT: \"{query}\"")
        req = ChatRequest(message=query)
        resp = chat_endpoint(req)

        print(f"ASSISTANT REPLY: \"{resp['reply']}\"")
        print("AGENT ACTIVITY PANEL:")
        for act in resp["activities"]:
            verified_display = "✓ Verified (True)" if act["verified"] is True else ("✗ Not Verified (False)" if act["verified"] is False else "● Read Operation")
            print(f"  • Tool Name: {act['tool']}")
            print(f"  • Arguments: {json.dumps(act['args'])}")
            print(f"  • Result:    {json.dumps(act['result'])}")
            print(f"  • Status:    {verified_display}")

    print("\n" + "=" * 80)
    print("FINAL INVENTORY STATE CHECK:")
    cheeni = _get_item_from_store("item_cheeni")
    atta = _get_item_from_store("item_atta")
    print(f"  • Cheeni Stock: {cheeni['stock_quantity']} {cheeni['unit']} (Reduced from 20.0 kg by 2.0 kg)")
    print(f"  • Atta Stock:   {atta['stock_quantity']} {atta['unit']} (Untouched at 50.0 kg)")
    print("=" * 80)

if __name__ == "__main__":
    run_transcript()
