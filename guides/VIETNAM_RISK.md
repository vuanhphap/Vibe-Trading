# Vietnam Financial & Risk Intelligence — phase 1

## Product scope

A research-only extension to the fork, not a standalone demo or trading product.
The existing FastAPI, React, tool discovery, authentication and financial research
artifact infrastructure remain intact. Original MIT license and attribution remain.
No changes to brokers, order gates, execution, strategy runner or permissions.

**What is implemented:** bilingual upstream navigation, Vietnamese workspace
at /vietnam-risk, authenticated endpoints, guided form and normalized JSON dossiers, exact-decimal
screening, evidence per metric, missing-data state, relation hypotheses, report
download, reproducibility hash, two explicitly synthetic fixtures and real annual
World Bank WDI retrieval. The existing agent can use vietnam_risk_screen and
vietnam_research_sources and vietnam_macro_annual with the vietnam-risk skill. Report export is local;
the existing research-artifact workflow can save and version a report separately.

## Reviewed architecture

The fork starts at 9aeed407cff2bce20b30c926843d79d447716eb6, Vibe-Trading 0.1.20.
Review covered the repository contributor/security guides, Docker and Compose
runtime, Python package, frontend router and navigation, FastAPI assembler and
auth patterns, financial-rigor tool, research-artifact evidence model, skill
loader and tool discovery. This is a targeted architecture review, not a complete
security audit of the 3,597-file upstream repository. The upstream app can
execute LLM-generated code; do not expose it to confidential banking records.
The new analysis is pure computation without broker/model access.

## Run and test

Use upstream setup instructions, Python 3.11+, Node 22.22+ and configured model
provider if using chat. Start the standard upstream app locally and open
http://localhost:8899/vietnam-risk. In the web UI choose a bank or company sample,
select Analyze, inspect evidence, export Markdown. The macro tab fetches annual
WDI indicators on demand without credentials. Do not set any broker credentials.

Targeted validation (no model or broker required):
```sh
PYTHONPATH=agent python -m unittest discover -s agent/tests -p test_vietnam_risk.py -v
cd frontend
npm ci --ignore-scripts
npm run build
npm run test:run -- src/components/layout/__tests__/Navigation.test.tsx
```

## Data contract

Schema: vn-risk/v1. Import the JSON template from the web UI. All monetary values
must be in **million VND**; decimal strings preserve the supplied precision.
Numbers use one reporting scope for every period. Each source includes id, title,
HTTPS URL and publication date; every metric and relationship points to that
source and a specific section. The tool validates timestamps and structure, not
the truth of a source claim. Unavailable amount must be omitted, not zero.
Dates must be ISO, periods cannot end after data_as_of, and no source dated after
data_as_of is accepted. Report conclusions preserve the analysis version and
canonical input hash. The values and entity names in samples are fictional.
No dossier is persisted by the new endpoints. Exported reports may contain
sensitive information; handle them according to authorized policy.

Bank screening: NPL, group 2, coverage, gross loans over customer deposits
(**proxy only, not statutory LDR**), related-party loans, equity and growth.
Nonfinancial company: current ratio, liabilities/assets, CFO/profit,
negative CFO, interest coverage and receivables versus revenue growth.
All thresholds are **provisional research heuristics**, not regulatory limits,
ratings, lending decisions or proof of fraud. Assets and loan populations must be
comparable. Same-duration year-on-year growth is calculated only when comparable.
The engine does not assume unknown facts are zero or silently label missing
information as low risk. The report is not a substitute for a human review.

## Data source feasibility (reviewed 2026-12-08)

| Source | Intended use | Phase 1 status |
|---|---|---|
| https://data.sbv.gov.vn/ | NHNN center FX, interbank rates, monetary aggregates, credit | Catalog indicates CSV/JSON; dataset endpoints, units, vintages and licenses still need verification |
| https://www.hsx.vn/ | Listed company disclosures | Manual source link; issuer filing retrieval/parser pending |
| https://cbonds.hnx.vn/ | Bond issuance, maturity and disclosures | Manual source link; some full disclosures require account and terms; no bypass |
| https://data.worldbank.org/country/vn | Annual macro context | Four public API indicators implemented and live-smoke-tested; latest observation years differ |
| https://dangkykinhdoanh.gov.vn/ | Business registration | Manual source link; beneficial ownership must not be inferred from shared names |

World Bank endpoint is hardcoded by indicator and country with bounded response,
timeout, no redirect, partial failure isolation and explicit source provenance.
Annual official average exchange rate is not the central rate or a real-time quote.
No live daily NHNN values or fictitious macro tickers are shown. Do not scrape any
data provider in violation of terms, and assess redistribution rights before resale.

## Roadmap / gates to production

1. Validate the primary source endpoints and licensing, build adapters for exact
   daily NHNN FX, ON/1W/1M interbank, OMO and liquidity if published. Store raw
   snapshots and revisions; handle duplicates, missing days and schema changes.
2. Download/public filing pipeline, PDF tables/OCR with page references, compare
   consolidated/separate statements, audit/review status, amended filings, period
   duration, scale and currency. Build reviewed golden dataset with actual issuers.
3. Implement a typed entity graph (stable registry IDs, evidence per edge,
   effective dates, verified vs hypothesis). Resolve names with identifiers; do
   not make automated beneficial ownership or wrongdoing conclusions.
4. Calibrate risk rules by industry and reporting type, add peer comparisons,
   historical charts and tests for false signals; distinguish supervisory ratios
   from proxies. Verify each regulatory definition and effective date before using.
5. Build recurring watchlists, event deduplication, alert delivery and research
   history on the existing scheduler and artifact store.
6. Deployment: Railway or local Docker; separate environments, authentication,
   tenant-level authorization, quotas, encrypted secret store, monitoring,
   backup/restore and vulnerability review. Supabase/Postgres only when a tenant
   isolation design is validated. Never put actual internal bank/examination data
   in this public fork. No public deployment or live trades in phase 1.
7. Acceptance: independent financial analyst reconciliation of source values,
   missing/stale-feed checks, security review, integration/E2E and performance
   testing. Only then promote from prototype / alpha to production.

Rollback: revert the phase-1 commit or do not merge the feature branch.
