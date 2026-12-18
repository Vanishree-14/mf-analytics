"""Day 1: fetch NAV history from mfapi.in and save raw CSVs, checking each code's real name."""
from pathlib import Path

import pandas as pd
import requests

BASE = "https://api.mfapi.in/mf"
OUT = Path(__file__).resolve().parent / "data" / "raw" / "live_nav"

# code: (name given in the task, words the real scheme name should contain)
SCHEMES = {
    125497: ("HDFC Top 100 Direct", ["hdfc", "100"]),
    119551: ("SBI Bluechip", ["sbi", "blue"]),
    120503: ("ICICI Bluechip", ["icici", "blue"]),
    118632: ("Nippon Large Cap", ["nippon", "large"]),
    119092: ("Axis Bluechip", ["axis", "blue"]),
    120841: ("Kotak Bluechip", ["kotak", "blue"]),
}


def fetch(code):
    response = requests.get(f"{BASE}/{code}", timeout=30)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("data"):
        raise ValueError("response has no NAV data")
    meta = payload["meta"]
    df = pd.DataFrame(payload["data"])
    df.insert(0, "scheme_code", code)
    df.insert(1, "scheme_name", meta["scheme_name"])
    df.insert(2, "fund_house", meta["fund_house"])
    return df


def suggest(expected):
    """List candidate codes; large-cap funds were often renamed from 'Bluechip'."""
    house = expected.split()[0]
    response = requests.get(f"{BASE}/search", params={"q": house}, timeout=30)
    response.raise_for_status()
    for item in response.json():
        name = item["schemeName"].lower()
        if any(k in name for k in ("large cap", "bluechip", "blue chip", "top 100")) \
                and "direct" in name and "growth" in name:
            print(f"    candidate: {item['schemeCode']}  {item['schemeName']}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []
    for code, (expected, keywords) in SCHEMES.items():
        try:
            df = fetch(code)
            actual = df["scheme_name"].iloc[0]
            match = all(k in actual.lower() for k in keywords)
            df.to_csv(OUT / f"nav_{code}.csv", index=False)
            print(f"{code}: {len(df)} rows, {actual} [{'OK' if match else 'NAME MISMATCH'}]")
            checks.append({"code": code, "expected": expected, "actual": actual,
                           "name_match": match, "rows": len(df)})
            if not match:
                suggest(expected)
        except (requests.RequestException, ValueError, KeyError) as error:
            print(f"{code} ({expected}): FAILED - {error}")
            checks.append({"code": code, "expected": expected, "actual": f"ERROR: {error}",
                           "name_match": False, "rows": 0})
    pd.DataFrame(checks).to_csv(OUT / "scheme_code_check.csv", index=False)


if __name__ == "__main__":
    main()