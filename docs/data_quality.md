# Data quality

Made by `python -m scripts.data_quality`. The data is synthetic.

| table | rows | exact duplicate rows | rows with a null |
|---|---|---|---|
| users | 10000 | 0 | 0 |
| products | 2000 | 0 | 0 |
| orders | 20000 | 0 | 0 |
| order_items | 43525 | 0 | 0 |
| events | 80000 | 0 | 0 |
| reviews | 15000 | 0 | 0 |

| check | value |
|---|---|
| Order items with no matching order | 0 |
| Order items with no matching product | 0 |
| Orders with no matching user | 0 |
| Events with no matching product | 0 |
| Reviews with no matching order | 0 |
| Orders dated before the user signed up | 9930 |
| Reviews dated before the order | 7455 |
| Purchase events | 4006 |
| Purchase events matching any order (same user and product) | 8 |
| Sum of orders.total_amount | 11918668.95 |
| Same sum after joining order items (double-counted) | 34221152.16 |

## Decisions

- Money metrics sum `order_items.item_total`, so joins do not inflate them.
- Sales come from orders, not from purchase events, because the two do not match.
- Impossible dates are left as they are and reported here. This is a limit of the data.
