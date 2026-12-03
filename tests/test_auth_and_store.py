"""
Tests for Authentication (Sign Up, Sign In, Token Verification),
Database Persistence, Store Isolation, and Store CRUD (Items, Sales, Customers).
"""

import unittest
import uuid
from fastapi.testclient import TestClient
from backend.main import app


class TestAuthAndStoreCRUD(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_signup_login_and_store_crud(self):
        email1 = f"shop1_{uuid.uuid4().hex[:6]}@example.com"
        email2 = f"shop2_{uuid.uuid4().hex[:6]}@example.com"

        # 1. Sign up Shop 1
        r1 = self.client.post("/api/auth/signup", json={
            "email": email1,
            "password": "secret123",
            "full_name": "Bilal Ahmed",
            "shop_name": "Bilal Kiryana Store"
        })
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertTrue(d1["success"])
        token1 = d1["token"]
        headers1 = {"Authorization": f"Bearer {token1}"}

        # 2. Verify /api/auth/me
        me = self.client.get("/api/auth/me", headers=headers1)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["shop_name"], "Bilal Kiryana Store")

        # 3. Sign up Shop 2
        r2 = self.client.post("/api/auth/signup", json={
            "email": email2,
            "password": "secret456",
            "full_name": "Usman Khan",
            "shop_name": "Usman General Store"
        })
        self.assertEqual(r2.status_code, 200)
        token2 = r2.json()["token"]
        headers2 = {"Authorization": f"Bearer {token2}"}

        # 4. Create new item in Shop 1 and verify isolation from Shop 2
        add_item = self.client.post("/api/items", headers=headers1, json={
            "name": "Lays Masala",
            "urdu_name": "لیز مصالحہ",
            "stock_quantity": 40,
            "unit": "packet",
            "cost_price": 40,
            "selling_price": 50,
            "low_stock_threshold": 10,
            "supplier_name": "PepsiCo Distributor",
            "category": "Snacks"
        })
        self.assertEqual(add_item.status_code, 200)
        new_item = add_item.json()["item"]
        item_id = new_item["id"]

        items_shop1 = self.client.get("/api/items", headers=headers1).json()["items"]
        items_shop2 = self.client.get("/api/items", headers=headers2).json()["items"]
        self.assertTrue(any(it["id"] == item_id for it in items_shop1))
        self.assertFalse(any(it["id"] == item_id for it in items_shop2))

        # 5. Edit item in Shop 1
        upd_item = self.client.put(f"/api/items/{item_id}", headers=headers1, json={
            "selling_price": 60,
            "stock_quantity": 50
        })
        self.assertEqual(upd_item.status_code, 200)
        self.assertEqual(upd_item.json()["item"]["selling_price"], 60.0)
        self.assertEqual(upd_item.json()["item"]["stock_quantity"], 50.0)

        # 6. Create manual sale -> stock drops 50 -> 45
        sale_res = self.client.post("/api/sales", headers=headers1, json={
            "item_id": item_id,
            "quantity": 5,
            "rate": 60
        })
        self.assertEqual(sale_res.status_code, 200)
        sale_id = sale_res.json()["sale"]["sale_id"]
        self.assertEqual(sale_res.json()["item"]["stock_quantity"], 45.0)

        # 7. Edit sale quantity 5 -> 8 -> stock drops 45 -> 42
        upd_sale = self.client.put(f"/api/sales/{sale_id}", headers=headers1, json={
            "quantity": 8,
            "rate": 60
        })
        self.assertEqual(upd_sale.status_code, 200)
        self.assertEqual(upd_sale.json()["sale"]["total_amount"], 480.0)
        items_after = self.client.get("/api/items", headers=headers1).json()["items"]
        lays = next(it for it in items_after if it["id"] == item_id)
        self.assertEqual(lays["stock_quantity"], 42.0)

        # 8. Delete sale -> stock restores 42 -> 50
        del_sale = self.client.delete(f"/api/sales/{sale_id}", headers=headers1)
        self.assertEqual(del_sale.status_code, 200)
        items_after_del = self.client.get("/api/items", headers=headers1).json()["items"]
        lays_del = next(it for it in items_after_del if it["id"] == item_id)
        self.assertEqual(lays_del["stock_quantity"], 50.0)

        # 9. Add & edit customer
        cust_res = self.client.post("/api/customers", headers=headers1, json={
            "name": "Hamza",
            "urdu_name": "حمزہ",
            "phone": "+923001112223",
            "current_balance": 250
        })
        self.assertEqual(cust_res.status_code, 200)
        cust_id = cust_res.json()["customer"]["id"]
        upd_cust = self.client.put(f"/api/customers/{cust_id}", headers=headers1, json={
            "phone": "+923009998887"
        })
        self.assertEqual(upd_cust.status_code, 200)
        self.assertEqual(upd_cust.json()["customer"]["phone"], "+923009998887")

        # 10. Sign in with existing email
        login_res = self.client.post("/api/auth/login", json={
            "email": email1,
            "password": "secret123"
        })
        self.assertEqual(login_res.status_code, 200)
        self.assertEqual(login_res.json()["user"]["shop_name"], "Bilal Kiryana Store")

        # 11. Delete item
        del_item = self.client.delete(f"/api/items/{item_id}", headers=headers1)
        self.assertEqual(del_item.status_code, 200)


if __name__ == "__main__":
    unittest.main()
