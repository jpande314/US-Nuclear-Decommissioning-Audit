"""Pillar 2: Correlated Stochastic Financial-Assurance Engine, Activation-Product Decay Physics,
and Multi-Dimensional Parameter Sensitivity Suite (Full 20-Site 2025YE Census).

1. Evaluates all 20 sites in the 12/31/2025 U.S. decommissioning census (50,000 Monte Carlo paths):
   - Credits dedicated spent-fuel / ISFSI sub-trusts (`total_trust_balance_m`) in all-in modes
   - Credits statutory external sinking-fund ratepayer collections ($4.213M/yr at Peach Bottom 1)
   - Compares NRC Deterministic 2% Real Return vs. Uncorrelated (rho=0) vs. Empirically
     Correlated (rho=0.778) Rad-Only vs. All-In (with & without 85% lagged DOE SNF recovery).
2. Runs a 36-cell Financial & Correlation Sensitivity Grid (`rho x mu_real x doe_recovery_share`)
   across the active non-restarting fleet (`outputs/pillar2_sensitivity.csv`).
3. Models Co-60 / Fe-55 / Ni-63 decay physics across a 9-cell sensitivity grid
   (`alpha_dose_sens in {0.15, 0.25, 0.40} x OM_annual in {$6M, $10M, $15M}`).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def simulate_reactor(
    dtf0: float,
    rem_rad: float,
    rem_sf: float,
    rem_sr: float,
    years: int,
    n_paths: int,
    rng: np.random.Generator,
    mode: str = "stoch_rad",
    mu_real_net: float = 0.032,
    sigma_port: float = 0.105,
    df_t: float = 7.0,
    sigma_cost_total: float = 0.16,
    rho_cost: float = 0.0,
    cost_drift_real: float = 0.008,
    sf_doe_reimb_share: float = 0.85,
    sf_reimb_lag_yrs: int = 2,
    annual_collection_m: float = 0.0,
    collection_yrs: int = 0,
) -> dict:
    """Simulate NDT balance path over `years` annual steps ($M, constant 2025 dollars)."""
    T = max(int(years), 1)
    is_allin = mode in ("stoch_allin_noreimb", "stoch_allin_doe_lag")
    T_sim = max(T, 15) if (is_allin and rem_sf > 0) else T

    if T <= 12:
        w_rad = np.linspace(1.3, 0.7, T)
        w_rad = w_rad / w_rad.sum()
    else:
        hold_share = 0.25
        active_yrs = min(8, T)
        w_rad = np.full(T, hold_share / max(T - active_yrs, 1))
        w_rad[-active_yrs:] = (1.0 - hold_share) / active_yrs
        w_rad = w_rad / w_rad.sum()

    if mode == "nrc_det":
        r = np.full((n_paths, T_sim), 0.02)
        c_mult = np.ones((n_paths, T_sim))
    else:
        z = rng.standard_t(df=df_t, size=(n_paths, T_sim)) * np.sqrt((df_t - 2.0) / df_t)
        r = np.clip(mu_real_net + sigma_port * z, -0.45, 0.45)

        sys_f = rng.normal(0.0, 1.0, size=(n_paths, 1))
        eps = rng.normal(0.0, 1.0, size=(n_paths, T_sim))
        g = np.sqrt(rho_cost) * sys_f + np.sqrt(1.0 - rho_cost) * eps
        s_ann = sigma_cost_total
        t_idx = np.arange(1, T_sim + 1)[None, :]
        c_mult = np.exp(cost_drift_real * t_idx + s_ann * g - 0.5 * (s_ann ** 2))

    w_pad = np.zeros(T_sim)
    w_pad[:T] = w_rad

    if mode in ("nrc_det", "stoch_rad"):
        base_out = rem_rad * w_pad[None, :] * c_mult
        reimb_in = np.zeros_like(base_out)
    elif mode == "stoch_allin_noreimb":
        rad_sr_out = (rem_rad + rem_sr) * w_pad[None, :] * c_mult
        sf_out = (rem_sf / T_sim) * np.ones((n_paths, T_sim)) * c_mult if rem_sf > 0 else np.zeros_like(rad_sr_out)
        base_out = rad_sr_out + sf_out
        reimb_in = np.zeros_like(base_out)
    elif mode == "stoch_allin_doe_lag":
        rad_sr_out = (rem_rad + rem_sr) * w_pad[None, :] * c_mult
        sf_out = (rem_sf / T_sim) * np.ones((n_paths, T_sim)) * c_mult if rem_sf > 0 else np.zeros_like(rad_sr_out)
        base_out = rad_sr_out + sf_out
        reimb_in = np.zeros_like(base_out)
        if sf_doe_reimb_share > 0 and rem_sf > 0 and T_sim > sf_reimb_lag_yrs:
            if sf_reimb_lag_yrs > 0:
                reimb_in[:, sf_reimb_lag_yrs:] = sf_doe_reimb_share * sf_out[:, :-sf_reimb_lag_yrs]
                tail_recov = sf_doe_reimb_share * sf_out[:, -sf_reimb_lag_yrs:].sum(axis=1) / ((1.0 + 0.02) ** (sf_reimb_lag_yrs * 0.5))
                reimb_in[:, -1] += tail_recov
            else:
                reimb_in = sf_doe_reimb_share * sf_out
    else:
        raise ValueError(f"Unknown mode: {mode}")

    # Add statutory external sinking-fund inflows if applicable (e.g., Peach Bottom 1)
    if annual_collection_m > 0 and collection_yrs > 0:
        c_end = min(collection_yrs, T_sim)
        reimb_in[:, :c_end] += annual_collection_m

    bal = np.full(n_paths, float(dtf0))
    min_bal = bal.copy()
    for t in range(T_sim):
        bal = bal * (1.0 + np.where(bal > 0, r[:, t], 0.02)) - base_out[:, t] + reimb_in[:, t]
        min_bal = np.minimum(min_bal, bal)

    p_shortfall = float((bal < 0.0).mean())
    p_mid_insolvency = float((min_bal < 0.0).mean())
    return {
        "t_sim": T_sim,
        "p_shortfall_pct": round(p_shortfall * 100.0, 2),
        "p_mid_insolvency_pct": round(p_mid_insolvency * 100.0, 2),
        "terminal_p05_m": round(float(np.percentile(bal, 5)), 1),
        "terminal_p50_m": round(float(np.percentile(bal, 50)), 1),
        "terminal_p95_m": round(float(np.percentile(bal, 95)), 1),
        "cost_std_rel_pct": round(float(base_out.sum(axis=1).std() / max(base_out.sum(axis=1).mean(), 1e-6) * 100.0), 2),
    }


def decay_physics_phase_diagram() -> dict:
    """First-principles activation-product decay vs. SAFSTOR fixed O&M & waste escalation,
    including sensitivity across alpha_dose_sens in {0.15, 0.25, 0.40} and OM in {$6M, $10M, $15M}.
    """
    taus = np.arange(0, 61)
    lam_co60 = np.log(2) / 5.271
    lam_fe55 = np.log(2) / 2.744
    lam_ni63 = np.log(2) / 101.2

    rel_dose = 0.85 * np.exp(-lam_co60 * taus) + 0.10 * np.exp(-lam_fe55 * taus) + 0.05 * np.exp(-lam_ni63 * taus)

    c_decon_0 = 650.0
    spread_grid = np.linspace(-0.02, 0.06, 81)

    alpha_base = 0.25
    rad_cost_mult_base = (1.0 - alpha_base) + alpha_base * rel_dose

    optimal_tau_by_om = {}
    phase_rows = []
    decay_sens_rows = []

    for alpha in [0.15, 0.25, 0.40]:
        rcm = (1.0 - alpha) + alpha * rel_dose
        for om_yr in [6.0, 10.0, 15.0]:
            opt_taus = []
            for s in spread_grid:
                disc = (1.0 + s) ** (-taus)
                pv_om = np.array([om_yr * ((1.0 + s) ** (-np.arange(t))).sum() if t > 0 else 0.0 for t in taus])
                pv_tot = pv_om + c_decon_0 * rcm * disc
                best_tau = int(taus[np.argmin(pv_tot)])
                opt_taus.append(best_tau)
                if alpha == 0.25 and om_yr == 10.0 and abs(s * 100 - round(s * 100)) < 1e-6:
                    phase_rows.append({
                        "spread_r_minus_g_pct": round(float(s * 100), 1),
                        "optimal_deferral_yrs": best_tau,
                        "pv_decon_now_m": round(float(pv_tot[0]), 1),
                        "pv_safstor_30y_m": round(float(pv_tot[30]), 1),
                        "pv_safstor_60y_m": round(float(pv_tot[60]), 1),
                        "pv_optimal_m": round(float(pv_tot[best_tau]), 1),
                    })
            breakeven = next((round(float(spread_grid[i] * 100), 2) for i, bt in enumerate(opt_taus) if bt >= 10), None)
            rec = {
                "alpha_dose_sens": alpha,
                "om_annual_m": om_yr,
                "rad_cost_reduction_30y_pct": round(float((1 - rcm[30]) * 100), 1),
                "rad_cost_reduction_60y_pct": round(float((1 - rcm[60]) * 100), 1),
                "marginal_gain_30_to_60y_pct": round(float((rcm[30] - rcm[60]) * 100), 2),
                "breakeven_spread_pct": breakeven,
                "opt_tau_at_0pct_spread": int(opt_taus[np.argmin(np.abs(spread_grid - 0.00))]),
                "opt_tau_at_1pct_spread": int(opt_taus[np.argmin(np.abs(spread_grid - 0.01))]),
                "opt_tau_at_2pct_nrc_spread": int(opt_taus[np.argmin(np.abs(spread_grid - 0.02))]),
            }
            decay_sens_rows.append(rec)
            if alpha == 0.25:
                optimal_tau_by_om[f"om_{int(om_yr)}m_yr"] = {
                    "breakeven_spread_pct": breakeven,
                    "opt_tau_at_2pct_nrc": rec["opt_tau_at_2pct_nrc_spread"],
                    "opt_tau_at_1pct": rec["opt_tau_at_1pct_spread"],
                    "opt_tau_at_0pct": rec["opt_tau_at_0pct_spread"],
                }

    curve_df = pd.DataFrame({
        "deferral_years": taus,
        "rel_dose_fraction": np.round(rel_dose, 4),
        "rad_cost_multiplier": np.round(rad_cost_mult_base, 4),
        "rad_cost_mult_alpha15": np.round(0.85 + 0.15 * rel_dose, 4),
        "rad_cost_mult_alpha40": np.round(0.60 + 0.40 * rel_dose, 4),
        "co60_fraction": np.round(0.85 * np.exp(-lam_co60 * taus), 4),
        "fe55_fraction": np.round(0.10 * np.exp(-lam_fe55 * taus), 4),
        "ni63_fraction": np.round(0.05 * np.exp(-lam_ni63 * taus), 4),
    })
    curve_df.to_csv(PROC / "decay_physics_curve.csv", index=False)
    pd.DataFrame(decay_sens_rows).to_csv(OUT / "decay_sensitivity_grid.csv", index=False)

    return {
        "dose_reduction_at_10y_pct": round(float((1 - rel_dose[10]) * 100), 1),
        "dose_reduction_at_30y_pct": round(float((1 - rel_dose[30]) * 100), 1),
        "dose_reduction_at_60y_pct": round(float((1 - rel_dose[60]) * 100), 1),
        "rad_cost_reduction_at_10y_pct": round(float((1 - rad_cost_mult_base[10]) * 100), 1),
        "rad_cost_reduction_at_30y_pct": round(float((1 - rad_cost_mult_base[30]) * 100), 1),
        "rad_cost_reduction_at_60y_pct": round(float((1 - rad_cost_mult_base[60]) * 100), 1),
        "breakeven_summary": optimal_tau_by_om,
        "phase_table_om10m": phase_rows,
        "sensitivity_grid": decay_sens_rows,
    }


def main() -> None:
    rng = np.random.default_rng(42)
    N_PATHS = 50_000

    latest = pd.read_csv(PROC / "decom_5082_latest_2025ye.csv")
    p1_path = OUT / "pillar1_summary.json"
    emp_corr = 0.778
    emp_cost_sigma = 0.16
    if p1_path.exists():
        p1 = json.loads(p1_path.read_text(encoding="utf-8"))
        vstats = p1.get("pillar_1c_variance_and_correlation", {})
        if vstats.get("holtec_mean_pairwise_corr") is not None:
            emp_corr = max(0.0, min(0.95, float(vstats["holtec_mean_pairwise_corr"])))

    # Remaining radiological years as of 12/31/2025 (from SECY-26-0017 minus 1 yr / 2026 filings)
    yrs_map = {
        "Crystal River 3": 2,
        "Oyster Creek": 4,
        "Pilgrim": 6,
        "Indian Point 1": 8,
        "Indian Point 2": 8,
        "Indian Point 3": 8,
        "Vermont Yankee": 5,
        "Fort Calhoun": 2,
        "Palisades": 10,
        "Kewaunee": 6,
        "Three Mile Island 2": 31,
        "San Onofre 1": 27,
        "San Onofre 2": 28,
        "San Onofre 3": 28,
        "Duane Arnold": 55,
        "Millstone 1": 31,
        "Dresden 1": 11,
        "Peach Bottom 1": 49,  # ML26090A422 Att 4 p.2: NRC approved alternative schedule to Oct 31, 2074 (ML25143A138)
        "Three Mile Island 1": 56,
        "Zion 1-2 ISFSI": 15,
    }

    risk_rows = []
    for _, r in latest.iterrows():
        plant = r["plant"]
        T = yrs_map.get(plant, 10)
        dtf_rad = float(r["dtf_balance_m"])
        dtf_allin = float(r["total_trust_balance_m"])
        rem_rad = float(r["remaining_rad_m"]) if pd.notna(r["remaining_rad_m"]) else 0.0
        rem_sf = float(r["remaining_sf_m"]) if pd.notna(r["remaining_sf_m"]) else 0.0
        rem_sr = float(r["remaining_sr_m"]) if pd.notna(r["remaining_sr_m"]) else 0.0

        # Peach Bottom 1 external sinking fund collects $4.213M/yr through 2034 (9 remaining collection yrs)
        ann_coll = 4.213 if plant == "Peach Bottom 1" else 0.0
        coll_yrs = 9 if plant == "Peach Bottom 1" else 0

        res_nrc = simulate_reactor(dtf_rad, rem_rad, rem_sf, rem_sr, T, N_PATHS, rng, mode="nrc_det", annual_collection_m=ann_coll, collection_yrs=coll_yrs)
        res_u = simulate_reactor(dtf_rad, rem_rad, rem_sf, rem_sr, T, N_PATHS, rng, mode="stoch_rad", rho_cost=0.0, sigma_cost_total=emp_cost_sigma, annual_collection_m=ann_coll, collection_yrs=coll_yrs)
        res_c = simulate_reactor(dtf_rad, rem_rad, rem_sf, rem_sr, T, N_PATHS, rng, mode="stoch_rad", rho_cost=emp_corr, sigma_cost_total=emp_cost_sigma, annual_collection_m=ann_coll, collection_yrs=coll_yrs)
        res_all_no = simulate_reactor(dtf_allin, rem_rad, rem_sf, rem_sr, T, N_PATHS, rng, mode="stoch_allin_noreimb", rho_cost=emp_corr, sigma_cost_total=emp_cost_sigma, annual_collection_m=ann_coll, collection_yrs=coll_yrs)
        res_all_doe = simulate_reactor(dtf_allin, rem_rad, rem_sf, rem_sr, T, N_PATHS, rng, mode="stoch_allin_doe_lag", rho_cost=emp_corr, sigma_cost_total=emp_cost_sigma, annual_collection_m=ann_coll, collection_yrs=coll_yrs)

        risk_rows.append({
            "plant": plant,
            "operator_group": r["operator_group"],
            "strategy": r["strategy"],
            "years_rem": T,
            "t_sim_allin": res_all_doe["t_sim"],
            "dtf_balance_m": dtf_rad,
            "total_trust_balance_m": dtf_allin,
            "rem_rad_m": rem_rad,
            "rem_sf_m": rem_sf,
            "rem_sr_m": rem_sr,
            "rem_total_m": float(r["remaining_total_m"]),
            "nrc_det_pass": res_nrc["terminal_p50_m"] >= 0,
            "nrc_det_end_m": res_nrc["terminal_p50_m"],
            "rad_p_short_rho0_pct": res_u["p_shortfall_pct"],
            "rad_p_short_emp_rho_pct": res_c["p_shortfall_pct"],
            "rad_cost_std_rho0_pct": res_u["cost_std_rel_pct"],
            "rad_cost_std_emp_rho_pct": res_c["cost_std_rel_pct"],
            "allin_doe_p_short_pct": res_all_doe["p_shortfall_pct"],
            "allin_doe_p_mid_insolv_pct": res_all_doe["p_mid_insolvency_pct"],
            "allin_doe_p05_m": res_all_doe["terminal_p05_m"],
            "allin_doe_p50_m": res_all_doe["terminal_p50_m"],
            "allin_noreimb_p_short_pct": res_all_no["p_shortfall_pct"],
            "allin_noreimb_p05_m": res_all_no["terminal_p05_m"],
        })

    rdf = pd.DataFrame(risk_rows)
    rdf.to_csv(PROC / "reactor_risk_scores.csv", index=False)

    # === 36-CELL PARAMETER SENSITIVITY SUITE (NON-RESTARTING SITES, N_PATHS=15,000 PER CELL) ===
    non_restart = latest[~latest["strategy"].str.contains("Restart", na=False)].copy()
    sens_rows = []
    rng_s = np.random.default_rng(123)
    for mu_r in [0.020, 0.032, 0.045]:
        for rho_c in [0.00, 0.40, 0.60, round(emp_corr, 3)]:
            for doe_sh, lag_y in [(0.00, 2), (0.85, 2), (1.00, 1)]:
                p_shorts, p_mids = [], []
                for _, r in non_restart.iterrows():
                    plant = r["plant"]
                    T = yrs_map.get(plant, 10)
                    ann_coll = 4.213 if plant == "Peach Bottom 1" else 0.0
                    coll_yrs = 9 if plant == "Peach Bottom 1" else 0
                    mode = "stoch_allin_noreimb" if doe_sh == 0.0 else "stoch_allin_doe_lag"
                    sim = simulate_reactor(
                        float(r["total_trust_balance_m"]),
                        float(r["remaining_rad_m"]),
                        float(r["remaining_sf_m"]),
                        float(r["remaining_sr_m"]),
                        T, 15_000, rng_s, mode=mode,
                        mu_real_net=mu_r, rho_cost=rho_c,
                        sigma_cost_total=emp_cost_sigma,
                        sf_doe_reimb_share=doe_sh, sf_reimb_lag_yrs=lag_y,
                        annual_collection_m=ann_coll, collection_yrs=coll_yrs,
                    )
                    p_shorts.append(sim["p_shortfall_pct"])
                    p_mids.append(sim["p_mid_insolvency_pct"])
                arr_s = np.array(p_shorts)
                arr_m = np.array(p_mids)
                sens_rows.append({
                    "mu_real_net_pct": round(mu_r * 100, 1),
                    "rho_cost": rho_c,
                    "doe_reimb_share_pct": round(doe_sh * 100, 0),
                    "doe_lag_yrs": lag_y,
                    "n_sites": len(non_restart),
                    "mean_p_terminal_shortfall_pct": round(float(arr_s.mean()), 2),
                    "median_p_terminal_shortfall_pct": round(float(np.median(arr_s)), 2),
                    "mean_p_mid_insolvency_pct": round(float(arr_m.mean()), 2),
                    "n_sites_mid_insolv_gt25pct": int((arr_m > 25.0).sum()),
                    "n_sites_mid_insolv_gt50pct": int((arr_m > 50.0).sum()),
                })
    sens_df = pd.DataFrame(sens_rows)
    sens_df.to_csv(OUT / "pillar2_sensitivity.csv", index=False)

    decay = decay_physics_phase_diagram()
    valid_c = rdf[rdf["years_rem"] > 1].dropna(subset=["rad_cost_std_rho0_pct", "rad_cost_std_emp_rho_pct"])
    corr_mult = float((valid_c["rad_cost_std_emp_rho_pct"] / valid_c["rad_cost_std_rho0_pct"]).median())

    # Operating-fleet SSCE stress test (SECY-26-0017 Enclosure 1, N=94)
    secy_op = pd.read_csv(PROC / "secy_operating_panel.csv")
    op25 = secy_op[secy_op["report_year"] == 2025].copy()
    ssce_mult = 2.012
    if p1_path.exists():
        p1 = json.loads(p1_path.read_text(encoding="utf-8"))
        ssce_mult = float(p1.get("pillar_1a_operating", {}).get("median_ssce_to_formula_ratio", 2.012))
    op25["stressed_req_usd"] = np.where(
        op25["estimate_type"] == "NRC_Minimum",
        op25["required_cost_usd"] * ssce_mult,
        op25["required_cost_usd"],
    )
    op_stress = {
        "n_operating_units_2025": int(len(op25)),
        "ssce_multiplier_applied": round(ssce_mult, 3),
        "n_below_100pct_current_nrc": int((op25["dtf_balance_usd"] < op25["required_cost_usd"]).sum()),
        "n_below_100pct_projected_nrc": int((op25["projected_dtf_usd"] < op25["required_cost_usd"]).sum()),
        "n_below_100pct_current_ssce_stressed": int((op25["dtf_balance_usd"] < op25["stressed_req_usd"]).sum()),
        "n_below_100pct_projected_ssce_stressed": int((op25["projected_dtf_usd"] < op25["stressed_req_usd"]).sum()),
        "aggregate_projected_shortfall_b": round(float(np.maximum(0.0, op25["stressed_req_usd"] - op25["projected_dtf_usd"]).sum() / 1e9), 2),
        "aggregate_projected_surplus_b": round(float(np.maximum(0.0, op25["projected_dtf_usd"] - op25["stressed_req_usd"]).sum() / 1e9), 2),
    }

    summary = {
        "simulation_params": {
            "n_paths": N_PATHS,
            "seed": 42,
            "mu_real_net_tax": 0.032,
            "sigma_portfolio_annual": 0.105,
            "student_t_df": 7.0,
            "sigma_cost_annual": emp_cost_sigma,
            "empirical_cross_site_corr_rho": round(emp_corr, 3),
            "cost_real_drift_annual": 0.008,
            "sf_doe_reimb_share": 0.85,
            "sf_reimb_lag_yrs": 2,
            "sf_min_horizon_yrs": 15,
        },
        "correlation_cost_std_multiplier_median": round(corr_mult, 2),
        "operating_fleet_ssce_stress": op_stress,
        "reactor_risk_scores": risk_rows,
        "financial_sensitivity_grid_highlights": sens_df[sens_df["doe_reimb_share_pct"] == 85.0].to_dict(orient="records"),
        "decay_physics": decay,
    }
    (OUT / "pillar2_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Saved {len(rdf)} census risk rows -> {PROC / 'reactor_risk_scores.csv'}")
    print(f"Empirical rho={emp_corr:.3f} | Median multi-year cost-std inflation (rho=emp vs rho=0): {corr_mult:.2f}x\n")
    disp = ["plant", "operator_group", "years_rem", "total_trust_balance_m", "rem_rad_m", "rem_total_m", "nrc_det_pass", "rad_p_short_emp_rho_pct", "allin_doe_p_mid_insolv_pct", "allin_noreimb_p_short_pct"]
    print(rdf[disp].to_string(index=False))
    print("\n=== SENSITIVITY GRID (DOE=85% LAGGED RECOVERY, NON-RESTART SITES N=17) ===")
    print(sens_df[sens_df["doe_reimb_share_pct"] == 85.0].to_string(index=False))


if __name__ == "__main__":
    main()
