# AGENTS.md — bq-mcp

Read-only FastMCP server for BigQuery (`dry_run`, `get_table_metadata`, `list_tables`, `list_datasets`).

## Non-Negotiable Rules
1. **Strictly read-only.** `dry_run` rejects all non-`SELECT`/`WITH` statements and never executes queries; metadata/list tools call BigQuery catalog APIs only.
2. **Cost guardrail.** Queries whose dry-run estimate exceeds `BQ_MCP_MAX_COST_USD` (default `$5.00`) return an explicit warning before any live run.
3. **Zero credential leakage.** Never print or commit GCP service account JSON files or credentials.

## Entry Points
- **MCP Server:** `bq-mcp` (or `python -m bq_mcp.server`).
- **Skill Playbook:** `.github/skills/bq-mcp/SKILL.md`, mirrored to `.claude/skills/` (Claude Code) and `.agents/skills/` (Codex). Keep the three copies identical.

## Verification
```bash
pytest -q
```
