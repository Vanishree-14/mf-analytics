"""Clean the raw datasets.

Reads data/raw/*.csv, writes 10 cleaned CSVs to data/processed/*_clean.csv
and a log of every change to reports/cleaning_report.md.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW, OUT, REPORTS = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "reports"
OUT.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

# ---- settings you can change -------------------------------------------------
FILL_CALENDAR_DAYS = False        # False: fill missing weekdays only; True: fill every calendar day
EXPENSE_RANGE = (0.1, 2.5)        # allowed expense ratio, in percent
KYC_ALLOWED = {"Verified", "Pending", "Rejected"}   # other values are reported, not dropped
FUND_HOUSE_MAP = {                # short names -> one consistent full name
    "ICICI Prudential MF": "ICICI Prudential Mutual Fund",
    "Nippon India MF": "Nippon India Mutual Fund",
    "Kotak Mahindra MF": "Kotak Mahindra Mutual Fund",
    "Mirae Asset MF": "Mirae Asset Mutual Fund",
    "Aditya Birla Sun Life MF": "Aditya Birla Sun Life Mutual Fund",
}
TYPE_MAP = {                      # letters-only, lower case -> standard value
    "sip": "SIP", "systematicinvestmentplan": "SIP",
    "lumpsum": "Lumpsum", "lumpsump": "Lumpsum", "onetime": "Lumpsum", "purchase": "Lumpsum",
    "redemption": "Redemption", "redeem": "Redemption", "withdrawal": "Redemption",
}
# -------------------------------------------------------------------------------

lines, summary = [], []


def section(title):
    print(f"\n=== {title} ===")
    lines.extend(["", f"## {title}"])


def say(msg):
    print("  " + msg)
    lines.append("- " + msg)


def read(name):
    df = pd.read_csv(RAW / name, low_memory=False)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = df[c].map(lambda v: v.strip() if isinstance(v, str) else v).replace("", np.nan)
    return df


def to_dates(series):
    """ISO dates first; anything left is read day-first (Indian dd-mm-yyyy)."""
    s = series.astype("object")
    parsed = pd.to_datetime(s, format="ISO8601", errors="coerce")
    left = parsed.isna() & s.notna()
    if left.any():
        second = pd.to_datetime(s.where(left), dayfirst=True, format="mixed", errors="coerce")
        parsed = parsed.fillna(second)
    return parsed


def to_months(series):
    return to_dates(series.astype("object").map(lambda v: f"{v}-01" if isinstance(v, str) and len(v) == 7 else v))


def numeric(df, cols):
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")


def drop_bad_dates(df, col, label):
    bad = df[col].isna()
    if bad.any():
        say(f"{int(bad.sum())} rows with an unreadable {col} removed")
    return df[~bad]


def dedupe(df, subset):
    n = int(df.duplicated(subset=subset).sum())
    if n:
        say(f"{n} duplicate rows on {subset if subset else 'all columns'} removed (kept the last)")
    return df.drop_duplicates(subset=subset, keep="last")


def drop_orphans(df, codes):
    mask = ~df["amfi_code"].isin(codes)
    n = int(mask.sum())
    if n:
        pct = n / len(df)
        sample = [int(x) for x in sorted(df.loc[mask, "amfi_code"].unique())[:8]]
        say(f"{n} rows ({pct:.1%}) use an amfi_code that is not in fund_master, e.g. {sample}. Removed so foreign keys hold")
        if pct > 0.05:
            say("WARNING: more than 5% of the rows were removed here. Check this before relying on the data")
    return df[~mask]


def finish(raw_name, df, raw_rows, date_cols=(), month_cols=()):
    for c in date_cols:
        df[c] = df[c].dt.strftime("%Y-%m-%d")
    for c in month_cols:
        df[c] = df[c].dt.strftime("%Y-%m")
    out_name = raw_name.replace(".csv", "_clean.csv")
    df.to_csv(OUT / out_name, index=False)
    summary.append((raw_name, raw_rows, len(df)))
    say(f"saved {out_name}: {raw_rows} -> {len(df)} rows")


# ---------------------------------------------------------------------------
def clean_master():
    name = "01_fund_master.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    bad = df["amfi_code"].isna()
    if bad.any():
        say(f"{int(bad.sum())} rows without a valid amfi_code removed")
    df = df[~bad].copy()
    df["amfi_code"] = df["amfi_code"].astype("int64")
    df["fund_house"] = df["fund_house"].replace(FUND_HOUSE_MAP)
    numeric(df, ["expense_ratio_pct", "exit_load_pct", "min_sip_amount", "min_lumpsum_amount"])
    df["launch_date"] = to_dates(df["launch_date"])
    n_bad = int(df["launch_date"].isna().sum())
    if n_bad:
        say(f"{n_bad} launch dates could not be read (left blank)")
    df = dedupe(df, ["amfi_code"])
    say(f"fund houses: {df['fund_house'].nunique()}, sub-categories: {df['sub_category'].nunique()}")
    finish(name, df, raw_rows, date_cols=["launch_date"])
    return df


def clean_nav(codes):
    name = "02_nav_history.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df["date"] = to_dates(df["date"])
    df = df.dropna(subset=["amfi_code", "date"]).copy()
    df["amfi_code"] = df["amfi_code"].astype("int64")
    invalid = df["nav"].isna() | (df["nav"] <= 0)
    if invalid.any():
        say(f"{int(invalid.sum())} NAV values are missing or <= 0; treated as missing and forward-filled")
    df.loc[invalid, "nav"] = np.nan
    df = dedupe(df, ["amfi_code", "date"])
    df = drop_orphans(df, codes)
    df = df.sort_values(["amfi_code", "date"])

    freq = "D" if FILL_CALENDAR_DAYS else "B"
    parts = []
    for code, g in df.groupby("amfi_code"):
        s = g.set_index("date")["nav"]
        idx = pd.date_range(s.index.min(), s.index.max(), freq=freq).union(s.index)
        full = s.reindex(idx)
        filled = full.isna()
        full = full.ffill()
        parts.append(pd.DataFrame({"amfi_code": code, "date": idx, "nav": full.values, "is_filled": filled.astype(int).values}))
    out = pd.concat(parts, ignore_index=True)
    out = out.dropna(subset=["nav"])
    say(f"{int(out['is_filled'].sum())} missing {'days' if FILL_CALENDAR_DAYS else 'weekdays (holidays)'} forward-filled; flagged with is_filled = 1")
    if not (out["nav"] > 0).all():
        say("WARNING: NAV <= 0 still present")
    say(f"NAV validation: all {len(out)} rows have NAV > 0" if (out["nav"] > 0).all() else "NAV validation FAILED")
    finish(name, out, raw_rows, date_cols=["date"])
    return out


def clean_transactions(codes):
    name = "08_investor_transactions.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)

    key = df["transaction_type"].astype("object").map(
        lambda v: "".join(ch for ch in v.lower() if ch.isalpha()) if isinstance(v, str) else v)
    mapped = key.map(TYPE_MAP)
    unknown = mapped.isna()
    if unknown.any():
        say(f"{int(unknown.sum())} rows with an unknown transaction_type removed: "
            f"{sorted(df.loc[unknown, 'transaction_type'].dropna().unique())[:6]}")
    changed = int((mapped.notna() & (mapped != df["transaction_type"])).sum())
    if changed:
        say(f"{changed} transaction_type values standardised to SIP / Lumpsum / Redemption")
    df["transaction_type"] = mapped
    df = df[~unknown].copy()

    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    bad_amt = df["amount_inr"].isna() | (df["amount_inr"] <= 0)
    if bad_amt.any():
        say(f"{int(bad_amt.sum())} rows with amount_inr missing or <= 0 removed")
    df = df[~bad_amt].copy()

    df["transaction_date"] = to_dates(df["transaction_date"])
    df = drop_bad_dates(df, "transaction_date", name)

    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    df = df.dropna(subset=["amfi_code"]).copy()
    df["amfi_code"] = df["amfi_code"].astype("int64")
    numeric(df, ["annual_income_lakh"])

    df["kyc_status"] = df["kyc_status"].map(lambda v: v.title() if isinstance(v, str) else v)
    counts = df["kyc_status"].value_counts(dropna=False).to_dict()
    say(f"kyc_status values: {counts}")
    odd = set(df["kyc_status"].dropna().unique()) - KYC_ALLOWED
    if odd:
        say(f"kyc_status values outside {sorted(KYC_ALLOWED)}: {sorted(odd)} (kept, check them)")
    if df["kyc_status"].isna().any():
        say(f"{int(df['kyc_status'].isna().sum())} rows have no kyc_status")

    df = dedupe(df, None)
    df = drop_orphans(df, codes)
    if (df["amount_inr"] % 1 == 0).all():
        df["amount_inr"] = df["amount_inr"].astype("int64")
    df = df.sort_values(["transaction_date", "investor_id"])
    finish(name, df, raw_rows, date_cols=["transaction_date"])
    return df


def clean_performance(codes):
    name = "07_scheme_performance.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    df = df.dropna(subset=["amfi_code"]).copy()
    df["amfi_code"] = df["amfi_code"].astype("int64")
    df["fund_house"] = df["fund_house"].replace(FUND_HOUSE_MAP)
    df = dedupe(df, ["amfi_code"])
    df = drop_orphans(df, codes)

    df["anomaly_flag"] = ""

    def flag(mask, text):
        df.loc[mask, "anomaly_flag"] = df.loc[mask, "anomaly_flag"].map(lambda s: (s + "; " if s else "") + text)

    num_cols = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta",
                "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct", "aum_crore",
                "expense_ratio_pct", "morningstar_rating"]
    for c in num_cols:
        original = df[c]
        df[c] = pd.to_numeric(original, errors="coerce")
        bad = original.notna() & df[c].isna()
        if bad.any():
            say(f"{int(bad.sum())} non-numeric values in {c} set to blank and flagged")
            flag(bad, f"non_numeric_{c}")

    lo, hi = EXPENSE_RANGE
    out_of_range = df["expense_ratio_pct"].notna() & ~df["expense_ratio_pct"].between(lo, hi)
    say(f"{int(out_of_range.sum())} schemes have expense_ratio_pct outside {lo}-{hi}%")
    flag(out_of_range, "expense_ratio_out_of_range")

    for c in ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct"]:
        q1, q3 = df[c].quantile([0.25, 0.75])
        fence = 3 * (q3 - q1)
        outlier = df[c].notna() & ((df[c] < q1 - fence) | (df[c] > q3 + fence))
        if outlier.any():
            say(f"{int(outlier.sum())} outliers in {c} (3 x IQR rule) flagged")
        flag(outlier, f"{c}_outlier")

    say(f"{int((df['anomaly_flag'] != '').sum())} of {len(df)} schemes carry at least one flag")
    df["anomaly_flag"] = df["anomaly_flag"].replace("", np.nan)
    finish(name, df, raw_rows)
    return df


def clean_aum(codes_unused=None):
    name = "03_aum_by_fund_house.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["date"] = to_dates(df["date"])
    df = drop_bad_dates(df, "date", name).copy()
    df["fund_house"] = df["fund_house"].replace(FUND_HOUSE_MAP)
    numeric(df, ["aum_lakh_crore", "aum_crore", "num_schemes"])
    df = dedupe(df, ["date", "fund_house"])
    mismatch = int(((df["aum_lakh_crore"] * 100000 - df["aum_crore"]).abs() > 1000).sum())
    say(f"{mismatch} rows where aum_crore differs from aum_lakh_crore x 100,000 by more than 1,000")
    finish(name, df.sort_values(["date", "fund_house"]), raw_rows, date_cols=["date"])


def clean_sip():
    name = "04_monthly_sip_inflows.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["month"] = to_months(df["month"])
    df = drop_bad_dates(df, "month", name).copy()
    numeric(df, [c for c in df.columns if c != "month"])
    df = dedupe(df, ["month"])
    say(f"{int(df['yoy_growth_pct'].isna().sum())} blank yoy_growth_pct values (first 12 months have no prior year; left blank)")
    finish(name, df.sort_values("month"), raw_rows, month_cols=["month"])


def clean_category():
    name = "05_category_inflows.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["month"] = to_months(df["month"])
    df = drop_bad_dates(df, "month", name).copy()
    numeric(df, ["net_inflow_crore"])
    df = dedupe(df, ["month", "category"])
    finish(name, df.sort_values(["month", "category"]), raw_rows, month_cols=["month"])


def clean_folios():
    name = "06_industry_folio_count.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["month"] = to_months(df["month"])
    df = drop_bad_dates(df, "month", name).copy()
    numeric(df, [c for c in df.columns if c != "month"])
    df = dedupe(df, ["month"])
    parts = df[["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"]].sum(axis=1)
    say(f"{int(((parts - df['total_folios_crore']).abs() > 0.05).sum())} rows where the folio parts do not add up to the total (tolerance 0.05)")
    finish(name, df.sort_values("month"), raw_rows, month_cols=["month"])


def clean_holdings(codes):
    name = "09_portfolio_holdings.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    df = df.dropna(subset=["amfi_code"]).copy()
    df["amfi_code"] = df["amfi_code"].astype("int64")
    df["portfolio_date"] = to_dates(df["portfolio_date"])
    df = drop_bad_dates(df, "portfolio_date", name).copy()
    numeric(df, ["weight_pct", "market_value_cr", "current_price_inr"])
    df = dedupe(df, ["amfi_code", "stock_symbol", "portfolio_date"])
    df = drop_orphans(df, codes)
    say(f"portfolio dates in file: {sorted(df['portfolio_date'].dt.strftime('%Y-%m-%d').unique())[:5]}")
    finish(name, df, raw_rows, date_cols=["portfolio_date"])


def clean_benchmarks():
    name = "10_benchmark_indices.csv"
    section(name)
    df = read(name)
    raw_rows = len(df)
    df["date"] = to_dates(df["date"])
    df = drop_bad_dates(df, "date", name).copy()
    numeric(df, ["close_value"])
    bad = df["close_value"].isna() | (df["close_value"] <= 0)
    if bad.any():
        say(f"{int(bad.sum())} rows with close_value missing or <= 0 removed")
    df = df[~bad]
    df = dedupe(df, ["date", "index_name"])
    say(f"indices: {sorted(df['index_name'].unique())}")
    finish(name, df.sort_values(["index_name", "date"]), raw_rows, date_cols=["date"])


def main():
    master = clean_master()
    codes = set(master["amfi_code"])
    clean_nav(codes)
    clean_transactions(codes)
    clean_performance(codes)
    clean_aum()
    clean_sip()
    clean_category()
    clean_folios()
    clean_holdings(codes)
    clean_benchmarks()

    head = ["# Cleaning report", "", "| File | Raw rows | Clean rows | Change |", "|---|---|---|---|"]
    for name, raw_rows, clean_rows in sorted(summary):
        head.append(f"| {name} | {raw_rows} | {clean_rows} | {clean_rows - raw_rows:+d} |")
    (REPORTS / "cleaning_report.md").write_text("\n".join(head + lines) + "\n", encoding="utf-8")
    print(f"\nWrote {len(summary)} cleaned files to {OUT} and reports/cleaning_report.md")


if __name__ == "__main__":
    main()
