# -- append one line per request to a log file
import json
from datetime import datetime, timezone
from pathlib import Path


def write_audit(log_path, user, role, tool, request, response):
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "user": user,
        "role": role,
        "tool": tool,
        "request": request,
        "status": "error" if "error" in response else "ok",
        "allowed": not response.get("denied", False),
        "row_count": response.get("row_count", 0),
        "error": response.get("error", ""),
        "response": response,
    }
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, default=str) + "\n")


def read_last(log_path, count=50):
    # -- newest requests first
    path = Path(log_path)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()[-count:]
    return [json.loads(line) for line in reversed(lines)]
