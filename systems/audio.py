"""Effects are synthesised in code; the background song is one bundled mp3."""
from array import array
from pathlib import Path
import pygame

RATE = 44100
SONG = Path(__file__).resolve().parent.parent / "assets" / "sounds" / "greenwood_theme.mp3"
SFX = {"walk": (90,), "attack": (330, 220), "hit": (160, 110), "defeat": (300, 200, 100),
       "pickup": (660, 990), "talk": (440, 520), "quest": (523, 659, 784, 1047), "click": (800,)}
TUNE = (262, 0, 330, 0, 392, 330, 294, 0, 262, 0, 349, 0, 440, 392, 330, 0)


class Audio:
    def __init__(self):
        self.sounds, self.music, self.streaming = {}, None, False
        try:
            pygame.mixer.init(RATE, -16, 2, 1024)
            self.channels = pygame.mixer.get_init()[2]
            self.sounds = {k: self.tone(v, 0.06) for k, v in SFX.items()}
        except pygame.error:
            self.sounds = {}
            return
        self.streaming = self._start_song()
        if not self.streaming:  # keep some music if this device cannot decode mp3
            self.music = self.tone(TUNE, 0.3)
            self.music.play(loops=-1)

    def _start_song(self):
        """Started once per game; scene and world changes never restart it."""
        try:
            pygame.mixer.music.load(str(SONG))
            pygame.mixer.music.play(loops=-1)
            return True
        except (pygame.error, OSError) as error:
            print(f"Greenwood: song not played: {error}", flush=True)
            return False

    def tone(self, notes, seconds):
        data = array("h")
        for f in notes:
            n = int(RATE * seconds)
            for i in range(n):
                v = 0 if not f else int((4000 if (i * f * 2 // RATE) % 2 else -4000) * (1 - i / n))
                data.extend([v] * self.channels)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def apply(self, s):
        master = s["master"] if s.get("audio", "on") == "on" else 0
        for sound in self.sounds.values():
            sound.set_volume(master * s["sfx"] / 10000)
        if self.streaming:
            pygame.mixer.music.set_volume(master * s["music"] / 10000)
        if self.music:
            self.music.set_volume(master * s["music"] / 20000)

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()
