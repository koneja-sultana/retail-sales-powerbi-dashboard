-- Q5. What is rolling 3-month revenue, and how does fiscal YTD compare with prior-year YTD?
-- Rolling 3M = sum of the current and two previous months (the first two months have a short window).
-- YTD resets each fiscal year (July). PYTD = the YTD value 12 months earlier.
-- Window functions: SUM OVER with a ROWS frame, SUM OVER PARTITION, LAG.

-- output: q5_rolling_ytd
WITH m AS (
  SELECT month_start, fiscal_year, SUM(revenue) AS revenue
  FROM v_sales
  GROUP BY month_start, fiscal_year
),
r AS (
  SELECT month_start, fiscal_year, revenue,
         SUM(revenue) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_3m,
         COUNT(*) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS months_in_window,
         SUM(revenue) OVER (PARTITION BY fiscal_year ORDER BY month_start) AS ytd
  FROM m
)
SELECT month_start, fiscal_year,
       ROUND(revenue, 2) AS revenue,
       ROUND(rolling_3m, 2) AS rolling_3m,
       months_in_window,
       ROUND(100.0 * (rolling_3m / LAG(rolling_3m, 12) OVER (ORDER BY month_start) - 1), 2) AS rolling_3m_yoy_pct,
       ROUND(ytd, 2) AS ytd,
       ROUND(LAG(ytd, 12) OVER (ORDER BY month_start), 2) AS pytd,
       ROUND(100.0 * (ytd / LAG(ytd, 12) OVER (ORDER BY month_start) - 1), 2) AS ytd_vs_pytd_pct,
       CASE WHEN month_start = (SELECT MAX(month_start) FROM m) THEN 0 ELSE 1 END AS is_complete_month
FROM r
ORDER BY month_start;
