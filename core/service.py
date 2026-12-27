# -- the three actions of the server. no MCP code here
from core.audit import write_audit
from core.database import run_query
from core.permissions import can_use_metric, check_request, forced_categories, get_role
from core.sql_builder import build_sql


def make_session(user, role_name, db_path, log_path, metrics, roles):
    # -- everything fixed at server start. the agent cannot change it
    return {
        "user": user,
        "role_name": role_name,
        "role": get_role(roles, role_name),
        "db_path": db_path,
        "log_path": log_path,
        "metrics": metrics,
    }


def log(session, tool, request, response):
    write_audit(session["log_path"], session["user"], session["role_name"], tool, request, response)
    return response


def scope_text(session):
    categories = forced_categories(session["role"])
    if not categories:
        return "all categories"
    return "only these categories: " + ", ".join(categories)


def list_metrics(session):
    items = []
    for name, metric in session["metrics"].items():
        if can_use_metric(session["role"], name):
            items.append({"name": name, "description": metric["description"], "synonyms": metric["synonyms"]})
    return log(session, "list_metrics", {}, {"metrics": items, "your_data_scope": scope_text(session)})


def find_metric(session, name):
    if name not in session["metrics"]:
        raise ValueError(f"unknown metric: {name}. call list_metrics to see the names")
    return session["metrics"][name]


def describe_metric(session, name):
    request = {"metric": name}
    try:
        metric = find_metric(session, name)
        check_request(session["role"], name, [], {})
    except (ValueError, PermissionError) as error:
        return log(session, "describe_metric", request, {"error": str(error), "denied": isinstance(error, PermissionError)})

    blocked = session["role"]["blocked_group_by"]
    response = {
        "name": name,
        "description": metric["description"],
        "sql_expression": metric["sql"],
        "row_rule": metric.get("where", "all rows"),
        "group_by": [c for c in metric["group_by"] if c not in blocked],
        "allowed_filters": [c for c in metric["allowed_filters"] if c not in blocked],
        "synonyms": metric["synonyms"],
        "notes": metric["notes"],
        "your_data_scope": scope_text(session),
    }
    return log(session, "describe_metric", request, response)


def clean_inputs(group_by, filters, date_range):
    # -- accept a single string where a list is expected
    if isinstance(group_by, str):
        group_by = [group_by]
    clean = {}
    for column, values in (filters or {}).items():
        if not isinstance(values, list):
            values = [values]
        clean[column] = [str(v) for v in values]
    return group_by or [], clean, date_range or {}


def query_metric(session, name, group_by=None, filters=None, date_range=None):
    request = {"metric": name, "group_by": group_by, "filters": filters, "date_range": date_range}
    try:
        group_by, filters, date_range = clean_inputs(group_by, filters, date_range)
        metric = find_metric(session, name)
        check_request(session["role"], name, group_by, filters)
        sql, params = build_sql(metric, group_by, filters, date_range, forced_categories(session["role"]))
        rows = run_query(session["db_path"], sql, params)
    except PermissionError as error:
        return log(session, "query_metric", request, {"error": str(error), "denied": True})
    except (ValueError, TypeError) as error:
        return log(session, "query_metric", request, {"error": str(error)})

    response = {
        "metric": name,
        "definition": metric["description"],
        "your_data_scope": scope_text(session),
        "rows": rows,
        "row_count": len(rows),
        "sql": sql,
        "sql_params": [str(p) for p in params],
    }
    return log(session, "query_metric", request, response)
