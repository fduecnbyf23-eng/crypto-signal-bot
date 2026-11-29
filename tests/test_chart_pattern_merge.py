import json
import tempfile
import unittest
from pathlib import Path

from research.merge_chart_pattern_archives import merge_archives, merge_rows


class ArchiveMergeTests(unittest.TestCase):
    def test_merge_appends_only_new_timestamps_and_checks_overlap(self):
        base = [[0, "10"], [1, "11"]]
        extension = [[1, "11"], [2, "12"]]
        self.assertEqual(merge_rows(base, extension), [[0, "10"], [1, "11"], [2, "12"]])

    def test_merge_rejects_mismatched_candle_overlap(self):
        with self.assertRaisesRegex(ValueError, "Candle mismatch"):
            merge_rows([[0, "10"], [1, "11"]], [[1, "11.1"], [2, "12"]])

    def test_funding_overlap_compares_numeric_rates(self):
        base = [{"fundingTime": "0", "fundingRate": "0.001"}]
        extension = [{"fundingTime": "0", "fundingRate": "0.0010000000001"},
                     {"fundingTime": "1", "fundingRate": "-0.001"}]
        merged = merge_rows(base, extension, funding=True)
        self.assertEqual(len(merged), 2)

    def test_merge_archives_updates_counts_and_end_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_dir, ext_dir = root / "base", root / "ext"
            base_dir.mkdir()
            ext_dir.mkdir()
            base_rows = [[0, "10"], [3_600_000, "11"]]
            ext_rows = [[3_600_000, "11"], [7_200_000, "12"]]
            funding_base = [{"fundingTime": "0", "fundingRate": "0.001"}]
            funding_ext = [{"fundingTime": "0", "fundingRate": "0.001"},
                           {"fundingTime": "7_200_000", "fundingRate": "-0.001"}]
            for d, rows in ((base_dir, base_rows), (ext_dir, ext_rows)):
                (d / "BTC_USDT_SWAP_1H.json").write_text(json.dumps(rows))
            for d, rows in ((base_dir, funding_base), (ext_dir, funding_ext)):
                (d / "BTC_USDT_SWAP_funding.json").write_text(json.dumps(rows))
            manifest = {
                "start_ms": 0, "end_ms": 3_600_000, "days_requested": 1,
                "start_utc": "1970-01-01T00:00:00+00:00",
                "symbols": ["BTC-USDT-SWAP"], "timeframes": ["1H"],
                "files": {
                    "BTC_USDT_SWAP_1H.json": {"count": 2, "first_ts": 0, "last_ts": 3_600_000},
                    "BTC_USDT_SWAP_funding.json": {"count": 1, "first_ts": 0, "last_ts": 0},
                },
            }
            extension_manifest = {
                "symbols": ["BTC-USDT-SWAP"], "timeframes": ["1H"],
                "files": {
                    "BTC_USDT_SWAP_1H.json": {},
                    "BTC_USDT_SWAP_funding.json": {},
                },
            }
            (base_dir / "manifest.json").write_text(json.dumps(manifest))
            (ext_dir / "manifest.json").write_text(json.dumps(extension_manifest))
            result = merge_archives(base_dir, ext_dir)
            self.assertEqual(result["end_utc"], "1970-01-01T02:00:00+00:00")
            self.assertEqual(result["appended_rows"], 2)
            merged = json.loads((base_dir / "BTC_USDT_SWAP_1H.json").read_text())
            self.assertEqual(len(merged), 3)


if __name__ == "__main__":
    unittest.main()
