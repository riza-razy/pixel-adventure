import os, sys, tempfile, unittest
from pathlib import Path
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import game as G
from tests import worlds
from world import living


class V3(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def test_side_quests_pay_once_and_survive_save(self):
        s = self.g.state
        for q in list(living.SIDE)[:5]:
            living.board_action(s, q)
        for _, pos in living.OBJECTS.values():
            worlds.enter(self.g, G, pos)
            self.g.player.x, self.g.player.y = pos
            self.g.close()
            self.g.talk()
        for q in living.SIDE:
            living.board_action(s, q)
        self.assertTrue(all(s.quests[q] == "Completed" for q in list(living.SIDE)[:5]))
        gold = s.gold
        for q in list(living.SIDE)[:5]:
            living.board_action(s, q)
        living.interact(s, "chest_lake")
        self.assertEqual(s.gold, gold)
        self.g.save()
        self.g.new()
        self.g.load()
        self.assertEqual(self.g.state.gold, gold)

    def test_leash_and_return(self):
        e = self.g.enemies[0]
        free = lambda x, y: False
        seen, far = set(), 0
        for _ in range(600):
            e.update(0.05, e.x - 50, e.y, free)
            seen.add(e.state)
            far = max(far, abs(e.x - e.home[0]))
        self.assertLess(far, 120)
        self.assertTrue({"chase", "return"} <= seen)

    def test_day_night_and_dust(self):
        self.assertEqual((living.darkness(0), living.darkness(living.DAY / 2)), (0, 130))
        self.g.player.moving = True
        for _ in range(100):
            self.g.effects.update(0.05, self.g.player)
        self.assertTrue(0 < len(self.g.effects.dust) <= 12)

    def test_camera_eases(self):
        x = self.g.camera.x
        self.g.camera.follow(900, 344, 0.016)
        self.assertTrue(x < self.g.camera.x < 640)

    def test_new_screens_draw_and_fit(self):
        for screen in (self.g.board, self.g.side_log, self.g.close):
            screen()
            self.g.effects.clock = 120
            self.g.draw()
            for rect, _, _ in (self.g.screen or ("", (), []))[2]:
                self.assertTrue(self.g.canvas.get_rect().contains(rect))


if __name__ == "__main__":
    unittest.main()
