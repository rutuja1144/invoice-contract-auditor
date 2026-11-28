from typing import List, Tuple
from src.schemas import Invoice


def run_math_and_field_rules(invoice: Invoice) -> Tuple[List[str], float]:
    """
    Returns (flags, arithmetic_discrepancy_amount)
    """
    flags: List[str] = []
    discrepancy: float = 0.0

    # 1. Mandatory fields check
    if not invoice.invoice_number.strip():
        flags.append("MISSING_INVOICE_NUMBER")
    if not invoice.vendor_id.strip():
        flags.append("MISSING_VENDOR_ID")
    if not invoice.invoice_date.strip():
        flags.append("MISSING_INVOICE_DATE")

    # 2. Line-item math check: quantity * unit_price == line_total
    computed_items_sum = 0.0
    for idx, item in enumerate(invoice.line_items, start=1):
        if item.quantity <= 0 or item.unit_price < 0:
            flags.append(f"INVALID_QTY_OR_PRICE_ITEM_{idx}_{item.sku}")

        expected_line_total = round(item.quantity * item.unit_price, 2)
        if abs(expected_line_total - item.line_total) > 0.01:
            diff = round(abs(item.line_total - expected_line_total), 2)
            discrepancy += diff
            flags.append(
                f"LINE_MATH_MISMATCH_{item.sku}: expected {expected_line_total}, got {item.line_total}"
            )

        computed_items_sum += item.line_total

    computed_items_sum = round(computed_items_sum, 2)

    # 3. Subtotal check
    if abs(computed_items_sum - invoice.subtotal) > 0.01:
        diff = round(abs(invoice.subtotal - computed_items_sum), 2)
        discrepancy += diff
        flags.append(
            f"SUBTOTAL_MISMATCH: expected {computed_items_sum}, got {invoice.subtotal}"
        )

    # 4. Grand total check (subtotal + tax == total)
    expected_total = round(invoice.subtotal + invoice.tax, 2)
    if abs(expected_total - invoice.total) > 0.01:
        diff = round(abs(invoice.total - expected_total), 2)
        discrepancy += diff
        flags.append(
            f"TOTAL_MISMATCH: expected {expected_total}, got {invoice.total}"
        )

    return flags, round(discrepancy, 2)