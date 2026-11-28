-- Q1. What are revenue, gross profit and margin % by year and month, and how fast are they growing year on year?
-- Fiscal year = July to June. Data ends 15 Jun 2020, so FY2020 and Jun 2020 are partial.
-- "Like for like" (lfl) compares each year only up to the same fiscal day as the latest year.
-- Window functions: LAG (prior-year month), MAX subquery for the cutoff day.

-- output: q1_monthly
WITH m AS (
  SELECT month_start, fiscal_year,
         SUM(revenue) AS revenue, SUM(cost) AS cost, SUM(gross_profit) AS gross_profit,
         COUNT(DISTINCT sales_order) AS orders
  FROM v_sales
  GROUP BY month_start, fiscal_year
)
SELECT month_start, fiscal_year,
       ROUND(revenue, 2) AS revenue,
       ROUND(gross_profit, 2) AS gross_profit,
       ROUND(100.0 * gross_profit / revenue, 2) AS margin_pct,
       orders,
       ROUND(LAG(revenue, 12) OVER (ORDER BY month_start), 2) AS revenue_same_month_ly,
       ROUND(100.0 * (revenue / LAG(revenue, 12) OVER (ORDER BY month_start) - 1), 2) AS yoy_pct,
       CASE WHEN month_start = (SELECT MAX(month_start) FROM m) THEN 0 ELSE 1 END AS is_complete_month
FROM m
ORDER BY month_start;

-- output: q1_yearly
WITH cutoff AS (
  SELECT MAX(fiscal_doy) AS max_doy
  FROM v_sales
  WHERE fiscal_year = (SELECT MAX(fiscal_year) FROM v_sales)
),
y AS (
  SELECT fiscal_year,
         SUM(revenue) AS revenue, SUM(cost) AS cost, SUM(gross_profit) AS gross_profit,
         COUNT(DISTINCT sales_order) AS orders,
         SUM(CASE WHEN fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue END) AS revenue_lfl,
         SUM(CASE WHEN fiscal_doy <= (SELECT max_doy FROM cutoff) THEN gross_profit END) AS gross_profit_lfl
  FROM v_sales
  GROUP BY fiscal_year
)
SELECT fiscal_year,
       ROUND(revenue, 2) AS revenue,
       ROUND(cost, 2) AS cost,
       ROUND(gross_profit, 2) AS gross_profit,
       ROUND(100.0 * gross_profit / revenue, 2) AS margin_pct,
       orders,
       ROUND(100.0 * (revenue / LAG(revenue) OVER (ORDER BY fiscal_year) - 1), 2) AS yoy_pct_full_year,
       ROUND(revenue_lfl, 2) AS revenue_lfl,
       ROUND(100.0 * (revenue_lfl / LAG(revenue_lfl) OVER (ORDER BY fiscal_year) - 1), 2) AS yoy_pct_lfl,
       ROUND(100.0 * (gross_profit_lfl / LAG(gross_profit_lfl) OVER (ORDER BY fiscal_year) - 1), 2) AS gp_yoy_pct_lfl
FROM y
ORDER BY fiscal_year;
