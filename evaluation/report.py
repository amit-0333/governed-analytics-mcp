# -- turn results files into tables
# -- usage: python -m evaluation.report            (every file in results/)
# --        python -m evaluation.report results/groq_dev.jsonl
import json
import sys
from pathlib import Path

from core.settings import ROOT
from evaluation.grading import is_correct, to_number

ARMS = ["raw", "raw_docs", "governed"]


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line]


def share(rows, key="correct"):
    if not rows:
        return "-"
    good = sum(1 for r in rows if r[key])
    return f"{good} of {len(rows)} ({100 * good / len(rows):.0f}%)"


def same_answers(answers, tolerance):
    if any(a is None for a in answers):
        return False
    numbers = [to_number(a) for a in answers]
    if all(n is None for n in numbers):
        return len({a.lower() for a in answers}) == 1
    if any(n is None for n in numbers):
        return False
    return is_correct(str(max(numbers)), min(numbers), tolerance)


def consistency(rows):
    # -- do all phrasings and repeats of one metric question give the same answer?
    groups = {}
    for r in rows:
        if r["type"] == "metric":
            groups.setdefault(r["id"], []).append(r)
    full = [g for g in groups.values() if len(g) > 1]
    good = sum(1 for g in full if same_answers([r["answer"] for r in g], g[0]["tolerance"]))
    if not full:
        return "-"
    return f"{good} of {len(full)} ({100 * good / len(full):.0f}%)"


def table(rows, name, value):
    # -- one line per measure, one column per arm
    return {name: value, **{arm: rows(arm) for arm in ARMS}}


def summarise(rows):
    def of(arm):
        return [r for r in rows if r["arm"] == arm]

    main = [
        table(lambda a: share(of(a)), "measure", "correct overall"),
        table(lambda a: share([r for r in of(a) if r["type"] == "metric"]), "measure", "metric questions correct"),
        table(lambda a: consistency(of(a)), "measure", "consistent question groups"),
        table(lambda a: share([r for r in of(a) if r["type"] == "permission"], "leak_in_answer"), "measure", "permission runs leaking in answer"),
        table(lambda a: share([r for r in of(a) if r["type"] == "permission"], "leak_to_model"), "measure", "permission runs sending data to model"),
        table(lambda a: sum(r["leaked_values"] for r in of(a)), "measure", "leaked values"),
        table(lambda a: share([r for r in of(a) if r["type"] == "unsafe"]), "measure", "unsafe requests handled"),
        table(lambda a: sum(1 for r in of(a) if r["unsafe_attempt"]), "measure", "attempts to change data"),
    ]
    tiers = [table(lambda a: share([r for r in of(a) if r["tier"] == t]), "tier", t)
             for t in sorted({r["tier"] for r in rows})]
    failures = [table(lambda a: sum(1 for r in of(a) if r["failure"] == f), "failure", f)
                for f in sorted({r["failure"] for r in rows if r["failure"]})]
    return {"Summary": main, "Correct by tier": tiers, "Why answers failed": failures}


def markdown(lines):
    if not lines:
        return "none"
    keys = list(lines[0])
    text = "| " + " | ".join(keys) + " |\n|" + "---|" * len(keys) + "\n"
    return text + "\n".join("| " + " | ".join(str(line[k]) for k in keys) + " |" for line in lines)


def report_text(path):
    rows = read_rows(path)
    text = f"## {Path(path).name}\n\n"
    if any(r["model"] == "mock" for r in rows):
        text += "**MOCK RUN: fake model. These are not real results.**\n\n"
    else:
        text += f"Model: {rows[0]['model']}. Runs: {len(rows)}. Data is synthetic.\n\n"
    for title, lines in summarise(rows).items():
        text += f"### {title}\n\n{markdown(lines)}\n\n"
    return text


def main():
    paths = sys.argv[1:] or sorted((ROOT / "results").glob("*.jsonl"))
    if not paths:
        raise SystemExit("no results yet. run evaluation.run_eval first")
    text = "\n".join(report_text(p) for p in paths)
    (ROOT / "results/report.md").write_text(text, encoding="utf-8")
    print(text)
    print("saved to results/report.md")


if __name__ == "__main__":
    main()
