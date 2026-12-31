"""Build the tables that Power BI imports.

Reads the cleaned data in data/processed/ (plus fund_scorecard.csv and reports/var_cvar_report.csv)
and writes 11 CSV files to dashboard/data/. Run it again whenever the source data changes.

    python prepare_dashboard_data.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
PROC, REPORTS, OUT = ROOT / "data" / "processed", ROOT / "reports", ROOT / "dashboard" / "data"
OUT.mkdir(parents=True, exist_ok=True)

INDEX_TOKENS = {"nifty50": "nifty50", "nifty100": "nifty100"}


def read(name, folder=PROC, **kw):
    path = folder / name
    if not path.exists():
        raise SystemExit(f"Missing file: {path}\nRun the earlier steps first (data_cleaning.py, the Performance notebook, the Advanced notebook).")
    return pd.read_csv(path, low_memory=False, **kw)


def short_name(row):
    base = re.sub(r"\s*-\s*(Regular|Direct)(\s+Plan)?\s*-\s*Growth.*$", "", row["scheme_name"], flags=re.I)
    return f"{base} ({'D' if str(row['plan']).lower().startswith('d') else 'R'})"


def month_start(series):
    return pd.to_datetime(series.astype(str) + "-01")


def save(df, name):
    numeric = df.select_dtypes("number").columns
    df[numeric] = df[numeric].round(4)
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    df.to_csv(OUT / name, index=False)
    print(f"  {name:32s} {len(df):>7,} rows, {df.shape[1]} columns")


def index_columns(bench):
    key = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())
    found = {}
    for label, token in INDEX_TOKENS.items():
        match = next((n for n in bench["index_name"].unique() if token in key(n)), None)
        if match is None:
            raise SystemExit(f"No index named like '{token}' in 10_benchmark_indices_clean.csv. Found: {sorted(bench['index_name'].unique())}")
        found[label] = match
    return found


def main():
    print("Reading cleaned data ...")
    master = read("01_fund_master_clean.csv", parse_dates=["launch_date"])
    nav = read("02_nav_history_clean.csv", parse_dates=["date"])
    aum = read("03_aum_by_fund_house_clean.csv", parse_dates=["date"])
    sip = read("04_monthly_sip_inflows_clean.csv")
    cat = read("05_category_inflows_clean.csv")
    folio = read("06_industry_folio_count_clean.csv")
    perf = read("07_scheme_performance_clean.csv")
    tx = read("08_investor_transactions_clean.csv", parse_dates=["transaction_date"])
    bench = read("10_benchmark_indices_clean.csv", parse_dates=["date"])
    score = read("fund_scorecard.csv")
    var_path = REPORTS / "var_cvar_report.csv"
    var = pd.read_csv(var_path) if var_path.exists() else None

    print("\nWriting dashboard tables to dashboard/data/")
    master["short_name"] = master.apply(short_name, axis=1)

    # ---- dimensions
    dim_fund = master[["amfi_code", "scheme_name", "short_name", "fund_house", "category", "sub_category", "plan",
                       "launch_date", "benchmark", "expense_ratio_pct", "exit_load_pct", "fund_manager", "risk_category"]]
    save(dim_fund.copy(), "dim_fund.csv")
    save(pd.DataFrame({"fund_house": sorted(master["fund_house"].dropna().unique())}), "dim_fund_house.csv")

    all_dates = pd.concat([nav["date"], aum["date"], tx["transaction_date"], bench["date"],
                           month_start(sip["month"]), month_start(cat["month"]), month_start(folio["month"])])
    days = pd.date_range(all_dates.min().replace(month=1, day=1), pd.Timestamp(year=all_dates.max().year, month=12, day=31), freq="D")
    dim_date = pd.DataFrame({"date": days, "year": days.year, "quarter": "Q" + days.quarter.astype(str),
                             "month_number": days.month, "month_name": days.strftime("%b"),
                             "year_month": days.strftime("%Y-%m"), "is_weekday": (days.dayofweek < 5).astype(int)})
    save(dim_date, "dim_date.csv")

    # ---- NAV with benchmark (rebased to 100 at each fund's first date)
    idx = index_columns(bench)
    bw = bench.pivot(index="date", columns="index_name", values="close_value").sort_index().ffill()
    nav = nav.sort_values(["amfi_code", "date"]).merge(
        bw[[idx["nifty50"], idx["nifty100"]]].rename(columns={idx["nifty50"]: "nifty50", idx["nifty100"]: "nifty100"}).reset_index(),
        on="date", how="left")
    grp = nav.groupby("amfi_code")
    nav["nav_rebased"] = grp["nav"].transform(lambda s: s / s.iloc[0] * 100)
    for col in ("nifty50", "nifty100"):
        nav[f"{col}_rebased"] = grp[col].transform(lambda s: s / s.dropna().iloc[0] * 100 if s.notna().any() else s)
    nav["daily_return_pct"] = grp["nav"].pct_change() * 100
    save(nav[["amfi_code", "date", "nav", "nav_rebased", "nifty50_rebased", "nifty100_rebased", "daily_return_pct"]], "nav_vs_benchmark.csv")

    # ---- performance: supplied metrics + our own scorecard and VaR
    keep = ["amfi_code", "return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio",
            "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct", "aum_crore", "expense_ratio_pct", "morningstar_rating",
            "risk_grade", "anomaly_flag"]
    fact_perf = perf[[c for c in keep if c in perf.columns]].copy()
    mine = {"cagr_1yr": "calc_cagr_1yr", "cagr_3yr": "calc_cagr_3yr", "sharpe": "calc_sharpe", "sortino": "calc_sortino",
            "alpha": "calc_alpha", "beta": "calc_beta", "max_drawdown": "calc_max_drawdown",
            "score": "score", "overall_rank": "overall_rank", "category_rank": "category_rank"}
    sc = score[["amfi_code"] + [c for c in mine if c in score.columns]].rename(columns=mine)
    for c in ("calc_cagr_1yr", "calc_cagr_3yr", "calc_max_drawdown"):
        if c in sc:
            sc[c] = sc[c] * 100                      # stored as fractions in the scorecard; show as percent
    fact_perf = fact_perf.merge(sc, on="amfi_code", how="left")
    if var is not None:
        fact_perf = fact_perf.merge(var[["amfi_code", "var_95_pct", "cvar_95_pct"]], on="amfi_code", how="left")
    save(fact_perf, "fact_performance.csv")

    # ---- transactions
    t = tx.copy()
    t["month_start"] = t["transaction_date"].dt.to_period("M").dt.to_timestamp()
    save(t, "fact_transactions.csv")

    # ---- industry tables
    a = aum.copy()
    a["year"] = a["date"].dt.year
    save(a, "fact_aum.csv")

    s = sip.copy()
    s["month_start"] = month_start(s["month"])
    n50 = bw[idx["nifty50"]]
    month_end = n50.groupby(n50.index.to_period("M")).last()
    s["nifty50_month_end_close"] = s["month_start"].dt.to_period("M").map(month_end)
    save(s.drop(columns=["month"]), "fact_sip_inflows.csv")

    c = cat.copy()
    c["month_start"] = month_start(c["month"])
    save(c.drop(columns=["month"]), "fact_category_inflows.csv")

    f = folio.copy()
    f["month_start"] = month_start(f["month"])
    save(f.drop(columns=["month"]), "fact_folio_count.csv")

    # ---- headline facts (disconnected table used by KPI cards)
    last_sip, last_folio = s.sort_values("month_start").iloc[-1], f.sort_values("month_start").iloc[-1]
    latest_aum = a[a["date"] == a["date"].max()]["aum_lakh_crore"].sum()
    facts = pd.DataFrame([
        ("Industry AUM", 81.0, "lakh crore", "Capstone brief (Dec 2025)"),
        ("Industry schemes", 1908, "count", "Capstone brief (Dec 2025)"),
        ("Top-10 AMC AUM (latest)", round(latest_aum, 2), "lakh crore", "03_aum_by_fund_house"),
        ("SIP inflow (latest month)", last_sip["sip_inflow_crore"], "crore", "04_monthly_sip_inflows"),
        ("SIP inflow (peak month)", s["sip_inflow_crore"].max(), "crore", "04_monthly_sip_inflows"),
        ("Folios (latest)", last_folio["total_folios_crore"], "crore", "06_industry_folio_count"),
    ], columns=["metric", "value", "unit", "source"])
    save(facts, "kpi_facts.csv")
    print("\nDone. Now follow Dashboard_Build_Guide.md to load these files in Power BI.")


if __name__ == "__main__":
    main()
