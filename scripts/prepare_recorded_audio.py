from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import unicodedata
import wave
from collections import Counter
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.create_edge_impulse_labels import create_labels_file  # noqa: E402
from scripts.prepare_activity_data import assign_random_splits  # noqa: E402
from scripts.prepare_audio import (  # noqa: E402
    convert_audio_to_wav,
    extract_wav_segment,
    non_overlapping_audio_starts,
    probe_audio_duration,
    sha256_file,
)
from scripts.validate_dataset import validate_audio_segment  # noqa: E402


def _slug(value: str) -> str:
    ascii_value = (
        unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    )
    normalized = "".join(
        character.lower() if character.isalnum() else " "
        for character in ascii_value
    )
    return "_".join(normalized.split())


def build_source_id(genre: str, recording_stem: str) -> str:
    return f"{_slug(genre)}_{_slug(recording_stem)}"


def _source_seed(global_seed: int, source_id: str) -> int:
    digest = hashlib.sha256(f"{global_seed}:{source_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def _discover_recordings(input_root: Path) -> list[tuple[str, Path]]:
    recordings: list[tuple[str, Path]] = []
    for genre_dir in sorted(path for path in input_root.iterdir() if path.is_dir()):
        files = sorted(
            path
            for path in genre_dir.iterdir()
            if path.is_file() and path.suffix.lower() == ".m4a"
        )
        recordings.extend((_slug(genre_dir.name), path) for path in files)
    if not recordings:
        raise ValueError(f"no M4A recordings found under {input_root}")
    return recordings


def _validate_dataset(
    output_root: Path,
    *,
    duration_seconds: float,
    sample_rate_hz: int,
    test_fraction: float,
) -> dict[str, object]:
    with (output_root / "manifest.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("generated manifest is empty")

    ids: set[str] = set()
    windows: dict[str, list[tuple[float, float]]] = {}
    source_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    label_counts: Counter[str] = Counter()
    for row in rows:
        segment_id = row["segment_id"]
        if segment_id in ids:
            raise ValueError(f"duplicate segment ID: {segment_id}")
        ids.add(segment_id)
        audio_path = output_root / row["audio_path"]
        validate_audio_segment(
            audio_path,
            duration_seconds=duration_seconds,
            sample_rate_hz=sample_rate_hz,
        )
        if sha256_file(audio_path) != row["audio_sha256"]:
            raise ValueError(f"checksum mismatch: {audio_path}")
        start = float(row["start_seconds"])
        windows.setdefault(row["source_id"], []).append(
            (start, start + duration_seconds)
        )
        source_counts[row["source_id"]] += 1
        split_counts[row["split"]] += 1
        label_counts[row["label"]] += 1

    for source_id, source_windows in windows.items():
        ordered = sorted(source_windows)
        for previous, current in zip(ordered, ordered[1:]):
            if current[0] < previous[1] - 1e-9:
                raise ValueError(
                    f"overlapping windows in {source_id}: {previous}, {current}"
                )
        expected_testing = round(len(ordered) * test_fraction)
        actual_testing = sum(
            row["split"] == "testing" and row["source_id"] == source_id
            for row in rows
        )
        if actual_testing != expected_testing:
            raise ValueError(
                f"unexpected testing count for {source_id}: {actual_testing}"
            )

    return {
        "total_segments": len(rows),
        "labels": dict(sorted(label_counts.items())),
        "splits": dict(sorted(split_counts.items())),
        "sources": dict(sorted(source_counts.items())),
    }


def prepare_recorded_audio(config: dict[str, object]) -> dict[str, object]:
    input_root = Path(str(config["input_dir"]))
    output_root = Path(str(config["output_dir"]))
    duration_seconds = float(config["segment_duration_seconds"])
    sample_rate_hz = int(config["audio_sample_rate_hz"])
    global_seed = int(config["random_seed"])
    test_fraction = float(config["test_fraction"])

    if output_root.exists():
        raise FileExistsError(f"{output_root} already exists")
    recordings = _discover_recordings(input_root)
    output_root.mkdir(parents=True)

    manifest_rows: list[dict[str, object]] = []
    source_reports: list[dict[str, object]] = []
    for genre, source_m4a in recordings:
        source_id = build_source_id(genre, source_m4a.stem)
        print(f"Preparing {source_id}...", flush=True)
        converted_relative = Path("fuentes_wav") / genre / f"{source_id}.wav"
        converted_path = output_root / converted_relative
        source_duration = probe_audio_duration(source_m4a)
        converted_duration = convert_audio_to_wav(
            source_m4a, converted_path, sample_rate_hz=sample_rate_hz
        )
        source_seed = _source_seed(global_seed, source_id)
        starts = non_overlapping_audio_starts(
            duration_seconds=converted_duration,
            window_seconds=duration_seconds,
            seed=source_seed,
        )
        splits = assign_random_splits(
            count=len(starts), test_fraction=test_fraction, seed=source_seed ^ 0x5EED
        )

        for number, (start, split) in enumerate(zip(starts, splits), start=1):
            segment_id = f"{source_id}_s{number:03d}"
            relative_path = Path("audio") / genre / f"{segment_id}.wav"
            destination = output_root / relative_path
            extract_wav_segment(
                converted_path,
                destination,
                start_seconds=start,
                duration_seconds=duration_seconds,
                sample_rate_hz=sample_rate_hz,
            )
            manifest_rows.append(
                {
                    "segment_id": segment_id,
                    "label": genre,
                    "source_id": source_id,
                    "start_seconds": f"{start:.3f}",
                    "duration_seconds": f"{duration_seconds:.3f}",
                    "split": split,
                    "audio_path": relative_path.as_posix(),
                    "audio_sample_rate_hz": sample_rate_hz,
                    "source_m4a": source_m4a.as_posix(),
                    "converted_wav": converted_relative.as_posix(),
                    "audio_sha256": sha256_file(destination),
                }
            )

        source_reports.append(
            {
                "source_id": source_id,
                "genre": genre,
                "source_m4a": source_m4a.as_posix(),
                "source_duration_seconds": round(source_duration, 6),
                "converted_duration_seconds": round(converted_duration, 6),
                "segments": len(starts),
                "training": splits.count("training"),
                "testing": splits.count("testing"),
                "unused_seconds": round(
                    converted_duration - len(starts) * duration_seconds, 6
                ),
            }
        )

    manifest_path = output_root / "manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(manifest_rows[0]))
        writer.writeheader()
        writer.writerows(manifest_rows)

    validation = _validate_dataset(
        output_root,
        duration_seconds=duration_seconds,
        sample_rate_hz=sample_rate_hz,
        test_fraction=test_fraction,
    )
    create_labels_file(
        manifest_path, modality="audio", output_path=output_root / "audio.labels"
    )
    report = {
        "configuration": config,
        "sources": source_reports,
        "validation": validation,
    }
    (output_root / "quality_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    label_counts = validation["labels"]
    split_counts = validation["splits"]
    (output_root / "README.md").write_text(
        "# Dataset de audio grabado\n\n"
        "Creado exclusivamente a partir de los seis archivos M4A nuevos.\n\n"
        f"- {validation['total_segments']} ventanas no solapadas de "
        f"{duration_seconds:g} s.\n"
        f"- WAV mono PCM 16-bit a {sample_rate_hz} Hz.\n"
        f"- Training: {split_counts.get('training', 0)}.\n"
        f"- Testing: {split_counts.get('testing', 0)}.\n"
        f"- Reggaeton: {label_counts.get('reggaeton', 0)}.\n"
        f"- Rock: {label_counts.get('rock', 0)}.\n"
        f"- Salsa: {label_counts.get('salsa', 0)}.\n"
        "- El split es reproducible con semilla 42 y se calcula por grabación.\n"
        "- Los audios originales y `data_preparada/` no fueron modificados.\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert M4A recordings and create an Edge Impulse audio dataset."
    )
    parser.add_argument(
        "--config", type=Path, default=Path("config/audio_m4a_dataset.json")
    )
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    report = prepare_recorded_audio(config)
    print(json.dumps(report["validation"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
