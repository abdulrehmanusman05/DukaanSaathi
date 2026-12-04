import os
import uuid
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database import get_db
from backend.storage import current_store_id, get_storage_backend_name
from backend.auth import register_user, login_user, get_user_from_token
from backend.agent import dukaan_agent
from backend.tools import (
from backend.demo_data import generate_full_demo_data
    get_agent_logs,
    reset_local_store,
    seed_store_data,
    get_all_items,
    create_store_item,
    update_store_item,
    delete_store_item,
    get_all_sales,
    create_manual_sale,
    update_sale,
    delete_sale,
    get_all_customers,
    create_customer,
    update_customer,
    delete_customer,
    record_udhaar,
    record_payment,
    draft_reminder,
    resolve_customer,
    get_stock_forecast,
    draft_purchase_order,
    approve_purchase_order,
    reject_purchase_order,
    get_all_purchase_orders,
    get_purchase_order,
    get_dashboard_summary,
    load_demo_data,
    verify_shop_pin
)
from backend.invoice import (
    process_and_store_invoice,
    confirm_invoice_and_add_stock,
    get_invoice,
    UPLOADS_DIR
)
from backend.transcribe import transcribe_audio_gemini, SAMPLES_AUDIO_DIR
from fastapi.responses import FileResponse, JSONResponse
from fastapi import UploadFile, File, Form

app = FastAPI(
    title="DukaanSaathi API",
    description="Backend API for DukaanSaathi - Pakistani Kiryana Shop Management Assistant",
    version="1.0.0"
)

# Enable CORS for frontend Vite development & production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def store_context_middleware(request: Request, call_next):
    auth_header = request.headers.get("authorization") or ""
    store_id = "default_store"
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        user = get_user_from_token(token)
        if user and user.get("store_id"):
            store_id = user["store_id"]
    ctx_token = current_store_id.set(store_id)
    try:
        return await call_next(request)
    finally:
        current_store_id.reset(ctx_token)


