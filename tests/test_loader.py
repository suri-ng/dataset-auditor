import tempfile
import unittest
from pathlib import Path

import pandas as pd

from auditor.loader import load_csv


class CsvLoaderTest(unittest.TestCase):
    def test_loads_valid_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            path.write_text("name,value\nalpha,1\nbeta,2\n", encoding="utf-8")

            df = load_csv(path)

        self.assertEqual(df.columns.tolist(), ["name", "value"])
        self.assertEqual(len(df), 2)

    def test_missing_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.csv"

            with self.assertRaisesRegex(FileNotFoundError, "File not found"):
                load_csv(path)

    def test_non_csv_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.txt"
            path.write_text("value\n1\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "must be a CSV file"):
                load_csv(path)

    def test_empty_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"
            path.write_text("", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "CSV file is empty"):
                load_csv(path)

    def test_header_only_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "header.csv"
            path.write_text("value\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "contains no data rows"):
                load_csv(path)

    def test_invalid_utf8_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            path.write_bytes(b"value\n\xff\n")

            with self.assertRaisesRegex(ValueError, "UTF-8 encoding"):
                load_csv(path)

    def test_malformed_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "malformed.csv"
            path.write_text("name,value\n\"unterminated,1\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "parsed correctly"):
                load_csv(path)


if __name__ == "__main__":
    unittest.main()
