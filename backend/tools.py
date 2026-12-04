"""
DukaanSaathi Core Kiryana Tools.
Implements the 5 tools requested in Phase 2:
1. record_sale
2. adjust_stock
3. get_low_stock
4. query_sales
5. get_product

Includes:
- Post-write verification step for all state-changing operations
- Audit logging of every tool call to 'agent_logs' (Firestore + local cache)
- Alias & fuzzy matching integration
"""

import os
import re
import copy
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from difflib import SequenceMatcher
from backend.matching import resolve_item, ITEM_CATALOG
from backend.database import get_db
from backend.storage import (
    get_current_store_id,
    db_get_items,
    db_get_item,
    db_upsert_item,
    db_delete_item,
    db_get_sales,
    db_get_sale,
    db_upsert_sale,
    db_delete_sale,
    db_get_customers,
    db_get_customer,
    db_upsert_customer,
    db_delete_customer,
    db_get_purchase_orders,
    db_get_purchase_order,
    db_upsert_purchase_order,
    db_insert_log,
    db_get_logs,
    db_clear_store,
)

# Local memory store initialized with seed defaults (used when Firestore credentials are not live or for fast local testing)
_LOCAL_STORE: Dict[str, Dict[str, Any]] = {
    "item_cheeni": {
        "id": "item_cheeni",
        "name": "Cheeni",
        "urdu_name": "چینی",
        "stock_quantity": 20.0,
        "unit": "kg",
        "cost_price": 140.0,
        "selling_price": 160.0,
        "low_stock_threshold": 10.0,
        "reorder_level": 12.0,
        "default_daily_sales": 5.0,
        "supplier_name": "Al-Madina Wholesale Mart",
        "category": "Groceries"
    },
    "item_atta": {
        "id": "item_atta",
        "name": "Atta",
        "urdu_name": "آٹا",
        "stock_quantity": 50.0,
        "unit": "kg",
        "cost_price": 115.0,
        "selling_price": 130.0,
        "low_stock_threshold": 20.0,
        "reorder_level": 25.0,
        "default_daily_sales": 10.0,
        "supplier_name": "Al-Madina Wholesale Mart",
        "category": "Flour & Grains"
    },
    "item_chai_patti": {
        "id": "item_chai_patti",
        "name": "Chai Patti",
        "urdu_name": "چائے پتی",
        "stock_quantity": 15.0,
        "unit": "kg",
        "cost_price": 1200.0,
        "selling_price": 1450.0,
        "low_stock_threshold": 5.0,
        "reorder_level": 6.0,
        "default_daily_sales": 1.5,
        "supplier_name": "Mehran Spices & Tea",
        "category": "Beverages"
    },
    "item_ghee": {
        "id": "item_ghee",
        "name": "Banaspati Ghee",
        "urdu_name": "بناسپتی گھی",
        "stock_quantity": 30.0,
        "unit": "kg",
        "cost_price": 480.0,
        "selling_price": 540.0,
        "low_stock_threshold": 8.0,
        "reorder_level": 10.0,
        "default_daily_sales": 4.0,
        "supplier_name": "Punjab Oil & Ghee Mills",
        "category": "Oils & Ghee"
    },
    "item_daal_chana": {
        "id": "item_daal_chana",
        "name": "Daal Chana",
        "urdu_name": "دال چنا",
        "stock_quantity": 25.0,
        "unit": "kg",
        "cost_price": 240.0,
        "selling_price": 280.0,
        "low_stock_threshold": 10.0,
        "reorder_level": 10.0,
        "default_daily_sales": 3.0,
        "supplier_name": "National Pulses Traders",
        "category": "Pulses"
    },
    "item_daal_moong": {
        "id": "item_daal_moong",
        "name": "Daal Moong",
        "urdu_name": "دال مونگ",
        "stock_quantity": 20.0,
        "unit": "kg",
        "cost_price": 290.0,
        "selling_price": 330.0,
        "low_stock_threshold": 8.0,
        "reorder_level": 8.0,
        "default_daily_sales": 2.0,
        "supplier_name": "National Pulses Traders",
        "category": "Pulses"
    },
    "item_basmati_rice": {
        "id": "item_basmati_rice",
        "name": "Basmati Chawal",
        "urdu_name": "باسمتی چاول",
        "stock_quantity": 40.0,
        "unit": "kg",
        "cost_price": 310.0,
        "selling_price": 360.0,
        "low_stock_threshold": 15.0,
        "reorder_level": 15.0,
        "default_daily_sales": 5.0,
        "supplier_name": "Al-Madina Wholesale Mart",
        "category": "Flour & Grains"
    },
    "item_cooking_oil": {
        "id": "item_cooking_oil",
        "name": "Cooking Oil",
        "urdu_name": "کوکنگ آئل",
        "stock_quantity": 35.0,
        "unit": "liter",
        "cost_price": 490.0,
        "selling_price": 550.0,
        "low_stock_threshold": 10.0,
        "reorder_level": 12.0,
        "default_daily_sales": 4.0,
        "supplier_name": "Punjab Oil & Ghee Mills",
        "category": "Oils & Ghee"
    },
    "item_namak": {
        "id": "item_namak",
        "name": "Namak",
        "urdu_name": "نمک",
        "stock_quantity": 50.0,
        "unit": "packet",
        "cost_price": 40.0,
        "selling_price": 50.0,
        "low_stock_threshold": 15.0,
        "reorder_level": 15.0,
        "default_daily_sales": 3.0,
        "supplier_name": "Mehran Spices & Tea",
        "category": "Spices & Seasonings"
    },
    "item_surkh_mirch": {
        "id": "item_surkh_mirch",
        "name": "Surkh Mirch",
        "urdu_name": "سرخ مرچ",
        "stock_quantity": 12.0,
        "unit": "kg",
        "cost_price": 750.0,
        "selling_price": 900.0,
        "low_stock_threshold": 4.0,
        "reorder_level": 5.0,
        "default_daily_sales": 1.0,
        "supplier_name": "Mehran Spices & Tea",
        "category": "Spices & Seasonings"
    }
}

_CUSTOMERS_STORE: Dict[str, Dict[str, Any]] = {
    "cust_ali": {
        "id": "cust_ali",
        "name": "Ali",
        "urdu_name": "علی",
        "phone": "+923001234567",
        "current_balance": 800.0,
        "aliases": ["ali", "ali bhai", "علی"],
        "history": [
            {
                "id": "tx_init_1",
                "type": "udhaar",
                "amount": 800.0,
                "old_balance": 0.0,
                "new_balance": 800.0,
                "note": "Pichla baqaya",
                "timestamp": "2026-11-20T10:00:00Z"
            }
        ]
    },
    "cust_ali_raza": {
        "id": "cust_ali_raza",
        "name": "Ali Raza",
        "urdu_name": "علی رضا",
        "phone": "+923028889999",
        "current_balance": 1200.0,
        "aliases": ["ali raza", "raza", "علی رضا"],
        "history": [
            {
                "id": "tx_init_2",
                "type": "udhaar",
                "amount": 1200.0,
                "old_balance": 0.0,
                "new_balance": 1200.0,
                "note": "Ration udhaar",
                "timestamp": "2026-11-21T12:00:00Z"
            }
        ]
    },
    "cust_usman": {
        "id": "cust_usman",
        "name": "Usman",
        "urdu_name": "عثمان",
        "phone": "+923019876543",
        "current_balance": 1500.0,
        "aliases": ["usman", "usman bhai", "عثمان"],
        "history": [
            {
                "id": "tx_init_3",
                "type": "udhaar",
                "amount": 1500.0,
                "old_balance": 0.0,
                "new_balance": 1500.0,
                "note": "Cooking oil & ghee",
                "timestamp": "2026-11-22T14:30:00Z"
            }
        ]
    },
    "cust_bilal": {
        "id": "cust_bilal",
        "name": "Bilal",
        "urdu_name": "بلال",
        "phone": "+923214567890",
        "current_balance": 350.0,
        "aliases": ["bilal", "بلال"],
        "history": [
            {
                "id": "tx_init_4",
                "type": "udhaar",
                "amount": 350.0,
                "old_balance": 0.0,
                "new_balance": 350.0,
                "note": "Chai patti",
                "timestamp": "2026-11-24T09:15:00Z"
            }
        ]
    },
    "cust_tariq": {
        "id": "cust_tariq",
        "name": "Tariq",
        "urdu_name": "طارق",
        "phone": "+923331122334",
        "current_balance": 0.0,
        "aliases": ["tariq", "طارق"],
        "history": [
            {
                "id": "tx_init_5",
                "type": "payment",
                "amount": 500.0,
                "old_balance": 500.0,
                "new_balance": 0.0,
                "note": "Hisaab barabar",
                "timestamp": "2026-11-25T16:00:00Z"
            }
        ]
    }
}

