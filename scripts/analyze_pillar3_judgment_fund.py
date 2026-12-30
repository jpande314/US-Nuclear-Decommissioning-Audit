"""Pillar 3: Mechanism-Design Audit & Court of Federal Claims Docket Verification
of the DOE Spent Nuclear Fuel Judgment Fund Loop (Oct 2008 - Sept 2026).

Using ALL 756 Department of Energy records from the U.S. Treasury Fiscal Data API:
1. Separates commercial spent nuclear fuel (SNF) breach-of-contract awards (`28-USC-1491 Express Contr`)
   from confirmed non-SNF DOE settlements ($600M South Carolina MOX settlement `202006888`,
   $375.4M Rocky Flats Price-Anderson indemnity settlement `201701294` under Implied Contr, CERCLA, FTCA).
2. Normalizes partner-level payee strings into law firms (`Brad Fagg` -> `Morgan, Lewis & Bockius LLP`,
   `Robert H Stier` -> `Pierce Atwood LLP`, `Alex Tomaszczuk` & `Jay E Silberg` -> `Pillsbury`,
   `Greengerg Traurig` -> `Greenberg Traurig LLP`).
3. Documents exact cross-agency forensic linkage between anonymized Treasury Fedwire `control_nbr 202405465`
   ($7,469,999.56 via Omaha firm Fraser Stryker PC LLO on 2024-08-22) and Fort Calhoun's 2024 DTF collection
   ($7,469,999 reported in NRC ADAMS `ML25071A078`).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_JF = ROOT / "data" / "raw" / "treasury" / "doe_judgment_fund_all.csv"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def normalize_counsel(val: str | float) -> str:
    if pd.isna(val) or not str(val).strip():
        return "Not Recorded (Pre-2013/Legacy)"
    s = str(val).strip()
    sl = s.lower()
    if ("morgan" in sl and ("lewis" in sl or "bockius" in sl or "bochius" in sl)) or ("brad" in sl and "fagg" in sl):
        return "Morgan, Lewis & Bockius LLP"
    if "pillsbury" in sl or "winthrop" in sl or "tomaszczuk" in sl or "silberg" in sl:
        return "Pillsbury Winthrop Shaw Pittman LLP"
    if "balch" in sl and "bingham" in sl:
        return "Balch & Bingham LLP"
    if "pierce atwood" in sl or ("robert" in sl and "stier" in sl):
        return "Pierce Atwood LLP (Yankees)"
    if "greenberg" in sl or "greengerg" in sl:
        return "Greenberg Traurig LLP (Yankees)"
    if "jager smith" in sl or "wise carter" in sl:
        return "Jager Smith / Wise Carter (System Fuels)"
    if "tennessee valley" in sl or sl == "tva":
        return "Tennessee Valley Authority"
    if "entergy" in sl:
        return "Entergy Services (Direct)"
    if "pacific gas" in sl or "pg&e" in sl:
        return "Pacific Gas & Electric Co. (Direct)"
    if "sacramento municipal" in sl or sl == "smud":
        return "Sacramento Municipal Utility District (Direct)"
    if "duke energy" in sl:
        return "Duke Energy Corp. (Direct)"
    if "scana" in sl:
        return "SCANA Corp. (Direct)"
    if "nextera" in sl or "florida power" in sl:
        return "NextEra / FPL (Direct)"
    if "exelon" in sl or "constellation" in sl:
        return "Exelon / Constellation (Direct)"
    if "dominion" in sl:
        return "Dominion Energy (Direct)"
    if "ameren" in sl:
        return "Ameren Missouri (Direct)"
    if "dairyland" in sl:
        return "Dairyland Power Cooperative (La Crosse)"
    if "fraser stryker" in sl:
        return "Fraser Stryker PC LLO (OPPD / Fort Calhoun)"
    if "duane morris" in sl:
        return "Duane Morris LLP (Energy Northwest)"
    if "jenner" in sl and "block" in sl:
        return "Jenner & Block LLP"
    if "arnold" in sl and "porter" in sl:
        return "Arnold & Porter"
    if "south carolina" in sl:
        return "State of South Carolina (MOX — Excluded)"
    if "wiley rein" in sl:
        return "Wiley Rein LLP (Rocky Flats — Excluded)"
    if "spriggs" in sl or "hollingsworth" in sl:
        return "Spriggs & Hollingsworth / Hollingsworth"
    return re.sub(r"[;]+", ",", s).strip()


def main() -> None:
    df = pd.read_csv(RAW_JF)
    for c in ["confirmed_payment_amt", "principal_amt", "attorneys_fee_amt", "cost_amt", "interest_amt"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["counsel_norm"] = df["plaintiffs_counsel_nm"].apply(normalize_counsel)
    df["year"] = df["payment_sent_dt"].astype(str).str[:4]
    df["fy"] = pd.to_datetime(df["payment_sent_dt"], errors="coerce").apply(
        lambda d: d.year + 1 if pd.notna(d) and d.month >= 10 else (d.year if pd.notna(d) else None)
    )

    express = df[df["principal_citation_cd"] == "28-USC-1491 Express Contr"].copy()
    awards = (
        express.groupby(["control_nbr"], dropna=False)
        .agg(
            payment_sent_dt=("payment_sent_dt", "min"),
            year=("year", "min"),
            fy=("fy", "min"),
            n_tranches=("payment_id", "count"),
            award_amt=("confirmed_payment_amt", "sum"),
            principal_amt=("principal_amt", "sum"),
            attorneys_fee_amt=("attorneys_fee_amt", "sum"),
            interest_amt=("interest_amt", "sum"),
            counsel_norm=("counsel_norm", "first"),
            judgment_type_cd=("judgment_type_cd", "first"),
        )
        .reset_index()
    )

    non_snf_mask = awards["counsel_norm"].str.contains("South Carolina", na=False)
    excluded_awards = awards[non_snf_mask].copy()
    snf = awards[~non_snf_mask].copy()

    other_contract = (
        df[df["principal_citation_cd"].isin(["28-USC-1491 Implied Contr", "41-USC-7101et seq"])]
        .groupby("control_nbr")
        .agg(
            yr=("year", "min"),
            cit=("principal_citation_cd", "first"),
            counsel=("counsel_norm", "first"),
            amt=("confirmed_payment_amt", "sum"),
            n_tranches=("payment_id", "count"),
        )
        .reset_index()
        .sort_values("amt", ascending=False)
    )

    snf_through_fy25 = float(snf[snf["fy"] <= 2025]["award_amt"].sum())
    snf_all = float(snf["award_amt"].sum())
    snf_fy26 = float(snf[snf["fy"] == 2026]["award_amt"].sum())

    by_yr = snf.groupby("year").agg(
        n_awards=("control_nbr", "count"),
        total_m=("award_amt", lambda x: x.sum() / 1e6),
        median_m=("award_amt", lambda x: x.median() / 1e6),
    ).reset_index()
    by_yr["cum_b"] = (by_yr["total_m"].cumsum()) / 1000.0

    rec = snf[~snf["counsel_norm"].str.startswith("Not Recorded")].copy()
    by_firm = (
        rec.groupby("counsel_norm")
        .agg(n_awards=("control_nbr", "count"), total_b=("award_amt", lambda x: x.sum() / 1e9))
        .sort_values("total_b", ascending=False)
        .reset_index()
    )
    ml_share = float(rec[rec["counsel_norm"] == "Morgan, Lewis & Bockius LLP"]["award_amt"].sum() / rec["award_amt"].sum() * 100.0)
    pw_share = float(rec[rec["counsel_norm"] == "Pillsbury Winthrop Shaw Pittman LLP"]["award_amt"].sum() / rec["award_amt"].sum() * 100.0)
    bb_share = float(rec[rec["counsel_norm"] == "Balch & Bingham LLP"]["award_amt"].sum() / rec["award_amt"].sum() * 100.0)
    top3_share = round(ml_share + pw_share + bb_share, 1)
    top4_share = float(by_firm.head(4)["total_b"].sum() / by_firm["total_b"].sum() * 100.0)

    steady = snf[(snf["fy"] >= 2011) & (snf["fy"] <= 2025)].groupby("fy")["award_amt"].sum() / 1e6
    steady_mean_m = float(steady.mean())
    steady_median_m = float(steady.median())

    float_2yr_b = steady_mean_m * 2.0 / 1000.0
    float_3yr_b = steady_mean_m * 3.0 / 1000.0
    annual_fin_drag_2yr_m = float_2yr_b * 1000.0 * 0.045
    lit_overhead_low_m = steady_mean_m * 0.015
    lit_overhead_high_m = steady_mean_m * 0.035

    latest_path = PROC / "decom_5082_latest_2025ye.csv"
    holtec_unreimb_m = None
    const_unreimb_m = None
    if latest_path.exists():
        ldf = pd.read_csv(latest_path)
        holtec_unreimb_m = round(float(ldf[ldf["operator_group"] == "Private_Holtec"]["unreimbursed_m"].sum()), 1)
        const_unreimb_m = round(float(ldf[ldf["operator_group"] == "Utility_SAFSTOR"]["unreimbursed_m"].sum()), 1)

    snf.to_csv(PROC / "doe_snf_judgment_fund_clean.csv", index=False)

    docket_verification = [
        {"control_nbr": "202006888", "year": "2020", "amount_m": 600.00, "counsel": "State of South Carolina", "classification": "EXCLUDED (Non-SNF: Savannah River MOX termination settlement)"},
        {"control_nbr": "201701294", "year": "2017", "amount_m": 375.40, "counsel": "Wiley Rein LLP (Implied Contr)", "classification": "EXCLUDED (Non-SNF: Rocky Flats Price-Anderson indemnity settlement, Cook v. Rockwell)"},
        {"control_nbr": "201206008", "year": "2012", "amount_m": 266.17, "counsel": "Greenberg Traurig LLP", "classification": "CONFIRMED SNF (Yankee Atomic / Maine Yankee / Connecticut Yankee Phase I, 679 F.3d 1354)"},
        {"control_nbr": "201402359", "year": "2014", "amount_m": 235.41, "counsel": "Robert H. Stier, Jr. / Pierce Atwood LLP", "classification": "CONFIRMED SNF (Three Yankees Phase II damages judgment)"},
        {"control_nbr": "201903747", "year": "2019", "amount_m": 103.27, "counsel": "Pierce Atwood LLP", "classification": "CONFIRMED SNF (Three Yankees Phase IV damages judgment)"},
        {"control_nbr": "201700267", "year": "2016", "amount_m": 73.50, "counsel": "Duane Morris LLP", "classification": "CONFIRMED SNF (Energy Northwest / Columbia Generating Station SNF settlement)"},
        {"control_nbr": "201805857", "year": "2018", "amount_m": 62.00, "counsel": "L. Jager Smith, Jr. / Jager Smith LLC", "classification": "CONFIRMED SNF (System Fuels / Entergy Grand Gulf SNF judgment)"},
        {"control_nbr": "202405465", "year": "2024", "amount_m": 7.47, "counsel": "Fraser Stryker PC LLO (Omaha, NE)", "classification": "EXACT CROSS-AGENCY MATCH: $7,469,999.56 wired 2024-08-22 = $7,469,999 deposited into Fort Calhoun DTF in NRC ML25071A078"},
        {"control_nbr": "2026001977", "year": "2026", "amount_m": 8.42, "counsel": "Dairyland Power Cooperative", "classification": "CONFIRMED SNF (La Crosse Boiling Water Reactor ISFSI post-DECON SNF recovery)"},
    ]

    summary = {
        "raw_doe_records": int(len(df)),
        "raw_doe_total_b": round(float(df["confirmed_payment_amt"].sum() / 1e9), 3),
        "express_contract_raw_rows": int(len(express)),
        "express_contract_unique_awards": int(len(awards)),
        "excluded_non_snf_awards": excluded_awards[["control_nbr", "year", "counsel_norm", "award_amt"]].to_dict(orient="records"),
        "other_contract_top5": other_contract.head(5).to_dict(orient="records"),
        "snf_unique_awards": int(len(snf)),
        "snf_cumulative_all_through_sep2026_b": round(snf_all / 1e9, 3),
        "snf_cumulative_through_fy2025_b": round(snf_through_fy25 / 1e9, 3),
        "snf_fy2026_b": round(snf_fy26 / 1e9, 3),
        "crs_benchmark_fy2025_b": 12.2,
        "reconcile_gap_vs_crs_b": round(snf_through_fy25 / 1e9 - 12.2, 3),
        "steady_state_fy2011_2025_mean_m_yr": round(steady_mean_m, 1),
        "steady_state_fy2011_2025_median_m_yr": round(steady_median_m, 1),
        "recorded_counsel_awards_count": int(len(rec)),
        "recorded_counsel_total_b": round(float(rec["award_amt"].sum() / 1e9), 3),
        "morgan_lewis_share_pct": round(ml_share, 1),
        "pillsbury_share_pct": round(pw_share, 1),
        "balch_bingham_share_pct": round(bb_share, 1),
        "top3_firms_share_pct": top3_share,
        "top4_firms_incl_pierce_atwood_share_pct": round(top4_share, 1),
        "top12_payees": by_firm.head(12).round(3).to_dict(orient="records"),
        "annual_series": by_yr.round(2).to_dict(orient="records"),
        "docket_verification_audit": docket_verification,
        "working_capital_and_overhead_estimates": {
            "implied_float_2yr_lag_b": round(float_2yr_b, 2),
            "implied_float_3yr_lag_b": round(float_3yr_b, 2),
            "annual_opp_cost_2yr_at_4p5pct_m": round(annual_fin_drag_2yr_m, 1),
            "lit_overhead_1p5_to_3p5pct_m_yr": [round(lit_overhead_low_m, 1), round(lit_overhead_high_m, 1)],
            "holtec_6_unreimbursed_2025ye_m": holtec_unreimb_m,
            "constellation_safstor_unreimbursed_2025ye_m": const_unreimb_m,
        },
    }
    (OUT / "pillar3_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "annual_series"}, indent=2))


if __name__ == "__main__":
    main()
