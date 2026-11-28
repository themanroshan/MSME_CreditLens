from sqlalchemy import text
from src import database, pipeline


def test_init_schema_creates_tables():
    e = database.make_engine()
    database.init_schema(e)
    with e.connect() as c:
        names = {r[0] for r in c.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )).fetchall()}
    for t in ("dim_state", "dim_scheme", "dim_financial_year",
              "source_metadata", "fact_cgtmse_state_cumulative",
              "fact_cgtmse_india_timeline", "fact_eclgs_scheme_snapshot"):
        assert t in names


def test_full_pipeline_runs_end_to_end():
    report = pipeline.run()
    # Verified dashboard rows (19) should load
    assert report["cgtmse_state_current"]["rows_loaded"] >= 19
    assert report["cgtmse_state_2023_11_30"]["rows_loaded"] >= 6
    assert report["eclgs"]["rows_loaded"] >= 3
    # No hard structural issues
    assert not any("unresolved_state_names" in i
                   for s in report.values() for i in s.get("issues", []))


def test_pipeline_is_idempotent():
    # Running twice should not duplicate state rows for the same as-of date
    pipeline.run()
    pipeline.run()
    e = database.make_engine()
    with e.connect() as c:
        dup = c.execute(text("""
            SELECT state_code, data_as_of, COUNT(*) AS n
            FROM fact_cgtmse_state_cumulative
            GROUP BY state_code, data_as_of HAVING COUNT(*) > 1
        """)).fetchall()
    assert dup == []
