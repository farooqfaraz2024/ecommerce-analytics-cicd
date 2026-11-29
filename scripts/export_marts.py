"""Export the production data marts to CSV for the published site.

Used by the CD workflow: after `dbt build --target prod`, each mart table is
written to site/data/<table>.csv so anyone can download the deployed data.
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "prod.duckdb"
OUT = ROOT / "site" / "data"
MARTS = ["fct_orders", "fct_order_lines", "dim_customers", "fct_daily_funnel"]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    for table in MARTS:
        path = OUT / f"{table}.csv"
        con.execute(f"copy (select * from marts.{table}) to '{path.as_posix()}' (header, delimiter ',')")
        rows = con.execute(f"select count(*) from marts.{table}").fetchone()[0]
        print(f"Exported marts.{table}: {rows:,} rows -> {path.relative_to(ROOT)}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
