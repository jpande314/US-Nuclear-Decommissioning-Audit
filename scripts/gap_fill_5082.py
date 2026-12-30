"""Gap-fill annual 10 CFR 50.82 filings for Vermont Yankee, San Onofre, TMI-2, Duane Arnold."""

from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

BASE_URL = "https://adams-api.nrc.gov/aps"
ROOT = Path(__file__).resolve().parents[1]


def load_env() -> str:
    env = dict(
        l.strip().split("=", 1)
        for l in (ROOT / ".env").read_text(encoding="utf-8").splitlines()
        if l.strip() and not l.strip().startswith("#") and "=" in l
    )
    return env["NRC_ADAMS_API_KEY"].strip()


def api_post(body: dict, key: str) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}/api/search",
        data=json.dumps(body).encode("utf-8"),
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))


def api_get(acc: str, key: str) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}/api/search/{acc}",
        headers={"Ocp-Apim-Subscription-Key": key, "Accept": "application/json"},
        method="GET",
    )
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))


TARGETS = [
    ("NorthStar_ADP", "Vermont Yankee", "05000271", "2020-01-01"),
    ("Utility_DECON", "San Onofre 1-3", "05000361", "2019-01-01"),
    ("EnergySolutions", "TMI-2", "05000320", "2018-01-01"),
    ("Utility_SAFSTOR", "Duane Arnold", "05000331", "2020-01-01"),
]


def main() -> None:
    key = load_env()
    out_dir = ROOT / "data" / "raw" / "filings_5082"
    fetched = {p.stem for p in out_dir.glob("*.json")}
    for grp, name, docket, start_dt in TARGETS:
        print(f"\n[{grp}] {name} ({docket}) from {start_dt}")
        r = api_post(
            {
                "q": '"50.82" OR "Funding Status" OR "Financial Assurance"',
                "filters": [
                    {"field": "DocketNumber", "value": docket, "operator": "contains"},
                    {"field": "DocumentDate", "value": f"(DocumentDate ge '{start_dt}')"},
                ],
                "anyFilters": [],
                "mainLibFilter": True,
                "legacyLibFilter": False,
                "sort": "DocumentDate",
                "sortDirection": 1,
                "skip": 0,
            },
            key,
        )
        print(f"  total count={r.get('count')}, returned={len(r.get('results') or [])}")
        # Paginate up to 200
        hits = list(r.get("results") or [])
        total = int(r.get("count") or 0)
        while len(hits) < min(total, 200):
            skip = len(hits)
            r2 = api_post(
                {
                    "q": '"50.82" OR "Funding Status" OR "Financial Assurance"',
                    "filters": [
                        {"field": "DocketNumber", "value": docket, "operator": "contains"},
                        {"field": "DocumentDate", "value": f"(DocumentDate ge '{start_dt}')"},
                    ],
                    "anyFilters": [],
                    "mainLibFilter": True,
                    "legacyLibFilter": False,
                    "sort": "DocumentDate",
                    "sortDirection": 1,
                    "skip": skip,
                },
                key,
            )
            b = r2.get("results") or []
            if not b:
                break
            hits.extend(b)
            time.sleep(0.15)

        seen = set()
        for h in hits:
            d = h["document"]
            acc = d["AccessionNumber"]
            if acc in seen:
                continue
            seen.add(acc)
            title = str(d.get("DocumentTitle") or "")
            tl = title.lower()
            dt = str(d.get("DocumentDate") or "")[:10]
            aff = " ".join(d.get("AuthorAffiliation") or [])
            if aff.lower().startswith("nrc"):
                continue
            # Match March/April annual funding/status submittals
            is_match = any(
                k in tl
                for k in ["decommissioning funding", "funding status", "financial assurance", "irradiated fuel", "annual decommissioning", "annual funding"]
            ) and not any(
                x in tl for x in ["inspection", "petition", "exemption", "safety evaluation", "amendment", "withholding", "comment", "errata", "question"]
            )
            if is_match:
                print(f"    {dt} {acc} | {aff[:25]:25s} | {title[:75]}")
                if acc not in fetched:
                    time.sleep(0.1)
                    try:
                        full = api_get(acc, key)
                        (out_dir / f"{acc}.json").write_text(json.dumps(full, indent=2), encoding="utf-8")
                        fetched.add(acc)
                    except Exception as exc:
                        print(f"      ERR {acc}: {exc}")


if __name__ == "__main__":
    main()
