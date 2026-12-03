"""Seed the sample reconciliation workflow from the terminal."""

import argparse
import json
import uuid

from .data import sample_sources
from .reconciliation import Tolerances, reconcile
from .storage import Store


def run(abs_tol: float = 1.0, rel_tol: float = 0.0001, db: str = "data/reconciliation.sqlite") -> dict:
    primary, secondary, valuation_date = sample_sources()
    results = reconcile(primary, secondary, Tolerances(abs_tol, rel_tol))
    run_id = str(uuid.uuid4())
    Store(db).save_run(run_id, valuation_date, abs_tol, rel_tol, results)
    return {"run_id": run_id, "valuation_date": valuation_date,
            "summary": {"total": len(results), "pass": sum(r["status"] == "PASS" for r in results),
                        "breaks": sum(r["status"] == "BREAK" for r in results),
                        "missing": sum(r["status"] == "MISSING_SOURCE" for r in results)},
            "exceptions": [r for r in results if r["status"] != "PASS"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the sample derivatives mark reconciliation")
    parser.add_argument("--abs-tol", type=float, default=1.0)
    parser.add_argument("--rel-tol", type=float, default=0.0001)
    parser.add_argument("--db", default="data/reconciliation.sqlite")
    args = parser.parse_args()
    print(json.dumps(run(args.abs_tol, args.rel_tol, args.db), indent=2))


if __name__ == "__main__":
    main()
