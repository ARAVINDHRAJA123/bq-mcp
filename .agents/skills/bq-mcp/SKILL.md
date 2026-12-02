---
name: bq-mcp
description: Inspect BigQuery datasets, table schemas/partition keys, and dry-run query costs safely using the read-only bq-mcp server.
---
# BigQuery Read-Only MCP Skill

Use this playbook before authoring or running BigQuery SQL.

## Workflow
1. **Discover schemas first:** Call `list_datasets` and `list_tables`, then `get_table_metadata` to inspect `partition_field`, `clustering_fields`, `size_gb`, and column names.
2. **Estimate cost before execution:** Call `dry_run` on any `SELECT`/`WITH` query. Never guess column names or skip partition filters on large tables.
3. **Heed cost warnings:** If `dry_run` returns a `warning` exceeding `BQ_MCP_MAX_COST_USD`, narrow the partition filter or select fewer columns before asking a human to execute the query.
