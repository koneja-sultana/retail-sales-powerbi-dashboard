"""Build an in-memory DuckDB from data/clean, run sql/00_schema.sql, then run every
sql/NN_*.sql file. Each query file marks its result sets with a line
`-- output: <name>` and each is written to outputs/<name>.csv.
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL, CLEAN, OUT = ROOT / "sql", ROOT / "data" / "clean", ROOT / "outputs"
TABLES = ["dim_date", "dim_product", "dim_reseller", "dim_customer", "dim_territory",
          "dim_sales_order", "fact_sales"]


def connect():
    con = duckdb.connect()
    con.execute((SQL / "00_schema.sql").read_text())
    for t in TABLES:
        df = pd.read_csv(CLEAN / f"{t}.csv", keep_default_na=False, na_values=[""])
        con.register("tmp_df", df)
        con.execute(f"INSERT INTO {t} SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    return con


def main():
    OUT.mkdir(exist_ok=True)
    con = connect()
    for t in TABLES:
        print(f"loaded {t}: {con.execute(f'select count(*) from {t}').fetchone()[0]:,} rows")
    for f in sorted(SQL.glob("[0-9][0-9]_*.sql")):
        if f.name.startswith("00_"):
            continue
        parts = re.split(r"^-- output: *(\w+) *$", f.read_text(), flags=re.M)
        for name, query in zip(parts[1::2], parts[2::2]):
            df = con.execute(query).df()
            df.to_csv(OUT / f"{name}.csv", index=False)
            print(f"{f.name} -> outputs/{name}.csv ({len(df)} rows)")


if __name__ == "__main__":
    sys.exit(main())
