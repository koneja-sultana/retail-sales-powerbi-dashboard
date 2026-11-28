# Power BI build guide: Retail Sales KPI Dashboard

Time needed: 30 to 60 minutes. You need Power BI Desktop (free, Windows) and the file `data/raw/AdventureWorks_Sales.xlsx` from this repo.
The finished report has four pages: Overview, Products, Territory, Customers. Every number in the checklist (section 9) comes from the SQL outputs in this repo, so you can prove your DAX is right.

> Fiscal year here runs July to June (FY2018 = Jul 2017 to Jun 2018). The data ends on 15 Jun 2020, so FY2020 and June 2020 are partial. Keep this in mind when you read YoY numbers.

---

## 1. Get the data (3 min)

1. Open Power BI Desktop. **Home > Get data > Excel workbook**. Pick `AdventureWorks_Sales.xlsx` (the original from Microsoft is named `AdventureWorks Sales.xlsx`).
2. In the Navigator tick all seven sheets and click **Transform Data** (not Load):
   `Sales_data`, `Sales Order_data`, `Sales Territory_data`, `Reseller_data`, `Date_data`, `Product_data`, `Customer_data`.
3. Expect these row counts: Sales 121,253; Sales Order 121,253; Date 1,461; Product 397; Reseller 702; Customer 18,485; Sales Territory 11. Turn on **View > Column profile > Based on entire data set** to check them.

## 2. Power Query steps (10 min)

In the Power Query editor do these for each query. Rename the queries first by dropping the `_data` suffix (right-click the query > Rename): **Sales, Sales Order, Sales Territory, Reseller, Date, Product, Customer**.

| Query | Steps |
|---|---|
| **Sales** | Set types: `SalesOrderLineKey`, `ResellerKey`, `CustomerKey`, `ProductKey`, `OrderDateKey`, `DueDateKey`, `ShipDateKey`, `SalesTerritoryKey` = Whole number. `Order Quantity` = Whole number. `Unit Price`, `Extended Amount`, `Product Standard Cost`, `Total Product Cost`, `Sales Amount` = Fixed decimal number. `Unit Price Discount Pct` = Percentage. Remove `Unit Price Discount Pct` (it is 0 on every row), `Extended Amount`, `Unit Price` and `Product Standard Cost` if you want a lean model (keep them if you want to explore). Keep `Order Quantity`, `Total Product Cost`, `Sales Amount` and all keys. `ShipDateKey` has 2,113 blanks: leave them. |
| **Sales Order** | Types: `SalesOrderLineKey` = Whole number; `Channel`, `Sales Order`, `Sales Order Line` = Text. Remove nothing. |
| **Sales Territory** | `SalesTerritoryKey` = Whole number; others Text. Rename `Group` to `Territory Group` (Group is awkward in DAX). |
| **Reseller** | `ResellerKey` = Whole number; others Text (keep `Postal Code` as Text). Row `-1` is "[Not Applicable]". Keep it so relationships have no orphans. |
| **Customer** | `CustomerKey` = Whole number; others Text. Row `-1` is "[Not Applicable]". Keep it. |
| **Product** | `ProductKey` = Whole number; `Standard Cost`, `List Price` = Fixed decimal. Replace null in `Color` with `NA` (Transform > Replace values > null to NA). |
| **Date** | `DateKey` = Whole number; `Date` = **Date** (not Date/Time); `MonthKey` = Whole number; `Fiscal Year`, `Fiscal Quarter`, `Month`, `Full Date` = Text. Remove `Full Date`. Add column > Custom column `Calendar Year` = `Date.Year([Date])`, `Month Number` = `Date.Month([Date])`. |

Click **Close & Apply**.

## 3. Star-schema model (5 min)

Go to **Model view**. Delete any relationships Power BI auto-detected that do not match the table below, then create these (drag the key from the dimension to the fact):

