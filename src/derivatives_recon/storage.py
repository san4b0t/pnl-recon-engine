"""SQLite persistence with an append-only event log and portable SQL schema."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS reconciliation_runs (
  run_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, valuation_date TEXT NOT NULL,
  tolerance_absolute REAL NOT NULL, tolerance_relative REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reconciliation_results (
  run_id TEXT NOT NULL REFERENCES reconciliation_runs(run_id), instrument_id TEXT NOT NULL,
  price_a REAL, price_b REAL, difference REAL, tolerance REAL, status TEXT NOT NULL,
  PRIMARY KEY (run_id, instrument_id)
);
CREATE TABLE IF NOT EXISTS audit_events (
  event_id INTEGER PRIMARY KEY AUTOINCREMENT, event_time TEXT NOT NULL,
  event_type TEXT NOT NULL, run_id TEXT, detail_json TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: str | Path = "data/reconciliation.sqlite"):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(SCHEMA)

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def save_run(self, run_id: str, valuation_date: str, abs_tol: float, rel_tol: float,
                 results: Iterable[dict]) -> None:
        created = datetime.now(timezone.utc).isoformat()
        rows = list(results)
        with self.connect() as connection:
            connection.execute("INSERT INTO reconciliation_runs VALUES (?, ?, ?, ?, ?)",
                               (run_id, created, valuation_date, abs_tol, rel_tol))
            connection.executemany(
                "INSERT INTO reconciliation_results VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(run_id, row["instrument_id"], row["price_a"], row["price_b"],
                  row["difference"], row["tolerance"], row["status"]) for row in rows],
            )
            connection.execute(
                "INSERT INTO audit_events (event_time, event_type, run_id, detail_json) VALUES (?, ?, ?, ?)",
                (created, "RECONCILIATION_RUN_SAVED", run_id,
                 json.dumps({"result_count": len(rows), "exception_count": sum(
                     row["status"] != "PASS" for row in rows)})),
            )

    def latest_results(self) -> list[dict]:
        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("""SELECT r.* FROM reconciliation_results r
                JOIN reconciliation_runs h USING (run_id)
                WHERE h.created_at = (SELECT MAX(created_at) FROM reconciliation_runs)
                ORDER BY r.instrument_id""").fetchall()
        return [dict(row) for row in rows]

    def audit_events(self) -> list[dict]:
        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            return [dict(row) for row in connection.execute(
                "SELECT * FROM audit_events ORDER BY event_id DESC").fetchall()]
