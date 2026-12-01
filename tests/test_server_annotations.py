"""Tests for bq-mcp FastMCP server tool registration and safety annotations."""

from __future__ import annotations

import asyncio

from bq_mcp import server


def test_mcp_server_exposes_four_read_only_annotated_tools() -> None:
    tools = asyncio.run(server.mcp.list_tools())
    by_name = {t.name: t for t in tools}
    expected = {"dry_run", "get_table_metadata", "list_tables", "list_datasets"}
    assert set(by_name.keys()) == expected

    if server.READ_ONLY_ANNOTATIONS is not None:
        for name, tool in by_name.items():
            assert tool.annotations is not None, f"{name} missing MCP annotations"
            assert tool.annotations.readOnlyHint is True
            assert tool.annotations.destructiveHint is False
            assert tool.annotations.idempotentHint is True
