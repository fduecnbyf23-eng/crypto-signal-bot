import json
import os
import tempfile
import unittest

from research.unified_paper_simulator.master_runner import (
    DEFAULT_FAMILIES, run_master_batch, save_report,
)


class MasterRunnerTests(unittest.TestCase):
    def test_runs_all_completed_families_over_same_period(self):
        calls = []
        def fake(name):
            def run(start, end):
                calls.append((name, start, end))
                return {
                    "mode": "PAPER_ONLY_NO_ORDERS",
                    "account_count": 1,
                    "accounts": [{
                        "closed_trades": 2, "wins": 1, "losses": 1, "draws": 0,
                    }],
                }
            return run

        overrides = {name: fake(name) for name in DEFAULT_FAMILIES}
        report = run_master_batch(
            "2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z",
            runner_overrides=overrides,
        )
        self.assertEqual([x[0] for x in calls], list(DEFAULT_FAMILIES))
        self.assertTrue(all(x[1:] == calls[0][1:] for x in calls))
        self.assertEqual(report["combined_closed_trade_count"], 12)
        self.assertEqual(report["combined_wins"], 6)
        self.assertEqual(report["combined_losses"], 6)
        self.assertEqual(report["mode"], "PAPER_ONLY_NO_ORDERS")
        self.assertFalse(report["safety"]["real_orders"])

    def test_single_account_report_is_included_in_master_totals(self):
        def single_account(start, end):
            return {
                "mode": "PAPER_ONLY_NO_ORDERS",
                "account_count": 1,
                "account": {"closed_trades": 3, "wins": 2, "losses": 1, "draws": 0},
            }
        report = run_master_batch(
            "2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z",
            families=("ema_macd",),
            runner_overrides={"ema_macd": single_account},
        )
        self.assertEqual(report["combined_closed_trade_count"], 3)
        self.assertEqual(report["combined_wins"], 2)

    def test_unknown_family_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            run_master_batch(
                "2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z",
                families=("derivatives_metrics",),
            )

    def test_non_paper_family_aborts_master_run(self):
        def unsafe(start, end):
            return {"mode": "LIVE"}
        with self.assertRaisesRegex(RuntimeError, "non-paper"):
            run_master_batch(
                "2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z",
                families=("six_strategy",),
                runner_overrides={"six_strategy": unsafe},
            )

    def test_timezone_and_date_order_are_validated(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            run_master_batch("2026-11-01", "2026-12-01T00:00:00Z")
        with self.assertRaisesRegex(ValueError, "after"):
            run_master_batch("2026-12-01T00:00:00Z", "2026-11-01T00:00:00Z")

    def test_report_is_written_as_paper_json_with_newline(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "master.json")
            report = {"mode": "PAPER_ONLY_NO_ORDERS", "accounts": []}
            save_report(path, report)
            with open(path, encoding="utf-8") as handle:
                raw = handle.read()
            self.assertTrue(raw.endswith("\n"))
            self.assertEqual(json.loads(raw), report)


if __name__ == "__main__":
    unittest.main()
