from __future__ import annotations

import csv
import math
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_accelerometer import (
    MotionDataError,
    build_valid_spans,
    read_physics_toolbox_csv,
    resample_window,
    sample_non_overlapping_starts,
    sample_random_starts,
    write_edge_impulse_csv,
)


class PrepareAccelerometerTests(unittest.TestCase):
    def _write_recording(self, path: Path) -> None:
        with path.open("w", newline="", encoding="utf-8") as handle:
            handle.write("# sensor:linear_accelerometer\n")
            writer = csv.writer(handle)
            writer.writerow(["time", "ax", "ay", "az", "atotal"])

            # Six healthy seconds at 100 Hz.
            for index in range(600):
                timestamp = index / 100
                writer.writerow(
                    [timestamp, timestamp, timestamp * 2, -timestamp, abs(timestamp)]
                )

            # Simulate the Physics Toolbox failure: a large elapsed-time jump,
            # followed by different values sharing one timestamp.
            for index in range(50):
                writer.writerow([20.0, index, index + 1, index + 2, index + 3])

            # A second healthy six-second interval.
            for index in range(600):
                timestamp = 20.5 + index / 100
                writer.writerow(
                    [timestamp, timestamp, timestamp * 2, -timestamp, abs(timestamp)]
                )

    def test_timestamp_gaps_and_bursts_are_excluded_from_valid_spans(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "motion.csv"
            self._write_recording(source)

            recording = read_physics_toolbox_csv(source)
            spans = build_valid_spans(
                recording.samples,
                min_step_seconds=0.005,
                max_step_seconds=0.030,
                max_duplicate_count=3,
            )

        usable = [span for span in spans if span.duration_seconds >= 5]
        self.assertEqual(len(usable), 2)
        self.assertAlmostEqual(usable[0].start_seconds, 0.0, places=3)
        self.assertAlmostEqual(usable[0].end_seconds, 5.99, places=3)
        self.assertAlmostEqual(usable[1].start_seconds, 20.5, places=3)
        self.assertAlmostEqual(usable[1].end_seconds, 26.49, places=3)

    def test_resampled_window_has_edge_impulse_timestamps_and_three_axes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "motion.csv"
            output = Path(temp_dir) / "segment.csv"
            self._write_recording(source)
            recording = read_physics_toolbox_csv(source)
            span = build_valid_spans(recording.samples)[0]

            rows = resample_window(span, start_seconds=0.25, duration_seconds=5, rate_hz=100)
            write_edge_impulse_csv(output, rows)

            with output.open(newline="", encoding="utf-8") as handle:
                exported = list(csv.DictReader(handle))

        self.assertEqual(len(exported), 500)
        self.assertEqual(list(exported[0]), ["timestamp", "accX", "accY", "accZ"])
        self.assertEqual(int(exported[0]["timestamp"]), 0)
        self.assertEqual(int(exported[-1]["timestamp"]), 4990)
        self.assertTrue(math.isclose(float(exported[0]["accX"]), 0.25, abs_tol=1e-6))

    def test_random_starts_are_reproducible_and_stay_inside_valid_spans(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "motion.csv"
            self._write_recording(source)
            recording = read_physics_toolbox_csv(source)
            spans = build_valid_spans(recording.samples)

            first = sample_random_starts(spans, duration_seconds=5, count=50, seed=123)
            second = sample_random_starts(spans, duration_seconds=5, count=50, seed=123)

        self.assertEqual(first, second)
        self.assertEqual(len(first), 50)
        for start in first:
            self.assertTrue(
                any(
                    span.start_seconds <= start
                    and start + 5 <= span.end_seconds + 1e-9
                    for span in spans
                )
            )

    def test_non_overlapping_starts_are_reproducible_and_disjoint(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "motion.csv"
            self._write_recording(source)
            recording = read_physics_toolbox_csv(source)
            spans = build_valid_spans(recording.samples)

            first = sample_non_overlapping_starts(
                spans, duration_seconds=5, count=2, seed=123
            )
            second = sample_non_overlapping_starts(
                spans, duration_seconds=5, count=2, seed=123
            )

        self.assertEqual(first, second)
        self.assertEqual(len(first), 2)
        self.assertGreaterEqual(first[1] - first[0], 5)

    def test_non_overlapping_starts_reject_insufficient_capacity(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "motion.csv"
            self._write_recording(source)
            recording = read_physics_toolbox_csv(source)
            spans = build_valid_spans(recording.samples)

            with self.assertRaises(MotionDataError):
                sample_non_overlapping_starts(
                    spans, duration_seconds=5, count=3, seed=123
                )


if __name__ == "__main__":
    unittest.main()
