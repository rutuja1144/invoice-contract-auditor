import json
from pathlib import Path
from src.schemas import Invoice
from src.auditor import InvoiceAuditor


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    contracts_path = base_dir / "data" / "contracts.json"
    invoices_path = base_dir / "data" / "sample_invoices.json"
    reports_dir = base_dir / "reports"
    reports_dir.mkdir(exist_ok=True)

    with open(contracts_path, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    with open(invoices_path, "r", encoding="utf-8") as f:
        raw_invoices = json.load(f)

    auditor = InvoiceAuditor(contracts=contracts)
    results = []

    print("=== INVOICE AUDIT RESULTS ===\n")
    for raw_inv in raw_invoices:
        invoice = Invoice(**raw_inv)
        report = auditor.audit_invoice(invoice)
        results.append(report.model_dump())

        print(f"Invoice   : {report.invoice_number} ({report.vendor_id})")
        print(f"Decision  : {report.decision.value}")
        print(f"Overbilled: ₹{report.overbilled_amount}")
        print(f"Summary   : {report.summary}")
        if report.flags:
            print("Flags     :")
            for flag in report.flags:
                print(f"  - {flag}")
        print("-" * 50)

    summary_counts = {
        "total_invoices": len(results),
        "auto_approved": sum(1 for r in results if r["decision"] == "AUTO_APPROVE"),
        "human_review": sum(1 for r in results if r["decision"] == "HUMAN_REVIEW"),
        "quarantined": sum(1 for r in results if r["decision"] == "QUARANTINE"),
        "total_overbilled": round(sum(r["overbilled_amount"] for r in results), 2),
    }

    output_payload = {
        "summary": summary_counts,
        "reports": results,
    }

    report_file = reports_dir / "audit_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, indent=2, ensure_ascii=False)

    print(f"\nSaved audit report to: {report_file}")


if __name__ == "__main__":
    main()