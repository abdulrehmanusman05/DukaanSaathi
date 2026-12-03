"""
DukaanSaathi Authentication Helpers.
Stateless HMAC-SHA256 signed tokens and PBKDF2 password hashing using Python stdlib.
Works seamlessly across serverless cold starts without external session stores.
"""

import os
import json
import hmac
import time
import uuid
import base64
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from backend.storage import create_user_record, get_user_by_email, get_user_by_id


def _get_auth_secret() -> bytes:
    secret = (
        os.getenv("AUTH_SECRET")
        or os.getenv("JWT_SECRET")
        or os.getenv("GEMINI_API_KEY")
        or "dukaansaathi-local-dev-secret-change-in-prod"
    )
    return hashlib.sha256(secret.encode("utf-8")).digest()


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 150000)
    return f"{salt.hex()}:{dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, dk_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 150000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_access_token(user: Dict[str, Any], ttl_seconds: int = 60 * 60 * 24 * 30) -> str:
    payload = {
        "uid": user["id"],
        "email": user["email"],
        "store_id": user["store_id"],
        "shop_name": user["shop_name"],
        "full_name": user["full_name"],
        "exp": int(time.time()) + ttl_seconds,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii").rstrip("=")
    sig = hmac.new(_get_auth_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{payload_b64}.{sig_b64}"


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        parts = token.strip().split(".")
        if len(parts) != 2:
            return None
        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(_get_auth_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(sig_b64, expected_b64):
            return None
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def public_user(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "shop_name": user["shop_name"],
        "store_id": user["store_id"],
        "created_at": user.get("created_at"),
    }


def register_user(email: str, password: str, full_name: str, shop_name: str) -> Dict[str, Any]:
    clean_email = (email or "").strip().lower()
    if not clean_email or "@" not in clean_email:
        return {"success": False, "message": "Durust email address darj karein."}
    if not password or len(password) < 4:
        return {"success": False, "message": "Password kam az kam 4 characters ka hona chahiye."}
    if not (shop_name or "").strip():
        return {"success": False, "message": "Apni dukaan ka naam darj karein."}

    existing = get_user_by_email(clean_email)
    if existing:
        return {"success": False, "message": "Is email par account pehle se maujood hai. Sign In karein."}

    user = {
        "id": f"usr_{uuid.uuid4().hex[:10]}",
        "email": clean_email,
        "password_hash": hash_password(password),
        "full_name": (full_name or "").strip() or clean_email.split("@")[0],
        "shop_name": shop_name.strip(),
        "store_id": f"store_{uuid.uuid4().hex[:10]}",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    create_user_record(user)
    token = create_access_token(user)
    return {
        "success": True,
        "token": token,
        "user": public_user(user),
    }


def login_user(email: str, password: str) -> Dict[str, Any]:
    clean_email = (email or "").strip().lower()
    if clean_email == "shop@dukaansaathi.pk" and not get_user_by_email(clean_email):
        res = register_user(clean_email, "1234", "Shopkeeper", "Al-Madina Kiryana Store")
        if res.get("success"):
            from backend.tools import seed_store_data
            seed_store_data(res["user"]["store_id"])
    user = get_user_by_email(clean_email)
    if not user or not verify_password(password or "", user["password_hash"]):
        return {"success": False, "message": "Email ya password ghalat hai. Naya account banane ke liye 'Naya Account' tab chunein."}
    token = create_access_token(user)
    return {
        "success": True,
        "token": token,
        "user": public_user(user),
    }


def get_user_from_token(token: str) -> Optional[Dict[str, Any]]:
    payload = verify_access_token(token)
    if not payload:
        return None
    user = get_user_by_id(payload["uid"])
    if user:
        return public_user(user)
    # Fallback to verified token claims if user row lookup isn't present yet
    return {
        "id": payload["uid"],
        "email": payload["email"],
        "full_name": payload.get("full_name", ""),
        "shop_name": payload.get("shop_name", "Dukaan"),
        "store_id": payload["store_id"],
    }
