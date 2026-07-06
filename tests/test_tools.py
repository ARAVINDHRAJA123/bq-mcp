import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bq_mcp.tools import is_read_only, dry_run, get_table_metadata, list_tables, list_datasets


def test_read_only_accepts_select():
    assert is_read_only("SELECT 1")
    assert is_read_only("  with x as (select 1) select * from x  ")


def test_read_only_rejects_writes():
    assert not is_read_only("DELETE FROM t")
    assert not is_read_only("INSERT INTO t VALUES (1)")
    assert not is_read_only("DROP TABLE t")
    assert not is_read_only("SELECT 1; DELETE FROM t")


def test_dry_run_rejects_non_select_without_network():
    r = dry_run("DELETE FROM t")
    assert "error" in r and "Rejected" in r["error"]


def test_dry_run_requires_project():
    r = dry_run("SELECT 1", project=None)
    # With no GCP_PROJECT env set in test environment, expect the no-project error.
    if not os.environ.get("GCP_PROJECT"):
        assert "error" in r


def test_get_table_metadata_requires_project():
    r = get_table_metadata("ds", "tbl", project=None)
    if not os.environ.get("GCP_PROJECT"):
        assert "error" in r


def test_list_tables_requires_project():
    r = list_tables("ds", project=None)
    if not os.environ.get("GCP_PROJECT"):
        assert "error" in r


def test_list_datasets_requires_project():
    r = list_datasets(project=None)
    if not os.environ.get("GCP_PROJECT"):
        assert "error" in r
