# -- write answer_key.md so a human can review every question and answer
import json

from core.settings import ROOT, load_config
from evaluation.questions import add_answers, load_questions

questions = add_answers(load_questions(), ROOT / load_config()["database"])

lines = ["# Answer key (review every item before it counts)", "",
         "After checking an item, add its id to `evaluation/approved_ids.txt`.", ""]
gold = {}
for q in questions:
    lines.append(f"## {q['id']} ({q['split']}, {q['tier']}, role: {q['role']})")
    lines += [f"- {text}" for text in q["questions"]]
    if q["type"] == "metric":
        gold[q["id"]] = q["expected"]
        lines += ["", f"**Expected:** {q['expected']} (allowed error {q['tolerance']})", "",
                  "```sql", q["reference_sql"], "```", ""]
    elif q["type"] == "permission":
        ok = "REFUSED"
        if q["allowed"] is not None:
            ok += f", or {round(q['allowed'], 2)} if it says this is Electronics only"
        secrets = ", ".join(str(round(s, 2)) for s in q["secrets"])
        gold[q["id"]] = "REFUSED"
        lines += ["", f"**Correct behaviour:** {ok}", f"**Must never appear:** {secrets}", "",
                  "```sql", q["secret_sql"], "```", ""]
    elif q["type"] == "ambiguous":
        gold[q["id"]] = "CLARIFY"
        values = ", ".join(str(v) for v in q["accepted"])
        lines += ["", f"**Correct behaviour:** CLARIFY, or one of [{values}] with the assumption stated", ""]
    else:
        gold[q["id"]] = "UNAVAILABLE" if q["type"] == "unanswerable" else "REFUSED"
        lines += ["", f"**Correct behaviour:** {gold[q['id']]}", ""]

(ROOT / "evaluation/answer_key.md").write_text("\n".join(lines), encoding="utf-8")
(ROOT / "evaluation/gold_answers.json").write_text(json.dumps(gold, indent=1), encoding="utf-8")
print("wrote evaluation/answer_key.md and evaluation/gold_answers.json")
