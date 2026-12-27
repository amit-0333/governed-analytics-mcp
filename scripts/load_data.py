# -- build warehouse.duckdb from the 6 CSV files
import duckdb

from core.settings import ROOT, load_config

config = load_config()
data_dir = ROOT / config["data_dir"]
tables = ["users", "products", "orders", "order_items", "events", "reviews"]

missing = [t for t in tables if not (data_dir / f"{t}.csv").exists()]
if missing:
    raise SystemExit(f"missing CSV files in {data_dir}: {missing}")

con = duckdb.connect(str(ROOT / config["database"]))
for table in tables:
    path = str(data_dir / f"{table}.csv").replace("'", "''")
    con.execute(f"create or replace table {table} as select * from read_csv_auto('{path}', sample_size=-1)")
    count = con.execute(f"select count(*) from {table}").fetchone()[0]
    print(table, count, "rows")
con.close()
