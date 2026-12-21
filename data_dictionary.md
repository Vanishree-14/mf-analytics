# Data dictionary

Database: `bluestock_mf.db` (SQLite star schema). Money values are in INR; 1 lakh = 100,000 and 1 crore = 10,000,000.

## Tables

| Table | Description | Source | Grain | Rows |
|---|---|---|---|---|
| `dim_date` | Calendar dimension, one row per day. | Generated from the date range of all datasets | one row per calendar day | 1,608 |
| `dim_fund` | Scheme master: one row per scheme. | 01_fund_master.csv | one row per AMFI scheme code | 40 |
| `fact_nav` | Daily NAV of each scheme. | 02_nav_history.csv | one row per scheme per date | 46,000 |
| `fact_transactions` | Investor transactions. | 08_investor_transactions.csv | one row per transaction | 32,778 |
| `fact_performance` | Performance and risk figures per scheme, as supplied. | 07_scheme_performance.csv | one row per scheme | 40 |
| `fact_aum` | Assets under management by fund house. | 03_aum_by_fund_house.csv | one row per fund house per date | 90 |
| `fact_sip_inflows` | Industry SIP statistics. | 04_monthly_sip_inflows.csv | one row per month | 48 |
| `fact_category_inflows` | Net inflows by fund category. | 05_category_inflows.csv | one row per month per category | 144 |
| `fact_folio_count` | Industry folio counts. | 06_industry_folio_count.csv | one row per reporting month | 21 |
| `fact_benchmark` | Closing values of benchmark indices. | 10_benchmark_indices.csv | one row per index per date | 8,050 |
| `fact_portfolio_holdings` | Stocks held by each scheme. | 09_portfolio_holdings.csv | one row per scheme per stock per portfolio date | 322 |

## dim_date

Calendar dimension, one row per day. Source: Generated from the date range of all datasets. Grain: one row per calendar day.

| Column | Type | Key | Description |
|---|---|---|---|
| `date_key` | INTEGER | PK | Date as an integer YYYYMMDD. Join key to dim_date. |
| `full_date` | TEXT |  | Calendar date, YYYY-MM-DD. |
| `year` | INTEGER |  | Calendar year. |
| `quarter` | INTEGER |  | Calendar quarter (1-4). |
| `month` | INTEGER |  | Month number (1-12). |
| `month_name` | TEXT |  | Month name. |
| `day` | INTEGER |  | Day of the month. |
| `day_of_week` | INTEGER |  | 0 = Monday ... 6 = Sunday. |
| `day_name` | TEXT |  | Name of the weekday. |
| `is_weekend` | INTEGER |  | 1 if Saturday or Sunday, else 0. |

## dim_fund

Scheme master: one row per scheme. Source: 01_fund_master.csv. Grain: one row per AMFI scheme code.

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK | AMFI scheme code, the numeric ID of a scheme variant (for example Regular or Direct plan). Join key to dim_fund. Some codes in this dataset point to different schemes on the live AMFI/mfapi.in feed. |
| `fund_house` | TEXT |  | Asset management company (AMC). Short names were expanded to one consistent full name during cleaning. |
| `scheme_name` | TEXT |  | Full scheme name including plan and option. |
| `category` | TEXT |  | Broad category, for example Equity or Debt. |
| `sub_category` | TEXT |  | SEBI-style sub-category, for example Large Cap or Gilt. Both 'Index' and 'Index/ETF' appear in the source. |
| `plan` | TEXT |  | Regular or Direct plan. |
| `launch_date` | TEXT |  | Scheme launch date, YYYY-MM-DD. |
| `benchmark` | TEXT |  | Benchmark index the scheme is measured against. |
| `expense_ratio_pct` | REAL |  | Annual expense ratio, percent of assets. |
| `exit_load_pct` | REAL |  | Exit load, percent charged on early redemption. |
| `min_sip_amount` | INTEGER |  | Minimum SIP instalment, INR. |
| `min_lumpsum_amount` | INTEGER |  | Minimum one-time investment, INR. |
| `fund_manager` | TEXT |  | Name of the fund manager. |
| `risk_category` | TEXT |  | Riskometer category of the scheme. |
| `sebi_category_code` | TEXT |  | Internal category code used in the source file. |

## fact_nav

Daily NAV of each scheme. Source: 02_nav_history.csv. Grain: one row per scheme per date.

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK, FK -> dim_fund.amfi_code | AMFI scheme code, the numeric ID of a scheme variant (for example Regular or Direct plan). Join key to dim_fund. Some codes in this dataset point to different schemes on the live AMFI/mfapi.in feed. |
| `date_key` | INTEGER | PK, FK -> dim_date.date_key | Date as an integer YYYYMMDD. Join key to dim_date. |
| `nav` | REAL |  | Net asset value per unit, INR. Always greater than 0. |
| `is_filled` | INTEGER |  | 1 if this NAV was forward-filled for a missing day (holiday), 0 if it came from the source. |

