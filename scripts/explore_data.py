# -- explore the 6 CSVs: schema, sample rows, data-quality checks
# -- usage: python -m scripts.explore_data path/to/csv_folder
import sys
import duckdb

data_folder = sys.argv[1] if len(sys.argv) > 1 else "data"
c = duckdb.connect()
tables = ["users", "products", "orders", "order_items", "events", "reviews"]

# -- load each CSV into a DuckDB table
for t in tables:
    c.execute(f"create table {t} as select * from read_csv_auto('{data_folder}/{t}.csv', sample_size=-1)")

# -- schema, stats and samples for each table
for t in tables:
    n = c.execute(f"select count(*) from {t}").fetchone()[0]
    cols = c.execute(f"describe {t}").fetchall()
    print("=====", t, n)
    for r in cols: 
        col = r[0]
        nulls, d, lo, hi = c.execute(f'select count(*)-count("{col}"), count(distinct "{col}"), min("{col}"), max("{col}") from {t}').fetchone()
        print(f"  {col} | {r[1]} | nulls={nulls} distinct={d} min={lo} max={hi}")
        if d <= 20: print("     values:", c.execute(f'select "{col}", count(*) from {t} group by 1 order by 2 desc').fetchall())
    for row in c.execute(f"select * from {t} using sample reservoir(3 rows) repeatable (1)").fetchall(): print("  ", row)
    full = c.execute(f"select count(*) from (select distinct * from {t})").fetchone()[0]
    print("  exact duplicate rows:", n-full)

# -- print one check result
def q(title, sql):
    print("##", title, "->", c.execute(sql).fetchall())

# -- orphan ids
for child, col, parent in [("orders","user_id","users"),("order_items","order_id","orders"),("order_items","product_id","products"),("order_items","user_id","users"),("events","user_id","users"),("events","product_id","products"),("reviews","order_id","orders"),("reviews","product_id","products"),("reviews","user_id","users")]:
    q(f"orphan {child}.{col}", f"select count(*) from {child} a anti join {parent} b using({col})")
q("orders without items", "select count(*) from orders anti join order_items using(order_id)")
# -- money
q("item_total != qty*price", "select count(*) from order_items where abs(item_total-quantity*item_price)>0.005")
q("item_price != product price", "select count(*) from order_items i join products p using(product_id) where abs(i.item_price-p.price)>0.005")
q("total_amount != sum(items)", "select count(*), max(abs(total_amount-s)) from orders join (select order_id, sum(item_total) s from order_items group by 1) using(order_id) where abs(total_amount-s)>0.011")
q("item user != order user", "select count(*) from order_items i join orders o using(order_id) where i.user_id<>o.user_id")
q("fanout: correct vs joined sum(total_amount)", "select round((select sum(total_amount) from orders),2), round((select sum(o.total_amount) from orders o join order_items i using(order_id)),2)")
q("sum item_total", "select round(sum(item_total),2) from order_items")
q("items per order", "select n,count(*) from (select order_id,count(*) n from order_items group by 1) group by 1 order by 1")
q("revenue by status", "select order_status,count(*),round(sum(total_amount),2) from orders group by 1 order by 1")
q("repeated product in one order (extra rows)", "select count(*)-count(distinct (order_id,product_id)) from order_items")
# -- duplicates beyond the id
q("duplicate event content", "select count(*)-count(distinct (user_id,product_id,event_type,event_timestamp)) from events")
q("duplicate order content", "select count(*)-count(distinct (user_id,order_date,total_amount)) from orders")
q("duplicate product names (extra)", "select count(*)-count(distinct product_name) from products")
q("duplicate name+brand+category (extra)", "select count(*)-count(distinct (product_name,brand,category)) from products")
q("duplicate emails", "select count(*)-count(distinct lower(email)) from users")
q("blank strings in review_text", "select count(*) from reviews where trim(review_text)=''")
# -- dates
q("orders before signup", "select count(*), count(distinct o.user_id) from orders o join users u using(user_id) where cast(order_date as date)<signup_date")
q("events before signup", "select count(*) from events e join users u using(user_id) where cast(event_timestamp as date)<signup_date")
q("reviews before signup", "select count(*) from reviews r join users u using(user_id) where cast(review_date as date)<signup_date")
q("reviews before order", "select count(*) from reviews r join orders o using(order_id) where review_date<order_date")
q("orders per month", "select strftime(order_date,'%Y-%m') m,count(*) from orders group by 1 order by 1")
# -- reviews consistency
q("review product not in that order", "select count(*) from reviews r anti join order_items i using(order_id,product_id)")
q("review user != order user", "select count(*) from reviews r join orders o using(order_id) where r.user_id<>o.user_id")
q("reviews by order status", "select order_status,count(*) from reviews join orders using(order_id) group by 1 order by 1")
q("extra reviews for same order+product", "select count(*)-count(distinct (order_id,product_id)) from reviews")
q("products.rating vs avg review: mean abs diff, corr", "select avg(abs(p.rating-a)), corr(p.rating,a) from products p join (select product_id,avg(rating) a from reviews group by 1) using(product_id)")
q("rating text mismatch: 'damaged' with 5 stars", "select count(*) from reviews where review_text='Item arrived damaged.' and rating=5")
# -- events vs orders
q("purchase events / order item rows / orders", "select (select count(*) from events where event_type='purchase'), (select count(*) from order_items), (select count(*) from orders)")
q("purchase events with same user+product in any order", "select count(*) from events e where event_type='purchase' and exists(select 1 from order_items i where i.user_id=e.user_id and i.product_id=e.product_id)")
q("... and within 1 day", "select count(*) from events e where event_type='purchase' and exists(select 1 from order_items i join orders o using(order_id) where i.user_id=e.user_id and i.product_id=e.product_id and abs(date_diff('second',o.order_date,e.event_timestamp))<=86400)")
q("order item rows with a purchase event same user+product", "select count(*) from order_items i where exists(select 1 from events e where event_type='purchase' and i.user_id=e.user_id and i.product_id=e.product_id)")
q("purchase events by year", "select year(event_timestamp),count(*) from events where event_type='purchase' group by 1 order by 1")
q("order items by year", "select year(order_date),count(*) from order_items join orders using(order_id) group by 1 order by 1")
