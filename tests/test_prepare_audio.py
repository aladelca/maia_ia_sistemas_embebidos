from __future__ import annotations

import math
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from scripts.prepare_audio import (
    AudioTooShortError,
    convert_audio_to_wav,
    extract_wav_segment,
    non_overlapping_audio_starts,
)


class PrepareAudioTests(unittest.TestCase):
    def _write_stereo_wav(self, path: Path, duration_seconds: float) -> None:
        sample_rate = 48_000
        frame_count = round(duration_seconds * sample_rate)
        with wave.open(str(path), "wb") as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            frames = bytearray()
            for index in range(frame_count):
                value = round(2_000 * math.sin(2 * math.pi * 440 * index / sample_rate))
                frames.extend(struct.pack("<hh", value, value))
            output.writeframes(frames)

    def test_extracts_exact_five_second_mono_pcm_segment(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "source.wav"
            output = Path(temp_dir) / "segment.wav"
            self._write_stereo_wav(source, duration_seconds=6)

            extract_wav_segment(
                source,
                output,
                start_seconds=1,
                duration_seconds=5,
                sample_rate_hz=44_100,
            )

            with wave.open(str(output), "rb") as prepared:
                self.assertEqual(prepared.getnchannels(), 1)
                self.assertEqual(prepared.getsampwidth(), 2)
                self.assertEqual(prepared.getframerate(), 44_100)
                self.assertEqual(prepared.getnframes(), 220_500)

    def test_rejects_window_that_exceeds_source_duration(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "source.wav"
            output = Path(temp_dir) / "segment.wav"
            self._write_stereo_wav(source, duration_seconds=2)

            with self.assertRaises(AudioTooShortError):
                extract_wav_segment(
                    source,
                    output,
                    start_seconds=0,
                    duration_seconds=5,
                    sample_rate_hz=44_100,
                )

    def test_non_overlapping_audio_starts_use_all_available_windows(self) -> None:
        first = non_overlapping_audio_starts(
            duration_seconds=12.4, window_seconds=5, seed=42
        )
        second = non_overlapping_audio_starts(
            duration_seconds=12.4, window_seconds=5, seed=42
        )

        self.assertEqual(first, second)
        self.assertEqual(len(first), 2)
        self.assertGreaterEqual(first[1] - first[0], 5)
        self.assertLessEqual(first[-1] + 5, 12.4)

    def test_converts_source_to_mono_pcm_wav(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "source.wav"
            destination = Path(temp_dir) / "converted.wav"
            self._write_stereo_wav(source, duration_seconds=1)

            convert_audio_to_wav(source, destination, sample_rate_hz=16_000)

            with wave.open(str(destination), "rb") as converted:
                actual = (
                    converted.getnchannels(),
                    converted.getsampwidth(),
                    converted.getframerate(),
                    converted.getnframes(),
                )
            self.assertEqual(actual, (1, 2, 16_000, 16_000))


if __name__ == "__main__":
    unittest.main()
