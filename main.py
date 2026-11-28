import json
from pathlib import Path
from src.schemas import Invoice
from src.auditor import InvoiceAuditor


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    contracts_path = base_dir / "data" / "contracts.json"
    invoices_path = base_dir / "data" / "sample_invoices.json"

    with open(contracts_path, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    with open(invoices_path, "r", encoding="utf-8") as f:
        raw_invoices = json.load(f)

    auditor = InvoiceAuditor(contracts=contracts)

    print("=== INVOICE AUDIT RESULTS ===\n")
    for raw_inv in raw_invoices:
        invoice = Invoice(**raw_inv)
        report = auditor.audit_invoice(invoice)

        print(f"Invoice   : {report.invoice_number} ({report.vendor_id})")
        print(f"Decision  : {report.decision.value}")
        print(f"Overbilled: ₹{report.overbilled_amount}")
        print(f"Summary   : {report.summary}")
        if report.flags:
            print("Flags     :")
            for flag in report.flags:
                print(f"  - {flag}")
        print("-" * 50)


if __name__ == "__main__":
    main()
