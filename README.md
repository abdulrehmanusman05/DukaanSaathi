# 🏪 DukaanSaathi (دکان ساتھی)
### AI-Powered Pakistani Kiryana (Grocery) Shop Operating System

> **DukaanSaathi** is an intelligent kiryana shop management assistant tailored for Pakistani shopkeepers. It blends voice input (Urdu, Roman Urdu, English), multimodal wholesale invoice scanning, intelligent customer udhaar (credit) ledgers, sales velocity stock forecasting, and human-in-the-loop purchase order drafting.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    subgraph UI ["Frontend (React 18 + Vite)"]
        Dashboard["📊 Dashboard\n(Sales, Profit, Summary)"]
        VoiceChat["💬 Voice & Chat\n(MediaRecorder, Mic, RTL)"]
        InvoiceScanner["🧾 Invoice Scanner\n(Multimodal Intake, Review)"]
        UdhaarScreen["📒 Udhaar Khata\n(Customer Ledgers, Reminders)"]
        POScreen["📦 Purchase Orders\n(Forecast, Human-in-Loop Approve)"]
        PINLock["🔒 Shopkeeper PIN Lock\n(Counter Protection)"]
    end

    subgraph Backend ["Backend (FastAPI + Python 3.11)"]
        Router["FastAPI REST & Chat Engine"]
        Agent["Gemini Agent Loop\n(System Prompt & Kiryana NLU)"]
        Matching["Fuzzy & Alias Catalog Matcher\n(Cheeni, Atta, Ghee, Daal)"]
        Tools["Kiryana Shop Tools & Verify Steps\n(record_sale, adjust_stock, etc.)"]
        TranscribeEngine["Audio Transcription\n(Gemini 1.5 Flash Audio / WebM)"]
        MultimodalInvoice["Invoice Parser\n(Gemini Multimodal JSON Schema)"]
    end

    subgraph Storage ["Persistence Layer"]
        Firestore["Google Cloud Firestore\n(Production Items, Sales, Udhaar, POs)"]
        LocalStore["In-Memory Resilient Cache\n(Zero-latency local fallback)"]
        AgentAudit["agent_logs Collection\n(Audit trail with verified status)"]
    end

    VoiceChat -->|"multipart/form-data audio"| TranscribeEngine
    VoiceChat -->|"POST /chat"| Router
    InvoiceScanner -->|"Upload parcha image"| MultimodalInvoice
    Dashboard -->|"GET /api/dashboard"| Router
    UdhaarScreen -->|"CRUD transactions"| Router
    POScreen -->|"Approve / Reject"| Router
    PINLock -->|"Verify PIN"| Router

    Router --> Agent
    Agent --> Tools
    Tools --> Matching
    Tools --> Firestore
    Tools --> LocalStore
    Tools --> AgentAudit
```

---

## ⚙️ Environment Variables

Create a `.env` file in the root or `backend/` directory based on `.env.example`:

| Variable | Required | Default | Description |
| :--- | :---: | :---: | :--- |
| `GEMINI_API_KEY` | Recommended | `""` | Google Gemini API Key for multimodal OCR and audio transcription. (If absent, DukaanSaathi automatically falls back to deterministic Kiryana NLU and sample decoders). |
| `GCP_PROJECT_ID` | Optional | `""` | Google Cloud Project ID for Firestore integration. |
| `GOOGLE_APPLICATION_CREDENTIALS` | Optional | `""` | Path to Google Service Account JSON key file. |
| `PORT` | Optional | `8080` | Backend server port for FastAPI / Cloud Run. |
| `SHOP_PIN` | Optional | `1234` | 4-digit security PIN to unlock shop counter. |
| `VITE_API_URL` | Optional | `""` | Frontend base URL for backend API (leave empty when using Vite proxy in local dev). |

---

## 🚀 Quick Start (Local Development)

### 1. Prerequisites
- Python 3.10+
- Node.js 18+

### 2. Backend Setup
```bash
# Clone the repository
git clone https://github.com/your-username/DukaanSaathi.git
cd DukaanSaathi

