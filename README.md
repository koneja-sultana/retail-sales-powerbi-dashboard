# Retail Sales KPI Dashboard (SQL, Python, Plotly, Power BI)

**Personal portfolio project using public data.**

A sales KPI dashboard on Microsoft's AdventureWorks Sales sample: 121,253 order lines, 31,455 orders, Jul 2017 to 15 Jun 2020. I answer six business questions in SQL (DuckDB), build a self-contained Plotly dashboard with a fiscal-year filter, and include a step-by-step guide to rebuild it in Power BI Desktop.

![Dashboard, all years](images/dashboard_All.png)

## Business questions

1. Revenue, gross profit and margin % by year and month, with YoY growth.
2. Top 10 products and categories by revenue and margin; which categories grow or decline.
3. Sales by country and channel (Internet vs Reseller); which region drives growth.
4. Average order value and units per order trend.
5. Rolling 3-month revenue and YTD vs prior-year YTD.
6. Customer concentration: share of revenue from the top 10% of resellers and customers.

## Key insights

Fiscal year runs July to June. Data ends 15 Jun 2020, so FY2020 is 11.5 months. "Like for like" cuts each year at the same fiscal day.

- **Revenue is growing fast.** $23.9M in FY2018, $34.1M in FY2019 (+42.8%), $51.9M in FY2020 to 15 June (+57.6% like for like). Rolling 3-month revenue at May 2020 was $13.7M, up 72% on a year earlier.
- **Resellers bring 73% of revenue and almost no profit.** Reseller gross margin was -0.1%, 4.1% and -1.9% in FY2018 to FY2020. Internet margin is about 41% each year. Blended margin is 11.4% ($12.6M profit on $109.8M).
- **Bikes are 86% of revenue at an 11.1% margin.** Accessories are 1.2% of revenue but earn 49.9%. The ten top products by revenue are all bikes (Mountain-200 first at $4.4M for the black size 38). The best margins among products over $100K are helmets, a hydration pack and a bike rack (40% to 48%).
- **Road is shrinking, mountain and touring are growing.** In FY2020 like for like, Road Bikes fell 10.5% and Road Frames fell 28.6%, while Mountain Bikes grew 31.2% and Touring Bikes became a $14.2M line.
- **Growth is moving outside the United States.** The US share fell from 66.4% (FY2018) to 50.5% (FY2020). Other countries gave 68.5% of FY2020 growth. Germany (+495%), Australia (+170%), UK (+141%) and France (+125%) grew from small bases.
- **AOV fell from $7,461 to $2,206.** Internet orders rose from 2,459 to 21,717 and their AOV fell from $3,079 to $720. Reseller AOV stayed near $20K to $22K. This is mix, not weaker accounts.
- **Concentration is moderate.** The top 10% of resellers (64 of 635) give 43.2% of reseller revenue. The top 10% of internet customers (1,849 of 18,484) give 40.3%. The largest reseller is 1.1%.

## Data

