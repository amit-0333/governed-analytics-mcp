# -- open the database safely and run queries
from decimal import Decimal

import duckdb


def connect(db_path):
    # -- read only, and no access to files or the internet from SQL
    return duckdb.connect(str(db_path), read_only=True, config={"enable_external_access": False})


def run_query(db_path, sql, params=None, max_rows=500):
    con = connect(db_path)
    try:
        cursor = con.execute(sql, params or [])
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchmany(max_rows)
    finally:
        con.close()
    # -- DuckDB can return Decimal numbers, which do not turn into JSON numbers
    result = []
    for row in rows:
        values = [float(v) if isinstance(v, Decimal) else v for v in row]
        result.append(dict(zip(columns, values)))
    return result
