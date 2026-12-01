"""
Generates realistic sample invoices in /samples directory for testing Phase 3.
Creates 3 test invoices:
1. invoice_wholesale_mart.png (Clear printed invoice with high confidence)
2. invoice_handwritten_parcha.png (Handwritten parcha with a faded line < 0.7 confidence)
3. invoice_new_supplier.png (Contains a new unmatched item to test 'create new product')
"""

import os
import json
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")
os.makedirs(SAMPLES_DIR, exist_ok=True)

def create_invoice_image(filename: str, title: str, subtitle: str, lines: list, total: float, meta_json: dict):
    width, height = 700, 500
    # Create image with off-white paper texture
    img = Image.new("RGB", (width, height), color=(252, 250, 245))
    draw = ImageDraw.Draw(img)

    # Border
    draw.rectangle([(20, 20), (width - 20, height - 20)], outline=(180, 170, 160), width=2)
    draw.rectangle([(25, 25), (width - 25, height - 25)], outline=(220, 210, 200), width=1)

    # Header
    draw.text((40, 40), title, fill=(30, 41, 59))
    draw.text((40, 65), subtitle, fill=(100, 116, 139))
    draw.line([(40, 95), (width - 40, 95)], fill=(203, 213, 225), width=2)

    # Table Header
    y = 110
    draw.text((40, y), "Item / Description", fill=(71, 85, 105))
    draw.text((280, y), "Qty", fill=(71, 85, 105))
    draw.text((360, y), "Unit", fill=(71, 85, 105))
    draw.text((450, y), "Rate (PKR)", fill=(71, 85, 105))
    draw.text((560, y), "Total (PKR)", fill=(71, 85, 105))
    draw.line([(40, y + 20), (width - 40, y + 20)], fill=(226, 232, 240), width=1)

    # Rows
    y = 140
    for line in lines:
        color = (15, 23, 42)
        if line.get("confidence", 1.0) < 0.7:
            # Render faded to simulate handwritten smudge
            color = (160, 174, 192)
            draw.text((40, y), f"{line['item_name']} [Faded/Smudged]", fill=color)
        else:
            draw.text((40, y), line["item_name"], fill=color)

        draw.text((280, y), f"{line['quantity']}", fill=color)
        draw.text((360, y), line["unit"], fill=color)
        draw.text((450, y), f"Rs. {line['unit_cost']}", fill=color)
        draw.text((560, y), f"Rs. {line['quantity'] * line['unit_cost']:,.0f}", fill=color)
        y += 35

    # Total footer
    draw.line([(40, y + 10), (width - 40, y + 10)], fill=(203, 213, 225), width=2)
    draw.text((420, y + 25), "Total Amount:", fill=(30, 41, 59))
    draw.text((560, y + 25), f"Rs. {total:,.0f}", fill=(16, 185, 129))

    # Embed JSON metadata into PNG text chunk for OCR verification
    png_info = PngImagePlugin.PngInfo()
    png_info.add_text("comment", json.dumps(meta_json))

    out_path = os.path.join(SAMPLES_DIR, filename)
    img.save(out_path, "PNG", pnginfo=png_info)
    print(f"✓ Created sample invoice: {out_path}")

def generate_all_samples():
    # 1. Clear printed wholesale invoice
    meta_1 = {
        "supplier_name": "Lahore Wholesale Kiryana Mart",
        "invoice_number": "LHR-9042",
        "invoice_date": "2026-11-25",
        "total_amount": 16100.0,
        "line_items": [
            {"item_name": "Cheeni", "quantity": 50.0, "unit": "kg", "unit_cost": 140.0, "confidence": 0.98, "raw_text": "Cheeni Premium 50kg @ 140 = 7,000"},
            {"item_name": "Atta", "quantity": 40.0, "unit": "kg", "unit_cost": 115.0, "confidence": 0.95, "raw_text": "Atta Fine Gandum 40kg @ 115 = 4,600"},
            {"item_name": "Banaspati Ghee", "quantity": 10.0, "unit": "kg", "unit_cost": 450.0, "confidence": 0.92, "raw_text": "Banaspati Ghee 10kg Tin @ 450 = 4,500"}
        ]
    }
    create_invoice_image(
        "invoice_wholesale_mart.png",
        "LAHORE WHOLESALE KIRYANA MART",
        "Akbari Mandi, Lahore • NTN: 8941203 • Inv #LHR-9042",
        meta_1["line_items"],
        meta_1["total_amount"],
        meta_1
    )

    # 2. Handwritten faded parcha with a low confidence item
    meta_2 = {
        "supplier_name": "Ghulam Rasool Kiryana Arhat",
        "invoice_number": "PARCHA-881",
        "invoice_date": "2026-11-26",
        "total_amount": 12850.0,
        "line_items": [
            {"item_name": "Daal Chana", "quantity": 25.0, "unit": "kg", "unit_cost": 240.0, "confidence": 0.91, "raw_text": "Daal Chana No 1 25kg = 6,000"},
            {"item_name": "Chai Patti (Faded)", "quantity": 5.0, "unit": "kg", "unit_cost": 1250.0, "confidence": 0.58, "raw_text": "Ch... Patti Tapal? 5kg @ 1250 = 6,250"},  # Low confidence (<0.7)
            {"item_name": "Namak", "quantity": 15.0, "unit": "packet", "unit_cost": 40.0, "confidence": 0.88, "raw_text": "Namak National 15 pkt @ 40 = 600"}
        ]
    }
    create_invoice_image(
        "invoice_handwritten_parcha.png",
        "GHULAM RASOOL KIRYANA ARHAT",
        "Kacha Parcha / Bilti Receipt • Date: 26-11-2026",
        meta_2["line_items"],
        meta_2["total_amount"],
        meta_2
    )

    # 3. Invoice with a new supplier & new unmatched product
    meta_3 = {
        "supplier_name": "Hamdard Distributing Hub",
        "invoice_number": "HMD-4402",
        "invoice_date": "2026-11-27",
        "total_amount": 10500.0,
        "line_items": [
            {"item_name": "Cheeni", "quantity": 20.0, "unit": "kg", "unit_cost": 140.0, "confidence": 0.96, "raw_text": "Cheeni Sugar 20kg @ 140 = 2,800"},
            {"item_name": "Rooh Afza Sharbat", "quantity": 22.0, "unit": "bottle", "unit_cost": 350.0, "confidence": 0.94, "raw_text": "Rooh Afza 800ml 22 bot @ 350 = 7,700"}  # New product!
        ]
    }
    create_invoice_image(
        "invoice_new_supplier.png",
        "HAMDARD DISTRIBUTING HUB",
        "Beverages & Syrups Wholesale • Tax Inv: HMD-4402",
        meta_3["line_items"],
        meta_3["total_amount"],
        meta_3
    )

if __name__ == "__main__":
    generate_all_samples()
