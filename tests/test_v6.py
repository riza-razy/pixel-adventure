import os, sys, tempfile, unittest
from pathlib import Path
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
import config
from core import game as G
from systems import save
from world import living


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "save.json"
        self.g = G.Game(self.path)
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def labels(self, g=None):
        return [r[1] for r in (g or self.g).screen[2]]

    def press(self, label):
        next(a for _, l, a in self.g.screen[2] if l == label)()

    def back(self):
        self.g.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_AC_BACK))

    def kill(self, e):
        self.g.set_world("cave" if e.kind.startswith("Cave") else "plain")
        while e.hp > 0:
            self.g.player.x, self.g.player.y = e.x, e.y
            self.g.cooldown, self.g.stamina = 0, 100
            self.g.attack()


class SaveRecovery(Base):
    def two_saves(self):
        for gold in (11, 22):
            self.g.state.gold = gold
            self.g.save()

    def test_recovery_restores_main_file(self):
        self.two_saves()
        self.path.write_text("{rusak")
        self.assertEqual(save.load(self.path)[0].gold, 11)
        self.assertTrue(self.path.exists())
        self.assertIn("Continue", self.labels(G.Game(self.path)))

    def test_continue_offered_with_only_prev(self):
        self.two_saves()
        self.path.unlink()
        g = G.Game(self.path)
        self.assertIn("Continue", self.labels(g))
        g.load()
        self.assertEqual(g.state.gold, 11)

    def test_parseable_but_invalid_file_never_replaces_prev(self):
        self.two_saves()
        self.path.write_text('{"version": 9}')
        self.g.save()
        self.assertEqual(save._read(self.path.with_suffix(".prev"))[0].gold, 11)


class DataLoss(Base):
    def saved(self):
        return save.load(self.path)[0]

    def test_autosave_on_background_and_timer(self):
        self.g.state.gold = 5
        self.g.handle(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.assertEqual(self.saved().gold, 5)
        self.g.close()
        self.g.state.gold = 6
        self.g.update(G.AUTOSAVE + 1)
        self.assertEqual(self.saved().gold, 6)

    def test_autosave_after_shop_and_kill(self):
        self.g.state.gold = 20
        self.g.shop()
        self.press("Beli Health Potion (15g)")
        self.assertEqual(self.saved().inv, {"potion": 1})
        self.g.close()
        self.kill(self.g.enemies[0])
        self.assertIn("foe0", self.saved().taken)

    def test_title_screen_never_overwrites(self):
        self.g.state.gold = 50
        self.g.save()
        g = G.Game(self.path)
        g.handle(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        g.handle(pygame.event.Event(pygame.QUIT))
        self.assertEqual(self.saved().gold, 50)

    def test_main_menu_needs_confirmation_and_saves(self):
        self.g.state.gold = 9
        self.g.pause()
        self.g.state.gold = 10
        self.press("Main Menu")
        self.assertEqual(self.g.screen[0], "Kembali ke menu?")
        self.press("Ya, simpan")
        self.assertFalse(self.g.playing)
        self.assertEqual(self.saved().gold, 10)

    def test_death_is_not_saved(self):
        self.g.state.gold = 3
        self.assertTrue(self.g.autosave())
        self.g.state.hp = 0
        self.g.autosave()
        self.assertEqual(self.saved().hp, 100)


class BackButton(Base):
    def test_pause_shop_and_title(self):
        self.back()
        self.assertEqual(self.g.screen[0], "PAUSE")
        self.back()
        self.assertIsNone(self.g.screen)
        self.g.shop()
        self.back()
        self.assertIsNone(self.g.screen)
        self.g.main_menu()
        self.back()
        self.assertEqual(self.g.screen[0], "Keluar game?")
        self.back()
        self.assertIn("New Game", self.labels())
        self.assertTrue(self.g.running)

    def test_submenu_returns_to_parent(self):
        self.g.pause()
        self.press("Settings")
        self.back()
        self.assertEqual(self.g.screen[0], "PAUSE")

    def test_android_hint(self):
        self.assertEqual(os.environ["SDL_ANDROID_TRAP_BACK_BUTTON"], "1")


class Quest4(Base):
    def test_only_forest_monsters_count(self):
        for e in self.g.enemies[4:]:  # guardian and both bats
            self.kill(e)
        self.assertEqual(self.g.state.flags["kills"], 0)
        for e in self.g.enemies[:4]:
            self.kill(e)
        self.assertEqual(self.g.state.flags["kills"], 4)


class Gameplay(Base):
    def test_unequip_from_inventory(self):
        s = self.g.state
        s.inv, s.equip = {"iron_sword": 1}, ["iron_sword"]
        self.g.inventory()
        self.g.screen[2][0][2]()
        self.assertEqual((s.equip, s.damage, s.inv), ([], 10, {"iron_sword": 1}))

    def test_facing(self):
        p = self.g.player
        for move, name in (((1, 0), "right"), ((-1, 0), "left"), ((0, -1), "up"), ((0, 1), "down")):
            p.update(0.01, *move)
            self.assertEqual(p.facing, name)
            p.draw(self.g.canvas, self.g.camera, attack=0.1, hurt=0.2)

    def test_death_animation_then_menu(self):
        self.g.player.x, self.g.player.y = self.g.enemies[0].x, self.g.enemies[0].y
        self.g.state.hp = 1
        self.g.update(0.02)
        self.assertGreater(self.g.death, 0)
        self.g.tap(self.g.screen[2][0][0].center)
        self.back()
        self.assertEqual(self.g.screen[0], "GAME OVER")
        self.g.draw()
        self.g.update(G.DEATH)
        self.assertEqual(self.g.death, 0)
        self.g.draw()

    def test_enemy_cannot_see_through_walls_but_retaliates(self):
        e = self.g.enemies[0]
        wall = lambda x, y: e.home[0] + 15 < x < e.home[0] + 25
        e.update(0.01, e.x + 40, e.y, wall)
        self.assertEqual(e.state, "patrol")
        e.hurt(1, e.x + 10, e.y, wall)
        e.update(0.01, e.x + 40, e.y, wall)
        self.assertEqual(e.state, "chase")

    def test_long_dialog_wraps(self):
        self.g.panel("x", [("OK", self.g.close)], ["kata " * 80])
        self.assertGreater(len(self.g.screen[1]), 1)
        for line in self.g.screen[1]:
            self.assertLessEqual(self.g.font.size(line)[0], 304)

    def test_five_regions(self):
        self.assertEqual(len(living.REGIONS), 5)
        self.assertIn("Lembah Rahasia", living.REGIONS)


if __name__ == "__main__":
    unittest.main()
