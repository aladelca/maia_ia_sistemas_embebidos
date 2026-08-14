from __future__ import annotations

import csv
import tempfile
import unittest
import wave
from pathlib import Path

from scripts.validate_dataset import DatasetValidationError, validate_motion_segment


class ValidateDatasetTests(unittest.TestCase):
    def _write_motion(self, path: Path, rows: int, step_ms: int = 10) -> None:
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["timestamp", "accX", "accY", "accZ"])
            for index in range(rows):
                writer.writerow([index * step_ms, 0.1, 0.2, 0.3])

    def test_accepts_exact_five_second_100_hz_motion_segment(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "motion.csv"
            self._write_motion(path, rows=500)
            validate_motion_segment(path, duration_seconds=5, sample_rate_hz=100)

    def test_rejects_incorrect_number_of_motion_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "motion.csv"
            self._write_motion(path, rows=499)
            with self.assertRaises(DatasetValidationError):
                validate_motion_segment(path, duration_seconds=5, sample_rate_hz=100)


if __name__ == "__main__":
    unittest.main()
