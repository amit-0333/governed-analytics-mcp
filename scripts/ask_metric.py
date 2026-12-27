# -- try the governed layer by hand, no LLM needed
# -- usage: python -m scripts.ask_metric ROLE METRIC [group_by]
import json
import sys

from core.service import make_session, query_metric
from core.settings import ROOT, load_config, load_metrics, load_roles

if len(sys.argv) < 3:
    raise SystemExit("usage: python -m scripts.ask_metric ROLE METRIC [group_by]")

config = load_config()
session = make_session("manual", sys.argv[1], ROOT / config["database"], ROOT / config["audit_log"],
                       load_metrics(), load_roles())
result = query_metric(session, sys.argv[2], group_by=sys.argv[3:])
print(json.dumps(result, indent=2, default=str))
