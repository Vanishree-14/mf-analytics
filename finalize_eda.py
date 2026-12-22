"""Add the 10 EDA findings to notebooks/EDA_Analysis.ipynb as Markdown cells.

Run this AFTER you have run the notebook once (it reads reports/eda_findings.json).
Close the notebook tab in VS Code before running, then reopen it.
Safe to run more than once: old findings cells are replaced.
"""
import json
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "notebooks" / "EDA_Analysis.ipynb"
FINDINGS = ROOT / "reports" / "eda_findings.json"

if not FINDINGS.exists():
    raise SystemExit("reports/eda_findings.json not found. Run the notebook (Run All) first.")
if not NOTEBOOK.exists():
    raise SystemExit(f"{NOTEBOOK} not found.")

data = json.loads(FINDINGS.read_text(encoding="utf-8"))
nb = nbformat.read(NOTEBOOK, as_version=4)
nb.cells = [c for c in nb.cells if not c.metadata.get("eda_finding")]

header = nbformat.v4.new_markdown_cell("## Key EDA findings\n\nEach finding is one insight with a reference to the supporting chart (PNG files are in `reports/charts/`).")
header.metadata["eda_finding"] = True
nb.cells.append(header)

for i, f in enumerate(data["findings"], start=1):
    cell = nbformat.v4.new_markdown_cell(f"**Finding {i}.** {f['text']}\n\n*Supporting chart: {f['charts']}*")
    cell.metadata["eda_finding"] = True
    nb.cells.append(cell)

nbformat.write(nb, NOTEBOOK)
print(f"Added {len(data['findings'])} findings as Markdown cells to {NOTEBOOK.name}. Reopen the notebook in VS Code.")
