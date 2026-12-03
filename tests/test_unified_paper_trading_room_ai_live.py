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





from research.unified_paper_simulator import trading_room_ai_live as live


class TradingRoomLiveWrapperTests(unittest.TestCase):
    def test_missing_market_data_is_reported_and_no_trade_is_opened(self):
        def candles(_symbol):
            raise RuntimeError("test market data unavailable")
        report = live.run_live_cycle(
            state_path="/tmp/trading-room-test-state.json",
            report_json_path="/tmp/trading-room-test-report.json",
            report_md_path="/tmp/trading-room-test-report.md",
            candles_fetcher=candles,
            ticker_fetcher=lambda _symbol: {},
            news_fetcher=lambda: ([], ["news feed unavailable"]),
            mood_fetcher=lambda: {"value": None, "classification": "unavailable"},
        )
        self.assertEqual(len(report["data_errors"]), 5)
        self.assertFalse(report["safety"]["real_orders"])
        self.assertTrue(all(not a["open_positions"] for a in report["accounts"].values()))
        self.assertEqual(report["accounts"]["baseline"]["closed_trades"], 0)

    def test_same_closed_candle_is_not_decided_twice(self):
        candles = [{
            "ts": i * 3600000, "open": 100.0, "high": 101.0,
            "low": 99.0, "close": 100.0, "volume": 1000.0,
        } for i in range(100)]
        state_path="/tmp/trading-room-idempotence-state.json"
        args=dict(state_path=state_path,
            report_json_path="/tmp/trading-room-idempotence-report.json",
            report_md_path="/tmp/trading-room-idempotence-report.md",
            candles_fetcher=lambda _symbol: candles,
            ticker_fetcher=lambda _symbol: {"price":100.0,"ts":99*3600000+5*60000},
            news_fetcher=lambda: ([{"title":"Crypto market update","published":"now","source":"test"}],[]),
            mood_fetcher=lambda: {"value":50,"classification":"Neutral"})
        first=live.run_live_cycle(**args)
        second=live.run_live_cycle(**args)
        self.assertEqual(len(first["decisions_this_run"]),5)
        self.assertEqual(second["decisions_this_run"],[])
        self.assertEqual(second["accounts"]["baseline"]["closed_trades"],0)


if __name__ == "__main__":
    unittest.main()
