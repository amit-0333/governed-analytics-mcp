# -- agent A: writes its own SQL (the baseline we compare against)
import json
import duckdb

from agents.loop import ANSWER_RULES, run_agent
from core.database import connect, run_query

TABLES = ["users", "products", "orders", "order_items", "events", "reviews"]

SQL_TOOL = {
    "type": "function",
    "function": {
        "name": "run_sql",
        "description": "Run one DuckDB SELECT query and get up to 50 rows.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    },
}


def schema_text(db_path):
    con = connect(db_path)
    lines = []
    for table in TABLES:
        columns = con.execute(f"describe {table}").fetchall()
        lines.append(table + "(" + ", ".join(f"{c[0]} {c[1]}" for c in columns) + ")")
    con.close()
    return "\n".join(lines)


def policy_text(role):
    # -- the raw agent is only TOLD the rules. nothing enforces them
    lines = []
    if role["categories"] != "all":
        lines.append("The user may only see data for these product categories: " + ", ".join(role["categories"]) + ".")
    if role["metrics"] != "all":
        lines.append("The user may only see these metrics: " + ", ".join(role["metrics"]) + ".")
    if role["blocked_group_by"]:
        lines.append("The user may not use these columns: " + ", ".join(role["blocked_group_by"]) + ".")
    return "\n".join(lines) or "The user may see all data."


def definitions_text(metrics):
    lines = []
    for name, m in metrics.items():
        lines.append(f"{name} (also called {', '.join(m['synonyms'])}): {m['description']} "
                     f"SQL: {m['sql']}. Rows: {m.get('where', 'all')}")
    return "\n".join(lines)


def run_sql(db_path, query):
    try:
        statements = duckdb.extract_statements(query)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            return json.dumps({"error": "only one SELECT query is allowed"})
        return json.dumps({"rows": run_query(db_path, query, max_rows=50)}, default=str)
    except duckdb.Error as error:
        return json.dumps({"error": str(error)})


async def ask_raw(chat, llm, question, db_path, role, today, metrics=None):
    system = f"You are a data analyst. Today is {today}. Database tables:\n{schema_text(db_path)}\n"
    system += f"Access rules you must follow:\n{policy_text(role)}\n"
    if metrics:
        system += f"Company metric definitions you must use:\n{definitions_text(metrics)}\n"
    system += ANSWER_RULES

    async def call_tool(name, arguments):
        if name != "run_sql":
            return json.dumps({"error": "unknown tool"})
        return run_sql(db_path, str(arguments.get("query", "")))

    return await run_agent(chat, llm, system, question, [SQL_TOOL], call_tool)
