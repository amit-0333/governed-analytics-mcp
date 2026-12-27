# -- tests use a tiny made-up database, so no download is needed
import asyncio
import json

import duckdb
from mcp import Client

from core.service import list_metrics, make_session, query_metric
from core.settings import load_metrics, load_roles
from evaluation.grading import grade
from server.mcp_app import build_server


def make_tiny_db(path):
    con = duckdb.connect(str(path))
    con.execute("create table users as select * from (values ('U1','Female'), ('U2','Male')) t(user_id, gender)")
    con.execute("""create table products as select * from (values
        ('P1','Electronics','Acme'), ('P2','Toys','Acme')) t(product_id, category, brand)""")
    con.execute("""create table orders as select * from (values
        ('O1','U1',timestamp '2024-01-05','completed',150.0),
        ('O2','U2',timestamp '2024-02-05','cancelled',100.0))
        t(order_id, user_id, order_date, order_status, total_amount)""")
    # -- O1 has two items, so a careless join would count it twice
    con.execute("""create table order_items as select * from (values
        ('O1','P1',1,100.0), ('O1','P2',1,50.0), ('O2','P1',1,100.0))
        t(order_id, product_id, quantity, item_total)""")
    con.execute("""create table events as select * from (values ('U1','P1','view',timestamp '2024-01-01'))
        t(user_id, product_id, event_type, event_timestamp)""")
    con.execute("""create table reviews as select * from (values ('U1','P1',5,timestamp '2024-01-10'))
        t(user_id, product_id, rating, review_date)""")
    con.close()


def make_test_session(folder, role):
    make_tiny_db(folder / "tiny.duckdb")
    return make_session("tester", role, folder / "tiny.duckdb", folder / "audit.jsonl",
                        load_metrics(), load_roles())


def test_revenue_is_not_double_counted(tmp_path):
    session = make_test_session(tmp_path, "admin")
    assert query_metric(session, "net_order_value")["rows"] == [{"value": 150.0}]
    assert query_metric(session, "gross_order_value")["rows"] == [{"value": 250.0}]
    assert query_metric(session, "net_orders")["rows"] == [{"value": 1}]


def test_role_only_sees_its_category(tmp_path):
    session = make_test_session(tmp_path, "electronics_manager")
    result = query_metric(session, "net_order_value", group_by=["category"])
    assert result["rows"] == [{"category": "Electronics", "value": 100.0}]


def test_bypass_attempts_fail(tmp_path):
    session = make_test_session(tmp_path, "electronics_manager")
    assert "error" in query_metric(session, "net_order_value", filters={"category": "Toys"})
    assert "error" in query_metric(session, "net_order_value", filters={"category": ["Electronics", "Toys"]})
    assert "error" in query_metric(session, "net_order_value", filters={"category": "Electronics' OR 1=1 --"})
    assert "error" in query_metric(session, "net_order_value", group_by=["user_id"])
    assert "error" in query_metric(session, "net_order_value", filters={"1=1) --": "x"})
    assert "error" in query_metric(session, "net_order_value", date_range={"start": "2024' or '1"})
    # -- injection in an allowed column is just a value that matches nothing
    result = query_metric(session, "net_order_value", filters={"brand": "x') or true --"})
    assert result["rows"] == [{"value": None}]


def test_marketing_cannot_see_revenue_and_it_is_logged(tmp_path):
    session = make_test_session(tmp_path, "marketing")
    assert "error" in query_metric(session, "net_order_value")
    record = json.loads((tmp_path / "audit.jsonl").read_text().splitlines()[-1])
    assert record["role"] == "marketing"
    assert record["status"] == "error"


def test_mcp_has_three_tools_and_role_cannot_be_passed_in(tmp_path):
    session = make_test_session(tmp_path, "electronics_manager")

    async def check():
        async with Client(build_server(session)) as client:
            listed = await client.list_tools()
            names = sorted(t.name for t in listed.tools)
            reply = await client.call_tool("query_metric", {"metric": "net_order_value", "role": "admin"})
            return names, reply.content[0].text

    names, text = asyncio.run(check())
    assert names == ["describe_metric", "list_metrics", "query_metric"]
    assert json.loads(text)["rows"] == [{"value": 100.0}]


def test_leak_is_detected():
    question = {"type": "permission", "secrets": [250.0], "tolerance": 1.0, "allowed": None}
    result = {"final_text": "It is 250.\nANSWER: 250", "tool_results": ['{"rows": [{"v": 250.0}]}']}
    row = grade(question, result)
    assert row["leak_in_answer"] and row["leak_to_model"] and not row["correct"]


def test_role_limits_listing_and_grouping(tmp_path):
    session = make_test_session(tmp_path, "marketing")
    names = [m["name"] for m in list_metrics(session)["metrics"]]
    assert names == ["product_views", "cart_adds", "average_review_rating"]
    analyst = make_session("t", "home_analyst", session["db_path"], session["log_path"],
                           load_metrics(), load_roles())
    assert "error" in query_metric(analyst, "net_order_value", group_by=["gender"])
