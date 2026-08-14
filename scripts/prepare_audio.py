from __future__ import annotations

import hashlib
import json
import math
import random
import subprocess
import wave
from pathlib import Path


class AudioPreparationError(RuntimeError):
    """Raised when FFmpeg cannot prepare an audio segment."""


class AudioTooShortError(AudioPreparationError):
    """Raised when a requested window falls outside its source audio."""


def probe_audio_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        return float(json.loads(result.stdout)["format"]["duration"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AudioPreparationError(f"could not determine duration of {path}") from exc


def convert_audio_to_wav(
    source: Path, destination: Path, *, sample_rate_hz: int
) -> float:
    """Convert an audio file to mono, 16-bit PCM WAV and return its duration."""

    if sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be positive")
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(sample_rate_hz),
            "-c:a",
            "pcm_s16le",
            str(destination),
        ],
        check=True,
    )
    with wave.open(str(destination), "rb") as converted:
        actual = (
            converted.getnchannels(),
            converted.getsampwidth(),
            converted.getframerate(),
        )
        if actual != (1, 2, sample_rate_hz):
            raise AudioPreparationError(
                f"unexpected WAV format for {destination}: {actual}"
            )
        frames = converted.getnframes()
    if frames == 0:
        raise AudioPreparationError(f"converted WAV is empty: {destination}")
    return frames / sample_rate_hz


def non_overlapping_audio_starts(
    *, duration_seconds: float, window_seconds: float, seed: int
) -> list[float]:
    """Return every full non-overlapping window with a reproducible offset."""

    if duration_seconds <= 0 or window_seconds <= 0:
        raise ValueError("duration and window must be positive")
    capacity = math.floor((duration_seconds + 1e-9) / window_seconds)
    if capacity == 0:
        raise AudioTooShortError(
            f"audio is {duration_seconds:.3f}s; window is {window_seconds:.3f}s"
        )
    slack_seconds = duration_seconds - capacity * window_seconds
    latest_offset_ms = max(0, math.floor(slack_seconds * 1_000 + 1e-9))
    offset_ms = random.Random(seed).randint(0, latest_offset_ms)
    return [
        offset_ms / 1_000 + index * window_seconds for index in range(capacity)
    ]


def extract_wav_segment(
    source: Path,
    destination: Path,
    *,
    start_seconds: float,
    duration_seconds: float,
    sample_rate_hz: int,
) -> None:
    source_duration = probe_audio_duration(source)
    if start_seconds < 0 or start_seconds + duration_seconds > source_duration + 0.001:
        raise AudioTooShortError(
            f"{source} is {source_duration:.3f}s, but the requested window is "
            f"{start_seconds:.3f}-{start_seconds + duration_seconds:.3f}s"
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-ss",
            f"{start_seconds:.3f}",
            "-t",
            f"{duration_seconds:.3f}",
            "-ac",
            "1",
            "-ar",
            str(sample_rate_hz),
            "-c:a",
            "pcm_s16le",
            str(destination),
        ],
        check=True,
    )

    with wave.open(str(destination), "rb") as prepared:
        expected_frames = round(duration_seconds * sample_rate_hz)
        actual = (
            prepared.getnchannels(),
            prepared.getsampwidth(),
            prepared.getframerate(),
            prepared.getnframes(),
        )
        expected = (1, 2, sample_rate_hz, expected_frames)
        if actual != expected:
            raise AudioPreparationError(
                f"unexpected WAV format for {destination}: {actual}, expected {expected}"
            )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
