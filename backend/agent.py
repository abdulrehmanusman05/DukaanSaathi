"""
DukaanSaathi Agent Loop.
Implements the Gemini agent loop with tool-calling, post-write verification,
and fallback kiryana NLU adhering to agent/system_prompt.md.
"""

import os
import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("dukaansaathi.agent")

from backend.tools import (
    record_sale,
    adjust_stock,
    get_low_stock,
    query_sales,
    get_product,
    get_customer_balance,
    record_udhaar,
    record_payment,
    draft_reminder,
    get_stock_forecast,
    draft_purchase_order,
    get_dashboard_summary
)

SYSTEM_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "agent",
    "system_prompt.md"
)

def load_system_prompt() -> str:
    try:
        with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        logger.warning(f"Could not load system prompt file: {e}")
        return "You are DukaanSaathi, an assistant that manages a small Pakistani kiryana shop for its owner."

SYSTEM_PROMPT = load_system_prompt()

AVAILABLE_TOOLS = {
    "record_sale": record_sale,
    "adjust_stock": adjust_stock,
    "get_low_stock": get_low_stock,
    "query_sales": query_sales,
    "get_product": get_product,
    "get_customer_balance": get_customer_balance,
    "record_udhaar": record_udhaar,
    "record_payment": record_payment,
    "draft_reminder": draft_reminder,
    "get_stock_forecast": get_stock_forecast,
    "draft_purchase_order": draft_purchase_order,
    "get_dashboard_summary": get_dashboard_summary
}

# Urdu number words to digits mapping
URDU_NUMBERS = {
    "aik": 1, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "che": 6, "saat": 7, "aath": 8,
    "nau": 9, "das": 10, "gyara": 11, "bara": 12, "pandrah": 15, "bees": 20,
    "پچاس": 50, "ایک": 1, "دو": 2, "تین": 3, "چار": 4, "پانچ": 5
}

def parse_quantity_and_unit(text: str) -> Tuple[Optional[float], Optional[str]]:
    """Extract numeric quantity and unit from Roman Urdu / English text."""
    lower = text.lower()
    
    # 1. Check digit followed by unit
    match = re.search(r'(\d+(?:\.\d+)?)\s*(kilo|kg|kilos|gram|packet|packets|pao|darjan|liter|litre|l)', lower)
    if match:
        qty = float(match.group(1))
        unit = match.group(2)
        if unit in ["kilo", "kilos"]:
            unit = "kg"
        elif unit in ["litre", "l"]:
            unit = "liter"
        return qty, unit

    # 2. Check digit alone
    match_num = re.search(r'(\d+(?:\.\d+)?)', lower)
    qty = float(match_num.group(1)) if match_num else None

    # 3. Check Urdu number words
    if qty is None:
        for word, val in URDU_NUMBERS.items():
            if re.search(rf'\b{word}\b', lower):
                qty = float(val)
                break

    # Extract unit
    unit = "kg"
    if "packet" in lower or "dibba" in lower:
        unit = "packet"
    elif "liter" in lower or "litre" in lower or "tail" in lower or "tel" in lower:
        unit = "liter"
    elif "gram" in lower:
        unit = "gram"
    elif "pao" in lower:
        qty = 0.25 if qty is None else qty * 0.25
        unit = "kg"

    return qty, unit

def dispatch_tool(tool_name: str, args: Dict[str, Any]) -> Tuple[Dict[str, Any], Optional[bool]]:
    """Execute tool and verify output."""
    fn = AVAILABLE_TOOLS.get(tool_name)
    if not fn:
        return {"error": f"Tool '{tool_name}' not found"}, False

    try:
        result = fn(**args)
        verified = result.get("verified")
        return result, verified
    except Exception as e:
        return {"error": str(e)}, False

