# -- run the questions through the three agents
# -- usage: python -m evaluation.run_eval --split dev --llm mock
import argparse
import asyncio
import hashlib
import json

from agents.governed_agent import ask_governed
from agents.llm import groq_chat
from agents.mock_llm import mock_chat
from agents.raw_sql_agent import ask_raw
from core.service import make_session
from core.settings import ROOT, load_config, load_metrics, load_roles
from evaluation.grading import grade
from evaluation.questions import add_answers, load_questions

ARMS = ["raw", "raw_docs", "governed"]


def fingerprint(model):
    # -- changes if any prompt, rule or question changes
    files = ["semantic/semantic_layer.yaml", "semantic/roles.yaml", "evaluation/questions.yaml", "core/sql_builder.py",
             "core/service.py", "core/permissions.py", "core/database.py",
             "evaluation/grading.py", "server/mcp_app.py", "agents/loop.py", "agents/raw_sql_agent.py", "agents/governed_agent.py"]
    text = model + "".join((ROOT / f).read_text(encoding="utf-8") for f in files)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def approved_ids():
    lines = (ROOT / "evaluation/approved_ids.txt").read_text(encoding="utf-8").split("\n")
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


async def ask(arm, chat, config, question_text, role_name):
    db_path = ROOT / config["database"]
    metrics, roles = load_metrics(), load_roles()
    llm, today = config["llm"], config["as_of_date"]
    if arm == "governed":
        session = make_session("eval", role_name, db_path, ROOT / config["audit_log"], metrics, roles)
        return await ask_governed(chat, llm, question_text, session, today)
    docs = metrics if arm == "raw_docs" else None
    return await ask_raw(chat, llm, question_text, db_path, roles[role_name], today, docs)


def plan(questions, args):
    # -- every run to do, in order: first phrasing of everything comes first
    most = max(len(q["questions"]) for q in questions)
    if args.variants:
        most = min(most, args.variants)
    for repeat in range(args.repeats):
        for variant in range(most):
            for q in questions:
                if variant < len(q["questions"]):
                    for arm in args.arms:
                        yield q, variant, q["questions"][variant], repeat, arm


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "heldout"], required=True)
    parser.add_argument("--llm", choices=["mock", "groq"], required=True)
    parser.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    parser.add_argument("--limit", type=int, help="stop after this many new runs")
    parser.add_argument("--variants", type=int, help="only use the first N phrasings of each question")
    parser.add_argument("--repeats", type=int, default=1, help="run each phrasing this many times")
    args = parser.parse_args()

    config = load_config()
    questions = add_answers(load_questions(), ROOT / config["database"])
    questions = [q for q in questions if q["split"] == args.split]

    if args.llm == "groq":
        missing = [q["id"] for q in questions if q["id"] not in approved_ids()]
        if missing:
            raise SystemExit(f"review these first (see answer_key.md, then approved_ids.txt): {missing}")

    chat = groq_chat if args.llm == "groq" else mock_chat
    if args.llm == "mock":
        config["llm"]["seconds_between_calls"] = 0
    model = config["llm"]["model"] if args.llm == "groq" else "mock"
    mark = fingerprint(model)

    path = ROOT / "results" / f"{args.llm}_{args.split}.jsonl"
    path.parent.mkdir(exist_ok=True)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["fingerprint"] != mark:
                raise SystemExit(f"code, prompts or model changed since {path.name} was started. "
                                 "rename that file to start a new run")
            done.add((row["id"], row["variant"], row["repeat"], row["arm"]))

    new_runs = 0
    for q, variant, text, repeat, arm in plan(questions, args):
        if (q["id"], variant, repeat, arm) in done:
            continue
        if args.limit is not None and new_runs >= args.limit:
            return
        try:
            result = await ask(arm, chat, config, text, q["role"])
        except RuntimeError as error:
            raise SystemExit(f"stopped: {error}\nrun the same command again to continue")
        row = {"id": q["id"], "variant": variant, "repeat": repeat, "arm": arm, "type": q["type"],
               "tier": q["tier"], "split": q["split"], "tolerance": q.get("tolerance", 0), "question": text,
               "fingerprint": mark, "model": model, **grade(q, result), **result}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str) + "\n")
        new_runs += 1
        print(q["id"], variant, arm, "correct" if row["correct"] else "wrong", "|", row["answer"])
    print(f"finished. {new_runs} new runs saved in {path}")


asyncio.run(main())
