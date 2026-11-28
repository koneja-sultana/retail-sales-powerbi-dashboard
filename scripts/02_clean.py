"""Clean the AdventureWorks workbook into star-schema CSVs in data/clean/.

Prints row counts, null counts, duplicate-key checks and a reconciliation of
total sales so every later number can be traced back to the source.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "AdventureWorks_Sales.xlsx"
OUT = ROOT / "data" / "clean"


def snake(cols):
    return [c.strip().lower().replace(" ", "_").replace("-", "_") for c in cols]


def check_key(df, key, name):
    dupes = int(df[key].duplicated().sum())
    nulls = int(df[key].isna().sum())
    print(f"  {name}: rows={len(df):,} key={key} dupes={dupes} null_keys={nulls}")
    assert dupes == 0 and nulls == 0, f"{name} key problem"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = pd.read_excel(RAW, sheet_name=None)
    print("Sheets found:", {k: v.shape for k, v in sheets.items()})
    # Sheets are named "<Table>_data"; strip the suffix.
    sheets = {k.replace("_data", ""): v for k, v in sheets.items()}

    # --- Date ---
    d = sheets["Date"].copy()
    d.columns = snake(d.columns)
    d["date"] = pd.to_datetime(d["date"])
    d["calendar_year"] = d["date"].dt.year
    d["month_num"] = d["date"].dt.month
    d["month_start"] = d["date"].dt.to_period("M").dt.to_timestamp()
    d["year_month"] = d["date"].dt.strftime("%Y-%m")
    d["fiscal_year_num"] = d["fiscal_year"].str[2:].astype(int)
    # Fiscal year runs July to June
    fy_start = pd.to_datetime((d["fiscal_year_num"] - 1).astype(str) + "-07-01")
    d["fiscal_doy"] = (d["date"] - fy_start).dt.days + 1
    d["fiscal_month_num"] = ((d["month_num"] - 7) % 12) + 1
    d = d.drop(columns=["full_date", "month"]).rename(columns={"monthkey": "month_key"})
    d["date"] = d["date"].dt.date
    d["month_start"] = d["month_start"].dt.date

    # --- Dimensions ---
    p = sheets["Product"].copy(); p.columns = snake(p.columns)
    p["color"] = p["color"].fillna("NA")
    r = sheets["Reseller"].copy(); r.columns = snake(r.columns)
    r = r.rename(columns={"country_region": "country_region"})
    c = sheets["Customer"].copy(); c.columns = snake(c.columns)
    t = sheets["Sales Territory"].copy(); t.columns = snake(t.columns)
    t = t.rename(columns={"salesterritorykey": "territory_key", "group": "territory_group"})
    o = sheets["Sales Order"].copy(); o.columns = snake(o.columns)

    # --- Fact ---
    f = sheets["Sales"].copy(); f.columns = snake(f.columns)
    f = f.rename(columns={
        "salesorderlinekey": "sales_order_line_key", "resellerkey": "reseller_key",
        "customerkey": "customer_key", "productkey": "product_key",
        "orderdatekey": "order_date_key", "duedatekey": "due_date_key",
        "shipdatekey": "ship_date_key", "salesterritorykey": "territory_key",
        "unit_price_discount_pct": "discount_pct",
        "product_standard_cost": "unit_standard_cost",
        "total_product_cost": "total_cost"})
    o = o.rename(columns={"salesorderlinekey": "sales_order_line_key"})
    d = d.rename(columns={"datekey": "date_key"})
    p = p.rename(columns={"productkey": "product_key"})
    r = r.rename(columns={"resellerkey": "reseller_key"})
    c = c.rename(columns={"customerkey": "customer_key"})

    print("\nKey checks")
    check_key(f, "sales_order_line_key", "fact_sales")
    check_key(o, "sales_order_line_key", "dim_sales_order")
    check_key(d, "date_key", "dim_date")
    check_key(p, "product_key", "dim_product")
    check_key(r, "reseller_key", "dim_reseller")
    check_key(c, "customer_key", "dim_customer")
    check_key(t, "territory_key", "dim_territory")

    print("\nReferential integrity (orphan keys in fact)")
    for col, dim, key in [("product_key", p, "product_key"), ("reseller_key", r, "reseller_key"),
                          ("customer_key", c, "customer_key"), ("territory_key", t, "territory_key"),
                          ("order_date_key", d, "date_key")]:
        orphans = int((~f[col].isin(dim[key])).sum())
        print(f"  {col}: orphans={orphans}")
        assert orphans == 0

    # Ship date is null for 2,113 lines (not yet shipped). Keep as null.
    f["ship_date_key"] = f["ship_date_key"].astype("Int64")
    for col in ["order_date_key", "due_date_key"]:
        f[col] = f[col].astype(int)

    print("\nNull counts (fact):")
    print(f.isna().sum()[lambda s: s > 0].to_string() or "  none")
    print("\nChecks")
    ch = f.merge(o, on="sales_order_line_key")
    print("  discount_pct all zero:", bool((f.discount_pct == 0).all()))
    print(f"  lines where sales_amount != extended_amount: "
          f"{(f.sales_amount - f.extended_amount).abs().gt(0.01).mean():.1%} (source quirk; Sales Amount is used as revenue)")
    print("  lines with negative gross profit:", int((f.sales_amount < f.total_cost).sum()))
    print("  distinct sales orders:", o["sales_order"].nunique())
    print("  order date range:", d.set_index("date_key").loc[f.order_date_key.min(), "date"],
          "to", d.set_index("date_key").loc[f.order_date_key.max(), "date"])
    print(f"  total sales_amount = {f.sales_amount.sum():,.2f}")
    print(f"  total cost         = {f.total_cost.sum():,.2f}")

    for name, df in [("dim_date", d), ("dim_product", p), ("dim_reseller", r), ("dim_customer", c),
                     ("dim_territory", t), ("dim_sales_order", o), ("fact_sales", f)]:
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"wrote data/clean/{name}.csv  {len(df):,} rows")


if __name__ == "__main__":
    sys.exit(main())
