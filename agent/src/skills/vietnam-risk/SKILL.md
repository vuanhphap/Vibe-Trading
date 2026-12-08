---
name: vietnam-risk
description: "Vietnamese banking, corporate and macro risk research with evidence-linked accounting metrics."
category: analysis
---

# Nghiên cứu tài chính và rủi ro Việt Nam

Use for Vietnamese public company / bank research. Answer in Vietnamese unless asked otherwise. First identify exact legal entity/ticker, reporting perimeter and periods. Use vietnam_research_sources and web research, prioritizing issuer filings, HOSE/HNX, NHNN and official disclosures. Do not fabricate figures. For each input capture document URL, actual publication date, page/section and the same reporting perimeter. Use full-year or comparable year-on-year periods; convert VND, thousands, billions to million VND before tool submission. Do not use sample data as observed facts.

Call vietnam_risk_screen with a case like this (illustrative, not actual evidence):

```json
{"schema_version":"vn-risk/v1","subject":"Example","kind":"bank","scope":"Consolidated","demo":true,"data_as_of":"2026-04-01","sources":[{"id":"s1","title":"Synthetic financials","url":"https://example.invalid/demo","published":"2026-03-31"}],"periods":[{"start":"2025-01-01","end":"2025-12-31","facts":[{"metric":"gross_loans","value":"100000","unit":"million_vnd","source_id":"s1","section":"Notes 8"},{"metric":"npl","value":"4000","unit":"million_vnd","source_id":"s1","section":"Notes 8"}]}],"relations":[]}
```

Company input metrics: assets, liabilities, equity, current_assets, current_liabilities, revenue, profit, operating_cashflow, interest_expense, ebit, receivables, inventory. Bank inputs: assets, liabilities, equity, profit, gross_loans, npl (groups 3–5), loan_loss_reserves (same loan scope), customer_deposits, group2_loans, related_party_loans. Omit unavailable metrics. Do not substitute gross debt for liabilities or mix scopes/periods. Amounts in million_vnd, decimal strings preferred. Relationship records require from, to, type, status (reported or hypothesis), source_id, section. A common name is not evidence of ownership, and reported does not mean independently verified.

Report separately: verified source facts, derived calculations, screening signals, evidence references, missing data, alternative explanations, checks for a human. The tool's thresholds are provisional heuristics, not official regulatory limits, PD or credit grades. Never present the gross loan/deposit proxy as regulatory LDR; no CAR/LCR/NSFR without full applicable components and authoritative methodology.

Call vietnam_macro_annual for annual WDI indicators. For macro, distinguish observation dates, publication dates and retrieval dates, annual World Bank indicators versus NHNN daily FX and interbank series. Check most recent data and revisions; do not interpolate missing observations as zero.

Use the existing financial research artifact tool to save the report and source links when asked. Never connect broker or perform orders for this workflow. Do not upload bank customer/counterparty internal records to a public repo or an external LLM without separate lawful approval.
