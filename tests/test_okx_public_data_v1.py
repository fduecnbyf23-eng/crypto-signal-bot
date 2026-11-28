import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from research.okx_public_data_v1 import (
    DataQualityError, ENDPOINTS, OkxPublicClient, build_manifest,
    ensure_fresh, fetch_historical_pages, find_timestamp_gaps, paginate_backward, parse_mark_price_candles,
    validate_envelope, validate_funding_history, validate_position_tiers,
    require_expected_timestamps, validate_swap_instrument, write_immutable_snapshot,
)


class OkxPublicDataV1Tests(unittest.TestCase):
    def candle(self, ts, confirm="1"):
        return [str(ts), "100", "110", "90", "105", confirm]

    def test_envelope_rejects_api_errors_and_malformed_payloads(self):
        self.assertEqual(validate_envelope({"code": "0", "data": []}), [])
        with self.assertRaises(DataQualityError):
            validate_envelope({"code": "50011", "msg": "rate limit", "data": []})
        with self.assertRaises(DataQualityError):
            validate_envelope([])

    def test_mark_price_candles_sort_filter_and_skip_unclosed(self):
        rows = [self.candle(2000), self.candle(1000), self.candle(3000, "0")]
        parsed, gaps = parse_mark_price_candles(rows, 1000, 3000, expected_interval_ms=1000)
        self.assertEqual([x["timestamp_ms"] for x in parsed], [1000, 2000])
        self.assertEqual(gaps, [])

    def test_mark_price_candle_gaps_are_reported_not_filled(self):
        rows = [self.candle(1000), self.candle(3000)]
        parsed, gaps = parse_mark_price_candles(
            rows, 1000, 4000, expected_interval_ms=1000
        )
        self.assertEqual(len(parsed), 2)
        self.assertEqual(gaps, [(1000, 3000)])

    def test_mark_price_duplicate_or_bad_ohlc_rejected(self):
        with self.assertRaisesRegex(DataQualityError, "duplicate"):
            parse_mark_price_candles([self.candle(1000), self.candle(1000)], 1, 2000)
        with self.assertRaises(DataQualityError):
            parse_mark_price_candles([["1000", "100", "80", "90", "95", "1"]], 1, 2000)

    def test_funding_requires_realized_rate_and_correct_instrument(self):
        good = {"instId": "BTC-USDT-SWAP", "fundingTime": "1000",
                "realizedRate": "0.001", "fundingRate": "0.009"}
        parsed = validate_funding_history([good], 500, 1500, "BTC-USDT-SWAP")
        self.assertEqual(parsed[0]["realizedRate"], "0.001")
        with self.assertRaisesRegex(DataQualityError, "realizedRate"):
            validate_funding_history([{k: v for k, v in good.items()
                                       if k != "realizedRate"}], 500, 1500, "BTC-USDT-SWAP")
        with self.assertRaisesRegex(DataQualityError, "mismatch"):
            validate_funding_history([good], 500, 1500, "ETH-USDT-SWAP")

    def test_funding_duplicate_timestamps_rejected(self):
        row = {"instId": "BTC-USDT-SWAP", "fundingTime": "1000", "realizedRate": "0"}
        with self.assertRaisesRegex(DataQualityError, "duplicate"):
            validate_funding_history([row, row], 1, 2000, "BTC-USDT-SWAP")

    def test_contract_metadata_requires_multiplier_and_currency_fields(self):
        row = {k: "1" for k in ("ctVal", "ctMult", "ctValCcy", "settleCcy",
                                "uly", "instFamily", "listTime", "tickSz", "lotSz")}
        row.update({"instId": "BTC-USDT-SWAP", "instType": "SWAP",
                    "ctType": "linear", "state": "live"})
        self.assertEqual(validate_swap_instrument(row)["instId"], "BTC-USDT-SWAP")
        broken = dict(row)
        del broken["ctValCcy"]
        with self.assertRaisesRegex(DataQualityError, "ctValCcy"):
            validate_swap_instrument(broken)

    def test_position_tiers_are_current_snapshot_and_validated(self):
        rows = [{"instId": "BTC-USDT-SWAP", "tier": "2", "mmr": "0.02",
                 "imr": "0.1", "maxLever": "10", "maxSz": "100"},
                {"instId": "BTC-USDT-SWAP", "tier": "1", "mmr": "0.01",
                 "imr": "0.05", "maxLever": "20", "maxSz": "50"}]
        parsed = validate_position_tiers(rows, "BTC-USDT-SWAP")
        self.assertEqual([r["tier"] for r in parsed], ["1", "2"])
        manifest = build_manifest("position_tiers", ENDPOINTS["position_tiers"],
                                  {"instType": "SWAP"}, {"code": "0", "data": rows})
        self.assertEqual(manifest["historical_tier_coverage"],
                         "CURRENT_SNAPSHOT_ONLY_NOT_HISTORICAL")

    def test_stale_data_is_rejected(self):
        ensure_fresh(9000, 10000, 1000)
        with self.assertRaisesRegex(DataQualityError, "stale"):
            ensure_fresh(8999, 10000, 1000)
        with self.assertRaisesRegex(DataQualityError, "future"):
            ensure_fresh(10001, 10000, 1000)

    def test_expected_mark_and_funding_timestamp_coverage_is_exact(self):
        expected_funding = [1000, 2000, 3000]
        require_expected_timestamps([1000, 2000, 3000], expected_funding)
        with self.assertRaisesRegex(DataQualityError, "missing"):
            require_expected_timestamps([1000, 3000], expected_funding)
        expected_candles = [1000, 2000, 3000]
        with self.assertRaisesRegex(DataQualityError, "missing"):
            require_expected_timestamps([1000, 2000], expected_candles)

    def test_non_finite_mark_prices_and_funding_rates_are_rejected(self):
        with self.assertRaises(DataQualityError):
            parse_mark_price_candles([["1000", "nan", "110", "90", "105", "1"]],
                                     1, 2000)
        row = {"instId": "BTC-USDT-SWAP", "fundingTime": "1000",
               "realizedRate": "nan"}
        with self.assertRaises(DataQualityError):
            validate_funding_history([row], 1, 2000, "BTC-USDT-SWAP")

    def test_gap_detection_flags_missing_intervals_and_duplicates(self):
        self.assertEqual(find_timestamp_gaps([1000, 3000], 1000), [(1000, 3000)])
        with self.assertRaisesRegex(DataQualityError, "duplicate"):
            find_timestamp_gaps([1000, 1000], 1000)

    def test_pagination_moves_backward_and_deduplicates_matching_boundary(self):
        calls = []
        pages = {
            None: [{"ts": str(i)} for i in range(1000, 900, -1)],
            "901": [{"ts": "901"}, {"ts": "900"}],
        }
        def fetch(cursor):
            calls.append(cursor)
            return pages[cursor]
        rows = paginate_backward(fetch, lambda row: row["ts"], max_pages=3)
        self.assertEqual(calls, [None, "901"])
        self.assertEqual([int(x["ts"]) for x in rows], list(range(900, 1001)))

    def test_bounded_fetch_archives_pages_and_stops_at_window_start(self):
        calls = []
        first = [{"ts": str(i)} for i in range(2000, 1900, -1)]
        second = [{"ts": str(i)} for i in range(1900, 1800, -1)]
        third = [{"ts": str(i)} for i in range(1800, 1700, -1)]
        def requester(path, params):
            calls.append(dict(params))
            data = first if len(calls) == 1 else second if len(calls) == 2 else third
            return {"code": "0", "data": data}
        client = OkxPublicClient(requester=requester)
        rows, pages = fetch_historical_pages(
            client, "mark_price_candles", {"instId": "BTC-USDT-SWAP"},
            1800, 2001, lambda row: row["ts"], 100, max_pages=4
        )
        self.assertEqual(len(pages), 3)
        self.assertEqual(len(rows), 201)
        self.assertEqual(calls[0]["after"], "2002")
        self.assertEqual(calls[1]["after"], "1901")
        self.assertEqual(calls[2]["after"], "1801")

    def test_bounded_fetch_rejects_invalid_page_size_and_dataset(self):
        client = OkxPublicClient(requester=lambda path, params: {"code": "0", "data": []})
        with self.assertRaises(DataQualityError):
            fetch_historical_pages(client, "mark_price_candles", {}, 1, 2,
                                   lambda row: 1, 101)
        with self.assertRaises(DataQualityError):
            fetch_historical_pages(client, "instruments", {}, 1, 2,
                                   lambda row: 1, 10)

    def test_pagination_stops_on_stuck_cursor_and_page_cap(self):
        full = [{"ts": str(i)} for i in range(100, 0, -1)]
        with self.assertRaisesRegex(DataQualityError, "max_pages"):
            paginate_backward(lambda cursor: full, lambda row: row["ts"], max_pages=1)

    def test_client_only_allows_known_public_datasets_and_valid_envelopes(self):
        seen = []
        client = OkxPublicClient(requester=lambda path, params: (
            seen.append((path, params)) or {"code": "0", "data": []}))
        client.get("mark_price_candles", {"instId": "BTC-USDT-SWAP"})
        self.assertEqual(seen[0][0], ENDPOINTS["mark_price_candles"])
        with self.assertRaises(DataQualityError):
            client.get("private_account", {})
        with self.assertRaises(DataQualityError):
            client.get("funding_history", {"api-key": "not-allowed"})

    def test_manifest_hash_and_immutable_snapshot(self):
        raw = {"code": "0", "data": [{"ts": "1"}]}
        manifest = build_manifest("mark_price_candles", ENDPOINTS["mark_price_candles"],
                                  {"instId": "BTC-USDT-SWAP"},
                                  raw, "2026-01-01T00:00:00+00:00")
        expected = hashlib.sha256(json.dumps(
            raw, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        self.assertEqual(manifest["raw_response_sha256"], expected)
        with tempfile.TemporaryDirectory() as tmp:
            target = write_immutable_snapshot(tmp, "snapshot-001", raw, manifest)
            self.assertTrue((target / "response.json").exists())
            with self.assertRaises(FileExistsError):
                write_immutable_snapshot(tmp, "snapshot-001", raw, manifest)
            with self.assertRaises(DataQualityError):
                write_immutable_snapshot(tmp, "../unsafe", raw, manifest)


if __name__ == "__main__":
    unittest.main()
