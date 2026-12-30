"""Build verified multi-year 10 CFR 50.82(a)(8) panel dataset (2018-2026) covering
100% of commercial U.S. power reactors in NRC decommissioning oversight (19/19 units
in SECY-26-0017 Table 2, plus Zion 1-2 post-teardown ISFSI and completed DECON benchmarks).

Operator groups covered:
1. Private_Holtec (2022-2026 filings; actuals back to 2019):
   Oyster Creek, Pilgrim, Indian Point 1, Indian Point 2, Indian Point 3, Palisades
2. Private_EnergySolutions (2023-2026 filings + PDF Table 1 extractions):
   Kewaunee, Three Mile Island 2, plus completed teardowns Zion 1-2 & La Crosse
3. Private_NorthStar (2020-2026 filings):
   Crystal River 3 (ADP CR3), Vermont Yankee
4. Utility_DECON (2018-2026 filings):
   San Onofre 1, San Onofre 2, San Onofre 3, Fort Calhoun (OPPD)
5. Utility_SAFSTOR (2023-2026 filings):
   Millstone 1 (Dominion), Duane Arnold (NextEra), Dresden 1 (Constellation),
   Peach Bottom 1 (Constellation), Three Mile Island 1 / Crane (Constellation),
   plus Zion 1-2 ISFSI (Constellation post-partial-site-release ISFSI control)

Outputs:
- data/processed/decom_5082_latest_2025ye.csv        (20-site 12/31/2025 cross-section)
- data/processed/decom_5082_dce_revisions.csv        (multi-year DCE & trust trajectories)
- data/processed/decom_5082_annual_spend.csv         (year-by-year realized spend)
- data/processed/decom_5082_variance_pairs.csv       (prior-year forecast vs actual pairs)
- data/processed/decom_5082_completed_benchmarks.csv (completed/near-complete D&D cost/MWt)
- data/processed/decom_5082_provenance.json          (accession numbers & methodological notes)
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "filings_5082"
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)


def load_text(acc: str) -> str:
    return json.loads((RAW / f"{acc}.json").read_text(encoding="utf-8"))["document"].get("content") or ""


def parse_num(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.replace("$", "").replace(",", "").replace("M", "").replace("m", "").strip()
    s = s.replace(" ", "")
    if not s or s in ("-", "—", "N/A", "."):
        return None
    if s.startswith("(") and s.endswith(")"):
        return -float(s[1:-1])
    s = s.rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None


def parse_all_holtec() -> tuple[list[dict], list[dict], list[dict]]:
    filings = [
        (2022, "ML22084A059"),
        (2023, "ML23090A140"),
        (2024, "ML24089A117"),
        (2025, "ML25090A172"),
        (2026, "ML26085A513"),
    ]
    site_specs = [
        ("Oyster Creek", ["oyster creek"], "05000219", 1930, "BWR"),
        ("Pilgrim", ["pilgrim"], "05000293", 2028, "BWR"),
        ("Indian Point 1", ["indian point unit 1", "indian point nuclear generating station unit 1", "table 1a"], "05000003", 615, "PWR"),
        ("Indian Point 2", ["indian point unit 2", "indian point nuclear generating station unit 2", "table 1b"], "05000247", 3216, "PWR"),
        ("Indian Point 3", ["indian point unit 3", "indian point nuclear generating station unit 3", "table 1c"], "05000286", 3216, "PWR"),
        ("Palisades", ["palisades"], "05000255", 2565, "PWR"),
    ]
    dce_rows, spend_rows, var_rows = [], [], []

    for fyr, acc in filings:
        txt = load_text(acc)
        as_of_yr = fyr - 1
        matches = list(re.finditer(r"Summary Information as of December 31,\s*20\d{2}", txt, re.I))
        for m in matches:
            hdr = txt[max(0, m.start() - 180) : m.start() + 30].lower()
            matched_spec = None
            for spec in site_specs:
                if any(k in hdr for k in spec[1]):
                    matched_spec = spec
                    break
            if not matched_spec:
                continue
            sname, _, docket, mw_th, rtype = matched_spec
            end_idx = txt.find("Annual Decommissioning Cash Flow", m.start())
            if end_idx == -1 or end_idx - m.start() > 4500:
                end_idx = m.start() + 4000
            block = txt[m.start() : end_idx]

            m_bal = re.search(rf"{as_of_yr}\s+Decommissioning Trust\s+\$?\s*([\d,]+\.?\d*)\s*\.?\s*M?", block, re.I)
            if not m_bal:
                m_bal = re.search(r"Decommissioning Trust\s+\$?\s*([\d,]+\.?\d*)\s*\.?\s*M?", block, re.I)
            dtf_bal = parse_num(m_bal.group(1)) if m_bal else None

            annual_spends = []
            exp_start = block.find("Since License Transfer")
            if exp_start == -1:
                exp_start = block.find("Decommissioning Expenditures")
            exp_end = block.find("Prior Year Expenditures")
            if exp_start != -1 and exp_end != -1:
                eb = block[exp_start:exp_end]
                row_pat = re.compile(
                    r"\b(20\d{2})\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)"
                )
                for rm in row_pat.finditer(eb):
                    yr = int(rm.group(1))
                    if 2015 <= yr <= as_of_yr:
                        annual_spends.append({
                            "year": yr,
                            "rad_m": parse_num(rm.group(2)),
                            "sf_m": parse_num(rm.group(3)),
                            "sr_m": parse_num(rm.group(4)),
                            "total_m": parse_num(rm.group(5)),
                        })

            v = {}
            var_start = block.find("Prior Year Expenditures")
            rem_start = block.find("Remaining Decommissioning Estimated Cost")
            if var_start != -1 and rem_start != -1:
                vb = block[var_start:rem_start]
                m_est = re.search(
                    rf"{as_of_yr}\s+Estimat\w*\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)",
                    vb, re.I
                )
                m_act = re.search(
                    rf"{as_of_yr}\s+Actuals?\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)\s+"
                    r"(\$?-?[\d,]*\.?\d+M?)",
                    vb, re.I
                )
                if m_est:
                    v["est_rad_m"] = parse_num(m_est.group(1))
                    v["est_sf_m"] = parse_num(m_est.group(2))
                    v["est_sr_m"] = parse_num(m_est.group(3))
                    v["est_total_m"] = parse_num(m_est.group(4))
                if m_act:
                    v["act_rad_m"] = parse_num(m_act.group(1))
                    v["act_sf_m"] = parse_num(m_act.group(2))
                    v["act_sr_m"] = parse_num(m_act.group(3))
                    v["act_total_m"] = parse_num(m_act.group(4))

            rem = {}
            if rem_start != -1:
                rb = block[rem_start : rem_start + 500]
                m_rem = re.search(
                    r"\b(20\d{2})\s+"
                    r"(\$[\d,]*\.?\d+M?)\s+"
                    r"(\$[\d,]*\.?\d+M?)\s+"
                    r"(\$[\d,]*\.?\d+M?)\s+"
                    r"(\$[\d,]*\.?\d+M?)",
                    rb,
                )
                if m_rem:
                    rem = {
                        "rad_m": parse_num(m_rem.group(2)),
                        "sf_m": parse_num(m_rem.group(3)),
                        "sr_m": parse_num(m_rem.group(4)),
                        "total_m": parse_num(m_rem.group(5)),
                    }

            m_unr = re.search(r"\$?([\d,]+\.?\d*)M\s+(?:of|in)\s+incurred\s+costs?\s+have\s+not\s+been\s+reimbursed", block, re.I)
            unr = (parse_num(m_unr.group(1)) or 0.0) if m_unr else 0.0

            if dtf_bal is not None and rem:
                dce_rows.append({
                    "plant": sname,
                    "docket": docket,
                    "operator_group": "Private_Holtec",
                    "strategy": "DECON" if not (sname == "Palisades" and fyr == 2026) else "Restart_2025",
                    "reactor_type": rtype,
                    "mw_th": mw_th,
                    "filing_year": fyr,
                    "as_of_year": as_of_yr,
                    "dtf_balance_m": dtf_bal,
                    "sf_trust_balance_m": 0.0,
                    "remaining_rad_m": rem.get("rad_m"),
                    "remaining_sf_m": rem.get("sf_m"),
                    "remaining_sr_m": rem.get("sr_m"),
                    "remaining_total_m": rem.get("total_m"),
                    "unreimbursed_m": unr,
                    "accession_number": acc,
                })

            if v.get("est_total_m") is not None and v.get("act_total_m") is not None:
                var_rows.append({
                    "plant": sname,
                    "docket": docket,
                    "operator_group": "Private_Holtec",
                    "strategy": "DECON",
                    "reactor_type": rtype,
                    "mw_th": mw_th,
                    "spend_year": as_of_yr,
                    "est_rad_m": v.get("est_rad_m"),
                    "est_sf_m": v.get("est_sf_m"),
                    "est_sr_m": v.get("est_sr_m"),
                    "est_total_m": v.get("est_total_m"),
                    "act_rad_m": v.get("act_rad_m"),
                    "act_sf_m": v.get("act_sf_m"),
                    "act_sr_m": v.get("act_sr_m"),
                    "act_total_m": v.get("act_total_m"),
                    "accession_number": acc,
                })

            if fyr == 2026:
                for sp in annual_spends:
                    spend_rows.append({
                        "plant": sname,
                        "docket": docket,
                        "operator_group": "Private_Holtec",
                        "reactor_type": rtype,
                        "mw_th": mw_th,
                        "spend_year": sp["year"],
                        "rad_m": sp["rad_m"],
                        "sf_m": sp["sf_m"],
                        "sr_m": sp["sr_m"],
                        "total_m": sp["total_m"],
                        "accession_number": acc,
                    })

    return dce_rows, spend_rows, var_rows


def parse_energysolutions() -> tuple[list[dict], list[dict], list[dict]]:
    """Verified Table 1 values extracted directly from official NRC ADAMS PDF filings
    stored in data/raw/pdfs_5082/ (embedded-image tables in ADAMS):
      - Kewaunee: ML24080A070.pdf (p.5), ML25211A291.pdf (p.6), ML26085A231.pdf (p.5)
      - TMI-2:    ML24092A001.pdf (p.5), ML25090A214.pdf (p.5), ML26090A336.pdf (p.6)
    """
    dce_rows = [
        # Kewaunee (05000305, PWR, 1772 MWt)
        # Note: 2024 & 2025 filings report Remaining SF net of assumed DOE recoveries;
        # 2026 filing (ML26085A231) discloses switch to gross SF without netting DOE recoveries.
        {
            "plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1772,
            "filing_year": 2024, "as_of_year": 2023,
            "dtf_balance_m": 801.4, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": 636.0, "remaining_sf_m": 65.7, "remaining_sr_m": 41.0, "remaining_total_m": 742.7,
            "unreimbursed_m": 0.0, "accession_number": "ML24080A070",
        },
        {
            "plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1772,
            "filing_year": 2025, "as_of_year": 2024,
            "dtf_balance_m": 752.4, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": 524.0, "remaining_sf_m": 154.3, "remaining_sr_m": 34.5, "remaining_total_m": 712.8,
            "unreimbursed_m": 0.0, "accession_number": "ML25211A291",
        },
        {
            "plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1772,
            "filing_year": 2026, "as_of_year": 2025,
            "dtf_balance_m": 653.2, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": 441.2, "remaining_sf_m": 217.7, "remaining_sr_m": 18.5, "remaining_total_m": 677.4,
            "unreimbursed_m": 0.0, "accession_number": "ML26085A231",
        },
        # Three Mile Island 2 (05000320, PWR, 2772 MWt)
        # Note: 2024 & 2025 filings report SF net of DOE recovery (-$8.4M net credit in 2025);
        # 2026 filing (ML26090A336) reports gross SF ($113.4M).
        {
            "plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2772,
            "filing_year": 2024, "as_of_year": 2023,
            "dtf_balance_m": 784.7, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": 913.5, "remaining_sf_m": 0.6, "remaining_sr_m": 39.7, "remaining_total_m": 953.7,
            "unreimbursed_m": 0.0, "accession_number": "ML24092A001",
        },
        {
            "plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2772,
            "filing_year": 2025, "as_of_year": 2024,
            "dtf_balance_m": 794.6, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": 842.9, "remaining_sf_m": -8.4, "remaining_sr_m": 39.7, "remaining_total_m": 874.1,
            "unreimbursed_m": 0.0, "accession_number": "ML25090A214",
        },
        {
            "plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2772,
            "filing_year": 2026, "as_of_year": 2025,
            "dtf_balance_m": 789.2, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": 777.1, "remaining_sf_m": 113.4, "remaining_sr_m": 40.5, "remaining_total_m": 931.0,
            "unreimbursed_m": 0.0, "accession_number": "ML26090A336",
        },
    ]

    spend_rows = [
        # Kewaunee annual expenditures since license transfer (ML26085A231 Table 1)
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2022, "rad_m": 68.0, "sf_m": 9.2, "sr_m": 0.0, "total_m": 77.2, "accession_number": "ML26085A231"},
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2023, "rad_m": 81.6, "sf_m": 10.5, "sr_m": 0.0, "total_m": 92.1, "accession_number": "ML26085A231"},
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2024, "rad_m": 180.4, "sf_m": 10.4, "sr_m": 7.1, "total_m": 198.0, "accession_number": "ML26085A231"},
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2025, "rad_m": 147.4, "sf_m": 9.9, "sr_m": 9.6, "total_m": 166.9, "accession_number": "ML26085A231"},
        # TMI-2 annual expenditures (2020-2022 reported pooled as $134.8M; 2023-2025 annual from ML26090A336 Table 1)
        {"plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 2772, "spend_year": 2023, "rad_m": 67.6, "sf_m": 2.3, "sr_m": 0.0, "total_m": 69.9, "accession_number": "ML26090A336"},
        {"plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 2772, "spend_year": 2024, "rad_m": 103.9, "sf_m": 6.2, "sr_m": 0.0, "total_m": 110.1, "accession_number": "ML26090A336"},
        {"plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 2772, "spend_year": 2025, "rad_m": 99.9, "sf_m": 1.3, "sr_m": 0.0, "total_m": 101.2, "accession_number": "ML26090A336"},
    ]

    var_rows = [
        # Kewaunee 2023-2025 prior-year forecast vs actual pairs
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2023, "est_rad_m": 66.6, "est_sf_m": 10.3, "est_sr_m": 1.9, "est_total_m": 78.8, "act_rad_m": 81.6, "act_sf_m": 10.5, "act_sr_m": 0.0, "act_total_m": 92.1, "accession_number": "ML24080A070"},
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2024, "est_rad_m": 132.1, "est_sf_m": 11.4, "est_sr_m": 10.0, "est_total_m": 153.5, "act_rad_m": 180.4, "act_sf_m": 10.4, "act_sr_m": 7.1, "act_total_m": 198.0, "accession_number": "ML25211A291"},
        {"plant": "Kewaunee", "docket": "05000305", "operator_group": "Private_EnergySolutions", "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1772, "spend_year": 2025, "est_rad_m": 109.7, "est_sf_m": 10.8, "est_sr_m": 7.9, "est_total_m": 128.4, "act_rad_m": 147.4, "act_sf_m": 9.9, "act_sr_m": 9.6, "act_total_m": 166.9, "accession_number": "ML26085A231"},
        # TMI-2 2023-2025 prior-year forecast vs actual pairs
        {"plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions", "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2772, "spend_year": 2023, "est_rad_m": 76.0, "est_sf_m": 5.5, "est_sr_m": 0.0, "est_total_m": 81.5, "act_rad_m": 67.6, "act_sf_m": 2.3, "act_sr_m": 0.0, "act_total_m": 69.9, "accession_number": "ML24092A001"},
        {"plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions", "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2772, "spend_year": 2024, "est_rad_m": 79.0, "est_sf_m": 6.2, "est_sr_m": 0.0, "est_total_m": 85.2, "act_rad_m": 103.9, "act_sf_m": 6.2, "act_sr_m": 0.0, "act_total_m": 110.1, "accession_number": "ML25090A214"},
        {"plant": "Three Mile Island 2", "docket": "05000320", "operator_group": "Private_EnergySolutions", "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2772, "spend_year": 2025, "est_rad_m": 90.9, "est_sf_m": 8.4, "est_sr_m": 0.0, "est_total_m": 99.3, "act_rad_m": 99.9, "act_sf_m": 1.3, "act_sr_m": 0.0, "act_total_m": 101.2, "accession_number": "ML26090A336"},
    ]

    return dce_rows, spend_rows, var_rows


def parse_northstar() -> tuple[list[dict], list[dict], list[dict]]:
    """Parse NorthStar / ADP multi-year trajectories (2020-2026 filings) for:
      - Crystal River 3 (ML21088A290..ML26083A244): Attachment 1 + Table 2.1 (Rad+SR) + Table 3.1 (ISFSI) + Table 3.2 (SF)
      - Vermont Yankee  (ML20115E292..ML26089A362): Attachment 1 + Attachment 2 (SF)
    """
    dce_rows, spend_rows, var_rows = [], [], []

    # --- Crystal River 3 (2021-2026 filings -> 2020YE-2025YE) ---
    cr_specs = [
        # (fyr, acc, dtf_bal, isfsi_trust, rad_m, sr_m, isfsi_cost, sf_table32, spend_disb_m)
        (2021, "ML21088A290", 635.904, 3.854, 450.186, 40.042, 4.587, 279.143, 79.823),
        (2022, "ML22089A163", 559.359, 3.931, 348.123, 39.792, 4.587, 242.932, 104.891),
        (2023, "ML23088A387", 458.126, 4.010, 254.684, 34.572, 4.587, 234.425, 94.902),
        (2024, "ML24087A205", 422.671, 4.090, 173.042, 33.517, 4.587, 212.575, 77.480),
        (2025, "ML25087A183", 331.357, 4.172, 77.083, 37.580, 4.587, 195.565, 83.926),
        (2026, "ML26083A244", 321.115, 4.384, 48.592, 25.836, 4.587, 207.516, 60.467),
    ]
    for fyr, acc, bal, isfsi_tr, rad, sr, isfsi_c, sf_c, sp_tot in cr_specs:
        as_of = fyr - 1
        sf_all = round(isfsi_c + sf_c, 3)
        tot = round(rad + sr + sf_all, 3)
        dce_rows.append({
            "plant": "Crystal River 3", "docket": "05000302", "operator_group": "Private_NorthStar",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2609,
            "filing_year": fyr, "as_of_year": as_of,
            "dtf_balance_m": round(bal, 2), "sf_trust_balance_m": round(isfsi_tr, 2),
            "remaining_rad_m": round(rad, 2), "remaining_sf_m": round(sf_all, 2),
            "remaining_sr_m": round(sr, 2), "remaining_total_m": round(tot, 2),
            "unreimbursed_m": 0.0, "accession_number": acc,
        })
        spend_rows.append({
            "plant": "Crystal River 3", "docket": "05000302", "operator_group": "Private_NorthStar",
            "reactor_type": "PWR", "mw_th": 2609, "spend_year": as_of,
            "rad_m": None, "sf_m": None, "sr_m": None, "total_m": round(sp_tot, 2),
            "accession_number": acc,
        })

    # CR3 2023-2025 forecast vs actual (combining Attachment 1 Note 3 Rad+SR and Table 3.2 Note SF)
    cr_vars = [
        # (yr, acc, est_rad, est_sf, est_sr, act_rad, act_sf, act_sr)
        (2023, "ML24087A205", 94.344, 10.531, 1.055, 81.642, 9.739, 1.055),
        (2024, "ML25087A183", 90.259, 7.016, 1.693, 90.202, 5.800, 1.693),
        (2025, "ML26083A244", 52.602, 6.449, 5.988, 34.248, 6.680, 5.988),
    ]
    for yr, acc, er, esf, esr, ar, asf, asr in cr_vars:
        var_rows.append({
            "plant": "Crystal River 3", "docket": "05000302", "operator_group": "Private_NorthStar",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 2609, "spend_year": yr,
            "est_rad_m": round(er, 3), "est_sf_m": round(esf, 3), "est_sr_m": round(esr, 3),
            "est_total_m": round(er + esf + esr, 3),
            "act_rad_m": round(ar, 3), "act_sf_m": round(asf, 3), "act_sr_m": round(asr, 3),
            "act_total_m": round(ar + asf + asr, 3),
            "accession_number": acc,
        })

    # --- Vermont Yankee (2020-2026 filings -> 2019YE-2025YE) ---
    vy_specs = [
        # (fyr, acc, dtf_bal, rad_mfa, isfsi_ob, sf_sched, sp_rad, sp_sf, sp_tot)
        (2020, "ML20115E292", 443.967, 420.537, 3.454, 272.236, 84.267, 11.141, 95.408),
        (2021, "ML21106A269", 388.025, 348.316, 3.454, 288.739, 76.735, 4.241, 80.976),
        (2022, "ML22083A066", 305.372, 264.828, 3.454, 286.422, 83.848, 4.241, 88.089),
        (2023, "ML23089A136", 219.839, 184.247, 3.454, 276.477, 80.581, 4.241, 84.822),
        (2024, "ML24087A223", 159.968, 118.790, 3.454, 276.477, 65.099, 4.241, 69.340),
        (2025, "ML25091A007", 113.811, 71.568, 3.454, 266.477, 50.676, 4.241, 54.917),
        # Note: ML26089A362 Note 2 had typo "$35,350M LT"; actual variance table shows $39.590M LT + $4.241M SF = $43.831M
        (2026, "ML26089A362", 93.379, 36.251, 3.454, 266.477, 39.590, 4.241, 43.831),
    ]
    for fyr, acc, bal, rad, isfsi_c, sf_c, sr_sp, sf_sp, tot_sp in vy_specs:
        as_of = fyr - 1
        sf_all = round(isfsi_c + sf_c, 3)
        dce_rows.append({
            "plant": "Vermont Yankee", "docket": "05000271", "operator_group": "Private_NorthStar",
            "strategy": "DECON", "reactor_type": "BWR", "mw_th": 1912,
            "filing_year": fyr, "as_of_year": as_of,
            "dtf_balance_m": round(bal, 2), "sf_trust_balance_m": 0.0,
            "remaining_rad_m": round(rad, 2), "remaining_sf_m": round(sf_all, 2),
            "remaining_sr_m": 0.0,  # Included in prompt DECON MFA contract scope
            "remaining_total_m": round(rad + sf_all, 2),
            "unreimbursed_m": 0.0, "accession_number": acc,
        })
        spend_rows.append({
            "plant": "Vermont Yankee", "docket": "05000271", "operator_group": "Private_NorthStar",
            "reactor_type": "BWR", "mw_th": 1912, "spend_year": as_of,
            "rad_m": round(sr_sp, 2), "sf_m": round(sf_sp, 2), "sr_m": 0.0, "total_m": round(tot_sp, 2),
            "accession_number": acc,
        })

    # VY 2023-2025 forecast vs actual pairs (Note 3 + Actual vs Forecast Variance Report)
    vy_vars = [
        (2023, "ML24087A223", 79.179, 4.241, 69.898, 4.241),  # Total est $83.420M vs incurred $74.139M
        (2024, "ML25091A007", 57.434, 4.241, 54.191, 4.241),  # Total est $61.675M vs incurred $58.432M
        (2025, "ML26089A362", 31.109, 4.241, 39.590, 4.241),  # Total est $35.350M vs incurred $43.831M (+$8.481M!)
    ]
    for yr, acc, er, esf, ar, asf in vy_vars:
        var_rows.append({
            "plant": "Vermont Yankee", "docket": "05000271", "operator_group": "Private_NorthStar",
            "strategy": "DECON", "reactor_type": "BWR", "mw_th": 1912, "spend_year": yr,
            "est_rad_m": round(er, 3), "est_sf_m": round(esf, 3), "est_sr_m": 0.0,
            "est_total_m": round(er + esf, 3),
            "act_rad_m": round(ar, 3), "act_sf_m": round(asf, 3), "act_sr_m": 0.0,
            "act_total_m": round(ar + asf, 3),
            "accession_number": acc,
        })

    return dce_rows, spend_rows, var_rows


def parse_songs() -> tuple[list[dict], list[dict]]:
    """Parse San Onofre Units 1, 2, 3 across 2018-2026 (9 consecutive annual filings)."""
    filings = [
        (2018, "ML18082A367"),
        (2019, "ML19081A119"),
        (2020, "ML20079J032"),
        (2021, "ML21091A037"),
        (2022, "ML22084A055"),
        (2023, "ML23094A127"),
        (2024, "ML24094A064"),
        (2025, "ML25091A067"),
        (2026, "ML26085A234"),
    ]
    dce_rows, spend_rows = [], []

    for fyr, acc in filings:
        as_of = fyr - 1
        txt = load_text(acc)
        rem_bal_idx = txt.find("Remaining balance of decommissioning funds")
        bals = [None, None, None]
        if rem_bal_idx != -1:
            bsub = txt[rem_bal_idx : rem_bal_idx + 1200]
            m_tot = re.findall(r"TOTAL\s+\$\s*([\d,. ]+)\s*million\s+\$\s*([\d,. ]+)\s*million\s+\$\s*([\d,. ]+)\s*million", bsub, re.I)
            if m_tot:
                bals = [parse_num(x) for x in m_tot[0]]

        rc_idx = txt.find("costs to complete decommissioning as")
        if rc_idx == -1:
            rc_idx = txt.find("estimate of the costs to complete")
        r_rad = r_sf = r_isfsi = r_sr = r_tot = [None, None, None]
        if rc_idx != -1:
            rsub = txt[rc_idx : rc_idx + 1600]
            if rsub.find("License Termination") < rsub.find("Spent Fuel Management") < rsub.find("Site Restoration"):
                all_m = re.findall(r"\$\s*([\d,. ]+)\s*million", rsub, re.I)
                if len(all_m) >= 15:
                    nums = [parse_num(x) or 0.0 for x in all_m[:15]]
                    if abs(sum(nums[:4]) - nums[4]) < 2.0 and abs(sum(nums[5:9]) - nums[9]) < 2.0:
                        r_rad = [nums[0], nums[5], nums[10]]
                        r_sf = [nums[1], nums[6], nums[11]]
                        r_isfsi = [nums[2], nums[7], nums[12]]
                        r_sr = [nums[3], nums[8], nums[13]]
                        r_tot = [nums[4], nums[9], nums[14]]
                    else:
                        r_rad = nums[0:3]
                        r_sf = nums[3:6]
                        r_isfsi = nums[6:9]
                        r_sr = nums[9:12]
                        r_tot = nums[12:15]

        sp_idx = txt.find("amount spent on decommissioning (calendar")
        if sp_idx == -1:
            sp_idx = txt.find(f"year {as_of})")
        s_rad = s_sf = s_isfsi = s_sr = s_tot = [None, None, None]
        if sp_idx != -1:
            ssub = txt[sp_idx : sp_idx + 1100]
            all_s = re.findall(r"\$\s*([\d,. ]+)\s*million", ssub, re.I)
            if len(all_s) >= 15:
                nums = [parse_num(x) or 0.0 for x in all_s[:15]]
                if abs(sum(nums[:4]) - nums[4]) < 2.0 and abs(sum(nums[5:9]) - nums[9]) < 2.0:
                    s_rad = [nums[0], nums[5], nums[10]]
                    s_sf = [nums[1], nums[6], nums[11]]
                    s_isfsi = [nums[2], nums[7], nums[12]]
                    s_sr = [nums[3], nums[8], nums[13]]
                    s_tot = [nums[4], nums[9], nums[14]]
                elif abs(sum(nums[:4]) - nums[4]) < 2.0 and abs(nums[5] + nums[7] + nums[9] + nums[11] - nums[13]) < 2.0:
                    s_rad = [nums[0], nums[5], nums[6]]
                    s_sf = [nums[1], nums[7], nums[8]]
                    s_isfsi = [nums[2], nums[9], nums[10]]
                    s_sr = [nums[3], nums[11], nums[12]]
                    s_tot = [nums[4], nums[13], nums[14]]
                else:
                    s_rad = nums[0:3]
                    s_sf = nums[3:6]
                    s_isfsi = nums[6:9]
                    s_sr = nums[9:12]
                    s_tot = nums[12:15]

        units = [
            ("San Onofre 1", "05000206", 1347, "PWR"),
            ("San Onofre 2", "05000361", 3438, "PWR"),
            ("San Onofre 3", "05000362", 3438, "PWR"),
        ]
        for ui, (uname, dk, mw, rt) in enumerate(units):
            if bals[ui] is not None and r_tot[ui] is not None:
                sf_plus_isfsi = round((r_sf[ui] or 0.0) + (r_isfsi[ui] or 0.0), 2)
                dce_rows.append({
                    "plant": uname, "docket": dk, "operator_group": "Utility_DECON",
                    "strategy": "DECON", "reactor_type": rt, "mw_th": mw,
                    "filing_year": fyr, "as_of_year": as_of,
                    "dtf_balance_m": bals[ui], "sf_trust_balance_m": 0.0,
                    "remaining_rad_m": r_rad[ui], "remaining_sf_m": sf_plus_isfsi,
                    "remaining_sr_m": r_sr[ui], "remaining_total_m": r_tot[ui],
                    "unreimbursed_m": 0.0, "accession_number": acc,
                })
            if s_tot[ui] is not None:
                spend_rows.append({
                    "plant": uname, "docket": dk, "operator_group": "Utility_DECON",
                    "reactor_type": rt, "mw_th": mw, "spend_year": as_of,
                    "rad_m": s_rad[ui],
                    "sf_m": round((s_sf[ui] or 0.0) + (s_isfsi[ui] or 0.0), 2),
                    "sr_m": s_sr[ui], "total_m": s_tot[ui],
                    "accession_number": acc,
                })

    return dce_rows, spend_rows


def parse_fort_calhoun_and_safstor() -> tuple[list[dict], list[dict], list[dict]]:
    """Multi-year Fort Calhoun (Utility_DECON, 2022-2026 filings) and Utility_SAFSTOR cohort:
      - Millstone 1 (2023-2026 filings)
      - Duane Arnold (2024-2026 filings)
      - Constellation fleet: Dresden 1, Peach Bottom 1, Three Mile Island 1 (Crane), Zion 1-2 ISFSI
    """
    dce_rows, spend_rows, var_rows = [], [], []

    # --- 1. Fort Calhoun (OPPD, 05000285, PWR, 1500 MWt, DECON) ---
    fc_dce_specs = [
        # (fyr, acc, bal, rad_lte, sf, sr, tot)
        (2022, "ML22090A078", 519.70, 494.39, 281.06, 34.30, 809.75),
        (2023, "ML23074A267", 534.90, 335.88, 328.55, 20.98, 685.41),
        (2024, "ML24067A209", 480.00, 236.39, 320.90, 18.06, 575.36),
        (2025, "ML25071A078", 403.66, 112.15, 322.57, 11.53, 446.25),
        (2026, "ML26064A108", 339.71, 52.93, 323.39, 5.87, 382.19),
    ]
    for fyr, acc, bal, rad, sf, sr, tot in fc_dce_specs:
        dce_rows.append({
            "plant": "Fort Calhoun", "docket": "05000285", "operator_group": "Utility_DECON",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1500,
            "filing_year": fyr, "as_of_year": fyr - 1,
            "dtf_balance_m": bal, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": rad, "remaining_sf_m": sf, "remaining_sr_m": sr, "remaining_total_m": tot,
            "unreimbursed_m": 0.0, "accession_number": acc,
        })

    # Fort Calhoun annual expenditures 2016-2025 (from ML26064A108 Attachment A; Decom column combines LTE+SR)
    fc_spends = [
        (2016, 0.57, 0.00, 0.57),
        (2017, 115.25, 4.48, 119.73),
        (2018, 83.85, 30.41, 114.25),
        (2019, 72.49, 17.38, 89.87),
        (2020, 109.97, 39.22, 149.19),
        (2021, 131.05, 7.86, 138.91),
        (2022, 138.05, 9.67, 147.72),
        (2023, 103.50, 9.22, 112.73),
        (2024, 92.76, 6.00, 98.75),
        (2025, 79.34, 5.99, 85.33),
    ]
    for yr, dec_m, sf_m, tot_m in fc_spends:
        spend_rows.append({
            "plant": "Fort Calhoun", "docket": "05000285", "operator_group": "Utility_DECON",
            "reactor_type": "PWR", "mw_th": 1500, "spend_year": yr,
            "rad_m": dec_m, "sf_m": sf_m, "sr_m": 0.0, "total_m": tot_m,
            "accession_number": "ML26064A108",
        })

    # Fort Calhoun 2021-2025 prior-year forecast vs actual pairs
    fc_vars = [
        (2021, "ML22090A078", 96.461, 9.933, 131.053, 7.855),
        (2022, "ML23074A267", 128.210, 7.157, 138.051, 9.667),
        (2023, "ML24067A209", 114.823, 6.604, 103.503, 9.222),
        (2024, "ML25071A078", 125.453, 6.427, 92.757, 5.995),
        (2025, "ML26064A108", 100.064, 7.569, 79.337, 5.992),
    ]
    for yr, acc, edec, esf, adec, asf in fc_vars:
        var_rows.append({
            "plant": "Fort Calhoun", "docket": "05000285", "operator_group": "Utility_DECON",
            "strategy": "DECON", "reactor_type": "PWR", "mw_th": 1500, "spend_year": yr,
            "est_rad_m": edec, "est_sf_m": esf, "est_sr_m": 0.0, "est_total_m": round(edec + esf, 3),
            "act_rad_m": adec, "act_sf_m": asf, "act_sr_m": 0.0, "act_total_m": round(adec + asf, 3),
            "accession_number": acc,
        })

    # --- 2. Millstone 1 (Dominion, 05000245, BWR, 2011 MWt, SAFSTOR) ---
    ms_specs = [
        # (fyr, acc, adj_bal, rad, sf, sr, tot, sp_rad, sp_sf, sp_tot, est_tot)
        (2023, "ML23089A372", 682.9, 417.9, 140.5, 8.7, 567.1, 1.4, 3.8, 5.1, 6.5),
        (2024, "ML24088A235", 799.8, 428.1, 139.6, 9.0, 576.8, 2.8, 4.1, 6.9, 9.2),
        (2025, "ML25093A222", 940.8, 624.9, 271.8, 19.2, 915.9, 1.2, 6.9, 8.1, 10.8),
        (2026, "ML26090A099", 1079.2, 636.6, 275.7, 19.6, 931.9, 0.1, 6.2, 6.3, 8.5),
    ]
    for fyr, acc, bal, rad, sf, sr, tot, spr, spsf, spt, est_t in ms_specs:
        as_of = fyr - 1
        dce_rows.append({
            "plant": "Millstone 1", "docket": "05000245", "operator_group": "Utility_SAFSTOR",
            "strategy": "SAFSTOR", "reactor_type": "BWR", "mw_th": 2011,
            "filing_year": fyr, "as_of_year": as_of,
            "dtf_balance_m": bal, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": rad, "remaining_sf_m": sf, "remaining_sr_m": sr, "remaining_total_m": tot,
            "unreimbursed_m": 0.0, "accession_number": acc,
        })
        spend_rows.append({
            "plant": "Millstone 1", "docket": "05000245", "operator_group": "Utility_SAFSTOR",
            "reactor_type": "BWR", "mw_th": 2011, "spend_year": as_of,
            "rad_m": spr, "sf_m": spsf, "sr_m": 0.0, "total_m": round(spr + spsf, 2),
            "accession_number": acc,
        })
        var_rows.append({
            "plant": "Millstone 1", "docket": "05000245", "operator_group": "Utility_SAFSTOR",
            "strategy": "SAFSTOR", "reactor_type": "BWR", "mw_th": 2011, "spend_year": as_of,
            "est_rad_m": None, "est_sf_m": None, "est_sr_m": None, "est_total_m": est_t,
            "act_rad_m": spr, "act_sf_m": spsf, "act_sr_m": 0.0, "act_total_m": spt,
            "accession_number": acc,
        })

    # --- 3. Duane Arnold (NextEra, 05000331, BWR, 1912 MWt, SAFSTOR -> RestartEval) ---
    da_specs = [
        (2024, "ML24071A056", "SAFSTOR", 606.73, 726.44, round(240.63 + 2.23, 2), 38.64, 1007.93, 3.41, 5.77, -0.03, 9.15, 5.96, 59.35, 65.30),
        (2025, "ML25084A051", "SAFSTOR", 694.03, 743.99, round(241.62 + 2.30, 2), 39.78, 1027.69, 2.94, 5.21, 0.00, 8.15, 3.94, 6.13, 10.07),
        (2026, "ML26083A301", "SAFSTOR_RestartEval", 780.89, 759.96, round(241.83 + 2.36, 2), 40.85, 1045.01, 2.03, 4.54, 0.00, 6.58, 4.05, 6.29, 10.34),
    ]
    for fyr, acc, strat, bal, rad, sf, sr, tot, spr, spsf, spsr, spt, er, esf, etot in da_specs:
        as_of = fyr - 1
        dce_rows.append({
            "plant": "Duane Arnold", "docket": "05000331", "operator_group": "Utility_SAFSTOR",
            "strategy": strat, "reactor_type": "BWR", "mw_th": 1912,
            "filing_year": fyr, "as_of_year": as_of,
            "dtf_balance_m": bal, "sf_trust_balance_m": 0.0,
            "remaining_rad_m": rad, "remaining_sf_m": sf, "remaining_sr_m": sr, "remaining_total_m": tot,
            "unreimbursed_m": 0.0, "accession_number": acc,
        })
        spend_rows.append({
            "plant": "Duane Arnold", "docket": "05000331", "operator_group": "Utility_SAFSTOR",
            "reactor_type": "BWR", "mw_th": 1912, "spend_year": as_of,
            "rad_m": spr, "sf_m": spsf, "sr_m": spsr, "total_m": spt,
            "accession_number": acc,
        })
        var_rows.append({
            "plant": "Duane Arnold", "docket": "05000331", "operator_group": "Utility_SAFSTOR",
            "strategy": strat, "reactor_type": "BWR", "mw_th": 1912, "spend_year": as_of,
            "est_rad_m": er, "est_sf_m": esf, "est_sr_m": 0.0, "est_total_m": etot,
            "act_rad_m": spr, "act_sf_m": spsf, "act_sr_m": spsr, "act_total_m": spt,
            "accession_number": acc,
        })

    # --- 4. Constellation Fleet (ML24082A195 [2023YE], ML25085A363/SECY-26-0017 [2024YE], ML26090A422 [2025YE]) ---
    constellation_dce = [
        # Dresden 1 (05000010, BWR, 700 MWt; Line 12 reports dedicated SF trust balance!)
        {"plant": "Dresden 1", "docket": "05000010", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "BWR", "mw_th": 700, "filing_year": 2024, "as_of_year": 2023, "dtf_balance_m": 448.81, "sf_trust_balance_m": 45.42, "remaining_rad_m": 337.90, "remaining_sf_m": 31.40, "remaining_sr_m": 0.0, "remaining_total_m": 369.30, "unreimbursed_m": 6.03, "accession_number": "ML24082A195"},
        {"plant": "Dresden 1", "docket": "05000010", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "BWR", "mw_th": 700, "filing_year": 2025, "as_of_year": 2024, "dtf_balance_m": 480.87, "sf_trust_balance_m": 48.80, "remaining_rad_m": 353.25, "remaining_sf_m": 32.83, "remaining_sr_m": 0.0, "remaining_total_m": 386.08, "unreimbursed_m": 0.0, "accession_number": "ML25085A363"},
        {"plant": "Dresden 1", "docket": "05000010", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "BWR", "mw_th": 700, "filing_year": 2026, "as_of_year": 2025, "dtf_balance_m": 519.65, "sf_trust_balance_m": 52.59, "remaining_rad_m": 357.56, "remaining_sf_m": 33.85, "remaining_sr_m": 0.0, "remaining_total_m": 391.42, "unreimbursed_m": 5.50, "accession_number": "ML26090A422"},
        # Peach Bottom 1 (05000171, HTGR, 115 MWt; shut down 1974, no spent fuel on site, external sinking fund $4.21M/yr)
        {"plant": "Peach Bottom 1", "docket": "05000171", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "HTGR", "mw_th": 115, "filing_year": 2024, "as_of_year": 2023, "dtf_balance_m": 162.29, "sf_trust_balance_m": 0.0, "remaining_rad_m": 249.65, "remaining_sf_m": 0.0, "remaining_sr_m": 0.0, "remaining_total_m": 249.65, "unreimbursed_m": 4.14, "accession_number": "ML24082A195"},
        {"plant": "Peach Bottom 1", "docket": "05000171", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "HTGR", "mw_th": 115, "filing_year": 2025, "as_of_year": 2024, "dtf_balance_m": 178.71, "sf_trust_balance_m": 0.0, "remaining_rad_m": 258.75, "remaining_sf_m": 0.0, "remaining_sr_m": 0.0, "remaining_total_m": 258.75, "unreimbursed_m": 0.0, "accession_number": "ML25085A363"},
        {"plant": "Peach Bottom 1", "docket": "05000171", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "HTGR", "mw_th": 115, "filing_year": 2026, "as_of_year": 2025, "dtf_balance_m": 202.47, "sf_trust_balance_m": 0.0, "remaining_rad_m": 319.28, "remaining_sf_m": 0.0, "remaining_sr_m": 0.0, "remaining_total_m": 319.28, "unreimbursed_m": 5.58, "accession_number": "ML26090A422"},
        # Three Mile Island 1 / Crane Clean Energy Center (05000289, PWR, 2568 MWt; SAFSTOR -> RestartEval)
        {"plant": "Three Mile Island 1", "docket": "05000289", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR", "reactor_type": "PWR", "mw_th": 2568, "filing_year": 2024, "as_of_year": 2023, "dtf_balance_m": 616.69, "sf_trust_balance_m": 0.0, "remaining_rad_m": 863.12, "remaining_sf_m": 93.91, "remaining_sr_m": 110.65, "remaining_total_m": 1067.69, "unreimbursed_m": 29.59, "accession_number": "ML24082A195"},
        {"plant": "Three Mile Island 1", "docket": "05000289", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR_RestartEval", "reactor_type": "PWR", "mw_th": 2568, "filing_year": 2025, "as_of_year": 2024, "dtf_balance_m": 633.08, "sf_trust_balance_m": 0.0, "remaining_rad_m": 892.18, "remaining_sf_m": 93.18, "remaining_sr_m": 114.97, "remaining_total_m": 1100.33, "unreimbursed_m": 0.0, "accession_number": "ML25085A363"},
        {"plant": "Three Mile Island 1", "docket": "05000289", "operator_group": "Utility_SAFSTOR", "strategy": "SAFSTOR_RestartEval", "reactor_type": "PWR", "mw_th": 2568, "filing_year": 2026, "as_of_year": 2025, "dtf_balance_m": 694.19, "sf_trust_balance_m": 0.0, "remaining_rad_m": 916.40, "remaining_sf_m": 92.46, "remaining_sr_m": 119.29, "remaining_total_m": 1128.15, "unreimbursed_m": 5.68, "accession_number": "ML26090A422"},
        # Zion 1-2 post-partial-site-release ISFSI (05000295, PWR, 6500 MWt combined; DECON completed Nov 2023 ML23286A309)
        {"plant": "Zion 1-2 ISFSI", "docket": "05000295", "operator_group": "Utility_ISFSI_PostDECON", "strategy": "ISFSI_Only", "reactor_type": "PWR", "mw_th": 6500, "filing_year": 2024, "as_of_year": 2023, "dtf_balance_m": 13.12, "sf_trust_balance_m": 48.40, "remaining_rad_m": 11.67, "remaining_sf_m": 169.68, "remaining_sr_m": 0.0, "remaining_total_m": 181.35, "unreimbursed_m": 0.0, "accession_number": "ML24082A195"},
        {"plant": "Zion 1-2 ISFSI", "docket": "05000295", "operator_group": "Utility_ISFSI_PostDECON", "strategy": "ISFSI_Only", "reactor_type": "PWR", "mw_th": 6500, "filing_year": 2026, "as_of_year": 2025, "dtf_balance_m": 14.26, "sf_trust_balance_m": 52.61, "remaining_rad_m": 12.58, "remaining_sf_m": 167.22, "remaining_sr_m": 0.0, "remaining_total_m": 179.80, "unreimbursed_m": 0.0, "accession_number": "ML26090A422"},
    ]
    dce_rows.extend(constellation_dce)

    return dce_rows, spend_rows, var_rows


def build_completed_and_active_cost_benchmarks() -> pd.DataFrame:
    """Compile cumulative spent + remaining radiological/DECON Estimate-at-Completion (EAC)
    per MW_th across completed and active U.S. commercial DECON teardowns.
    """
    rows = [
        # Completed EnergySolutions fixed-scope / license-transfer teardowns
        {"plant": "Zion 1-2 (Completed DECON)", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 6500, "status": "Completed_2023", "cum_rad_sr_spent_m": 662.2, "rem_rad_sr_m": 0.0, "eac_rad_sr_m": 662.2, "accession_number": "ML23094A132"},
        {"plant": "La Crosse (Completed DECON)", "operator_group": "Private_EnergySolutions", "reactor_type": "BWR", "mw_th": 165, "status": "Completed_2023", "cum_rad_sr_spent_m": 83.3, "rem_rad_sr_m": 0.0, "eac_rad_sr_m": 83.3, "accession_number": "ML23074A055"},
        # Active / near-complete DECON projects (as of 12/31/2025)
        {"plant": "Crystal River 3", "operator_group": "Private_NorthStar", "reactor_type": "PWR", "mw_th": 2609, "status": "NearComplete_2027", "cum_rad_sr_spent_m": 612.37, "rem_rad_sr_m": 74.43, "eac_rad_sr_m": 686.80, "accession_number": "ML26083A244"},
        {"plant": "Vermont Yankee", "operator_group": "Private_NorthStar", "reactor_type": "BWR", "mw_th": 1912, "status": "NearComplete_2026", "cum_rad_sr_spent_m": 510.82, "rem_rad_sr_m": 36.25, "eac_rad_sr_m": 547.07, "accession_number": "ML26089A362"},
        {"plant": "Fort Calhoun", "operator_group": "Utility_DECON", "reactor_type": "PWR", "mw_th": 1500, "status": "NearComplete_2026", "cum_rad_sr_spent_m": 926.83, "rem_rad_sr_m": 58.80, "eac_rad_sr_m": 985.63, "accession_number": "ML26064A108"},
        {"plant": "Oyster Creek", "operator_group": "Private_Holtec", "reactor_type": "BWR", "mw_th": 1930, "status": "Active_DECON", "cum_rad_sr_spent_m": 491.30, "rem_rad_sr_m": 124.20, "eac_rad_sr_m": 615.50, "accession_number": "ML26085A513"},
        {"plant": "Pilgrim", "operator_group": "Private_Holtec", "reactor_type": "BWR", "mw_th": 2028, "status": "Active_DECON", "cum_rad_sr_spent_m": 517.80, "rem_rad_sr_m": 225.70, "eac_rad_sr_m": 743.50, "accession_number": "ML26085A513"},
        {"plant": "Indian Point 2", "operator_group": "Private_Holtec", "reactor_type": "PWR", "mw_th": 3216, "status": "Active_DECON", "cum_rad_sr_spent_m": 327.00, "rem_rad_sr_m": 438.90, "eac_rad_sr_m": 765.90, "accession_number": "ML26085A513"},
        {"plant": "Indian Point 3", "operator_group": "Private_Holtec", "reactor_type": "PWR", "mw_th": 3216, "status": "Active_DECON", "cum_rad_sr_spent_m": 204.20, "rem_rad_sr_m": 465.40, "eac_rad_sr_m": 669.60, "accession_number": "ML26085A513"},
        {"plant": "Kewaunee", "operator_group": "Private_EnergySolutions", "reactor_type": "PWR", "mw_th": 1772, "status": "Active_DECON", "cum_rad_sr_spent_m": 494.10, "rem_rad_sr_m": 459.70, "eac_rad_sr_m": 953.80, "accession_number": "ML26085A231"},
    ]
    df = pd.DataFrame(rows)
    df["eac_per_mwt_usd_k"] = (df["eac_rad_sr_m"] * 1000.0 / df["mw_th"]).round(1)
    return df


def main() -> None:
    h_dce, h_spend, h_var = parse_all_holtec()
    es_dce, es_spend, es_var = parse_energysolutions()
    ns_dce, ns_spend, ns_var = parse_northstar()
    s_dce, s_spend = parse_songs()
    fc_dce, fc_spend, fc_var = parse_fort_calhoun_and_safstor()

    df_dce = pd.DataFrame(h_dce + es_dce + ns_dce + s_dce + fc_dce)
    df_spend = pd.DataFrame(h_spend + es_spend + ns_spend + s_spend + fc_spend)
    df_var = pd.DataFrame(h_var + es_var + ns_var + fc_var)
    df_bench = build_completed_and_active_cost_benchmarks()

    # Credit dedicated SF/ISFSI trusts in total_trust_balance_m & allin_funding_ratio!
    df_dce["sf_trust_balance_m"] = df_dce["sf_trust_balance_m"].fillna(0.0)
    df_dce["total_trust_balance_m"] = (df_dce["dtf_balance_m"] + df_dce["sf_trust_balance_m"]).round(2)
    df_dce["rad_funding_ratio"] = df_dce["dtf_balance_m"] / df_dce["remaining_rad_m"]
    df_dce["allin_funding_ratio"] = df_dce["total_trust_balance_m"] / df_dce["remaining_total_m"]
    df_dce["sf_share_of_rem"] = df_dce["remaining_sf_m"] / df_dce["remaining_total_m"]
    df_dce["gap_rad_vs_allin_pct"] = (df_dce["allin_funding_ratio"] - df_dce["rad_funding_ratio"]) * 100.0

    # Variance metrics
    df_var["total_err_m"] = df_var["act_total_m"] - df_var["est_total_m"]
    df_var["total_err_pct"] = (df_var["act_total_m"] / df_var["est_total_m"] - 1.0) * 100.0
    df_var["rad_err_m"] = df_var["act_rad_m"] - df_var["est_rad_m"]
    df_var["rad_err_pct"] = (df_var["act_rad_m"] / df_var["est_rad_m"] - 1.0) * 100.0

    latest = df_dce[df_dce["as_of_year"] == 2025].copy().sort_values(["operator_group", "plant"])

    df_dce.to_csv(PROC / "decom_5082_dce_revisions.csv", index=False)
    df_spend.to_csv(PROC / "decom_5082_annual_spend.csv", index=False)
    df_var.to_csv(PROC / "decom_5082_variance_pairs.csv", index=False)
    latest.to_csv(PROC / "decom_5082_latest_2025ye.csv", index=False)
    df_bench.to_csv(PROC / "decom_5082_completed_benchmarks.csv", index=False)

    prov = {
        "commercial_secy_table2_coverage": "19 of 19 commercial power reactors (100% population census) + Zion 1-2 post-teardown ISFSI + La Crosse completed DECON",
        "dce_rows": int(len(df_dce)),
        "annual_spend_rows": int(len(df_spend)),
        "variance_pairs": int(len(df_var)),
        "latest_2025ye_sites": int(len(latest)),
        "compliance_anomalies_documented": [
            "Vermont Yankee ML26089A362 Note 2 & Note 3: Prose states 2025 actuals ($43.831M) were 'less than that forecasted $35.350 million', whereas Actual vs Forecast table on same page shows +$8.481M (+24.0%) overrun.",
            "Duane Arnold ML26083A301 Attachment A Note (1): NextEra self-discloses that its prior-year 2025 report (ML25084A051) shifted the estimated cost row by one column.",
            "Kewaunee ML26085A231 & TMI-2 ML26090A336: Disclosed switch in 2026 filings from netting assumed DOE spent-fuel recoveries against remaining SF liabilities to reporting gross remaining SF costs.",
            "TMI-2 ML24092A001 Table 2 (p.6): Deterministic 2% real-return cash-flow table projects negative mid-project trust balances in 2053 (-$0.8M), 2054 (-$5.2M), and 2055 (-$2.0M) before assumed 2056 DOE reimbursement.",
        ],
    }
    (PROC / "decom_5082_provenance.json").write_text(json.dumps(prov, indent=2), encoding="utf-8")

    print(f"Saved {len(df_dce)} DCE rows | {len(df_spend)} spend rows | {len(df_var)} variance pairs | {len(latest)} 2025YE sites")
    print("\n=== 2025YE CENSUS (20 SITES): RAD-ONLY vs ALL-IN FUNDING RATIO ===")
    cols = ["plant", "operator_group", "dtf_balance_m", "sf_trust_balance_m", "remaining_rad_m", "remaining_sf_m", "remaining_sr_m", "remaining_total_m", "rad_funding_ratio", "allin_funding_ratio"]
    print(latest[cols].to_string(index=False))

    print("\n=== FORECAST vs ACTUAL VARIANCE SUMMARY BY OPERATOR GROUP ===")
    print(df_var.groupby("operator_group")["total_err_pct"].agg(["count", "mean", "median", "std", "min", "max"]).round(2).to_string())


if __name__ == "__main__":
    main()
