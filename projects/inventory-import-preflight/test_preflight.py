import csv
import itertools
import tempfile
import unittest
from pathlib import Path
from preflight import *

BASE = Path(__file__).parent / "examples"

class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.catalog = read_csv(BASE / "catalog.csv", CATALOG)
        self.batch = read_csv(BASE / "changes.csv", INCOMING)
        self.result = inspect(self.catalog, self.batch)

    def test_sample_counts(self):
        self.assertEqual(Counter(r["status"] for r in self.result), {"ready": 2, "review": 5, "unchanged": 1})

    def test_exact_codes_keep_leading_zero(self):
        self.assertEqual([r["sku"] for r in self.result[:2]], ["0074", "74"])
        self.assertEqual(self.result[0]["new_stock"], "0")

    def test_all_duplicates_held_independent_of_order(self):
        rows = self.batch[2:4]
        for perm in itertools.permutations(rows):
            self.assertEqual([r["reason"] for r in inspect(self.catalog, perm)], ["REPEATED_SKU"] * 2)

    def test_stale_and_unknown(self):
        self.assertEqual(self.result[4]["reason"], "STALE_BASELINE")
        self.assertEqual(self.result[6]["reason"], "UNKNOWN_SKU")

    def test_invalid_quantity(self):
        for bad in ("-1", "1.5", "2e3", "", " 5", "005"):
            row = {"sku": "0074", "new_stock": bad, "expected_stock": ""}
            self.assertEqual(inspect(self.catalog, [row])[0]["reason"], "INVALID_STOCK")

    def test_apply_ready_then_recheck(self):
        safe = {r["sku"]: r["new_stock"] for r in self.result if r["status"] == "ready"}
        catalog = [dict(r, current_stock=safe.get(r["sku"], r["current_stock"])) for r in self.catalog]
        self.assertFalse(any(r["status"] == "ready" for r in inspect(catalog, self.batch)))

    def test_duplicate_catalog_rejected(self):
        with self.assertRaises(ValueError):
            inspect(self.catalog + [self.catalog[0]], self.batch)

    def test_bad_header_and_short_row_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.csv"
            for data in ("sku,qty\nX,1\n", "sku,new_stock,expected_stock\nX,2\n"):
                p.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_csv(p, INCOMING)

    def test_source_unchanged_outputs_are_auditable(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "result"
            before = (BASE / "changes.csv").read_bytes()
            write_reports(out, self.result)
            with (out / "ready.csv").open(newline="") as f:
                self.assertEqual(list(csv.reader(f)), [["sku", "new_stock"], ["0074", "0"], ["TEE-L", "13"]])
            self.assertEqual(before, (BASE / "changes.csv").read_bytes())
            self.assertIn("STALE_BASELINE", (out / "report.html").read_text())

    def test_report_text_is_escaped(self):
        row = {"sku": "<script>", "new_stock": "=1+1", "expected_stock": ""}
        result = inspect(self.catalog, [row])
        self.assertNotIn("<script>", render_report(result))
        self.assertEqual(safe_cell("=1+1"), "'=1+1")

    def test_cli_protects_existing_directory(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(main([str(BASE / "catalog.csv"), str(BASE / "changes.csv"), "--out", d]), 2)

if __name__ == "__main__":
    unittest.main()
