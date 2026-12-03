"""
DukaanSaathi Persistent Storage Layer.
Supports PostgreSQL (via DATABASE_URL / POSTGRES_URL using pure-Python pg8000)
and automatically falls back to local SQLite when no Postgres URL is configured.
All store data is isolated by store_id using a request-scoped ContextVar.
"""

import os
import ssl
import json
import sqlite3
import logging
from contextvars import ContextVar
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("dukaansaathi.storage")

current_store_id: ContextVar[str] = ContextVar("current_store_id", default="default_store")

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_SQLITE_PATH = os.path.join(_ROOT_DIR, "dukaansaathi.db")
_TMP_SQLITE_PATH = "/tmp/dukaansaathi.db"

_PG_INITIALIZED = False
_SQLITE_INITIALIZED = False


def get_current_store_id() -> str:
    return current_store_id.get()


def get_database_url() -> Optional[str]:
    for key in ("DATABASE_URL", "POSTGRES_URL", "POSTGRES_PRISMA_URL", "NEON_DATABASE_URL"):
        val = os.getenv(key, "").strip()
        if val:
            return val
    return None


def get_storage_backend_name() -> str:
    return "postgres" if get_database_url() else "sqlite"


def _sqlite_path() -> str:
    if os.getenv("VERCEL"):
        return _TMP_SQLITE_PATH
    try:
        # Check writability of repo root
        test_dir = os.path.dirname(_DEFAULT_SQLITE_PATH)
        if os.access(test_dir, os.W_OK):
            return _DEFAULT_SQLITE_PATH
    except Exception:
        pass
    return _TMP_SQLITE_PATH


def _connect_pg():
    import pg8000.dbapi

    db_url = get_database_url()
    parsed = urlparse(db_url)
    qs = parse_qs(parsed.query)
    sslmode = (qs.get("sslmode", ["require"])[0] or "require").lower()

    ssl_ctx = None
    if sslmode != "disable":
        ssl_ctx = ssl.create_default_context()

    conn = pg8000.dbapi.connect(
        user=parsed.username or "postgres",
        password=parsed.password or "",
        host=parsed.hostname or "localhost",
        port=int(parsed.port or 5432),
        database=(parsed.path or "/postgres").lstrip("/") or "postgres",
        ssl_context=ssl_ctx,
        timeout=15,
    )
    conn.autocommit = True
    return conn


def _connect_sqlite():
    conn = sqlite3.connect(_sqlite_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_schema():
    global _PG_INITIALIZED, _SQLITE_INITIALIZED
    backend = get_storage_backend_name()

    if backend == "postgres":
        if _PG_INITIALIZED:
            return
        conn = _connect_pg()
        try:
            cur = conn.cursor()
            stmts = [
                """CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    shop_name TEXT NOT NULL,
                    store_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )""",
                """CREATE TABLE IF NOT EXISTS store_items (
                    store_id TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, item_id)
                )""",
                """CREATE TABLE IF NOT EXISTS store_sales (
                    store_id TEXT NOT NULL,
                    sale_id TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    PRIMARY KEY (store_id, sale_id)
                )""",
                """CREATE TABLE IF NOT EXISTS store_customers (
                    store_id TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, customer_id)
                )""",
                """CREATE TABLE IF NOT EXISTS store_purchase_orders (
                    store_id TEXT NOT NULL,
                    po_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, po_id)
                )""",
                """CREATE TABLE IF NOT EXISTS store_invoices (
                    store_id TEXT NOT NULL,
                    invoice_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, invoice_id)
                )""",
                """CREATE TABLE IF NOT EXISTS store_logs (
                    store_id TEXT NOT NULL,
                    log_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    PRIMARY KEY (store_id, log_id)
                )""",
            ]
            for s in stmts:
                cur.execute(s)
            _PG_INITIALIZED = True
        finally:
            conn.close()
    else:
        if _SQLITE_INITIALIZED:
            return
        conn = _connect_sqlite()
        try:
            cur = conn.cursor()
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    shop_name TEXT NOT NULL,
                    store_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS store_items (
                    store_id TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, item_id)
                );
                CREATE TABLE IF NOT EXISTS store_sales (
                    store_id TEXT NOT NULL,
                    sale_id TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    PRIMARY KEY (store_id, sale_id)
                );
                CREATE TABLE IF NOT EXISTS store_customers (
                    store_id TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, customer_id)
                );
                CREATE TABLE IF NOT EXISTS store_purchase_orders (
                    store_id TEXT NOT NULL,
                    po_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, po_id)
                );
                CREATE TABLE IF NOT EXISTS store_invoices (
                    store_id TEXT NOT NULL,
                    invoice_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (store_id, invoice_id)
                );
                CREATE TABLE IF NOT EXISTS store_logs (
                    store_id TEXT NOT NULL,
                    log_id TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    PRIMARY KEY (store_id, log_id)
                );
                """
            )
            conn.commit()
            _SQLITE_INITIALIZED = True
        finally:
            conn.close()


def _exec_query(sql_pg: str, params: tuple = (), fetch: str = "none"):
    """Execute SQL seamlessly on Postgres (%s) or SQLite (?)."""
    _ensure_schema()
    backend = get_storage_backend_name()
    if backend == "postgres":
        conn = _connect_pg()
        try:
            cur = conn.cursor()
            cur.execute(sql_pg, params)
            if fetch == "one":
                return cur.fetchone()
            if fetch == "all":
                return cur.fetchall()
            return None
        finally:
            conn.close()
    else:
        sql_sqlite = sql_pg.replace("%s", "?")
        conn = _connect_sqlite()
        try:
            cur = conn.cursor()
            cur.execute(sql_sqlite, params)
            if fetch == "one":
                row = cur.fetchone()
                return tuple(row) if row is not None else None
            if fetch == "all":
                rows = cur.fetchall()
                return [tuple(r) for r in rows]
            conn.commit()
            return None
        finally:
            conn.close()


# ---------------- USERS ----------------

def create_user_record(user: Dict[str, Any]) -> None:
    _exec_query(
        """INSERT INTO users (id, email, password_hash, full_name, shop_name, store_id, created_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (
            user["id"],
            user["email"].lower().strip(),
            user["password_hash"],
            user["full_name"],
            user["shop_name"],
            user["store_id"],
            user["created_at"],
        ),
    )


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        """SELECT id, email, password_hash, full_name, shop_name, store_id, created_at
           FROM users WHERE email = %s""",
        (email.lower().strip(),),
        fetch="one",
    )
    if not row:
        return None
    return {
        "id": row[0],
        "email": row[1],
        "password_hash": row[2],
        "full_name": row[3],
        "shop_name": row[4],
        "store_id": row[5],
        "created_at": row[6],
    }


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        """SELECT id, email, password_hash, full_name, shop_name, store_id, created_at
           FROM users WHERE id = %s""",
        (user_id,),
        fetch="one",
    )
    if not row:
        return None
    return {
        "id": row[0],
        "email": row[1],
        "password_hash": row[2],
        "full_name": row[3],
        "shop_name": row[4],
        "store_id": row[5],
        "created_at": row[6],
    }


