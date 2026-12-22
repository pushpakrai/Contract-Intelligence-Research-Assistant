# ◈ ClauseLens AI — Contract Intelligence Research Assistant

**Evidence-linked contract research, telecom invoice reconciliation and dispute reporting.**

Python · SQL (SQLite) · Claude API · Gemini API · Alteryx Designer adapter · Streamlit · Excel

ClauseLens is an interactive open-source portfolio implementation for finance and telecom analysts. It extracts structured pricing clauses from normalized contracts, detects invoice discrepancies with deterministic SQL and preserves exact source quotations. Optional AI helps locate evidence; it never modifies approved pricing or calculates recovery.

## 🚀 Key capabilities

- **Contract library:** 500 fictional contracts, including pricing, billing and service commitments with page references.
- **Reconciliation:** zero-floating-point monetary calculations, effective-date matching, vendor/service/unit/currency constraints, duplicate detection and ambiguity handling.
- **Research assistant:** offline keyword search scoped to explicitly named contract IDs; opt-in Gemini or Claude citation selection and clause extraction with verbatim source validation.
- **Evidence dashboard:** filters, audit line drill-down, CSV exports and lazy Excel evidence generation with filtered report totals.
- **Private batch ingestion:** local TXT or text PDF contracts and invoice CSV. Supported normalized clause syntax is described below.
- **Alteryx integration:** two-input Python tool adapter and CSV exchange.
- **Engineering:** test suite, non-root Docker container, health check, GitHub Actions and free-tier Render configuration.

## 🧭 Workflow

```mermaid
flowchart LR
  A[Contract pages] --> B[Deterministic extraction]
  B --> C[SQL effective rate join]
  D[Invoice CSV] --> C
  C --> E[Exception classification]
  E --> F[Evidence and Excel reports]
  A --> G[Offline search or opt-in AI]
  G --> H[Verified page quotations]
```

## 📦 Getting started

Python 3.12 is recommended.

```bash
git clone https://github.com/pushpakrai/Contract-Intelligence-Research-Assistant.git
cd Contract-Intelligence-Research-Assistant
python -m venv .venv
# Activate .venv (Windows: .venv\Scripts\Activate.ps1)
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
streamlit run dashboard.py
```

Offline mode works without credentials. Open the dashboard URL printed by Streamlit. In the sidebar select **Contract library**, **Research assistant**, or **Dispute evidence**.

## 🧠 Optional live AI

Set environment variables privately on the server or in your terminal environment. The example file is a reference; it is not loaded automatically.

| Variable | Purpose |
|---|---|
| GEMINI_API_KEY | Google Gemini API key |
| GEMINI_MODEL | Default gemini-3.5-flash-lite; use an available compatible model |
| ANTHROPIC_API_KEY | Optional Claude API key |
| CLAUDE_MODEL | Exact Claude model ID available to your account |
| ALLOW_LOCAL_UPLOADS | 1 for private local normalized document review; default 0 |

Choose Gemini or Claude and explicitly request extraction/research. The public dashboard sends selected fictional source passages to the chosen provider and limits uncached calls to 12 per running process per UTC day. The limit resets on process restart; this is not an account-wide spending control. AI can fail or return no valid evidence; offline extraction and SQL audits remain available. Verify provider billing and model availability before enabling. Never commit secrets. No real vendor data should be sent without authorization.

## 📊 Reproducible synthetic benchmark

```bash
python -m clauselens --contracts 500 --invoices 100000
```

Measured locally on the seeded 500-contract, 100,000-line fictional dataset: 24 vendors, 11,349 flagged lines, 100% synthetic label agreement, and 2.81 seconds for SQL audit processing (excluding report generation).

This writes summary.json, terms.csv, invoice_lines.csv, evidence.csv and evidence.xlsx into artifacts/. The generator injects labelled overcharges, undercharges, duplicates, expired dates and mismatched units. Accuracy is agreement with synthetic labels, not a measurement against human reviewers or live company data. Potential recoveries are candidates, not realized savings or guaranteed claims. Timing varies across machines.

## 🔍 Review classifications

| Status | Meaning |
|---|---|
| OK | Billed cents equal effective contracted cents |
| OVERBILL | Billed amount exceeds rate × quantity |
| UNDERBILL | Billed amount below rate × quantity |
| DUPLICATE | Repeated full invoice charge signature, after first row |
| NO_MATCH | No valid rate for vendor, service, unit, currency and date |
| AMBIGUOUS | Multiple matching rate terms; manual review required |

Potential recovery includes overcharge differences and duplicate billed amounts, without double-counting a duplicate as an overcharge. All flags need analyst validation. SLA clauses are extracted as text; SLA penalties, taxes, prorating, FX and tariff interpretation are outside this version.

## 📁 Private batch workflow

Normalized text contract (one unique header; pricing line per rate; form-feed separates pages in TXT):

```text
Contract: C-0001; vendor=V-01.
Pricing: service=ACCESS-0000; unit=MONTH; rate=29.50; currency=USD; effective=2025-01-01 to 2025-12-31.
Billing: Invoice monthly in arrears.
Service commitment: 99.9% monthly availability.
Renewal: Written notice 60 days before expiration.
```

Invoice CSV required fields: line_id, invoice_id, vendor, service, unit, currency, billed_date, quantity, billed_cents. Use USD integer cents and ISO dates. Text-based PDFs must preserve the same line syntax; OCR and arbitrary legal-document normalization are not supplied. AI extraction returns candidate quotes for manual normalization, not approved pricing.

```bash
python -m clauselens --contract-dir private-contracts --invoice-csv private-invoices.csv --out private-report
```

Keep input and output data outside this public repository. Private data runs locally without AI. The hosted dashboard uses only deterministic fictional records.

## ⚙️ Alteryx Designer

See [Alteryx integration](alteryx/README.md). The Python tool adapter reads two input frames, runs the same SQL engine and outputs evidence and summary tables. It requires a licensed Alteryx environment; execution in Designer is not verified here.

## 🐳 Deployment

```bash
docker build -t clauselens .
docker run --rm -p 10000:10000 clauselens
```

Render: use the Docker runtime, main branch, free instance and /_stcore/health. Free instances can sleep. No database or persistent disk is required for the fictional demo; exports are generated in memory. Do not enable private uploads on a public service.

## 🛡️ Limitations

Demo-only, not a production finance system or a legal opinion. No access to real telecom contracts, no autonomous dispute submissions, no OCR, and no claim of 12% audited spend recovery or two-hour-to-ten-minute investigation results. Real AI calls require working credentials; mock tests exercise both provider response paths. Alteryx runtime and live model accuracy need independent validation.

## 📜 License

MIT.
