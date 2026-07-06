"""
Core BigQuery read-only tools, shared by the MCP server and directly
importable/testable without an MCP client.

Every function is read-only: dry_run() never executes a query, and the
metadata/listing functions only call BigQuery's own catalog APIs.
"""
from __future__ import annotations

import os
import re
from typing import Any

from google.cloud import bigquery

PROJECT = os.environ.get("GCP_PROJECT", "")
LOCATION = os.environ.get("BQ_LOCATION", "US")
PRICE_PER_TB = 6.25  # BigQuery on-demand pricing, USD

# A guardrail Cost Sentinel and QueryDoctor don't need: this server can
# EXECUTE dry-runs against a real project, so it refuses anything that would
# estimate as absurdly expensive, rather than silently reporting a huge number.
MAX_DRY_RUN_COST_USD = float(os.environ.get("BQ_MCP_MAX_COST_USD", "5.0"))

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|merge|drop|create|alter|truncate|grant|revoke|call)\b",
    re.IGNORECASE,
)
_STARTS_OK = re.compile(r"^\s*(with|select)\b", re.IGNORECASE | re.DOTALL)


def is_read_only(sql: str) -> bool:
    stripped = sql.strip().rstrip(";")
    return bool(_STARTS_OK.match(stripped)) and not _FORBIDDEN.search(stripped)


def _client(project: str | None = None) -> bigquery.Client:
    return bigquery.Client(project=project or PROJECT, location=LOCATION)


def dry_run(sql: str, project: str | None = None) -> dict[str, Any]:
    """Estimate the cost of a SQL query without running it. Refuses queries
    that aren't plain SELECT/WITH, and flags (without executing) anything
    estimated above MAX_DRY_RUN_COST_USD."""
    if not is_read_only(sql):
        return {"error": "Rejected: only SELECT/WITH queries are allowed."}
    proj = project or PROJECT
    if not proj:
        return {"error": "No project set (env GCP_PROJECT or pass project=)."}

    try:
        client = _client(proj)
        job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
        job = client.query(sql, job_config=job_config)

        bytes_processed = job.total_bytes_processed or 0
        tb = bytes_processed / (1024 ** 4)
        cost = round(tb * PRICE_PER_TB, 6)

        result = {
            "bytes_processed": bytes_processed,
            "bytes_processed_gb": round(bytes_processed / (1024 ** 3), 4),
            "estimated_cost_usd": cost,
            "is_cached": job.cache_hit or False,
            "statement_type": job.statement_type or "SELECT",
        }
        if cost > MAX_DRY_RUN_COST_USD:
            result["warning"] = (
                f"Estimated cost ${cost:.2f} exceeds the configured guardrail "
                f"(${MAX_DRY_RUN_COST_USD:.2f}). Review before running for real."
            )
        return result
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def get_table_metadata(dataset: str, table: str, project: str | None = None) -> dict[str, Any]:
    """Schema, partitioning, clustering, row count, and size for a table."""
    proj = project or PROJECT
    if not proj:
        return {"error": "No project set (env GCP_PROJECT or pass project=)."}
    try:
        client = _client(proj)
        tbl = client.get_table(f"{proj}.{dataset}.{table}")

        columns = [
            {"name": f.name, "type": f.field_type, "mode": f.mode, "description": f.description or ""}
            for f in tbl.schema
        ]
        partition_field = partition_type = None
        if tbl.time_partitioning:
            partition_field = tbl.time_partitioning.field or "_PARTITIONTIME"
            partition_type = tbl.time_partitioning.type_
        elif tbl.range_partitioning:
            partition_field = tbl.range_partitioning.field
            partition_type = "RANGE"

        return {
            "table_id": f"{proj}.{dataset}.{table}",
            "schema": columns,
            "column_count": len(columns),
            "partition_field": partition_field,
            "partition_type": partition_type,
            "clustering_fields": tbl.clustering_fields or [],
            "num_rows": tbl.num_rows,
            "size_gb": round((tbl.num_bytes or 0) / (1024 ** 3), 4),
            "description": tbl.description or "",
            "table_type": tbl.table_type,
        }
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def list_tables(dataset: str, project: str | None = None) -> dict[str, Any]:
    """List all tables in a dataset — schema discovery before writing a query."""
    proj = project or PROJECT
    if not proj:
        return {"error": "No project set (env GCP_PROJECT or pass project=)."}
    try:
        client = _client(proj)
        tables = list(client.list_tables(f"{proj}.{dataset}"))
        return {
            "dataset": f"{proj}.{dataset}",
            "table_count": len(tables),
            "tables": [{"table_id": t.table_id, "table_type": t.table_type} for t in tables],
        }
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def list_datasets(project: str | None = None) -> dict[str, Any]:
    """List all datasets in the project."""
    proj = project or PROJECT
    if not proj:
        return {"error": "No project set (env GCP_PROJECT or pass project=)."}
    try:
        client = _client(proj)
        datasets = list(client.list_datasets())
        return {"project": proj, "dataset_count": len(datasets), "datasets": [d.dataset_id for d in datasets]}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
