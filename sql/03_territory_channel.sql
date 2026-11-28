-- Q3. How do sales split by territory/country and by channel (Internet vs Reseller), and which region drives growth?
-- Growth contribution = a country's change in like-for-like revenue divided by the total change.
-- Window functions: SUM() OVER for shares and total change.

-- output: q3_country_year
SELECT fiscal_year, country,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (PARTITION BY fiscal_year), 2) AS share_pct,
       ROUND(SUM(gross_profit), 2) AS gross_profit,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct
FROM v_sales
GROUP BY fiscal_year, country
ORDER BY fiscal_year, revenue DESC;

-- output: q3_growth_contribution
WITH cutoff AS (
  SELECT MAX(fiscal_doy) AS max_doy FROM v_sales
  WHERE fiscal_year = (SELECT MAX(fiscal_year) FROM v_sales)
),
c AS (
  SELECT country,
         SUM(CASE WHEN fiscal_year = 'FY2018' AND fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue ELSE 0 END) AS fy2018,
         SUM(CASE WHEN fiscal_year = 'FY2019' AND fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue ELSE 0 END) AS fy2019,
         SUM(CASE WHEN fiscal_year = 'FY2020' AND fiscal_doy <= (SELECT max_doy FROM cutoff) THEN revenue ELSE 0 END) AS fy2020
  FROM v_sales
  GROUP BY country
)
SELECT country,
       ROUND(fy2018, 0) AS fy2018_lfl, ROUND(fy2019, 0) AS fy2019_lfl, ROUND(fy2020, 0) AS fy2020_lfl,
       CASE WHEN fy2018 > 0 THEN ROUND(100.0 * (fy2019 / fy2018 - 1), 1) END AS yoy_fy19_pct,
       CASE WHEN fy2019 > 0 THEN ROUND(100.0 * (fy2020 / fy2019 - 1), 1) END AS yoy_fy20_pct,
       ROUND(100.0 * (fy2019 - fy2018) / SUM(fy2019 - fy2018) OVER (), 1) AS share_of_growth_fy19_pct,
       ROUND(100.0 * (fy2020 - fy2019) / SUM(fy2020 - fy2019) OVER (), 1) AS share_of_growth_fy20_pct
FROM c
ORDER BY fy2020 DESC;

-- output: q3_channel_year
SELECT fiscal_year, channel,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (PARTITION BY fiscal_year), 2) AS share_pct,
       ROUND(SUM(gross_profit), 2) AS gross_profit,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct,
       COUNT(DISTINCT sales_order) AS orders
FROM v_sales
GROUP BY fiscal_year, channel
ORDER BY fiscal_year, channel;

-- output: q3_country_channel
SELECT country, channel,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (PARTITION BY country), 1) AS share_of_country_pct
FROM v_sales
GROUP BY country, channel
ORDER BY country, channel;

-- output: q3_region
SELECT region, country, territory_group,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(100.0 * SUM(gross_profit) / SUM(revenue), 2) AS margin_pct
FROM v_sales
GROUP BY region, country, territory_group
ORDER BY revenue DESC;
