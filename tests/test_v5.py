import os, sys, tempfile, unittest
from pathlib import Path
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from core import game as G
from systems import save
from ui import atlas


class V5(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def test_pauses_when_app_leaves(self):
        for event in (pygame.event.Event(pygame.WINDOWFOCUSLOST),
                      pygame.event.Event(pygame.APP_WILLENTERBACKGROUND),
                      pygame.event.Event(pygame.KEYDOWN, key=pygame.K_AC_BACK)):
            self.g.close()
            self.g.handle(event)
            self.assertEqual(self.g.screen[0], "PAUSE")

    def test_all_item_labels_fit(self):
        self.g.state.inv = {k: 99 for k in G.ITEMS}
        self.g.state.equip = ["iron_sword", "shield", "charm"]
        for screen in (self.g.inventory, self.g.shop):
            screen()
            for rect, label, _ in self.g.screen[2]:
                for part in self.g.label_lines(label, rect.w):
                    self.assertLessEqual(self.g.font.size(part)[0], rect.w, part)

    def test_previous_save_recovers(self):
        self.g.state.gold = 11
        self.g.save()
        self.g.state.gold = 22
        self.g.save()
        self.g.save_path.write_text("{rusak")
        self.assertEqual(save.load(self.g.save_path)[0].gold, 11)
        self.assertTrue(self.g.save_path.with_suffix(".bak").exists())

    def test_audio_toggle_and_credits(self):
        self.g.options["audio"] = "off"
        self.g.apply_settings()
        self.assertTrue(all(s.get_volume() == 0 for s in self.g.audio.sounds.values()))
        self.g.credits()
        self.g.draw()

    def test_release_assets(self):
        root = Path(__file__).resolve().parent.parent
        icon = pygame.image.load(str(root / "assets" / "branding" / "greenwood_chronicles_icon.png"))
        splash = root / "assets" / "atlas" / "greenwood_splash_1920x1080.png"
        self.assertEqual(icon.get_width(), icon.get_height())
        self.assertGreaterEqual(icon.get_width(), 512)
        self.assertTrue(splash.is_file())
        self.assertTrue(atlas.load())
        self.assertEqual(set(atlas._sheets), set(atlas.FILES))

    def test_long_session(self):
        for i in range(3000):
            self.g.state.hp = 100
            self.g.text(f"n{i}", (0, 0))
            self.g.update(1 / 60)
        self.assertLessEqual(len(self.g.texts), 201)


if __name__ == "__main__":
    unittest.main()
