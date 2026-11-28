from typing import Dict, Any, List, Set
from src.schemas import Invoice, AuditReport, AuditDecision
from src.rules import run_math_and_field_rules


class InvoiceAuditor:
    def __init__(self, contracts: Dict[str, Any]):
        self.contracts = contracts
        self.seen_invoices: Set[str] = set()

    def audit_invoice(self, invoice: Invoice) -> AuditReport:
        flags: List[str] = []
        overbilled_amount: float = 0.0

        # Step A: Duplicate check (vendor_id + invoice_number)
        invoice_key = f"{invoice.vendor_id.strip().upper()}::{invoice.invoice_number.strip().upper()}"
        if invoice_key in self.seen_invoices:
            flags.append(f"DUPLICATE_INVOICE: {invoice.invoice_number} already processed")
        else:
            self.seen_invoices.add(invoice_key)

        # Step B: Math & mandatory field rules
        rule_flags, math_discrepancy = run_math_and_field_rules(invoice)
        flags.extend(rule_flags)

        # Step C: Contract rate & quantity check
        vendor_contract = self.contracts.get(invoice.vendor_id)
        if not vendor_contract:
            flags.append(f"UNKNOWN_VENDOR_CONTRACT: {invoice.vendor_id}")
        else:
            contract_items = vendor_contract.get("items", {})
            for item in invoice.line_items:
                item_terms = contract_items.get(item.sku)
                if not item_terms:
                    flags.append(f"SKU_NOT_IN_CONTRACT: {item.sku}")
                    continue

                max_price = float(item_terms["max_price"])
                max_qty = int(item_terms["max_qty"])

                if item.unit_price > max_price:
                    unit_diff = round(item.unit_price - max_price, 2)
                    line_overbill = round(unit_diff * item.quantity, 2)
                    overbilled_amount += line_overbill
                    flags.append(
                        f"OVERBILLING_{item.sku}: unit price {item.unit_price} > contract max {max_price} (extra ₹{line_overbill})"
                    )

                if item.quantity > max_qty:
                    flags.append(
                        f"QTY_EXCEEDED_{item.sku}: qty {item.quantity} > contract max {max_qty}"
                    )

        overbilled_amount = round(overbilled_amount, 2)
        total_financial_issue = round(overbilled_amount + math_discrepancy, 2)

        # Step D: Decision routing
        if any(f.startswith("MISSING_") for f in flags):
            decision = AuditDecision.QUARANTINE
            summary = "Quarantined due to missing mandatory invoice fields."
        elif flags:
            decision = AuditDecision.HUMAN_REVIEW
            summary = f"Flagged ({len(flags)} issue(s)). Potential financial variance: ₹{total_financial_issue}."
        else:
            decision = AuditDecision.AUTO_APPROVE
            summary = "All math, contract rate, and duplicate checks passed."

        return AuditReport(
            invoice_number=invoice.invoice_number,
            vendor_id=invoice.vendor_id,
            decision=decision,
            flags=flags,
            overbilled_amount=overbilled_amount,
            summary=summary,
        )