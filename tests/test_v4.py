import os, sys, tempfile, unittest
from pathlib import Path
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from core import game as G
from tests import worlds
from systems import save
from systems.state import ITEMS
from ui import assets
from world import living


class V4(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def test_assets_load(self):
        names = [n.lower() for n in G.NPCS] + [k.split()[-1].lower() for k, _, _ in G.FOES] + list(ITEMS)
        for name in names + ["rookie", "grass", "water", "chest", "chest_open", "board"]:
            self.assertIsNotNone(assets.image(name), name)

    def test_every_side_quest_can_finish(self):
        g, s = self.g, self.g.state
        for q in living.SIDE:
            living.board_action(s, q)
        for pos in [p for _, p in living.OBJECTS.values()] + [G.NPCS[n][0] for n in G.HINTS]:
            worlds.enter(g, G, pos)
            g.player.x, g.player.y = pos
            g.close()
            g.talk()
        for left, top, right, bottom in living.REGIONS.values():
            living.discover(s, (left + right) / 2, (top + bottom) / 2)
        for e in g.enemies[4:]:
            worlds.enter(g, G, enemy=e)
            g.player.x, g.player.y = e.x, e.y
            worlds.enter(self.g, G, enemy=e)
            while e.hp > 0:
                g.cooldown, g.stamina = 0, 100
                g.attack()
        for q in living.SIDE:
            living.board_action(s, q)
        self.assertEqual([q for q in living.SIDE if s.quests[q] != "Completed"], [])
        self.assertEqual(living.explored(s), 100)
        g.save()
        state, _ = save.load(g.save_path)
        self.assertEqual((state.inv, state.taken, state.quests), (s.inv, s.taken, s.quests))

    def test_old_save_loads(self):
        self.g.save_path.write_text('{"version":1,"pos":[480,344],"state":{"hp":50,"gold":9,"inv":{"apple":1},'
                                    '"equip":[],"quests":{"Q001":"Active"},"flags":{"met":0,"kills":0,"secret":0},"taken":["apple0"]}}')
        self.assertEqual(save.load(self.g.save_path)[0].gold, 9)

    def test_screens(self):
        self.g.state.inv = {k: 1 for k in ITEMS}
        for screen in (self.g.map_screen, self.g.side_log, self.g.board, self.g.inventory, self.g.pause):
            screen()
            self.g.draw()
            for rect, _, _ in self.g.screen[2]:
                self.assertTrue(pygame.Rect(0, 0, 320, 180).contains(rect), self.g.screen[0])


if __name__ == "__main__":
    unittest.main()
