-- Q6. How concentrated is revenue? What share comes from the top 10% of resellers and of internet customers (Pareto)?
-- Resellers: reseller_key <> -1. Internet customers: customer_key <> -1 (-1 is the "Not Applicable" member).
-- Window functions: ROW_NUMBER, COUNT OVER, running SUM OVER, NTILE.

-- output: q6_reseller_pareto
WITH r AS (
  SELECT reseller_key, SUM(revenue) AS revenue
  FROM v_sales WHERE reseller_key <> -1
  GROUP BY reseller_key
)
SELECT ROW_NUMBER() OVER (ORDER BY revenue DESC) AS rnk,
       d.reseller, d.country_region,
       ROUND(revenue, 2) AS revenue,
       ROUND(100.0 * ROW_NUMBER() OVER (ORDER BY revenue DESC) / COUNT(*) OVER (), 2) AS cum_pct_of_resellers,
       ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC, r.reseller_key) / SUM(revenue) OVER (), 2) AS cum_pct_of_revenue
FROM r JOIN dim_reseller d ON d.reseller_key = r.reseller_key
ORDER BY rnk;

-- output: q6_concentration_summary
WITH base AS (
  SELECT 'Reseller' AS entity, reseller_key AS id, SUM(revenue) AS revenue
  FROM v_sales WHERE reseller_key <> -1 GROUP BY reseller_key
  UNION ALL
  SELECT 'Internet customer', customer_key, SUM(revenue)
  FROM v_sales WHERE customer_key <> -1 GROUP BY customer_key
),
ranked AS (
  SELECT entity, id, revenue,
         ROW_NUMBER() OVER (PARTITION BY entity ORDER BY revenue DESC, id) AS rn,
         COUNT(*) OVER (PARTITION BY entity) AS n
  FROM base
)
SELECT entity,
       MAX(n) AS entities,
       ROUND(SUM(revenue), 2) AS total_revenue,
       ROUND(100.0 * SUM(CASE WHEN rn <= CEIL(0.10 * n) THEN revenue END) / SUM(revenue), 1) AS top10pct_share,
       ROUND(100.0 * SUM(CASE WHEN rn <= CEIL(0.20 * n) THEN revenue END) / SUM(revenue), 1) AS top20pct_share,
       ROUND(100.0 * SUM(CASE WHEN rn > n - CEIL(0.50 * n) THEN revenue END) / SUM(revenue), 1) AS bottom50pct_share,
       ROUND(100.0 * MAX(CASE WHEN rn = 1 THEN revenue END) / SUM(revenue), 2) AS top1_share
FROM ranked
GROUP BY entity
ORDER BY entity;

-- output: q6_decile_share
WITH base AS (
  SELECT 'Reseller' AS entity, reseller_key AS id, SUM(revenue) AS revenue
  FROM v_sales WHERE reseller_key <> -1 GROUP BY reseller_key
  UNION ALL
  SELECT 'Internet customer', customer_key, SUM(revenue)
  FROM v_sales WHERE customer_key <> -1 GROUP BY customer_key
),
t AS (
  SELECT entity, revenue, NTILE(10) OVER (PARTITION BY entity ORDER BY revenue DESC, id) AS decile
  FROM base
)
SELECT entity, decile,
       COUNT(*) AS entities,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (PARTITION BY entity), 1) AS share_pct
FROM t
GROUP BY entity, decile
ORDER BY entity, decile;
