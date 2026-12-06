"""Load synthetic applications and execute all 35 analytical queries on MySQL."""
import re
import json
from sqlalchemy import text
from . import config
from .database import make_engine
from .synthetic_lending import generate


def statements(path):
    sql = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
    return [s.strip() for s in sql.split(";") if s.strip()]


def run():
    engine = make_engine()
    if engine.dialect.name != "mysql":
        raise RuntimeError("This verification requires configured MySQL")
    folder = config.ROOT / "mysql"
    product = statements(folder / "08_lending_product_analytics.sql")
    rows = generate()
    with engine.begin() as conn:
        for stmt in statements(folder / "04_create_views.sql"):
            conn.execute(text(stmt))
        for stmt in product[:2]:
            conn.execute(text(stmt))
        conn.execute(text("DELETE FROM loan_applications"))
        rows.to_sql("loan_applications", conn, if_exists="append", index=False, chunksize=500)
        results = []
        queries = statements(folder / "05_analysis_queries.sql")[1:] + product[2:]
        for number, stmt in enumerate(queries, 1):
            result = conn.execute(text(stmt)).fetchall()
            results.append({"query": number, "result_rows": len(result)})
            if number == 34:
                assert len(result) == 0, "Lifecycle query returned invalid loans"
        totals = conn.execute(text("SELECT COUNT(*), SUM(disbursed_loan_amount), SUM(outstanding_principal) FROM loan_applications")).one()
        assert totals[0] == len(rows)
        assert float(totals[1]) == rows.disbursed_loan_amount.sum()
        assert float(totals[2]) == rows.outstanding_principal.sum()
    output = {"queries_passed": len(results), "applications": len(rows), "python_sql_totals_match": True, "results": results}
    (config.REPORTS_DIR / "SQL_VALIDATION.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    run()
