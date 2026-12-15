"""Synthetic unit tests. No network traffic or actual provider results."""
import unittest
from pathlib import Path
from check_csv import read_csv, validate_rows
from summarize import metrics


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(service="provider-a", network="wifi", os="Linux",
                        start="2023-01-01", region="Region", device="Laptop",
                        os_version="6", client="Client", version="1", source="unit-test",
                        checked_at="2023-01-14", windows="SS"+"F"*33+"M"*7,
                        times_ms=[400, 100], drops=1, retries=1, retry_ok=1, setup_ms=600)

    def test_template(self):
        path = Path(__file__).with_name("measurements.csv")
        self.assertEqual(read_csv(path, template=True), [])
        with self.assertRaises(ValueError):
            read_csv(path)

    def test_threshold_and_median(self):
        self.assertEqual(metrics(validate_rows([self.row])[0]), (35, True, 2/35, 250, 0.5))

    def test_missing(self):
        self.assertEqual(metrics(dict(windows="M"*42)), (0, False, None, None, None))

    def test_failures(self):
        self.assertEqual(metrics(dict(windows="F"*42)), (42, True, 0, None, None))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate_rows([self.row, self.row])

    def test_inconsistent_control(self):
        with self.assertRaises(ValueError):
            validate_rows([self.row, dict(self.row, service="provider-b", windows="SS"+"X"*40, retries=0, retry_ok=0)])

    def test_invalid_input(self):
        for change in (dict(times_ms=[1]), dict(windows="S"), dict(service="=1"),
                       dict(drops=3), dict(checked_at="2023-01-13"), dict(retry_ok=2)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_rows([dict(self.row, **change)])
