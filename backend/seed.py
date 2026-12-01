"""
Seed script for DukaanSaathi Firestore Database.
Populates initial kiryana shop inventory, customer udhaar khata, and draft purchase orders
based on the DukaanSaathi Kiryana Shop Specification.
"""

import os
import sys
from datetime import datetime, timezone
from dotenv import load_dotenv

# Ensure backend module can be imported
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from backend.database import get_db

# Kiryana Items from DukaanSaathi Spec & Shopkeeper Domain
ITEMS_SEED_DATA = [
    {
        "id": "item_cheeni",
        "name": "Cheeni",
        "urdu_name": "چینی",
        "stock_quantity": 20.0,
        "unit": "kg",
        "cost_price": 140.0,
        "selling_price": 160.0,
        "low_stock_threshold": 10.0,
        "category": "Groceries",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_atta",
        "name": "Atta",
        "urdu_name": "آٹا",
        "stock_quantity": 50.0,
        "unit": "kg",
        "cost_price": 115.0,
        "selling_price": 130.0,
        "low_stock_threshold": 20.0,
        "category": "Flour & Grains",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_chai_patti",
        "name": "Chai Patti",
        "urdu_name": "چائے پتی",
        "stock_quantity": 15.0,
        "unit": "kg",
        "cost_price": 1200.0,
        "selling_price": 1450.0,
        "low_stock_threshold": 5.0,
        "category": "Beverages",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_ghee",
        "name": "Banaspati Ghee",
        "urdu_name": "بناسپتی گھی",
        "stock_quantity": 30.0,
        "unit": "kg",
        "cost_price": 480.0,
        "selling_price": 540.0,
        "low_stock_threshold": 8.0,
        "category": "Oils & Ghee",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_daal_chana",
        "name": "Daal Chana",
        "urdu_name": "دال چنا",
        "stock_quantity": 25.0,
        "unit": "kg",
        "cost_price": 240.0,
        "selling_price": 280.0,
        "low_stock_threshold": 10.0,
        "category": "Pulses",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_daal_moong",
        "name": "Daal Moong",
        "urdu_name": "دال مونگ",
        "stock_quantity": 20.0,
        "unit": "kg",
        "cost_price": 290.0,
        "selling_price": 330.0,
        "low_stock_threshold": 8.0,
        "category": "Pulses",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_basmati_rice",
        "name": "Basmati Chawal",
        "urdu_name": "باسمتی چاول",
        "stock_quantity": 40.0,
        "unit": "kg",
        "cost_price": 310.0,
        "selling_price": 360.0,
        "low_stock_threshold": 15.0,
        "category": "Flour & Grains",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_cooking_oil",
        "name": "Cooking Oil",
        "urdu_name": "کوکنگ آئل",
        "stock_quantity": 35.0,
        "unit": "liter",
        "cost_price": 490.0,
        "selling_price": 550.0,
        "low_stock_threshold": 10.0,
        "category": "Oils & Ghee",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_namak",
        "name": "Namak",
        "urdu_name": "نمک",
        "stock_quantity": 50.0,
        "unit": "packet",
        "cost_price": 40.0,
        "selling_price": 50.0,
        "low_stock_threshold": 15.0,
        "category": "Spices & Seasonings",
        "updated_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "item_surkh_mirch",
        "name": "Surkh Mirch",
        "urdu_name": "سرخ مرچ",
        "stock_quantity": 12.0,
        "unit": "kg",
        "cost_price": 750.0,
        "selling_price": 900.0,
        "low_stock_threshold": 4.0,
        "category": "Spices & Seasonings",
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
]

# Customers with Udhaar (Ledger) as referenced in prompt style examples
CUSTOMERS_SEED_DATA = [
    {
        "id": "cust_ali",
        "name": "Ali",
        "urdu_name": "علی",
        "phone": "+923001234567",
        "current_balance": 800.0,  # Ali had 800; taking 500 udhaar becomes 1300 as in prompt
        "created_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "cust_usman",
        "name": "Usman",
        "urdu_name": "عثمان",
        "phone": "+923019876543",
        "current_balance": 1500.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "cust_bilal",
        "name": "Bilal",
        "urdu_name": "بلال",
        "phone": "+923214567890",
        "current_balance": 350.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    },
    {
        "id": "cust_tariq",
        "name": "Tariq",
        "urdu_name": "طارق",
        "phone": "+923331122334",
        "current_balance": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
]

# Purchase Orders (Rule: Drafted by assistant, never auto-approved)
PURCHASE_ORDERS_SEED_DATA = [
    {
        "id": "po_draft_001",
        "supplier_name": "Lahore Wholesale Kiryana Mart",
        "status": "draft",
        "items": [
            {"item_name": "Cheeni", "quantity": 50, "unit": "kg", "estimated_rate": 140.0},
            {"item_name": "Chai Patti", "quantity": 10, "unit": "kg", "estimated_rate": 1200.0}
        ],
        "total_estimated": 19000.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
]

def seed_firestore():
    print("🌱 Connecting to Firestore...")
    db = get_db()
    if db is None:
        print("❌ Could not connect to Firestore. Check GCP_PROJECT_ID and GOOGLE_APPLICATION_CREDENTIALS.")
        sys.exit(1)

    print("📦 Seeding Kiryana items into Firestore ('items' collection)...")
    items_col = db.collection("items")
    for item in ITEMS_SEED_DATA:
        doc_id = item["id"]
        items_col.document(doc_id).set(item)
        print(f"  ✓ Added item: {item['name']} ({item['urdu_name']}) - {item['stock_quantity']} {item['unit']}")

    print("\n👥 Seeding Customers & Udhaar balances ('customers' collection)...")
    customers_col = db.collection("customers")
    for customer in CUSTOMERS_SEED_DATA:
        doc_id = customer["id"]
        customers_col.document(doc_id).set(customer)
        print(f"  ✓ Added customer: {customer['name']} - Baqaya Udhaar: Rs. {customer['current_balance']}")

    print("\n📋 Seeding Draft Purchase Orders ('purchase_orders' collection)...")
    po_col = db.collection("purchase_orders")
    for po in PURCHASE_ORDERS_SEED_DATA:
        doc_id = po["id"]
        po_col.document(doc_id).set(po)
        print(f"  ✓ Added draft PO: {po['id']} - Status: {po['status']} (Awaiting shopkeeper tap to approve)")

    print("\n✅ Firestore seeding completed successfully!")

if __name__ == "__main__":
    seed_firestore()
