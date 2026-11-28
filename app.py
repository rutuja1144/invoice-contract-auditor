import json
import re
from pathlib import Path
from PIL import Image
from flask import Flask, render_template, request
from pydantic import ValidationError
from werkzeug.utils import secure_filename
from src.schemas import Invoice
from src.auditor import InvoiceAuditor

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

_ocr_engine = None


def get_ocr_engine():
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr_engine = RapidOCR()
    return _ocr_engine


def extract_text_from_image(image_path: Path) -> str:
    with Image.open(image_path) as img:
        rgb_img = img.convert("RGB")
        temp_path = image_path.with_suffix(".png")
        rgb_img.save(temp_path, format="PNG")

    engine = get_ocr_engine()
    result, _ = engine(str(temp_path))
    if temp_path.exists() and temp_path != image_path:
        temp_path.unlink(missing_ok=True)

    if not result:
        return ""
    lines = [item[1] for item in result if len(item) >= 2 and item[1]]
    return "\n".join(lines)


def autofill_from_ocr(ocr_text: str, form_data: dict) -> dict:
    inv_match = re.search(r"\b(INV[-_]?\d+)\b", ocr_text, re.IGNORECASE)
    if inv_match:
        form_data["invoice_number"] = inv_match.group(1).upper()

    po_match = re.search(r"\b(PO[-_]?\d+)\b", ocr_text, re.IGNORECASE)
    if po_match:
        form_data["po_number"] = po_match.group(1).upper()

    sku_match = re.search(r"\b(SKU[-_]?\d+)\b", ocr_text, re.IGNORECASE)
    if sku_match:
        form_data["sku"] = sku_match.group(1).upper()

    return form_data


def load_default_contracts():
    with open(BASE_DIR / "data" / "contracts.json", "r", encoding="utf-8") as f:
        return f.read()


DEFAULT_FORM = {
    "invoice_number": "INV-9001",
    "vendor_id": "VEND-001",
    "vendor_name": "Apex Office Supplies",
    "po_number": "PO-901",
    "invoice_date": "2026-11-28",
    "sku": "SKU-101",
    "description": "Ergonomic Chair",
    "quantity": "2",
    "unit_price": "550.0",
    "tax": "198.0",
}


@app.route("/", methods=["GET", "POST"])
def index():
    default_contracts = load_default_contracts()
    contracts_text = request.form.get("contracts_json", default_contracts)

    form_data = {
        key: request.form.get(key, val) for key, val in DEFAULT_FORM.items()
    }

    reports = []
    error = None
    uploaded_filename = None
    extracted_text = ""

    if request.method == "POST":
        try:
            image_file = request.files.get("invoice_image")
            if image_file and image_file.filename:
                safe_name = secure_filename(image_file.filename)
                ext = Path(safe_name).suffix.lower()
                if ext not in ALLOWED_EXTENSIONS:
                    raise ValueError("Unsupported image format. Please upload PNG, JPG, JPEG, or WEBP.")

                save_path = UPLOAD_DIR / safe_name
                image_file.save(save_path)
                uploaded_filename = safe_name
                extracted_text = extract_text_from_image(save_path)
                if extracted_text:
                    form_data = autofill_from_ocr(extracted_text, form_data)

            contracts = json.loads(contracts_text)
            if not isinstance(contracts, dict):
                raise ValueError("Contract Rules JSON must be a JSON object ({...}).")

            qty = float(form_data["quantity"])
            unit_price = float(form_data["unit_price"])
            tax = float(form_data["tax"])
            line_total = round(qty * unit_price, 2)
            subtotal = line_total
            total = round(subtotal + tax, 2)

            invoice_payload = {
                "invoice_number": form_data["invoice_number"],
                "vendor_id": form_data["vendor_id"],
                "vendor_name": form_data["vendor_name"],
                "invoice_date": form_data["invoice_date"],
                "po_number": form_data["po_number"],
                "line_items": [
                    {
                        "sku": form_data["sku"],
                        "description": form_data["description"],
                        "quantity": qty,
                        "unit_price": unit_price,
                        "line_total": line_total,
                    }
                ],
                "subtotal": subtotal,
                "tax": tax,
                "total": total,
            }

            invoice = Invoice(**invoice_payload)
            auditor = InvoiceAuditor(contracts=contracts)
            reports.append(auditor.audit_invoice(invoice))

        except json.JSONDecodeError as e:
            error = f"Invalid Contract JSON format: {e}"
        except ValidationError as e:
            error = f"Invoice Schema Validation Error: {e}"
        except ValueError as e:
            error = f"Invalid input value: {e}"
        except Exception as e:
            error = str(e)

    return render_template(
        "index.html",
        contracts_text=contracts_text,
        form_data=form_data,
        reports=reports,
        error=error,
        uploaded_filename=uploaded_filename,
        extracted_text=extracted_text,
    )


if __name__ == "__main__":
    app.run(debug=True)