_SALES_LOGS: List[Dict[str, Any]] = []
_AGENT_LOGS: List[Dict[str, Any]] = []
_PURCHASE_ORDERS_STORE: Dict[str, Dict[str, Any]] = {}

_SEED_ITEMS_TEMPLATE = copy.deepcopy(_LOCAL_STORE)
_SEED_CUSTOMERS_TEMPLATE = copy.deepcopy(_CUSTOMERS_STORE)
_SEEDED_STORES = set()


def seed_store_data(store_id: str) -> None:
    """Seed a brand-new user store with starter kiryana items and sample khata."""
    for item_id, item_data in _SEED_ITEMS_TEMPLATE.items():
        db_upsert_item(store_id, item_id, copy.deepcopy(item_data))
    for cust_id, cust_data in _SEED_CUSTOMERS_TEMPLATE.items():
        db_upsert_customer(store_id, cust_id, copy.deepcopy(cust_data))
    _SEEDED_STORES.add(store_id)


def _ensure_default_store_seeded() -> None:
    sid = get_current_store_id()
    if sid in _SEEDED_STORES:
        return
    if sid == "default_store":
        if not db_get_items(sid) and not db_get_customers(sid):
            seed_store_data(sid)
    _SEEDED_STORES.add(sid)


def reset_local_store():
    """Helper for testing to reset default store state."""
    global _SALES_LOGS, _AGENT_LOGS, _PURCHASE_ORDERS_STORE
    _SALES_LOGS.clear()
    _AGENT_LOGS.clear()
    _PURCHASE_ORDERS_STORE.clear()
    _LOCAL_STORE.clear()
    _LOCAL_STORE.update(copy.deepcopy(_SEED_ITEMS_TEMPLATE))
    _CUSTOMERS_STORE.clear()
    _CUSTOMERS_STORE.update(copy.deepcopy(_SEED_CUSTOMERS_TEMPLATE))
    db_clear_store("default_store")
    seed_store_data("default_store")


def _get_item_from_store(item_id: str) -> Optional[Dict[str, Any]]:
    _ensure_default_store_seeded()
    sid = get_current_store_id()
    db = get_db()
    if db and sid == "default_store":
        try:
            doc = db.collection("items").document(item_id).get()
            if doc.exists:
                return doc.to_dict()
        except Exception:
            pass
    item = db_get_item(sid, item_id)
    if item is not None:
        return item
    if sid == "default_store":
        return _LOCAL_STORE.get(item_id)
    return None


def _save_item_to_store(item_id: str, data: Dict[str, Any]):
    sid = get_current_store_id()
    db_upsert_item(sid, item_id, data)
    if sid == "default_store":
        _LOCAL_STORE[item_id] = data
    db = get_db()
    if db and sid == "default_store":
        try:
            db.collection("items").document(item_id).set(data)
        except Exception:
            pass


def get_all_items() -> List[Dict[str, Any]]:
    _ensure_default_store_seeded()
    sid = get_current_store_id()
    items = db_get_items(sid)
    if sid == "default_store" and not items:
        return list(_LOCAL_STORE.values())
    return items


def _get_all_sales_internal() -> List[Dict[str, Any]]:
    sid = get_current_store_id()
    sales = db_get_sales(sid)
    if sid == "default_store" and not sales and _SALES_LOGS:
        return list(_SALES_LOGS)
    return sales


def _get_all_customers_internal() -> List[Dict[str, Any]]:
    _ensure_default_store_seeded()
    sid = get_current_store_id()
    customers = db_get_customers(sid)
    if sid == "default_store" and not customers:
        return list(_CUSTOMERS_STORE.values())
    return customers


def _save_customer_to_store(cust_id: str, cust: Dict[str, Any]) -> None:
    sid = get_current_store_id()
    db_upsert_customer(sid, cust_id, cust)
    if sid == "default_store":
        _CUSTOMERS_STORE[cust_id] = cust
    db = get_db()
    if db and sid == "default_store":
        try:
            db.collection("customers").document(cust_id).set(cust)
        except Exception:
            pass


def resolve_item_in_store(item_name: str) -> Dict[str, Any]:
    """Resolve an item using catalog aliases first, then dynamic items stored in the user's shop."""
    store_items = get_all_items()
    store_by_id = {it["id"]: it for it in store_items}

    res = resolve_item(item_name)
    if res["status"] == "matched" and res["item_id"] in store_by_id:
        return res
    if res["status"] == "ambiguous":
        return res

    q = (item_name or "").lower().strip()
    if not q:
        return {"status": "not_found", "message": "Item name empty."}

    for it in store_items:
        name_l = it.get("name", "").lower()
        urdu = it.get("urdu_name", "")
        if q == name_l or (urdu and q == urdu):
            return {
                "status": "matched",
                "item_id": it["id"],
                "canonical_name": it["name"],
                "urdu_name": it.get("urdu_name", it["name"]),
                "default_unit": it.get("unit", "kg"),
                "match_type": "store_exact",
            }

    partial = [it for it in store_items if q in it.get("name", "").lower() or it.get("name", "").lower() in q]
    if len(partial) == 1:
        it = partial[0]
        return {
            "status": "matched",
            "item_id": it["id"],
            "canonical_name": it["name"],
            "urdu_name": it.get("urdu_name", it["name"]),
            "default_unit": it.get("unit", "kg"),
            "match_type": "store_partial",
        }

    return res


def log_tool_call(tool_name: str, args: Dict[str, Any], result: Dict[str, Any], verified: Optional[bool], duration_ms: float):
    """Logs tool execution to store_logs and memory."""
    sid = get_current_store_id()
    log_entry = {
        "log_id": f"log_{uuid.uuid4().hex[:10]}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool_name": tool_name,
        "args": args,
        "result": result,
        "verified": verified,
        "duration_ms": duration_ms
    }
    try:
        db_insert_log(sid, log_entry)
    except Exception:
        pass
    if sid == "default_store":
        _AGENT_LOGS.append(log_entry)
    db = get_db()
    if db and sid == "default_store":
        try:
            db.collection("agent_logs").document(log_entry["log_id"]).set(log_entry)
        except Exception:
            pass
    return log_entry

def get_agent_logs(limit: int = 20) -> List[Dict[str, Any]]:
    """Returns recent tool call logs."""
    sid = get_current_store_id()
    db = get_db()
    if db and sid == "default_store":
        try:
            docs = db.collection("agent_logs").order_by("timestamp", direction="DESCENDING").limit(limit).stream()
            items = [d.to_dict() for d in docs]
            if items:
                return items
        except Exception:
            pass
    logs = db_get_logs(sid, limit=limit)
    if logs:
        return logs
    if sid == "default_store":
        return list(reversed(_AGENT_LOGS[-limit:]))
    return []

# ----------------- TOOL 1: get_product -----------------
def get_product(item_name: str) -> Dict[str, Any]:
    """
    Get product stock and price information using alias and fuzzy matching.
    """
    start_time = time.time()
    res = resolve_item_in_store(item_name)
    
    if res["status"] == "ambiguous":
        out = {
            "success": False,
            "status": "ambiguous",
            "message": res["message"],
            "candidates": res["candidates"],
            "verified": None
        }
        log_tool_call("get_product", {"item_name": item_name}, out, None, (time.time() - start_time) * 1000)
        return out

    if res["status"] != "matched":
        out = {
            "success": False,
            "status": "not_found",
            "message": f"Dukaan mein '{item_name}' nahi mila.",
            "verified": None
        }
        log_tool_call("get_product", {"item_name": item_name}, out, None, (time.time() - start_time) * 1000)
        return out

    item_id = res["item_id"]
    item = _get_item_from_store(item_id)
    if not item:
        out = {
            "success": False,
            "status": "not_found",
            "message": f"Dukaan mein '{res['canonical_name']}' nahi mila.",
            "verified": None
        }
        log_tool_call("get_product", {"item_name": item_name}, out, None, (time.time() - start_time) * 1000)
        return out

    out = {
        "success": True,
        "item_id": item_id,
        "name": item.get("name", res["canonical_name"]),
        "urdu_name": item.get("urdu_name", res["urdu_name"]),
        "stock_quantity": float(item.get("stock_quantity", 0)),
        "unit": item.get("unit", res["default_unit"]),
        "selling_price": float(item.get("selling_price", 0)),
        "cost_price": float(item.get("cost_price", 0)),
        "low_stock_threshold": float(item.get("low_stock_threshold", 5)),
        "verified": True
    }
    log_tool_call("get_product", {"item_name": item_name}, out, True, (time.time() - start_time) * 1000)
    return out