| From (one side) | To (many side) | Cardinality | Cross-filter | Active |
|---|---|---|---|---|
| Date[DateKey] | Sales[OrderDateKey] | One to many (1:*) | Single (Date filters Sales) | Yes |
| Date[DateKey] | Sales[DueDateKey] | 1:* | Single | **No** (inactive) |
| Date[DateKey] | Sales[ShipDateKey] | 1:* | Single | **No** (inactive) |
| Product[ProductKey] | Sales[ProductKey] | 1:* | Single | Yes |
| Reseller[ResellerKey] | Sales[ResellerKey] | 1:* | Single | Yes |
| Customer[CustomerKey] | Sales[CustomerKey] | 1:* | Single | Yes |
| Sales Territory[SalesTerritoryKey] | Sales[SalesTerritoryKey] | 1:* | Single | Yes |
| Sales Order[SalesOrderLineKey] | Sales[SalesOrderLineKey] | **One to one (1:1)** | **Both** | Yes |

Notes:
- Sales Order holds `Channel` (Internet or Reseller) and the order number. It has one row per sales line, so it links 1:1 to Sales. Both-direction filtering is the one exception to "single direction" and is fine here because it is a 1:1 link.
- Optional alternative: merge `Channel` and `Sales Order` into Sales in Power Query (Merge queries on `SalesOrderLineKey`) and drop the Sales Order table. Then `Orders` = `DISTINCTCOUNT(Sales[Sales Order])`.
- Inactive date relationships exist so you can write `USERELATIONSHIP` measures for ship date later.

**Mark the Date table:** select Date in the Fields pane, **Table tools > Mark as date table**, choose the `Date` column. (It covers 1 Jul 2017 to 30 Jun 2021 with no gaps, so validation passes.)

**Sort and hide:**
- Select `Date[Month]` (values like "2017 Jul") > Column tools > **Sort by column > MonthKey**.
- Hide all key columns (`...Key`) in Report view: Model view > select column > eye icon. Hide the Sales table's raw columns you will not use (`Sales Amount`, `Total Product Cost`, `Order Quantity`) after you create the measures, so people use measures.
- Set `Product[Category]` and others to **Data category** as needed. For territory maps set `Sales Territory[Country]` to Data category **Country/Region**.

**Hierarchies** (right-click the field in the Fields pane > Add to hierarchy, or Model view > right-click table > New hierarchy):
- Date: `Fiscal Year` > `Fiscal Quarter` > `Month`. Name it **Fiscal Calendar**.
- Product: `Category` > `Subcategory` > `Product`. Name it **Product Hierarchy**.
- Sales Territory: `Territory Group` > `Country` > `Region`. Name it **Geography**.

## 4. DAX measures (10 min)

Create a blank table to hold measures: **Home > Enter data**, name it `_Measures`, load it with one empty column, then delete the column later. Right-click `_Measures` > New measure for each item below. Set formats as shown.

```DAX
// ---------- Core ----------
Total Sales = SUM ( Sales[Sales Amount] )                      // Currency, 0 dp
Total Cost  = SUM ( Sales[Total Product Cost] )                // Currency, 0 dp
Gross Profit = [Total Sales] - [Total Cost]                    // Currency, 0 dp
Margin % = DIVIDE ( [Gross Profit], [Total Sales] )            // Percentage, 1 dp
Orders = DISTINCTCOUNT ( 'Sales Order'[Sales Order] )          // Whole number, thousands separator
Units = SUM ( Sales[Order Quantity] )                          // Whole number
AOV = DIVIDE ( [Total Sales], [Orders] )                       // Currency, 0 dp
Units per Order = DIVIDE ( [Units], [Orders] )                 // Decimal, 2 dp
```

