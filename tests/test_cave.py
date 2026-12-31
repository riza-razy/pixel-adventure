import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from core import game as G  # noqa: E402


class CaveTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def use(self, pos):
        self.g.player.x, self.g.player.y = pos
        self.g.close()
        self.g.talk()

    def test_enter_and_leave_keeps_progress(self):
        g = self.g
        g.state.add("potion", 2)
        g.state.quests["Q001"] = "Active"
        outside = (G.DOOR[0] + 4, G.DOOR[1] + 6)
        self.use(outside)
        self.assertEqual(g.world, "cave")
        self.assertFalse(g.map.blocked(g.player.x, g.player.y))
        self.assertEqual({e.kind for e in g.local_enemies()}, {"Cave Guardian", "Cave Bat"})
        self.use(G.cave_map.EXIT)
        self.assertEqual((g.world, (g.player.x, g.player.y)), ("plain", outside))
        self.assertFalse(g.map.blocked(*outside))
        self.assertEqual((g.state.inv["potion"], g.state.quests["Q001"]), (2, "Active"))

    def test_door_is_usable_from_walkable_ground(self):
        self.assertFalse(self.g.map.blocked(G.DOOR[0], G.DOOR[1]))
        self.assertTrue(self.g.map.blocked(G.DOOR[0], G.DOOR[1] - 24))

    def test_save_and_load_in_both_worlds(self):
        g = self.g
        for world in ("plain", "cave"):
            if world == "cave":
                self.use(G.DOOR)
                g.player.x, g.player.y = 240, 160
            pos = (g.player.x, g.player.y)
            g.save()
            g.new()
            g.load()
            self.assertEqual((g.world, (g.player.x, g.player.y)), (world, pos))
        self.use(G.cave_map.EXIT)
        self.assertEqual((g.world, (g.player.x, g.player.y)), ("plain", G.DOOR))

    def test_old_saves_load_on_the_plain(self):
        for version in (1, 2):
            self.g.save()
            data = json.loads(self.g.save_path.read_text())
            data["version"] = version
            del data["world"], data["outside"]
            self.g.save_path.write_text(json.dumps(data))
            self.g.new()
            self.g.load()
            self.assertEqual(self.g.world, "plain")

    def test_cave_content_does_not_overlap(self):
        spots = [G.CHEST, G.cave_map.EXIT] + [G.living.OBJECTS[i][1] for i in G.CAVE_OBJECTS]
        spots += [(x, y) for k, x, y in G.FOES if k.startswith("Cave")]
        for i, a in enumerate(spots):
            for b in spots[i + 1:]:
                self.assertGreater(max(abs(a[0] - b[0]), abs(a[1] - b[1])), 44, (a, b))


if __name__ == "__main__":
    unittest.main()
