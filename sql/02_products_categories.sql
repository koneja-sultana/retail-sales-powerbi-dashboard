-- Q2. Which are the top 10 products and categories by revenue and by margin, and which categories grow or decline?
-- Margin ranking only counts products with at least 100,000 revenue so tiny sellers do not top the list.
-- Growth is like for like: each fiscal year is cut at the same fiscal day as the latest year (see Q1).
-- Window functions: RANK, LAG.

-- output: q2_top_products_revenue
SELECT RANK() OVER (ORDER BY SUM(revenue) DESC) AS rnk,
       product, category,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(gross_profit), 2) AS gross_profit,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct,
       SUM(order_quantity) AS units
FROM v_sales
GROUP BY product, category
ORDER BY rnk
LIMIT 10;

-- output: q2_top_products_margin
SELECT RANK() OVER (ORDER BY SUM(gross_profit) / SUM(revenue) DESC) AS rnk,
       product, category,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(gross_profit), 2) AS gross_profit,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct
FROM v_sales
GROUP BY product, category
HAVING SUM(revenue) >= 100000
ORDER BY rnk
LIMIT 10;

-- output: q2_top_products_profit
SELECT RANK() OVER (ORDER BY SUM(gross_profit) DESC) AS rnk,
       product, category,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(gross_profit), 2) AS gross_profit,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct
FROM v_sales
GROUP BY product, category
ORDER BY rnk
LIMIT 10;

-- output: q2_category_summary
SELECT category,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS revenue_share_pct,
       ROUND(SUM(gross_profit), 2) AS gross_profit,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct
FROM v_sales
GROUP BY category
ORDER BY revenue DESC;

-- output: q2_category_growth
WITH cutoff AS (
  SELECT MAX(fiscal_doy) AS max_doy FROM v_sales
  WHERE fiscal_year = (SELECT MAX(fiscal_year) FROM v_sales)
),
c AS (
  SELECT category, fiscal_year,
         SUM(revenue) AS revenue_full,
         SUM(CASE WHEN fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue END) AS revenue_lfl,
         SUM(CASE WHEN fiscal_doy <= (SELECT max_doy FROM cutoff) THEN gross_profit END) AS gp_lfl
  FROM v_sales
  GROUP BY category, fiscal_year
)
SELECT category, fiscal_year,
       ROUND(revenue_full, 2) AS revenue_full_year,
       ROUND(revenue_lfl, 2) AS revenue_lfl,
       ROUND(100.0 * gp_lfl / revenue_lfl, 2) AS margin_pct_lfl,
       ROUND(100.0 * (revenue_lfl / LAG(revenue_lfl) OVER (PARTITION BY category ORDER BY fiscal_year) - 1), 2) AS yoy_pct_lfl
FROM c
ORDER BY category, fiscal_year;

-- output: q2_subcategory_growth
WITH cutoff AS (
  SELECT MAX(fiscal_doy) AS max_doy FROM v_sales
  WHERE fiscal_year = (SELECT MAX(fiscal_year) FROM v_sales)
),
s AS (
  SELECT category, subcategory,
         SUM(CASE WHEN fiscal_year = 'FY2018' AND fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue ELSE 0 END) AS fy2018,
         SUM(CASE WHEN fiscal_year = 'FY2019' AND fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue ELSE 0 END) AS fy2019,
         SUM(CASE WHEN fiscal_year = 'FY2020' AND fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue ELSE 0 END) AS fy2020
  FROM v_sales
  GROUP BY category, subcategory
)
SELECT category, subcategory,
       ROUND(fy2018, 0) AS fy2018_lfl, ROUND(fy2019, 0) AS fy2019_lfl, ROUND(fy2020, 0) AS fy2020_lfl,
       CASE WHEN fy2018 > 0 THEN ROUND(100.0 * (fy2019 / fy2018 - 1), 1) END AS yoy_fy19_pct,
       CASE WHEN fy2019 > 0 THEN ROUND(100.0 * (fy2020 / fy2019 - 1), 1) END AS yoy_fy20_pct,
       CASE WHEN fy2020 = 0 THEN 'no sales in FY2020'
            WHEN fy2019 = 0 THEN 'new in FY2020'
            WHEN fy2020 > fy2019 THEN 'growing' ELSE 'declining' END AS trend_fy20
FROM s
ORDER BY fy2020 DESC;