- **Source:** [AdventureWorks Sales Sample](https://github.com/microsoft/powerbi-desktop-samples/tree/main/AdventureWorks%20Sales%20Sample), Microsoft `powerbi-desktop-samples` repository. File: `AdventureWorks Sales.xlsx` (14 MB, committed at `data/raw/AdventureWorks_Sales.xlsx`).
- **Licence:** MIT, Copyright (c) Microsoft Corporation. The data keeps its own licence. The code in this repo is MIT, Copyright (c) 2026 Koneja Sultana.
- **Citation:** Microsoft Corporation. AdventureWorks Sales Sample. https://github.com/microsoft/powerbi-desktop-samples
- **Shape:** one fact table (Sales) and six dimensions (Sales Order, Date, Product, Reseller, Customer, Sales Territory). Sheets are named `<Table>_data`.
- **Caveats:** it is a fictional bicycle company with synthetic data. Product lines and countries appear at different times, so year-on-year growth by product or country is lumpy. Revenue is `Sales Amount`. Cost is `Total Product Cost`. Gross profit is the difference. 18% of lines sell below cost.

## Approach

1. `scripts/02_clean.py` renames columns, types dates, adds fiscal fields, and prints row counts, key uniqueness, orphan-key checks and a sales total reconciliation ($109,809,274.20).
2. `sql/00_schema.sql` creates the star schema and a flat view `v_sales`. One SQL file per business question follows (`01` to `06`) using CTEs and window functions (LAG, RANK, ROW_NUMBER, NTILE, running SUM).
3. `scripts/03_run_sql.py` loads the CSVs into DuckDB, runs every query and writes `outputs/*.csv`.
4. `scripts/04_build_dashboard.py` builds `dashboard/dashboard.html` (Plotly embedded, works offline).
5. `notebooks/analysis.ipynb` shows the results with charts and commentary.

SQL is ANSI-style and runs in Snowflake or Postgres with small changes. The only DuckDB-specific part is how the Python runner loads the CSVs (`INSERT ... SELECT` from a pandas frame). The queries use `ROUND`, `CEIL`, `LAG`, `NTILE` and no DuckDB-only functions.

## How to run

```bash
pip install -r requirements.txt
python scripts/01_download.py      # skips if data/raw already has the file
python scripts/02_clean.py
python scripts/03_run_sql.py
python scripts/04_build_dashboard.py
python scripts/05_make_notebook.py
jupyter nbconvert --execute --to notebook --inplace notebooks/analysis.ipynb
```

Open `dashboard/dashboard.html` in a browser. Use the dropdown to switch fiscal year, or add `#FY2019` to the URL.

## Dashboard

KPI cards (revenue, gross profit, margin %, orders, AOV, YoY %), monthly revenue with rolling 3-month average, category and product bars, and revenue by country split by channel. A table view and a dark theme are built in. The FY2020 view:

![Dashboard, FY2020](images/dashboard_FY2020.png)

## Power BI version

The `.pbix` is built by hand from [`docs/POWERBI_BUILD_GUIDE.md`](docs/POWERBI_BUILD_GUIDE.md) (30 to 60 minutes). The guide covers Get Data from the Excel file, Power Query cleaning, the star-schema model, all DAX measures (Total Sales, Gross Profit, Margin %, Orders, AOV, Sales LY, YoY %, YTD, PYTD, Rolling 3M, Top N rank, Pareto), four report pages, drill-down hierarchies, a tooltip page, an optional row-level security demo, and a checklist of expected values taken from the SQL outputs here so each measure can be verified.

Screenshots of my Power BI report (add after building):

| Overview | Products |
|---|---|
| ![Overview](images/powerbi/01_overview.png) | ![Products](images/powerbi/02_products.png) |

| Territory | Customers |
|---|---|
| ![Territory](images/powerbi/03_territory.png) | ![Customers](images/powerbi/04_customers.png) |

The images above stay empty until the files `01_overview.png` to `04_customers.png` are saved in `images/powerbi/`.

## Repo map

```
README.md
LICENSE
requirements.txt
data/raw/AdventureWorks_Sales.xlsx     source workbook (MIT, Microsoft)
data/clean/*.csv                       star schema produced by 02_clean.py
scripts/01_download.py ... 05_make_notebook.py
sql/00_schema.sql, 01_..06_*.sql       one file per business question
outputs/*.csv                          query results
notebooks/analysis.ipynb               executed notebook
dashboard/dashboard.html               Plotly dashboard
docs/POWERBI_BUILD_GUIDE.md            Power BI Desktop build guide
images/                                dashboard screenshots
images/powerbi/                        your Power BI screenshots go here
```

## Limitations

- Synthetic sample data with a short window. Growth rates by product and country come from small bases.
- FY2020 and June 2020 are partial. Like-for-like figures are used where it matters.
- Margin uses standard cost, not actual landed cost.
- The Power BI file is not included until it is built from the guide.
