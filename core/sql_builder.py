# -- turn a metric request into SQL
# -- column names come from a fixed list, values go in as ? parameters
from datetime import date

# -- base queries. one row per order item, event or review, so nothing is counted twice
SOURCES = {
    "sales": """
        select i.order_id, o.user_id, cast(o.order_date as date) as metric_date,
               o.order_status, p.category, p.brand, u.gender, i.quantity, i.item_total
        from order_items i
        join orders o on o.order_id = i.order_id
        join products p on p.product_id = i.product_id
        join users u on u.user_id = o.user_id
    """,
    "activity": """
        select e.event_type, cast(e.event_timestamp as date) as metric_date,
               p.category, p.brand, u.gender
        from events e
        join products p on p.product_id = e.product_id
        join users u on u.user_id = e.user_id
    """,
    "feedback": """
        select r.rating, cast(r.review_date as date) as metric_date,
               p.category, p.brand, u.gender
        from reviews r
        join products p on p.product_id = r.product_id
        join users u on u.user_id = r.user_id
    """,
}

# -- how each group-by name is written in SQL
COLUMNS = {
    "category": "category",
    "brand": "brand",
    "gender": "gender",
    "order_status": "order_status",
    "month": "strftime(metric_date, '%Y-%m')",
    "year": "year(metric_date)",
}


def question_marks(values):
    return ", ".join("?" for _ in values)


def build_sql(metric, group_by, filters, date_range, forced_categories):
    # -- check every column name against the metric's allowed list
    for column in group_by:
        if column not in metric["group_by"]:
            raise ValueError(f"group_by not allowed for this metric: {column}")
    for column in filters:
        if column not in metric["allowed_filters"]:
            raise ValueError(f"filter not allowed for this metric: {column}")

    where = []
    params = []

    if metric.get("where"):
        where.append(metric["where"])

    # -- the role's row limit
    if forced_categories:
        where.append(f"category in ({question_marks(forced_categories)})")
        params += forced_categories

    # -- the agent's filters (AND, so they can only make the result smaller)
    for column, values in filters.items():
        if not values:
            raise ValueError(f"filter on {column} has no values")
        marks = ", ".join("lower(?)" for _ in values)
        where.append(f"lower(cast({COLUMNS[column]} as varchar)) in ({marks})")
        params += values

    for key, operator in [("start", ">="), ("end", "<=")]:
        if date_range.get(key):
            where.append(f"metric_date {operator} ?")
            params.append(date.fromisoformat(date_range[key]))

    if set(date_range) - {"start", "end"}:
        raise ValueError("date_range only accepts 'start' and 'end' (YYYY-MM-DD)")

    select = [f"{COLUMNS[c]} as {c}" for c in group_by]
    select.append(f"{metric['sql']} as value")

    sql = f"with base as ({SOURCES[metric['source']]})\n"
    sql += "select " + ", ".join(select) + "\nfrom base"
    if where:
        sql += "\nwhere " + " and ".join(where)
    if group_by:
        sql += "\ngroup by " + ", ".join(COLUMNS[c] for c in group_by)
        # -- time goes oldest first, other groups go biggest first
        if group_by[0] in ("month", "year"):
            sql += "\norder by " + ", ".join(group_by)
        else:
            sql += "\norder by value desc"
    return sql, params
