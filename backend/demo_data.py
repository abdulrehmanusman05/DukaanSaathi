import uuid
import random
from datetime import datetime, timedelta, timezone
from backend.storage import (
    db_upsert_sale,
    db_upsert_purchase_order,
    db_upsert_customer,
    db_get_items,
    db_get_customers,
    db_upsert_item
)

def generate_full_demo_data(store_id: str):
    items = db_get_items(store_id)
    if not items:
        # If no items, fallback
        from backend.tools import seed_store_data
        seed_store_data(store_id)
        items = db_get_items(store_id)
    
    customers = db_get_customers(store_id)
    
    now = datetime.now(timezone.utc)
    
    # 1. Generate Sales for last 7 days
    if items:
        for i in range(40):
            days_ago = random.randint(0, 6)
            hours_ago = random.randint(0, 23)
            sale_time = now - timedelta(days=days_ago, hours=hours_ago)
            
            item = random.choice(items)
            qty = round(random.uniform(0.5, 5.0), 2)
            if item.get("unit") in ["packet", "bottle", "piece"]:
                qty = float(int(qty)) or 1.0
            
            rate = float(item.get("selling_price", 100))
            total = round(qty * rate, 2)
            
            sale_id = f"sale_{uuid.uuid4().hex[:10]}"
            sale = {
                "id": sale_id,
                "item_id": item["id"],
                "item_name": item["name"],
                "quantity": qty,
                "rate": rate,
                "total_amount": total,
                "note": "Demo sale",
                "timestamp": sale_time.isoformat()
            }
            db_upsert_sale(store_id, sale_id, sale)
            
            # Decrease stock
            if float(item.get("stock_quantity", 0)) > 0:
                item["stock_quantity"] = max(0.0, float(item.get("stock_quantity", 0)) - qty)
                db_upsert_item(store_id, item["id"], item)

    # 2. Add Udhaar transactions
    if customers:
        for cust in customers:
            cust_history = list(cust.get("history") or [])
            bal = float(cust.get("current_balance", 0))
            
            # Add a demo udhaar
            amt = random.choice([500, 1000, 1500])
            new_bal = bal + amt
            tx_id = f"tx_{uuid.uuid4().hex[:8]}"
            cust_history.append({
                "id": tx_id,
                "type": "udhaar",
                "amount": amt,
                "old_balance": bal,
                "new_balance": new_bal,
                "note": "Demo udhaar bill",
                "timestamp": (now - timedelta(days=2)).isoformat()
            })
            
            # Maybe a payment
            bal = new_bal
            pay_amt = random.choice([200, 500])
            new_bal = bal - pay_amt
            tx_id2 = f"tx_{uuid.uuid4().hex[:8]}"
            cust_history.append({
                "id": tx_id2,
                "type": "payment",
                "amount": pay_amt,
                "old_balance": bal,
                "new_balance": new_bal,
                "note": "Demo payment received",
                "timestamp": (now - timedelta(days=1)).isoformat()
            })
            
            cust["current_balance"] = new_bal
            cust["history"] = cust_history
            db_upsert_customer(store_id, cust["id"], cust)

    # 3. Add a few Purchase Orders
    supplier = "Al-Madina Wholesale Mart"
    po_items = []
    total_po_amount = 0
    for _ in range(3):
        item = random.choice(items)
        qty = random.randint(10, 50)
        rate = float(item.get("cost_price", 100))
        total = qty * rate
        total_po_amount += total
        po_items.append({
            "item_id": item["id"],
            "item_name": item["name"],
            "quantity": float(qty),
            "unit_cost": rate,
            "total_cost": total
        })
    
    po_id = f"po_{uuid.uuid4().hex[:10]}"
    po = {
        "id": po_id,
        "supplier_name": supplier,
        "status": "pending",
        "items": po_items,
        "total_amount": total_po_amount,
        "expected_delivery_date": (now + timedelta(days=2)).isoformat()[:10],
        "created_at": now.isoformat(),
        "updated_at": now.isoformat()
    }
    db_upsert_purchase_order(store_id, po_id, po)
