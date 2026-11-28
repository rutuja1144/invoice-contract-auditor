from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    sku: str
    description: str
    quantity: int
    unit_price: float
    line_total: float


class Invoice(BaseModel):
    invoice_number: str
    vendor_id: str
    vendor_name: str
    invoice_date: str
    po_number: Optional[str] = None
    line_items: List[LineItem]
    subtotal: float
    tax: float
    total: float


class AuditDecision(str, Enum):
    AUTO_APPROVE = "AUTO_APPROVE"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    QUARANTINE = "QUARANTINE"


class AuditReport(BaseModel):
    invoice_number: str
    vendor_id: str
    decision: AuditDecision
    flags: List[str] = Field(default_factory=list)
    overbilled_amount: float = 0.0
    summary: str