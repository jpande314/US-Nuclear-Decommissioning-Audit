"""Fetch all Department of Energy Judgment Fund records from the U.S. Treasury Fiscal Data API
and print an initial exploratory summary.
"""

from __future__ import annotations

import csv
import json
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

BASE_URL = (
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"
    "v2/payments/jfics/jfics_congress_report"
)


def fetch_all_doe() -> list[dict]:
    records: list[dict] = []
    page = 1
    while True:
        params = {
            "filter": "defendant_agency_nm:eq:Department of Energy",
            "page[number]": str(page),
            "page[size]": "1000",
            "sort": "payment_sent_dt",
        }
        url = f"{BASE_URL}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"User-Agent": "nuclear-decom-research/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        batch = payload.get("data", [])
        records.extend(batch)
        total_pages = payload.get("meta", {}).get("total-pages", 1)
        if page >= total_pages:
            break
        page += 1
    return records


def to_float(val: str | None) -> float:
    if not val or val == "null":
        return 0.0
    try:
        return float(val)
    except ValueError:
        return 0.0


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "data" / "raw" / "treasury"
    out_dir.mkdir(parents=True, exist_ok=True)

    records = fetch_all_doe()
    print(f"Downloaded {len(records)} DOE Judgment Fund records.")

    # Save JSON and CSV
    (out_dir / "doe_judgment_fund_all.json").write_text(
        json.dumps(records, indent=2), encoding="utf-8"
    )
    if records:
        with (out_dir / "doe_judgment_fund_all.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0].keys()))
            writer.writeheader()
            writer.writerows(records)

    # Exploratory breakdown
    by_citation = defaultdict(lambda: [0, 0.0])
    by_year = defaultdict(lambda: [0, 0.0])
    by_counsel = defaultdict(lambda: [0, 0.0])
    total_confirmed = 0.0
    total_principal = 0.0
    total_attorney = 0.0
    total_cost = 0.0
    total_interest = 0.0

    dates = []
    for r in records:
        dt = r.get("payment_sent_dt") or r.get("record_date") or ""
        if dt and dt != "null":
            dates.append(dt)
        yr = dt[:4] if len(dt) >= 4 else "unknown"
        amt = to_float(r.get("confirmed_payment_amt"))
        total_confirmed += amt
        total_principal += to_float(r.get("principal_amt"))
        total_attorney += to_float(r.get("attorneys_fee_amt"))
        total_cost += to_float(r.get("cost_amt"))
        total_interest += to_float(r.get("interest_amt"))

        cit = f"{r.get('principal_citation_cd')} | {r.get('principal_citation_desc')}"
        by_citation[cit][0] += 1
        by_citation[cit][1] += amt
        by_year[yr][0] += 1
        by_year[yr][1] += amt
        counsel = r.get("plaintiffs_counsel_nm") or "UNKNOWN"
        by_counsel[counsel][0] += 1
        by_counsel[counsel][1] += amt

    print(f"Date range: {min(dates) if dates else 'N/A'} -> {max(dates) if dates else 'N/A'}")
    print(f"Total confirmed_payment_amt: ${total_confirmed:,.2f}")
    print(f"  principal_amt:             ${total_principal:,.2f}")
    print(f"  attorneys_fee_amt:         ${total_attorney:,.2f}")
    print(f"  cost_amt:                  ${total_cost:,.2f}")
    print(f"  interest_amt:              ${total_interest:,.2f}")

    print("\nTop 10 principal citations by total dollars:")
    for cit, (n, amt) in sorted(by_citation.items(), key=lambda x: x[1][1], reverse=True)[:10]:
        print(f"  {n:4d} | ${amt:15,.2f} | {cit}")

    print("\nBy Year (all DOE):")
    for yr, (n, amt) in sorted(by_year.items()):
        print(f"  {yr}: {n:4d} payments | ${amt:15,.2f}")

    print("\nTop 10 plaintiff counsel by total dollars:")
    for c, (n, amt) in sorted(by_counsel.items(), key=lambda x: x[1][1], reverse=True)[:10]:
        print(f"  {n:4d} | ${amt:15,.2f} | {c}")


if __name__ == "__main__":
    main()