## fact_transactions

Investor transactions. Source: 08_investor_transactions.csv. Grain: one row per transaction.

| Column | Type | Key | Description |
|---|---|---|---|
| `transaction_id` | INTEGER | PK | Surrogate key, assigned on load. |
| `investor_id` | TEXT |  | Anonymised investor identifier. |
| `date_key` | INTEGER | FK -> dim_date.date_key | Date as an integer YYYYMMDD. Join key to dim_date. |
| `amfi_code` | INTEGER | FK -> dim_fund.amfi_code | AMFI scheme code, the numeric ID of a scheme variant (for example Regular or Direct plan). Join key to dim_fund. Some codes in this dataset point to different schemes on the live AMFI/mfapi.in feed. |
| `transaction_type` | TEXT |  | SIP, Lumpsum or Redemption (standardised). |
| `amount_inr` | REAL |  | Transaction amount in INR. Always greater than 0. |
| `state` | TEXT |  | Investor's state. |
| `city` | TEXT |  | Investor's city. |
| `city_tier` | TEXT |  | City tier classification as supplied. |
| `age_group` | TEXT |  | Investor age band. |
| `gender` | TEXT |  | Investor gender as supplied. |
| `annual_income_lakh` | REAL |  | Investor's annual income, in lakh INR (1 lakh = 100,000). |
| `payment_mode` | TEXT |  | How the payment was made (for example UPI, Net Banking). |
| `kyc_status` | TEXT |  | KYC verification status as supplied (for example Verified, Pending). |

## fact_performance

Performance and risk figures per scheme, as supplied. Source: 07_scheme_performance.csv. Grain: one row per scheme.

| Column | Type | Key | Description |
|---|---|---|---|
| `amfi_code` | INTEGER | PK, FK -> dim_fund.amfi_code | AMFI scheme code, the numeric ID of a scheme variant (for example Regular or Direct plan). Join key to dim_fund. Some codes in this dataset point to different schemes on the live AMFI/mfapi.in feed. |
| `return_1yr_pct` | REAL |  | 1-year return, percent. |
| `return_3yr_pct` | REAL |  | 3-year return, percent (annualised as supplied). |
| `return_5yr_pct` | REAL |  | 5-year return, percent (annualised as supplied). |
| `benchmark_3yr_pct` | REAL |  | Benchmark's 3-year return, percent. |
| `alpha` | REAL |  | Excess return versus the benchmark, as supplied. |
| `beta` | REAL |  | Sensitivity to the benchmark, as supplied. |
| `sharpe_ratio` | REAL |  | Return per unit of total risk, as supplied. |
| `sortino_ratio` | REAL |  | Return per unit of downside risk, as supplied. |
| `std_dev_ann_pct` | REAL |  | Annualised standard deviation of returns, percent. |
| `max_drawdown_pct` | REAL |  | Largest peak-to-trough fall, percent, as supplied. |
| `aum_crore` | REAL |  | Scheme AUM, crore INR (1 crore = 10,000,000). |
| `expense_ratio_pct` | REAL |  | Annual expense ratio, percent, as in 07_scheme_performance.csv. |
| `morningstar_rating` | INTEGER |  | Morningstar star rating (1-5). |
| `risk_grade` | TEXT |  | Risk grade of the scheme as supplied. |
| `anomaly_flag` | TEXT |  | Semicolon-separated list of data checks the row failed (for example expense_ratio_out_of_range). Blank if none. |

## fact_aum

Assets under management by fund house. Source: 03_aum_by_fund_house.csv. Grain: one row per fund house per date.

| Column | Type | Key | Description |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK -> dim_date.date_key | Reporting date as YYYYMMDD (quarter-end dates in the source). |
| `fund_house` | TEXT | PK | Asset management company (AMC). Short names were expanded to one consistent full name during cleaning. |
| `aum_lakh_crore` | REAL |  | AUM in lakh crore INR (1 lakh crore = 1,000,000,000,000). |
| `aum_crore` | REAL |  | Assets under management, in crore INR (1 crore = 10,000,000). |
| `num_schemes` | INTEGER |  | Number of schemes run by the fund house. |

## fact_sip_inflows

Industry SIP statistics. Source: 04_monthly_sip_inflows.csv. Grain: one row per month.

