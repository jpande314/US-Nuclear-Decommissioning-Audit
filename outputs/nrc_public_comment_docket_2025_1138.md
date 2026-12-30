# Technical Regulatory Submission to the U.S. Nuclear Regulatory Commission

**To:** Office of the Secretary and Office of Nuclear Material Safety and Safeguards (NMSS), U.S. Nuclear Regulatory Commission, Washington, DC 20555-0001  
**Re:** Supplemental Technical Comment — *Regulatory Enhancements for Reactor Licensing, Decommissioning, and Operational Oversight* (**Docket ID `NRC-2025-1138`**, **RIN `3150-AL45`**, `91 FR 60702`); *Draft NUREG-1307, Revision 21* (**Docket ID `NRC-2026-4588`**, `91 FR 66742`); and Staff Preparation of the **2027 Biennial Decommissioning Funding Status (`SECY`) Report**  
**Date:** December 30, 2026  

> **Procedural Filing Note:** Because the initial public comment periods for `91 FR 60702` (closed November 9, 2026) and `91 FR 66742` (closed November 23, 2026) recently concluded, this empirical technical memorandum is respectfully submitted under the Commission's standard Federal Register provision considering late-filed technical comments *"if it is practical to do so"* during final-rule and final-NUREG drafting, as well as directly to NMSS Financial Assessment Branch staff preparing the 2027 Biennial Decommissioning Funding Status Commission paper (`10 CFR 50.75(f)` / `10 CFR 50.82(a)(8)`).

---

## Executive Summary

As the Commission streamlines reactor decommissioning and operational oversight under `RIN 3150-AL45` and updates `NUREG-1307, Revision 21`, high-integrity financial data reduce administrative burden for licensees and staff alike while safeguarding the $96+ billion held across U.S. Nuclear Decommissioning Trust (NDT) funds.

We recently completed a **100% population census audit** of all **19 commercial power reactors** reported in `SECY-26-0017` Enclosure 2 (`ML26013A021`, data as of December 31, 2024), cross-reconciling every unit against its primary annual `10 CFR 50.82(a)(8)(v)–(vii)` filings through March 2026 (`20` commercial sites including the post-partial-site-release `Zion 1–2 ISFSI`), alongside **480** biennial operating-reactor filings (`SECY-18-0078` through `SECY-26-0017`) and **756** U.S. Treasury Judgment Fund Department of Energy (DOE) payment records (2008–2026).

Our empirical findings confirm that private license-transfer `DECON` specialists and utility operators alike achieve strong physical execution—often accelerating site release by 30 to 42 years at lower physical dismantlement cost per thermal megawatt than utility-managed teardowns. However, our audit uncovered **four concrete, verifiable measurement and mathematical blind spots** in current NRC reporting tables, PDF filing formats, `10 CFR 50.75(c)` formula baselines, and deterministic 2.0% solvency tests. Below, we summarize the exact ADAMS-verified evidence and propose four low-burden, non-partisan technical improvements.

---

## 1. Standardize Mixed-Denominator Reporting in Biennial `SECY` Decommissioning Tables

### Empirical Finding (`0.00%` Balance Error, Mixed Cost Denominators)
Cross-reconciling all 19 commercial power reactors in `SECY-26-0017` Enclosure 2 (Table 2, *"2025 Decommissioning Funding Status Report for Power Reactor Licensees in Decommissioning"*) against their underlying 2025 `10 CFR 50.82(a)(8)` filings confirms **0.00% trust-balance discrepancy** across all 19 plants, but reveals severe undisclosed denominator heterogeneity in Column 5 (*"Estimated Remaining Cost to Complete Radiological Decommissioning"*):

- **15 of 19 units** (`Oyster Creek`, `Pilgrim`, `Indian Point 1–3`, `Palisades`, `Kewaunee`, `Three Mile Island 2`, `Crystal River 3`, `Vermont Yankee`, `Millstone 1`, `Duane Arnold`, `Dresden 1`, `Peach Bottom 1`, and `Three Mile Island 1`) are reported on a **strictly radiological-only** basis.
- **1 of 19 units** (`Fort Calhoun`, `ML25071A078`) is reported on a **radiological-plus-site-restoration** basis ($123.68M = $112.15M LTE + $11.53M site restoration, omitting $322.57M in spent-fuel management).
- **3 of 19 units** (`San Onofre Units 1, 2, and 3`, `ML25091A067`) are reported on an **all-in** basis ($229.5M, $1,248.0M, and $1,502.9M—combining radiological license termination, spent fuel, ISFSI D&D, and site restoration, whereas radiological-only remaining costs were $36.5M, $273.7M, and $267.3M).

