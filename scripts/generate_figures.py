"""Generate 6 publication-grade 300-DPI matplotlib figures summarizing the Full-Census Study."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.lines import Line2D
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
FIG_DIR = OUT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

ART_FIG_DIR = Path(r"C:\Users\johnp\.gemini\antigravity\brain\e0518231-43a5-4cff-94ff-4a0d49eac064\figures")
ART_FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.2,
    "axes.edgecolor": "#CCCCCC",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": "#EAEAEA",
    "grid.linewidth": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 300,
    "text.parse_math": False,
})

BLUE = "#0072B2"
ORANGE = "#D55E00"
TEAL = "#009E73"
AMBER = "#E69F00"
PURPLE = "#CC79A7"
SLATE = "#4C566A"
LIGHT_GRAY = "#D8DEE9"
RED = "#C0392B"


def fig1_operating_formula_vs_ssce() -> None:
    secy_op = pd.read_csv(PROC / "secy_operating_panel.csv")
    p1 = json.loads((OUT / "pillar1_summary.json").read_text(encoding="utf-8"))
    op25 = secy_op[secy_op["report_year"] == 2025].copy()
    form25 = op25[op25["estimate_type"] == "NRC_Minimum"]["required_cost_usd"].values / 1e6
    ssce25 = op25[op25["estimate_type"] == "SSCE"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.4), gridspec_kw={"width_ratios": [1.15, 1]})

    ax1.hist(form25, bins=16, color=BLUE, alpha=0.72, edgecolor="white", linewidth=0.7, label=f"NRC 1986 Formula (n={len(form25)})")
    ax1.axvline(np.median(form25), color=BLUE, linestyle="--", linewidth=1.8, label=f"Formula median: ${np.median(form25):.0f}M")

    ssce_vals = ssce25["required_cost_usd"].values / 1e6
    ssce_names = ssce25["plant_name"].values
    offsets = [(0, 22), (0, 18), (0, 26)]
    for val, nm, (dx, dy) in zip(ssce_vals, ssce_names, offsets):
        ax1.axvline(val, color=ORANGE, linestyle="-", linewidth=2.2, alpha=0.9)
        short = nm.replace("Power Station, ", "").replace("Power Plant, ", "").replace("Nuclear ", "")
        ax1.annotate(
            f"{short}\n${val:,.0f}M (SSCE)",
            xy=(val, dy * 0.55),
            xytext=(val - 26 if val > 1250 else val + 18, dy * 0.65),
            fontsize=8.1, color="#8B2500", fontweight="bold",
            ha="right" if val > 1250 else "left",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85),
            arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.0),
        )
    bv2 = op25[op25["plant_name"].str.contains("Beaver Valley.*Unit 2")]["required_cost_usd"].iloc[0] / 1e6
    ax1.annotate(
        f"Beaver Valley 2\n${bv2:,.0f}M (Formula)",
        xy=(bv2, 18.0), xytext=(bv2 + 95, 22.8),
        fontsize=8.0, color=BLUE, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=BLUE, lw=0.7, alpha=0.92),
        arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.0),
    )

    ax1.set_title("A. 2025 Operating Fleet: 1986 Formula vs. SSCE (N=94)")
    ax1.set_xlabel("Required Decommissioning Cost Estimate (2024 $ Millions)")
    ax1.set_ylabel("Number of Operating Reactors")
    ax1.set_xlim(300, 1520)
    ax1.set_ylim(0, 29)
    ax1.grid(axis="y")
    ax1.legend(loc="upper left", frameon=False, fontsize=9)

    by_yr = pd.DataFrame(p1["pillar_1a_operating"]["by_secy_year"])
    yrs = by_yr["report_year"].values
    ax2.plot(yrs, by_yr["median_formula_m"], marker="o", color=BLUE, linewidth=2.4, markersize=7, label="Median NRC 1986 Formula")
    ax2.plot(yrs, by_yr["median_ssce_m"], marker="s", color=ORANGE, linewidth=2.4, markersize=7, label="Median Site-Specific (SSCE)")
    ax2.fill_between(yrs, by_yr["median_formula_m"], by_yr["median_ssce_m"], color=ORANGE, alpha=0.10)

    for x, yf, ys in zip(yrs, by_yr["median_formula_m"], by_yr["median_ssce_m"]):
        ax2.text(x, yf - 58, f"${yf:.0f}M", ha="center", va="top", fontsize=8.3, color=BLUE, fontweight="bold")
        ax2.text(x, ys + 36, f"${ys:.0f}M", ha="center", va="bottom", fontsize=8.3, color=ORANGE, fontweight="bold")

    gap_b = p1["pillar_1a_operating"]["implied_op25_fleet_ssce_gap_b"]
    ax2.annotate(
        f"Median SSCE / Formula = 2.01×\nacross 22 obs. (2017–2025)\nUnmeasured 2025 cost gap: ${gap_b:.1f}B",
        xy=(2021, 800), xytext=(2020.9, 755),
        ha="center", fontsize=8.8, fontweight="bold", color=SLATE,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFF8F0", edgecolor=ORANGE, lw=0.9),
    )

    ax2.set_title("B. Persistent ~2× Cost Gap Across Biennial SECY Cycles")
    ax2.set_xlabel("NRC Biennial DFS Report Year")
    ax2.set_ylabel("Median Required Cost Estimate (Nominal $ Millions)")
    ax2.set_xticks(yrs)
    ax2.set_ylim(300, 1500)
    ax2.grid(axis="y")
    ax2.legend(loc="upper left", frameon=False, fontsize=9)

    fig.suptitle("U.S. Operating Nuclear Fleet: The 1986 Formula vs. Site-Specific Reality", fontsize=13.8, fontweight="bold", y=1.01)
    fig.text(0.01, -0.03, "Source: NRC biennial DFS SECY papers — SECY-18-0078 (2017), SECY-20-0001 (2019), SECY-21-0108 (2021), SECY-23-0103 (2023), SECY-26-0017 (2025, ML26013A022; N=480 unit-reports).", fontsize=8, color="#666666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_operating_formula_vs_ssce.png", bbox_inches="tight")
    plt.close(fig)


def fig2_nrc_headline_vs_allin() -> None:
    df = pd.read_csv(PROC / "decom_5082_latest_2025ye.csv")
    # Show all 19 non-relicensed sites (18 SECY active/SAFSTOR units + Zion 1-2 ISFSI; Palisades relicensed Aug 2025 noted in caption)
    df = df[df["plant"] != "Palisades"].copy()
    df["rad_pct"] = df["rad_funding_ratio"] * 100.0
    df["allin_pct"] = df["allin_funding_ratio"] * 100.0
    df = df.sort_values("allin_pct", ascending=True).reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(12.6, 8.8))
    y = np.arange(len(df))
    CAP = 320.0

    for i, r in df.iterrows():
        x_all = min(r["allin_pct"], CAP)
        x_rad = min(r["rad_pct"], CAP)
        flipped = (r["rad_pct"] >= 100.0) and (r["allin_pct"] < 100.0)
        line_col = RED if flipped else "#8899AA"
        ax.plot([x_all, x_rad], [i, i], color=line_col, linewidth=2.5, zorder=1, alpha=0.85)

    ax.scatter(np.minimum(df["rad_pct"], CAP), y, s=88, color=BLUE, zorder=3)
    all_colors = [RED if v < 100.0 else TEAL for v in df["allin_pct"]]
    ax.scatter(np.minimum(df["allin_pct"], CAP), y, s=88, color=all_colors, zorder=4, marker="D")

    ax.axvline(100.0, color="#222222", linestyle="--", linewidth=1.4, zorder=2)
    ax.text(101.8, len(df) - 0.25, "100% Funded\nThreshold", fontsize=8.4, fontweight="bold", color="#222222", va="top")

    for i, r in df.iterrows():
        x_all = min(r["allin_pct"], CAP)
        x_rad = min(r["rad_pct"], CAP)
        all_lbl = f"{r['allin_pct']:.0f}%"
        rad_lbl = f"{r['rad_pct']:.0f}%" if r["rad_pct"] <= CAP else f"{r['rad_pct']:.0f}% →"
        same_pt = abs(x_rad - x_all) < 4.0
        if same_pt:
            if x_all > 100:
                ax.text(x_rad + 5, i, f"{all_lbl} (Rad ≈ All-In)", ha="left", va="center", fontsize=8.1, fontweight="bold", color=TEAL)
            else:
                ax.text(x_all - 5, i, f"{all_lbl} (Rad = All-In)", ha="right", va="center", fontsize=8.1, fontweight="bold", color=RED)
        else:
            ax.text(x_all - 4.5, i, all_lbl, ha="right", va="center", fontsize=8.3, fontweight="bold",
                    color=RED if r["allin_pct"] < 100 else TEAL)
            ax.text(
                x_rad + 4.5 if r["rad_pct"] <= CAP else CAP + 3.5,
                i,
                rad_lbl,
                ha="left", va="center", fontsize=8.1, color=BLUE,
            )

    tag_map = {
        "Private_Holtec": "Holtec",
        "Private_EnergySolutions": "EnergySolutions",
        "Private_NorthStar": "NorthStar",
        "Utility_DECON": "Utility DECON",
        "Utility_SAFSTOR": "Utility SAFSTOR",
        "Utility_ISFSI_PostDECON": "Post-DECON ISFSI",
    }
    ylabels = [f"{r['plant']}  ({tag_map.get(r['operator_group'], '')})" for _, r in df.iterrows()]

    ax.set_yticks(y)
    ax.set_yticklabels(ylabels, fontsize=9.2)
    ax.set_xlim(-18, 375)
    ax.set_xlabel("Year-End 2025 Trust Balance ÷ Remaining Cost Estimate (%, dedicated SF trusts credited; capped visually at 320%)")
    ax.set_title("Full U.S. Commercial Decommissioning Census: Radiological-Only vs. All-In Coverage (12/31/2025)", pad=28)
    ax.grid(axis="x")

    note = (
        "100% Census Reconciliation (SECY-26-0017 Table 2):\n"
        "• 15 of 19 units reported RAD-ONLY; 1 RAD+SR;\n"
        "  3 SONGS units reported ALL-IN in same column\n"
        "  ($3.13B non-rad obligations omitted at 2024YE)\n"
        "• At 2025YE: 9 of 17 rad-surplus sites shown\n"
        "  flip to <100% all-in (+ Palisades 144%→94%)"
    )
    ax.text(
        182, 2.2, note, fontsize=8.2, color="#333333",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#FFF5F5", edgecolor=RED, lw=1.0),
    )

    handles = [
        Line2D([0], [0], marker="o", color="w", label="Radiological-Only (Primary DTF / Rad Remaining)", markerfacecolor=BLUE, markersize=8.5),
        Line2D([0], [0], marker="D", color="w", label="All-In ≥ 100% (Total Trusts / Rad + SF + SR)", markerfacecolor=TEAL, markersize=8),
        Line2D([0], [0], marker="D", color="w", label="All-In < 100% (Deficit Before Future Growth / DOE Recovery)", markerfacecolor=RED, markersize=8),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.48, 1.055), ncol=3, frameon=False, fontsize=8.4)

    fig.text(0.01, -0.02, "Source: Verified 2026 NRC 10 CFR 50.82(a)(8) filings as of 12/31/2025 covering all 19 SECY-26-0017 commercial power reactors plus Zion 1–2 post-teardown ISFSI (Palisades relicensed for restart Aug 2025: 144.0% rad → 94.0% all-in).", fontsize=7.6, color="#666666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_nrc_headline_vs_allin.png", bbox_inches="tight")
    plt.close(fig)


def fig3_realized_spend_and_correlation() -> None:
    var = pd.read_csv(PROC / "decom_5082_variance_pairs.csv")
    p1 = json.loads((OUT / "pillar1_summary.json").read_text(encoding="utf-8"))

    v_decon = var[(var["operator_group"] != "Utility_SAFSTOR") & ~((var["plant"] == "Palisades") & (var["spend_year"] >= 2024))].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.6), gridspec_kw={"width_ratios": [1.15, 1]})

    # Left: Synchronized forecast errors across Holtec + EnergySolutions + Industry DECON Aggregate
    v_h = v_decon[v_decon["operator_group"] == "Private_Holtec"]
    h_colors = {"Oyster Creek": BLUE, "Pilgrim": TEAL, "Indian Point 1": AMBER, "Indian Point 2": ORANGE, "Indian Point 3": RED, "Palisades": PURPLE}
    for plant, g in v_h.groupby("plant"):
        g = g.sort_values("spend_year")
        ax1.plot(g["spend_year"], g["total_err_pct"], marker="o", linewidth=1.6, markersize=5.5,
                 color=h_colors.get(plant, SLATE), alpha=0.72, label=f"{plant} (HDI)")

    # Overlay EnergySolutions Kewaunee & TMI-2 with distinct square markers
    v_es = v_decon[v_decon["operator_group"] == "Private_EnergySolutions"]
    es_styles = {"Kewaunee": ("#1B4F72", "s"), "Three Mile Island 2": ("#7D3C98", "^")}
    for plant, g in v_es.groupby("plant"):
        g = g.sort_values("spend_year")
        col, mk = es_styles[plant]
        ax1.plot(g["spend_year"], g["total_err_pct"], marker=mk, linewidth=1.9, markersize=6.5, linestyle="-.",
                 color=col, alpha=0.9, label=f"{plant} (ES)")

    ind_yr = pd.DataFrame(p1["pillar_1c_variance_and_correlation"]["industry_decon_by_calendar_year"])
    ax1.plot(ind_yr["spend_year"], ind_yr["agg_dollar_err_pct"], color="#111111", linewidth=2.8, linestyle="--",
             marker="D", markersize=6.5, label="All-Operator DECON Agg.")
    ax1.axhline(0, color="#666666", linewidth=1.0, zorder=0)

    ax1.text(
        2021.05, 84,
        "• Holtec intra-fleet r = +0.778\n• 2025 macro shock: 80% (8/10)\n  active U.S. DECON sites over\n  budget across 4 operators!",
        fontsize=8.3, fontweight="bold", color="#222222",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F0F6FA", edgecolor=BLUE, lw=0.9),
    )
    ax1.set_title("A. Synchronized Annual Spend Errors Across Active DECON")
    ax1.set_xlabel("Spend Calendar Year")
    ax1.set_ylabel("Actual vs. Prior-Year Forecast Spend (%)")
    ax1.set_xticks([2021, 2022, 2023, 2024, 2025])
    ax1.set_ylim(-48, 112)
    ax1.grid(axis="y")
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#EEEEEE", fontsize=7.3, ncol=2)

    # Right: Multi-operator nominal EAC drift vs CPI benchmarks
    drift = pd.DataFrame(p1["pillar_1c_variance_and_correlation"]["multi_operator_eac_nominal_drift"])
    drift = drift.sort_values("eac_nominal_chg_pct", ascending=True).reset_index(drop=True)
    x = np.arange(len(drift))
    op_cols = {
        "Private_Holtec": BLUE,
        "Private_EnergySolutions": PURPLE,
        "Private_NorthStar": TEAL,
        "Utility_DECON": AMBER,
    }
    bcols = [op_cols.get(g, SLATE) for g in drift["operator_group"]]
    ax2.barh(x, drift["eac_nominal_chg_pct"], height=0.62, color=bcols, alpha=0.88)
    ax2.axvline(0.0, color="#555555", linewidth=0.9)
    ax2.axvline(18.8, color=ORANGE, linestyle="--", linewidth=1.8, label="2021→2025 Cum. CPI-U (~18.8%)")

    for i, r in drift.iterrows():
        v = r["eac_nominal_chg_pct"]
        lbl = f"{v:+.1f}% ({r['window']})"
        if v >= 0:
            ax2.text(v + 0.7, i, lbl, va="center", ha="left", fontsize=7.9, fontweight="bold", color="#222222")
        else:
            ax2.text(0.7, i, lbl, va="center", ha="left", fontsize=7.9, fontweight="bold", color=TEAL)

    ax2.set_yticks(x)
    ax2.set_yticklabels(drift["plant"], fontsize=9.2)
    ax2.set_xlim(-14, 42)
    ax2.set_xlabel("Nominal Change in Total Estimate-at-Completion (%)")
    ax2.set_title("B. Multi-Year Total EAC Drift Across Active DECON Sites")
    ax2.grid(axis="x")
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#EEEEEE", fontsize=8.2)

    fig.suptitle("Empirical Decommissioning Cost Dynamics: Industry Synchronization & EAC Drift", fontsize=13.5, fontweight="bold", y=1.01)
    fig.text(0.01, -0.03, "Source: Multi-year 10 CFR 50.82(a)(8) filings across Holtec (ML22084A059–ML26085A513), EnergySolutions (ML24080A070–ML26090A336), NorthStar (ML21088A290–ML26089A362), and Fort Calhoun (ML22090A078–ML26064A108).", fontsize=7.6, color="#666666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_realized_spend_and_correlation.png", bbox_inches="tight")
    plt.close(fig)


def fig4_stochastic_risk_and_decay_phase() -> None:
    rdf = pd.read_csv(PROC / "reactor_risk_scores.csv")
    curve = pd.read_csv(PROC / "decay_physics_curve.csv")
    p2 = json.loads((OUT / "pillar2_summary.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 6.2), gridspec_kw={"width_ratios": [1.18, 1]})

    focus_names = [
        "Vermont Yankee", "Indian Point 3", "Three Mile Island 1", "Peach Bottom 1",
        "Indian Point 2", "Three Mile Island 2", "Indian Point 1", "Duane Arnold",
        "Zion 1-2 ISFSI", "Kewaunee", "San Onofre 2", "Millstone 1", "Pilgrim", "Crystal River 3",
    ]
    sub = rdf[rdf["plant"].isin(focus_names)].copy()
    sub = sub.sort_values("allin_doe_p_mid_insolv_pct", ascending=True).reset_index(drop=True)
    y = np.arange(len(sub))
    h = 0.27

    ax1.barh(y - h, sub["rad_p_short_rho0_pct"], height=h, color=LIGHT_GRAY, edgecolor="#888888", linewidth=0.5, label="Rad-Only, Uncorrelated (ρ=0)")
    ax1.barh(y, sub["rad_p_short_emp_rho_pct"], height=h, color=BLUE, label="Rad-Only, Empirical Corr (ρ=0.78)")
    ax1.barh(y + h, sub["allin_doe_p_mid_insolv_pct"], height=h, color=ORANGE, label="All-In Peak Insolvency w/ 85% DOE Lag")

    for i, r in sub.iterrows():
        v = r["allin_doe_p_mid_insolv_pct"]
        if v >= 1.5:
            ax1.text(v + 0.8, i + h, f"{v:.1f}%", va="center", fontsize=7.8, color="#8B2500", fontweight="bold")

    ax1.set_yticks(y)
    ax1.set_yticklabels(sub["plant"], fontsize=8.9)
    ax1.set_xlim(0, 72)
    ax1.set_xlabel("Probability of Trust Depletion P(NDT < 0) Across 50,000 Paths (%)")
    ax1.set_title("A. Correlated Insolvency Risk (All 14 Pass NRC 2% Det. Test)")
    ax1.grid(axis="x")
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#DDDDDD", fontsize=7.9)

    taus = curve["deferral_years"].values
    ax2.plot(taus, curve["rel_dose_fraction"] * 100, color=ORANGE, linewidth=2.4, label="Total Residual Gamma Dose (%)")
    ax2.plot(taus, curve["co60_fraction"] * 100, color=AMBER, linewidth=1.5, linestyle="--", label="Co-60 Component (t½ = 5.27 yr)")
    ax2.plot(taus, curve["ni63_fraction"] * 100, color=PURPLE, linewidth=1.5, linestyle=":", label="Ni-63 Long-Lived Tail (t½ = 101 yr)")
    ax2.plot(taus, curve["rad_cost_multiplier"] * 100, color=BLUE, linewidth=2.5, label="Rad D&D Cost Index (α=0.25, ±band)")
    ax2.fill_between(taus, curve["rad_cost_mult_alpha40"] * 100, curve["rad_cost_mult_alpha15"] * 100,
                     color=BLUE, alpha=0.13, label="Sensitivity Band α ∈ [0.15, 0.40]")

    ax2.axvspan(30, 60, color="#ECEFF4", alpha=0.55, zorder=0)
    ax2.axvline(30, color="#666666", linestyle="-.", linewidth=1.2)
    ax2.text(45, 43, "Years 30→60:\nOnly +2.4 pp dose drop\n(+0.4–1.0 pp cost drop)\nvs. $300M holding O&M",
             ha="center", va="center", fontsize=8.2, fontweight="bold", color=SLATE,
             bbox=dict(boxstyle="round,pad=0.33", facecolor="white", edgecolor="#AAAAAA", lw=0.8))

    be = p2["decay_physics"]["breakeven_summary"]["om_10m_yr"]
    ax2.text(2.2, 14, f"At $10M/yr SAFSTOR O&M:\n• Breakeven (r−g): +{be['breakeven_spread_pct']}%\n• Opt. wait at 2% NRC: {be['opt_tau_at_2pct_nrc']} yrs",
             fontsize=8.1, color="#222222",
             bbox=dict(boxstyle="round,pad=0.33", facecolor="#F0F6FA", edgecolor=BLUE, lw=0.8))

    ax2.set_title("B. Decay Physics & Dose-Sensitivity Band (α ∈ [0.15, 0.40])")
    ax2.set_xlabel("Deferral Horizon τ After Permanent Shutdown (Years)")
    ax2.set_ylabel("Percent of Initial Shutdown Value (%)")
    ax2.set_xlim(0, 60)
    ax2.set_ylim(0, 106)
    ax2.grid(axis="y")
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#EEEEEE", fontsize=7.6)

    fig.suptitle("Pricing Decommissioning Risk: Correlated Monte Carlo & Activation-Product Decay", fontsize=13.5, fontweight="bold", y=1.01)
    fig.text(0.01, -0.03, "Model: 50,000 Student-t (df=7) paths; μ_real_net=3.2%, σ_port=10.5%, σ_cost=16%, drift=+0.8%/yr; empirical ρ=0.778 inflates multi-year cost std 2.84× vs ρ=0. Dedicated SF trusts & Peach Bottom 1 sinking fund ($4.21M/yr) credited.", fontsize=7.6, color="#666666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_stochastic_risk_and_decay_phase.png", bbox_inches="tight")
    plt.close(fig)


def fig5_judgment_fund_snf() -> None:
    p3 = json.loads((OUT / "pillar3_summary.json").read_text(encoding="utf-8"))
    by_yr = pd.DataFrame(p3["annual_series"])
    by_yr["year"] = by_yr["year"].astype(int)
    fdf = pd.DataFrame(p3["top12_payees"]).head(7).copy()
    rec_tot = p3["recorded_counsel_total_b"]
    fdf["share_pct"] = fdf["total_b"] / rec_tot * 100.0
    fdf = fdf.sort_values("total_b", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.5), gridspec_kw={"width_ratios": [1.15, 1]})

    bars = ax1.bar(by_yr["year"], by_yr["total_m"], color=BLUE, alpha=0.82, edgecolor="white", linewidth=0.5, label="Annual Confirmed SNF Payouts ($M)")
    bars[-1].set_alpha(0.45)
    bars[-1].set_hatch("//")

    ax1.axhline(p3["steady_state_fy2011_2025_mean_m_yr"], color=SLATE, linestyle=":", linewidth=1.5,
                label=f"FY2011–25 Mean: ${p3['steady_state_fy2011_2025_mean_m_yr']:.0f}M/yr")

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    ax1_r.plot(by_yr["year"], by_yr["cum_b"], color=ORANGE, linewidth=2.6, marker="o", markersize=5, label="Cumulative Total ($B, Right Axis)")
    ax1_r.set_ylabel("Cumulative Payouts ($ Billions)", color=ORANGE, fontweight="bold")
    ax1_r.tick_params(axis="y", labelcolor=ORANGE)
    ax1_r.set_ylim(0, 14.5)

    ax1.set_title("A. Docket-Verified DOE SNF Judgment Fund Payouts")
    ax1.set_xlabel("Payment Calendar Year (2026 through Sept. 15)")
    ax1.set_ylabel("Annual Payouts ($ Millions)")
    ax1.set_xticks(by_yr["year"][::2])
    ax1.set_ylim(0, 1450)
    ax1.grid(axis="y")

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", edgecolor="#EEEEEE", fontsize=8.0)

    y = np.arange(len(fdf))
    colors = [ORANGE if "Morgan" in nm or "Pillsbury" in nm else BLUE for nm in fdf["counsel_norm"]]
    short_names = [
        nm.replace("Pillsbury Winthrop Shaw Pittman LLP", "Pillsbury Winthrop")
          .replace("Morgan, Lewis & Bockius LLP", "Morgan Lewis")
          .replace("Tennessee Valley Authority", "TVA (Direct)")
          .replace("Balch & Bingham LLP", "Balch & Bingham")
          .replace("Entergy Services (Direct)", "Entergy (Direct)")
          .replace("Pacific Gas & Electric Co. (Direct)", "PG&E (Direct)")
        for nm in fdf["counsel_norm"]
    ]
    ax2.barh(y, fdf["total_b"], color=colors, alpha=0.88, edgecolor="white")
    for i, r in enumerate(fdf.itertuples()):
        ax2.text(r.total_b + 0.08, i, f"${r.total_b:.2f}B  ({r.share_pct:.1f}%)", va="center", fontsize=8.3, fontweight="bold", color="#222222")

    ax2.set_yticks(y)
    ax2.set_yticklabels(short_names, fontsize=9.1)
    ax2.set_xlim(0, 5.85)
    ax2.set_xlabel(f"Award Dollars Represented ($ Billions, of ${rec_tot:.2f}B Post-2012 Recorded)")
    ax2.set_title("B. Counsel Concentration & Cross-Agency Forensic Match")
    ax2.grid(axis="x")

    wc = p3["working_capital_and_overhead_estimates"]
    ax2.text(
        2.35, 0.75,
        f"Litigation Loop Friction:\n"
        f"• 2-yr float: ~${wc['implied_float_2yr_lag_b']:.2f}B (~${wc['annual_opp_cost_2yr_at_4p5pct_m']:.0f}M/yr drag)\n"
        f"• Unreimbursed 2025YE: ${wc['holtec_6_unreimbursed_2025ye_m']:.1f}M (HDI)\n"
        f"• Forensic link: Treasury #202405465\n"
        f"  ($7,469,999.56) = Fort Calhoun\n"
        f"  2024 DTF deposit ($7,469,999)!",
        fontsize=7.9, color="#222222",
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#FFF8F0", edgecolor=ORANGE, lw=0.9),
    )

    fig.suptitle("The Federal Spent-Fuel Litigation Loop: U.S. Treasury Judgment Fund Audit (2008–2026)", fontsize=13.5, fontweight="bold", y=1.01)
    fig.text(0.01, -0.03, "Source: U.S. Treasury Fiscal Data API (756 DOE rows; 473 docket-verified SNF express-contract awards after excluding $600M South Carolina MOX & $375.4M Rocky Flats implied-contract settlements; $11.34B through FY25 / $11.97B through Sept 2026).", fontsize=7.5, color="#666666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_judgment_fund_snf.png", bbox_inches="tight")
    plt.close(fig)


def fig6_cross_operator_benchmarks() -> None:
    var = pd.read_csv(PROC / "decom_5082_variance_pairs.csv")
    bench = pd.read_csv(PROC / "decom_5082_completed_benchmarks.csv")
    p1 = json.loads((OUT / "pillar1_summary.json").read_text(encoding="utf-8"))

    v_act = var[~((var["plant"] == "Palisades") & (var["spend_year"] >= 2024))].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Left: Forecast error strip + mean/95% bootstrap CI across all 5 operator groups
    order = ["Private_EnergySolutions", "Private_Holtec", "Utility_DECON", "Private_NorthStar", "Utility_SAFSTOR"]
    labels = ["EnergySolutions\n(DECON, n=6)", "Holtec / HDI\n(DECON, n=25)", "Utility DECON\n(Ft. Calhoun, n=5)", "NorthStar / ADP\n(DECON, n=6)", "Utility SAFSTOR\n(MS1 & DA, n=7)"]
    g_colors = [PURPLE, BLUE, AMBER, TEAL, SLATE]

    stats_map = {d["operator_group"]: d for d in p1["pillar_1c_variance_and_correlation"]["by_operator_group"]}
    rng = np.random.default_rng(7)
    for idx, (grp, col) in enumerate(zip(order, g_colors)):
        pts = v_act[v_act["operator_group"] == grp]["total_err_pct"].dropna().values
        jitter = rng.uniform(-0.14, 0.14, size=len(pts))
        ax1.scatter(pts, np.full_like(pts, idx) + jitter, color=col, alpha=0.55, s=38, zorder=2)
        st = stats_map[grp]
        ci_l, ci_h = st["boot_95ci_pct"]
        ax1.plot([ci_l, ci_h], [idx, idx], color="#111111", linewidth=2.4, zorder=3)
        ax1.scatter([st["mean_err_pct"]], [idx], color=col, edgecolor="#111111", linewidth=1.3, s=95, marker="D", zorder=4)

    ax1.axvline(0.0, color="#444444", linestyle="--", linewidth=1.2, zorder=1)
    ax1.set_yticks(np.arange(len(order)))
    ax1.set_yticklabels(labels, fontsize=9.0)
    ax1.set_xlim(-95, 108)
    ax1.set_xlabel("Annual Actual vs. Forecast Spend Error (%, Diamonds = Mean ± 95% CI)")
    ax1.set_title("A. Forecast Error Across Operator Models (N=49 Pairs)")
    ax1.grid(axis="x")

    ax1.text(
        14, 3.25,
        "• Across 4 DECON groups:\n  Kruskal-Wallis H = 2.21, p = 0.530\n  (volatility is structural,\n  not firm-specific!)\n• DECON vs. SAFSTOR: p = 0.00028",
        fontsize=8.0, color="#222222",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8F9FA", edgecolor="#AAAAAA", lw=0.9),
    )

    # Right: Cost per MW_th across completed & active teardowns
    b = bench.sort_values("eac_per_mwt_usd_k", ascending=True).reset_index(drop=True)
    yb = np.arange(len(b))
    op_c = {"Private_EnergySolutions": PURPLE, "Private_Holtec": BLUE, "Private_NorthStar": TEAL, "Utility_DECON": AMBER}
    bcols = [op_c.get(g, SLATE) for g in b["operator_group"]]
    bars = ax2.barh(yb, b["eac_per_mwt_usd_k"], height=0.64, color=bcols, alpha=0.88)
    for bar, st in zip(bars, b["status"]):
        if "Completed" in st:
            bar.set_edgecolor("#111111")
            bar.set_linewidth(1.3)

    for i, r in b.iterrows():
        short_st = "Done" if "Completed" in r["status"] else ("~Done" if "Near" in r["status"] else "Active")
        ax2.text(r["eac_per_mwt_usd_k"] + 10, i, f"${r['eac_per_mwt_usd_k']:.0f}k/MWt  (${r['eac_rad_sr_m']:.0f}M, {short_st})",
                 va="center", fontsize=8.0, fontweight="bold", color="#222222")

    short_p = [p.replace(" (Completed DECON)", " ★") for p in b["plant"]]
    ax2.set_yticks(yb)
    ax2.set_yticklabels(short_p, fontsize=9.0)
    ax2.set_xlim(0, 910)
    ax2.set_xlabel("Radiological + Site Restoration EAC per Thermal Megawatt ($k / MWt)")
    ax2.set_title("B. Realized & Projected D&D Cost Intensity ($k / MWt)")
    ax2.grid(axis="x")

    handles = [
        Line2D([0], [0], marker="s", color="w", label="EnergySolutions", markerfacecolor=PURPLE, markersize=8),
        Line2D([0], [0], marker="s", color="w", label="Holtec", markerfacecolor=BLUE, markersize=8),
        Line2D([0], [0], marker="s", color="w", label="NorthStar", markerfacecolor=TEAL, markersize=8),
        Line2D([0], [0], marker="s", color="w", label="Utility (OPPD)", markerfacecolor=AMBER, markersize=8),
    ]
    ax2.legend(handles=handles, loc="lower right", frameon=True, facecolor="white", edgecolor="#EEEEEE", fontsize=8.0, ncol=2)

    fig.suptitle("Cross-Operator Governance Comparison: Forecast Volatility & Cost Efficiency", fontsize=13.5, fontweight="bold", y=1.01)
    fig.text(0.01, -0.03, "Source: Verified 10 CFR 50.82(a)(8) filings (2020–2026). ★ = Completed NRC Part 50 reactor teardowns (Zion ML23094A132, La Crosse ML23074A055). Excludes spent-fuel storage to compare physical plant D&D apples-to-apples.", fontsize=7.6, color="#666666")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig6_cross_operator_benchmarks.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    fns = [
        fig1_operating_formula_vs_ssce,
        fig2_nrc_headline_vs_allin,
        fig3_realized_spend_and_correlation,
        fig4_stochastic_risk_and_decay_phase,
        fig5_judgment_fund_snf,
        fig6_cross_operator_benchmarks,
    ]
    for fn in fns:
        fn()
        fname = f"{fn.__name__}.png"
        shutil.copy2(FIG_DIR / fname, ART_FIG_DIR / fname)
        print(f"Generated and copied {fname}")
    print(f"All 6 figures saved to {FIG_DIR} and {ART_FIG_DIR}")


if __name__ == "__main__":
    main()