```DAX
// ---------- Time intelligence (needs the marked Date table) ----------
Sales LY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )

YoY % = DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )      // Percentage, 1 dp

// Last day that has any sales (15 Jun 2020 in this data)
Last Sales Date =
VAR k = CALCULATE ( MAX ( Sales[OrderDateKey] ), ALL ( Sales ) )
RETURN LOOKUPVALUE ( 'Date'[Date], 'Date'[DateKey], k )

// Like-for-like: cut last year at the same day, so a partial FY2020 is compared fairly
Sales LY LFL =
VAR cutoff = EDATE ( [Last Sales Date], -12 )
RETURN CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[Date] <= cutoff )

YoY % LFL = DIVIDE ( [Total Sales] - [Sales LY LFL], [Sales LY LFL] )

// Fiscal year ends 30 June, so the year-end argument is "6/30"
Sales YTD  = TOTALYTD ( [Total Sales], 'Date'[Date], "6/30" )
Sales PYTD = CALCULATE ( [Sales YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
YTD vs PYTD % = DIVIDE ( [Sales YTD] - [Sales PYTD], [Sales PYTD] )

Rolling 3M Sales =
CALCULATE ( [Total Sales], DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -3, MONTH ) )

Rolling 3M Avg = DIVIDE ( [Rolling 3M Sales], 3 )
```

Use these only on a **month-level axis** (the rolling and YTD measures are built for it). At year level, `Sales YTD` for FY2020 shows the full-year value to date.

```DAX
// ---------- Product ranking ----------
Product Rank =
RANKX ( ALLSELECTED ( Product[Product] ), [Total Sales], , DESC, Dense )

// Pair with a "Top N" what-if parameter: Modeling > New parameter > Numeric range 1 to 20, step 1, default 10.
// That creates a table 'Top N' and a measure [Top N Value].
Top N Sales =
IF ( [Product Rank] <= [Top N Value], [Total Sales] )

Category Margin Rank =
RANKX ( ALLSELECTED ( Product[Category] ), [Margin %], , DESC, Dense )
```

```DAX
// ---------- Pareto (customer concentration) ----------
// Use on a table or bar/line visual with Reseller[Reseller] on the axis,
// and visual filters: Sales Order[Channel] = Reseller, Reseller[ResellerKey] is not -1.
Reseller Rank =
RANKX ( ALLSELECTED ( Reseller[Reseller] ), [Total Sales], , DESC, Skip )

Cumulative Sales % =
VAR current = [Total Sales]
VAR cumulative =
    CALCULATE ( [Total Sales], FILTER ( ALLSELECTED ( Reseller[Reseller] ), [Total Sales] >= current ) )
VAR total = CALCULATE ( [Total Sales], ALLSELECTED ( Reseller[Reseller] ) )
RETURN DIVIDE ( cumulative, total )

// Single-number answer: share of reseller revenue from the top 10% of resellers
Top 10% Reseller Share =
VAR t =
    ADDCOLUMNS (
        FILTER ( ALL ( Reseller[ResellerKey] ), Reseller[ResellerKey] <> -1 && [Total Sales] > 0 ),
        "@Rev", [Total Sales]
    )
VAR n = COUNTROWS ( t )
VAR topRows = TOPN ( ROUNDUP ( 0.1 * n, 0 ), t, [@Rev], DESC )
RETURN DIVIDE ( SUMX ( topRows, [@Rev] ), SUMX ( t, [@Rev] ) )

// Same idea for internet customers: swap Reseller[ResellerKey] for Customer[CustomerKey].
Top 10% Customer Share =
VAR t =
    ADDCOLUMNS (
        FILTER ( ALL ( Customer[CustomerKey] ), Customer[CustomerKey] <> -1 && [Total Sales] > 0 ),
        "@Rev", [Total Sales]
    )
VAR n = COUNTROWS ( t )
VAR topRows = TOPN ( ROUNDUP ( 0.1 * n, 0 ), t, [@Rev], DESC )
RETURN DIVIDE ( SUMX ( topRows, [@Rev] ), SUMX ( t, [@Rev] ) )
```

Tip: `Cumulative Sales %` is slow on thousands of rows. Use it for resellers (635 rows). For the 18,484 internet customers use the `Top 10% Customer Share` card and a decile table instead.

Optional helper measure for dynamic titles:
```DAX
Title YoY = "Revenue " & FORMAT ( [Total Sales], "$#,##0,,.0" ) & "M, " & FORMAT ( [YoY % LFL], "+0.0%;-0.0%" ) & " vs last year"
```

