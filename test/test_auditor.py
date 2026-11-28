from src.schemas import Invoice, AuditDecision
from src.auditor import InvoiceAuditor


SAMPLE_CONTRACTS = {
    "VEND-001": {
        "vendor_name": "Apex Office Supplies",
        "items": {
            "SKU-101": {"max_price": 550.0, "max_qty": 10},
            "SKU-102": {"max_price": 1200.0, "max_qty": 5},
        },
    }
}


def make_invoice(**overrides):
    base = {
        "invoice_number": "INV-2001",
        "vendor_id": "VEND-001",
        "vendor_name": "Apex Office Supplies",
        "invoice_date": "2026-11-20",
        "po_number": "PO-901",
        "line_items": [
            {
                "sku": "SKU-101",
                "description": "Ergonomic Chair",
                "quantity": 2,
                "unit_price": 500.0,
                "line_total": 1000.0,
            }
        ],
        "subtotal": 1000.0,
        "tax": 180.0,
        "total": 1180.0,
    }
    base.update(overrides)
    return Invoice(**base)


def test_auto_approve_valid_invoice():
    auditor = InvoiceAuditor(contracts=SAMPLE_CONTRACTS)
    inv = make_invoice()
    report = auditor.audit_invoice(inv)

    assert report.decision == AuditDecision.AUTO_APPROVE
    assert report.overbilled_amount == 0.0
    assert report.flags == []


def test_overbilling_detected():
    auditor = InvoiceAuditor(contracts=SAMPLE_CONTRACTS)
    inv = make_invoice(
        invoice_number="INV-2002",
        line_items=[
            {
                "sku": "SKU-101",
                "description": "Ergonomic Chair",
                "quantity": 2,
                "unit_price": 600.0,
                "line_total": 1200.0,
            }
        ],
        subtotal=1200.0,
        tax=216.0,
        total=1416.0,
    )
    report = auditor.audit_invoice(inv)

    assert report.decision == AuditDecision.HUMAN_REVIEW
    assert report.overbilled_amount == 100.0
    assert any(f.startswith("OVERBILLING_SKU-101") for f in report.flags)


def test_duplicate_invoice_flagged():
    auditor = InvoiceAuditor(contracts=SAMPLE_CONTRACTS)
    inv1 = make_invoice(invoice_number="INV-2003")
    inv2 = make_invoice(invoice_number="INV-2003")

    r1 = auditor.audit_invoice(inv1)
    r2 = auditor.audit_invoice(inv2)

    assert r1.decision == AuditDecision.AUTO_APPROVE
    assert r2.decision == AuditDecision.HUMAN_REVIEW
    assert any(f.startswith("DUPLICATE_INVOICE") for f in r2.flags)


def test_missing_mandatory_field_quarantined():
    auditor = InvoiceAuditor(contracts=SAMPLE_CONTRACTS)
    inv = make_invoice(invoice_number="   ")
    report = auditor.audit_invoice(inv)

    assert report.decision == AuditDecision.QUARANTINE
    assert "MISSING_INVOICE_NUMBER" in report.flags