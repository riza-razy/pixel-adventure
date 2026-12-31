import os
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from core import game as G
from tests import worlds  # noqa: E402


class QuestTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def talk(self, pos):
        worlds.enter(self.g, G, pos)
        self.g.player.x, self.g.player.y = pos
        self.g.close()
        self.g.talk()

    def kill(self, kind):
        e = next(e for e in self.g.enemies if e.kind == kind and e.hp > 0)
        worlds.enter(self.g, G, enemy=e)
        while e.hp > 0:
            worlds.enter(self.g, G, enemy=e)
            self.g.player.x, self.g.player.y = e.x, e.y
            self.g.cooldown, self.g.stamina = 0, 100
            self.g.attack()

    def test_only_forest_monsters_count(self):
        self.kill("Cave Bat")
        self.kill("Cave Guardian")
        self.assertEqual(self.g.state.flags["kills"], 0)
        self.kill("Forest Slime")
        self.assertEqual(self.g.state.flags["kills"], 1)

    def test_reward_shown_and_progress_survives_load(self):
        elder = G.NPCS["Elder"][0]
        self.talk(elder)
        self.talk(G.NPCS["Traveler"][0])
        self.talk(elder)  # accept Q002
        self.g.save()
        self.g.new()
        self.g.load()
        self.assertEqual(self.g.state.status("Q002"), "Active")
        self.g.state.add("apple", 5)
        self.talk(elder)
        self.assertIn("+20 gold", self.g.screen[1][0])

    def test_cave_chest_locked_before_q005(self):
        self.talk(G.CHEST)
        self.assertEqual(self.g.state.flags["secret"], 0)
        self.assertIn("terkunci", self.g.note)


if __name__ == "__main__":
    unittest.main()
