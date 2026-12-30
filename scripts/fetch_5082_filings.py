"""Fetch annual 10 CFR 50.82(a)(8) Decommissioning Funding Status filings (2018-2026)
across the active/recent U.S. decommissioning reactor cohort via NRC ADAMS APS API.
"""

from __future__ import annotations

import csv
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://adams-api.nrc.gov/aps"
ROOT = Path(__file__).resolve().parents[1]

# Target cohort of U.S. decommissioning reactors by operator group
# Note: multi-unit/fleet filings share accession numbers; we deduplicate downloads.
COHORT = [
    # Holtec / HDI fleet (post-transfer combined filings + pre-transfer Exelon/Entergy)
    ("Holtec", "Oyster Creek", "05000219"),
    ("Holtec", "Pilgrim", "05000293"),
    ("Holtec", "Indian Point 1-3", "05000247"),
    ("Holtec", "Indian Point 3", "05000286"),
    ("Holtec", "Indian Point 1", "05000003"),
    ("Holtec", "Palisades", "05000255"),
    ("Holtec", "Big Rock Point", "05000155"),
    # NorthStar / ADP fleet
    ("NorthStar_ADP", "Vermont Yankee", "05000271"),
    ("NorthStar_ADP", "Crystal River 3", "05000302"),
    # EnergySolutions fleet
    ("EnergySolutions", "Zion 1-2", "05000295"),
    ("EnergySolutions", "Kewaunee", "05000305"),
    ("EnergySolutions", "TMI-2", "05000320"),
    ("EnergySolutions", "La Crosse", "05000409"),
    # Utility DECON
    ("Utility_DECON", "San Onofre 1-3", "05000361"),
    ("Utility_DECON", "San Onofre 1", "05000206"),
    ("Utility_DECON", "Fort Calhoun", "05000285"),
    ("Utility_DECON", "Humboldt Bay 3", "05000133"),
    # Utility SAFSTOR controls
    ("Utility_SAFSTOR", "Duane Arnold", "05000331"),
    ("Utility_SAFSTOR", "TMI-1", "05000289"),
    ("Utility_SAFSTOR", "Millstone 1", "05000245"),
    ("Utility_SAFSTOR", "Dresden 1", "05000010"),
    ("Utility_SAFSTOR", "Peach Bottom 1", "05000171"),
    ("Utility_SAFSTOR", "Fermi 1", "05000016"),
]

INCLUDE_KEYWORDS = [
    "report on status of decommissioning funding",
    "decommissioning funding status",
    "decommissioning funding assurance",
    "annual decommissioning funding",
    "status of decommissioning funding",
    "annual decommissioning and irradiated fuel",
    "decommissioning and irradiated fuel management",
    "funding status report",
    "financial assurance report",
    "decommissioning trust fund",
    "post-shutdown decommissioning activities report",
    "annual status report",
    "10 cfr 50.82",
    "50.82(a)(8)",
]

EXCLUDE_KEYWORDS = [
    "inspection report",
    "petition",
    "transcript",
    "hearing",
    "safety evaluation",
    "environmental assessment",
    "request for exemption",
    "exemption from",
    "weekly information report",
    "federal register",
    "notice of",
    "nureg-",
    "press release",
    "audit",
    "brief ",
    "reply ",
    "order ",
    "request for additional information",
    "license termination plan",
    "quality assurance",
    "emergency plan",
    "technical specifications",
    "security plan",
    "site characterization",
    "acceptance review",
    "request for withholding",
    "meeting summary",
    "agenda",
    "license amendment",
    "decommissioning funding plan",  # 10 CFR 72.30 ISFSI triennial plans - keep separate unless DFS
]


