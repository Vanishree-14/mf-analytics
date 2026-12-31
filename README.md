# Bluestock Mutual Fund Analytics (Capstone)

End-to-end analysis of 40 mutual fund schemes from 10 asset management companies: data ingestion, cleaning, a SQLite star schema, performance and risk metrics, exploratory analysis, advanced analytics and a 4-page Power BI dashboard.

Author: Vani Shree (GitHub: Vanishree-14)

## Quick start

```
python -m venv .venv
.venv\Scripts\activate            # Windows (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
pip install kaleido               # lets Plotly save PNG charts (used in the EDA notebook)
python etl_pipeline.py            # download -> clean -> build the SQLite database
```

`etl_pipeline.py` options: `--skip-download` (reuse the CSVs already in `data/raw`), `--with-live-nav` (also fetch NAV from mfapi.in), `--keep-going` (do not stop at the first failed step). It writes a log to `logs/` and returns exit code 0 only if every step worked.

The database file `bluestock_mf.db` is not committed (`*.db` is in `.gitignore`). The pipeline rebuilds it from `sql/schema.sql` and the cleaned CSVs.

Then run the notebooks in `notebooks/` in this order: `Performance_Analytics.ipynb`, `EDA_Analysis.ipynb`, `Advanced_Analytics.ipynb` (select the `.venv` kernel and Run All). `python prepare_dashboard_data.py` rebuilds the tables used by the Power BI file.

## Repository layout

| Path | What it holds |
|---|---|
| `etl_pipeline.py` | One-command pipeline (download, clean, load) with logging, retries and checks |
| `download_data.py`, `data_cleaning.py`, `build_database.py` | The three pipeline steps |
| `data_ingestion.py`, `live_nav_fetch.py` | Day 1 profiling of the CSVs and live NAV fetch from mfapi.in |
| `make_data_dictionary.py`, `data_dictionary.md` | Data dictionary generated from the database |
| `recommender.py` | Fund recommender: top 3 by Sharpe ratio for Low / Moderate / High risk |
| `prepare_dashboard_data.py` | Builds the 11 tables loaded into Power BI |
| `finalize_eda.py`, `finalize_advanced.py` | Add the written findings to the notebooks as Markdown cells |
| `notebooks/` | `Performance_Analytics`, `EDA_Analysis`, `Advanced_Analytics` |
| `sql/` | `schema.sql` (star schema) and `queries.sql` (10 analytical queries) |
| `data/raw`, `data/processed` | Source CSVs and cleaned CSVs (`*_clean.csv`, plus scorecard and alpha/beta outputs) |
| `dashboard/` | `bluestock_mf_dashboard.pbix`, a PDF export, 4 page screenshots, `data/` tables |
| `reports/` | Charts, VaR/CVaR report, cohort, SIP continuity and HHI tables, written findings |

Mapping to the suggested folder structure: `etl_pipeline.py` and `recommender.py` sit in the main folder instead of `scripts/` so that every script finds its data with `pathlib` relative to its own location. The performance notebook is `Performance_Analytics.ipynb`, the dashboard file is `dashboard/bluestock_mf_dashboard.pbix`, and the database is created at `bluestock_mf.db` in the main folder.

## Deliverables

| ID | Deliverable | Where |
|---|---|---|
| D1 | ETL pipeline script | `etl_pipeline.py` |
| D2 | SQLite database | rebuilt by the pipeline; schema in `sql/schema.sql`, queries in `sql/queries.sql` |
| D3 | EDA notebook | `notebooks/EDA_Analysis.ipynb` (17 charts, 10 findings), PNGs in `reports/charts/` |
| D4 | Performance metrics | `notebooks/Performance_Analytics.ipynb`, `data/processed/fund_scorecard.csv`, `alpha_beta.csv`, `tracking_error.csv` |
| D5 | Dashboard | `dashboard/bluestock_mf_dashboard.pbix` (4 pages, slicers on every page) |
| D6 | Advanced analytics | `notebooks/Advanced_Analytics.ipynb`, `recommender.py`, `reports/var_cvar_report.csv` |
| D7 | Final report and slides | `reports/Final_Report.pdf`, `reports/Presentation.pptx` (pending) |

## Method notes

- **Cleaning.** Dates parsed to datetime, NAV sorted by scheme and date, duplicates removed, NAV must be above 0, missing weekdays forward-filled and flagged (`is_filled`). Transaction types standardised to SIP / Lumpsum / Redemption. Weekends are not added, so daily returns are not diluted by zero-return days.
- **Returns and CAGR.** Daily return = NAV(t) / NAV(t-1) - 1. CAGR is annualised with `252 / n_trading_days`. A scheme's CAGR is left blank if its history is shorter than the period.
- **Risk.** Sharpe uses a 6.5% risk-free rate and annualises with sqrt(252). Sortino uses the standard deviation of negative-return days. Alpha and beta come from `scipy.stats.linregress` against Nifty 100 daily returns, with alpha = intercept x 252. Maximum drawdown = min(NAV / running max - 1). Historical VaR (95%) is the 5th percentile of daily returns and CVaR the average of returns at or below it. Rolling Sharpe uses a 90-day window.
- **Scorecard (0 to 100).** 30% 3-year return, 25% Sharpe, 20% alpha, 15% expense ratio (inverse) and 10% maximum drawdown, each as a percentile rank across the 40 schemes.
- **Units.** Column names carry units: `aum_lakh_crore` is fund-house AUM in lakh crore INR, `aum_crore` is scheme AUM in crore INR.

## Key results

- **Scorecard top 3:** Mirae Asset Large Cap (86.2), ICICI Pru Midcap (82.3), Kotak Flexicap (82.0). Worst drawdown: SBI Small Cap (Direct) at -52.6%.
- **Industry:** SBI leads with Rs 12.5 lakh crore (19.9% of the 10 fund houses' AUM). Monthly SIP inflow rose from Rs 11,517 Cr (Jan 2022) to Rs 31,002 Cr (Dec 2025), 2.7x. Total folios grew from 13.26 Cr to 26.12 Cr.
- **Risk:** the largest 95% daily VaR belongs to small-cap schemes (SBI Small Cap Direct: VaR -2.69%, CVaR -3.24%).
- **Sector concentration:** Axis Bluechip (Regular) is the most sector-concentrated equity fund (HHI 2,968, IT at 49% of disclosed holdings).

## Data limitations

- NAV history is 4.4 years, so no scheme has a 5-year CAGR.
- The brief states that NAV is simulated forward from real values. Cross-fund correlation of daily returns is close to zero, and equity funds' 2024 returns do not follow the Nifty 50. Beta, correlation and alpha should be read with that in mind.
- Five of the six scheme codes given for the live mfapi.in fetch return different schemes (for example 125497 returns SBI Small Cap, not HDFC Top 100). Only 118632 matches.
- Sharpe equals the 3-year return for three liquid funds in the supplied performance file, which points to a source-data error. The recommender leaves those out by default.
- Investor SIP dates are not monthly-regular (average gap about 65 days), so the "at-risk" share (about 98%) reflects the data, not necessarily investor behaviour.
- The 10 fund houses add up to Rs 62.7 lakh crore, below the industry total of about Rs 81 lakh crore quoted in the brief.
