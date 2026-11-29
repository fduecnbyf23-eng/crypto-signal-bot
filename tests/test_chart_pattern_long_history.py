import io
import unittest
import zipfile

from research.download_chart_pattern_long_history import parse_funding_zip

class LongHistoryFundingArchiveTests(unittest.TestCase):
    def make_zip(self, csv_text):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("funding.csv", csv_text)
        return raw.getvalue()

    def test_parses_only_expected_instrument_and_preserves_settlement_timestamp(self):
        raw = self.make_zip(
            "instrument_name,funding_rate,funding_time\n"
            "BTC-USDT-SWAP,0.0001,1700000000000\n"
            "ETH-USDT-SWAP,-0.0002,1700000000000\n"
        )
        rows = parse_funding_zip(raw, "BTC-USDT-SWAP")
        self.assertEqual(rows, [{"fundingTime": "1700000000000", "fundingRate": "0.0001"}])

    def test_rejects_unexpected_archive_schema(self):
        raw = self.make_zip("symbol,rate,time\nBTC-USDT-SWAP,0.1,1700000000000\n")
        with self.assertRaises(RuntimeError):
            parse_funding_zip(raw, "BTC-USDT-SWAP")

if __name__ == "__main__":
    unittest.main()