def load_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def api_post(path: str, payload: dict, api_key: str, retries: int = 3) -> dict:
    body = json.dumps(payload).encode("utf-8")
    for attempt in range(retries):
        req = urllib.request.Request(
            f"{BASE_URL}{path}",
            data=body,
            headers={
                "Ocp-Apim-Subscription-Key": api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "nuclear-decom-research/0.1",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
        except Exception:
            if attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Failed POST {path}")


def api_get(path: str, api_key: str, retries: int = 3) -> dict:
    for attempt in range(retries):
        req = urllib.request.Request(
            f"{BASE_URL}{path}",
            headers={
                "Ocp-Apim-Subscription-Key": api_key,
                "Accept": "application/json",
                "User-Agent": "nuclear-decom-research/0.1",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
        except Exception:
            if attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Failed GET {path}")


def search_docket_all(docket: str, api_key: str) -> list[dict]:
    results = []
    skip = 0
    while True:
        payload = {
            "q": '"Decommissioning Funding" OR "Irradiated Fuel Management"',
            "filters": [
                {"field": "DocketNumber", "value": docket, "operator": "contains"},
                {"field": "DocumentDate", "value": "(DocumentDate ge '2018-01-01')"},
            ],
            "anyFilters": [],
            "mainLibFilter": True,
            "legacyLibFilter": False,
            "sort": "DocumentDate",
            "sortDirection": 1,
            "skip": skip,
        }
        res = api_post("/api/search", payload, api_key)
        batch = res.get("results") or []
        total = int(res.get("count") or 0)
        results.extend(batch)
        if not batch or len(results) >= total or skip > 300:
            break
        skip += len(batch)
        time.sleep(0.15)
    return results


def is_annual_dfs_filing(doc: dict) -> bool:
    title = str(doc.get("DocumentTitle") or "").lower()
    author_aff = " ".join(doc.get("AuthorAffiliation") or []).lower()
    # Skip NRC-authored letters (we want licensee filings)
    if "nrc/" in author_aff or author_aff.startswith("nrc"):
        return False
    if any(ex in title for ex in EXCLUDE_KEYWORDS):
        # Allow if title explicitly says decommissioning funding status report
        if "status of decommissioning funding" not in title and "decommissioning funding status" not in title:
            return False
    if any(inc in title for inc in INCLUDE_KEYWORDS):
        # Must NOT be a pure PSDAR notification unless it's also a funding report
        if "post-shutdown decommissioning activities report" in title and "funding" not in title:
            return False
        # Skip sub-enclosures when we already look for complete reports, or check char count later
        return True
    return False


def main() -> None:
    load_env(ROOT / ".env")
    api_key = os.environ.get("NRC_ADAMS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("ERROR: NRC_ADAMS_API_KEY missing")

    raw_dir = ROOT / "data" / "raw" / "filings_5082"
    raw_dir.mkdir(parents=True, exist_ok=True)
    proc_dir = ROOT / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    # Pre-seed pilot Holtec 2026 file
    pilot_h = ROOT / "data" / "raw" / "nrc_pilot" / "ML26085A513.json"
    if pilot_h.exists() and not (raw_dir / "ML26085A513.json").exists():
        (raw_dir / "ML26085A513.json").write_text(pilot_h.read_text(encoding="utf-8"), encoding="utf-8")

    manifest_rows = []
    seen_acc_docket = set()
    fetched_acc = set(p.stem for p in raw_dir.glob("*.json"))

    for group, plant_name, docket in COHORT:
        print(f"\n[{group}] {plant_name} ({docket})")
        try:
            hits = search_docket_all(docket, api_key)
        except Exception as exc:
            print(f"  SEARCH ERROR: {exc}")
            continue
        kept = []
        for h in hits:
            doc = h.get("document", {})
            acc = doc.get("AccessionNumber")
            if not acc or (acc, docket) in seen_acc_docket:
                continue
            if not is_annual_dfs_filing(doc):
                continue
            # Also exclude pure "submittal of" 1-page transmittals if package is flagged,
            # actually keep packages so we can check their members!
            dt = str(doc.get("DocumentDate") or "")[:10]
            yr = dt[:4] if len(dt) >= 4 else ""
            title = str(doc.get("DocumentTitle") or "")
            author = "; ".join(doc.get("AuthorAffiliation") or [])
            is_pkg = doc.get("IsPackage") == "Yes"
            seen_acc_docket.add((acc, docket))

            fp = raw_dir / f"{acc}.json"
            if acc not in fetched_acc:
                time.sleep(0.12)
                try:
                    full = api_get(f"/api/search/{acc}", api_key)
                    fp.write_text(json.dumps(full, indent=2), encoding="utf-8")
                    fetched_acc.add(acc)
                    fdoc = full.get("document", {})
                except Exception as exc:
                    print(f"    GET ERROR {acc}: {exc}")
                    continue
            else:
                try:
                    fdoc = json.loads(fp.read_text(encoding="utf-8")).get("document", {})
                except Exception:
                    fdoc = doc

            c_len = len(fdoc.get("content") or "")
            members = fdoc.get("DocumentsFiledInPackage") or []
            # If package, download members too if <= 10 members
            if is_pkg and members and len(members) <= 10:
                for m in members:
                    if m not in fetched_acc:
                        time.sleep(0.1)
                        try:
                            md = api_get(f"/api/search/{m}", api_key)
                            (raw_dir / f"{m}.json").write_text(json.dumps(md, indent=2), encoding="utf-8")
                            fetched_acc.add(m)
                            mc = len(md.get("document", {}).get("content") or "")
                            mt = str(md.get("document", {}).get("DocumentTitle") or "")
                            manifest_rows.append({
                                "operator_group": group,
                                "plant_group": plant_name,
                                "docket": docket,
                                "filing_year": yr,
                                "document_date": dt,
                                "accession_number": m,
                                "parent_package": acc,
                                "is_package": "No",
                                "author_affiliation": author,
                                "title": mt,
                                "content_chars": mc,
                            })
                        except Exception as exc:
                            print(f"    PKG MEMBER ERR {m}: {exc}")

            manifest_rows.append({
                "operator_group": group,
                "plant_group": plant_name,
                "docket": docket,
                "filing_year": yr,
                "document_date": dt,
                "accession_number": acc,
                "parent_package": "",
                "is_package": "Yes" if is_pkg else "No",
                "author_affiliation": author,
                "title": title,
                "content_chars": c_len,
            })
            kept.append((dt, acc, c_len))

        print(f"  hits={len(hits)} -> kept={len(kept)} | years={sorted(set(k[0][:4] for k in kept))}")
        for dt, acc, cl in sorted(kept)[-5:]:
            print(f"    {dt} {acc} chars={cl}")

    manifest_path = proc_dir / "filings_5082_manifest.csv"
    fieldnames = [
        "operator_group", "plant_group", "docket", "filing_year", "document_date",
        "accession_number", "parent_package", "is_package", "author_affiliation",
        "title", "content_chars",
    ]
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(manifest_rows)
    print(f"\nSaved manifest: {manifest_path} ({len(manifest_rows)} rows, {len(fetched_acc)} unique JSON files)")


if __name__ == "__main__":
    main()
