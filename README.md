# Replication & Data Repository: *Measuring the Unmeasured* (U.S. Nuclear Decommissioning Finance, 2017–2026)

This repository contains the complete data-acquisition pipeline, 100% population census parsers, double-entry reconciliation audits, correlated Monte Carlo and activation-product decay simulations, U.S. Treasury Judgment Fund docket audit, 300-DPI figure generator, academic working paper, and technical public comment for NRC Dockets `NRC-2025-1138` and `NRC-2026-4588`.

---

## 1. Environment & Quick Reproduction

Requires **Python 3.12+** (managed via `uv`). All processed datasets and raw federal JSON/CSV files are stored locally on disk so the entire econometric, simulation, audit, and plotting pipeline runs deterministically (`seed = 42`) offline in ~20 seconds:

```powershell
# From project root:
.\.venv\Scripts\python.exe scripts\parse_secy_tables.py
.\.venv\Scripts\python.exe scripts\parse_nureg1307.py
.\.venv\Scripts\python.exe scripts\parse_5082_panel.py
.\.venv\Scripts\python.exe scripts\audit_panel.py
.\.venv\Scripts\python.exe scripts\analyze_pillar1_empirical.py
.\.venv\Scripts\python.exe scripts\analyze_pillar2_stochastic.py
.\.venv\Scripts\python.exe scripts\analyze_pillar3_judgment_fund.py
.\.venv\Scripts\python.exe scripts\generate_figures.py
```

To re-fetch raw federal records from scratch, place a free NRC ADAMS Public Search API subscription key (`NRC_ADAMS_API_KEY=...`) in `.env` and run `scripts\fetch_judgment_fund.py`, `scripts\fetch_secy_and_nureg.py`, and `scripts\fetch_5082_filings.py`.

---

## 2. Directory Structure & Data Dictionary

- `data/raw/`
  - `treasury/doe_judgment_fund_all.csv`: All 756 U.S. Department of Energy payment records from the U.S. Treasury Fiscal Data API (`jfics_congress_report`, Oct 2008 – Sept 15, 2026; $13.988B gross).
  - `secy/{2017,2019,2021,2023,2025}/`: Complete JSON full-text packages for `SECY-18-0078`, `SECY-20-0001`, `SECY-21-0108`, `SECY-23-0103`, and `SECY-26-0017` (`ML26013A020`–`ML26013A022`).
  - `nureg/ML25037A226.json`: Full text of `NUREG-1307, Revision 20` (Feb 2025).
  - `filings_5082/` & `pdfs_5082/`: 120+ primary `10 CFR 50.82(a)(8)(v)–(vii)` annual status filings (2018–2026), including the 6 EnergySolutions embedded-image PDFs (`ML24080A070.pdf`, `ML25211A291.pdf`, `ML26085A231.pdf`, `ML24092A001.pdf`, `ML25090A214.pdf`, `ML26090A336.pdf`).
- `data/processed/`
  - `secy_operating_panel.csv` (480 rows) & `secy_decommissioning_panel.csv` (110 rows): Clean biennial NRC DFS tables across 2017–2025.
  - `decom_5082_latest_2025ye.csv` (20 sites): 100% census of all 19 commercial power reactors in `SECY-26-0017` Table 2 plus `Zion 1-2 ISFSI` as of 12/31/2025 (`dtf_balance_m`, `sf_trust_balance_m`, `total_trust_balance_m`, `remaining_rad_m`, `remaining_sf_m`, `remaining_sr_m`, `remaining_total_m`, `rad_funding_ratio`, `allin_funding_ratio`).
  - `decom_5082_dce_revisions.csv` (77 rows): Multi-year remaining DCE and trust-balance trajectories across all five operator groups.
  - `decom_5082_annual_spend.csv` (75 rows): Realized annual expenditures by cost category.
  - `decom_5082_variance_pairs.csv` (51 rows): Prior-year forecast vs. actual annual expenditure pairs across 13 plants and 5 operator groups.
  - `decom_5082_completed_benchmarks.csv` (10 sites): Completed and active DECON physical dismantlement cost intensity (`$k / MW_th`, excluding spent fuel).
  - `audit_reconciliation_2024ye.csv` (19/19 commercial units): Exact 0.00% balance reconciliation against `SECY-26-0017` Table 2 proving undisclosed denominator heterogeneity (`15 RAD-ONLY`, `1 RAD+SR`, `3 ALL-IN`).
  - `reactor_risk_scores.csv` (20 sites) & `decay_physics_curve.csv` (61 years): 50,000-path correlated Monte Carlo solvency outputs and `Co-60 / Fe-55 / Ni-63` decay trajectories.
  - `doe_snf_judgment_fund_clean.csv` (473 awards): Docket-verified commercial Spent Nuclear Fuel express-contract awards ($11.341B through FY2025; $11.968B through Sept 15, 2026).
- `outputs/`
  - `working_paper.md`: Complete academic working paper.
  - `nrc_public_comment_docket_2025_1138.md`: Non-partisan technical public comment formatted for submission to NRC Dockets `NRC-2025-1138` (RIN `3150-AL45`) and `NRC-2026-4588` (`NUREG-1307 Rev. 21`).
  - `pillar1_summary.json`, `pillar2_summary.json`, `pillar2_sensitivity.csv`, `decay_sensitivity_grid.csv`, `pillar3_summary.json`, `audit_summary.json`: Machine-readable empirical and sensitivity outputs.
  - `figures/fig1...fig6.png`: Six 300-DPI publication figures.