class SignupRequest(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = ""
    shop_name: str


class LoginRequest(BaseModel):
    email: str
    password: str


@app.post("/api/auth/signup")
def auth_signup(payload: SignupRequest):
    res = register_user(payload.email, payload.password, payload.full_name or "", payload.shop_name)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    seed_store_data(res["user"]["store_id"])
    return res


@app.post("/api/auth/login")
def auth_login(payload: LoginRequest):
    res = login_user(payload.email, payload.password)
    if not res.get("success"):
        raise HTTPException(status_code=401, detail=res.get("message"))
    return res


@app.get("/api/auth/me")
def auth_me(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in required")
    token = authorization.split(" ", 1)[1].strip()
    user = get_user_from_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return {"user": user}

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    activities: List[Dict[str, Any]]
    session_id: str

class ConfirmInvoiceRequest(BaseModel):
    invoice_id: str
    confirmed_lines: List[Dict[str, Any]]

@app.post("/api/invoices/upload")
async def upload_invoice(file: UploadFile = File(...)):
    """
    Multimodal Invoice Upload Endpoint.
    Extracts invoice lines using strict JSON schema, maps items via alias table,
    flags confidence < 0.7, and stores parsed invoice as pending_confirmation.
    """
    image_bytes = await file.read()
    mime_type = file.content_type or "image/png"
    result = process_and_store_invoice(image_bytes, file.filename or "invoice.png", mime_type)
    return result

@app.post("/api/invoices/confirm")
def confirm_invoice(payload: ConfirmInvoiceRequest):
    """
    User Confirms/Edits Invoice Lines.
    Only upon explicit user confirmation is stock added to inventory with post-write verification.
    """
    res = confirm_invoice_and_add_stock(payload.invoice_id, payload.confirmed_lines)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

@app.get("/api/invoices/{invoice_id}")
def get_invoice_details(invoice_id: str):
    inv = get_invoice(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return inv

@app.get("/api/invoices/image/{filename}")
def get_invoice_image(filename: str):
    filepath = os.path.join(UPLOADS_DIR, filename)
    if not os.path.exists(filepath):
        # Check samples directory if not in uploads
        sample_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", filename)
        if os.path.exists(sample_path):
            return FileResponse(sample_path)
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(filepath)

@app.post("/api/invoices/test-sample")
def test_sample_invoice(sample_name: str = "invoice_wholesale_mart.png"):
    """Quick helper for UI testing to parse a sample invoice from /samples."""
    sample_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", sample_name)
    if not os.path.exists(sample_path):
        raise HTTPException(status_code=404, detail=f"Sample '{sample_name}' not found")
    with open(sample_path, "rb") as f:
        data = f.read()
    return process_and_store_invoice(data, sample_name, "image/png")

@app.post("/api/transcribe")
async def transcribe_endpoint(file: UploadFile = File(...)):
    """
    Multimodal Audio Transcription Endpoint.
    Transcribes audio in Urdu, Roman Urdu, or English using Gemini audio input.
    Rejects files under 1 KB with {"error": "empty_audio"}.
    """
    audio_bytes = await file.read()
    content_type = file.content_type or "audio/webm"
    result = transcribe_audio_gemini(audio_bytes, content_type)
    if "error" in result and not result.get("success", False):
        return JSONResponse(status_code=400, content=result)
    return result

@app.post("/api/transcribe/sample")
def transcribe_sample_endpoint(sample_name: str = "cheeni_sale.wav"):
    """Quick helper for testing transcription on pre-generated sample audio."""
    sample_path = os.path.join(SAMPLES_AUDIO_DIR, sample_name)
    if not os.path.exists(sample_path):
        raise HTTPException(status_code=404, detail=f"Audio sample '{sample_name}' not found")
    with open(sample_path, "rb") as f:
        data = f.read()
    return transcribe_audio_gemini(data, "audio/wav")

@app.get("/")
def root():
    return {
        "service": "DukaanSaathi Backend",
        "description": "Assistant that manages a Pakistani kiryana shop",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    """Health check endpoint required by Cloud Run / monitoring."""
    db = get_db()
    firestore_status = "connected" if db is not None else "pending_credentials"
    return {
        "status": "OK",
        "firestore": firestore_status,
        "storage": get_storage_backend_name(),
    }

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest):
    """
    DukaanSaathi Chat Endpoint.
    Executes the Gemini Kiryana Shop assistant agent loop and returns response with live tool activities.
    """
    if not payload.message or not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    session_id = payload.session_id or f"session_{uuid.uuid4().hex[:8]}"
    res = dukaan_agent.run(payload.message)

    return {
        "reply": res["reply"],
        "activities": res["activities"],
        "session_id": session_id
    }

@app.get("/api/logs")
def list_logs(limit: int = 20):
    """Retrieve recent agent tool execution logs from agent_logs."""
    logs = get_agent_logs(limit=limit)
    return {"logs": logs}

@app.post("/api/reset")
def reset_store():
    """Reset store data (useful for test isolation)."""
    reset_local_store()
    return {"status": "reset_successful"}

class StoreItemRequest(BaseModel):
    name: str
    urdu_name: Optional[str] = None
    stock_quantity: float = 0.0
    unit: str = "kg"
    cost_price: float = 0.0
    selling_price: float = 0.0
    low_stock_threshold: float = 5.0
    supplier_name: Optional[str] = "Al-Madina Wholesale Mart"
    category: Optional[str] = "General Kiryana"


class StoreItemUpdateRequest(BaseModel):
    name: Optional[str] = None
    urdu_name: Optional[str] = None
    stock_quantity: Optional[float] = None
    unit: Optional[str] = None
    cost_price: Optional[float] = None
    selling_price: Optional[float] = None
    low_stock_threshold: Optional[float] = None
    supplier_name: Optional[str] = None
    category: Optional[str] = None


class ManualSaleRequest(BaseModel):
    item_id: str
    quantity: float
    rate: Optional[float] = None
    note: Optional[str] = None


class SaleUpdateRequest(BaseModel):
    quantity: Optional[float] = None
    rate: Optional[float] = None
    total_amount: Optional[float] = None
    note: Optional[str] = None


class CreateCustomerRequest(BaseModel):
    name: str
    urdu_name: Optional[str] = None
    phone: Optional[str] = ""
    current_balance: float = 0.0


class UpdateCustomerRequest(BaseModel):
    name: Optional[str] = None
    urdu_name: Optional[str] = None
    phone: Optional[str] = None


@app.get("/api/items")
def list_items():
    """List inventory items for the current store."""
    return {"items": get_all_items()}


@app.post("/api/items")
def create_item_endpoint(payload: StoreItemRequest):
    res = create_store_item(payload.model_dump())
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res


@app.put("/api/items/{item_id}")
def update_item_endpoint(item_id: str, payload: StoreItemUpdateRequest):
    res = update_store_item(item_id, payload.model_dump(exclude_unset=True))
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("message"))
    return res


@app.delete("/api/items/{item_id}")
def delete_item_endpoint(item_id: str):
    res = delete_store_item(item_id)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("message"))
    return res


@app.get("/api/sales")
def list_sales_endpoint(limit: int = 100):
    return {"sales": get_all_sales(limit=limit)}


@app.post("/api/sales")
def create_sale_endpoint(payload: ManualSaleRequest):
    res = create_manual_sale(payload.item_id, payload.quantity, payload.rate, payload.note)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res


@app.put("/api/sales/{sale_id}")
def update_sale_endpoint(sale_id: str, payload: SaleUpdateRequest):
    res = update_sale(sale_id, payload.quantity, payload.rate, payload.total_amount, payload.note)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res


@app.delete("/api/sales/{sale_id}")
def delete_sale_endpoint(sale_id: str):
    res = delete_sale(sale_id)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("message"))
    return res

class CustomerTransactionRequest(BaseModel):
    amount: float
    note: Optional[str] = None

class CustomerReminderRequest(BaseModel):
    language: Optional[str] = "roman_urdu"

class DraftPORequest(BaseModel):
    supplier_name: Optional[str] = None
    item_names: Optional[List[str]] = None

