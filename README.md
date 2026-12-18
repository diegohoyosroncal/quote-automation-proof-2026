# Supplier Quote Automation — tested synthetic proof

**Seventeen automated tests pass on the code here** (see historical baseline [execution receipt](evidence/2026-10-16_execution_receipt.json)). This is a reproducible synthetic-data demo, **not** a paid customer deployment or an n8n/WhatsApp integration.

**Reviewer shortcut:** [Automation Engineering Work Sample](WORK_SAMPLE.md) — problem, reliability controls, tests, security boundary, and reproducible evidence in one page.

## Have a supplier-price or quotation workflow to automate?

**[Open a structured paid-pilot inquiry (GitHub)](https://github.com/diegohoyosroncal/quote-automation-proof-2026/issues/new?template=paid-pilot.yml)** — use only fictional or redacted examples. No commitment or payment occurs by submitting.

**[Request a scoped paid pilot by email](mailto:diegohoyos2024@gmail.com?subject=Paid%20Pilot%20Inquiry%20-%20Supplier%20Quotes)**

Tell us (using fictional or redacted examples; **never email secrets or customer personal information**):

- Current input format (CSV, Excel export, email, etc.) and desired output.
- Number of suppliers, approximate rows, business rules and required exception flags.
- Acceptance tests and target delivery date.

A first paid milestone can cover **CSV normalization, price/stock validation, anomaly and duplicate detection, quotation draft generation, tests and written handoff**. Exact scope, fixed price, payment arrangements, and acceptance criteria are agreed **before** implementation. No one is billed by this repository; it does not collect payments.

**Digital kits and payment availability:** The previously advertised Peru Shopify checkout is currently unavailable. Do not treat that link as an active payment route or rely on the expired October 2026 promotion. For a downloadable kit or a custom paid pilot, use the [email inquiry](mailto:diegohoyos2024@gmail.com?subject=Paid%20Pilot%20Inquiry%20-%20Supplier%20Quotes) above; scope, delivery, a working payment method and the current price must be confirmed before any purchase. This repository does **not** process payments.

**Separate Whop listings (AR Tracker public product page checked on 7 December 2026; completed checkout, post-purchase digital delivery, and KYC+2FA payouts not independently verified):** [AR and invoice tracker (Excel) — US$11.90 listed on Whop](https://whop.com/ar-tracker/accounts-receivable-tracker-for-small-business-excel/) and [WhatsApp sales follow-up kit — US$10.90 one-time](https://whop.com/ar-tracker/products/kit-express-whatsapp-sales-collections-system-for-small-business/). These are separate products, not functionality in this technical demo. Verify the live provider checkout, delivery and fees before ordering; a listing does not prove a paid external sale.

---

## Run

```bash
python -m unittest -v test_motor.py
python motor.py --out resultados
```

Only standard Python is needed. No customer data, credentials, payment, internet, external APIs or messaging services are used.

## Deliverables

- `motor.py` — validation, duplicate `(proveedor, sku)` detection, margin floor, supplier comparison, deterministic ranking and atomic quote-draft generation
- `test_motor.py` — 17 executable tests (offline, standard library only)
- `resultados/catalogo_demo.csv`, `alertas_demo.json`, `cotizacion_demo.txt`, `registro_prueba.json` generated locally

The demonstration does **not** import real supplier lists, convert RFQ PDFs, send WhatsApp messages, run in n8n or access Google Sheets. Those integrations must be scoped separately against a buyer's approved data schema and environment. Human supplier price approval remains the buyer's own business control; this is not the owner's labor.

Built as a no-human-labor-on-the-seller-side, buyer-evaluable technical demonstration. Seller owner: Diego Hoyos, Lima, Peru.