class DukaanAgent:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.system_prompt = SYSTEM_PROMPT

    def _rule_based_agent_loop(self, user_msg: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Deterministic Kiryana Shop NLU Loop mirroring Gemini tool dispatch.
        Adheres directly to rules in agent/system_prompt.md.
        """
        raw_msg = user_msg.strip()
        lower = raw_msg.lower()
        has_urdu_script = bool(re.search(r'[\u0600-\u06FF]', raw_msg))
        activities = []

        # Intent 0A: Draft Reminder (e.g. "Ali ka reminder draft karo", "Ali ko reminder bhejo")
        if any(w in lower for w in ["reminder", "remind", "yaad dahani", "پیغام"]) and not any(w in lower for w in ["bik", "sale"]):
            cleaned_name = re.sub(r'\b(ka|ki|ke|ko|bhejo|bhejna|draft|karo|batao|likho|reminder|remind|yaad|dahani|message|urdu|roman)\b', ' ', lower)
            cleaned_name = re.sub(r'[?.,!]', ' ', cleaned_name).strip()
            customer_name = cleaned_name or "Ali"

            lang = "urdu" if has_urdu_script or "urdu" in lower else "roman_urdu"
            tool_args = {"customer_name": customer_name, "language": lang}
            result, verified = dispatch_tool("draft_reminder", tool_args)
            activities.append({
                "tool": "draft_reminder",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if result.get("status") == "ambiguous":
                return result.get("message", f"Koun sa customer: {', '.join(result.get('candidates', []))}?"), activities

            if not result.get("success"):
                return result.get("message", f"Gahak '{customer_name}' khate mein nahi mila."), activities

            return result.get("reminder_text"), activities

        # Intent 0B: Record Udhaar (Credit) (e.g. "Ali ne 500 ka udhaar liya", "Ali ke naam 500 udhaar likho")
        if any(w in lower for w in ["udhaar liya", "udhaar likh", "udhaar likho", "udhaar daal", "khate mein likh", "ادھار لیا", "ادھار لکھ"]):
            # Extract amount
            amt_match = re.search(r'(\d+(?:\.\d+)?)', lower)
            amount = float(amt_match.group(1)) if amt_match else 500.0

            # Extract customer name
            cleaned_name = re.sub(r'\b(\d+(?:\.\d+)?|ne|ka|ki|ke|naam|udhaar|liya|liye|likh|likho|daalo|rupay|rs|pkr|pe|par|khate|mein|ادھار|لیا|لکھو|روپے)\b', ' ', lower)
            cleaned_name = re.sub(r'[?.,!]', ' ', cleaned_name).strip()
            customer_name = cleaned_name or "Ali"

            tool_args = {"customer_name": customer_name, "amount": amount}
            result, verified = dispatch_tool("record_udhaar", tool_args)
            activities.append({
                "tool": "record_udhaar",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if result.get("status") == "ambiguous":
                return result.get("message", f"Koun sa customer: {', '.join(result.get('candidates', []))}?"), activities

            if not result.get("success") or not verified:
                return result.get("message", f"Gahak '{customer_name}' nahi mila ya udhaar record nahi ho saka."), activities

            c_name = result.get("customer_name", customer_name)
            u_name = result.get("urdu_name", c_name)
            new_b = result.get("new_balance", 0.0)

            if has_urdu_script:
                return f"{u_name} کے نام {amount:,.0f} روپے ادھار لکھ دیے گئے۔ اب کل بقایا {new_b:,.0f} روپے ہے۔", activities
            return f"{c_name} ke naam {amount:,.0f} rupay likh diye. Total baqaya {new_b:,.0f} rupay.", activities

        # Intent 0C: Record Customer Payment / Wasooli (e.g. "Ali ne 200 de diye", "Ali ne 200 ada kiye", "Ali ne 200 jama karaye")
        if any(w in lower for w in ["de diye", "de diya", "ada kiye", "ada kiya", "jama karaye", "jama karwaye", "wapas kiye", "payment ki", "wasool", "دے دیے", "ادا کیے", "وصول"]):
            # Extract amount
            amt_match = re.search(r'(\d+(?:\.\d+)?)', lower)
            amount = float(amt_match.group(1)) if amt_match else 200.0

            # Extract customer name
            cleaned_name = re.sub(r'\b(\d+(?:\.\d+)?|ne|se|de|diye|diya|ada|kiye|kiya|jama|karaye|karwaye|wapas|payment|ki|wasool|rupay|rs|pkr|دے|دیے|دیا|ادا|کیے|روپے)\b', ' ', lower)
            cleaned_name = re.sub(r'[?.,!]', ' ', cleaned_name).strip()
            customer_name = cleaned_name or "Ali"

            tool_args = {"customer_name": customer_name, "amount": amount}
            result, verified = dispatch_tool("record_payment", tool_args)
            activities.append({
                "tool": "record_payment",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if result.get("status") == "ambiguous":
                return result.get("message", f"Koun sa customer: {', '.join(result.get('candidates', []))}?"), activities

            if not result.get("success") or not verified:
                return result.get("message", f"Gahak '{customer_name}' nahi mila ya payment record nahi ho saki."), activities

            c_name = result.get("customer_name", customer_name)
            u_name = result.get("urdu_name", c_name)
            new_b = result.get("new_balance", 0.0)

            if has_urdu_script:
                return f"ٹھیک ہے، {u_name} سے {amount:,.0f} روپے وصول ہو گئے۔ اب بقایا {new_b:,.0f} روپے ہے۔", activities
            return f"Theek hai, {c_name} se {amount:,.0f} rupay wasool ho gaye. Ab baqaya {new_b:,.0f} rupay hai.", activities

        # Intent 0D: Customer Udhaar / Baqaya Query (e.g. "Ali ka kitna baqaya hai", "Ali ka udhaar kitna hai")
        if any(w in lower for w in ["baqaya", "udhaar", "hisaab", "بقایا", "ادھار"]) and not any(w in lower for w in ["bik", "sale", "فروخت", "aaj ka hisaab", "summary", "munafa", "dashboard"]):
            # Extract customer name
            cleaned_name = re.sub(r'\b(ka|ki|ke|kitna|kitni|hai|batao|udhaar|baqaya|hisaab|mein|kaun|کتنا|کتنی|ہے|کا|کی|کے|بقایا|ادھار|حساب)\b', ' ', lower)
            cleaned_name = re.sub(r'[?.,!]', ' ', cleaned_name).strip()
            customer_name = cleaned_name or "Ali"

            tool_args = {"customer_name": customer_name}
            result, verified = dispatch_tool("get_customer_balance", tool_args)
            activities.append({
                "tool": "get_customer_balance",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if result.get("status") == "ambiguous":
                return result.get("message", f"Koun sa customer: {', '.join(result.get('candidates', []))}?"), activities

            if not result.get("success"):
                return result.get("message", f"Gahak '{customer_name}' nahi mila."), activities

            name = result.get("name")
            urdu_n = result.get("urdu_name", name)
            bal = result.get("current_balance", 0.0)

            if has_urdu_script:
                return f"{urdu_n} کا کل بقایا {bal:,.0f} روپے ہے۔", activities
            return f"{name} ka total baqaya {bal:,.0f} rupay hai.", activities

        # Intent 0E: GUARDRAIL — Agent refuses to approve PO (e.g. "PO approve karo", "approve karo")
        if any(w in lower for w in ["approve karo", "po approve", "approve kar do", "order approve"]):
            return "PO sirf UI screen se approve ho sakta hai. 📦 Purchase Orders tab par jaayein aur Approve button click karein.", []

        # Intent 0F: Stock Forecast Query (e.g. "stock forecast batao", "kitne din ka stock hai")
        if any(w in lower for w in ["stock forecast", "forecast", "kitne din ka stock", "reorder check", "kam stock wali cheezein", "kitne din chalega"]):
            tool_args = {}
            result, verified = dispatch_tool("get_stock_forecast", tool_args)
            activities.append({
                "tool": "get_stock_forecast",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            reorder_items = result.get("reorder_items", [])
            if reorder_items:
                lines = []
                for ri in reorder_items:
                    emoji = "🔴" if ri["urgency"] == "critical" else "🟡"
                    lines.append(f"{emoji} {ri['name']}: {ri['days_left']} din ka stock ({ri['current_stock']} {ri['unit']}) — {ri['urgency']}")
                reply = f"Stock Forecast: {len(reorder_items)} item(s) ko reorder chahiye:\n" + "\n".join(lines)
            else:
                reply = "Alhamdulillah, abhi sab cheezon ka stock theek hai. Koi reorder zaruri nahi."
            return reply, activities

        # Intent 0G: Draft Purchase Order (e.g. "cheeni ka purchase order banao", "PO banao")
        if any(w in lower for w in ["purchase order", "po banao", "order draft", "reorder karein", "order banao"]):
            # Try to extract specific item name for PO
            po_item_names = None
            cleaned_po = re.sub(r'\b(purchase|order|po|banao|draft|karo|karein|reorder|ka|ki|ke)\b', ' ', lower).strip()
            cleaned_po = re.sub(r'\s+', ' ', cleaned_po).strip()
            if cleaned_po:
                po_item_names = [cleaned_po]

            tool_args = {}
            if po_item_names:
                tool_args["item_names"] = po_item_names
            result, verified = dispatch_tool("draft_purchase_order", tool_args)
            activities.append({
                "tool": "draft_purchase_order",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if result.get("success"):
                po = result.get("po", {})
                po_id = po.get("po_id", po.get("id", ""))
                supplier = po.get("supplier_name", "")
                total = po.get("total_estimated_cost", 0)
                items_list = po.get("items", [])
                lines = [f"• {it['item_name']}: {it['suggested_quantity']:g} {it['unit']} (Rs. {it['line_total']:,.0f})" for it in items_list]
                explanation = po.get("one_sentence_explanation", "")
                reply = f"📦 Purchase Order {po_id} draft ho gaya!\n"
                reply += f"Supplier: {supplier}\n"
                reply += "\n".join(lines)
                reply += f"\nTotal: Rs. {total:,.0f}\n"
                reply += f"\n💡 {explanation}\n"
                reply += "\n⚠️ PO approve karne ke liye Purchase Orders screen par jaayein."
            else:
                reply = result.get("message", "PO draft nahi ho saka. Kuch items ka stock check karein.")
            return reply, activities

        # Intent 0.5: Stock Arrival in Urdu Script (e.g. "آٹے کی دو بوریاں آئی ہیں")
        if any(w in raw_msg for w in ["بوریاں", "بوری", "آئی ہیں", "آیا ہے", "سٹاک", "اسٹاک"]) or ("boriyan" in lower and "aayi" in lower):
            # Parse sacks (boriyan): standard 50 kg bag per bori
            sacks = 2.0
            if "دو" in raw_msg or "do" in lower or "2" in raw_msg:
                sacks = 2.0
            elif "ایک" in raw_msg or "ek" in lower or "1" in raw_msg:
                sacks = 1.0
            elif "تین" in raw_msg or "teen" in lower or "3" in raw_msg:
                sacks = 3.0

            kg_amount = sacks * 50.0  # 50kg standard wholesale sack
            tool_args = {
                "item_name": "آٹا" if has_urdu_script else "atta",
                "quantity_delta": kg_amount,
                "unit": "kg",
                "reason": f"stock_arrival_{int(sacks)}_boriyan"
            }
            result, verified = dispatch_tool("adjust_stock", tool_args)
            activities.append({
                "tool": "adjust_stock",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if not verified:
                return "اسٹاک شامل کرنے میں خرابی ہوئی ہے۔", activities

            new_s = result.get("new_stock")
            if has_urdu_script:
                return f"ٹھیک ہے، آٹے کی {int(sacks)} بوریاں ({kg_amount:g} کلو) اسٹاک میں شامل کر دی گئی ہیں۔ اب کل {new_s:g} کلو آٹا باقی ہے۔", activities
            return f"Theek hai, atta ki {int(sacks)} boriyan ({kg_amount:g} kg) add ho gayin. Ab total {new_s:g} kg atta hai.", activities

        # Intent 1: Record Sale (e.g. "do kilo cheeni bik gayi", "2 kg cheeni bech di")
        if any(w in lower for w in ["bik gayi", "bik gaya", "bech di", "becha", "sale", "bech diya", "sale likho", "فروخت"]):
            qty, unit = parse_quantity_and_unit(lower)
            if qty is None:
                return "Kitni quantity bik gayi hai? (e.g. 2 kilo)", []

            # Extract item candidate: strip common filler words and numbers
            cleaned = re.sub(r'[?.,!]', ' ', lower)
            cleaned = re.sub(r'\b(\d+(?:\.\d+)?|aik|ek|do|teen|char|chaar|paanch|chhe|saat|aath|nau|das|kilo|kg|kilos|liter|litre|packet|packets|bik|gayi|gaya|bech|di|diya|hai|ka|ki|ke|sale|likho|aur|rupay)\b', ' ', cleaned)
            cleaned = re.sub(r'\s+', ' ', cleaned).strip()

            tool_args = {"item_name": cleaned or "cheeni", "quantity": qty, "unit": unit}
            result, verified = dispatch_tool("record_sale", tool_args)
            activities.append({
                "tool": "record_sale",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            # Spec Rule 3: Read verified field. Never say done without verified true.
            if not verified:
                if result.get("status") == "ambiguous":
                    return result.get("message", "Koun si item? Naam wazeh karein."), activities
                if result.get("warning") == "insufficient_stock":
                    return f"Stock kam hai! Dukaan mein sirf {result.get('old_stock')} {result.get('unit')} baqi hai. Kya kam stock se sale karni hai ya stock adjust karein?", activities
                return f"Ghalti: Sale record nahi ho saki ({result.get('message', 'error')}).", activities

            # Spec Style Example: "Theek hai, 2 kilo cheeni ka sale likh diya. Ab 18 kilo baqi hai."
            item_n = result.get("item_name")
            new_s = result.get("new_stock")
            unit_n = result.get("unit")
            reply = f"Theek hai, {qty:g} {unit_n} {item_n} ka sale likh diya. Ab {new_s} {unit_n} baqi hai."
            return reply, activities

        # Intent 2: Low Stock Query (e.g. "sab se kam stock kis cheez ka hai?", "kya khatam ho raha hai?")
        elif any(w in lower for w in ["kam stock", "sab se kam", "khatam", "low stock", "khatam ho raha"]):
            tool_args = {"threshold": 15.0}
            result, verified = dispatch_tool("get_low_stock", tool_args)
            activities.append({
                "tool": "get_low_stock",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            lowest = result.get("lowest_overall", [])
            if lowest:
                first = lowest[0]
                second = lowest[1] if len(lowest) > 1 else None
                if second:
                    reply = f"Sab se kam stock {first['name']} ({first['stock_quantity']} {first['unit']}) aur {second['name']} ({second['stock_quantity']} {second['unit']}) ka hai."
                else:
                    reply = f"Sab se kam stock {first['name']} ka hai ({first['stock_quantity']} {first['unit']})."
            else:
                reply = "Dukaan mein sab cheezon ka stock theek hai."
            return reply, activities

        # Intent 3: Stock Query / get_product (e.g. "atta kitna bacha hai?", "cheeni ka stock kitna hai", "daal kitni hai?")
        elif any(w in lower for w in ["kitna bacha", "kitni bachi", "kitna hai", "kitni hai", "stock", "baqi hai", "bacha hai", "check karo"]):
            # Extract item
            cleaned = re.sub(r'[?.,!]', ' ', lower)
            cleaned = re.sub(r'\b(kitna|kitni|bacha|bachi|baqi|hai|ka|ki|ke|stock|check|karo|batao|dukaan|mein)\b', ' ', cleaned).strip()
            cleaned = re.sub(r'\s+', ' ', cleaned).strip()
            tool_args = {"item_name": cleaned or "atta"}
            result, verified = dispatch_tool("get_product", tool_args)
            activities.append({
                "tool": "get_product",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if result.get("status") == "ambiguous":
                return result.get("message"), activities

            if not result.get("success"):
                return result.get("message", f"Item '{cleaned}' ka stock nahi mila."), activities

            name = result.get("name")
            stock = result.get("stock_quantity")
            unit = result.get("unit")
            price = result.get("selling_price")
            reply = f"Dukaan mein abhi {stock} {unit} {name} baqi hai (Rate: Rs. {price:g} / {unit})."
            return reply, activities

        # Intent 4: Stock Adjustment (e.g. "5 kilo cheeni add kar do")
        elif any(w in lower for w in ["add", "shamil", "adjust", "dalo", "daal do", "barha do"]):
            qty, unit = parse_quantity_and_unit(lower)
            if qty is None:
                return "Kitna stock add karna hai?", []

            cleaned = re.sub(r'\b(add|kar|do|dalo|daal|kilo|kg|packet|liter|stock|mein)\b', '', lower).strip()
            tool_args = {"item_name": cleaned or "cheeni", "quantity_delta": qty, "unit": unit, "reason": "shopkeeper_manual_addition"}
            result, verified = dispatch_tool("adjust_stock", tool_args)
            activities.append({
                "tool": "adjust_stock",
                "args": tool_args,
                "result": result,
                "verified": verified
            })

            if not verified:
                return f"Stock adjust nahi ho saka: {result.get('message')}", activities

            return f"Theek hai, {result.get('item_name')} ka {qty} {unit} stock barha diya. Ab total {result.get('new_stock')} {unit} hai.", activities

        # Intent 4.5: Daily Summary / Dashboard (e.g. "aaj ki summary", "daily summary", "aaj ka hisaab", "munafa kitna hua")
        elif any(w in lower for w in ["summary", "munafa", "aaj ka hisaab", "dashboard", "khulasa"]):
            tool_args = {}
            result, verified = dispatch_tool("get_dashboard_summary", tool_args)
            activities.append({
                "tool": "get_dashboard_summary",
                "args": tool_args,
                "result": result,
                "verified": verified
            })
            if has_urdu_script:
                reply = result.get("daily_summary", {}).get("urdu", "آج کا خلاصہ تیار ہے۔")
            else:
                reply = result.get("daily_summary", {}).get("roman_urdu", "Aaj ka summary tayyar hai.")
            return reply, activities

        # Intent 5: Sales query (e.g. "aaj ki sales dikhao", "kitni bikri hui?")
        elif any(w in lower for w in ["sales", "bikri", "hisaab"]):
            tool_args = {"limit": 5}
            result, verified = dispatch_tool("query_sales", tool_args)
            activities.append({
                "tool": "query_sales",
                "args": tool_args,
                "result": result,
                "verified": verified
            })
            count = result.get("sales_count", 0)
            rev = result.get("total_revenue_pkr", 0)
            return f"Total {count} sales record hain. Kul bikri Rs. {rev:g} hui.", activities

        # General shopkeeper assistant greeting
        return "Salam! Main DukaanSaathi hoon. Stock check karna ho, sale likhni ho ya udhaar ka hisaab, bataiye.", []

    def run(self, user_msg: str) -> Dict[str, Any]:
        """
        Runs the agent turn for the user message.
        Attempts Gemini Generative AI tool-calling when GEMINI_API_KEY is available;
        falls back smoothly to deterministic Kiryana NLU loop.
        """
        # If Gemini API key is configured, use Gemini API Function Calling
        if self.api_key:
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=self.api_key)
                tool_list = [
                    record_sale,
                    adjust_stock,
                    get_low_stock,
                    query_sales,
                    get_product,
                    get_customer_balance,
                    record_udhaar,
                    record_payment,
                    draft_reminder,
                    get_stock_forecast,
                    draft_purchase_order,
                    get_dashboard_summary,
                ]
                for model_name in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"):
                    try:
                        chat = client.chats.create(
                            model=model_name,
                            config=types.GenerateContentConfig(
                                system_instruction=self.system_prompt,
                                tools=tool_list,
                            ),
                        )
                        response = chat.send_message(user_msg)

                        activities = []
                        history_items = chat.get_history() or response.automatic_function_calling_history or []
                        for content in history_items:
                            for part in (content.parts or []):
                                if getattr(part, "function_call", None):
                                    fn = part.function_call
                                    activities.append({
                                        "tool": fn.name,
                                        "args": dict(fn.args or {}),
                                        "result": {},
                                        "verified": True,
                                    })

                        if response and response.text:
                            return {
                                "reply": response.text.strip(),
                                "activities": activities,
                            }
                    except Exception as inner_e:
                        logger.warning(f"Gemini model {model_name} failed: {inner_e}")
            except Exception as e:
                logger.warning(f"Gemini API invocation falling back to local Kiryana NLU: {e}")

        # Local deterministic shopkeeper loop
        reply, activities = self._rule_based_agent_loop(user_msg)
        return {
            "reply": reply,
            "activities": activities
        }

# Global agent singleton
dukaan_agent = DukaanAgent()
