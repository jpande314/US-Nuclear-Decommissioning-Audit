"""Pillar 1: Empirical Audit of U.S. Nuclear Decommissioning (2017-2026) — Full Census Edition.

Analyses:
1A. Operating Fleet (N=480 unit-reports across 5 biennial SECYs, 2017-2025):
    NRC 1986 Formula (10 CFR 50.75(c)) vs. Site-Specific Cost Estimates (SSCE),
    Beaver Valley twin test, $27.7B unmeasured fleet gap, and 2021-2023 real market drawdown.
1B. 100% Commercial Census Reconciliation of SECY-26-0017 Table 2 (19/19 commercial power reactors)
    and 20-Site 2025YE Rad-Only vs. All-In Coverage Flip Audit.
1C. Cross-Operator Realized Spend, Forecast Errors (N=51 pairs across 5 operator groups),
    Intra-Fleet & Industry-Wide Synchronization, and Completed/Active Cost-per-MWt Benchmarks.
1D. 2021-2025 License Termination Schedule Shifts (Private Specialist Acceleration vs. Utility).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    secy_op = pd.read_csv(PROC / "secy_operating_panel.csv")
    secy_dc = pd.read_csv(PROC / "secy_decommissioning_panel.csv")
    dce = pd.read_csv(PROC / "decom_5082_dce_revisions.csv")
    spend = pd.read_csv(PROC / "decom_5082_annual_spend.csv")
    var = pd.read_csv(PROC / "decom_5082_variance_pairs.csv")
    latest = pd.read_csv(PROC / "decom_5082_latest_2025ye.csv")
    recon = pd.read_csv(PROC / "audit_reconciliation_2024ye.csv")
    bench = pd.read_csv(PROC / "decom_5082_completed_benchmarks.csv")

    results: dict = {}

    # === 1A. OPERATING FLEET AUDIT (1986 FORMULA vs SSCE) ===
    op_summary = []
    for yr, g in secy_op.groupby("report_year"):
        f_med = g[g["estimate_type"] == "NRC_Minimum"]["required_cost_usd"].median() / 1e6
        s_g = g[g["estimate_type"] == "SSCE"]
        s_med = s_g["required_cost_usd"].median() / 1e6 if len(s_g) else np.nan
        op_summary.append({
            "report_year": int(yr),
            "n_units": int(len(g)),
            "n_ssce": int(len(s_g)),
            "total_dtf_b": round(g["dtf_balance_usd"].sum() / 1e9, 2),
            "total_req_b": round(g["required_cost_usd"].sum() / 1e9, 2),
            "median_formula_m": round(f_med, 1),
            "median_ssce_m": round(s_med, 1) if not np.isnan(s_med) else None,
            "units_below_100pct_current": int((g["current_funding_ratio"] < 1.0).sum()),
            "units_below_100pct_projected": int((g["projected_funding_ratio"] < 1.0).sum()),
        })

    bv = secy_op[(secy_op["report_year"] == 2025) & (secy_op["plant_name"].str.contains("Beaver Valley"))]
    bv1 = bv[bv["plant_name"].str.contains("Unit 1")].iloc[0]
    bv2 = bv[bv["plant_name"].str.contains("Unit 2")].iloc[0]
    bv_gap_pct = (bv1["required_cost_usd"] / bv2["required_cost_usd"] - 1.0) * 100.0

    ssce_obs = secy_op[secy_op["estimate_type"] == "SSCE"].copy()
    yr_med_form = secy_op[secy_op["estimate_type"] == "NRC_Minimum"].groupby("report_year")["required_cost_usd"].median()
    ssce_obs["same_yr_formula_median"] = ssce_obs["report_year"].map(yr_med_form)
    ssce_obs["ssce_to_formula_ratio"] = ssce_obs["required_cost_usd"] / ssce_obs["same_yr_formula_median"]
    op25 = secy_op[secy_op["report_year"] == 2025]
    op25_form_units = op25[op25["estimate_type"] == "NRC_Minimum"]
    op25_form_total_b = op25_form_units["required_cost_usd"].sum() / 1e9
    med_ssce_mult = float(ssce_obs["ssce_to_formula_ratio"].median())
    implied_2025_op_gap_b = op25_form_total_b * (med_ssce_mult - 1.0)

    d21 = secy_op[secy_op["report_year"] == 2021].set_index("plant_name")["dtf_balance_usd"]
    d23 = secy_op[secy_op["report_year"] == 2023].set_index("plant_name")["dtf_balance_usd"]
    common_21_23 = d21.index.intersection(d23.index)
    pct_chg_21_23 = (d23.loc[common_21_23] / d21.loc[common_21_23] - 1.0) * 100.0

    results["pillar_1a_operating"] = {
        "by_secy_year": op_summary,
        "beaver_valley_1_ssce_m": round(bv1["required_cost_usd"] / 1e6, 2),
        "beaver_valley_2_formula_m": round(bv2["required_cost_usd"] / 1e6, 2),
        "beaver_valley_gap_pct": round(bv_gap_pct, 1),
        "beaver_valley_1_funding_ratio_pct": round(bv1["current_funding_ratio"] * 100.0, 1),
        "n_ssce_observations_2017_2025": int(len(ssce_obs)),
        "median_ssce_to_formula_ratio": round(med_ssce_mult, 3),
        "iqr_ssce_to_formula_ratio": [
            round(float(ssce_obs["ssce_to_formula_ratio"].quantile(0.25)), 3),
            round(float(ssce_obs["ssce_to_formula_ratio"].quantile(0.75)), 3),
        ],
        "min_ssce_to_formula_ratio": round(float(ssce_obs["ssce_to_formula_ratio"].min()), 3),
        "max_ssce_to_formula_ratio": round(float(ssce_obs["ssce_to_formula_ratio"].max()), 3),
        "op25_n_formula_units": int(len(op25_form_units)),
        "op25_formula_units_total_b": round(op25_form_total_b, 2),
        "implied_op25_fleet_ssce_gap_b": round(implied_2025_op_gap_b, 2),
        "drawdown_2021_to_2023_median_pct": round(float(pct_chg_21_23.median()), 2),
        "drawdown_2021_to_2023_p10_pct": round(float(pct_chg_21_23.quantile(0.10)), 2),
        "drawdown_2021_to_2023_n_units": int(len(common_21_23)),
        "drawdown_2021_to_2023_n_negative": int((pct_chg_21_23 < 0).sum()),
    }

    # === 1B. 100% COMMERCIAL CENSUS RECONCILIATION & HEADLINE ILLUSION ===
    l25 = latest.copy()
    l25["flip_surplus_to_deficit"] = (l25["rad_funding_ratio"] >= 1.0) & (l25["allin_funding_ratio"] < 1.0)
    l25_secy19 = l25[l25["plant"] != "Zion 1-2 ISFSI"].copy()
    l25_nonrestart = l25[~l25["strategy"].str.contains("Restart", na=False)].copy()

    omitted_2024ye_m = float((recon[recon["secy_reporting_basis"] != "ALL-IN (Rad+SF+SR)"]["5082_tot_m"] - recon[recon["secy_reporting_basis"] != "ALL-IN (Rad+SF+SR)"]["secy_col5_m"]).sum())
    non_rad_2025ye_all20_b = float((l25["remaining_total_m"] - l25["remaining_rad_m"]).sum() / 1000.0)

    # Group-level 2025YE aggregates
    grp_2025 = []
    for grp, g in l25.groupby("operator_group"):
        grp_2025.append({
            "operator_group": grp,
            "n_sites": int(len(g)),
            "dtf_plus_sf_trust_m": round(float(g["total_trust_balance_m"].sum()), 1),
            "rem_rad_m": round(float(g["remaining_rad_m"].sum()), 1),
            "rem_sf_m": round(float(g["remaining_sf_m"].sum()), 1),
            "rem_sr_m": round(float(g["remaining_sr_m"].sum()), 1),
            "rem_total_m": round(float(g["remaining_total_m"].sum()), 1),
            "agg_rad_ratio_pct": round(float(g["dtf_balance_m"].sum() / g["remaining_rad_m"].sum() * 100.0), 1),
            "agg_allin_ratio_pct": round(float(g["total_trust_balance_m"].sum() / g["remaining_total_m"].sum() * 100.0), 1),
            "n_flipped": int(g["flip_surplus_to_deficit"].sum()),
        })

    results["pillar_1b_headline_illusion"] = {
        "secy_2024ye_commercial_census_reconciled": f"{len(recon)} of 19 (100.0%)",
        "secy_2024ye_basis_counts": recon["secy_reporting_basis"].value_counts().to_dict(),
        "secy_2024ye_omitted_nonrad_obligations_m": round(omitted_2024ye_m, 1),
        "n_sites_2025ye_total": int(len(l25)),
        "n_secy19_2025ye": int(len(l25_secy19)),
        "n_surplus_rad_only_all20": int((l25["rad_funding_ratio"] >= 1.0).sum()),
        "n_surplus_allin_all20": int((l25["allin_funding_ratio"] >= 1.0).sum()),
        "n_below_100_allin_all20": int((l25["allin_funding_ratio"] < 1.0).sum()),
        "n_flipped_all20": int(l25["flip_surplus_to_deficit"].sum()),
        "flipped_sites_all20": l25[l25["flip_surplus_to_deficit"]]["plant"].tolist(),
        "n_flipped_secy19": int(l25_secy19["flip_surplus_to_deficit"].sum()),
        "n_flipped_active_nonrestart": int(l25_nonrestart["flip_surplus_to_deficit"].sum()),
        "flipped_active_nonrestart": l25_nonrestart[l25_nonrestart["flip_surplus_to_deficit"]]["plant"].tolist(),
        "total_non_rad_remaining_2025ye_b": round(non_rad_2025ye_all20_b, 3),
        "holtec_6_unreimbursed_2025ye_m": round(float(l25[l25["operator_group"] == "Private_Holtec"]["unreimbursed_m"].sum()), 1),
        "by_operator_group_2025ye": grp_2025,
    }

    # === 1C. CROSS-OPERATOR VARIANCE, SYNCHRONIZATION & COST/MWT BENCHMARKS ===
    # Exclude Palisades 2024-2025 restart pause from active variance econometrics
    v_act = var[~((var["plant"] == "Palisades") & (var["spend_year"] >= 2024))].copy()
    rng = np.random.default_rng(42)

    op_var_stats = []
    for grp, g in v_act.groupby("operator_group"):
        arr = g["total_err_pct"].dropna().values
        boots = [rng.choice(arr, size=len(arr), replace=True).mean() for _ in range(10000)]
        op_var_stats.append({
            "operator_group": grp,
            "n_pairs": int(len(arr)),
            "n_plants": int(g["plant"].nunique()),
            "mean_err_pct": round(float(arr.mean()), 2),
            "median_err_pct": round(float(np.median(arr)), 2),
            "std_err_pct": round(float(arr.std(ddof=1)) if len(arr) > 1 else 0.0, 2),
            "mad_abs_err_pct": round(float(np.abs(arr).mean()), 2),
            "boot_95ci_pct": [round(float(np.percentile(boots, 2.5)), 2), round(float(np.percentile(boots, 97.5)), 2)],
            "sum_est_m": round(float(g["est_total_m"].sum()), 2),
            "sum_act_m": round(float(g["act_total_m"].sum()), 2),
            "dollar_weighted_err_pct": round(float((g["act_total_m"].sum() / g["est_total_m"].sum() - 1.0) * 100.0), 2),
        })

    # Non-parametric test: Active DECON (all 4 DECON operator groups) vs Utility SAFSTOR
    decon_errs = v_act[v_act["operator_group"] != "Utility_SAFSTOR"]["total_err_pct"].dropna().values
    safstor_errs = v_act[v_act["operator_group"] == "Utility_SAFSTOR"]["total_err_pct"].dropna().values
    mw_u, mw_p = stats.mannwhitneyu(decon_errs, safstor_errs, alternative="two-sided")

    # Kruskal-Wallis across the 4 active DECON operator groups
    decon_groups = [
        g["total_err_pct"].dropna().values
        for _, g in v_act[v_act["operator_group"] != "Utility_SAFSTOR"].groupby("operator_group")
    ]
    kw_h, kw_p = stats.kruskal(*decon_groups)

    # Intra-Holtec cross-site correlation (5 sites with >=4 years: OC, Pil, IP1, IP2, IP3)
    v_h = v_act[v_act["operator_group"] == "Private_Holtec"].copy()
    piv_h = v_h.pivot_table(index="spend_year", columns="plant", values="total_err_pct")
    active_h_cols = [c for c in piv_h.columns if piv_h[c].notna().sum() >= 4]
    corr_h = piv_h[active_h_cols].corr()
    iu = np.triu_indices_from(corr_h.values, k=1)
    pair_corrs_h = corr_h.values[iu][~np.isnan(corr_h.values[iu])]

    # Cross-operator annual aggregate DECON spend error by calendar year (2021-2025)
    v_decon = v_act[v_act["operator_group"] != "Utility_SAFSTOR"].copy()
    yr_decon = v_decon.groupby("spend_year").agg(
        n_sites=("plant", "count"),
        n_operators=("operator_group", "nunique"),
        mean_site_err_pct=("total_err_pct", "mean"),
        median_site_err_pct=("total_err_pct", "median"),
        pct_sites_over_budget=("total_err_pct", lambda s: float((s > 0).mean() * 100.0)),
        sum_est_m=("est_total_m", "sum"),
        sum_act_m=("act_total_m", "sum"),
    ).reset_index()
    yr_decon["agg_dollar_err_pct"] = (yr_decon["sum_act_m"] / yr_decon["sum_est_m"] - 1.0) * 100.0

    # Multi-year EAC drift (Holtec 2021-2025 + Kewaunee 2023-2025 + Fort Calhoun 2021-2025 + CR3/VY 2020-2025)
    eac_rows = []
    for plant in ["Oyster Creek", "Pilgrim", "Indian Point 1", "Indian Point 2", "Indian Point 3", "Kewaunee", "Fort Calhoun", "Crystal River 3", "Vermont Yankee"]:
        g_d = dce[dce["plant"] == plant].sort_values("as_of_year")
        g_s = spend[spend["plant"] == plant]
        if len(g_d) < 2:
            continue
        for _, r in g_d.iterrows():
            cum_tot = g_s[g_s["spend_year"] <= r["as_of_year"]]["total_m"].sum()
            eac_rows.append({
                "plant": plant,
                "operator_group": r["operator_group"],
                "as_of_year": int(r["as_of_year"]),
                "cum_spend_in_panel_m": round(float(cum_tot), 2),
                "rem_tot_m": round(float(r["remaining_total_m"]), 2),
                "eac_panel_nominal_m": round(float(cum_tot + r["remaining_total_m"]), 2),
                "dtf_balance_m": float(r["total_trust_balance_m"]),
            })
    eac_df = pd.DataFrame(eac_rows)
    eac_df.to_csv(PROC / "multi_operator_eac_trajectories.csv", index=False)

    eac_drift = []
    for plant, g in eac_df.groupby("plant"):
        g = g.sort_values("as_of_year")
        f0, f1 = g.iloc[0], g.iloc[-1]
        eac_drift.append({
            "plant": plant,
            "operator_group": f0["operator_group"],
            "window": f"{int(f0['as_of_year'])}->{int(f1['as_of_year'])}",
            "eac_start_m": f0["eac_panel_nominal_m"],
            "eac_end_m": f1["eac_panel_nominal_m"],
            "eac_nominal_chg_pct": round((f1["eac_panel_nominal_m"] / f0["eac_panel_nominal_m"] - 1.0) * 100.0, 1),
        })

    # Millstone 1 SAFSTOR 5-year SSCE step-up highlight
    ms_23 = dce[(dce["plant"] == "Millstone 1") & (dce["as_of_year"] == 2023)].iloc[0]
    ms_24 = dce[(dce["plant"] == "Millstone 1") & (dce["as_of_year"] == 2024)].iloc[0]
    ms_jump_pct = round(float((ms_24["remaining_total_m"] / ms_23["remaining_total_m"] - 1.0) * 100.0), 1)

    results["pillar_1c_variance_and_correlation"] = {
        "n_active_variance_pairs_total": int(len(v_act)),
        "by_operator_group": op_var_stats,
        "decon_vs_safstor_mannwhitney_u": round(float(mw_u), 2),
        "decon_vs_safstor_p_value": round(float(mw_p), 5),
        "across_4_decon_operators_kruskal_h": round(float(kw_h), 3),
        "across_4_decon_operators_p_value": round(float(kw_p), 4),
        "holtec_intra_fleet_corr_sites": active_h_cols,
        "holtec_mean_pairwise_corr": round(float(np.mean(pair_corrs_h)), 3),
        "holtec_median_pairwise_corr": round(float(np.median(pair_corrs_h)), 3),
        "holtec_min_max_pairwise_corr": [round(float(np.min(pair_corrs_h)), 3), round(float(np.max(pair_corrs_h)), 3)],
        "industry_decon_by_calendar_year": yr_decon.round(2).to_dict(orient="records"),
        "multi_operator_eac_nominal_drift": eac_drift,
        "millstone1_safstor_2024_ssce_stepup_pct": ms_jump_pct,
        "cost_per_mwt_benchmarks": bench.sort_values("eac_per_mwt_usd_k").to_dict(orient="records"),
    }

    # === 1D. SCHEDULE SHIFTS IN SECY TABLE 2 (2021 -> 2025) ===
    dc21 = secy_dc[secy_dc["report_year"] == 2021].set_index("plant_name")["est_completion_year"]
    dc25 = secy_dc[secy_dc["report_year"] == 2025].set_index("plant_name")["est_completion_year"]
    dc_common = dc21.index.intersection(dc25.index)
    sched_shifts = []
    for p in dc_common:
        y21, y25 = dc21.loc[p], dc25.loc[p]
        if pd.notna(y21) and pd.notna(y25):
            grp = secy_dc[(secy_dc["report_year"] == 2025) & (secy_dc["plant_name"] == p)]["operator_group"].iloc[0]
            sched_shifts.append({
                "plant": p,
                "operator_group": grp,
                "comp_yr_2021_secy": int(y21),
                "comp_yr_2025_secy": int(y25),
                "shift_years": int(y25 - y21),
            })
    sdf = pd.DataFrame(sched_shifts)
    sdf.to_csv(PROC / "secy_schedule_shifts_2021_2025.csv", index=False)
    results["pillar_1d_schedule_shifts"] = sdf.to_dict(orient="records")

    (OUT / "pillar1_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("=== PILLAR 1 FULL CENSUS SUMMARY ===")
    print(json.dumps(results["pillar_1b_headline_illusion"], indent=2))
    print("\n=== CROSS-OPERATOR VARIANCE SUMMARY ===")
    print(json.dumps(results["pillar_1c_variance_and_correlation"]["by_operator_group"], indent=2))
    print(f"\nDECON vs SAFSTOR Mann-Whitney p={mw_p:.5f} | Across 4 DECON groups Kruskal-Wallis H={kw_h:.2f}, p={kw_p:.4f}")
    print(f"Holtec intra-fleet mean pairwise r={np.mean(pair_corrs_h):.3f} | Millstone 1 2024 SSCE jump: +{ms_jump_pct:.1f}%")


if __name__ == "__main__":
    main()
