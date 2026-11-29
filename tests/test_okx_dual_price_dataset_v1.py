import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from research.okx_dual_price_dataset_v1 import (
    EXPECTED_SYMBOLS, INTERVAL_MS, load_dual_price_datasets,
)


class DualPriceDatasetLoaderTests(unittest.TestCase):
    def make_dataset(self, root: Path, basis: str):
        root.mkdir(parents=True, exist_ok=True)
        is_trade = basis == "TRADE_PRICE"
        filename = "trade.csv" if is_trade else "mark.csv"
        manifest_name = "trade.json" if is_trade else "mark.json"
        path = root / filename
        fields = ["symbol", "timestamp_ms", "open", "high", "low", "close",
                  "bar", "price_basis"]
        if is_trade:
            fields += ["vol", "vol_ccy", "vol_ccy_quote"]
        counts = {symbol: 546 for symbol in EXPECTED_SYMBOLS}
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for symbol in EXPECTED_SYMBOLS:
                for timestamp in range(1756080000000, 1763942400000, INTERVAL_MS):
                    row = {
                        "symbol": symbol, "timestamp_ms": timestamp,
                        "open": "100", "high": "102", "low": "99", "close": "101",
                        "bar": "4H", "price_basis": basis,
                    }
                    if is_trade:
                        row.update({"vol": "1", "vol_ccy": "1", "vol_ccy_quote": "100"})
                    writer.writerow(row)
        manifest = {
            "schema_version": "okx-trade-price-dataset-v1" if is_trade else "okx-mark-price-dataset-v1",
            "price_basis": basis, "bar": "4H",
            "window_start_utc": "2025-08-25T00:00:00+00:00",
            "window_end_exclusive_utc": "2025-11-24T00:00:00+00:00",
            "symbols": counts, "total_rows": 2730,
            "csv_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        manifest_path = root / manifest_name
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return path, manifest_path

    def make_pair(self, root):
        trade_csv, trade_manifest = self.make_dataset(root / "trade", "TRADE_PRICE")
        mark_csv, mark_manifest = self.make_dataset(root / "mark", "MARK_PRICE")
        return trade_csv, trade_manifest, mark_csv, mark_manifest

    def test_loads_exactly_aligned_trade_and_mark_datasets(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self.make_pair(Path(tmp))
            trade, mark, summary = load_dual_price_datasets(*paths)
            self.assertEqual(len(trade), 2730)
            self.assertEqual(len(mark), 2730)
            self.assertEqual(summary["aligned_keys"], 2730)
            self.assertEqual(trade[0].symbol, mark[0].symbol)
            self.assertEqual(trade[0].timestamp_ms, mark[0].timestamp_ms)

    def test_rejects_trade_csv_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = list(self.make_pair(Path(tmp)))
            paths[0].write_text(paths[0].read_text() + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "TRADE_PRICE CSV SHA-256 mismatch"):
                load_dual_price_datasets(*paths)

    def test_rejects_wrong_price_basis_even_with_updated_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = list(self.make_pair(Path(tmp)))
            content = paths[0].read_text(encoding="utf-8").replace(
                "TRADE_PRICE", "MARK_PRICE", 1
            )
            paths[0].write_text(content, encoding="utf-8")
            manifest = json.loads(paths[1].read_text())
            manifest["csv_sha256"] = hashlib.sha256(paths[0].read_bytes()).hexdigest()
            paths[1].write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "incorrect bar or price basis"):
                load_dual_price_datasets(*paths)

    def test_rejects_timestamp_gap_or_shift(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = list(self.make_pair(Path(tmp)))
            content = paths[2].read_text(encoding="utf-8")
            lines = content.splitlines()
            first = lines[1].split(",")
            first[1] = str(int(first[1]) + 1)
            lines[1] = ",".join(first)
            paths[2].write_text("\n".join(lines) + "\n", encoding="utf-8")
            manifest = json.loads(paths[3].read_text())
            manifest["csv_sha256"] = hashlib.sha256(paths[2].read_bytes()).hexdigest()
            paths[3].write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "timestamp coverage mismatch"):
                load_dual_price_datasets(*paths)

    def test_rejects_manifest_window_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = list(self.make_pair(Path(tmp)))
            manifest = json.loads(paths[3].read_text())
            manifest["window_end_exclusive_utc"] = "2025-11-23T20:00:00+00:00"
            paths[3].write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "window mismatch"):
                load_dual_price_datasets(*paths)

    def test_rejects_invalid_ohlc_even_when_hash_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = list(self.make_pair(Path(tmp)))
            lines = paths[0].read_text(encoding="utf-8").splitlines()
            first = lines[1].split(",")
            first[2], first[3] = "100", "90"
            lines[1] = ",".join(first)
            paths[0].write_text("\n".join(lines) + "\n", encoding="utf-8")
            manifest = json.loads(paths[1].read_text())
            manifest["csv_sha256"] = hashlib.sha256(paths[0].read_bytes()).hexdigest()
            paths[1].write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid high"):
                load_dual_price_datasets(*paths)


if __name__ == "__main__":
    unittest.main()
