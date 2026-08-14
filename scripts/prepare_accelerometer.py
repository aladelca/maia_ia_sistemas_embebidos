from __future__ import annotations

import bisect
import csv
import math
import random
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


class MotionDataError(ValueError):
    """Raised when an accelerometer recording cannot be prepared safely."""


@dataclass(frozen=True)
class MotionSample:
    timestamp_seconds: float
    acc_x: float
    acc_y: float
    acc_z: float


@dataclass(frozen=True)
class MotionRecording:
    path: Path
    samples: tuple[MotionSample, ...]
    nominal_rate_hz: float
    final_timestamp_seconds: float


@dataclass(frozen=True)
class MotionSpan:
    samples: tuple[MotionSample, ...]

    @property
    def start_seconds(self) -> float:
        return self.samples[0].timestamp_seconds

    @property
    def end_seconds(self) -> float:
        return self.samples[-1].timestamp_seconds

    @property
    def duration_seconds(self) -> float:
        return self.end_seconds - self.start_seconds


def read_physics_toolbox_csv(path: Path) -> MotionRecording:
    samples: list[MotionSample] = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        first_line = handle.readline()
        if not first_line.startswith("#"):
            handle.seek(0)
        reader = csv.DictReader(handle)
        required = {"time", "ax", "ay", "az"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise MotionDataError(
                f"{path} must contain the columns time, ax, ay and az"
            )

        for line_number, row in enumerate(reader, start=3):
            try:
                values = [float(row[name]) for name in ("time", "ax", "ay", "az")]
            except (TypeError, ValueError) as exc:
                raise MotionDataError(
                    f"{path}:{line_number} contains a non-numeric sensor value"
                ) from exc
            if not all(math.isfinite(value) for value in values):
                raise MotionDataError(
                    f"{path}:{line_number} contains a non-finite sensor value"
                )
            samples.append(MotionSample(*values))

    if len(samples) < 2:
        raise MotionDataError(f"{path} does not contain enough samples")
    if samples[0].timestamp_seconds < 0:
        raise MotionDataError(f"{path} starts with a negative timestamp")

    positive_steps = [
        current.timestamp_seconds - previous.timestamp_seconds
        for previous, current in zip(samples, samples[1:])
        if current.timestamp_seconds > previous.timestamp_seconds
        and current.timestamp_seconds - previous.timestamp_seconds <= 0.05
    ]
    if not positive_steps:
        raise MotionDataError(f"{path} has no usable timestamp cadence")
    nominal_step = statistics.median(positive_steps)
    nominal_rate_hz = 1.0 / nominal_step

    return MotionRecording(
        path=path,
        samples=tuple(samples),
        nominal_rate_hz=nominal_rate_hz,
        final_timestamp_seconds=samples[-1].timestamp_seconds,
    )


@dataclass(frozen=True)
class _TimestampGroup:
    sample: MotionSample
    count: int


def _group_equal_timestamps(samples: Sequence[MotionSample]) -> list[_TimestampGroup]:
    groups: list[_TimestampGroup] = []
    index = 0
    while index < len(samples):
        timestamp = samples[index].timestamp_seconds
        grouped: list[MotionSample] = []
        while index < len(samples) and samples[index].timestamp_seconds == timestamp:
            grouped.append(samples[index])
            index += 1
        groups.append(
            _TimestampGroup(
                sample=MotionSample(
                    timestamp,
                    statistics.fmean(item.acc_x for item in grouped),
                    statistics.fmean(item.acc_y for item in grouped),
                    statistics.fmean(item.acc_z for item in grouped),
                ),
                count=len(grouped),
            )
        )
    return groups


def build_valid_spans(
    samples: Sequence[MotionSample],
    *,
    min_step_seconds: float = 0.005,
    max_step_seconds: float = 0.030,
    max_duplicate_count: int = 3,
) -> list[MotionSpan]:
    """Return only intervals with trustworthy, near-100 Hz timestamps.

    Physics Toolbox can emit a large elapsed-time jump followed by many distinct
    readings with the same (or almost the same) timestamp. Large duplicate
    groups and cadence outside the accepted range split the recording; they are
    never interpolated across.
    """

    if min_step_seconds <= 0 or max_step_seconds <= min_step_seconds:
        raise ValueError("invalid timestamp cadence limits")

    groups = _group_equal_timestamps(samples)
    spans: list[MotionSpan] = []
    current: list[MotionSample] = []

    def finish_current() -> None:
        if len(current) >= 2:
            spans.append(MotionSpan(tuple(current)))
        current.clear()

    for group in groups:
        if group.count > max_duplicate_count:
            finish_current()
            continue

        sample = group.sample
        if current:
            step = sample.timestamp_seconds - current[-1].timestamp_seconds
            if not min_step_seconds <= step <= max_step_seconds:
                finish_current()
        current.append(sample)
    finish_current()
    return spans


def _eligible_start_ranges(
    spans: Sequence[MotionSpan], duration_seconds: float
) -> list[tuple[MotionSpan, float, float]]:
    ranges: list[tuple[MotionSpan, float, float]] = []
    for span in spans:
        latest_start = span.end_seconds - duration_seconds
        if latest_start >= span.start_seconds:
            ranges.append((span, span.start_seconds, latest_start))
    return ranges


def sample_random_starts(
    spans: Sequence[MotionSpan],
    *,
    duration_seconds: float,
    count: int,
    seed: int,
) -> list[float]:
    if duration_seconds <= 0 or count <= 0:
        raise ValueError("duration and count must be positive")
    ranges = _eligible_start_ranges(spans, duration_seconds)
    if not ranges:
        raise MotionDataError(
            f"no trustworthy interval is at least {duration_seconds:g} seconds long"
        )

    # Sampling is weighted by the amount of valid start time in each interval.
    weights = [max(end - start, 0.001) for _, start, end in ranges]
    rng = random.Random(seed)
    starts: list[float] = []
    seen_milliseconds: set[int] = set()
    attempts = 0
    while len(starts) < count:
        attempts += 1
        if attempts > count * 10_000:
            raise MotionDataError("could not generate enough unique random windows")
        span, start, end = rng.choices(ranges, weights=weights, k=1)[0]
        del span
        candidate = start if end == start else rng.uniform(start, end)
        candidate_ms = round(candidate * 1_000)
        candidate = candidate_ms / 1_000
        if candidate_ms in seen_milliseconds or candidate > end + 1e-9:
            continue
        seen_milliseconds.add(candidate_ms)
        starts.append(candidate)
    return sorted(starts)


def sample_non_overlapping_starts(
    spans: Sequence[MotionSpan],
    *,
    duration_seconds: float,
    count: int,
    seed: int,
) -> list[float]:
    """Select reproducible random windows that never overlap.

    Each valid span is first packed into disjoint slots. A random offset within
    the unused slack keeps the selection from always starting at the boundary;
    the requested number of slots is then sampled without replacement.
    """

    if duration_seconds <= 0 or count <= 0:
        raise ValueError("duration and count must be positive")

    rng = random.Random(seed)
    candidates: list[float] = []
    for span in spans:
        capacity = math.floor(
            (span.duration_seconds + 1e-9) / duration_seconds
        )
        if capacity == 0:
            continue
        slack = span.duration_seconds - capacity * duration_seconds
        offset = 0.0 if slack <= 0 else rng.uniform(0.0, slack)
        first_start_ms = round((span.start_seconds + offset) * 1_000)
        latest_first_ms = math.floor(
            (span.end_seconds - capacity * duration_seconds) * 1_000 + 1e-9
        )
        first_start_ms = min(first_start_ms, latest_first_ms)
        duration_ms = round(duration_seconds * 1_000)
        candidates.extend(
            (first_start_ms + index * duration_ms) / 1_000
            for index in range(capacity)
        )

    if len(candidates) < count:
        raise MotionDataError(
            f"only {len(candidates)} non-overlapping windows of "
            f"{duration_seconds:g} seconds are available; requested {count}"
        )
    return sorted(rng.sample(candidates, count))


def non_overlapping_capacity(
    spans: Sequence[MotionSpan], *, duration_seconds: float
) -> int:
    if duration_seconds <= 0:
        raise ValueError("duration must be positive")
    return sum(
        math.floor((span.duration_seconds + 1e-9) / duration_seconds)
        for span in spans
    )


def find_span_for_window(
    spans: Sequence[MotionSpan], start_seconds: float, duration_seconds: float
) -> MotionSpan:
    for span in spans:
        if (
            span.start_seconds <= start_seconds
            and start_seconds + duration_seconds <= span.end_seconds + 1e-9
        ):
            return span
    raise MotionDataError(
        f"window {start_seconds:.3f}-{start_seconds + duration_seconds:.3f}s "
        "crosses an unsafe timestamp interval"
    )


def _interpolate(
    samples: Sequence[MotionSample], timestamp: float
) -> tuple[float, float, float]:
    timestamps = [sample.timestamp_seconds for sample in samples]
    right = bisect.bisect_left(timestamps, timestamp)
    if right == 0:
        sample = samples[0]
        return sample.acc_x, sample.acc_y, sample.acc_z
    if right == len(samples):
        sample = samples[-1]
        return sample.acc_x, sample.acc_y, sample.acc_z
    after = samples[right]
    before = samples[right - 1]
    if after.timestamp_seconds == timestamp:
        return after.acc_x, after.acc_y, after.acc_z
    fraction = (timestamp - before.timestamp_seconds) / (
        after.timestamp_seconds - before.timestamp_seconds
    )
    return tuple(
        before_value + fraction * (after_value - before_value)
        for before_value, after_value in zip(
            (before.acc_x, before.acc_y, before.acc_z),
            (after.acc_x, after.acc_y, after.acc_z),
        )
    )


def resample_window(
    span: MotionSpan,
    *,
    start_seconds: float,
    duration_seconds: float,
    rate_hz: int,
) -> list[tuple[int, float, float, float]]:
    if rate_hz <= 0:
        raise ValueError("rate_hz must be positive")
    if start_seconds < span.start_seconds - 1e-9:
        raise MotionDataError("window starts before the valid span")
    if start_seconds + duration_seconds > span.end_seconds + 1e-9:
        raise MotionDataError("window ends after the valid span")

    row_count = round(duration_seconds * rate_hz)
    rows: list[tuple[int, float, float, float]] = []
    for index in range(row_count):
        relative_ms = round(index * 1_000 / rate_hz)
        timestamp = start_seconds + index / rate_hz
        acc_x, acc_y, acc_z = _interpolate(span.samples, timestamp)
        rows.append((relative_ms, acc_x, acc_y, acc_z))
    return rows


def write_edge_impulse_csv(
    path: Path, rows: Iterable[tuple[int, float, float, float]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "accX", "accY", "accZ"])
        for timestamp_ms, acc_x, acc_y, acc_z in rows:
            writer.writerow(
                [
                    timestamp_ms,
                    f"{acc_x:.6f}",
                    f"{acc_y:.6f}",
                    f"{acc_z:.6f}",
                ]
            )