## 5. Report pages (15 min)

Use a 16:9 canvas, white background, one blue for the main series (hex `#257de0`) and orange (`#f47230`) only for the Internet vs Reseller split. Titles should say the insight, for example "Revenue stepped up each year" and not "Revenue by month".

### Page 1: Overview
- **Slicers (top row):** `Date[Fiscal Year]` as **Dropdown**. `Sales Order[Channel]` as **Tile** (buttons). Both sync across pages (View > Sync slicers).
- **KPI cards (6 across):** `Total Sales`, `Gross Profit`, `Margin %`, `Orders`, `AOV`, `YoY % LFL`. Use the **Card (new)** visual and add the reference label "Fiscal year to date".
- **Monthly trend:** Line and clustered column chart. X-axis = Fiscal Calendar hierarchy (drill down to Month). Column y = `Total Sales`. Line y = `Rolling 3M Avg`. Same axis (do not use a secondary axis).
- **YTD vs prior YTD:** Line chart. X = `Date[Month]` (sorted by MonthKey), y = `Sales YTD` and `Sales PYTD`. Filter the visual to one fiscal year with the slicer.
- **Margin trend:** Line chart, X = `Date[Month]`, y = `Margin %`.
- Drill: turn on **Drill down** (the down arrow in the visual header) to go Fiscal Year > Fiscal Quarter > Month.

### Page 2: Products
- **Matrix or bar chart:** Axis = Product Hierarchy (Category > Subcategory > Product). Values = `Total Sales`, `Gross Profit`, `Margin %`. Turn on conditional data bars for `Total Sales`.
- **Top N bar chart:** Axis = `Product[Product]`, Values = `Top N Sales`. Add the Top N slicer (the what-if parameter). Add `Product Rank` to the tooltip.
- **Category bar chart:** Axis = `Product[Category]`, Values = `Total Sales`. Data labels on. Add `Margin %` as a second visual (bar) next to it so margin and revenue are visible without a dual axis.
- **Category growth:** Clustered column, Axis = `Product[Category]`, Legend = `Date[Fiscal Year]`, Values = `Total Sales`.
- Slicers: `Product[Category]`, `Date[Fiscal Year]`.

### Page 3: Territory
- **Map:** Filled map (or Map). Location = `Sales Territory[Country]`, Size or colour = `Total Sales`. If the map is disabled by your tenant, use a bar chart.
- **Bar chart:** Axis = `Sales Territory[Country]`, Values = `Total Sales`, Legend = `Sales Order[Channel]`, stacked.
- **Table:** Rows = Geography hierarchy, Values = `Total Sales`, `YoY % LFL`, `Margin %`, `AOV`.
- **AOV trend:** Line chart, X = `Date[Month]`, y = `AOV`, Legend = `Sales Order[Channel]`.
- **Units per order:** Card or line with `Units per Order`.
- Slicer: `Date[Fiscal Year]`.

### Page 4: Customers (Pareto)
- **Pareto chart:** Line and clustered column. X = `Reseller[Reseller]` sorted by `Total Sales` descending, column y = `Total Sales`, line y = `Cumulative Sales %` (the line may sit on a secondary axis here; this is the standard Pareto exception because a percentage line and a currency bar do not share a scale. Label both axes clearly). Visual filters: `Sales Order[Channel]` = Reseller, `Reseller[ResellerKey]` is not -1.
- **Cards:** `Top 10% Reseller Share`, `Top 10% Customer Share`.
- **Top resellers table:** `Reseller`, `Country-Region`, `Total Sales`, `Reseller Rank`, `Cumulative Sales %`. Filter Top N = 10 by `Total Sales`.
- Slicer: `Date[Fiscal Year]`.

