import unittest
from preflight import CATALOG, INCOMING, inspect, read_csv
from stock_followup import followup


class FollowUpTests(unittest.TestCase):
    def setUp(self):
        self.d = inspect(read_csv('examples/catalog.csv', CATALOG), read_csv('examples/changes.csv', INCOMING))
        self.after = read_csv('examples/later-catalog.csv', CATALOG)

    def test_zero_and_mismatch(self):
        self.assertEqual(list(followup(self.d, self.after)), [
            ('0074', 12, 0, -12, 0, 'MATCH'), ('TEE-L', 11, 13, 2, 12, 'CHECK')])

    def test_missing_distinct_from_no_snapshot(self):
        self.assertEqual([r[-1] for r in followup(self.d, [])], ['MISSING'] * 2)
        self.assertEqual([r[-1] for r in followup(self.d)], ['PENDING'] * 2)

    def test_duplicate_snapshot_rejected(self):
        with self.assertRaises(ValueError):
            list(followup(self.d, self.after + self.after))
