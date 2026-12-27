"""Add the 5 advanced insights to notebooks/Advanced_Analytics.ipynb as Markdown cells.

Run this AFTER you have run the notebook once (it reads reports/advanced_insights.json).
Save and close the notebook tab in VS Code before running, then reopen it.
Safe to run more than once: old insight cells are replaced.
"""
import json
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "notebooks" / "Advanced_Analytics.ipynb"
INSIGHTS = ROOT / "reports" / "advanced_insights.json"

if not INSIGHTS.exists():
    raise SystemExit("reports/advanced_insights.json not found. Run the notebook (Run All) first.")
if not NOTEBOOK.exists():
    raise SystemExit(f"{NOTEBOOK} not found.")

data = json.loads(INSIGHTS.read_text(encoding="utf-8"))
nb = nbformat.read(NOTEBOOK, as_version=4)
nb.cells = [c for c in nb.cells if not c.metadata.get("advanced_insight")]

header = nbformat.v4.new_markdown_cell("## Advanced insights\n\nFive findings from the analysis above, each with the output that supports it (files are in `reports/` and `reports/charts/`).")
header.metadata["advanced_insight"] = True
nb.cells.append(header)

for i, item in enumerate(data["insights"], start=1):
    cell = nbformat.v4.new_markdown_cell(f"**Insight {i}.** {item['text']}\n\n*Supporting output: {item['refs']}*")
    cell.metadata["advanced_insight"] = True
    nb.cells.append(cell)

nbformat.write(nb, NOTEBOOK)
print(f"Added {len(data['insights'])} insights as Markdown cells to {NOTEBOOK.name}. Reopen the notebook in VS Code.")
