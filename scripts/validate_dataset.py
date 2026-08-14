from __future__ import annotations

import csv
import math
import wave
from collections import Counter
from pathlib import Path


class DatasetValidationError(ValueError):
    """Raised when prepared data violates an activity invariant."""


def validate_motion_segment(
    path: Path, *, duration_seconds: float, sample_rate_hz: int
) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        expected_header = ["timestamp", "accX", "accY", "accZ"]
        if reader.fieldnames != expected_header:
            raise DatasetValidationError(
                f"{path} has header {reader.fieldnames}; expected {expected_header}"
            )
        rows = list(reader)

    expected_rows = round(duration_seconds * sample_rate_hz)
    if len(rows) != expected_rows:
        raise DatasetValidationError(
            f"{path} has {len(rows)} rows; expected {expected_rows}"
        )
    for index, row in enumerate(rows):
        expected_timestamp = round(index * 1_000 / sample_rate_hz)
        try:
            timestamp = int(row["timestamp"])
            axes = [float(row[name]) for name in ("accX", "accY", "accZ")]
        except (TypeError, ValueError) as exc:
            raise DatasetValidationError(f"{path} has an invalid row {index + 2}") from exc
        if timestamp != expected_timestamp:
            raise DatasetValidationError(
                f"{path} row {index + 2} has timestamp {timestamp}; "
                f"expected {expected_timestamp}"
            )
        if not all(math.isfinite(value) for value in axes):
            raise DatasetValidationError(f"{path} row {index + 2} has non-finite data")


def validate_audio_segment(
    path: Path, *, duration_seconds: float, sample_rate_hz: int
) -> None:
    with wave.open(str(path), "rb") as audio:
        actual = (
            audio.getnchannels(),
            audio.getsampwidth(),
            audio.getframerate(),
            audio.getnframes(),
        )
    expected = (1, 2, sample_rate_hz, round(duration_seconds * sample_rate_hz))
    if actual != expected:
        raise DatasetValidationError(
            f"{path} has WAV properties {actual}; expected {expected}"
        )


def validate_prepared_dataset(
    output_root: Path,
    *,
    duration_seconds: float,
    audio_rate_hz: int,
    motion_rate_hz: int,
    segments_per_song: int | None,
    expected_segments_by_source: dict[str, int] | None = None,
    test_fraction: float | None = None,
    require_non_overlapping: bool = False,
    require_balanced_labels: bool = True,
) -> dict[str, int]:
    manifest_path = output_root / "manifest.csv"
    if not manifest_path.is_file():
        raise DatasetValidationError(f"missing {manifest_path}")
    with manifest_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise DatasetValidationError("manifest is empty")

    per_source: Counter[str] = Counter()
    per_label: Counter[str] = Counter()
    segment_ids: set[str] = set()
    starts_by_source: dict[str, set[str]] = {}
    windows_by_source: dict[str, list[tuple[float, float]]] = {}
    splits_by_source: dict[str, Counter[str]] = {}
    for row in rows:
        segment_id = row["segment_id"]
        if segment_id in segment_ids:
            raise DatasetValidationError(f"duplicate segment_id {segment_id}")
        segment_ids.add(segment_id)
        source_id = row["source_id"]
        starts = starts_by_source.setdefault(source_id, set())
        if row["start_seconds"] in starts:
            raise DatasetValidationError(
                f"duplicate start {row['start_seconds']} in source {source_id}"
            )
        starts.add(row["start_seconds"])
        try:
            start_seconds = float(row["start_seconds"])
            row_duration = float(row["duration_seconds"])
        except (TypeError, ValueError) as exc:
            raise DatasetValidationError(
                f"invalid timing metadata for {segment_id}"
            ) from exc
        windows_by_source.setdefault(source_id, []).append(
            (start_seconds, start_seconds + row_duration)
        )
        split = row["split"]
        if split not in {"training", "testing", "unassigned"}:
            raise DatasetValidationError(f"invalid split {split} for {segment_id}")
        splits_by_source.setdefault(source_id, Counter())[split] += 1

        audio_path = output_root / row["audio_path"]
        motion_path = output_root / row["motion_path"]
        if not audio_path.is_file() or not motion_path.is_file():
            raise DatasetValidationError(f"missing pair for {segment_id}")
        validate_audio_segment(
            audio_path,
            duration_seconds=duration_seconds,
            sample_rate_hz=audio_rate_hz,
        )
        validate_motion_segment(
            motion_path,
            duration_seconds=duration_seconds,
            sample_rate_hz=motion_rate_hz,
        )
        per_source[source_id] += 1
        per_label[row["label"]] += 1

    expected_counts = expected_segments_by_source or {
        source: segments_per_song for source in per_source
    }
    incorrect_sources = {
        source: count
        for source, count in per_source.items()
        if expected_counts.get(source) != count
    }
    if incorrect_sources:
        raise DatasetValidationError(
            f"unexpected segment counts per source: {incorrect_sources}"
        )
    if require_non_overlapping:
        for source_id, windows in windows_by_source.items():
            ordered = sorted(windows)
            for previous, current in zip(ordered, ordered[1:]):
                if current[0] < previous[1] - 1e-9:
                    raise DatasetValidationError(
                        f"overlapping windows in {source_id}: {previous} and {current}"
                    )
    if test_fraction is not None:
        for source_id, split_counts in splits_by_source.items():
            source_total = expected_counts.get(source_id)
            if source_total is None:
                raise DatasetValidationError(
                    f"missing expected count for {source_id}"
                )
            expected_testing = round(source_total * test_fraction)
            expected_training = source_total - expected_testing
            actual = (
                split_counts["training"],
                split_counts["testing"],
            )
            expected = (expected_training, expected_testing)
            if actual != expected:
                raise DatasetValidationError(
                    f"unexpected split for {source_id}: {actual}; expected {expected}"
                )
    if require_balanced_labels and len(set(per_label.values())) != 1:
        raise DatasetValidationError(f"labels are not balanced: {dict(per_label)}")
    return dict(sorted(per_label.items()))
