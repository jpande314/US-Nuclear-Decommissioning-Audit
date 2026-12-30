"""Phase 0 Pilot Gate: Fetch SECY-26-0017 enclosures and verify ADAMS search across all operators."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://adams-api.nrc.gov/aps"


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


def api_get(path: str, api_key: str) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={
            "Ocp-Apim-Subscription-Key": api_key,
            "Accept": "application/json",
            "User-Agent": "nuclear-decom-research/0.1",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_post(path: str, payload: dict, api_key: str) -> dict:
    body = json.dumps(payload).encode("utf-8")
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
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    load_env(root / ".env")
    api_key = os.environ.get("NRC_ADAMS_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("ERROR: NRC_ADAMS_API_KEY is empty in .env")

    out_dir = root / "data" / "raw" / "nrc_pilot"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=== 1. Fetching SECY-26-0017 Enclosures ===")
    for acc in ["ML26013A019", "ML26013A021", "ML26013A022"]:
        data = api_get(f"/api/search/{acc}", api_key)
        (out_dir / f"{acc}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        doc = data.get("document", {})
        content = doc.get("content") or ""
        print(f"  OK {acc} | chars={len(content)} | {doc.get('DocumentTitle', '')[:85]}")

    print("\n=== 2. Searching 2025-2026 Decommissioning Funding Status (50.82) ===")
    search_payload = {
        "q": '"Decommissioning Funding" "50.82"',
        "filters": [
            {"field": "DocumentDate", "value": "(DocumentDate ge '2025-01-01')"},
        ],
        "anyFilters": [],
        "mainLibFilter": True,
        "legacyLibFilter": False,
        "sort": "DocumentDate",
        "sortDirection": 1,
        "skip": 0,
    }
    try:
        res = api_post("/api/search", search_payload, api_key)
    except urllib.error.HTTPError as e:
        print("Search error:", e.code, e.read().decode("utf-8", errors="replace"))
        # Retry without date filter if date filter syntax differs
        search_payload["filters"] = []
        res = api_post("/api/search", search_payload, api_key)

    print(f"Total matching filings: {res.get('count')}")
    (out_dir / "search_5082.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    for item in res.get("results", [])[:15]:
        d = item.get("document", {})
        aff = ", ".join(d.get("AuthorAffiliation") or [])[:32]
        print(
            f"  {d.get('AccessionNumber')} | {str(d.get('DocumentDate'))[:10]} | "
            f"{aff:32s} | {str(d.get('DocumentTitle'))[:75]}"
        )


if __name__ == "__main__":
    main()
