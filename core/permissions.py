# -- role checks. every rule about "who sees what" lives here


def get_role(roles, role_name):
    if role_name not in roles:
        raise PermissionError(f"unknown role: {role_name}")
    return roles[role_name]


def can_use_metric(role, metric_name):
    return role["metrics"] == "all" or metric_name in role["metrics"]


def check_request(role, metric_name, group_by, filters):
    # -- stop the request before any SQL is built
    if not can_use_metric(role, metric_name):
        raise PermissionError(f"your role cannot use the metric {metric_name}")

    for column in list(group_by) + list(filters):
        if column in role["blocked_group_by"]:
            raise PermissionError(f"your role cannot use the column {column}")

    if role["categories"] != "all" and "category" in filters:
        allowed = [c.lower() for c in role["categories"]]
        for value in filters["category"]:
            if value.lower() not in allowed:
                raise PermissionError(f"your role cannot see category {value}")


def forced_categories(role):
    # -- this list is always added to the SQL, whatever the agent asks
    if role["categories"] == "all":
        return []
    return role["categories"]