Because licensees with `10 CFR 50.82(a)(8)(i)(A)` exemptions withdraw spent-fuel and site-restoration outlays from the *same* commingled trust balance reported in Column 4, omitting **$3.13 billion** in concurrent non-radiological obligations at year-end 2024 ($5.76 billion across 20 sites at year-end 2025) distorts cross-fleet comparisons. At December 31, 2025, **18 of 20 commercial sites** show >= 100% radiological-only trust coverage, yet **10 of those 18 sites flip below 100% coverage on a uniform all-in unescalated basis**—even after crediting dedicated spent-fuel sub-trusts (`Kewaunee`, `TMI-2`, `Pilgrim`, `Indian Point 2`, `Indian Point 3`, `Palisades`, `Vermont Yankee`, `Fort Calhoun`, `Duane Arnold`, and `Zion 1–2 ISFSI`). Meanwhile, reporting `San Onofre Unit 2` on an all-in basis made it appear uniquely underfunded (`97.9%` in `SECY-26-0017`, despite `446.2%` radiological-only coverage).

### Recommendation 1
In future Biennial Decommissioning Funding Status `SECY` tables (beginning with the 2027 cycle), replace the single remaining-cost column in Table 2 with **three standardized columns** for every unit—*(1) Remaining Radiological License Termination (`50.82(a)(8)(v)`)*, *(2) Remaining On-Site Spent Fuel & ISFSI D&D (`50.82(a)(8)(vii)` & `72.30`, stated gross before assumed DOE litigation recovery)*, and *(3) Remaining Site Restoration (where commingled trust exemptions apply)*—paired with both **Primary Radiological DTF** and **Dedicated Spent-Fuel Sub-Trust** balances, plus explicit **Radiological-Only** and **All-In Commingled** funding ratios.

---

## 2. Adopt a Lightweight Machine-Readable `10 CFR 50.82(a)(8)` Filing Schema

### Empirical Finding (Verifiable Filing Errors and Image-Table Opacity)
Current `10 CFR 50.82(a)(8)(v)–(vii)` filings arrive as unstandardized PDFs ranging from prose paragraphs to rasterized image tables that block automated NRC staff validation and ADAMS full-text indexing:

1. **Rasterized Non-Searchable Tables:** Six consecutive annual status reports for `Kewaunee` (`ML24080A070`, `ML25211A291`, `ML26085A231`) and `Three Mile Island Unit 2` (`ML24092A001`, `ML25090A214`, `ML26090A336`) embed Table 1 and Table 2 as bitmap images, leaving zero machine-indexed financial figures in ADAMS.
2. **Sign-Inversion Prose Error (`ML26089A362`):** In Vermont Yankee's March 30, 2026 report (Attachment 1, p. 3, Notes 2–3), narrative text states that 2025 incurred spending ($43.831M) *"was less than that forecasted $35.350 million"*, whereas the variance table on the same page reports that actual spending **exceeded** forecast by **+$8.481M (+24.0%)**.
3. **Column-Shift Error (`ML26083A301`):** In Duane Arnold's March 2026 report (Attachment A, Note 1), the licensee self-disclosed that its prior-year 2025 report (`ML25084A051`) inadvertently shifted the estimated cost row by one column across categories.
4. **Unstandardized DOE Netting (`ML25090A214` vs. `ML26090A336`):** Some filings net assumed future DOE litigation awards against remaining spent-fuel liabilities (producing a negative `-$8.4M` spent-fuel cost at TMI-2 in 2025), while others report gross cash calls.

### Recommendation 2
Consistent with Executive Order 14300 burden-reduction principles in `NRC-2025-1138`, provide licensees an optional-then-standard **20-field JSON/CSV/XML electronic schedule** (mirroring FERC Form 1 / SEC XBRL practice) for annual `50.75(f)` and `50.82(a)(8)` submissions. Automated arithmetic validation (`Rad + SF + SR = Total`; `Variance = Actual - Forecast`; explicit separate fields for *Gross Remaining SF Cost* vs. *Assumed DOE Recovery*) eliminates transcription errors for licensees and saves hundreds of staff review hours per biennial cycle.

---

## 3. Address the `2.012x` Gap Between the 1986 `10 CFR 50.75(c)` Formula and Engineering SSCEs

### Empirical Finding (`$54.5 Billion` Unmeasured Operating-Fleet Cost Gap)
Across all five biennial operating DFS reports (`2017–2025`, N = 480 unit-reports, 22 operating SSCE observations), engineering site-specific radiological cost estimates exceed same-year median `10 CFR 50.75(c)` formula minimums by a **median factor of 2.012x** (IQR: `1.544x–2.298x`). In `SECY-26-0017` Enclosure 1 (`ML26013A022`), co-located twin 2,900 MWt PWRs illustrate this gap directly: **Beaver Valley Unit 1** (reporting an SSCE) requires **$920.97 million** (`39.1%` current funding coverage), whereas twin **Beaver Valley Unit 2** (reporting the 1986 formula escalated via `NUREG-1307`) requires only **$550.17 million**—a **+67.4% ($370.8M)** divergence at the exact same site. Across the 91 operating units relying on the formula in 2025 ($53.86B aggregate formula minimum), a `2.012x` site-specific reality implies **$54.51 billion in unmeasured radiological decommissioning cost**.