### Tooltip page
1. Add a new page, name it `Tooltip - Month`.
2. **Format page > Page size = Tooltip** (or Custom 320 x 240). Turn on **Page information > Allow use as tooltip**.
3. In **Canvas settings** set background to white and hide the page from view (right-click the tab > Hide page).
4. Add a small column chart: Axis = `Date[Month]`, Values = `Total Sales`; two cards: `Margin %`, `Orders`.
5. On the Overview monthly chart: **Format > General > Tooltips > Type = Report page**, Page = `Tooltip - Month`.

## 6. Optional: row-level security demo by territory (5 min)

1. **Modeling > Manage roles > Create**. Name `Europe`. On table `Sales Territory` enter the filter `[Territory Group] = "Europe"`.
2. Create a second role `North America` with `[Territory Group] = "North America"`.
3. **View as** each role. With `Europe` you should see UK, France, Germany only. Total Sales for Europe = $19,800,577 (7,670,721 + 7,251,556 + 4,878,300 from the table in section 9).
4. Publish, then in Power BI Service open the semantic model > Security and add people to the roles. (Free licence note: RLS can be tested with View as in Desktop. Assigning members in the Service needs a Pro or trial licence.)
5. Remember: the Sales Order 1:1 link is both-direction, so RLS on the territory dimension flows to Orders correctly. Test the `Orders` card under each role.

## 7. Formatting tips

- Theme: **View > Themes > Customize current theme**. Set the first colour to `#257de0`, second `#f47230`, text `#191919`. Keep other colours grey.
- Fonts: Segoe UI, 12 pt labels, 20 pt card values, 14 pt bold titles.
- Remove gridline clutter: keep light grey horizontal gridlines only. No 3D, no pie charts.
- Align everything with **Format > Align** and use equal gaps (8 px).
- Data labels only on the main bars. Use tooltips for the rest.
- Number display units: card values in Millions with 2 decimals; axes in Millions with 0 decimals.
- Add alt text to every visual (Format > General > Alt text) and set a sensible tab order (View > Selection pane).
- Mention the partial period in a text box: "Data ends 15 Jun 2020. FY2020 is 11.5 months."
- Bookmarks: save a bookmark per fiscal year and add buttons if you want a year switch that looks like the HTML dashboard.

## 8. Publish and export screenshots

**Publish (free):**
1. Sign in at app.powerbi.com with a work or school account (a personal Gmail does not work for Power BI Service). A free Fabric/Power BI trial or developer sandbox works for portfolio use.
2. In Desktop: **File > Publish > Publish to Power BI**, choose **My workspace**.
3. In the Service open the report. Note that **Publish to web (public link)** is blocked in many tenants and shows your report to anyone with the link, so only use it with this public dataset. If it is unavailable, share screenshots and the `.pbix` instead.
4. Put the `.pbix` file in the repo under `powerbi/` only if it is under 50 MB (it will be about 10 to 15 MB).

**Screenshots for the README:**
1. In Desktop go to each page and use **File > Export > Export to PDF**, then convert each page to PNG, or use Windows Snipping Tool (Win + Shift + S) on the report canvas at 100% zoom.
2. Save them as `images/powerbi/01_overview.png`, `02_products.png`, `03_territory.png`, `04_customers.png`, `05_tooltip.png`.
3. Replace the placeholders in the README "Power BI version" section.

## 9. Checklist of expected values (verify your measures)

Clear all slicers first. All values come from `outputs/*.csv` in this repo.

**Row counts:** Sales 121,253. Orders (distinct) 31,455. Resellers with sales 635. Internet customers with sales 18,484.

**Totals (no filter):**

| Measure | Expected |
|---|---|
| Total Sales | $109,809,274.20 |
| Total Cost | $97,257,907.95 |
| Gross Profit | $12,551,366.25 |
| Margin % | 11.43% |
| Orders | 31,455 |
| Units | 274,776 |
| AOV | $3,490.99 |
| Units per Order | 8.74 |

**By fiscal year (slicer or table with `Date[Fiscal Year]`):**

