# Connect Claude Desktop to the server

1. Set up the project first (see the README).
2. In Claude Desktop, open Settings, then Developer, then Edit Config.
3. Add this, with your own full paths:

```json
{"mcpServers": {"governed-analytics": {
  "command": "C:\\path\\to\\governed-analytics-v2\\venv\\Scripts\\python.exe",
  "args": ["C:\\path\\to\\governed-analytics-v2\\server\\run_server.py"],
  "env": {"ANALYTICS_ROLE": "electronics_manager", "ANALYTICS_USER": "amit"}
}}}
```

4. Restart Claude Desktop and ask: "What was revenue by category in 2024?"

The role comes from this file. The agent cannot change it. With no role set, the server uses `marketing`, the most limited one.

## What was tested
- Tested: an in-program MCP client listing and calling the three tools (`tests/test_governance.py`).
- **Not tested:** Claude Desktop or any other outside client. Update this line after you try it.