# ---------------- GENERIC STORE COLLECTIONS ----------------

def db_get_items(store_id: str) -> List[Dict[str, Any]]:
    rows = _exec_query(
        "SELECT data_json FROM store_items WHERE store_id = %s ORDER BY item_id ASC",
        (store_id,),
        fetch="all",
    )
    return [json.loads(r[0]) for r in rows]


def db_get_item(store_id: str, item_id: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        "SELECT data_json FROM store_items WHERE store_id = %s AND item_id = %s",
        (store_id, item_id),
        fetch="one",
    )
    return json.loads(row[0]) if row else None


def db_upsert_item(store_id: str, item_id: str, data: Dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    payload = json.dumps(data, ensure_ascii=False)
    _exec_query(
        """INSERT INTO store_items (store_id, item_id, data_json, updated_at)
           VALUES (%s, %s, %s, %s)
           ON CONFLICT (store_id, item_id) DO UPDATE SET
               data_json = EXCLUDED.data_json,
               updated_at = EXCLUDED.updated_at""",
        (store_id, item_id, payload, now),
    )


def db_delete_item(store_id: str, item_id: str) -> bool:
    existing = db_get_item(store_id, item_id)
    if not existing:
        return False
    _exec_query(
        "DELETE FROM store_items WHERE store_id = %s AND item_id = %s",
        (store_id, item_id),
    )
    return True


def db_get_sales(store_id: str) -> List[Dict[str, Any]]:
    rows = _exec_query(
        "SELECT data_json FROM store_sales WHERE store_id = %s ORDER BY timestamp ASC",
        (store_id,),
        fetch="all",
    )
    return [json.loads(r[0]) for r in rows]


def db_get_sale(store_id: str, sale_id: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        "SELECT data_json FROM store_sales WHERE store_id = %s AND sale_id = %s",
        (store_id, sale_id),
        fetch="one",
    )
    return json.loads(row[0]) if row else None


def db_upsert_sale(store_id: str, sale_id: str, data: Dict[str, Any]) -> None:
    ts = data.get("timestamp") or datetime.now(timezone.utc).isoformat()
    item_id = data.get("item_id", "")
    payload = json.dumps(data, ensure_ascii=False)
    _exec_query(
        """INSERT INTO store_sales (store_id, sale_id, item_id, data_json, timestamp)
           VALUES (%s, %s, %s, %s, %s)
           ON CONFLICT (store_id, sale_id) DO UPDATE SET
               item_id = EXCLUDED.item_id,
               data_json = EXCLUDED.data_json,
               timestamp = EXCLUDED.timestamp""",
        (store_id, sale_id, item_id, payload, ts),
    )


def db_delete_sale(store_id: str, sale_id: str) -> bool:
    existing = db_get_sale(store_id, sale_id)
    if not existing:
        return False
    _exec_query(
        "DELETE FROM store_sales WHERE store_id = %s AND sale_id = %s",
        (store_id, sale_id),
    )
    return True


def db_get_customers(store_id: str) -> List[Dict[str, Any]]:
    rows = _exec_query(
        "SELECT data_json FROM store_customers WHERE store_id = %s ORDER BY customer_id ASC",
        (store_id,),
        fetch="all",
    )
    return [json.loads(r[0]) for r in rows]


def db_get_customer(store_id: str, customer_id: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        "SELECT data_json FROM store_customers WHERE store_id = %s AND customer_id = %s",
        (store_id, customer_id),
        fetch="one",
    )
    return json.loads(row[0]) if row else None


def db_upsert_customer(store_id: str, customer_id: str, data: Dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    payload = json.dumps(data, ensure_ascii=False)
    _exec_query(
        """INSERT INTO store_customers (store_id, customer_id, data_json, updated_at)
           VALUES (%s, %s, %s, %s)
           ON CONFLICT (store_id, customer_id) DO UPDATE SET
               data_json = EXCLUDED.data_json,
               updated_at = EXCLUDED.updated_at""",
        (store_id, customer_id, payload, now),
    )


def db_delete_customer(store_id: str, customer_id: str) -> bool:
    existing = db_get_customer(store_id, customer_id)
    if not existing:
        return False
    _exec_query(
        "DELETE FROM store_customers WHERE store_id = %s AND customer_id = %s",
        (store_id, customer_id),
    )
    return True


def db_get_purchase_orders(store_id: str) -> List[Dict[str, Any]]:
    rows = _exec_query(
        "SELECT data_json FROM store_purchase_orders WHERE store_id = %s ORDER BY created_at DESC",
        (store_id,),
        fetch="all",
    )
    return [json.loads(r[0]) for r in rows]


def db_get_purchase_order(store_id: str, po_id: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        "SELECT data_json FROM store_purchase_orders WHERE store_id = %s AND po_id = %s",
        (store_id, po_id),
        fetch="one",
    )
    return json.loads(row[0]) if row else None


def db_upsert_purchase_order(store_id: str, po_id: str, data: Dict[str, Any]) -> None:
    created = data.get("created_at") or datetime.now(timezone.utc).isoformat()
    payload = json.dumps(data, ensure_ascii=False)
    _exec_query(
        """INSERT INTO store_purchase_orders (store_id, po_id, data_json, created_at)
           VALUES (%s, %s, %s, %s)
           ON CONFLICT (store_id, po_id) DO UPDATE SET
               data_json = EXCLUDED.data_json,
               created_at = EXCLUDED.created_at""",
        (store_id, po_id, payload, created),
    )


def db_get_invoice(store_id: str, invoice_id: str) -> Optional[Dict[str, Any]]:
    row = _exec_query(
        "SELECT data_json FROM store_invoices WHERE store_id = %s AND invoice_id = %s",
        (store_id, invoice_id),
        fetch="one",
    )
    return json.loads(row[0]) if row else None


def db_upsert_invoice(store_id: str, invoice_id: str, data: Dict[str, Any]) -> None:
    created = data.get("created_at") or datetime.now(timezone.utc).isoformat()
    payload = json.dumps(data, ensure_ascii=False)
    _exec_query(
        """INSERT INTO store_invoices (store_id, invoice_id, data_json, created_at)
           VALUES (%s, %s, %s, %s)
           ON CONFLICT (store_id, invoice_id) DO UPDATE SET
               data_json = EXCLUDED.data_json,
               created_at = EXCLUDED.created_at""",
        (store_id, invoice_id, payload, created),
    )


def db_insert_log(store_id: str, log_entry: Dict[str, Any]) -> None:
    payload = json.dumps(log_entry, ensure_ascii=False)
    _exec_query(
        """INSERT INTO store_logs (store_id, log_id, data_json, timestamp)
           VALUES (%s, %s, %s, %s)
           ON CONFLICT (store_id, log_id) DO NOTHING""",
        (store_id, log_entry["log_id"], payload, log_entry["timestamp"]),
    )


def db_get_logs(store_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    rows = _exec_query(
        "SELECT data_json FROM store_logs WHERE store_id = %s ORDER BY timestamp DESC LIMIT %s",
        (store_id, limit),
        fetch="all",
    )
    return [json.loads(r[0]) for r in rows]


def db_clear_store(store_id: str) -> None:
    for tbl in (
        "store_items",
        "store_sales",
        "store_customers",
        "store_purchase_orders",
        "store_invoices",
        "store_logs",
    ):
        _exec_query(f"DELETE FROM {tbl} WHERE store_id = %s", (store_id,))
