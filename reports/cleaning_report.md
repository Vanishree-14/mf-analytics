# Cleaning report

| File | Raw rows | Clean rows | Change |
|---|---|---|---|
| 01_fund_master.csv | 40 | 40 | +0 |
| 02_nav_history.csv | 46000 | 46000 | +0 |
| 03_aum_by_fund_house.csv | 90 | 90 | +0 |
| 04_monthly_sip_inflows.csv | 48 | 48 | +0 |
| 05_category_inflows.csv | 144 | 144 | +0 |
| 06_industry_folio_count.csv | 21 | 21 | +0 |
| 07_scheme_performance.csv | 40 | 40 | +0 |
| 08_investor_transactions.csv | 32778 | 32778 | +0 |
| 09_portfolio_holdings.csv | 322 | 322 | +0 |
| 10_benchmark_indices.csv | 8050 | 8050 | +0 |

## 01_fund_master.csv
- fund houses: 10, sub-categories: 12
- saved 01_fund_master_clean.csv: 40 -> 40 rows

## 02_nav_history.csv
- 0 missing weekdays (holidays) forward-filled; flagged with is_filled = 1
- NAV validation: all 46000 rows have NAV > 0
- saved 02_nav_history_clean.csv: 46000 -> 46000 rows

## 08_investor_transactions.csv
- kyc_status values: {'Verified': 30146, 'Pending': 2632}
- saved 08_investor_transactions_clean.csv: 32778 -> 32778 rows

## 07_scheme_performance.csv
- 0 schemes have expense_ratio_pct outside 0.1-2.5%
- 0 of 40 schemes carry at least one flag
- saved 07_scheme_performance_clean.csv: 40 -> 40 rows

## 03_aum_by_fund_house.csv
- 0 rows where aum_crore differs from aum_lakh_crore x 100,000 by more than 1,000
- saved 03_aum_by_fund_house_clean.csv: 90 -> 90 rows

## 04_monthly_sip_inflows.csv
- 12 blank yoy_growth_pct values (first 12 months have no prior year; left blank)
- saved 04_monthly_sip_inflows_clean.csv: 48 -> 48 rows

## 05_category_inflows.csv
- saved 05_category_inflows_clean.csv: 144 -> 144 rows

## 06_industry_folio_count.csv
- 0 rows where the folio parts do not add up to the total (tolerance 0.05)
- saved 06_industry_folio_count_clean.csv: 21 -> 21 rows

## 09_portfolio_holdings.csv
- portfolio dates in file: ['2025-12-31']
- saved 09_portfolio_holdings_clean.csv: 322 -> 322 rows

## 10_benchmark_indices.csv
- indices: ['BSE_SMALLCAP', 'CRISIL_GILT', 'CRISIL_LIQUID', 'NIFTY100', 'NIFTY50', 'NIFTY500', 'NIFTY_MIDCAP150']
- saved 10_benchmark_indices_clean.csv: 8050 -> 8050 rows
