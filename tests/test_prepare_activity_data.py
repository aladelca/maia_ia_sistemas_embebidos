from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.prepare_activity_data import assign_random_splits, match_source_pairs


class PrepareActivityDataTests(unittest.TestCase):
    def test_pairs_minor_filename_typo_when_match_is_unique(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            genre_dir = Path(temp_dir) / "reggaeton"
            genre_dir.mkdir()
            (genre_dir / "reggaeton_daikiti.wav").touch()
            (genre_dir / "reggaeton_dakiti.csv").touch()
            (genre_dir / "reggaeton_lalala.wav").touch()
            (genre_dir / "reggaeton_lalala.csv").touch()

            pairs = match_source_pairs(Path(temp_dir))

        self.assertEqual(len(pairs), 2)
        mapped = {pair.audio_path.stem: pair.motion_path.stem for pair in pairs}
        self.assertEqual(mapped["reggaeton_daikiti"], "reggaeton_dakiti")
        self.assertEqual(mapped["reggaeton_lalala"], "reggaeton_lalala")

    def test_split_is_reproducible_and_exactly_eighty_twenty(self) -> None:
        first = assign_random_splits(count=5, test_fraction=0.2, seed=42)
        second = assign_random_splits(count=5, test_fraction=0.2, seed=42)

        self.assertEqual(first, second)
        self.assertEqual(first.count("training"), 4)
        self.assertEqual(first.count("testing"), 1)


if __name__ == "__main__":
    unittest.main()
