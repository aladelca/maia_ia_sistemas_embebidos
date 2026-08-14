from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def create_labels_file(
    manifest_path: Path, *, modality: str, output_path: Path
) -> dict[str, int]:
    path_column = {"audio": "audio_path", "motion": "motion_path"}.get(modality)
    if path_column is None:
        raise ValueError("modality must be 'audio' or 'motion'")

    with manifest_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("manifest is empty")

    files: list[dict[str, object]] = []
    counts = {"training": 0, "testing": 0}
    for row in rows:
        category = row["split"]
        if category not in counts:
            raise ValueError(
                f"segment {row['segment_id']} has unsupported split {category}"
            )
        source_path = Path(row[path_column])
        absolute_source = manifest_path.parent / source_path
        if not absolute_source.is_file():
            raise FileNotFoundError(absolute_source)
        files.append(
            {
                "path": source_path.as_posix(),
                "category": category,
                "label": {"type": "label", "label": row["label"]},
                "metadata": {
                    "segment_id": row["segment_id"],
                    "source_id": row["source_id"],
                    "start_seconds": row["start_seconds"],
                },
            }
        )
        counts[category] += 1

    output_path.write_text(
        json.dumps({"version": 1, "files": files}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create an Edge Impulse uploader info.labels file."
    )
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--modality", choices=("audio", "motion"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    counts = create_labels_file(
        args.manifest, modality=args.modality, output_path=args.output
    )
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