| Fiscal year | Total Sales | Total Cost | Gross Profit | Margin % | Orders | Units | AOV |
|---|---|---|---|---|---|---|---|
| FY2018 | 23,860,891.17 | 20,824,957.60 | 3,035,933.57 | 12.72% | 3,198 | 24,349 | 7,461.19 |
| FY2019 | 34,070,108.50 | 30,362,108.34 | 3,708,000.16 | 10.88% | 4,738 | 83,339 | 7,190.82 |
| FY2020 | 51,878,274.54 | 46,070,842.02 | 5,807,432.52 | 11.19% | 23,519 | 167,088 | 2,205.80 |

**YoY:**
- `YoY %` FY2019 = **42.8%**. FY2018 = blank.
- `YoY %` FY2020 = **52.3%** (compares 11.5 months with a full year).
- `YoY % LFL` FY2020 = **57.6%** (`Sales LY LFL` = 32,923,618.69). `Last Sales Date` = 15 Jun 2020.

**Time intelligence at month level:**

| Month | Total Sales | Rolling 3M Sales | Sales YTD | Sales PYTD |
|---|---|---|---|---|
| Jul 2017 | 1,423,357.32 | 1,423,357.32 | 1,423,357.32 | blank |
| Sep 2017 | 2,523,947.55 | 6,005,207.32 | 6,005,207.32 | blank |
| Jun 2019 | 2,850,649.42 | 8,716,064.45 | 34,070,108.50 | 23,860,891.17 |
| May 2020 | 5,265,796.68 | 13,698,243.57 | 48,413,033.84 | 31,219,459.08 |
| Jun 2020 | 3,465,240.69 | 12,733,651.73 | 51,878,274.54 | 34,070,108.50 |

`YTD vs PYTD %` at May 2020 = 55.1%. At Jun 2020 = 52.3% (partial month).
Rolling 3M for Jul and Aug 2017 only covers one and two months because the data starts in Jul 2017.

**Category (all years):**

| Category | Total Sales | Gross margin % |
|---|---|---|
| Bikes | 94,620,526 | 11.1% |
| Components | 11,799,077 | 8.8% |
| Clothing | 2,117,613 | 17.4% |
| Accessories | 1,272,058 | 49.9% |

**Product rank by Total Sales (all years):** 1 Mountain-200 Black, 38 = 4,400,593 (margin 19.8%). 2 Mountain-200 Black, 42 = 4,009,495. 3 Mountain-200 Silver, 38 = 3,693,678. 4 Mountain-200 Silver, 42 = 3,438,479. 5 Mountain-200 Silver, 46 = 3,434,257. 6 Mountain-200 Black, 46 = 3,309,673. 7 Road-250 Black, 44 = 2,516,857. 8 Road-250 Black, 48 = 2,347,656. 9 Road-250 Black, 52 = 2,012,448. 10 Road-150 Red, 56 = 1,847,819.

**Channel:** Reseller = 80,450,597 (3,796 orders). Internet = 29,358,677 (27,659 orders). FY2020 reseller margin = -1.9%, internet margin = 41.5%.

**Country (all years):** United States 62,997,591. Canada 16,355,770. Australia 10,655,336. United Kingdom 7,670,721. France 7,251,556. Germany 4,878,300.

**Fiscal quarter:** FY2018 Q1 = 6,005,207. FY2019 Q1 = 10,192,098. FY2020 Q1 = 13,864,317.

**Pareto (Customers page):** `Top 10% Reseller Share` = **43.2%** (64 of 635 resellers). Largest reseller (Brakes and Gears) = 877,107 = 1.1% of reseller revenue. `Top 10% Customer Share` = **40.3%** (1,849 of 18,484). A tie at the cut-off can move these by 0.1 point.

If a number does not match:
- Totals too high or too low by half: you forgot the Sales Order relationship, or the Channel filter is on.
- `Orders` equals the row count 121,253: you counted `SalesOrderLineKey` instead of `Sales Order`.
- YTD blank: the Date table is not marked, or the year-end argument is wrong.
- Month labels in the wrong order: `Month` is not sorted by `MonthKey`.
