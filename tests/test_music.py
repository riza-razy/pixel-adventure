import os
import unittest
from unittest import mock

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402
import config  # noqa: E402
from systems import audio, settings  # noqa: E402


class MusicTests(unittest.TestCase):
    def test_song_loops_once_and_follows_settings(self):
        pygame.init()
        with mock.patch("pygame.mixer.music.play", wraps=pygame.mixer.music.play) as play:
            a = audio.Audio()
            options = dict(settings.DEFAULTS, master=100, music=50)
            a.apply(options)
            a.apply(options)
        play.assert_called_once_with(loops=-1)
        self.assertTrue(a.streaming)
        self.assertAlmostEqual(pygame.mixer.music.get_volume(), 0.5, delta=0.02)
        a.apply(dict(options, audio="off"))
        self.assertEqual(pygame.mixer.music.get_volume(), 0)

    def test_missing_song_falls_back(self):
        with mock.patch.object(audio, "SONG", audio.SONG.with_name("none.mp3")):
            self.assertFalse(audio.Audio().streaming)

    def test_versions_agree(self):
        with open("buildozer.spec") as spec:
            self.assertIn(f"\nversion = {config.VERSION}\n", spec.read())
        self.assertEqual(config.VERSION, "0.5.5")


if __name__ == "__main__":
    unittest.main()
