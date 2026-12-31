# Power BI dashboard: build guide

Follows Day 5 of the capstone brief: 4 pages, KPI cards, slicers (at least 2 per page), drill-through and tooltips.
Power BI Desktop is free (Microsoft Store) and runs on Windows.

---

## Step 1. Create the data tables

In the VS Code terminal (with `(.venv)` active):

```
python prepare_dashboard_data.py
```

This writes 11 CSV files to `dashboard\data\`. Run it again whenever the data changes.

## Step 2. Load the tables into Power BI

1. Open Power BI Desktop, choose a blank report, then **Home → Get data → Text/CSV**.
2. Load each of these files from `dashboard\data\` (click **Load** each time):
   `dim_date`, `dim_fund`, `dim_fund_house`, `fact_performance`, `fact_transactions`, `nav_vs_benchmark`,
   `fact_aum`, `fact_sip_inflows`, `fact_category_inflows`, `fact_folio_count`, `kpi_facts`.
3. Open **Data view** (the table icon on the left). Check these columns show a calendar icon (Date type). If not, click the column, then **Column tools → Data type → Date**:
   - `dim_date[date]`, `dim_fund[launch_date]`
   - `fact_transactions[transaction_date]`, `fact_transactions[month_start]`
   - `nav_vs_benchmark[date]`, `fact_aum[date]`
   - `fact_sip_inflows[month_start]`, `fact_category_inflows[month_start]`, `fact_folio_count[month_start]`
4. Select `dim_date`, then **Table tools → Mark as date table**, and choose the `date` column.
5. Save now: **File → Save as** `bluestock_mf_dashboard.pbix` inside the `dashboard` folder.

## Step 3. Create the relationships

Open **Model view** (the diagram icon on the left). Drag one column onto the other to connect them.
Every line should be one-to-many, with a **single** filter direction (from the "1" side to the "many" side).

| From (the "1" side) | To (the "many" side) |
|---|---|
| `dim_fund[amfi_code]` | `fact_performance[amfi_code]` |
| `dim_fund[amfi_code]` | `fact_transactions[amfi_code]` |
| `dim_fund[amfi_code]` | `nav_vs_benchmark[amfi_code]` |
| `dim_fund_house[fund_house]` | `dim_fund[fund_house]` |
| `dim_fund_house[fund_house]` | `fact_aum[fund_house]` |
| `dim_date[date]` | `nav_vs_benchmark[date]` |
| `dim_date[date]` | `fact_transactions[transaction_date]` |
| `dim_date[date]` | `fact_aum[date]` |
| `dim_date[date]` | `fact_sip_inflows[month_start]` |
| `dim_date[date]` | `fact_category_inflows[month_start]` |
| `dim_date[date]` | `fact_folio_count[month_start]` |

Leave `kpi_facts` unconnected. If Power BI shows a different direction or "many-to-many", double-click the line and fix it.

## Step 4. Create the measures

1. **Home → Enter data**, leave it empty, name the table `_Measures`, and click **Load**.
2. Select `_Measures`, click **New measure**, and paste one measure at a time (each one starts with its name).

```
Total AUM (₹ lakh crore) =
VAR d = MAX(fact_aum[date])
RETURN CALCULATE(SUM(fact_aum[aum_lakh_crore]), fact_aum[date] = d)
```
```
AUM (₹ lakh crore) = SUM(fact_aum[aum_lakh_crore])
```
```
Latest SIP Inflow (₹ crore) =
VAR m = MAX(fact_sip_inflows[month_start])
RETURN CALCULATE(SUM(fact_sip_inflows[sip_inflow_crore]), fact_sip_inflows[month_start] = m)
```
```
Total Folios (crore) =
VAR m = MAX(fact_folio_count[month_start])
RETURN CALCULATE(SUM(fact_folio_count[total_folios_crore]), fact_folio_count[month_start] = m)
```
```
Schemes Tracked = DISTINCTCOUNT(dim_fund[amfi_code])
```
```
Industry AUM (brief, ₹ lakh crore) = CALCULATE(MAX(kpi_facts[value]), kpi_facts[metric] = "Industry AUM")
```
```
Industry Schemes (brief) = CALCULATE(MAX(kpi_facts[value]), kpi_facts[metric] = "Industry schemes")
```
```
Top Performer =
VAR best = TOPN(1, ALLSELECTED(fact_performance), fact_performance[score], DESC)
RETURN MAXX(best, RELATED(dim_fund[short_name]))
```
```
Average Score = AVERAGE(fact_performance[score])
```
```
Total Amount (₹ crore) = DIVIDE(SUM(fact_transactions[amount_inr]), 10000000)
```
```
Avg SIP Amount (₹) = CALCULATE(AVERAGE(fact_transactions[amount_inr]), fact_transactions[transaction_type] = "SIP")
```
```
Transactions = COUNTROWS(fact_transactions)
```
```
Investors = DISTINCTCOUNT(fact_transactions[investor_id])
```
```
SIP Inflow (₹ crore) = SUM(fact_sip_inflows[sip_inflow_crore])
```
```
Nifty 50 Month-End Close = AVERAGE(fact_sip_inflows[nifty50_month_end_close])
```
```
Net Inflow (₹ crore) = SUM(fact_category_inflows[net_inflow_crore])
```
```
Active SIP Accounts (crore) =
VAR m = MAX(fact_sip_inflows[month_start])
RETURN CALCULATE(SUM(fact_sip_inflows[active_sip_accounts_crore]), fact_sip_inflows[month_start] = m)
```
```
SIP Accounts YoY % =
VAR cur = MAX(fact_sip_inflows[month_start])
VAR now = CALCULATE(SUM(fact_sip_inflows[active_sip_accounts_crore]), fact_sip_inflows[month_start] = cur)
VAR prev = CALCULATE(SUM(fact_sip_inflows[active_sip_accounts_crore]), ALL(dim_date), fact_sip_inflows[month_start] = EDATE(cur, -12))
RETURN DIVIDE(now - prev, prev)
```

Format `SIP Accounts YoY %` as a percentage (Measure tools → Format → Percentage).

## Step 5. Build the 4 pages

Add pages with the **+** at the bottom. Name them as below. Each page has at least 2 slicers: **Insert → Slicer** (or the slicer icon in the Visualizations pane), then drag the field in. Place slicers on the left or at the top.

### Page 1: Industry Overview
- **Slicers:** `dim_date[year]` (style: dropdown or tiles) and `dim_fund_house[fund_house]`.
- **KPI cards (4):** `Total AUM (₹ lakh crore)`, `Latest SIP Inflow (₹ crore)`, `Total Folios (crore)`, `Industry Schemes (brief)`. Optional fifth card: `Industry AUM (brief, ₹ lakh crore)`.
- **Line chart:** X = `fact_aum[date]`, Y = `AUM (₹ lakh crore)`. Title it "Top-10 AMC AUM, 2022 to 2025".
- **Bar chart:** Y = `dim_fund_house[fund_house]`, X = `AUM (₹ lakh crore)`. Sort descending.
- Note: `Total AUM` is for the 10 fund houses in the data. The brief's industry figure (₹81 lakh crore) is shown by the separate "brief" cards.

### Page 2: Fund Performance
- **Slicers:** `dim_fund[fund_house]`, `dim_fund[category]`, `dim_fund[plan]`.
- **Scatter chart:** X = `fact_performance[return_3yr_pct]`, Y = `fact_performance[std_dev_ann_pct]`, Size = `fact_performance[aum_crore]`, Details = `dim_fund[short_name]`, Legend = `dim_fund[category]`.
- **Table:** columns `dim_fund[short_name]`, `fact_performance[score]`, `overall_rank`, `calc_cagr_3yr`, `calc_sharpe`, `calc_alpha`, `calc_max_drawdown`, `dim_fund[expense_ratio_pct]`. Click a column header to sort.
- **Line chart:** X = `nav_vs_benchmark[date]`, Y = `nav_rebased`, `nifty50_rebased`, `nifty100_rebased` (three lines, rebased to 100). It shows the fund you select in the table or slicers.
- **KPI cards:** `Top Performer`, `Average Score`.
- **Drill-through** (Step 6).

### Page 3: Investor Analytics
- **Slicers:** `fact_transactions[state]`, `fact_transactions[age_group]`, `fact_transactions[city_tier]`.
- **Bar chart:** Y = `state`, X = `Total Amount (₹ crore)`. Sort descending.
- **Donut chart:** Legend = `transaction_type`, Values = `Total Amount (₹ crore)`.
- **Bar chart:** X = `age_group`, Y = `Avg SIP Amount (₹)`.
- **Line chart:** X = `fact_transactions[month_start]`, Y = `Total Amount (₹ crore)`.
- **KPI cards:** `Investors`, `Transactions`.

### Page 4: SIP and Market Trends
- **Slicers:** `dim_date[year]` and `fact_category_inflows[category]`.
- **Dual-axis chart:** choose **Line and clustered column chart**. X = `fact_sip_inflows[month_start]`, Column y-axis = `SIP Inflow (₹ crore)`, Line y-axis = `Nifty 50 Month-End Close`.
- **Matrix (heat map):** Rows = `fact_category_inflows[category]`, Columns = `fact_category_inflows[month_start]` (show as month), Values = `Net Inflow (₹ crore)`. Then **Format → Cell elements → Background color → fx**, choose a gradient with red (lowest), white (0) and green (highest).
- **Bar chart:** Y = `category`, X = `Net Inflow (₹ crore)`. In the **Filters** pane set the category filter to **Top N: 5 by Net Inflow**.
- **KPI card:** `SIP Accounts YoY %`, and a second card with `Active SIP Accounts (crore)`.

## Step 6. Extras

1. **Sync the year slicer:** View → Sync slicers, tick all pages for the year slicer.
2. **Drill-through:** add a page called "Fund Detail". Drag `dim_fund[short_name]` into **Drill through → Add drill-through fields here**. Add the NAV vs benchmark line chart and a few cards. Right-click a fund in the Page 2 table, then **Drill through → Fund Detail**.
3. **Tooltips:** select a chart, then **Format → General → Tooltips**, and add fields such as `score` and `expense_ratio_pct`.
4. **Theme and logo:** View → Themes, pick or customise a colour theme. Insert → Image to add the Bluestock logo on every page.
5. **Check the slicers work:** click each slicer and watch the charts on that page change.

## Step 7. Export

1. **File → Save**, then confirm `dashboard\bluestock_mf_dashboard.pbix` exists. (The brief's folder structure names it `bluestock_mf.pbix`. Use the name your task asks for.)
2. **File → Export → Export to PDF** and save as `dashboard\Dashboard.pdf`.
3. For each page, take a screenshot (Windows key + Shift + S) and save `page1.png` to `page4.png` in `dashboard\`.
4. Commit and push:
```
git add .
git commit -m "Day 5: Power BI dashboard"
git push
```
5. Upload the `.pbix`, the PDF and the 4 PNGs to the Drive **Documentation** or **Source Code** folder as your task says.

## Final checklist

- [ ] All 4 pages built, each with at least 2 slicers that change the charts
- [ ] KPI cards show sensible numbers, with units in titles
- [ ] Table sorts, drill-through works, tooltips show
- [ ] `.pbix`, `Dashboard.pdf` and 4 PNGs saved
- [ ] Pushed to GitHub, uploaded to Drive
