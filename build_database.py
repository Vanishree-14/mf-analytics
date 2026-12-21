"""Create bluestock_mf.db from sql/schema.sql, load the cleaned CSVs, verify row counts, test the queries."""
import sqlite3
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, event, text

ROOT = Path(__file__).resolve().parent
PROCESSED, DB = ROOT / "data" / "processed", ROOT / "bluestock_mf.db"
SCHEMA = next(p for p in (ROOT / "sql" / "schema.sql", ROOT / "schema.sql") if p.exists())
QUERIES = next((p for p in (ROOT / "sql" / "queries.sql", ROOT / "queries.sql") if p.exists()), None)
AUTO_COLS = {"transaction_id", "holding_id"}


def read(name):
    return pd.read_csv(PROCESSED / name, low_memory=False)


def date_key(series):
    return pd.to_datetime(series).dt.strftime("%Y%m%d").astype("int64")


def build_dim_date(frames):
    dates = []
    for df, col in frames:
        dates.append(pd.to_datetime(df[col], errors="coerce"))
    all_dates = pd.concat(dates).dropna()
    days = pd.date_range(all_dates.min(), all_dates.max(), freq="D")
    return pd.DataFrame({
        "date_key": days.strftime("%Y%m%d").astype("int64"),
        "full_date": days.strftime("%Y-%m-%d"),
        "year": days.year, "quarter": days.quarter, "month": days.month,
        "month_name": days.strftime("%B"), "day": days.day,
        "day_of_week": days.day_of_week, "day_name": days.strftime("%A"),
        "is_weekend": (days.day_of_week >= 5).astype(int),
    })


def main():
    master = read("01_fund_master_clean.csv")
    nav = read("02_nav_history_clean.csv")
    aum = read("03_aum_by_fund_house_clean.csv")
    sip = read("04_monthly_sip_inflows_clean.csv")
    cat = read("05_category_inflows_clean.csv")
    folio = read("06_industry_folio_count_clean.csv")
    perf = read("07_scheme_performance_clean.csv")
    tx = read("08_investor_transactions_clean.csv")
    hold = read("09_portfolio_holdings_clean.csv")
    bench = read("10_benchmark_indices_clean.csv")

    nav["date_key"] = date_key(nav["date"])
    tx["date_key"] = date_key(tx["transaction_date"])
    aum["date_key"] = date_key(aum["date"])
    bench["date_key"] = date_key(bench["date"])
    hold["date_key"] = date_key(hold["portfolio_date"])

    tables = {
        "dim_date": build_dim_date([(nav, "date"), (tx, "transaction_date"), (aum, "date"),
                                    (bench, "date"), (hold, "portfolio_date")]),
        "dim_fund": master,
        "fact_nav": nav,
        "fact_transactions": tx,
        "fact_performance": perf,
        "fact_aum": aum,
        "fact_sip_inflows": sip,
        "fact_category_inflows": cat,
        "fact_folio_count": folio,
        "fact_benchmark": bench,
        "fact_portfolio_holdings": hold,
    }
    source_files = {
        "dim_fund": "01_fund_master.csv", "fact_nav": "02_nav_history.csv", "fact_aum": "03_aum_by_fund_house.csv",
        "fact_sip_inflows": "04_monthly_sip_inflows.csv", "fact_category_inflows": "05_category_inflows.csv",
        "fact_folio_count": "06_industry_folio_count.csv", "fact_performance": "07_scheme_performance.csv",
        "fact_transactions": "08_investor_transactions.csv", "fact_portfolio_holdings": "09_portfolio_holdings.csv",
        "fact_benchmark": "10_benchmark_indices.csv",
    }

    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    con.close()

    engine = create_engine(f"sqlite:///{DB}")

    @event.listens_for(engine, "connect")
    def _foreign_keys_on(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    with engine.begin() as conn:
        for name, df in tables.items():
            cols = [r[1] for r in conn.execute(text(f"PRAGMA table_info({name})")).fetchall() if r[1] not in AUTO_COLS]
            df[cols].to_sql(name, conn, if_exists="append", index=False, chunksize=5000)
            print(f"loaded {name}: {len(df)} rows")

    print("\nRow count check (raw CSV -> cleaned CSV -> database)")
    rows, ok = [], True
    with engine.connect() as conn:
        for name, df in tables.items():
            in_db = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            raw_file = source_files.get(name)
            raw_rows = len(pd.read_csv(ROOT / "data" / "raw" / raw_file, low_memory=False)) if raw_file and (ROOT / "data" / "raw" / raw_file).exists() else None
            match = in_db == len(df)
            ok &= match
            rows.append({"table": name, "raw_csv": raw_rows, "cleaned_csv": len(df), "database": in_db, "db_matches_cleaned": match})
        print(pd.DataFrame(rows).to_string(index=False))
        print("\nAll tables match their cleaned CSVs." if ok else "\nMISMATCH: see the table above.")
        violations = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
        print("Foreign key violations:", len(violations))
        print("Integrity check:", conn.execute(text("PRAGMA integrity_check")).scalar())

    if QUERIES:
        print("\nRunning queries.sql ...")
        con = sqlite3.connect(DB)
        for i, block in enumerate(QUERIES.read_text(encoding="utf-8").split(";"), start=0):
            if "select" not in block.lower():
                continue
            title = next((ln for ln in block.splitlines() if ln.startswith("-- Q")), "-- query")
            result = pd.read_sql_query(block, con)
            print(f"\n{title}\n{result.head(5).to_string(index=False)}\n({len(result)} rows)")
        con.close()
    print(f"\nDatabase written to {DB}")


if __name__ == "__main__":
    main()
