import json
import unittest

from research.unified_paper_simulator import trading_room_ai_source as room


class TradingRoomTests(unittest.TestCase):
    def candidate(self, direction="LONG"):
        return {
            "symbol": "BTC-USDT", "direction": direction, "price": 100.0,
            "atr": 2.0, "score": 4, "rsi": 55.0, "candle_ts": 1_800_000_000_000
        }

    def test_risk_plan_stays_within_one_percent_in_stress_case(self):
        plan = room.risk_plan(self.candidate(), 1000.0)
        self.assertLessEqual(plan["planned_loss_stress_usdt"], 10.0 + 1e-8)
        self.assertLessEqual(plan["risk_pct_balance"], 1.0 + 1e-8)
        self.assertLessEqual(plan["notional_usdt"], 100.0 + 1e-8)

    def test_long_and_short_stops_are_on_correct_side(self):
        long_plan = room.risk_plan(self.candidate("LONG"), 1000.0)
        short_plan = room.risk_plan(self.candidate("SHORT"), 1000.0)
        self.assertLess(long_plan["stop"], 100.0)
        self.assertGreater(long_plan["target"], 100.0)
        self.assertGreater(short_plan["stop"], 100.0)
        self.assertLess(short_plan["target"], 100.0)

    def test_time_machine_is_reproducible_and_runs_ten_thousand_paths(self):
        returns = [0.001, -0.002, 0.003, -0.001] * 15
        first = room.time_machine(returns, "LONG", 12345)
        second = room.time_machine(returns, "LONG", 12345)
        self.assertEqual(first, second)
        self.assertEqual(first["runs"], 10000)
        self.assertGreaterEqual(first["probability_positive_pct"], 0)
        self.assertLessEqual(first["probability_positive_pct"], 100)

    def test_time_machine_refuses_short_history(self):
        result = room.time_machine([0.01, -0.01], "LONG", 1)
        self.assertEqual(result["runs"], 0)
        self.assertIsNone(result["probability_positive_pct"])

    def test_adverse_fill_is_conservative_for_both_directions(self):
        self.assertGreater(room.adverse_price(100, "LONG", True, 0.01), 100)
        self.assertLess(room.adverse_price(100, "LONG", False, 0.01), 100)
        self.assertLess(room.adverse_price(100, "SHORT", True, 0.01), 100)
        self.assertGreater(room.adverse_price(100, "SHORT", False, 0.01), 100)

    def test_no_position_exit_before_entry_candle(self):
        state = room.fresh_state()
        state["accounts"]["baseline"]["positions"]["BTC-USDT"] = {
            "direction": "LONG", "entry_ts": 2000, "entry_fill": 100.0,
            "quantity": 1.0, "notional_usdt": 100.0, "stop": 95.0,
            "target": 110.0, "entry_fee": 0.05
        }
        candles = [{"ts": 1000, "open": 100, "high": 120, "low": 90, "close": 100}]
        room.update_positions(state, "BTC-USDT", candles)
        self.assertIn("BTC-USDT", state["accounts"]["baseline"]["positions"])
        self.assertEqual(state["accounts"]["baseline"]["trades"], [])

    def test_stop_wins_when_stop_and_target_are_both_touched(self):
        state = room.fresh_state()
        for scenario, account in state["accounts"].items():
            account["positions"]["BTC-USDT"] = {
                "direction": "LONG", "entry_ts": 1000, "entry_fill": 100.0,
                "quantity": 1.0, "notional_usdt": 100.0, "stop": 95.0,
                "target": 105.0, "entry_fee": 0.05
            }
        candles = [{"ts": 1000, "open": 100, "high": 110, "low": 90, "close": 101}]
        room.update_positions(state, "BTC-USDT", candles)
        for account in state["accounts"].values():
            self.assertEqual(account["trades"][0]["reason"], "STOP")
            self.assertNotIn("BTC-USDT", account["positions"])

    def test_entry_candle_starts_after_actual_quote_time(self):
        state = room.fresh_state()
        candidate = self.candidate("LONG")
        candidate["quote_ts"] = 10 * 3600000 + 15 * 60000
        plan = room.risk_plan(candidate, 1000.0)
        room.open_paper_position(state, "BTC-USDT", candidate, plan)
        expected = 11 * 3600000
        for account in state["accounts"].values():
            self.assertEqual(account["positions"]["BTC-USDT"]["entry_ts"], expected)

    def test_balance_report_includes_russian_words(self):
        self.assertEqual(room.russian_balance_line(1000.0), "ИТОГ: 1,000.00 USDT (одна тысяча долларов)")

    def test_fresh_state_is_explicitly_paper_only(self):
        state = room.fresh_state()
        self.assertEqual(state["mode"], "PAPER_ONLY_NO_ORDERS")
        self.assertEqual(state["starting_balance_usdt"], 1000.0)
        self.assertEqual(state["accounts"]["baseline"]["balance"], 1000.0)
        self.assertEqual(state["accounts"]["stress"]["balance"], 1000.0)


    def test_missing_news_blocks_paper_entry(self):
        snapshot = {
            "price": 110.0, "candle_ts": 1_800_000_000_000,
            "ema50": 100.0, "ema12": 108.0, "ema26": 105.0,
            "rsi14": 60.0, "atr14": 2.0, "macd": 3.0,
            "macd_signal": 2.0, "returns_60": [0.001, -0.0005] * 30,
        }
        ticker = {"price": 110.0, "ts": snapshot["candle_ts"] + 3600000 + 60000}
        approved, record = room.evaluate_candidate(
            "BTC-USDT", snapshot, [], {"value": 50, "classification": "Neutral"},
            1000.0, ticker
        )
        self.assertIsNone(approved)
        self.assertEqual(record["decision"], "REJECT")
        self.assertIn("Нет подтверждённых новостных данных", record["agents"]["Скептик"]["objections"][0])

    def test_live_cycle_persists_state_and_reports_without_orders(self):
        from unittest.mock import patch
        import tempfile
        import os
        candles = []
        price = 100.0
        for i in range(100):
            price += 0.02 if i % 2 else -0.01
            candles.append({"ts": i * 3600000, "open": price,
                            "high": price + 1, "low": price - 1,
                            "close": price, "volume": 1000.0})
        with tempfile.TemporaryDirectory() as folder:
            state_path = os.path.join(folder, "runtime", "state.json")
            report_path = os.path.join(folder, "reports", "report.json")
            md_path = os.path.join(folder, "reports", "report.md")
            with patch.object(room, "fetch_news", return_value=([], ["RSS unavailable"])), \
                 patch.object(room, "fetch_fear_greed", return_value={"value": None, "classification": "unavailable"}), \
                 patch.object(room, "fetch_candles", return_value=candles), \
                 patch.object(room, "fetch_ticker", return_value={"price": price, "ts": candles[-1]["ts"] + 3600000 + 60000}):
                report = room.run_live_cycle(state_path, report_path, md_path)
            self.assertEqual(report["mode"], "PAPER_ONLY_NO_ORDERS")
            self.assertFalse(report["real_orders_enabled"])
            self.assertEqual(report["news_errors"], ["RSS unavailable"])
            self.assertTrue(os.path.isfile(state_path))
            self.assertTrue(os.path.isfile(report_path))
            self.assertTrue(os.path.isfile(md_path))
            with open(state_path, encoding="utf-8") as handle:
                saved = json.load(handle)
            self.assertEqual(saved["mode"], "PAPER_ONLY_NO_ORDERS")
            self.assertEqual(len(saved["last_processed"]), len(room.SYMBOLS))


if __name__ == "__main__":
    unittest.main()