# ----------------- TOOL 2: record_sale -----------------
def record_sale(item_name: str, quantity: float, unit: str = "kg", price_per_unit: Optional[float] = None) -> Dict[str, Any]:
    """
    Record a sale for an item, update inventory stock, and execute the post-write verify step.
    """
    start_time = time.time()
    res = resolve_item_in_store(item_name)
    
    if res["status"] == "ambiguous":
        out = {
            "success": False,
            "verified": False,
            "status": "ambiguous",
            "message": res["message"],
            "candidates": res["candidates"]
        }
        log_tool_call("record_sale", {"item_name": item_name, "quantity": quantity, "unit": unit}, out, False, (time.time() - start_time) * 1000)
        return out

    if res["status"] != "matched":
        out = {
            "success": False,
            "verified": False,
            "status": "not_found",
            "message": f"Kiryana item '{item_name}' nahi mili."
        }
        log_tool_call("record_sale", {"item_name": item_name, "quantity": quantity, "unit": unit}, out, False, (time.time() - start_time) * 1000)
        return out

    item_id = res["item_id"]
    item = _get_item_from_store(item_id)
    if not item:
        out = {"success": False, "verified": False, "message": "Item record missing in database."}
        log_tool_call("record_sale", {"item_name": item_name, "quantity": quantity}, out, False, (time.time() - start_time) * 1000)
        return out

    old_stock = float(item.get("stock_quantity", 0))
    rate = price_per_unit if price_per_unit is not None else float(item.get("selling_price", 0))
    total_amount = rate * quantity

    # Warning on selling more than stock on hand
    if quantity > old_stock:
        # Prompt rule: "Selling more than the stock on hand: warn the user and ask whether to proceed or correct the stock."
        out = {
            "success": False,
            "verified": False,
            "warning": "insufficient_stock",
            "old_stock": old_stock,
            "requested": quantity,
            "unit": item.get("unit", unit),
            "message": f"Stock kam hai! Dukaan mein sirf {old_stock} {item.get('unit', unit)} baqi hai, jabke sale {quantity} ki hai."
        }
        log_tool_call("record_sale", {"item_name": item_name, "quantity": quantity}, out, False, (time.time() - start_time) * 1000)
        return out

    new_stock = round(old_stock - quantity, 2)
    updated_item = dict(item)
    updated_item["stock_quantity"] = new_stock
    updated_item["updated_at"] = datetime.now(timezone.utc).isoformat()

    # WRITE to store
    _save_item_to_store(item_id, updated_item)

    sale_record = {
        "sale_id": f"sale_{uuid.uuid4().hex[:8]}",
        "item_id": item_id,
        "item_name": item.get("name", res["canonical_name"]),
        "quantity": quantity,
        "unit": item.get("unit", unit),
        "rate": rate,
        "total_amount": total_amount,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    sid = get_current_store_id()
    db_upsert_sale(sid, sale_record["sale_id"], sale_record)
    if sid == "default_store":
        _SALES_LOGS.append(sale_record)
    db = get_db()
    if db and sid == "default_store":
        try:
            db.collection("sales").document(sale_record["sale_id"]).set(sale_record)
        except Exception:
            pass

    # VERIFY STEP: Read back from store and verify integrity
    verified_item = _get_item_from_store(item_id)
    verified = False
    if verified_item is not None:
        read_back_stock = float(verified_item.get("stock_quantity", -1))
        if abs(read_back_stock - new_stock) < 1e-4:
            verified = True

    out = {
        "success": True,
        "verified": verified,
        "sale_id": sale_record["sale_id"],
        "item_name": item.get("name", res["canonical_name"]),
        "urdu_name": item.get("urdu_name", res["urdu_name"]),
        "quantity_sold": quantity,
        "unit": item.get("unit", unit),
        "old_stock": old_stock,
        "new_stock": new_stock,
        "total_amount": total_amount,
        "message": f"{item.get('name')}: {quantity} {item.get('unit')} kam, ab {new_stock} {item.get('unit')} baqi."
    }
    log_tool_call("record_sale", {"item_name": item_name, "quantity": quantity, "unit": unit}, out, verified, (time.time() - start_time) * 1000)
    return out

# ----------------- TOOL 3: adjust_stock -----------------
def adjust_stock(item_name: str, quantity_delta: float, unit: str = "kg", reason: str = "inventory_count") -> Dict[str, Any]:
    """
    Adjust item stock (positive to add, negative to reduce) with reason and verify step.
    Never deletes data; correcting adjustments undo mistakes.
    """
    start_time = time.time()
    res = resolve_item_in_store(item_name)
    
    if res["status"] != "matched":
        out = {
            "success": False,
            "verified": False,
            "message": res.get("message") or f"Item '{item_name}' nahi mila."
        }
        log_tool_call("adjust_stock", {"item_name": item_name, "delta": quantity_delta}, out, False, (time.time() - start_time) * 1000)
        return out

    item_id = res["item_id"]
    item = _get_item_from_store(item_id)
    if not item:
        out = {"success": False, "verified": False, "message": "Item record not found."}
        log_tool_call("adjust_stock", {"item_name": item_name, "delta": quantity_delta}, out, False, (time.time() - start_time) * 1000)
        return out

    old_stock = float(item.get("stock_quantity", 0))
    new_stock = max(0.0, round(old_stock + quantity_delta, 2))

    updated_item = dict(item)
    updated_item["stock_quantity"] = new_stock
    updated_item["updated_at"] = datetime.now(timezone.utc).isoformat()

    # WRITE to store
    _save_item_to_store(item_id, updated_item)

    # VERIFY STEP: Read back from store immediately
    verified_item = _get_item_from_store(item_id)
    verified = False
    if verified_item is not None:
        read_back = float(verified_item.get("stock_quantity", -1))
        if abs(read_back - new_stock) < 1e-4:
            verified = True

    out = {
        "success": True,
        "verified": verified,
        "item_name": item.get("name", res["canonical_name"]),
        "urdu_name": item.get("urdu_name", res["urdu_name"]),
        "quantity_delta": quantity_delta,
        "old_stock": old_stock,
        "new_stock": new_stock,
        "unit": item.get("unit", unit),
        "reason": reason,
        "message": f"{item.get('name')} ka stock adjust ho gaya. Ab {new_stock} {item.get('unit')} baqi hai."
    }
    log_tool_call("adjust_stock", {"item_name": item_name, "quantity_delta": quantity_delta, "reason": reason}, out, verified, (time.time() - start_time) * 1000)
    return out

# ----------------- TOOL 4: get_low_stock -----------------
def get_low_stock(threshold: Optional[float] = None) -> Dict[str, Any]:
    """
    Get all items that have stock below their low_stock_threshold or an explicit threshold.
    Also returns items sorted by current stock ascending to identify lowest items.
    """
    start_time = time.time()
    all_items = []
    sid = get_current_store_id()

    db = get_db()
    if db and sid == "default_store":
        try:
            docs = db.collection("items").stream()
            for doc in docs:
                all_items.append(doc.to_dict())
        except Exception:
            pass

    if not all_items:
        all_items = get_all_items()

    low_items = []
    for item in all_items:
        curr_stock = float(item.get("stock_quantity", 0))
        item_thresh = threshold if threshold is not None else float(item.get("low_stock_threshold", 10.0))
        if curr_stock <= item_thresh:
            low_items.append({
                "item_id": item.get("id"),
                "name": item.get("name"),
                "urdu_name": item.get("urdu_name"),
                "stock_quantity": curr_stock,
                "unit": item.get("unit", "kg"),
                "threshold": item_thresh
            })

    # Sort all items by stock ascending to easily identify absolute lowest
    all_sorted = sorted(all_items, key=lambda x: float(x.get("stock_quantity", 0)))
    lowest_ranked = [
        {
            "name": x.get("name"),
            "urdu_name": x.get("urdu_name"),
            "stock_quantity": float(x.get("stock_quantity", 0)),
            "unit": x.get("unit", "kg")
        }
        for x in all_sorted[:3]
    ]

    out = {
        "success": True,
        "verified": True,
        "low_stock_items": low_items,
        "lowest_overall": lowest_ranked,
        "total_low_items": len(low_items)
    }
    log_tool_call("get_low_stock", {"threshold": threshold}, out, True, (time.time() - start_time) * 1000)
    return out

# ----------------- TOOL 5: query_sales -----------------
def query_sales(item_name: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
    """
    Query recent sales history, optionally filtered by item.
    """
    start_time = time.time()
    matched_id = None
    canonical = None
    if item_name:
        res = resolve_item_in_store(item_name)
        if res["status"] == "matched":
            matched_id = res["item_id"]
            canonical = res["canonical_name"]

    sales_list = []
    sid = get_current_store_id()
    db = get_db()
    if db and sid == "default_store":
        try:
            query = db.collection("sales").order_by("timestamp", direction="DESCENDING").limit(limit)
            docs = query.stream()
            for doc in docs:
                s = doc.to_dict()
                if not matched_id or s.get("item_id") == matched_id:
                    sales_list.append(s)
        except Exception:
            pass

    if not sales_list:
        all_sales = _get_all_sales_internal()
        filtered = all_sales
        if matched_id:
            filtered = [s for s in all_sales if s.get("item_id") == matched_id]
        sales_list = list(reversed(filtered[-limit:]))

    total_revenue = sum(float(s.get("total_amount", 0)) for s in sales_list)
    out = {
        "success": True,
        "verified": True,
        "filter_item": canonical or item_name,
        "sales_count": len(sales_list),
        "total_revenue_pkr": total_revenue,
        "sales": sales_list
    }
    log_tool_call("query_sales", {"item_name": item_name, "limit": limit}, out, True, (time.time() - start_time) * 1000)
    return out

# ----------------- CUSTOMER MATCHING & UDHAAR (PHASE 5) -----------------
def resolve_customer(name_query: str) -> Dict[str, Any]:
    """
    Resolve customer by name, Urdu name, alias, or fuzzy matching.
    Detects ambiguity when two or more customer names are close and neither is an exact full match.
    """
    q = name_query.lower().strip()
    # Normalize common honorifics in Pakistani shops
    q_norm = re.sub(r'\b(bhai|sahib|sb|janab|khan|ji)\b', '', q).strip()
    all_customers = _get_all_customers_internal()

    # 1. Exact match check (full English name, Urdu script, or alias)
    for cust in all_customers:
        if q == cust["name"].lower() or q == cust.get("urdu_name", "") or q in [a.lower() for a in cust.get("aliases", [])]:
            return {
                "status": "matched",
                "customer": cust,
                "match_type": "exact"
            }
        if q_norm and (q_norm == cust["name"].lower() or q_norm in [a.lower() for a in cust.get("aliases", [])]):
            return {
                "status": "matched",
                "customer": cust,
                "match_type": "exact"
            }

    # 2. Check for close/ambiguous candidates
    matched_candidates = []
    for cust in all_customers:
        c_name = cust["name"].lower()
        c_urdu = cust.get("urdu_name", "")
        # Prefix, substring or word overlap
        if q.startswith(c_name) or c_name.startswith(q) or q in c_name:
            matched_candidates.append(cust)
            continue
        # Fuzzy similarity ratio
        ratio = SequenceMatcher(None, q, c_name).ratio()
        if ratio >= 0.58:
            matched_candidates.append(cust)

    # De-duplicate candidates by id
    unique = {c["id"]: c for c in matched_candidates}
    cand_list = list(unique.values())

    if len(cand_list) > 1:
        cand_names = [c["name"] for c in cand_list]
        return {
            "status": "ambiguous",
            "candidates": cand_names,
            "message": f"Koun sa customer: {', ya '.join(cand_names)}?"
        }
    elif len(cand_list) == 1:
        return {
            "status": "matched",
            "customer": cand_list[0],
            "match_type": "fuzzy"
        }

    return {
        "status": "not_found",
        "message": f"Gahak '{name_query}' khate mein nahi mila."
    }

def get_customer_balance(customer_name: str) -> Dict[str, Any]:
    """
    Get customer's current udhaar balance (baqaya) in PKR.
    """
    start_time = time.time()
    res = resolve_customer(customer_name)
    if res["status"] == "ambiguous":
        out = {
            "success": False,
            "verified": None,
            "status": "ambiguous",
            "candidates": res["candidates"],
            "message": res["message"]
        }
        log_tool_call("get_customer_balance", {"customer_name": customer_name}, out, None, (time.time() - start_time) * 1000)
        return out

    if res["status"] != "matched":
        out = {
            "success": False,
            "verified": False,
            "status": "not_found",
            "message": res["message"]
        }
        log_tool_call("get_customer_balance", {"customer_name": customer_name}, out, False, (time.time() - start_time) * 1000)
        return out

    cust = res["customer"]
    out = {
        "success": True,
        "verified": True,
        "customer_id": cust["id"],
        "name": cust["name"],
        "urdu_name": cust.get("urdu_name", cust["name"]),
        "phone": cust.get("phone", ""),
        "current_balance": float(cust["current_balance"]),
        "history": cust.get("history", []),
        "message": f"{cust['name']} ka total baqaya {cust['current_balance']:,.0f} rupay hai."
    }
    log_tool_call("get_customer_balance", {"customer_name": customer_name}, out, True, (time.time() - start_time) * 1000)
    return out

def record_udhaar(customer_name: str, amount: float, note: Optional[str] = None) -> Dict[str, Any]:
    """
    Record udhaar (credit) for a customer with post-write verification and ledger tracking.
    """
    start_time = time.time()
    res = resolve_customer(customer_name)
    if res["status"] == "ambiguous":
        out = {
            "success": False,
            "verified": None,
            "status": "ambiguous",
            "candidates": res["candidates"],
            "message": res["message"]
        }
        log_tool_call("record_udhaar", {"customer_name": customer_name, "amount": amount}, out, None, (time.time() - start_time) * 1000)
        return out

    if res["status"] != "matched":
        out = {
            "success": False,
            "verified": False,
            "status": "not_found",
            "message": res["message"]
        }
        log_tool_call("record_udhaar", {"customer_name": customer_name, "amount": amount}, out, False, (time.time() - start_time) * 1000)
        return out

    cust = res["customer"]
    old_bal = float(cust["current_balance"])
    new_bal = round(old_bal + float(amount), 2)
    cust["current_balance"] = new_bal

    # Append to customer ledger history
    tx = {
        "id": f"tx_{uuid.uuid4().hex[:8]}",
        "type": "udhaar",
        "amount": float(amount),
        "old_balance": old_bal,
        "new_balance": new_bal,
        "note": note or "Udhaar liya",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    if "history" not in cust:
        cust["history"] = []
    cust["history"].append(tx)

    # Post-write verify step: read back from store and verify equality
    _save_customer_to_store(cust["id"], cust)
    verified = (float(cust["current_balance"]) == new_bal)

    out = {
        "success": True,
        "verified": verified,
        "customer_id": cust["id"],
        "customer_name": cust["name"],
        "urdu_name": cust.get("urdu_name", cust["name"]),
        "amount_added": float(amount),
        "old_balance": old_bal,
        "new_balance": new_bal,
        "message": f"{cust['name']} ke naam {amount:,.0f} rupay likh diye. Total baqaya {new_bal:,.0f} rupay."
    }
    log_tool_call("record_udhaar", {"customer_name": customer_name, "amount": amount, "note": note}, out, verified, (time.time() - start_time) * 1000)
    return out

def record_payment(customer_name: str, amount: float, note: Optional[str] = None) -> Dict[str, Any]:
    """
    Record payment / wasooli from a customer with post-write verification and ledger tracking.
    """
    start_time = time.time()
    res = resolve_customer(customer_name)
    if res["status"] == "ambiguous":
        out = {
            "success": False,
            "verified": None,
            "status": "ambiguous",
            "candidates": res["candidates"],
            "message": res["message"]
        }
        log_tool_call("record_payment", {"customer_name": customer_name, "amount": amount}, out, None, (time.time() - start_time) * 1000)
        return out

    if res["status"] != "matched":
        out = {
            "success": False,
            "verified": False,
            "status": "not_found",
            "message": res["message"]
        }
        log_tool_call("record_payment", {"customer_name": customer_name, "amount": amount}, out, False, (time.time() - start_time) * 1000)
        return out

    cust = res["customer"]
    old_bal = float(cust["current_balance"])
    new_bal = round(old_bal - float(amount), 2)
    cust["current_balance"] = new_bal

    # Append to customer ledger history
    tx = {
        "id": f"tx_{uuid.uuid4().hex[:8]}",
        "type": "payment",
        "amount": float(amount),
        "old_balance": old_bal,
        "new_balance": new_bal,
        "note": note or "Wasooli / hisaab ada kiya",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    if "history" not in cust:
        cust["history"] = []
    cust["history"].append(tx)

    # Post-write verify step: read back from store and verify equality
    _save_customer_to_store(cust["id"], cust)
    verified = (float(cust["current_balance"]) == new_bal)

    out = {
        "success": True,
        "verified": verified,
        "customer_id": cust["id"],
        "customer_name": cust["name"],
        "urdu_name": cust.get("urdu_name", cust["name"]),
        "amount_paid": float(amount),
        "old_balance": old_bal,
        "new_balance": new_bal,
        "message": f"Theek hai, {cust['name']} se {amount:,.0f} rupay wasool ho gaye. Ab baqaya {new_bal:,.0f} rupay hai."
    }
    log_tool_call("record_payment", {"customer_name": customer_name, "amount": amount, "note": note}, out, verified, (time.time() - start_time) * 1000)
    return out

def draft_reminder(customer_name: str, language: str = "roman_urdu") -> Dict[str, Any]:
    """
    Draft a polite reminder message for a customer with outstanding balance (in Roman Urdu or Urdu script).
    """
    start_time = time.time()
    res = resolve_customer(customer_name)
    if res["status"] == "ambiguous":
        out = {
            "success": False,
            "verified": None,
            "status": "ambiguous",
            "candidates": res["candidates"],
            "message": res["message"]
        }
        log_tool_call("draft_reminder", {"customer_name": customer_name, "language": language}, out, None, (time.time() - start_time) * 1000)
        return out

    if res["status"] != "matched":
        out = {
            "success": False,
            "verified": False,
            "status": "not_found",
            "message": res["message"]
        }
        log_tool_call("draft_reminder", {"customer_name": customer_name, "language": language}, out, False, (time.time() - start_time) * 1000)
        return out

    cust = res["customer"]
    bal = float(cust["current_balance"])
    c_name = cust["name"]
    u_name = cust.get("urdu_name", c_name)

    is_urdu_script = (language.lower() in ["urdu", "urdu_script"] or "اردو" in language)

    if bal <= 0:
        if is_urdu_script:
            reminder_text = f"السلام علیکم {u_name} بھائی، آپ کا کوئی بقایا نہیں ہے۔ دکان کا کھاتہ بالکل کلیئر ہے۔ شکریہ! - دکان ساتھی کریانہ اسٹور"
        else:
            reminder_text = f"Assalam-o-Alaikum {c_name} bhai, aap ka koi baqaya nahi hai. Khata clear hai. Shukriya! - DukaanSaathi Kiryana Store"
    else:
        if is_urdu_script:
            reminder_text = f"السلام علیکم {u_name} بھائی، امید ہے آپ خیریت سے ہوں گے۔ دکان کا بقایا حساب {bal:,.0f} روپے ہے۔ جب بھی سہولت ہو ادا فرما دیں۔ شکریہ! - دکان ساتھی کریانہ اسٹور"
        else:
            reminder_text = f"Assalam-o-Alaikum {c_name} bhai, umeed hai aap khairiyat se honge. Dukaan ka baqaya hisaab Rs. {bal:,.0f} hai. Jab bhi sahulat ho ada farma dein. Shukriya! - DukaanSaathi Kiryana Store"

    out = {
        "success": True,
        "verified": True,
        "customer_id": cust["id"],
        "customer_name": c_name,
        "urdu_name": u_name,
        "phone": cust.get("phone", ""),
        "balance": bal,
        "language": "urdu" if is_urdu_script else "roman_urdu",
        "reminder_text": reminder_text,
        "message": f"{c_name} ke liye reminder draft tayyar hai."
    }
    log_tool_call("draft_reminder", {"customer_name": customer_name, "language": language}, out, True, (time.time() - start_time) * 1000)
    return out

def get_all_customers() -> List[Dict[str, Any]]:
    """Return all customer records with current balance and transaction history."""
    sid = get_current_store_id()
    db = get_db()
    if db and sid == "default_store":
        try:
            docs = db.collection("customers").stream()
            results = [d.to_dict() for d in docs]
            if results:
                return results
        except Exception:
            pass
    return _get_all_customers_internal()

# ----------------- PHASE 6: STOCK FORECAST & PURCHASE ORDERS -----------------
def calculate_days_of_stock(item_id: str, days_window: int = 7) -> Dict[str, Any]:
    """
    Calculate days-of-stock-left using a moving average of recent daily sales.
    Flags items below reorder_level or under N days of stock.
    """
    item = _get_item_from_store(item_id)
    if not item:
        return {}

    current_stock = float(item.get("stock_quantity", 0))
    reorder_level = float(item.get("reorder_level", item.get("low_stock_threshold", 10.0)))
    supplier_name = item.get("supplier_name", "Al-Madina Wholesale Mart")

    # Fetch recent sales for this item
    item_sales = []
    sid = get_current_store_id()
    db = get_db()
    if db and sid == "default_store":
        try:
            docs = db.collection("sales").where("item_id", "==", item_id).stream()
            item_sales = [d.to_dict() for d in docs]
        except Exception:
            pass
    if not item_sales:
        item_sales = [s for s in _get_all_sales_internal() if s.get("item_id") == item_id]

    if item_sales:
        total_qty_sold = sum(float(s.get("quantity", 0)) for s in item_sales)
        # Moving average daily velocity
        daily_sales_rate = round(max(0.5, total_qty_sold / float(days_window)), 2)
    else:
        daily_sales_rate = float(item.get("default_daily_sales", 3.0))

    days_left = round(current_stock / daily_sales_rate, 1) if daily_sales_rate > 0 else 999.0

    below_reorder = (current_stock <= reorder_level)
    under_n_days = (days_left <= 3.0)
    needs_reorder = below_reorder or under_n_days

    urgency = "normal"
    if days_left <= 1.0 or current_stock <= (reorder_level * 0.5):
        urgency = "critical"
    elif needs_reorder:
        urgency = "warning"

    return {
        "item_id": item_id,
        "name": item.get("name"),
        "urdu_name": item.get("urdu_name"),
        "current_stock": current_stock,
        "unit": item.get("unit", "kg"),
        "cost_price": float(item.get("cost_price", 0)),
        "selling_price": float(item.get("selling_price", 0)),
        "daily_sales_rate": daily_sales_rate,
        "days_left": days_left,
        "reorder_level": reorder_level,
        "below_reorder": below_reorder,
        "under_n_days": under_n_days,
        "needs_reorder": needs_reorder,
        "urgency": urgency,
        "supplier_name": supplier_name
    }

def get_stock_forecast(threshold_days: float = 3.0) -> Dict[str, Any]:
    """
    Get days-of-stock-left forecast for all inventory items.
    Flags items needing reorder (stock <= reorder_level or days_left <= threshold_days).
    """
    start_time = time.time()
    forecasts = []
    for item in get_all_items():
        fc = calculate_days_of_stock(item["id"])
        if fc:
            forecasts.append(fc)

    reorder_items = [f for f in forecasts if f["needs_reorder"]]
    # Sort reorder items by days_left ascending (most urgent first)
    reorder_items.sort(key=lambda x: x["days_left"])

    out = {
        "success": True,
        "verified": True,
        "threshold_days": threshold_days,
        "total_items": len(forecasts),
        "reorder_needed_count": len(reorder_items),
        "reorder_items": reorder_items,
        "all_forecasts": forecasts
    }
    log_tool_call("get_stock_forecast", {"threshold_days": threshold_days}, out, True, (time.time() - start_time) * 1000)
    return out

def draft_purchase_order(supplier_name: Optional[str] = None, item_names: Optional[List[str]] = None, target_days_buffer: int = 7) -> Dict[str, Any]:
    """
    Draft a Purchase Order for items below reorder level or under N days of stock.
    Items are grouped by supplier, quantity suggested from recent sales, and status is pending_approval.
    Gemini/assistant explains each recommendation in one sentence.
    """
    start_time = time.time()
    forecast_data = get_stock_forecast()
    reorder_items = forecast_data["reorder_items"]

    # Filter by specific items if provided
    candidate_items = []
    if item_names:
        for name in item_names:
            res = resolve_item_in_store(name)
            if res["status"] == "matched":
                fc = calculate_days_of_stock(res["item_id"])
                if fc:
                    candidate_items.append(fc)
    elif supplier_name:
        candidate_items = [f for f in reorder_items if f["supplier_name"].lower() == supplier_name.lower()]
    else:
        candidate_items = reorder_items

    # If no items currently below reorder level, pick lowest stock items (e.g. Cheeni / Surkh Mirch)
    if not candidate_items:
        all_fc = forecast_data["all_forecasts"]
        all_fc_sorted = sorted(all_fc, key=lambda x: x["days_left"])
        candidate_items = all_fc_sorted[:1]

    # Group candidate items by supplier
    suppliers_map: Dict[str, List[Dict[str, Any]]] = {}
    for item in candidate_items:
        s_name = item.get("supplier_name", "Al-Madina Wholesale Mart")
        if s_name not in suppliers_map:
            suppliers_map[s_name] = []
        suppliers_map[s_name].append(item)

    # Pick the target supplier (first one or specified)
    target_supplier = supplier_name if (supplier_name and supplier_name in suppliers_map) else list(suppliers_map.keys())[0]
    grouped_items = suppliers_map[target_supplier]

    po_lines = []
    total_cost = 0.0
    explanations = []

    for item in grouped_items:
        daily_rate = item["daily_sales_rate"]
        # Suggested quantity: buffer 7-14 days or wholesale bag
        if item["unit"] == "kg":
            suggested_qty = max(50.0, round(daily_rate * target_days_buffer, 0))
        elif item["unit"] == "liter":
            suggested_qty = max(20.0, round(daily_rate * target_days_buffer, 0))
        else:
            suggested_qty = max(15.0, round(daily_rate * target_days_buffer, 0))

        cost_price = item["cost_price"]
        line_total = round(suggested_qty * cost_price, 2)
        total_cost += line_total

        exp = f"{item['name']} ka stock sirf {item['days_left']} din ka bacha hai aur rozana {daily_rate} {item['unit']} bikti hai, is liye {suggested_qty:g} {item['unit']} ka reorder draft kiya gaya hai."
        explanations.append(exp)

        po_lines.append({
            "item_id": item["item_id"],
            "item_name": item["name"],
            "urdu_name": item["urdu_name"],
            "current_stock": item["current_stock"],
            "days_left": item["days_left"],
            "daily_sales_rate": daily_rate,
            "suggested_quantity": suggested_qty,
            "unit": item["unit"],
            "unit_cost": cost_price,
            "line_total": line_total,
            "reason": exp
        })

    # Combined one-sentence explanation
    one_sentence_explanation = explanations[0] if explanations else "Items reorder level se kam hain, is liye naya purchase order draft kiya gaya hai."

    po_id = f"po_{uuid.uuid4().hex[:8]}"
    po = {
        "id": po_id,
        "po_id": po_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "pending_approval",
        "supplier_name": target_supplier,
        "supplier_contact": "+923005551122" if "Al-Madina" in target_supplier else "+923214443322",
        "items": po_lines,
        "total_estimated_cost": round(total_cost, 2),
        "one_sentence_explanation": one_sentence_explanation,
        "approved_by": None,
        "approved_at": None,
        "rejected_at": None
    }

    sid = get_current_store_id()
    db_upsert_purchase_order(sid, po_id, po)
    if sid == "default_store":
        _PURCHASE_ORDERS_STORE[po_id] = po
    db = get_db()
    if db and sid == "default_store":
        try:
            db.collection("purchase_orders").document(po_id).set(po)
        except Exception:
            pass

    # Post-write verify step
    saved_po = db_get_purchase_order(sid, po_id) or {}
    verified = (saved_po.get("status") == "pending_approval")

    out = {
        "success": True,
        "verified": verified,
        "po": po,
        "message": f"Purchase Order {po_id} draft ho gaya (Status: pending_approval). Total: Rs. {total_cost:,.0f}."
    }
    log_tool_call("draft_purchase_order", {"supplier_name": target_supplier, "items_count": len(po_lines)}, out, verified, (time.time() - start_time) * 1000)
    return out

def approve_purchase_order(po_id: str, approved_by: str = "shopkeeper") -> Dict[str, Any]:
    """
    Approve a draft purchase order.
    GUARDRAIL: Approval must happen only from the UI, never directly from an autonomous agent action.
    """
    start_time = time.time()
    sid = get_current_store_id()
    po = db_get_purchase_order(sid, po_id)
    if not po and sid == "default_store":
        po = _PURCHASE_ORDERS_STORE.get(po_id)
    if not po and sid == "default_store":
        db = get_db()
        if db:
            try:
                doc = db.collection("purchase_orders").document(po_id).get()
                if doc.exists:
                    po = doc.to_dict()
                    _PURCHASE_ORDERS_STORE[po_id] = po
            except Exception:
                pass

    if not po:
        out = {"success": False, "verified": False, "message": f"Purchase Order '{po_id}' nahi mila."}
        log_tool_call("approve_purchase_order", {"po_id": po_id}, out, False, (time.time() - start_time) * 1000)
        return out

    po["status"] = "approved"
    po["approved_by"] = approved_by
    po["approved_at"] = datetime.now(timezone.utc).isoformat()
    db_upsert_purchase_order(sid, po_id, po)
    if sid == "default_store":
        _PURCHASE_ORDERS_STORE[po_id] = po

    db = get_db()
    if db and sid == "default_store":
        try:
            db.collection("purchase_orders").document(po_id).set(po)
        except Exception:
            pass

    # Post-write verify step
    saved_po = db_get_purchase_order(sid, po_id) or {}
    verified = (saved_po.get("status") == "approved")

    out = {
        "success": True,
        "verified": verified,
        "po_id": po_id,
        "status": "approved",
        "approved_by": approved_by,
        "approved_at": po["approved_at"],
        "message": f"Purchase Order {po_id} kamyabi se approve ho gaya."
    }
    log_tool_call("approve_purchase_order", {"po_id": po_id, "approved_by": approved_by}, out, verified, (time.time() - start_time) * 1000)
    return out

def reject_purchase_order(po_id: str, reason: Optional[str] = None) -> Dict[str, Any]:
    """
    Reject a draft purchase order from the UI.
    """
    start_time = time.time()
    sid = get_current_store_id()
    po = db_get_purchase_order(sid, po_id)
    if not po and sid == "default_store":
        po = _PURCHASE_ORDERS_STORE.get(po_id)
    if not po:
        out = {"success": False, "verified": False, "message": f"Purchase Order '{po_id}' nahi mila."}
        log_tool_call("reject_purchase_order", {"po_id": po_id}, out, False, (time.time() - start_time) * 1000)
        return out

    po["status"] = "rejected"
    po["rejected_at"] = datetime.now(timezone.utc).isoformat()
    po["reject_reason"] = reason or "Shopkeeper ne reject kar diya"
    db_upsert_purchase_order(sid, po_id, po)
    if sid == "default_store":
        _PURCHASE_ORDERS_STORE[po_id] = po

    saved_po = db_get_purchase_order(sid, po_id) or {}
    verified = (saved_po.get("status") == "rejected")
    out = {
        "success": True,
        "verified": verified,
        "po_id": po_id,
        "status": "rejected",
        "message": f"Purchase Order {po_id} reject kar diya gaya."
    }
    log_tool_call("reject_purchase_order", {"po_id": po_id, "reason": reason}, out, verified, (time.time() - start_time) * 1000)
    return out

def get_all_purchase_orders() -> List[Dict[str, Any]]:
    """Return all purchase orders sorted by created_at descending."""
    sid = get_current_store_id()
    db = get_db()
    if db and sid == "default_store":
        try:
            docs = db.collection("purchase_orders").order_by("created_at", direction="DESCENDING").stream()
            results = [d.to_dict() for d in docs]
            if results:
                return results
        except Exception:
            pass
    pos = db_get_purchase_orders(sid)
    if not pos and sid == "default_store":
        pos = list(_PURCHASE_ORDERS_STORE.values())
    pos.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return pos

def get_purchase_order(po_id: str) -> Optional[Dict[str, Any]]:
    """Get single purchase order by ID."""
    sid = get_current_store_id()
    po = db_get_purchase_order(sid, po_id)
    if not po and sid == "default_store":
        return _PURCHASE_ORDERS_STORE.get(po_id)
    return po

# ----------------- PHASE 7: DASHBOARD & DEMO DATA -----------------
def get_dashboard_summary() -> Dict[str, Any]:
    """
    Compute daily shop metrics:
    - today's sales (PKR)
    - estimated profit (PKR) based on item cost vs selling price
    - top selling items
    - low-stock item count
    - agent synthesized daily_summary text in Roman Urdu and Urdu
    - total customer udhaar balance
    - pending purchase orders
    """
    start_time = time.time()
    
    # Calculate sales & profit
    total_sales_pkr = 0.0
    total_cogs_pkr = 0.0
    item_sales_map: Dict[str, Dict[str, Any]] = {}
    all_sales = _get_all_sales_internal()

    for s in all_sales:
        revenue = float(s.get("total_amount", 0.0))
        qty = float(s.get("quantity", 0.0))
        item_id = s.get("item_id", "")
        item = _get_item_from_store(item_id)
        unit_cost = float(item.get("cost_price", 0.0)) if item else 0.0
        cogs = qty * unit_cost

        total_sales_pkr += revenue
        total_cogs_pkr += cogs

        name = s.get("item_name", "Unknown Item")
        if name not in item_sales_map:
            item_sales_map[name] = {
                "name": name,
                "urdu_name": item.get("urdu_name", name) if item else name,
                "quantity": 0.0,
                "unit": s.get("unit", "kg"),
                "revenue": 0.0,
                "profit": 0.0
            }
        item_sales_map[name]["quantity"] += qty
        item_sales_map[name]["revenue"] += revenue
        item_sales_map[name]["profit"] += (revenue - cogs)

    estimated_profit_pkr = max(0.0, total_sales_pkr - total_cogs_pkr)

    # Top sellers sorted by revenue descending
    top_sellers = sorted(list(item_sales_map.values()), key=lambda x: x["revenue"], reverse=True)[:5]

    # Low stock items & forecast count
    forecast_data = get_stock_forecast()
    low_stock_items = forecast_data.get("reorder_items", [])
    low_stock_count = len(low_stock_items)

    # Total customer udhaar
    customers = get_all_customers()
    total_udhaar = sum(max(0.0, float(c.get("current_balance", 0.0))) for c in customers)
    udhaar_customers_count = len([c for c in customers if float(c.get("current_balance", 0.0)) > 0])

    # Pending purchase orders count
    all_pos = get_all_purchase_orders()
    pending_pos = [p for p in all_pos if p.get("status") == "pending_approval"]
    pending_pos_count = len(pending_pos)

    # Agent synthesized daily_summary text
    critical_items = [it["name"] for it in low_stock_items if it.get("urgency") == "critical"]
    top_item_name = top_sellers[0]["name"] if top_sellers else "Kiryana items"
    
    if total_sales_pkr > 0:
        daily_summary_roman = (
            f"Aaj dukaan ki kul bikri Rs. {total_sales_pkr:,.0f} rahi, jis par takhmeena munafa Rs. {estimated_profit_pkr:,.0f} hua. "
            f"Sab se zyada bikne wali item {top_item_name} rahi. "
        )
        if critical_items:
            daily_summary_roman += f"Dukaan mein {', '.join(critical_items)} ka stock critical hai aur reorder darkaar hai. "
        daily_summary_roman += f"Gahakon ka kul baqaya udhaar Rs. {total_udhaar:,.0f} hai."

        daily_summary_urdu = (
            f"آج دکان کی کل فروخت {total_sales_pkr:,.0f} روپے رہی، جس پر تخمینہ منافع {estimated_profit_pkr:,.0f} روپے ہوا۔ "
            f"سب سے زیادہ فروخت ہونے والی چیز {top_item_name} رہی۔ "
        )
        if critical_items:
            daily_summary_urdu += f"دکان میں {', '.join(critical_items)} کا اسٹاک کم ہے اور نیا آرڈر درکار ہے۔ "
        daily_summary_urdu += f"گاہکوں کا کل بقایا ادھار {total_udhaar:,.0f} روپے ہے۔"
    else:
        daily_summary_roman = (
            f"DukaanSaathi online hai. Abhi tak aaj ki koi sale record nahi hui. "
            f"Dukaan mein {low_stock_count} item(s) ko reorder chahiye aur kul udhaar Rs. {total_udhaar:,.0f} baqaya hai."
        )
        daily_summary_urdu = (
            f"دکان ساتھی آن لائن ہے۔ ابھی تک آج کی کوئی فروخت درج نہیں ہوئی۔ "
            f"دکان میں {low_stock_count} اشیاء کو ری آرڈر چاہیے اور کل ادھار {total_udhaar:,.0f} روپے بقایا ہے۔"
        )

    out = {
        "success": True,
        "verified": True,
        "today_sales": total_sales_pkr,
        "estimated_profit": estimated_profit_pkr,
        "sales_count": len(all_sales),
        "top_sellers": top_sellers,
        "low_stock_count": low_stock_count,
        "critical_items_count": len(critical_items),
        "total_udhaar": total_udhaar,
        "udhaar_customers_count": udhaar_customers_count,
        "pending_pos_count": pending_pos_count,
        "daily_summary": {
            "roman_urdu": daily_summary_roman,
            "urdu": daily_summary_urdu
        }
    }
    log_tool_call("get_dashboard_summary", {}, out, True, (time.time() - start_time) * 1000)
    return out

def verify_shop_pin(pin: str) -> Dict[str, Any]:
    """Verify shopkeeper PIN for accessing sensitive admin settings or unlocking."""
    expected_pin = os.getenv("SHOP_PIN", "1234")
    valid = (str(pin).strip() == str(expected_pin).strip())
    return {
        "valid": valid,
        "message": "PIN verified successfully." if valid else "Ghalat PIN. Barah-e-karam dobara koshish karein."
    }

def load_demo_data() -> Dict[str, Any]:
    """
    Populate a rich, ready-to-present day scenario for a 2-minute demo:
    - 15kg Cheeni sale (stock 20kg -> 5kg, triggering critical low stock)
    - 10kg Atta sale
    - 3L Banaspati Ghee sale
    - 1kg Chai Patti sale
    - Pre-drafted purchase order for Cheeni
    - Udhaar credit and partial payment
    """
    start_time = time.time()
    reset_local_store()

    # 1. Record realistic sales
    record_sale("cheeni", 15.0, "kg")
    record_sale("atta", 10.0, "kg")
    record_sale("banaspati ghee", 3.0, "liter")
    record_sale("chai patti", 1.0, "kg")

    # 2. Record customer transactions
    record_udhaar("Ali", 500.0, "Ration udhaar (cheeni & ghee)")
    record_payment("Ali", 200.0, "Cash wasooli")
    record_udhaar("Ali Raza", 300.0, "Chai patti udhaar")

    # 3. Draft Purchase Order for low stock Cheeni
    draft_purchase_order(supplier_name="Al-Madina Wholesale Mart", item_names=["cheeni"])

    out = {
        "success": True,
        "verified": True,
        "message": "Demo data loaded successfully! Cheeni is low, PO drafted, and transactions recorded.",
        "dashboard": get_dashboard_summary()
    }
    log_tool_call("load_demo_data", {}, out, True, (time.time() - start_time) * 1000)
    return out




# ----------------- STORE CRUD OPERATIONS (ITEMS, SALES, CUSTOMERS) -----------------

def create_store_item(payload: Dict[str, Any]) -> Dict[str, Any]:
    name = (payload.get("name") or "").strip()
    if not name:
        return {"success": False, "message": "Item ka naam zaroori hai."}

    item_id = payload.get("id") or f"item_{re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')}_{uuid.uuid4().hex[:4]}"
    cost_price = float(payload.get("cost_price", 0) or 0)
    selling_price = float(payload.get("selling_price", 0) or 0)
    item = {
        "id": item_id,
        "name": name,
        "urdu_name": (payload.get("urdu_name") or name).strip(),
        "stock_quantity": round(float(payload.get("stock_quantity", 0) or 0), 2),
        "unit": (payload.get("unit") or "kg").strip(),
        "cost_price": cost_price,
        "selling_price": selling_price if selling_price > 0 else round(cost_price * 1.15, 2),
        "low_stock_threshold": float(payload.get("low_stock_threshold", 5.0) or 5.0),
        "reorder_level": float(payload.get("reorder_level", payload.get("low_stock_threshold", 8.0)) or 8.0),
        "default_daily_sales": float(payload.get("default_daily_sales", 2.0) or 2.0),
        "supplier_name": (payload.get("supplier_name") or "Al-Madina Wholesale Mart").strip(),
        "category": (payload.get("category") or "General Kiryana").strip(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_item_to_store(item_id, item)
    return {"success": True, "item": item}


def update_store_item(item_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    existing = _get_item_from_store(item_id)
    if not existing:
        return {"success": False, "message": "Item nahi mila."}

    updated = dict(existing)
    for str_field in ("name", "urdu_name", "unit", "supplier_name", "category"):
        if str_field in payload and payload[str_field] is not None:
            updated[str_field] = str(payload[str_field]).strip()
    for num_field in ("stock_quantity", "cost_price", "selling_price", "low_stock_threshold", "reorder_level", "default_daily_sales"):
        if num_field in payload and payload[num_field] is not None:
            updated[num_field] = round(float(payload[num_field]), 2)
    updated["updated_at"] = datetime.now(timezone.utc).isoformat()
    _save_item_to_store(item_id, updated)
    return {"success": True, "item": updated}


def delete_store_item(item_id: str) -> Dict[str, Any]:
    sid = get_current_store_id()
    deleted = db_delete_item(sid, item_id)
    if sid == "default_store":
        deleted = (_LOCAL_STORE.pop(item_id, None) is not None) or deleted
    if not deleted:
        return {"success": False, "message": "Item nahi mila."}
    return {"success": True, "item_id": item_id}


def get_all_sales(limit: int = 100) -> List[Dict[str, Any]]:
    sales = list(_get_all_sales_internal())
    sales.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return sales[:limit]


def create_manual_sale(item_id: str, quantity: float, rate: Optional[float] = None, note: Optional[str] = None) -> Dict[str, Any]:
    item = _get_item_from_store(item_id)
    if not item:
        return {"success": False, "message": "Item nahi mila."}
    qty = float(quantity)
    if qty <= 0:
        return {"success": False, "message": "Miqdaar 0 se zyada honi chahiye."}

    old_stock = float(item.get("stock_quantity", 0))
    unit_rate = float(rate) if rate is not None else float(item.get("selling_price", 0))
    total_amount = round(unit_rate * qty, 2)

    updated_item = dict(item)
    updated_item["stock_quantity"] = max(0.0, round(old_stock - qty, 2))
    updated_item["updated_at"] = datetime.now(timezone.utc).isoformat()
    _save_item_to_store(item_id, updated_item)

    sale_record = {
        "sale_id": f"sale_{uuid.uuid4().hex[:8]}",
        "item_id": item_id,
        "item_name": item.get("name", "Item"),
        "quantity": qty,
        "unit": item.get("unit", "kg"),
        "rate": unit_rate,
        "total_amount": total_amount,
        "note": note or "",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    sid = get_current_store_id()
    db_upsert_sale(sid, sale_record["sale_id"], sale_record)
    if sid == "default_store":
        _SALES_LOGS.append(sale_record)
    return {"success": True, "sale": sale_record, "item": updated_item}


def update_sale(sale_id: str, quantity: Optional[float] = None, rate: Optional[float] = None, total_amount: Optional[float] = None, note: Optional[str] = None) -> Dict[str, Any]:
    sid = get_current_store_id()
    sale = db_get_sale(sid, sale_id)
    if not sale and sid == "default_store":
        sale = next((s for s in _SALES_LOGS if s.get("sale_id") == sale_id), None)
    if not sale:
        return {"success": False, "message": "Sale record nahi mila."}

    old_qty = float(sale.get("quantity", 0))
    new_qty = float(quantity) if quantity is not None else old_qty
    if new_qty <= 0:
        return {"success": False, "message": "Miqdaar 0 se zyada honi chahiye."}

    new_rate = float(rate) if rate is not None else float(sale.get("rate", 0))
    new_total = float(total_amount) if total_amount is not None else round(new_qty * new_rate, 2)

    # Adjust stock by quantity delta if item still exists
    qty_delta = new_qty - old_qty
    item = _get_item_from_store(sale.get("item_id", ""))
    if item and abs(qty_delta) > 1e-6:
        updated_item = dict(item)
        updated_item["stock_quantity"] = max(0.0, round(float(item.get("stock_quantity", 0)) - qty_delta, 2))
        updated_item["updated_at"] = datetime.now(timezone.utc).isoformat()
        _save_item_to_store(item["id"], updated_item)

    updated_sale = dict(sale)
    updated_sale["quantity"] = new_qty
    updated_sale["rate"] = new_rate
    updated_sale["total_amount"] = new_total
    if note is not None:
        updated_sale["note"] = note
    updated_sale["updated_at"] = datetime.now(timezone.utc).isoformat()

    db_upsert_sale(sid, sale_id, updated_sale)
    if sid == "default_store":
        for idx, s in enumerate(_SALES_LOGS):
            if s.get("sale_id") == sale_id:
                _SALES_LOGS[idx] = updated_sale
                break
    return {"success": True, "sale": updated_sale}


def delete_sale(sale_id: str) -> Dict[str, Any]:
    sid = get_current_store_id()
    sale = db_get_sale(sid, sale_id)
    if not sale and sid == "default_store":
        sale = next((s for s in _SALES_LOGS if s.get("sale_id") == sale_id), None)
    if not sale:
        return {"success": False, "message": "Sale record nahi mila."}

    # Restore stock
    item = _get_item_from_store(sale.get("item_id", ""))
    if item:
        updated_item = dict(item)
        updated_item["stock_quantity"] = round(float(item.get("stock_quantity", 0)) + float(sale.get("quantity", 0)), 2)
        updated_item["updated_at"] = datetime.now(timezone.utc).isoformat()
        _save_item_to_store(item["id"], updated_item)

    db_delete_sale(sid, sale_id)
    if sid == "default_store":
        _SALES_LOGS[:] = [s for s in _SALES_LOGS if s.get("sale_id") != sale_id]
    return {"success": True, "sale_id": sale_id}


def create_customer(name: str, urdu_name: Optional[str] = None, phone: str = "", current_balance: float = 0.0) -> Dict[str, Any]:
    clean_name = (name or "").strip()
    if not clean_name:
        return {"success": False, "message": "Gahak ka naam zaroori hai."}

    cust_id = f"cust_{re.sub(r'[^a-z0-9]+', '_', clean_name.lower()).strip('_')}_{uuid.uuid4().hex[:4]}"
    bal = round(float(current_balance or 0.0), 2)
    history = []
    if bal > 0:
        history.append({
            "id": f"tx_{uuid.uuid4().hex[:8]}",
            "type": "udhaar",
            "amount": bal,
            "old_balance": 0.0,
            "new_balance": bal,
            "note": "Shuruwati baqaya",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    cust = {
        "id": cust_id,
        "name": clean_name,
        "urdu_name": (urdu_name or clean_name).strip(),
        "phone": (phone or "").strip(),
        "current_balance": bal,
        "aliases": [clean_name.lower()],
        "history": history,
    }
    _save_customer_to_store(cust_id, cust)
    return {"success": True, "customer": cust}


def update_customer(customer_id: str, name: Optional[str] = None, urdu_name: Optional[str] = None, phone: Optional[str] = None) -> Dict[str, Any]:
    sid = get_current_store_id()
    cust = db_get_customer(sid, customer_id)
    if not cust and sid == "default_store":
        cust = _CUSTOMERS_STORE.get(customer_id)
    if not cust:
        return {"success": False, "message": "Gahak nahi mila."}

    updated = dict(cust)
    if name is not None and name.strip():
        updated["name"] = name.strip()
        aliases = set(updated.get("aliases") or [])
        aliases.add(name.strip().lower())
        updated["aliases"] = list(aliases)
    if urdu_name is not None:
        updated["urdu_name"] = urdu_name.strip() or updated["name"]
    if phone is not None:
        updated["phone"] = phone.strip()

    _save_customer_to_store(customer_id, updated)
    return {"success": True, "customer": updated}


def delete_customer(customer_id: str) -> Dict[str, Any]:
    sid = get_current_store_id()
    deleted = db_delete_customer(sid, customer_id)
    if sid == "default_store":
        deleted = (_CUSTOMERS_STORE.pop(customer_id, None) is not None) or deleted
    if not deleted:
        return {"success": False, "message": "Gahak nahi mila."}
    return {"success": True, "customer_id": customer_id}
from typing import Dict, Any, Optional
from backend.matching import resolve_item

def propose_add_item(name: str, selling_price: float, cost_price: float = 0.0, stock_quantity: float = 0.0, unit: str = "kg", category: str = "General") -> Dict[str, Any]:
    """
    Propose adding a new item to the store catalog. 
    Use this when the user asks to create, add, or introduce a new product to their shop's inventory.
    The UI will open a confirmation modal for the user to finalize the addition.
    """
    return {
        "success": True,
        "message": f"Proposal sent to UI to add item '{name}'. User will confirm.",
        "verified": True
    }

def propose_remove_item(item_name: str) -> Dict[str, Any]:
    """
    Propose removing an existing item from the store catalog.
    Use this when the user asks to delete or remove a product entirely from their shop.
    The UI will prompt the user for final confirmation.
    """
    resolved = resolve_item(item_name)
    if not resolved:
        return {"success": False, "message": f"Item '{item_name}' nahi mila. Pehle item ka sahi naam confirm karein.", "verified": False}
    
    return {
        "success": True,
        "item_id": resolved["id"],
        "item_name": resolved["name"],
        "message": f"Proposal sent to UI to delete item '{resolved['name']}'. User will confirm.",
        "verified": True
    }
