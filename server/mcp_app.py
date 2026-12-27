# -- thin MCP wrapper around core/service.py
from typing import Any
from mcp.server import MCPServer

from core import service


def build_server(session):
    server = MCPServer("governed-analytics")

    # -- the function name, types and docstring become the tool the agent sees
    def list_metrics() -> dict[str, Any]:
        """List the business metrics you are allowed to use."""
        return service.list_metrics(session)

    def describe_metric(metric: str) -> dict[str, Any]:
        """Show one metric's definition and allowed group_by columns."""
        return service.describe_metric(session, metric)

    def query_metric(
        metric: str,
        group_by: list[str] | str | None = None,
        filters: dict[str, Any] | None = None,
        date_range: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Get a metric's value.
        group_by: list of columns. filters: {column: value or list of values}.
        Columns: category, brand, gender, order_status, month (YYYY-MM), year.
        date_range: {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}, both inclusive. Omit for all time."""
        return service.query_metric(session, metric, group_by, filters, date_range)

    for tool in (list_metrics, describe_metric, query_metric):
        server.add_tool(tool)
    return server
