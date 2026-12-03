import tempfile
import unittest
from datetime import date
from pathlib import Path

from derivatives_recon.data import sample_sources
from derivatives_recon.portfolio import MarketState, Position, attribute_pnl
from derivatives_recon.reconciliation import Tolerances, reconcile
from derivatives_recon.storage import Store


class WorkflowTests(unittest.TestCase):
    def test_reconciliation_flags_breaks_and_missing(self):
        a, b, _ = sample_sources()
        results = reconcile(a, b, Tolerances(1.0, .0001))
        self.assertEqual(len(results), len(a))
        self.assertTrue(any(row["status"] == "BREAK" for row in results))
        self.assertTrue(any(row["status"] == "MISSING_SOURCE" for row in results))

    def test_pnl_attribution_closes(self):
        pos = Position("p1", "X", "call", 2, 100, 100, date(2027, 1, 1), .2, .03)
        start = MarketState(date(2026, 12, 1), 100, -.01, -.001)
        end = MarketState(date(2026, 12, 2), 102, .01, .002)
        result = attribute_pnl(pos, start, end)
        explained = sum(result[k] for k in ("spot_pnl", "vol_pnl", "rate_pnl", "carry_pnl", "residual_pnl"))
        self.assertLess(abs(explained - result["total_pnl"]), 1e-10)

    def test_sqlite_saves_results_and_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "test.sqlite")
            store.save_run("run-1", "2026-12-03", 1.0, .0001,
                           [{"instrument_id": "X", "price_a": 1., "price_b": 1.1,
                             "difference": -.1, "tolerance": 1.1, "status": "PASS"}])
            self.assertEqual(store.latest_results()[0]["instrument_id"], "X")
            self.assertEqual(store.audit_events()[0]["event_type"], "RECONCILIATION_RUN_SAVED")
