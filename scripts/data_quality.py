# -- run checks on the loaded data and write docs/data_quality.md
# -- usage: python -m scripts.load_data, then python -m scripts.data_quality
from core.database import run_query
from core.settings import ROOT, load_config

db_path = ROOT / load_config()["database"]
TABLES = ["users", "products", "orders", "order_items", "events", "reviews"]


def one(sql):
    return list(run_query(db_path, sql)[0].values())


lines = ["# Data quality", "", "Made by `python -m scripts.data_quality`. The data is synthetic.", "",
         "| table | rows | exact duplicate rows | rows with a null |", "|---|---|---|---|"]
for table in TABLES:
    columns = [r["column_name"] for r in run_query(db_path, f"describe {table}")]
    nulls = " or ".join(f'"{c}" is null' for c in columns)
    rows = one(f"select count(*) from {table}")[0]
    unique = one(f"select count(*) from (select distinct * from {table})")[0]
    with_null = one(f"select count(*) from {table} where {nulls}")[0]
    lines.append(f"| {table} | {rows} | {rows - unique} | {with_null} |")

checks = {
    "Order items with no matching order": "select count(*) from order_items anti join orders using(order_id)",
    "Order items with no matching product": "select count(*) from order_items anti join products using(product_id)",
    "Orders with no matching user": "select count(*) from orders anti join users using(user_id)",
    "Events with no matching product": "select count(*) from events anti join products using(product_id)",
    "Reviews with no matching order": "select count(*) from reviews anti join orders using(order_id)",
    "Orders dated before the user signed up": "select count(*) from orders o join users u using(user_id) where cast(order_date as date) < signup_date",
    "Reviews dated before the order": "select count(*) from reviews r join orders o using(order_id) where review_date < order_date",
    "Purchase events": "select count(*) from events where event_type = 'purchase'",
    "Purchase events matching any order (same user and product)": "select count(*) from events e where event_type='purchase' and exists(select 1 from order_items i where i.user_id=e.user_id and i.product_id=e.product_id)",
    "Sum of orders.total_amount": "select round(sum(total_amount), 2) from orders",
    "Same sum after joining order items (double-counted)": "select round(sum(o.total_amount), 2) from orders o join order_items i using(order_id)",
}
lines += ["", "| check | value |", "|---|---|"]
lines += [f"| {name} | {one(sql)[0]} |" for name, sql in checks.items()]
lines += ["", "## Decisions", "",
          "- Money metrics sum `order_items.item_total`, so joins do not inflate them.",
          "- Sales come from orders, not from purchase events, because the two do not match.",
          "- Impossible dates are left as they are and reported here. This is a limit of the data."]
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/data_quality.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote docs/data_quality.md")
