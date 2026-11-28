# Autonomous Invoice & Contract Auditing System

A modular, deterministic Python CLI tool for validating vendor invoices against arithmetic rules, agreed contract pricing/quantities, and duplicate invoice history, using Pydantic schemas and structured audit reports.

## Features

- **Schema Validation (`src/schemas.py`)**: Enforces data structure and types using Pydantic (`LineItem`, `Invoice`, `AuditDecision`, `AuditReport`).
- **Deterministic Rules & Auditing (`src/rules.py`, `src/auditor.py`)**:
  - Verifies line-item totals (`quantity * unit_price`), `subtotal`, and `total`.
  - Detects contract unit-price overbilling and quantity limits.
  - Flags duplicate invoice numbers and missing mandatory fields (`AUTO_APPROVE`, `HUMAN_REVIEW`, `QUARANTINE`).
- **Audit Report Export (`main.py`)**: Prints audit results to the terminal and exports structured JSON summaries to `reports/audit_report.json`.
- **Unit Tests (`tests/test_auditor.py`)**: Automated test suite powered by `pytest`.

## Project Structure

```text
invoice-contract-auditor/
├── data/
│   ├── contracts.json
│   └── sample_invoices.json
├── reports/
│   └── audit_report.json
├── src/
│   ├── __init__.py
│   ├── auditor.py
│   ├── rules.py
│   └── schemas.py
├── tests/
│   └── test_auditor.py
├── main.py
├── pyproject.toml
└── README.md