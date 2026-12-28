import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from core import game as G
from systems import audio, save


class V2(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "save.json"
        self.g = G.Game(self.path)
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def test_invulnerability_and_knockback(self):
        g, e = self.g, self.g.enemies[0]
        g.player.x, g.player.y = e.x, e.y
        g.update(0.02)
        hp = g.state.hp
        e.cooldown = 0
        g.update(0.02)
        self.assertEqual(g.state.hp, hp)
        g.player.x -= 8
        x = e.x
        g.attack()
        self.assertGreater(e.x, x)
        stamina = g.stamina
        g.attack()  # cooldown
        self.assertEqual(g.stamina, stamina)

    def test_enemy_states(self):
        e = self.g.enemies[0]
        for dx, state in ((0, "attack"), (40, "chase"), (500, "patrol")):
            e.reset()
            e.update(0.01, e.x + dx, e.y, self.g.map.blocked)
            self.assertEqual(e.state, state)

    def test_apples_regrow(self):
        s = self.g.state
        s.taken = [f"apple{i}" for i in range(7)]
        self.g.regrow_apples()
        self.assertEqual(s.taken, [])

    def test_settings_persist_and_reject_junk(self):
        self.g.options["size"] = 32
        G.settings.save(self.g.settings_path, self.g.options)
        self.assertEqual(G.Game(self.path).joystick.r, 32)
        self.g.settings_path.write_text("[1]")
        self.assertEqual(G.Game(self.path).joystick.r, 26)

    def test_audio_fallback(self):
        with mock.patch("pygame.mixer.init", side_effect=pygame.error):
            a = audio.Audio()
        a.play("hit")
        a.apply(self.g.options)
        self.assertEqual(a.sounds, {})

    def test_bad_saves_keep_every_backup(self):
        for text in ("{", json.dumps({"version": 9})):
            self.path.write_text(text)
            self.assertIsNone(save.load(self.path))
        self.assertEqual(len(list(Path(self.dir.name).glob("save.bak*"))), 2)

    def test_version1_save_and_confirm(self):
        self.g.save()
        data = json.loads(self.path.read_text())
        data["version"] = 1
        self.path.write_text(json.dumps(data))
        self.assertIsNotNone(save.load(self.path))
        self.g.confirm_new()
        self.assertEqual(self.g.screen[0], "Mulai baru?")

    def test_menus_fit_and_tap(self):
        g = self.g
        g.state.inv = {k: 1 for k in ("apple", "potion", "iron_sword", "shield", "rare_gem", "old_sword")}
        for screen in (g.inventory, g.shop, g.log, g.pause, lambda: g.settings_menu(g.pause)):
            screen()
            g.draw()
            for rect, _, _ in g.screen[2]:
                self.assertTrue(g.canvas.get_rect().contains(rect), g.screen[0])
        self.assertTrue(g.tap(g.screen[2][0][0].center))


if __name__ == "__main__":
    unittest.main()
