"""
Direct FastAPI E2E Verification of Phase 5.
Uses fastapi.testclient.TestClient to test all endpoints and the 3 user commands.
"""

from fastapi.testclient import TestClient
from backend.main import app

def main():
    client = TestClient(app)

    print("=== 1. Health Check ===")
    res = client.get("/health")
    print(res.status_code, res.json())
    assert res.status_code == 200

    print("\n=== 2. Reset Store ===")
    res = client.post("/api/reset")
    print(res.status_code, res.json())
    assert res.status_code == 200

    print("\n=== 3. Initial Ali Balance ===")
    res = client.get("/api/customers/cust_ali")
    print(res.status_code, res.json())
    assert res.json()["current_balance"] == 800.0

    print("\n=== 4. Test 1: 'Ali ne 500 ka udhaar liya' ===")
    res1 = client.post("/chat", json={"message": "Ali ne 500 ka udhaar liya"})
    d1 = res1.json()
    print("Reply:", d1["reply"])
    print("Tool:", d1["activities"][0]["tool"])
    print("Verified:", d1["activities"][0]["verified"])
    assert "1,300" in d1["reply"] or "1300" in d1["reply"]
    assert d1["activities"][0]["verified"] is True

    print("\n=== 5. Test 2: 'Ali ne 200 de diye' ===")
    res2 = client.post("/chat", json={"message": "Ali ne 200 de diye"})
    d2 = res2.json()
    print("Reply:", d2["reply"])
    print("Tool:", d2["activities"][0]["tool"])
    print("Verified:", d2["activities"][0]["verified"])
    assert "1,100" in d2["reply"] or "1100" in d2["reply"]
    assert d2["activities"][0]["verified"] is True

    print("\n=== 6. Test 3: 'Ali ka kitna baqaya hai' ===")
    res3 = client.post("/chat", json={"message": "Ali ka kitna baqaya hai"})
    d3 = res3.json()
    print("Reply:", d3["reply"])
    print("Tool:", d3["activities"][0]["tool"])
    print("Verified:", d3["activities"][0]["verified"])
    assert "1,100" in d3["reply"] or "1100" in d3["reply"]
    assert d3["activities"][0]["verified"] is True

    print("\n=== 7. Verify Screen Customers Data ===")
    res_c = client.get("/api/customers/cust_ali")
    c_data = res_c.json()
    print("Ali Balance on Screen:", c_data["current_balance"])
    print("Total Transactions in Ledger:", len(c_data["history"]))
    for tx in c_data["history"]:
        print(f"  • [{tx['type'].upper()}] Rs. {tx['amount']} (Old: {tx['old_balance']} -> New: {tx['new_balance']})")
    assert c_data["current_balance"] == 1100.0

    print("\n=== 8. Ambiguity Disambiguation Test (Ali vs Ali Raza) ===")
    res_amb = client.post("/chat", json={"message": "Ali R ka kitna baqaya hai"})
    print("Reply:", res_amb.json()["reply"])
    assert "Koun sa customer" in res_amb.json()["reply"]
    assert "Ali" in res_amb.json()["reply"] and "Ali Raza" in res_amb.json()["reply"]

    print("\n=== 9. Draft Reminder Test ===")
    res_rem1 = client.post("/api/customers/cust_ali/reminder", json={"language": "roman_urdu"})
    print("Roman Urdu Reminder:", res_rem1.json()["reminder_text"])
    assert "Assalam-o-Alaikum Ali bhai" in res_rem1.json()["reminder_text"]
    assert "Rs. 1,100" in res_rem1.json()["reminder_text"]

    res_rem2 = client.post("/api/customers/cust_ali/reminder", json={"language": "urdu"})
    print("Urdu Script Reminder:", res_rem2.json()["reminder_text"])
    assert "السلام علیکم" in res_rem2.json()["reminder_text"]
    assert "1,100" in res_rem2.json()["reminder_text"]

    print("\n=======================================================")
    print("ALL PHASE 5 END-TO-END VERIFICATION CHECKS PASSED 100%!")
    print("=======================================================")

if __name__ == "__main__":
    main()