class RejectPORequest(BaseModel):
    reason: Optional[str] = None

class PinVerifyRequest(BaseModel):
    pin: str

@app.get("/api/customers")
def list_customers():
    """List all customers with udhaar balance and transaction history."""
    customers = get_all_customers()
    return {"customers": customers}


@app.post("/api/customers")
def create_customer_endpoint(payload: CreateCustomerRequest):
    res = create_customer(payload.name, payload.urdu_name, payload.phone or "", payload.current_balance)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res


@app.put("/api/customers/{customer_id}")
def update_customer_endpoint(customer_id: str, payload: UpdateCustomerRequest):
    res = update_customer(customer_id, payload.name, payload.urdu_name, payload.phone)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("message"))
    return res


@app.delete("/api/customers/{customer_id}")
def delete_customer_endpoint(customer_id: str):
    res = delete_customer(customer_id)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("message"))
    return res

@app.get("/api/customers/{customer_id}")
def get_customer_details(customer_id: str):
    """Get single customer record with balance and full transaction history."""
    customers = get_all_customers()
    for c in customers:
        if c.get("id") == customer_id or c.get("name", "").lower() == customer_id.lower():
            return c
    raise HTTPException(status_code=404, detail="Customer not found")

@app.post("/api/customers/{customer_id}/udhaar")
def add_customer_udhaar(customer_id: str, payload: CustomerTransactionRequest):
    """Record udhaar (credit) directly for a customer with post-write verification."""
    customers = get_all_customers()
    target_name = customer_id
    for c in customers:
        if c.get("id") == customer_id:
            target_name = c["name"]
            break

    res = record_udhaar(target_name, payload.amount, payload.note)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

@app.post("/api/customers/{customer_id}/payment")
def record_customer_payment(customer_id: str, payload: CustomerTransactionRequest):
    """Record payment / wasooli directly from a customer with post-write verification."""
    customers = get_all_customers()
    target_name = customer_id
    for c in customers:
        if c.get("id") == customer_id:
            target_name = c["name"]
            break

    res = record_payment(target_name, payload.amount, payload.note)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

@app.post("/api/customers/{customer_id}/reminder")
def get_customer_reminder(customer_id: str, payload: CustomerReminderRequest):
    """Generate a polite reminder draft for a customer (Roman Urdu or Urdu script)."""
    customers = get_all_customers()
    target_name = customer_id
    for c in customers:
        if c.get("id") == customer_id:
            target_name = c["name"]
            break

    res = draft_reminder(target_name, payload.language or "roman_urdu")
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

# =================== PHASE 6: Purchase Orders & Stock Forecast ===================

@app.get("/api/stock-forecast")
def stock_forecast_endpoint():
    """Get days-of-stock-left forecast for all inventory items."""
    return get_stock_forecast()

@app.get("/api/purchase-orders")
def list_purchase_orders():
    """List all purchase orders."""
    pos = get_all_purchase_orders()
    return {"purchase_orders": pos}

@app.get("/api/purchase-orders/{po_id}")
def get_purchase_order_endpoint(po_id: str):
    """Get single purchase order by ID."""
    po = get_purchase_order(po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase Order not found")
    return po

@app.post("/api/purchase-orders/draft")
def draft_po_endpoint(payload: DraftPORequest = DraftPORequest()):
    """Draft a new purchase order (status: pending_approval)."""
    res = draft_purchase_order(
        supplier_name=payload.supplier_name,
        item_names=payload.item_names
    )
    return res

@app.post("/api/purchase-orders/{po_id}/approve")
def approve_po_endpoint(po_id: str):
    """Approve a purchase order (UI-only action — agent must NEVER call this)."""
    res = approve_purchase_order(po_id, approved_by="shopkeeper")
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

@app.post("/api/purchase-orders/{po_id}/reject")
def reject_po_endpoint(po_id: str, payload: RejectPORequest = RejectPORequest()):
    """Reject a purchase order."""
    res = reject_purchase_order(po_id, reason=payload.reason)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res

# =================== PHASE 7: Dashboard, Demo Data & Shop PIN ===================

@app.get("/api/dashboard")
def dashboard_endpoint():
    """Retrieve today's sales, estimated profit, top sellers, low stock count & daily summary."""
    return get_dashboard_summary()

@app.post("/api/demo/load")
def load_demo_endpoint():
    """Reset store and load a rich day scenario for 2-minute demo presentations."""
    return load_demo_data()

@app.post("/api/verify-pin")
def verify_pin_endpoint(payload: PinVerifyRequest):
    """Verify shopkeeper PIN for security lock or sensitive operations."""
    return verify_shop_pin(payload.pin)


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=True)


@app.post("/api/seed-demo")
def seed_demo_api(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = authorization.split("Bearer ")[1]
    user = get_user_from_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    store_id = user["store_id"]
    from backend.storage import current_store_id
    current_store_id.set(store_id)
    
    generate_full_demo_data(store_id)
    
    return {"success": True, "message": "Demo data generated successfully."}