# Create and activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Run backend server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload
```
Backend health check: [http://127.0.0.1:8080/health](http://127.0.0.1:8080/health)

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 3000
```
Open [http://127.0.0.1:3000](http://127.0.0.1:3000) in your browser.

---

## ☁️ Deployment Steps (Google Cloud Run)

### 1. Deploy Backend to Cloud Run
```bash
# Build and deploy backend container directly with gcloud
gcloud run deploy dukaansaathi-backend \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="SHOP_PIN=1234,PORT=8080"
```

### 2. Deploy Frontend
Build the production bundle:
```bash
cd frontend
npm run build
```
Deploy the resulting `frontend/dist` directory to Firebase Hosting, Cloud Storage, or Vercel:
```bash
# Example Firebase Hosting deploy
firebase deploy --only hosting
```

---

## 🎬 2-Minute Demo Script (Pitch & Evaluation)

### **[0:00 - 0:25] Opening & Dashboard**
1. Open the app at [http://127.0.0.1:3000](http://127.0.0.1:3000).
2. Tap **"🧪 Load Demo Data"** at the top right.
3. Show the **Executive Dashboard**:
   - Point out **Today's Sales** (Rs. 4,550), **Estimated Profit** (Rs. 620), and **Total Udhaar** (Rs. 4,100).
   - Read the AI-synthesized **Daily Summary** in Roman Urdu:
     > *"Aaj dukaan ki kul bikri Rs. 4,550 rahi... Cheeni ka stock critical hai aur reorder darkaar hai."*
   - Toggle language to **"اردو"** to showcase instant RTL Nastaliq localization.

### **[0:25 - 0:50] Voice Input & Agent Verification**
1. Switch to **💬 Voice & Chat** tab.
2. Either tap the **🎙️ Mic** button or click the test audio prompt:
   - *"do kilo cheeni bik gayi"*
3. Notice:
   - Voice audio is captured via `MediaRecorder` in Opus chunks.
   - Transcript lands in the editable box. Tap **Bhejo**.
   - Agent confirms sale: *"Theek hai, 2 kg Cheeni ka sale likh diya. Ab 3.0 kg baqi hai."*
   - Point to the **Live Activity Panel**: inspect `record_sale()` tool execution with **✓ Verified True** badge.

### **[0:50 - 1:15] Smart Stock Forecasting & Purchase Order Guardrail**
1. Switch to **📦 Purchase Orders** tab.
2. Point to the **Stock Forecast Table**:
   - Cheeni is flagged in **🔴 Critical Urgency** (only 1.4 days of stock remaining).
3. Review the drafted Purchase Order:
   - Grouped under wholesale supplier: **Al-Madina Wholesale Mart**.
   - Gemini's one-sentence explanation:
     > *"Cheeni ka stock sirf 1.4 din ka bacha hai... is liye 50 kg ka reorder draft kiya gaya hai."*
4. **Demonstrate Guardrail**:
   - Go back to chat and type: *"PO approve karo"*.
   - Agent refuses: *"PO sirf UI screen se approve ho sakta hai. Purchase Orders tab par jaayein."*
   - Return to the PO tab and click **✅ Approve**. Status updates to **Approved by shopkeeper** with audit log.

### **[1:15 - 1:40] Udhaar Khata & Ambiguity Protection**
1. Switch to **📒 Udhaar Khata** tab.
2. Search for **"Ali"**. Point out fuzzy ambiguity protection:
   - Notice two distinct customers: **Ali** (Rs. 1,100) and **Ali Raza** (Rs. 1,500).
3. Click **💬 Reminder** on Ali's card.
4. Copy the polite reminder message:
   > *"Assalam-o-Alaikum Ali bhai, umeed hai aap khairiyat se honge. Dukaan ka baqaya hisaab Rs. 1,100 hai..."*
5. Click **+ Udhaar** or **Wasooli** to demonstrate real-time ledger entries with verification.

### **[1:40 - 2:00] Multimodal Invoice Scanner & Counter Lock**
1. Switch to **🧾 Invoice Scanner** tab.
2. Click **🧪 Sample 2: Parcha (<0.7 Flag)**.
   - Shows extracted items from handwritten paper.
   - Line items with confidence < 70% are highlighted with a warning badge.
   - Remind judges: *Stock is never added until the shopkeeper explicitly verifies and confirms!*
3. Finish by clicking **🔒 Lock Shop**:
   - The shopkeeper PIN screen appears (protecting the phone on the counter). Enter `1234` to unlock.

---

## 🧪 Test Suite

DukaanSaathi features a comprehensive automated test suite with **54 / 54 passing unit & integration tests**:

```bash
python -m unittest discover tests
```

### Test Coverage Highlights:
- `tests/test_tools.py`: 14 tests verifying 5 core tools (`record_sale`, `adjust_stock`, `get_low_stock`, `query_sales`, `get_product`), alias matching, and post-write verification.
- `tests/test_invoice.py`: 6 tests verifying strict JSON schema, catalog mapping, and < 0.7 confidence flagging.
- `tests/test_transcribe.py`: 7 tests verifying audio chunking, size rejection (< 1 KB), format decoding, and Roman/Urdu phrases.
- `tests/test_udhaar.py`: 11 tests verifying customer matching, ambiguity detection (Ali vs Ali Raza), balance queries, and reminder drafting.
- `tests/test_purchase_orders.py`: 10 tests verifying moving average sales velocity, days-of-stock-left, supplier grouping, and autonomous approval guardrails.
- `tests/test_dashboard.py`: 6 tests verifying today's sales, profit margins, shop PIN verification, and demo data generator.

---

## 🔍 Honest List of Known Issues & Limitations

1. **Microphone Permissions (WebRTC)**:
   - Modern browsers strictly require an HTTPS origin or `localhost`/`127.0.0.1` to access `navigator.mediaDevices.getUserMedia`. Self-signed or plain HTTP remote deployments will block mic access.
2. **iOS Safari MediaRecorder Format**:
   - Safari on iOS does not support `audio/webm;codecs=opus` and requires `audio/mp4`. DukaanSaathi probes `MediaRecorder.isTypeSupported` dynamically; however, on older iOS versions (< iOS 14.3), voice recording may fail unless fallback samples are used.
3. **Multimodal Handwritten Parcha Accuracy**:
   - While printed wholesale invoices achieve near-100% extraction, low-contrast pencil handwriting on carbon paper can occasionally yield confidence scores below 0.7. The UI intentionally flags these lines and requires human verification before stock adjustment.
4. **Autonomous Guardrail Constraint**:
   - By design, the AI assistant will intentionally refuse requests to approve Purchase Orders in chat. This is a deliberate safety invariant to prevent unintended financial commitments.
5. **Moving Average Cold Start**:
   - In a brand new shop with zero sales history, sales velocity falls back to catalog defaults (e.g. 5 kg/day for Cheeni). Moving averages become progressively more accurate after 3–7 days of recorded transactions.
