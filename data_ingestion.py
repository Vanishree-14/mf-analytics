"""Day 1: load the CSVs in data/raw, profile them, explore fund master, validate AMFI codes."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
REPORT = ROOT / "reports" / "data_quality_summary.md"
CODE_COLS = ["amfi_code", "scheme_code", "amfi_scheme_code", "schemecode", "code"]


def clean(name):
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def find_col(df, candidates):
    lookup = {clean(c): c for c in df.columns}
    return next((lookup[c] for c in candidates if c in lookup), None)


def anomalies(df):
    notes = []
    if df.empty:
        return ["file has no rows"]
    dupes = int(df.duplicated().sum())
    if dupes:
        notes.append(f"{dupes} duplicate rows")
    for col in df.columns:
        s = df[col]
        nulls = int(s.isna().sum())
        if nulls:
            notes.append(f"{col}: {nulls} missing ({nulls / len(df):.1%})")
        if s.nunique(dropna=False) == 1:
            notes.append(f"{col}: constant value")
        if pd.api.types.is_numeric_dtype(s):
            if "nav" in clean(col) and (s <= 0).any():
                notes.append(f"{col}: {int((s <= 0).sum())} values <= 0")
        else:
            text = s.dropna().astype(str)
            if (text != text.str.strip()).any():
                notes.append(f"{col}: leading/trailing spaces")
            if "date" in clean(col):
                parsed = pd.to_datetime(text, errors="coerce", format="mixed")
                notes.append(f"{col}: stored as text, {int(parsed.isna().sum())} unparseable")
    return notes


def load_all():
    frames, findings = {}, {}
    files = sorted(RAW.glob("*.csv"))
    if not files:
        sys.exit(f"No CSV files in {RAW}. Run download_data.py first.")
    if len(files) != 10:
        print(f"WARNING: expected 10 CSV files, found {len(files)}")
    for path in files:
        try:
            df = pd.read_csv(path, low_memory=False)
        except UnicodeDecodeError:
            df = pd.read_csv(path, low_memory=False, encoding="latin-1")
        frames[path.stem.lower()] = df
        findings[path.name] = anomalies(df)
        print(f"\n{'=' * 70}\n{path.name}\nshape: {df.shape}\ndtypes:\n{df.dtypes}\nhead:\n{df.head()}")
        print("anomalies:", findings[path.name] or "none found by automated checks")
    return frames, findings


def get_frame(frames, keyword):
    matches = [n for n in frames if keyword in clean(n)]
    if len(matches) != 1:
        print(f"Expected one file containing '{keyword}', found {matches}")
        return None
    return frames[matches[0]]


def explore(master):
    wanted = {
        "Fund houses": ["fund_house", "amc", "amc_name"],
        "Categories": ["category", "scheme_category"],
        "Sub-categories": ["sub_category", "subcategory", "scheme_sub_category"],
        "Risk grades": ["risk_grade", "risk_category", "risk", "risk_level", "riskometer"],
    }
    out = []
    for label, cols in wanted.items():
        col = find_col(master, cols)
        if col is None:
            out.append(f"- {label}: column not found")
            continue
        values = sorted(master[col].dropna().astype(str).str.strip().unique())
        print(f"\n{label} ({len(values)}): {values}")
        out.append(f"- {label}: {len(values)} unique")
    return out


def codes(series):
    s = series.dropna().astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    return set(s[s != ""])


def validate(master, history):
    m_col, h_col = find_col(master, CODE_COLS), find_col(history, CODE_COLS)
    if not m_col or not h_col:
        return [f"- AMFI validation NOT run: no code column. fund_master={list(master.columns)}, "
                f"nav_history={list(history.columns)}"]
    m, h = codes(master[m_col]), codes(history[h_col])
    missing = sorted(m - h)
    out = [
        f"- Codes in fund_master: {len(m)}",
        f"- Codes in nav_history: {len(h)}",
        f"- In fund_master but missing from nav_history: {len(missing)} {missing[:20]}",
        f"- In nav_history but not in fund_master: {len(h - m)}",
        f"- Duplicate codes in fund_master: {int(master[m_col].dropna().duplicated().sum())}",
        f"- Codes that are not 6 digits: {sorted(c for c in m if not (c.isdigit() and len(c) == 6))[:20]}",
        f"- Result: {'PASS' if m and not missing else 'FAIL'}",
    ]
    d_col = find_col(history, ["date", "nav_date"])
    if d_col:
        dup = int(history.duplicated([h_col, d_col]).sum())
        out.append(f"- Duplicate (code, date) rows in nav_history: {dup}")
    return out


def main():
    frames, findings = load_all()
    master = get_frame(frames, "fund_master")
    history = get_frame(frames, "nav_history")

    lines = ["# Day 1 data quality summary", "", "## Anomalies by file"]
    for name, notes in findings.items():
        lines.append(f"- **{name}**: {'; '.join(notes) if notes else 'none found by automated checks'}")
    if master is not None:
        lines += ["", "## Fund master", *explore(master)]
    lines += ["", "## AMFI code validation"]
    if master is not None and history is not None:
        lines += validate(master, history)
    else:
        lines.append("- NOT run: fund_master or nav_history file not identified")
    lines += ["", "## AMFI scheme codes",
              "- A numeric ID AMFI assigns to each scheme variant: Direct/Regular and "
              "Growth/IDCW each get their own code.",
              "- The number does not encode fund house or category, so join on it and read "
              "attributes from fund_master."]

    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()