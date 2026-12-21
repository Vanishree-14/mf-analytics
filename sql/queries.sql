-- 10 analytical queries for bluestock_mf.db (SQLite)
-- Run them in VS Code with the SQLite extension, DB Browser for SQLite, or build_database.py.

-- Q1: Top 5 funds by AUM
SELECT f.scheme_name, f.fund_house, p.aum_crore
FROM fact_performance p
JOIN dim_fund f USING (amfi_code)
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Q2: Average NAV per month for one fund (change the amfi_code to look at another fund)
SELECT d.year, d.month, ROUND(AVG(n.nav), 4) AS avg_nav
FROM fact_nav n
JOIN dim_date d ON d.date_key = n.date_key
WHERE n.amfi_code = 119552
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- Q3: SIP inflow year-on-year growth, calculated from the monthly inflow
SELECT month,
       sip_inflow_crore,
       LAG(sip_inflow_crore, 12) OVER (ORDER BY month) AS same_month_last_year,
       ROUND(100.0 * (sip_inflow_crore - LAG(sip_inflow_crore, 12) OVER (ORDER BY month))
             / LAG(sip_inflow_crore, 12) OVER (ORDER BY month), 2) AS yoy_growth_calc_pct
FROM fact_sip_inflows
ORDER BY month;

-- Q4: Transactions by state (count, money invested, money redeemed)
SELECT state,
       COUNT(*) AS transactions,
       ROUND(SUM(CASE WHEN transaction_type IN ('SIP', 'Lumpsum') THEN amount_inr ELSE 0 END) / 100000.0, 2) AS invested_lakh,
       ROUND(SUM(CASE WHEN transaction_type = 'Redemption' THEN amount_inr ELSE 0 END) / 100000.0, 2) AS redeemed_lakh
FROM fact_transactions
GROUP BY state
ORDER BY transactions DESC;

-- Q5: Funds with expense ratio below 1 percent
SELECT scheme_name, fund_house, plan, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1
ORDER BY expense_ratio_pct, scheme_name;

-- Q6: Average 3-year return, Sharpe ratio and expense ratio by category and sub-category
SELECT f.category, f.sub_category,
       COUNT(*) AS funds,
       ROUND(AVG(p.return_3yr_pct), 2) AS avg_return_3yr_pct,
       ROUND(AVG(p.sharpe_ratio), 2) AS avg_sharpe,
       ROUND(AVG(f.expense_ratio_pct), 2) AS avg_expense_pct
FROM fact_performance p
JOIN dim_fund f USING (amfi_code)
GROUP BY f.category, f.sub_category
ORDER BY avg_return_3yr_pct DESC;

-- Q7: Yearly money flow by transaction type
SELECT d.year, t.transaction_type,
       COUNT(*) AS transactions,
       ROUND(SUM(t.amount_inr) / 10000000.0, 2) AS amount_crore
FROM fact_transactions t
JOIN dim_date d ON d.date_key = t.date_key
GROUP BY d.year, t.transaction_type
ORDER BY d.year, t.transaction_type;

-- Q8: Top 10 funds by Sharpe ratio, with rating and 3-year return
SELECT f.scheme_name, p.sharpe_ratio, p.sortino_ratio, p.morningstar_rating, p.return_3yr_pct
FROM fact_performance p
JOIN dim_fund f USING (amfi_code)
WHERE p.sharpe_ratio IS NOT NULL
ORDER BY p.sharpe_ratio DESC
LIMIT 10;

-- Q9: Average SIP amount by age group and gender
SELECT age_group, gender,
       COUNT(*) AS sip_transactions,
       ROUND(AVG(amount_inr), 0) AS avg_sip_amount
FROM fact_transactions
WHERE transaction_type = 'SIP'
GROUP BY age_group, gender
ORDER BY age_group, gender;

-- Q10: Fund house share of industry AUM on the latest date
SELECT a.fund_house,
       a.aum_crore,
       ROUND(100.0 * a.aum_crore / SUM(a.aum_crore) OVER (), 2) AS share_pct
FROM fact_aum a
WHERE a.date_key = (SELECT MAX(date_key) FROM fact_aum)
ORDER BY a.aum_crore DESC;
