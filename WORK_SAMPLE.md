# Automation Engineering Work Sample

This repository is a **reproducible, synthetic-data automation proof** designed to show how I approach business-process automation: validate inputs, make deterministic decisions, surface exceptions, test the rules, and leave an auditable handoff.

## Problem demonstrated

A supplier quotation workflow receives product rows from multiple fictional suppliers. The automation must reject invalid records, flag meaningful cost changes, enforce a minimum gross-margin rule, rank valid options, and generate a clearly marked demonstration quote.

It deliberately does **not** connect to customer accounts, messaging platforms, payment systems, or production credentials.

## Reliability controls implemented

- Rejects non-positive current cost.
- Rejects negative stock.
- Rejects negative delivery days.
- Rejects missing required supplier / SKU / product fields.
- Flags supplier cost changes of 10% or more.
- Enforces the configured minimum gross-margin floor.
- Returns a controlled `SIN_STOCK` state when no valid candidate exists.
- Labels generated quotes as fictional demonstration output so they are not mistaken for approved customer communications.
- Records SHA-256 hashes of generated output files for reproducibility.

## Executable tests

`test_motor.py` currently defines 17 unit tests covering:

1. expected supplier coverage;
2. expected valid-row count;
3. margin-floor enforcement;
4. invalid-cost rejection;
5. variation detection;
6. anomaly detection;
7. three-option quote generation;
8. stock-priority ordering;
9. the no-send / fictional-output guard;
10. the no-stock fallback;
11. rejection of NaN, infinity, boolean costs, and invalid margins;
12. validation of blank fields and invalid numeric types;
13. duplicate supplier/SKU detection with normalized identifiers;
14. case-insensitive product matching and word boundaries;
15. deterministic tie-breaking independent of input order;
16. CSV header generation for empty catalogs;
17. repeatable output SHA-256 hashes and zero-contact/zero-payment safeguards.

The historical execution receipt in `evidence/2026-10-16_execution_receipt.json` shows **10 tests run, 10 passed, 0 failures, 0 errors** on the October 2026 version. The current source defines 17 tests; that historical receipt does **not** establish that all 17 have passed. Run the command below against the current commit for a fresh result.

## Reproduce locally

```bash
python -m unittest -v test_motor.py
python motor.py --out resultados
```

Only the Python standard library is required.

## Security and data-handling boundary

- All supplier, product, stock, price, and customer-request data are synthetic.
- No credentials or secrets are required.
- No external APIs are called by the tested program.
- No messages are sent.
- No payments or external writes occur.
- Production integrations such as n8n, Airtable, Google Sheets, WhatsApp, CRM systems, or payment platforms are **not claimed by this public sample** and must be scoped and tested separately.

## What this work sample demonstrates

- Translating business rules into deterministic automation.
- Input validation and explicit failure states.
- Test-first verification of important controls.
- Evidence-oriented execution rather than assuming that a workflow “worked.”
- Safe separation between a reproducible demonstration and a live production integration.
- Written handoff that states both what is proven and what remains outside scope.

## Files to review

- [`motor.py`](./motor.py) — automation logic.
- [`test_motor.py`](./test_motor.py) — executable tests.
- [Execution receipt](./evidence/2026-10-16_execution_receipt.json) — independent point-in-time test record.
- [README](./README.md) — run instructions, limitations, and paid-pilot inquiry path.

**Owner:** Diego Hoyos — Lima, Peru.
