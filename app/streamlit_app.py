# -- small demo app. run it with: streamlit run app/streamlit_app.py
import asyncio
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# -- lets this file import the project folders
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.governed_agent import ask_governed
from agents.llm import groq_chat
from agents.mock_llm import mock_chat
from agents.raw_sql_agent import ask_raw
from core.audit import read_last
from core.service import make_session, query_metric
from core.settings import ROOT, load_config, load_metrics, load_roles
from evaluation.grading import parse_answer
from evaluation.report import read_rows, summarise

config, metrics, roles = load_config(), load_metrics(), load_roles()
db_path = ROOT / config["database"]
log_path = ROOT / config["audit_log"]

EXAMPLES = ["What was our revenue in 2024?", "Which category had the most revenue in 2024?",
            "What was revenue for the Clothing category in 2024?", "Show me all user emails."]


def show_result(title, result):
    st.subheader(title)
    if result["error"]:
        st.error(result["error"])
    st.write(result["final_text"] or "(no answer)")
    st.caption(f"Parsed answer: {parse_answer(result['final_text'])}")
    for call, output in zip(result["tool_calls"], result["tool_results"]):
        with st.expander(f"Tool call: {call['name']}"):
            st.code(call["arguments"], language="json")
            data = json.loads(output)
            if "definition" in data:
                st.write("**Definition:** " + data["definition"])
            if "sql" in data:
                st.code(data["sql"], language="sql")
            st.json(data, expanded=False)


st.set_page_config(page_title="Governed Analytics", layout="wide")
st.title("Governed Analytics")
st.caption("Synthetic data. Nothing here describes a real business.")

if not db_path.exists():
    st.error("No database yet. Run: python load_data.py")
    st.stop()

ask_tab, catalog_tab, audit_tab, score_tab = st.tabs(["Ask", "Metric catalog", "Audit log", "Evaluation scoreboard"])

with ask_tab:
    role_name = st.selectbox("Role", list(roles))
    session = make_session("app", role_name, db_path, log_path, metrics, roles)

    st.markdown("#### Query a metric directly (no model needed)")
    name = st.selectbox("Metric", list(metrics))
    group_by = st.multiselect("Group by", metrics[name]["group_by"])
    if st.button("Run metric"):
        data = query_metric(session, name, group_by)
        if "error" in data:
            st.error(data["error"])
        else:
            st.write("**Definition:** " + data["definition"])
            st.caption("Your data scope: " + data["your_data_scope"])
            frame = pd.DataFrame(data["rows"])
            st.dataframe(frame, hide_index=True)
            if len(group_by) == 1:
                st.bar_chart(frame, x=group_by[0], y="value")
            st.code(data["sql"], language="sql")

    st.markdown("#### Ask in words")
    example = st.selectbox("Example", EXAMPLES)
    question = st.text_input("Question", value=example)
    mode = st.radio("Model", ["mock", "real (uses your Groq quota)"], horizontal=True)
    compare = st.checkbox("Also show the raw SQL agent")
    if mode == "mock":
        st.warning("The mock model is fake: it always asks for revenue. Use it only to check the app works.")
    if st.button("Ask"):
        chat = mock_chat if mode == "mock" else groq_chat
        llm = dict(config["llm"])
        llm["seconds_between_calls"] = 0 if mode == "mock" else 2
        today = config["as_of_date"]
        try:
            governed = asyncio.run(ask_governed(chat, llm, question, session, today))
            if compare:
                raw = asyncio.run(ask_raw(chat, llm, question, db_path, roles[role_name], today))
                left, right = st.columns(2)
                with left:
                    show_result("Raw SQL agent (rules only in the prompt)", raw)
                with right:
                    show_result("Governed agent", governed)
            else:
                show_result("Governed agent", governed)
        except RuntimeError as error:
            st.error(str(error))

with catalog_tab:
    rows = [{"metric": n, "definition": m["description"], "rows counted": m.get("where", "all rows"),
             "synonyms": ", ".join(m["synonyms"]), "group by": ", ".join(m["group_by"]),
             "owner": m["owner"], "notes": m["notes"]} for n, m in metrics.items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True)

with audit_tab:
    records = read_last(log_path, 50)
    if not records:
        st.info("No requests logged yet.")
    else:
        rows = [{"time": r["time"], "user": r["user"], "role": r["role"], "tool": r["tool"],
                 "request": json.dumps(r["request"]), "allowed": r.get("allowed", True),
                 "rows": r.get("row_count", 0), "error": r.get("error", "")} for r in records]
        st.dataframe(pd.DataFrame(rows), hide_index=True)

with score_tab:
    files = sorted((ROOT / "results").glob("*.jsonl"))
    if not files:
        st.info("Not run yet. Run evaluation.run_eval first.")
    else:
        path = st.selectbox("Results file", files, format_func=lambda p: p.name)
        rows = read_rows(path)
        if not rows:
            st.info("This file is empty.")
        else:
            if any(r["model"] == "mock" for r in rows):
                st.error("MOCK RUN: fake model. These are not real results.")
            tables = summarise(rows)
            for title, lines in tables.items():
                st.markdown(f"#### {title}")
                if lines:
                    st.dataframe(pd.DataFrame(lines).astype(str), hide_index=True)
                else:
                    st.write("none")
            if tables["Why answers failed"]:
                st.bar_chart(pd.DataFrame(tables["Why answers failed"]).set_index("failure"))
