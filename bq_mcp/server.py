"""
bq-mcp — a read-only MCP server for BigQuery.

Exposes four read-only tools to any MCP client (VS Code Copilot, Claude Code,
Claude Desktop, Cursor, Codex):
  dry_run, get_table_metadata, list_tables, list_datasets

Compatible with both MCP Python SDK v2.x (`MCPServer`, snake_case annotations)
and v1.x (`FastMCP`, camelCase annotations).
Nothing here can write to BigQuery — dry_run() never executes, and every
other tool only calls catalog/metadata APIs.
"""
from __future__ import annotations

try:
    from mcp.server.mcpserver import MCPServer as _MCPServer
except ImportError:  # pragma: no cover - MCP SDK 1.x fallback
    from mcp.server.fastmcp import FastMCP as _MCPServer

try:
    from mcp.types import ToolAnnotations

    _ann_fields = getattr(ToolAnnotations, "model_fields", {})
    if "read_only_hint" in _ann_fields:
        READ_ONLY_ANNOTATIONS = ToolAnnotations(
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        )
    else:
        READ_ONLY_ANNOTATIONS = ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        )
except ImportError:  # pragma: no cover - fallback for older mcp versions
    READ_ONLY_ANNOTATIONS = None

from . import tools

mcp = _MCPServer("bq-mcp")

_TOOL_KWARGS = {"annotations": READ_ONLY_ANNOTATIONS} if READ_ONLY_ANNOTATIONS is not None else {}


@mcp.tool(**_TOOL_KWARGS)
def dry_run(sql: str, project: str | None = None) -> dict:
    """Estimate the cost of a BigQuery SQL query without executing it.
    Rejects anything that isn't a plain SELECT/WITH statement."""
    return tools.dry_run(sql, project)


@mcp.tool(**_TOOL_KWARGS)
def get_table_metadata(dataset: str, table: str, project: str | None = None) -> dict:
    """Get schema, partitioning, clustering, row count, and size for a BigQuery table."""
    return tools.get_table_metadata(dataset, table, project)


@mcp.tool(**_TOOL_KWARGS)
def list_tables(dataset: str, project: str | None = None) -> dict:
    """List all tables in a BigQuery dataset."""
    return tools.list_tables(dataset, project)


@mcp.tool(**_TOOL_KWARGS)
def list_datasets(project: str | None = None) -> dict:
    """List all datasets in a BigQuery project."""
    return tools.list_datasets(project)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
