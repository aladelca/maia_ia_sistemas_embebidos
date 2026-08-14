from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import random
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.prepare_accelerometer import (  # noqa: E402
    MotionSpan,
    build_valid_spans,
    find_span_for_window,
    non_overlapping_capacity,
    read_physics_toolbox_csv,
    resample_window,
    sample_non_overlapping_starts,
    sample_random_starts,
    write_edge_impulse_csv,
)
from scripts.prepare_audio import (  # noqa: E402
    extract_wav_segment,
    probe_audio_duration,
    sha256_file,
)
from scripts.validate_dataset import validate_prepared_dataset  # noqa: E402


@dataclass(frozen=True)
class SourcePair:
    genre: str
    source_id: str
    audio_path: Path
    motion_path: Path


def _slug(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return "_".join(
        part for part in "".join(char.lower() if char.isalnum() else " " for char in ascii_value).split()
    )


def _track_name(path: Path, genre: str) -> str:
    stem = _slug(path.stem)
    prefix = f"{_slug(genre)}_"
    return stem[len(prefix) :] if stem.startswith(prefix) else stem


def match_source_pairs(data_root: Path) -> list[SourcePair]:
    pairs: list[SourcePair] = []
    for genre_dir in sorted(path for path in data_root.iterdir() if path.is_dir()):
        audio_files = sorted(genre_dir.glob("*.wav"))
        motion_files = sorted(genre_dir.glob("*.csv"))
        if len(audio_files) != len(motion_files):
            raise ValueError(
                f"{genre_dir} has {len(audio_files)} WAV files and "
                f"{len(motion_files)} CSV files"
            )
        remaining = set(motion_files)
        for audio_path in audio_files:
            audio_name = _track_name(audio_path, genre_dir.name)
            ranked = sorted(
                (
                    difflib.SequenceMatcher(
                        None, audio_name, _track_name(candidate, genre_dir.name)
                    ).ratio(),
                    candidate,
                )
                for candidate in remaining
            )
            if not ranked or ranked[-1][0] < 0.85:
                raise ValueError(f"could not match {audio_path} to a motion CSV")
            score, motion_path = ranked[-1]
            if len(ranked) > 1 and score - ranked[-2][0] < 0.05:
                raise ValueError(f"ambiguous motion CSV match for {audio_path}")
            remaining.remove(motion_path)
            canonical_track = _track_name(motion_path, genre_dir.name)
            source_id = f"{_slug(genre_dir.name)}_{canonical_track}"
            pairs.append(
                SourcePair(
                    genre=_slug(genre_dir.name),
                    source_id=source_id,
                    audio_path=audio_path,
                    motion_path=motion_path,
                )
            )
    if not pairs:
        raise ValueError(f"no WAV/CSV source pairs found under {data_root}")
    return pairs


def _source_seed(global_seed: int, source_id: str) -> int:
    digest = hashlib.sha256(f"{global_seed}:{source_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def assign_random_splits(
    *, count: int, test_fraction: float, seed: int
) -> list[str]:
    if count < 2:
        raise ValueError("at least two segments are required for a split")
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be between zero and one")
    test_count = round(count * test_fraction)
    if test_count == 0 or test_count == count:
        raise ValueError("test_fraction leaves an empty training or testing set")
    testing = set(random.Random(seed).sample(range(count), test_count))
    return ["testing" if index in testing else "training" for index in range(count)]


def _limit_spans_to_audio(spans: list[MotionSpan], audio_duration: float) -> list[MotionSpan]:
    limited: list[MotionSpan] = []
    for span in spans:
        samples = tuple(
            sample for sample in span.samples if sample.timestamp_seconds <= audio_duration
        )
        if len(samples) >= 2:
            limited.append(MotionSpan(samples))
    return limited


def prepare_dataset(config: dict[str, object]) -> dict[str, object]:
    input_root = Path(str(config["input_dir"]))
    output_root = Path(str(config["output_dir"]))
    duration_seconds = float(config["segment_duration_seconds"])
    segments_setting = config["segments_per_song"]
    use_all_available = str(segments_setting).lower() == "all"
    segments_per_song = None if use_all_available else int(segments_setting)
    global_seed = int(config["random_seed"])
    audio_rate_hz = int(config["audio_sample_rate_hz"])
    motion_rate_hz = int(config["motion_sample_rate_hz"])
    min_step = float(config["valid_dt_min_seconds"])
    max_step = float(config["valid_dt_max_seconds"])
    sampling_strategy = str(config.get("sampling_strategy", "random"))
    test_fraction = float(config.get("test_fraction", 0.2))

    if output_root.exists():
        raise FileExistsError(
            f"{output_root} already exists; move it aside before regenerating the dataset"
        )
    output_root.mkdir(parents=True)

    manifest_rows: list[dict[str, object]] = []
    reports: list[dict[str, object]] = []
    expected_segments_by_source: dict[str, int] = {}
    pairs = match_source_pairs(input_root)

    for pair in pairs:
        print(f"Preparing {pair.source_id}...", flush=True)
        audio_duration = probe_audio_duration(pair.audio_path)
        recording = read_physics_toolbox_csv(pair.motion_path)
        spans = build_valid_spans(
            recording.samples,
            min_step_seconds=min_step,
            max_step_seconds=max_step,
            max_duplicate_count=3,
        )
        spans = _limit_spans_to_audio(spans, audio_duration)
        source_seed = _source_seed(global_seed, pair.source_id)
        requested_count = (
            non_overlapping_capacity(spans, duration_seconds=duration_seconds)
            if use_all_available
            else segments_per_song
        )
        if requested_count is None:
            raise AssertionError("segment count was not resolved")
        if sampling_strategy == "random_non_overlapping":
            starts = sample_non_overlapping_starts(
                spans,
                duration_seconds=duration_seconds,
                count=requested_count,
                seed=source_seed,
            )
        elif sampling_strategy == "random":
            starts = sample_random_starts(
                spans,
                duration_seconds=duration_seconds,
                count=requested_count,
                seed=source_seed,
            )
        else:
            raise ValueError(f"unknown sampling_strategy: {sampling_strategy}")
        splits = assign_random_splits(
            count=len(starts),
            test_fraction=test_fraction,
            seed=source_seed ^ 0x5EED,
        )
        expected_segments_by_source[pair.source_id] = len(starts)

        for segment_number, (start_seconds, split) in enumerate(
            zip(starts, splits), start=1
        ):
            segment_id = f"{pair.source_id}_s{segment_number:03d}"
            audio_relative = Path("audio") / pair.genre / f"{segment_id}.wav"
            motion_relative = (
                Path("acelerometro") / pair.genre / f"{segment_id}.csv"
            )
            audio_output = output_root / audio_relative
            motion_output = output_root / motion_relative

            span = find_span_for_window(spans, start_seconds, duration_seconds)
            rows = resample_window(
                span,
                start_seconds=start_seconds,
                duration_seconds=duration_seconds,
                rate_hz=motion_rate_hz,
            )
            write_edge_impulse_csv(motion_output, rows)
            extract_wav_segment(
                pair.audio_path,
                audio_output,
                start_seconds=start_seconds,
                duration_seconds=duration_seconds,
                sample_rate_hz=audio_rate_hz,
            )

            manifest_rows.append(
                {
                    "segment_id": segment_id,
                    "label": pair.genre,
                    "source_id": pair.source_id,
                    "start_seconds": f"{start_seconds:.3f}",
                    "duration_seconds": f"{duration_seconds:.3f}",
                    "split": split,
                    "audio_path": audio_relative.as_posix(),
                    "motion_path": motion_relative.as_posix(),
                    "audio_sample_rate_hz": audio_rate_hz,
                    "motion_sample_rate_hz": motion_rate_hz,
                    "source_audio": pair.audio_path.as_posix(),
                    "source_motion": pair.motion_path.as_posix(),
                    "audio_sha256": sha256_file(audio_output),
                    "motion_sha256": sha256_file(motion_output),
                }
            )

        reports.append(
            {
                "source_id": pair.source_id,
                "genre": pair.genre,
                "audio_duration_seconds": round(audio_duration, 6),
                "motion_final_timestamp_seconds": round(
                    recording.final_timestamp_seconds, 6
                ),
                "motion_raw_rows": len(recording.samples),
                "motion_nominal_rate_hz": round(recording.nominal_rate_hz, 3),
                "valid_intervals_seconds": [
                    [round(span.start_seconds, 3), round(span.end_seconds, 3)]
                    for span in spans
                    if span.duration_seconds >= duration_seconds
                ],
                "generated_segments": len(starts),
                "training_segments": splits.count("training"),
                "testing_segments": splits.count("testing"),
            }
        )

    manifest_path = output_root / "manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(manifest_rows[0]))
        writer.writeheader()
        writer.writerows(manifest_rows)

    quality_report = {
        "configuration": config,
        "sources": reports,
        "totals": {
            "source_pairs": len(pairs),
            "paired_segments": len(manifest_rows),
            "audio_files": len(manifest_rows),
            "motion_files": len(manifest_rows),
        },
    }
    (output_root / "quality_report.json").write_text(
        json.dumps(quality_report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    segment_summary = (
        "- Se exportaron todas las ventanas seguras no solapadas disponibles.\n"
        if use_all_available
        else f"- {segments_per_song} fragmentos aleatorios por canción.\n"
    )
    (output_root / "README.md").write_text(
        "# Data preparada para RitmoEdge\n\n"
        f"- {len(pairs)} canciones emparejadas.\n"
        + segment_summary
        +
        f"- Duración por fragmento: {duration_seconds:g} s.\n"
        f"- Audio: WAV mono PCM 16-bit a {audio_rate_hz} Hz.\n"
        f"- Movimiento: CSV `timestamp,accX,accY,accZ` a {motion_rate_hz} Hz.\n"
        "- Los WAV y CSV con el mismo `segment_id` usan exactamente el mismo inicio.\n"
        f"- Split aleatorio reproducible: {(1 - test_fraction):.0%} Training y "
        f"{test_fraction:.0%} Testing por canción.\n"
        "- Se excluyeron ventanas que cruzan huecos o timestamps corruptos.\n"
        "- Ningún corte se solapa con otro corte de la misma canción.\n",
        encoding="utf-8",
    )

    label_counts = validate_prepared_dataset(
        output_root,
        duration_seconds=duration_seconds,
        audio_rate_hz=audio_rate_hz,
        motion_rate_hz=motion_rate_hz,
        segments_per_song=segments_per_song,
        expected_segments_by_source=expected_segments_by_source,
        test_fraction=test_fraction,
        require_non_overlapping=(sampling_strategy == "random_non_overlapping"),
        require_balanced_labels=not use_all_available,
    )
    quality_report["validated_label_counts"] = label_counts
    (output_root / "quality_report.json").write_text(
        json.dumps(quality_report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return quality_report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare synchronized audio and accelerometer data for RitmoEdge."
    )
    parser.add_argument(
        "--config", type=Path, default=Path("config/dataset.json")
    )
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    report = prepare_dataset(config)
    print(json.dumps(report["totals"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
