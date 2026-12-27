# -- start the MCP server over stdio
# -- role and user come from environment variables, never from the agent
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.service import make_session
from core.settings import ROOT, load_config, load_metrics, load_roles
from server.mcp_app import build_server

config = load_config()
session = make_session(
    user=os.environ.get("ANALYTICS_USER", "local_user"),
    # -- if no role is given, use the most limited one
    role_name=os.environ.get("ANALYTICS_ROLE", "marketing"),
    db_path=ROOT / config["database"],
    log_path=ROOT / config["audit_log"],
    metrics=load_metrics(),
    roles=load_roles(),
)
build_server(session).run("stdio")
