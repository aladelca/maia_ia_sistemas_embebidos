from __future__ import annotations

import unittest

from scripts.prepare_recorded_audio import build_source_id


class PrepareRecordedAudioTests(unittest.TestCase):
    def test_builds_ascii_source_id_from_genre_and_recording(self) -> None:
        self.assertEqual(
            build_source_id("salsa", "me_hace_daño_verte_recorded"),
            "salsa_me_hace_dano_verte_recorded",
        )


if __name__ == "__main__":
    unittest.main()