| Column | Type | Key | Description |
|---|---|---|---|
| `month` | TEXT | PK | Month, YYYY-MM. |
| `sip_inflow_crore` | REAL |  | Monthly SIP inflow, crore INR. |
| `active_sip_accounts_crore` | REAL |  | Active SIP accounts, in crore. |
| `new_sip_accounts_lakh` | REAL |  | New SIP accounts registered in the month, in lakh. |
| `sip_aum_lakh_crore` | REAL |  | AUM held through SIPs, lakh crore INR. |
| `yoy_growth_pct` | REAL |  | Year-on-year growth percent as supplied. Blank for the first 12 months (no prior year). |

## fact_category_inflows

Net inflows by fund category. Source: 05_category_inflows.csv. Grain: one row per month per category.

| Column | Type | Key | Description |
|---|---|---|---|
| `month` | TEXT | PK | Month, YYYY-MM. |
| `category` | TEXT | PK | Broad category, for example Equity or Debt. |
| `net_inflow_crore` | REAL |  | Net inflow (purchases minus redemptions) for the category, crore INR. |

## fact_folio_count

Industry folio counts. Source: 06_industry_folio_count.csv. Grain: one row per reporting month.

| Column | Type | Key | Description |
|---|---|---|---|
| `month` | TEXT | PK | Reporting month, YYYY-MM (the source gives quarterly snapshots). |
| `total_folios_crore` | REAL |  | Total folios, in crore. |
| `equity_folios_crore` | REAL |  | Equity folios, in crore. |
| `debt_folios_crore` | REAL |  | Debt folios, in crore. |
| `hybrid_folios_crore` | REAL |  | Hybrid folios, in crore. |
| `others_folios_crore` | REAL |  | Other folios, in crore. |

## fact_benchmark

Closing values of benchmark indices. Source: 10_benchmark_indices.csv. Grain: one row per index per date.

| Column | Type | Key | Description |
|---|---|---|---|
| `date_key` | INTEGER | PK, FK -> dim_date.date_key | Date as an integer YYYYMMDD. Join key to dim_date. |
| `index_name` | TEXT | PK | Name of the benchmark index. |
| `close_value` | REAL |  | Index closing value. |

## fact_portfolio_holdings

Stocks held by each scheme. Source: 09_portfolio_holdings.csv. Grain: one row per scheme per stock per portfolio date.

| Column | Type | Key | Description |
|---|---|---|---|
| `holding_id` | INTEGER | PK | Surrogate key, assigned on load. |
| `amfi_code` | INTEGER | FK -> dim_fund.amfi_code | AMFI scheme code, the numeric ID of a scheme variant (for example Regular or Direct plan). Join key to dim_fund. Some codes in this dataset point to different schemes on the live AMFI/mfapi.in feed. |
| `stock_symbol` | TEXT |  | Stock exchange ticker symbol. |
| `stock_name` | TEXT |  | Company name. |
| `sector` | TEXT |  | Sector of the stock. |
| `weight_pct` | REAL |  | Weight of the stock in the scheme portfolio, percent. |
| `market_value_cr` | REAL |  | Market value of the holding, crore INR. |
| `current_price_inr` | REAL |  | Stock price, INR. |
| `date_key` | INTEGER | FK -> dim_date.date_key | Portfolio date as YYYYMMDD. |

## Cleaning rules

- **Dates** are read as ISO (YYYY-MM-DD) first; anything else is read day-first. Unreadable dates are dropped.
- **fund_master, scheme_performance, aum**: fund house short names (for example "ICICI Prudential MF") expanded to one full name.
- **nav_history**: sorted by scheme and date, duplicates removed, NAV <= 0 treated as missing, missing weekdays forward-filled and flagged with `is_filled = 1`.
- **investor_transactions**: transaction types standardised to SIP / Lumpsum / Redemption, rows with amount <= 0 or unknown type removed, KYC values title-cased and reported.
- **scheme_performance**: values checked as numeric, expense ratio checked against 0.1-2.5%, outliers flagged in `anomaly_flag` (rows are flagged, not dropped).
- **Foreign keys**: rows whose `amfi_code` is not in fund_master are removed from the fact tables and counted in `reports/cleaning_report.md`.
- Full counts for every file are in `reports/cleaning_report.md`.

## Known data issues

- Several scheme codes in this dataset return different schemes on the live mfapi.in feed (documented in Day 1).
- `sub_category` contains both "Index" and "Index/ETF"; they were left as supplied.
- `fact_portfolio_holdings` holds a single portfolio date.
- NAV history is about 4.6 years, so a 5-year return cannot be calculated from it.
- The performance figures in `fact_performance` are as supplied and may differ from values recomputed from NAV.
