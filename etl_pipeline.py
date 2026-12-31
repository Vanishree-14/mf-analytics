"""One-command ETL pipeline for the Bluestock mutual fund project.

Steps (each one is an existing script in this folder):
    1. download   download_data.py     fetch the 10 source CSVs into data/raw/
    2. clean      data_cleaning.py     clean them into data/processed/*_clean.csv
    3. load       build_database.py    create bluestock_mf.db (SQLite star schema) and check row counts
    4. live_nav   live_nav_fetch.py    (optional) fetch current NAV from mfapi.in

Usage:
    python etl_pipeline.py                      run steps 1-3
    python etl_pipeline.py --skip-download      reuse the CSVs already in data/raw/
    python etl_pipeline.py --with-live-nav      also run step 4
    python etl_pipeline.py --keep-going         do not stop at the first failed step

Every run writes a full log to logs/etl_pipeline_<date>.log. The exit code is 0 if all steps worked, 1 otherwise.
"""
import argparse
import logging
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
RAW, PROCESSED, DB = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "bluestock_mf.db"
EXPECTED_CSVS = 10
EXPECTED_TABLES = 11

# name, script, description, retries (for steps that use the network), timeout in seconds
STEPS = [
    ("download", "download_data.py", "Download the source CSVs", 3, 600),
    ("clean", "data_cleaning.py", "Clean the datasets", 1, 900),
    ("load", "build_database.py", "Build the SQLite database", 1, 900),
    ("live_nav", "live_nav_fetch.py", "Fetch live NAV from mfapi.in", 3, 600),
]


def setup_logging():
    LOG_DIR.mkdir(exist_ok=True)
    log_file = LOG_DIR / f"etl_pipeline_{datetime.now():%Y-%m-%d}.log"
    logger = logging.getLogger("etl")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(file_handler)
    logger.addHandler(console)
    return logger, log_file


def ascii_safe(text):
    return text.encode("ascii", "replace").decode()


def check_environment(log):
    problems = []
    for module in ("pandas", "numpy", "requests", "sqlalchemy"):
        try:
            __import__(module)
        except ImportError:
            problems.append(f"Python package '{module}' is not installed (run: pip install -r requirements.txt)")
    if not ((ROOT / "sql" / "schema.sql").exists() or (ROOT / "schema.sql").exists()):
        problems.append("sql/schema.sql not found (it defines the database tables)")
    for folder in (RAW, PROCESSED):
        folder.mkdir(parents=True, exist_ok=True)
    return problems


def run_script(log, script, retries, timeout):
    """Run one script. Returns (ok, message). Full output goes to the log file only."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    last = ""
    for attempt in range(1, retries + 1):
        try:
            result = subprocess.run([sys.executable, str(ROOT / script)], cwd=ROOT, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            last = f"timed out after {timeout} seconds"
            log.warning("  attempt %d/%d: %s", attempt, retries, last)
        except OSError as err:
            return False, f"could not start {script}: {err}"
        else:
            logging.getLogger("etl").handlers[0].stream.write(result.stdout + "\n" + result.stderr + "\n")
            if result.returncode == 0:
                return True, "ok"
            tail = (result.stderr.strip().splitlines() or result.stdout.strip().splitlines() or ["no output"])[-1]
            last = f"exit code {result.returncode}: {tail}"
            log.warning("  attempt %d/%d failed: %s", attempt, retries, ascii_safe(tail))
        if attempt < retries:
            time.sleep(5 * attempt)
    return False, last


def check_step_output(name):
    """Light sanity checks after a step. Returns a list of problems."""
    if name == "download":
        found = len(list(RAW.glob("*.csv")))
        if found < EXPECTED_CSVS:
            return [f"expected {EXPECTED_CSVS} CSV files in data/raw, found {found}"]
    if name == "clean":
        found = len(list(PROCESSED.glob("*_clean.csv")))
        if found < EXPECTED_CSVS:
            return [f"expected {EXPECTED_CSVS} cleaned files in data/processed, found {found}"]
    if name == "load":
        if not DB.exists():
            return ["bluestock_mf.db was not created"]
        with sqlite3.connect(DB) as con:
            tables = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]
            violations = len(con.execute("PRAGMA foreign_key_check").fetchall())
        problems = []
        if tables < EXPECTED_TABLES:
            problems.append(f"expected {EXPECTED_TABLES} tables, found {tables}")
        if violations:
            problems.append(f"{violations} foreign key violations")
        return problems
    return []


def main():
    parser = argparse.ArgumentParser(description="Run the Bluestock ETL pipeline.")
    parser.add_argument("--skip-download", action="store_true", help="reuse the CSVs already in data/raw")
    parser.add_argument("--with-live-nav", action="store_true", help="also fetch live NAV from mfapi.in")
    parser.add_argument("--keep-going", action="store_true", help="continue after a failed step")
    args = parser.parse_args()

    log, log_file = setup_logging()
    log.info("Bluestock ETL pipeline, started %s", datetime.now().strftime("%Y-%m-%d %H:%M"))

    problems = check_environment(log)
    if args.skip_download and len(list(RAW.glob("*.csv"))) < EXPECTED_CSVS:
        problems.append(f"--skip-download was used but data/raw has fewer than {EXPECTED_CSVS} CSV files")
    if problems:
        for p in problems:
            log.error("Setup problem: %s", p)
        return 1

    plan = [s for s in STEPS if not (s[0] == "download" and args.skip_download) and not (s[0] == "live_nav" and not args.with_live_nav)]
    results = []
    for i, (name, script, description, retries, timeout) in enumerate(plan, start=1):
        log.info("\n[%d/%d] %s (%s)", i, len(plan), description, script)
        if not (ROOT / script).exists():
            results.append((name, "FAILED", 0, f"{script} not found"))
            log.error("  %s not found in the project folder", script)
            if not args.keep_going:
                break
            continue
        start = time.time()
        ok, message = run_script(log, script, retries, timeout)
        if ok:
            issues = check_step_output(name)
            if issues:
                ok, message = False, "; ".join(issues)
        seconds = time.time() - start
        results.append((name, "ok" if ok else "FAILED", seconds, message))
        log.info("  -> %s in %.0f s%s", "ok" if ok else "FAILED", seconds, "" if ok else f" ({ascii_safe(message)})")
        if not ok and not args.keep_going:
            log.error("Stopping. Fix the problem and run again, or use --keep-going. Details: %s", log_file)
            break

    failed = [r for r in results if r[1] != "ok"]
    log.info("\nSummary")
    for name, status, seconds, message in results:
        log.info("  %-10s %-7s %5.0f s", name, status, seconds)
    log.info("\n%s", "All steps finished successfully." if not failed and len(results) == len(plan) else "The pipeline did NOT finish cleanly.")
    log.info("Full log: %s", log_file)
    return 0 if not failed and len(results) == len(plan) else 1


if __name__ == "__main__":
    sys.exit(main())
