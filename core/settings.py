# -- load the yaml files
from pathlib import Path
import yaml

# -- the project folder (__file__ is Python's name for "this file")
ROOT = Path(__file__).resolve().parent.parent


def load_yaml(name):
    with open(ROOT / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_config():
    return load_yaml("config.yaml")


NEEDED_FIELDS = ["source", "sql", "description", "group_by", "allowed_filters",
                 "time_column", "synonyms", "owner", "notes"]


def check_metrics(metrics):
    # -- stop early if a metric definition is incomplete
    for name, metric in metrics.items():
        missing = [field for field in NEEDED_FIELDS if field not in metric]
        if missing:
            raise ValueError(f"metric {name} is missing: {missing}")
    return metrics


def load_metrics():
    return check_metrics(load_yaml("semantic/semantic_layer.yaml")["metrics"])


def load_roles():
    return load_yaml("semantic/roles.yaml")["roles"]
