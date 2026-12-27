"""Simple fund recommender.

Usage:
    python recommender.py --risk Moderate
    python recommender.py                      (asks you for the risk appetite)
    python recommender.py --risk High --top 5

It ranks funds by the Sharpe ratio in 07_scheme_performance and keeps only the funds whose
risk_grade matches the risk appetite. This is a data exercise, not investment advice.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent

# which risk_grade values count as a match for each risk appetite
RISK_MAP = {
    "low": ["low", "low to moderate"],
    "moderate": ["moderate"],
    "high": ["moderately high", "high", "very high"],
}


def load_performance():
    for path in (ROOT / "data" / "processed" / "07_scheme_performance_clean.csv",
                 ROOT / "data" / "raw" / "07_scheme_performance.csv"):
        if path.exists():
            return pd.read_csv(path)
    raise FileNotFoundError("07_scheme_performance_clean.csv not found in data/processed. Run data_cleaning.py first.")


def recommend(risk, top_n=3, include_suspect=False, perf=None):
    """Return (table, notes). Table has the top_n funds by Sharpe ratio for the risk appetite."""
    key = str(risk).strip().lower()
    if key not in RISK_MAP:
        raise ValueError(f"Risk appetite must be Low, Moderate or High (got '{risk}').")
    perf = load_performance() if perf is None else perf.copy()
    notes = []

    grades = RISK_MAP[key]
    pool = perf[perf["risk_grade"].astype(str).str.lower().isin(grades)].copy()
    notes.append(f"{len(pool)} funds have a risk_grade of {', '.join(g.title() for g in grades)}.")

    suspect = (pool["sharpe_ratio"] - pool["return_3yr_pct"]).abs() < 1e-6
    if suspect.any() and not include_suspect:
        notes.append(f"Left out {int(suspect.sum())} fund(s) whose Sharpe ratio equals their 3-year return, which looks like a "
                     f"source-data error: {', '.join(pool.loc[suspect, 'scheme_name'])}. Use --include-suspect to keep them.")
        pool = pool[~suspect]

    pool = pool.dropna(subset=["sharpe_ratio"]).sort_values("sharpe_ratio", ascending=False).head(top_n)
    if len(pool) < top_n:
        notes.append(f"Only {len(pool)} fund(s) available for this risk appetite.")

    table = pool[["scheme_name", "fund_house", "category", "risk_grade", "sharpe_ratio", "return_3yr_pct", "expense_ratio_pct"]].copy()
    table.insert(0, "rank", range(1, len(table) + 1))
    table.columns = ["Rank", "Scheme", "Fund house", "Category", "Risk grade", "Sharpe", "3yr return %", "Expense %"]
    return table.reset_index(drop=True), notes


def main():
    parser = argparse.ArgumentParser(description="Top funds by Sharpe ratio for a risk appetite.")
    parser.add_argument("--risk", help="Low, Moderate or High")
    parser.add_argument("--top", type=int, default=3, help="how many funds to show (default 3)")
    parser.add_argument("--include-suspect", action="store_true", help="keep funds whose Sharpe equals their 3yr return")
    args = parser.parse_args()

    risk = args.risk
    if not risk:
        risk = input("Risk appetite (Low / Moderate / High): ")
    try:
        table, notes = recommend(risk, args.top, args.include_suspect)
    except (ValueError, FileNotFoundError) as err:
        sys.exit(str(err))

    print(f"\nRecommendation for risk appetite: {risk.strip().title()}\n")
    if table.empty:
        print("No funds found.")
    else:
        print(table.to_string(index=False))
    print()
    for note in notes:
        print("Note:", note)
    print("This is a data exercise based on past Sharpe ratios, not investment advice.")


if __name__ == "__main__":
    main()
