import os
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from core import game as G
from tests import worlds  # noqa: E402
from world import living  # noqa: E402


class PlainMapTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def test_no_lake_and_nine_houses(self):
        grid = self.g.map.grid
        water = {(x, y) for y, row in enumerate(grid) for x, k in enumerate(row) if k == "w"}
        edge = [(x, y) for x, y in water if x in (0, 59) or y in (0, 51)]
        sea, todo = set(), edge
        while todo:
            x, y = todo.pop()
            if (x, y) in water and (x, y) not in sea:
                sea.add((x, y))
                todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        self.assertLess(len(water - sea), 8)  # no inland lake
        self.assertEqual(sum(row.count("h") + row.count("o") for row in grid), 9 * 12)

    def test_three_apple_trees_finish_s003(self):
        s = self.g.state
        living.board_action(s, "S003")
        for i in range(3):
            worlds.enter(self.g, G, living.OBJECTS[f"tree{i}"][1])
            self.g.player.x, self.g.player.y = living.OBJECTS[f"tree{i}"][1]
            self.g.close()
            self.g.talk()
        living.board_action(s, "S003")
        self.assertEqual(s.quests["S003"], "Completed")
        self.assertEqual(s.inv["apple"], 4)  # three harvested plus the reward

    def test_old_position_in_the_sea_loads_at_spawn(self):
        self.g.player.x, self.g.player.y = 40, 40
        self.g.save()
        self.g.new()
        self.g.load()
        self.assertEqual((self.g.player.x, self.g.player.y), G.SPAWN)


if __name__ == "__main__":
    unittest.main()
