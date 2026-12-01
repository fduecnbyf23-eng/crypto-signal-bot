import unittest

from research.paper_entry_window import classify_entry_window


class EntryWindowTests(unittest.TestCase):
    def test_before_open_waits(self):
        self.assertEqual(classify_entry_window(100_000, 99_999), ("WAITING", -0.001))

    def test_exact_open_is_allowed(self):
        self.assertEqual(classify_entry_window(100_000, 100_000), ("OPEN", 0.0))

    def test_exact_60_seconds_is_allowed(self):
        self.assertEqual(classify_entry_window(100_000, 160_000), ("OPEN", 60.0))

    def test_after_60_seconds_is_missed(self):
        self.assertEqual(classify_entry_window(100_000, 160_001), ("MISSED", 60.001))


if __name__ == "__main__":
    unittest.main()
