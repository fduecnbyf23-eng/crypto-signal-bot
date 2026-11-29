import csv
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from research.okx_trade_price_dataset_v1 import (
    SYMBOLS, START_MS, END_MS, INTERVAL_MS, EXPECTED_PER_SYMBOL,
    import_probe_artifact,
)


class TradePriceDatasetImportTests(unittest.TestCase):
    def make_artifact(self, root):
        (root / "raw").mkdir()
        summary = {
            "probe_version": "okx-trade-price-probe-v1",
            "target_window_utc": {
                "start_inclusive": "2025-08-25T00:00:00+00:00",
                "end_exclusive": "2025-11-24T00:00:00+00:00",
            },
            "endpoint": "/api/v5/market/history-candles",
            "bar": "4H",
            "price_basis": "TRADE_PRICE",
            "overall_status": "COMPLETE",
            "symbols": {},
        }
        stamps = list(range(START_MS, END_MS, INTERVAL_MS))
        for symbol in SYMBOLS:
            summary["symbols"][symbol] = {
                "status": "COMPLETE", "price_basis": "TRADE_PRICE",
                "confirmed_rows": EXPECTED_PER_SYMBOL, "pages_saved": 6,
            }
            for page_no, offset in enumerate(range(0, len(stamps), 100), 1):
                folder = root / "raw" / symbol.lower() / f"page_{page_no:02d}"
                folder.mkdir(parents=True)
                rows = [[str(ts), "100", "110", "90", "105",
                         "1.5", "1.5", "150", "1"]
                        for ts in stamps[offset:offset + 100]]
                response = {"code": "0", "msg": "", "data": rows}
                canonical = json.dumps(response, sort_keys=True, separators=(",", ":"),
                                       ensure_ascii=False).encode()
                (folder / "response.json").write_text(json.dumps(response), encoding="utf-8")
                manifest = {
                    "dataset": "trade_price_candles",
                    "endpoint": "/api/v5/market/history-candles",
                    "request_params": {
                        "instId": symbol, "bar": "4H", "limit": "100",
                        "after": str(END_MS + 1 - page_no),
                    },
                    "record_count": len(rows),
                    "raw_response_sha256": hashlib.sha256(canonical).hexdigest(),
                }
                (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (root / "summary.json").write_text(json.dumps(summary), encoding="utf-8")

    def test_imports_only_complete_hash_verified_trade_price_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            artifact = base / "artifact"
            artifact.mkdir()
            self.make_artifact(artifact)
            csv_path, manifest_path = base / "out" / "data.csv", base / "out" / "manifest.json"
            result = import_probe_artifact(artifact, csv_path, manifest_path)
            self.assertEqual(result["total_rows"], 2730)
            self.assertEqual(result["raw_pages_verified"], 30)
            with csv_path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 2730)
            self.assertTrue(all(row["price_basis"] == "TRADE_PRICE" for row in rows))
            self.assertTrue(all(row["confirm"] if "confirm" in row else True for row in rows))
            self.assertEqual(result["csv_sha256"], hashlib.sha256(csv_path.read_bytes()).hexdigest())

    def test_rejects_modified_raw_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            artifact = base / "artifact"
            artifact.mkdir()
            self.make_artifact(artifact)
            page = next((artifact / "raw").glob("*/page_01/response.json"))
            payload = json.loads(page.read_text())
            payload["data"][0][1] = "999"
            page.write_text(json.dumps(payload))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                import_probe_artifact(artifact, base / "out.csv", base / "manifest.json")

    def test_rejects_incomplete_probe_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            artifact = base / "artifact"
            artifact.mkdir()
            self.make_artifact(artifact)
            summary_path = artifact / "summary.json"
            summary = json.loads(summary_path.read_text())
            summary["symbols"][SYMBOLS[0]]["status"] = "PARTIAL"
            summary_path.write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "complete expected coverage"):
                import_probe_artifact(artifact, base / "out.csv", base / "manifest.json")

    def test_zip_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            zip_path = base / "bad.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("../escape.txt", "bad")
            with self.assertRaisesRegex(ValueError, "unsafe path"):
                import_probe_artifact(zip_path, base / "out.csv", base / "manifest.json")


if __name__ == "__main__":
    unittest.main()
