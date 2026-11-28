-- Q4. How are average order value (AOV) and units per order trending?
-- An order is one distinct sales_order. AOV = revenue / orders. Units per order = units / orders.
-- Reseller orders are large and internet orders are small, so the split by channel matters.

-- output: q4_monthly
SELECT month_start, fiscal_year,
       COUNT(DISTINCT sales_order) AS orders,
       ROUND(SUM(revenue), 2) AS revenue,
       SUM(order_quantity) AS units,
       ROUND(SUM(revenue) / COUNT(DISTINCT sales_order), 2) AS aov,
       ROUND(1.0 * SUM(order_quantity) / COUNT(DISTINCT sales_order), 2) AS units_per_order,
       CASE WHEN month_start = (SELECT MAX(month_start) FROM v_sales) THEN 0 ELSE 1 END AS is_complete_month
FROM v_sales
GROUP BY month_start, fiscal_year
ORDER BY month_start;

-- output: q4_year_channel
SELECT fiscal_year, channel,
       COUNT(DISTINCT sales_order) AS orders,
       ROUND(SUM(revenue) / COUNT(DISTINCT sales_order), 2) AS aov,
       ROUND(1.0 * SUM(order_quantity) / COUNT(DISTINCT sales_order), 2) AS units_per_order,
       ROUND(1.0 * COUNT(*) / COUNT(DISTINCT sales_order), 2) AS lines_per_order
FROM v_sales
GROUP BY fiscal_year, channel
ORDER BY channel, fiscal_year;

-- output: q4_year_total
SELECT fiscal_year,
       COUNT(DISTINCT sales_order) AS orders,
       ROUND(SUM(revenue) / COUNT(DISTINCT sales_order), 2) AS aov,
       ROUND(1.0 * SUM(order_quantity) / COUNT(DISTINCT sales_order), 2) AS units_per_order,
       ROUND(100.0 * (SUM(revenue) / COUNT(DISTINCT sales_order)
         / LAG(SUM(revenue) / COUNT(DISTINCT sales_order)) OVER (ORDER BY fiscal_year) - 1), 1) AS aov_yoy_pct
FROM v_sales
GROUP BY fiscal_year
ORDER BY fiscal_year;
