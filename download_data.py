
"""Download the 10 provided datasets into data/raw using clean file names."""
from pathlib import Path

import requests

BASE = "https://assets.validstep.com/workspace/shared-datasets/3430cd3b-bd90-492f-8c47-7d03c166b37c/"
FILES = {
    "01_fund_master.csv": "1788499983024-b042c300-01_fund_master.csv",
    "02_nav_history.csv": "1788499983331-4389156d-02_nav_history.csv",
    "03_aum_by_fund_house.csv": "1788499984134-b0cbf625-03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv": "1788499984405-d702a6c6-04_monthly_sip_inflows.csv",
    "05_category_inflows.csv": "1788499984721-4b860901-05_category_inflows.csv",
    "06_industry_folio_count.csv": "1788499985036-da4a0c4a-06_industry_folio_count.csv",
    "07_scheme_performance.csv": "1788499985420-bb134abf-07_scheme_performance.csv",
    "08_investor_transactions.csv": "1788499980509-304c1255-08_investor_transactions.csv",
    "09_portfolio_holdings.csv": "1788499982117-e3d6ab98-09_portfolio_holdings.csv",
    "10_benchmark_indices.csv": "1788499982615-f9647ab2-10_benchmark_indices.csv",
}
RAW = Path(__file__).resolve().parent / "data" / "raw"


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, remote in FILES.items():
        target = RAW / name
        if target.exists():
            print(f"skip {name} (already there)")
            continue
        response = requests.get(BASE + remote, timeout=120)
        response.raise_for_status()
        target.write_bytes(response.content)
        print(f"saved {name} ({len(response.content) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()