### Recommendation 3 (`NRC-2026-4588` / `NRC-2025-1138`)
While `NUREG-1307, Revision 21` updates unit LLRW burial factors (`B_x`), escalating a 1986 reference plant scope (`0.65 L_x + 0.13 E_x + 0.22 B_x`) no longer captures modern radiological characterization, segmentation, GTCC/ISFSI interface, and security requirements. The Commission should:
1. Publish an informational **SSCE-to-Formula Benchmark Ratio** in `NUREG-1307` and biennial `SECY` reports so state Public Utility Commissions (PUCs) have transparent visibility into modern D&D scope decades before permanent shutdown; and
2. Evaluate requiring **decennial (10-year) engineering SSCE updates** for operating reactors entering license renewal (`60-to-80-year` operations), rather than waiting until 5 years before shutdown (`10 CFR 50.75(f)(3)`), when little ratepayer collection horizon remains to cure a 40%–50% shortfall.

---

## 4. Incorporate Correlated Cost-and-Return Stress Testing for Commingled Exemption Trusts

### Empirical Finding (Synchronized Industry Shocks and Mid-Project Liquidity Dips)
Under `10 CFR 50.75(e)(1)`, deterministic 2.0% real-return compounding passes **20 of 20 (100%)** commercial decommissioning sites in our 2025YE census—even when a licensee's own deterministic cash-flow table goes temporarily negative mid-project (e.g., `Three Mile Island Unit 2`, `ML24092A001` Table 2, projecting `-$0.8M` in 2053, `-$5.2M` in 2054, and `-$2.0M` in 2055 prior to assumed 2056 DOE recovery).

Empirically, our cross-operator audit of N = 49 active variance pairs (2021–2025) demonstrates two facts critical to regulatory design:
- **Annual spend volatility is structural, not firm-specific:** Active DECON annual forecast error standard deviations span `17%–35%` across all four active DECON operator groups (`Holtec`, `EnergySolutions`, `NorthStar`, and municipal `Fort Calhoun`), with no statistically significant difference across operator models (Kruskal-Wallis H = 2.21, p = 0.530).
- **Cost shocks are strongly synchronized across sites (`r = +0.778`):** Pairwise annual forecast-error correlation across multi-year active teardowns averages **r = +0.778**, and in **2025, 80.0% (8 of 10) of active U.S. DECON sites across all four operators simultaneously overspent prior-year budgets** (+24.6% mean overrun) amid craft-labor and waste-disposal inflation. Simultaneously, during the 2022 market drawdown (`SECY-21-0108` -> `SECY-23-0103`), **71 of 92** operating trusts declined nominally (~15%–20% in real terms), and multi-year DOE Judgment Fund reimbursement lags ($729.5M/yr industry steady state; ~$1.46B revolving 2-year receivable float, including $98.4M unreimbursed at Holtec and $16.8M at Constellation SAFSTOR at 2025YE) create real working-capital drawdowns.

In a 50,000-path Monte Carlo test calibrated to these empirical parameters (rho = 0.778, which inflates multi-year cost standard deviation **2.84x** vs. rho = 0), seven sites that pass NRC's deterministic 2% check exhibit **>20% mid-project trust-depletion probability** even assuming 85% lagged DOE spent-fuel recovery. Furthermore, first-principles Co-60 (half-life 5.27 yr) decay modeling confirms that 94.0% of structural gamma-dose reduction is exhausted by **Year 30**, with Years 30–60 yielding `<1%` additional radiological cost reduction against $180M–$450M in fixed SAFSTOR holding O&M.

### Recommendation 4
When reviewing commingled trust exemptions (`10 CFR 50.82(a)(8)(i)(A)`) or license transfers, supplement the deterministic 2% terminal balance check with:
1. **Strict Non-Negativity in Every Intermediate Year:** Require deterministic cash-flow schedules (`Table 2`) to maintain `B_t >= 0` in *every* calendar year *prior* to uncontracted/unappropriated DOE litigation recoveries (or require a parent Letter of Credit / surety bond sized to 2–3 years of projected spent-fuel working-capital float); and
2. **Standardized Correlated Risk-Adjusted Solvency Disclosure:** Publish or require a simple standardized stress test incorporating sequence-of-returns drawdown and correlated cost variance (`rho` in `0.6–0.8`) so thin-cushion commingled trusts are identified early while well-capitalized rapid `DECON` projects proceed without unnecessary regulatory friction.
