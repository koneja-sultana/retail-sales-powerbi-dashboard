-- Star schema for the AdventureWorks Sales sample (one fact table, six dimensions).
-- Revenue = sales_amount. Cost = total_cost. Gross profit = sales_amount - total_cost.
-- Fiscal year runs July to June (FY2018 = Jul 2017 to Jun 2018). Data ends 2020-06-15.
CREATE TABLE dim_date (
  date_key INTEGER PRIMARY KEY, date DATE, fiscal_year VARCHAR, fiscal_quarter VARCHAR,
  month_key INTEGER, calendar_year INTEGER, month_num INTEGER, month_start DATE,
  year_month VARCHAR, fiscal_year_num INTEGER, fiscal_doy INTEGER, fiscal_month_num INTEGER);
CREATE TABLE dim_product (
  product_key INTEGER PRIMARY KEY, sku VARCHAR, product VARCHAR, standard_cost DOUBLE,
  color VARCHAR, list_price DOUBLE, model VARCHAR, subcategory VARCHAR, category VARCHAR);
CREATE TABLE dim_reseller (
  reseller_key INTEGER PRIMARY KEY, reseller_id VARCHAR, business_type VARCHAR, reseller VARCHAR,
  city VARCHAR, state_province VARCHAR, country_region VARCHAR, postal_code VARCHAR);
CREATE TABLE dim_customer (
  customer_key INTEGER PRIMARY KEY, customer_id VARCHAR, customer VARCHAR, city VARCHAR,
  state_province VARCHAR, country_region VARCHAR, postal_code VARCHAR);
CREATE TABLE dim_territory (
  territory_key INTEGER PRIMARY KEY, region VARCHAR, country VARCHAR, territory_group VARCHAR);
CREATE TABLE dim_sales_order (
  channel VARCHAR, sales_order_line_key INTEGER PRIMARY KEY, sales_order VARCHAR, sales_order_line VARCHAR);
CREATE TABLE fact_sales (
  sales_order_line_key INTEGER PRIMARY KEY, reseller_key INTEGER, customer_key INTEGER, product_key INTEGER,
  order_date_key INTEGER, due_date_key INTEGER, ship_date_key INTEGER, territory_key INTEGER,
  order_quantity INTEGER, unit_price DOUBLE, extended_amount DOUBLE, discount_pct DOUBLE,
  unit_standard_cost DOUBLE, total_cost DOUBLE, sales_amount DOUBLE);

-- Flat view used by every analysis query.
CREATE VIEW v_sales AS
SELECT f.sales_order_line_key, o.sales_order, o.channel,
       d.date AS order_date, d.month_start, d.year_month, d.fiscal_year, d.fiscal_quarter,
       d.calendar_year, d.fiscal_doy, d.fiscal_month_num,
       p.product, p.subcategory, p.category,
       t.region, t.country, t.territory_group,
       f.reseller_key, f.customer_key,
       f.order_quantity, f.sales_amount AS revenue, f.total_cost AS cost,
       f.sales_amount - f.total_cost AS gross_profit
FROM fact_sales f
JOIN dim_sales_order o ON o.sales_order_line_key = f.sales_order_line_key
JOIN dim_date d        ON d.date_key = f.order_date_key
JOIN dim_product p     ON p.product_key = f.product_key
JOIN dim_territory t   ON t.territory_key = f.territory_key;
