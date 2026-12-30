# Preliminary Empirical Findings: U.S. Commercial Nuclear Decommissioning (2017–2026)

Workspace copy of the verified findings report. See figures in `outputs/figures/`.

## Key Verified Metrics (Exact Script Outputs)
- **Operating Fleet (`SECY-18-0078` through `SECY-26-0017`, 480 unit-years):** Total NDT grew `$59.89B` (2017) → `$96.26B` (2025, incl. decommissioning). Median `SSCE / NRC 1986 Formula = 2.012x` across 22 SSCE observations (range `1.278x`–`3.287x`). Same-site twin: Beaver Valley 1 SSCE `$920.97M` vs. Unit 2 formula `$550.17M` (`+67.4%`). Applying `2.012x` to 2025 operating fleet (`N=94`) increases units below 100% projected at shutdown from `2` → `59` (`$13.99B` shortfall).
- **SECY-26-0017 Table 2 Defect (`audit_reconciliation_2024ye.csv`):** 0.0% exact DTF balance match across all 9 cross-reconciled units; Holtec 6 units printed **RAD-ONLY** (hiding `$1,266.0M` SF+SR at 12/31/2024), while San Onofre 1–3 printed **ALL-IN** in the same column.
- **2025YE Surplus-to-Deficit Flips (`decom_5082_latest_2025ye.csv`, 13 non-restarting units):** 5 plants flip from ≥100% rad-only to <100% all-in: Indian Point 2 (`132.8% → 89.6%`), Indian Point 3 (`123.5% → 81.0%`), Pilgrim (`240.2% → 95.5%`), Vermont Yankee (`257.6% → 30.5%` pre-DOE), Fort Calhoun (`641.8% → 88.9%`). Holtec 5 active sites drop from `151.5%` → `97.3%`; 6 sites carry `$98.4M` unreimbursed incurred costs as of 12/31/2025.
- **Fleet Correlation & EAC Drift (`pillar1_summary.json`):** Holtec 2021–2025 active annual variance pairs (`N=25`): mean absolute error `28.2%`, mean pairwise cross-site Pearson `r = +0.778` (min `+0.455`, max `+0.961`). Nominal EAC drift (2021→2025) vs ~18.8% CPI-U: OC rad `+22.1%` / total `+8.0%`; Pilgrim rad `+19.9%` / total `+11.2%`; IP3 rad `+4.4%` / total `+10.2%`; IP1 rad `+29.2%` / total `+24.0%`; IP2 rad `+32.1%` / total `+38.0%`.
- **Stochastic Risk & Decay Physics (`pillar2_summary.json`):** 50,000 Student-t paths (`df=7`). Empirical `rho = 0.778` inflates cost std `2.78x` vs `rho = 0.0`. All-in shortfall w/ 85% DOE lag: IP3 `34.2%` (`38.4%` mid-horizon), IP2 `20.6%` (`24.0%`), IP1 `19.2%` (`20.4%`), VY `17.6%` (`61.8%` mid-horizon crunch), Duane Arnold `13.5%`. Co-60/Fe-55/Ni-63 decay: `71.7%` dose drop at 10 yrs, `94.3%` at 30 yrs, `96.7%` at 60 yrs (+2.4 pp dose / +0.6 pp cost drop for yrs 30→60 vs `$300M` O&M at `$10M/yr`).
- **Treasury Judgment Fund (`pillar3_summary.json`):** 756 DOE records (`$13.988B`). 540 express-contract rows → 474 awards (`$600M` SC MOX excluded → 473 SNF awards, `$11.341B` through FY25 / `$11.968B` through Sept 2026). FY2011–25 mean `$729.5M/yr`. Recorded counsel (`$9.017B`, 382 awards): Morgan Lewis (incl. Brad Fagg) `48.4%` (`$4.361B`), Pillsbury `20.1%` (`$1.810B`). Estimated friction: `$65.7M/yr` financing drag (2-yr lag at 4.5%) + `$10.9M–$25.5M/yr` litigation overhead.

## Files & Reproducibility
- Raw inputs: `data/raw/secy/`, `data/raw/filings_5082/`, `data/raw/nureg/`, `data/raw/treasury/`
- Processed CSVs: `data/processed/`
- Scripts: `scripts/fetch_secy_and_nureg.py`, `parse_secy_tables.py`, `parse_nureg1307.py`, `fetch_5082_filings.py`, `gap_fill_5082.py`, `parse_5082_panel.py`, `audit_panel.py`, `analyze_pillar1_empirical.py`, `analyze_pillar2_stochastic.py`, `analyze_pillar3_judgment_fund.py`, `generate_figures.py`
- Figures: `outputs/figures/fig1_*.png` – `fig5_*.png`
