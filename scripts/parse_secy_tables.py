"""Parse all 5 biennial NRC Decommissioning Funding Status (DFS) SECY tables
(2017, 2019, 2021, 2023, 2025) and NUREG-1307 Rev. 20 escalation factors.

Outputs:
- data/processed/secy_operating_panel.csv
- data/processed/secy_decommissioning_panel.csv
- data/processed/nureg1307_factors.csv
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)

SECY_FILES = {
    2017: ("2016-12-31", "ML18096B543", "ML18099A237", "SECY-18-0078"),
    2019: ("2018-12-31", "ML19346E376", "ML19346E377", "SECY-20-0001"),
    2021: ("2020-12-31", "ML21285A228", "ML21285A226", "SECY-21-0108"),
    2023: ("2022-12-31", "ML23304A223", "ML23304A225", "SECY-23-0103"),
    2025: ("2024-12-31", "ML26013A022", "ML26013A021", "SECY-26-0017"),
}


def clean_money(s: str) -> float:
    return float(s.replace("$", "").replace(",", "").strip())


def normalize_plant_name(name: str) -> str:
    n = re.sub(r"\s+", " ", name).strip()
    n = re.sub(r"\*+$", "", n).strip()
    # Remove trailing footnote digits ONLY if NOT preceded by "Unit " or "Units "
    n = re.sub(r"(?<!Unit)(?<!Unit\s)(?<!Units\s)\s+\d+(?:,\d+)*$", "", n).strip()
    # Also handle "Unit 1 2" -> "Unit 1"
    n = re.sub(r"(Unit\s+\d+)\s+\d+(?:,\d+)*$", r"\1", n).strip()
    n = n.replace("EVESRR", "EVESR")
    if n.endswith("(EVES"):
        n = n + "R)"
    elif n.endswith("(EVESR"):
        n = n + ")"
    return n


def classify_decom_operator(plant: str, year: int) -> str:
    p = plant.lower()
    if "savannah" in p or "rancho seco" in p or "vallecitos" in p:
        return "Special_or_Research"
    if "palisades" in p and year >= 2025:
        return "Special_or_Restart"
    if "zion" in p or "la crosse" in p:
        return "Private_EnergySolutions"
    if "kewaunee" in p:
        return "Private_EnergySolutions" if year >= 2023 else "Utility_SAFSTOR"
    if "three mile island" in p and "unit 2" in p:
        return "Private_EnergySolutions" if year >= 2021 else "Utility_SAFSTOR"
    if "vermont yankee" in p:
        return "Private_NorthStar" if year >= 2021 else "Utility_SAFSTOR"
    if "crystal river" in p:
        return "Private_NorthStar" if year >= 2021 else "Utility_SAFSTOR"
    if "oyster creek" in p or "pilgrim" in p:
        return "Private_Holtec"
    if "indian point" in p:
        return "Private_Holtec" if year >= 2023 else "Utility_SAFSTOR"
    if "big rock" in p:
        return "Private_Holtec"
    if "palisades" in p:
        return "Private_Holtec"
    if "san onofre" in p or "fort calhoun" in p or "humboldt bay" in p:
        return "Utility_DECON"
    if any(k in p for k in ["dresden", "duane arnold", "arnold", "fermi", "millstone", "peach bottom", "three mile island", "tmi-1"]):
        return "Utility_SAFSTOR"
    return "Other"


def parse_operating_table(report_year: int, data_as_of: str, acc: str, secy_id: str) -> list[dict]:
    fp = ROOT / "data" / "raw" / "secy" / str(report_year) / f"{acc}.json"
    txt = json.loads(fp.read_text(encoding="utf-8"))["document"]["content"]
    # Collapse broken lines where footnotes wrap, keep rows recognizable
    flat = re.sub(r"[\r\n]+", " ", txt)
    flat = re.sub(r"\s+", " ", flat)

    # Stop before footnote 1 block if needed, but match strictly MM/DD/YYYY patterns
    # Strip repeated page headers inside table text
    flat = re.sub(
        r"Plant Name\s+Expected Shutdown Date.*?(\(20\d{2}\$\))",
        " ",
        flat,
    )
    # Row pattern: <PlantName> <MM/DD/YYYY[*]> <years_int[*]> $<dtf> $<proj> [fn] $<req> [(SSCE)]
    pat = re.compile(
        r"([A-Za-z][A-Za-z0-9.,()'&/\-\s\*]{3,78}?)\s+"
        r"(\d{2}/\d{2}/\d{4}\*?)\s+"
        r"(\d+\*?)\s+"
        r"(\$[\d,]+(?:\.\d+)?)\s+"
        r"(\$[\d,]+(?:\.\d+)?)\s+"
        r"(?:\d\s+)?"
        r"(\$[\d,]+(?:\.\d+)?)"
        r"(\s*\(SSCE\))?"
    )
    rows = []
    body = flat
    # Remove trailing footnote blocks after last table row
    for end_marker in ["Sheet1", "\tTable 1"]:
        j = body.rfind(end_marker)
        if j != -1 and j > 3000:
            body = body[:j]

    for m in pat.finditer(body):
        raw_name = m.group(1).strip()
        # Strip leading footnote markers, repeated headers, or "(SSCE)" left over from previous row
        raw_name = re.sub(r"^.*?(\(20\d{2}\$\))\s*", "", raw_name)
        raw_name = re.sub(r"^\(SSCE\)\s*", "", raw_name)
        raw_name = re.sub(r"^.*?1\s+Projected DTF.*?requirements\.\)\s*", "", raw_name)
        raw_name = re.sub(r"^.*?NRC Minimum2.*?(\(20\d{2}\$\))\s*", "", raw_name)
        raw_name = re.sub(r"^[\d,\s\*]+(?=[A-Z])", "", raw_name).strip()
        raw_name = raw_name.replace(") ", ") ").strip()
        if "Column C:" in raw_name or len(raw_name) < 4:
            continue
        if raw_name.lower().startswith(("includes", "derived", "note", "projected dtf", "reference date")):
            continue
        dtf = clean_money(m.group(4))
        proj = clean_money(m.group(5))
        req = clean_money(m.group(6))
        is_ssce = bool(m.group(7))
        rows.append({
            "report_year": report_year,
            "data_as_of": data_as_of,
            "secy_id": secy_id,
            "plant_name": normalize_plant_name(raw_name),
            "expected_shutdown_date": m.group(2).replace("*", ""),
            "years_remaining": int(m.group(3).replace("*", "")),
            "dtf_balance_usd": dtf,
            "projected_dtf_usd": proj,
            "required_cost_usd": req,
            "estimate_type": "SSCE" if is_ssce else "NRC_Minimum",
            "current_funding_ratio": dtf / req if req > 0 else None,
            "projected_funding_ratio": proj / req if req > 0 else None,
            "accession_number": acc,
        })
    return rows


def parse_decommissioning_table(report_year: int, data_as_of: str, acc: str, secy_id: str) -> list[dict]:
    fp = ROOT / "data" / "raw" / "secy" / str(report_year) / f"{acc}.json"
    txt = json.loads(fp.read_text(encoding="utf-8"))["document"]["content"]
    # Trim footnotes after table title marker
    cut_candidates = [
        txt.find(f"{report_year} DECOMMISSIONING FUNDING STATUS REPORT"),
        txt.find("1. Dollar amounts"),
        txt.find("1 Dollar amounts"),
        txt.find("1     Dollar amounts"),
    ]
    cuts = [c for c in cut_candidates if c > 200]
    body = txt[: min(cuts)] if cuts else txt
    # Remove header block
    for hmarker in ["(2016$)", "(2018$)", "(2020$)", "(2022$)", "(2024$)"]:
        i = body.find(hmarker)
        if i != -1:
            body = body[i + len(hmarker) :]
            break

    flat = re.sub(r"[\r\n]+", " ", body)
    flat = re.sub(r"\s+", " ", flat).strip()

    # Standard row: <PlantName> [fn] <year|N/A> <yrs_rem|N/A> <$bal|N/A> <$rem_cost>
    pat = re.compile(
        r"([A-Za-z][A-Za-z0-9.,()'&/\-\s]{3,68}?)\s+"
        r"(\d{4}|N/A)\s+"
        r"(\d+|N/A)\s+"
        r"(\$[\d,]+(?:\.\d+)?|N/A)\s+"
        r"(\$[\d,]+(?:\.\d+)?)"
    )
    rows = []
    for m in pat.finditer(flat):
        raw_name = m.group(1).strip()
        raw_name = re.sub(r"^[\d,\s\*]+(?=[A-Z])", "", raw_name).strip()
        name = normalize_plant_name(raw_name)
        yr_comp = m.group(2)
        yrs_rem = m.group(3)
        dtf_str = m.group(4)
        rem_str = m.group(5)
        dtf = None if dtf_str == "N/A" else clean_money(dtf_str)
        rem = clean_money(rem_str)
        rows.append({
            "report_year": report_year,
            "data_as_of": data_as_of,
            "secy_id": secy_id,
            "plant_name": name,
            "operator_group": classify_decom_operator(name, report_year),
            "est_completion_year": None if yr_comp == "N/A" else int(yr_comp),
            "years_remaining": None if yrs_rem == "N/A" else int(yrs_rem),
            "dtf_balance_usd": dtf,
            "remaining_rad_cost_usd": rem,
            "rad_funding_ratio": (dtf / rem) if (dtf is not None and rem > 0) else None,
            "accession_number": acc,
        })

    # Handle Zion combined row in 2017/2019 if present in full txt
    if "Zion Nuclear Power Station" in txt and not any("Zion" in r["plant_name"] for r in rows):
        z_matches = re.findall(r"Both Units Combined:\s*(\$[\d,]+)", txt)
        if len(z_matches) >= 2:
            dtf = clean_money(z_matches[0])
            rem = clean_money(z_matches[1])
            yr_m = re.search(r"Zion Nuclear Power Station, Unit 1\s+(\d{4})\s+(\d+)", txt)
            rows.append({
                "report_year": report_year,
                "data_as_of": data_as_of,
                "secy_id": secy_id,
                "plant_name": "Zion Nuclear Power Station, Units 1 and 2 (Combined)",
                "operator_group": "Private_EnergySolutions",
                "est_completion_year": int(yr_m.group(1)) if yr_m else None,
                "years_remaining": int(yr_m.group(2)) if yr_m else None,
                "dtf_balance_usd": dtf,
                "remaining_rad_cost_usd": rem,
                "rad_funding_ratio": dtf / rem if rem > 0 else None,
                "accession_number": acc,
            })

    return rows


def main() -> None:
    op_rows = []
    dc_rows = []
    for yr, (as_of, acc_t1, acc_t2, secy_id) in sorted(SECY_FILES.items()):
        op = parse_operating_table(yr, as_of, acc_t1, secy_id)
        dc = parse_decommissioning_table(yr, as_of, acc_t2, secy_id)
        op_rows.extend(op)
        dc_rows.extend(dc)
        op_sum = sum(r["dtf_balance_usd"] for r in op) / 1e9
        dc_sum = sum(r["dtf_balance_usd"] for r in dc if r["dtf_balance_usd"] is not None) / 1e9
        ssce_n = sum(1 for r in op if r["estimate_type"] == "SSCE")
        print(
            f"SECY {yr} ({secy_id}): op_units={len(op):2d} (SSCE={ssce_n:2d}, DTF=${op_sum:5.2f}B) | "
            f"decom_units={len(dc):2d} (DTF=${dc_sum:5.2f}B) | TOTAL=${op_sum+dc_sum:6.2f}B"
        )

    df_op = pd.DataFrame(op_rows)
    df_dc = pd.DataFrame(dc_rows)
    df_op.to_csv(PROC / "secy_operating_panel.csv", index=False)
    df_dc.to_csv(PROC / "secy_decommissioning_panel.csv", index=False)
    print(f"\nSaved {len(df_op)} operating rows -> {PROC / 'secy_operating_panel.csv'}")
    print(f"Saved {len(df_dc)} decommissioning rows -> {PROC / 'secy_decommissioning_panel.csv'}")

    # Double-check 2025 missing/anomalous plants
    print("\n--- 2025 Decommissioning Parsed Rows ---")
    d25 = df_dc[df_dc["report_year"] == 2025][
        ["plant_name", "operator_group", "est_completion_year", "years_remaining", "dtf_balance_usd", "remaining_rad_cost_usd", "rad_funding_ratio"]
    ]
    print(d25.to_string(index=False))

    print("\n--- 2025 Operating SSCE Rows ---")
    o25s = df_op[(df_op["report_year"] == 2025) & (df_op["estimate_type"] == "SSCE")][
        ["plant_name", "expected_shutdown_date", "dtf_balance_usd", "required_cost_usd", "current_funding_ratio"]
    ]
    print(o25s.to_string(index=False))


if __name__ == "__main__":
    main()
