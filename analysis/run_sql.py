"""Run sql/inventory_health.sql in DuckDB and save each result as markdown.

    python analysis/run_sql.py
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    os.chdir(ROOT)
    text = (ROOT / "sql/inventory_health.sql").read_text()
    blocks = re.split(r"\n(?=-- Q\d)", text)
    con = duckdb.connect()
    md = ["# SQL query results", ""]
    for block in blocks:
        title = re.match(r"-- (Q\d.*)", block.strip())
        if not title:
            continue
        sql = "\n".join(l for l in block.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
        df = con.execute(sql).df()
        md += [f"## {title.group(1)}", "", df.to_markdown(index=False, floatfmt=",.0f"), ""]
    (ROOT / "docs/sql_results.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
