"""Fetch multi-year biennial NRC Decommissioning Funding Status (DFS) SECY papers
and NUREG-1307 revisions via the NRC ADAMS Public Search API.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://adams-api.nrc.gov/aps"
ROOT = Path(__file__).resolve().parents[1]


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


def fetch_package(acc: str, out_dir: Path, api_key: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    pkg_file = out_dir / f"{acc}.json"
    if pkg_file.exists():
        pkg_data = json.loads(pkg_file.read_text(encoding="utf-8"))
    else:
        pkg_data = api_get(f"/api/search/{acc}", api_key)
        pkg_file.write_text(json.dumps(pkg_data, indent=2), encoding="utf-8")
    doc = pkg_data.get("document", {})
    print(f"  PKG {acc} | {doc.get('DocumentTitle', '')[:85]}")
    members = doc.get("DocumentsFiledInPackage") or []
    print(f"      members: {members}")
    for m in members:
        mf = out_dir / f"{m}.json"
        if mf.exists():
            md = json.loads(mf.read_text(encoding="utf-8"))
        else:
            time.sleep(0.25)
            md = api_get(f"/api/search/{m}", api_key)
            mf.write_text(json.dumps(md, indent=2), encoding="utf-8")
        mdoc = md.get("document", {})
        c_len = len(mdoc.get("content") or "")
        print(f"      -> {m} | chars={c_len:6d} | {str(mdoc.get('DocumentTitle', ''))[:75]}")


def main() -> None:
    load_env(ROOT / ".env")
    api_key = os.environ.get("NRC_ADAMS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("ERROR: NRC_ADAMS_API_KEY missing")

    secy_dir = ROOT / "data" / "raw" / "secy"
    pilot_dir = ROOT / "data" / "raw" / "nrc_pilot"
    nureg_dir = ROOT / "data" / "raw" / "nureg"
    nureg_dir.mkdir(parents=True, exist_ok=True)

    # Copy already-fetched 2025 SECY-26-0017 files into data/raw/secy/2025/
    s2025 = secy_dir / "2025"
    s2025.mkdir(parents=True, exist_ok=True)
    for acc in ["ML26013A020", "ML26013A019", "ML26013A021", "ML26013A022"]:
        src = pilot_dir / f"{acc}.json"
        dst = s2025 / f"{acc}.json"
        if src.exists() and not dst.exists():
            shutil.copy2(src, dst)

    print("=== 1. Fetching SECY packages (2025, 2023, 2021) ===")
    for year, pkg_acc in [("2025", "ML26013A020"), ("2023", "ML23304A222"), ("2021", "ML21285A219")]:
        print(f"\n[{year}]")
        fetch_package(pkg_acc, secy_dir / year, api_key)

    print("\n=== 2. Searching for 2019 (and earlier) biennial DFS SECY papers ===")
    for q in [
        '"2019 Decommissioning Funding Status"',
        '"2017 Decommissioning Funding Status"',
        '"Decommissioning Funding Status Reports" "Biennial"',
    ]:
        res = api_post(
            "/api/search",
            {
                "q": q,
                "filters": [
                    {"field": "DocumentTitle", "value": "SECY", "operator": "contains"},
                ],
                "anyFilters": [],
                "mainLibFilter": True,
                "legacyLibFilter": False,
                "sort": "DocumentDate",
                "sortDirection": 1,
                "skip": 0,
            },
            api_key,
        )
        print(f"Query {q}: count={res.get('count')}")
        for item in res.get("results", [])[:10]:
            d = item.get("document", {})
            print(
                f"  {d.get('AccessionNumber')} | isPkg={d.get('IsPackage')} | "
                f"{str(d.get('DocumentDate'))[:10]} | {str(d.get('DocumentTitle'))[:85]}"
            )
            title = str(d.get("DocumentTitle") or "")
            if "2019 Decommissioning Funding Status" in title and d.get("IsPackage") == "Yes":
                fetch_package(d["AccessionNumber"], secy_dir / "2019", api_key)

    print("\n=== 3. Fetching NUREG-1307 Revisions ===")
    # Known Rev. 20
    for acc in ["ML25037A226"]:
        fp = nureg_dir / f"{acc}.json"
        if not fp.exists():
            data = api_get(f"/api/search/{acc}", api_key)
            fp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        else:
            data = json.loads(fp.read_text(encoding="utf-8"))
        doc = data.get("document", {})
        print(f"  OK {acc} | chars={len(doc.get('content') or '')} | {doc.get('DocumentTitle')}")

    res_n = api_post(
        "/api/search",
        {
            "q": '"NUREG-1307" "Report on Waste Burial Charges"',
            "filters": [
                {"field": "DocumentDate", "value": "(DocumentDate ge '2018-01-01')"},
            ],
            "anyFilters": [],
            "mainLibFilter": True,
            "legacyLibFilter": False,
            "sort": "DocumentDate",
            "sortDirection": 1,
            "skip": 0,
        },
        api_key,
    )
    print(f"NUREG-1307 search count={res_n.get('count')}")
    for item in res_n.get("results", [])[:15]:
        d = item.get("document", {})
        title = str(d.get("DocumentTitle") or "")
        print(f"  {d.get('AccessionNumber')} | {str(d.get('DocumentDate'))[:10]} | {title[:90]}")
        if any(tag in title for tag in ["Rev. 19", "Revision 19", "Rev. 21", "Revision 21", "Rev. 18", "Revision 18"]):
            fp = nureg_dir / f"{d['AccessionNumber']}.json"
            if not fp.exists() and d.get("IsPackage") != "Yes":
                time.sleep(0.25)
                try:
                    nd = api_get(f"/api/search/{d['AccessionNumber']}", api_key)
                    if len(nd.get("document", {}).get("content") or "") > 10000:
                        fp.write_text(json.dumps(nd, indent=2), encoding="utf-8")
                        print(f"    SAVED {d['AccessionNumber']} ({len(nd['document']['content'])} chars)")
                except Exception as exc:
                    print(f"    SKIP {d['AccessionNumber']}: {exc}")


if __name__ == "__main__":
    main()
