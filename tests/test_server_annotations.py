"""Tests for bq-mcp MCP server tool registration and safety annotations."""

from __future__ import annotations

import asyncio
import inspect

from bq_mcp import server


def _ann(annotations, snake: str, camel: str):
    return getattr(annotations, snake) if hasattr(annotations, snake) else getattr(annotations, camel)


def test_mcp_server_exposes_four_read_only_annotated_tools() -> None:
    res = server.mcp.list_tools()
    resolved = asyncio.run(res) if inspect.isawaitable(res) else res
    tools = resolved.tools if hasattr(resolved, "tools") else resolved
    by_name = {t.name: t for t in tools}
    expected = {"dry_run", "get_table_metadata", "list_tables", "list_datasets"}
    assert set(by_name.keys()) == expected

    if server.READ_ONLY_ANNOTATIONS is not None:
        for name, tool in by_name.items():
            assert tool.annotations is not None, f"{name} missing MCP annotations"
            assert _ann(tool.annotations, "read_only_hint", "readOnlyHint") is True
            assert _ann(tool.annotations, "destructive_hint", "destructiveHint") is False
            assert _ann(tool.annotations, "idempotent_hint", "idempotentHint") is True
