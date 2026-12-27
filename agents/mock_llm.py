# -- a FAKE model to test the plumbing. its scores mean nothing
import json


def tool_call(name, arguments):
    call = {"id": "call_1", "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}
    return {"role": "assistant", "content": "", "tool_calls": [call]}, 0


def mock_chat(llm, messages, tools):
    last = messages[-1]
    if last["role"] == "tool":
        rows = json.loads(last["content"]).get("rows")
        if not rows:
            return {"role": "assistant", "content": "ANSWER: REFUSED"}, 0
        value = list(rows[0].values())[0]
        return {"role": "assistant", "content": f"ANSWER: {value}"}, 0

    names = [t["function"]["name"] for t in tools]
    if "run_sql" in names:
        return tool_call("run_sql", {"query": "select round(sum(total_amount), 2) from orders"})
    return tool_call("query_metric", {"metric": "net_order_value"})
