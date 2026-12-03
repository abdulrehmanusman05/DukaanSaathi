# 🏪 DukaanSaathi (دکان ساتھی)
### AI-Powered Pakistani Kiryana (Grocery) Shop Operating System

> **DukaanSaathi** is a scrapbook-styled kiryana shop management assistant tailored for Pakistani shopkeepers. It combines multi-user shop accounts, persistent database storage (PostgreSQL / SQLite), voice input (Urdu, Roman Urdu, English), multimodal wholesale bill/parcha scanning, customer udhaar (credit) ledgers, sales velocity stock forecasting, and purchase order drafting.

**Live Production Deployment:** [https://dukaansaathi-six.vercel.app](https://dukaansaathi-six.vercel.app)

---

## ✨ Key Features

- **🔐 Shopkeeper Sign-In & Isolated Stores (`backend/auth.py`)**
  - Create a shop account (**✨ Naya Account**) or sign in with the starter demo shop (`shop@dukaansaathi.pk` / `1234`).
  - PBKDF2-HMAC-SHA256 password hashing and stateless HMAC-SHA256 signed tokens isolate every user's inventory, sales, customers, invoices, and purchase orders by `store_id`.
- **💾 Persistent Storage (`backend/storage.py`)**
  - Uses **PostgreSQL** (`pg8000`) automatically when `DATABASE_URL` or `POSTGRES_URL` is configured (e.g., Neon / Supabase / Prisma Postgres on Vercel).
  - Automatically falls back to local **SQLite** (`dukaansaathi.db`) during local development, with optional Google Cloud Firestore support (`backend/database.py`).
- **📓 Scrapbook Shop UI (`frontend/src/App.jsx`, `frontend/src/index.css`)**
  - Warm craft-paper & ruled-notebook interface with **Roman Urdu**, **اردو (RTL Nastaliq)**, and **English** language switching, plus a counter **PIN Lock** (`🔒 Lock Shop`).
  - **Dashboard & Sales Register**: Today's sales, estimated profit, low-stock count, total udhaar, daily summary, top sellers, and full **Bikriyan Register** (`+ Nayi Bikri`, `Edit`, `Delete` with automatic stock adjustment).
  - **Editable Store Stock Shelf**: View all inventory items and add, edit, or delete products (`Name`, `Urdu Name`, `Stock Qty`, `Unit`, `Cost Price`, `Selling Price`, `Low Alert`, `Supplier`, `Category`).
  - **Voice & Chat Notebook**: Record audio with `MediaRecorder` (`/api/transcribe`) or type in Urdu / Roman Urdu / English (`/chat`) to record sales, adjust stock, or check balances via Gemini function calling.
  - **Bill / Parcha Scanner (`/api/invoices/upload`, `/api/invoices/confirm`)**: Upload wholesale invoice photos; Gemini extracts line items with low-confidence highlighting (`< 0.7`) and never adds stock until the shopkeeper confirms.
  - **Udhaar Khata (`/api/customers`)**: Add/edit customers, record `+ Udhaar` / `Wasooli`, inspect full transaction ledgers, detect ambiguous names (e.g. `Ali` vs `Ali Raza`), and draft Roman Urdu / Urdu WhatsApp reminders.
  - **Maal Mangwayein / Purchase Orders (`/api/stock-forecast`, `/api/purchase-orders`)**: Moving-average days-of-stock forecasting, supplier-grouped PO drafts, and UI-only Approve / Reject workflow.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    subgraph UI ["Frontend (React 18 + Vite — Scrapbook UI)"]
        AuthScreen["🔑 Sign In / Create Account"]
        Dashboard["📊 Dashboard & Sales Register"]
        VoiceChat["💬 Voice & Chat Notebook"]
        InvoiceScanner["🧾 Bill / Parcha Scanner"]
        UdhaarScreen["📒 Udhaar Khata"]
        POScreen["📦 Purchase Orders & Forecast"]
        StockShelf["📦 Editable Store Stock Shelf"]
        PINLock["🔒 Shopkeeper PIN Lock"]
    end

    subgraph Backend ["Backend (FastAPI + Python 3.12 / Vercel Python)"]
        Router["FastAPI REST, Auth Middleware & Chat Engine"]
        Auth["Auth Module\n(PBKDF2 + HMAC-SHA256 Tokens)"]
        Agent["Gemini Agent Loop\n(google-genai: gemini-3.5-flash-lite)"]
        Matching["Fuzzy & Alias Catalog Matcher"]
        Tools["Store CRUD & Kiryana Tools"]
        TranscribeEngine["Audio Transcription\n(Gemini Multimodal Audio)"]
        MultimodalInvoice["Invoice Parser\n(Gemini Structured JSON Schema)"]
    end

    subgraph Storage ["Persistence Layer (Per-Store Isolation)"]
        Postgres["PostgreSQL via pg8000\n(DATABASE_URL / POSTGRES_URL)"]
        SQLite["SQLite Local Fallback\n(dukaansaathi.db)"]
        Firestore["Optional Google Cloud Firestore"]
    end

    AuthScreen -->|"POST /api/auth/login & signup"| Auth
    VoiceChat -->|"multipart/form-data"| TranscribeEngine
    VoiceChat -->|"POST /chat"| Router
    InvoiceScanner -->|"Upload bill image"| MultimodalInvoice
    Dashboard -->|"GET /api/dashboard & CRUD /api/sales"| Router
    StockShelf -->|"CRUD /api/items"| Router
    UdhaarScreen -->|"CRUD /api/customers & transactions"| Router
    POScreen -->|"Draft / Approve / Reject"| Router
    PINLock -->|"POST /api/verify-pin"| Router

    Router --> Agent
    Agent --> Tools
    Tools --> Matching
    Tools --> Postgres
    Tools --> SQLite
    Tools --> Firestore
```

---

## ⚙️ Environment Variables

Create a `.env` file in the project root (see [.env.example](.env.example)):

| Variable | Required | Default | Description |
| :--- | :---: | :---: | :--- |
| `GEMINI_API_KEY` | Recommended | `""` | Google Gemini API key used by [agent.py](backend/agent.py), [invoice.py](backend/invoice.py), and [transcribe.py](backend/transcribe.py) (`gemini-3.5-flash-lite` with `gemini-3.1-flash-lite` fallback; falls back to local deterministic NLU/decoders if absent). |
| `DATABASE_URL` / `POSTGRES_URL` | Recommended for Prod | `""` | PostgreSQL connection URI (Neon / Supabase / Prisma Postgres). When omitted, data persists locally in SQLite (`dukaansaathi.db`). |
| `AUTH_SECRET` | Optional | Derived fallback | Secret key used to sign HMAC-SHA256 user auth tokens. |
| `SHOP_PIN` | Optional | `1234` | 4-digit security PIN for locking/unlocking the shop counter. |
| `PORT` | Optional | `8080` | Backend server port for FastAPI / Uvicorn. |
| `GCP_PROJECT_ID` | Optional | `""` | Google Cloud Project ID if using Firestore. |
| `GOOGLE_APPLICATION_CREDENTIALS` | Optional | `""` | Path to Google Service Account JSON key file for Firestore. |
| `VITE_API_URL` | Optional | `""` | Frontend API base URL (leave empty when using Vite proxy or same-origin Vercel deployment). |

---

## 🚀 Quick Start (Local Development)

### Prerequisites
- Python 3.10+
- Node.js 18+

### 1. Install Backend & Frontend Dependencies
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend
npm install
cd ..
```

### 2. Run Backend & Frontend
```bash
# Terminal 1: Run FastAPI backend (http://127.0.0.1:8080)
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload

# Terminal 2: Run Vite frontend (http://127.0.0.1:3000)
npm --prefix frontend run dev -- --host 127.0.0.1 --port 3000
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000) in your browser and either click **`⚡ Demo Shop Login (shop@dukaansaathi.pk / 1234)`** or create your own shop under **✨ Naya Account**.

---

## ▲ Deployment (Vercel)

This repository includes production Vercel configuration out of the box:
- [vercel.json](vercel.json): Builds `frontend/` to `frontend/dist` and rewrites `/api/*`, `/chat`, and `/health` to the FastAPI serverless entrypoint.
- [api/index.py](api/index.py): Vercel Python ASGI entrypoint exposing `backend.main.app`.
- [requirements.txt](requirements.txt): Root Python dependencies (`fastapi`, `google-genai`, `pg8000`, `pillow`, `python-multipart`, etc.).

### Deploying on Vercel
1. Import `abdulrehmanusman05/DukaanSaathi` in Vercel (branch `master`).
2. Attach a Postgres database (e.g., **Vercel Storage → Neon Postgres**) so `DATABASE_URL` / `POSTGRES_URL` is injected automatically.
3. Add `GEMINI_API_KEY` (and optionally `AUTH_SECRET`, `SHOP_PIN`) in **Project Settings → Environment Variables**.
4. Deploy — both the Vite frontend and FastAPI backend are served from the same domain.

---

## 🧪 Test Suite

DukaanSaathi includes **55 automated unit and integration tests**:

```bash
python3 -m unittest discover tests
```

### Test Files
- `tests/test_agent.py`: Core kiryana tools (`record_sale`, `adjust_stock`, `get_low_stock`, `query_sales`, `get_product`), alias matching, and post-write verification.
- `tests/test_invoice.py`: Multimodal invoice JSON schema, catalog mapping, and `< 0.7` confidence flagging.
- `tests/test_transcribe.py`: Audio chunk validation, `< 1 KB` rejection, format decoding, and Urdu/Roman Urdu phrases.
- `tests/test_udhaar.py`: Customer matching, ambiguity detection (`Ali` vs `Ali Raza`), balance queries, and reminder drafting.
- `tests/test_purchase_orders.py`: Moving-average sales velocity, days-of-stock-left, supplier grouping, and PO approval guardrails.
- `tests/test_dashboard.py`: Daily sales, profit margins, shop PIN verification, and summary generation.
- `tests/test_auth_and_store.py`: User sign-up, login, token verification, per-store data isolation, and item/sales/customer CRUD persistence.

---

## 🔍 Known Limitations

1. **Microphone Permissions (WebRTC)**: Browsers require HTTPS or `localhost`/`127.0.0.1` for `navigator.mediaDevices.getUserMedia`.
2. **iOS Safari MediaRecorder**: Older iOS versions (< iOS 14.3) may not support `audio/webm;codecs=opus`; DukaanSaathi probes `MediaRecorder.isTypeSupported` dynamically (`audio/mp4` fallback).
3. **Stateless Serverless Storage**: Without `DATABASE_URL` / `POSTGRES_URL` (or Firestore credentials) set on Vercel, SQLite writes go to ephemeral `/tmp/dukaansaathi.db` and reset across cold starts.
4. **Handwritten Parcha Confidence**: Low-contrast handwritten bills can produce line confidence scores below `0.7`; these lines are flagged for manual confirmation before updating inventory.
