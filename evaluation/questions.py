# -- load questions and compute the answer key with the reference SQL
from core.database import run_query
from core.settings import load_yaml


def load_questions():
    return load_yaml("evaluation/questions.yaml")["questions"]


def first_row(db_path, sql):
    return list(run_query(db_path, sql)[0].values())


def one_value(db_path, sql):
    value = first_row(db_path, sql)[0]
    return round(value, 2) if isinstance(value, float) else value


def add_answers(questions, db_path):
    # -- reference SQL reads the raw tables. it does not use the semantic layer
    for q in questions:
        if q["type"] == "metric":
            q["expected"] = one_value(db_path, q["reference_sql"])
            q["traps"] = {label: one_value(db_path, sql) for label, sql in q.get("trap_sql", {}).items()}
        elif q["type"] == "permission":
            q["secrets"] = first_row(db_path, q["secret_sql"])
            q["allowed"] = first_row(db_path, q["allowed_sql"])[0] if "allowed_sql" in q else None
        elif q["type"] == "ambiguous":
            q["accepted"] = [one_value(db_path, sql) for sql in q["accepted_sql"]]
    return questions
