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
