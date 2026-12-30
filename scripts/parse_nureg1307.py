"""Parse NUREG-1307 Rev. 20 Table 2-1 (Bx waste burial escalation factors, 2018-2024)
and Table 3-1 (A, B, C cost-share coefficients) into data/processed/nureg1307_factors.csv.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)


def main() -> None:
    txt = json.loads((ROOT / "data/raw/nureg/ML25037A226.json").read_text(encoding="utf-8"))["document"]["content"]
    i1 = txt.find("Table 2-1 Values of Bx as a Function")
    i2 = txt.find("Table 2-1 Values of Bx as a Function", i1 + 50)
    block = txt[i2 : i2 + 3000]

    cols = [
        "year",
        "wa_compact_pwr", "wa_compact_bwr",
        "wa_combo_pwr", "wa_combo_bwr",
        "sc_compact_pwr", "sc_compact_bwr",
        "sc_combo_pwr", "sc_combo_bwr",
        "tx_compact_pwr", "tx_compact_bwr",
        "tx_combo_pwr", "tx_combo_bwr",
        "unaffiliated_pwr", "unaffiliated_bwr",
    ]
    rows = []
    for yr in ["2024", "2022", "2020", "2018"]:
        m = re.search(rf"\b{yr}\b\s+" + r"\s+".join([r"(\d+\.\d+)"] * 14), block)
        if m:
            row = {"year": int(yr)}
            for c, v in zip(cols[1:], m.groups()):
                row[c] = float(v)
            rows.append(row)

    df = pd.DataFrame(rows).sort_values("year").reset_index(drop=True)
    # Add NRC 10 CFR 50.75(c)(2) composite coefficients
    df["coeff_A_labor"] = 0.65
    df["coeff_B_energy"] = 0.13
    df["coeff_C_burial"] = 0.22
    df["source"] = "NUREG-1307 Rev. 20 (ML25037A226), Table 2-1 & Table 3-1"
    out = PROC / "nureg1307_factors.csv"
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} rows -> {out}")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
