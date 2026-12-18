# Day 1 data quality summary

## Anomalies by file
- **01_fund_master.csv**: launch_date: stored as text, 0 unparseable; min_sip_amount: constant value
- **02_nav_history.csv**: date: stored as text, 0 unparseable
- **03_aum_by_fund_house.csv**: date: stored as text, 0 unparseable
- **04_monthly_sip_inflows.csv**: yoy_growth_pct: 12 missing (25.0%)
- **05_category_inflows.csv**: none found by automated checks
- **06_industry_folio_count.csv**: none found by automated checks
- **07_scheme_performance.csv**: none found by automated checks
- **08_investor_transactions.csv**: transaction_date: stored as text, 0 unparseable
- **09_portfolio_holdings.csv**: portfolio_date: constant value; portfolio_date: stored as text, 0 unparseable
- **10_benchmark_indices.csv**: date: stored as text, 0 unparseable

## Fund master
- Fund houses: 10 unique
- Categories: 2 unique
- Sub-categories: 12 unique
- Risk grades: 5 unique

## AMFI code validation
- Codes in fund_master: 40
- Codes in nav_history: 40
- In fund_master but missing from nav_history: 0 []
- In nav_history but not in fund_master: 0
- Duplicate codes in fund_master: 0
- Codes that are not 6 digits: []
- Result: PASS
- Duplicate (code, date) rows in nav_history: 0

## AMFI scheme codes
- A numeric ID AMFI assigns to each scheme variant: Direct/Regular and Growth/IDCW each get their own code.
- The number does not encode fund house or category, so join on it and read attributes from fund_master.

## Observations

### Live NAV scheme codes (mfapi.in)
Only 118632 matches the name in the task. The other five codes return different schemes:
- 125497 (task: HDFC Top 100 Direct) returns SBI Small Cap Fund Direct
- 119551 (task: SBI Bluechip) returns Aditya Birla Sun Life Banking & PSU Debt Fund
- 120503 (task: ICICI Bluechip) returns Axis ELSS Tax Saver Fund Direct
- 119092 (task: Axis Bluechip) returns HDFC Money Market Fund Direct
- 120841 (task: Kotak Bluechip) returns Quant Mid Cap Fund Direct

The codes in fund_master match nav_history (validation: PASS), but several do not match the live AMFI codes, so live NAV cannot be joined to the provided data without checking each code.

### Dataset anomalies
- 04_monthly_sip_inflows: yoy_growth_pct is missing for 12 rows (2022), as there is no prior year to compare with. This is expected.
- 01_fund_master: min_sip_amount is 500 for every scheme (constant). sub_category has both "Index" and "Index/ETF". Fund house names are inconsistent (for example "ICICI Prudential MF" and "SBI Mutual Fund").
- All date columns are stored as text and need converting to datetime in Day 2.
- amfi_code is numeric (int64) in the CSVs, although the project schema lists it as TEXT.
- 09_portfolio_holdings: all rows share one portfolio_date (2025-12-31). Weights and market values look inconsistent in places (for example, a higher weight with a much lower market value on some holdings).
- 03_aum_by_fund_house: aum_lakh_crore and aum_crore store the same information.
