"""Write data_dictionary.md from the real columns and keys in bluestock_mf.db."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "bluestock_mf.db"

TABLES = {
    "dim_date": ("Calendar dimension, one row per day.", "Generated from the date range of all datasets", "one row per calendar day"),
    "dim_fund": ("Scheme master: one row per scheme.", "01_fund_master.csv", "one row per AMFI scheme code"),
    "fact_nav": ("Daily NAV of each scheme.", "02_nav_history.csv", "one row per scheme per date"),
    "fact_transactions": ("Investor transactions.", "08_investor_transactions.csv", "one row per transaction"),
    "fact_performance": ("Performance and risk figures per scheme, as supplied.", "07_scheme_performance.csv", "one row per scheme"),
    "fact_aum": ("Assets under management by fund house.", "03_aum_by_fund_house.csv", "one row per fund house per date"),
    "fact_sip_inflows": ("Industry SIP statistics.", "04_monthly_sip_inflows.csv", "one row per month"),
    "fact_category_inflows": ("Net inflows by fund category.", "05_category_inflows.csv", "one row per month per category"),
    "fact_folio_count": ("Industry folio counts.", "06_industry_folio_count.csv", "one row per reporting month"),
    "fact_benchmark": ("Closing values of benchmark indices.", "10_benchmark_indices.csv", "one row per index per date"),
    "fact_portfolio_holdings": ("Stocks held by each scheme.", "09_portfolio_holdings.csv", "one row per scheme per stock per portfolio date"),
}

COLUMNS = {
    "date_key": "Date as an integer YYYYMMDD. Join key to dim_date.",
    "full_date": "Calendar date, YYYY-MM-DD.",
    "year": "Calendar year.", "quarter": "Calendar quarter (1-4).", "month": "Month number (1-12).",
    "month_name": "Month name.", "day": "Day of the month.",
    "day_of_week": "0 = Monday ... 6 = Sunday.", "day_name": "Name of the weekday.",
    "is_weekend": "1 if Saturday or Sunday, else 0.",
    "amfi_code": "AMFI scheme code, the numeric ID of a scheme variant (for example Regular or Direct plan). Join key to dim_fund. Some codes in this dataset point to different schemes on the live AMFI/mfapi.in feed.",
    "fund_house": "Asset management company (AMC). Short names were expanded to one consistent full name during cleaning.",
    "scheme_name": "Full scheme name including plan and option.",
    "category": "Broad category, for example Equity or Debt.",
    "sub_category": "SEBI-style sub-category, for example Large Cap or Gilt. Both 'Index' and 'Index/ETF' appear in the source.",
    "plan": "Regular or Direct plan.",
    "launch_date": "Scheme launch date, YYYY-MM-DD.",
    "benchmark": "Benchmark index the scheme is measured against.",
    "expense_ratio_pct": "Annual expense ratio, percent of assets.",
    "exit_load_pct": "Exit load, percent charged on early redemption.",
    "min_sip_amount": "Minimum SIP instalment, INR.",
    "min_lumpsum_amount": "Minimum one-time investment, INR.",
    "fund_manager": "Name of the fund manager.",
    "risk_category": "Riskometer category of the scheme.",
    "sebi_category_code": "Internal category code used in the source file.",
    "nav": "Net asset value per unit, INR. Always greater than 0.",
    "is_filled": "1 if this NAV was forward-filled for a missing day (holiday), 0 if it came from the source.",
    "transaction_id": "Surrogate key, assigned on load.",
    "investor_id": "Anonymised investor identifier.",
    "transaction_type": "SIP, Lumpsum or Redemption (standardised).",
    "amount_inr": "Transaction amount in INR. Always greater than 0.",
    "state": "Investor's state.", "city": "Investor's city.",
    "city_tier": "City tier classification as supplied.",
    "age_group": "Investor age band.", "gender": "Investor gender as supplied.",
    "annual_income_lakh": "Investor's annual income, in lakh INR (1 lakh = 100,000).",
    "payment_mode": "How the payment was made (for example UPI, Net Banking).",
    "kyc_status": "KYC verification status as supplied (for example Verified, Pending).",
    "return_1yr_pct": "1-year return, percent.", "return_3yr_pct": "3-year return, percent (annualised as supplied).",
    "return_5yr_pct": "5-year return, percent (annualised as supplied).",
    "benchmark_3yr_pct": "Benchmark's 3-year return, percent.",
    "alpha": "Excess return versus the benchmark, as supplied.", "beta": "Sensitivity to the benchmark, as supplied.",
    "sharpe_ratio": "Return per unit of total risk, as supplied.",
    "sortino_ratio": "Return per unit of downside risk, as supplied.",
    "std_dev_ann_pct": "Annualised standard deviation of returns, percent.",
    "max_drawdown_pct": "Largest peak-to-trough fall, percent, as supplied.",
    "aum_crore": "Assets under management, in crore INR (1 crore = 10,000,000).",
    "morningstar_rating": "Morningstar star rating (1-5).",
    "risk_grade": "Risk grade of the scheme as supplied.",
    "anomaly_flag": "Semicolon-separated list of data checks the row failed (for example expense_ratio_out_of_range). Blank if none.",
    "aum_lakh_crore": "AUM in lakh crore INR (1 lakh crore = 1,000,000,000,000).",
    "num_schemes": "Number of schemes run by the fund house.",
    "sip_inflow_crore": "Monthly SIP inflow, crore INR.",
    "active_sip_accounts_crore": "Active SIP accounts, in crore.",
    "new_sip_accounts_lakh": "New SIP accounts registered in the month, in lakh.",
    "sip_aum_lakh_crore": "AUM held through SIPs, lakh crore INR.",
    "yoy_growth_pct": "Year-on-year growth percent as supplied. Blank for the first 12 months (no prior year).",
    "net_inflow_crore": "Net inflow (purchases minus redemptions) for the category, crore INR.",
    "total_folios_crore": "Total folios, in crore.", "equity_folios_crore": "Equity folios, in crore.",
    "debt_folios_crore": "Debt folios, in crore.", "hybrid_folios_crore": "Hybrid folios, in crore.",
    "others_folios_crore": "Other folios, in crore.",
    "index_name": "Name of the benchmark index.", "close_value": "Index closing value.",
    "holding_id": "Surrogate key, assigned on load.",
    "stock_symbol": "Stock exchange ticker symbol.", "stock_name": "Company name.", "sector": "Sector of the stock.",
    "weight_pct": "Weight of the stock in the scheme portfolio, percent.",
    "market_value_cr": "Market value of the holding, crore INR.",
    "current_price_inr": "Stock price, INR.",
}
OVERRIDES = {
    ("fact_sip_inflows", "month"): "Month, YYYY-MM.",
    ("fact_category_inflows", "month"): "Month, YYYY-MM.",
    ("fact_folio_count", "month"): "Reporting month, YYYY-MM (the source gives quarterly snapshots).",
    ("fact_aum", "date_key"): "Reporting date as YYYYMMDD (quarter-end dates in the source).",
    ("fact_performance", "aum_crore"): "Scheme AUM, crore INR (1 crore = 10,000,000).",
    ("fact_performance", "expense_ratio_pct"): "Annual expense ratio, percent, as in 07_scheme_performance.csv.",
    ("fact_portfolio_holdings", "date_key"): "Portfolio date as YYYYMMDD.",
}

CLEANING = """- **Dates** are read as ISO (YYYY-MM-DD) first; anything else is read day-first. Unreadable dates are dropped.
- **fund_master, scheme_performance, aum**: fund house short names (for example "ICICI Prudential MF") expanded to one full name.
- **nav_history**: sorted by scheme and date, duplicates removed, NAV <= 0 treated as missing, missing weekdays forward-filled and flagged with `is_filled = 1`.
- **investor_transactions**: transaction types standardised to SIP / Lumpsum / Redemption, rows with amount <= 0 or unknown type removed, KYC values title-cased and reported.
- **scheme_performance**: values checked as numeric, expense ratio checked against 0.1-2.5%, outliers flagged in `anomaly_flag` (rows are flagged, not dropped).
- **Foreign keys**: rows whose `amfi_code` is not in fund_master are removed from the fact tables and counted in `reports/cleaning_report.md`.
- Full counts for every file are in `reports/cleaning_report.md`."""

ISSUES = """- Several scheme codes in this dataset return different schemes on the live mfapi.in feed (documented in Day 1).
- `sub_category` contains both "Index" and "Index/ETF"; they were left as supplied.
- `fact_portfolio_holdings` holds a single portfolio date.
- NAV history is about 4.6 years, so a 5-year return cannot be calculated from it.
- The performance figures in `fact_performance` are as supplied and may differ from values recomputed from NAV."""


def main():
    con = sqlite3.connect(DB)
    out = ["# Data dictionary", "",
           "Database: `bluestock_mf.db` (SQLite star schema). Money values are in INR; 1 lakh = 100,000 and 1 crore = 10,000,000.", "",
           "## Tables", "", "| Table | Description | Source | Grain | Rows |", "|---|---|---|---|---|"]
    for t, (desc, src, grain) in TABLES.items():
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        out.append(f"| `{t}` | {desc} | {src} | {grain} | {n:,} |")
    missing = []
    for t, (desc, src, grain) in TABLES.items():
        fks = {r[3]: f"{r[2]}.{r[4]}" for r in con.execute(f"PRAGMA foreign_key_list({t})")}
        out += ["", f"## {t}", "", f"{desc} Source: {src}. Grain: {grain}.", "",
                "| Column | Type | Key | Description |", "|---|---|---|---|"]
        for _cid, name, ctype, notnull, _default, pk in con.execute(f"PRAGMA table_info({t})"):
            key = "PK" if pk else ""
            if name in fks:
                key = (key + ", " if key else "") + f"FK -> {fks[name]}"
            text = OVERRIDES.get((t, name)) or COLUMNS.get(name)
            if text is None:
                missing.append((t, name))
                text = "(no description yet)"
            out.append(f"| `{name}` | {ctype} | {key} | {text} |")
    out += ["", "## Cleaning rules", "", CLEANING, "", "## Known data issues", "", ISSUES]
    (ROOT / "data_dictionary.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("Wrote data_dictionary.md")
    if missing:
        print("Columns without a description:", missing)


if __name__ == "__main__":
    main()
