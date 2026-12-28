import hashlib, os, sys, tempfile, unittest
from pathlib import Path
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import game as G

ICON_SHA = "1e6c00f8128ab0f2a0ebf75d70e61c85d1fe75a3b6322afc88fbcdc007575a76"


class V7(unittest.TestCase):
    def test_game_over_fades_after_fall(self):
        with tempfile.TemporaryDirectory() as tmp:
            g = G.Game(Path(tmp) / "save.json")
            g.new()
            g.player.x, g.player.y = g.enemies[0].x, g.enemies[0].y
            g.state.hp = 1
            g.update(0.02)
            g.update(G.DEATH)
            self.assertEqual((g.death, g.fade), (0, G.FADE))

    def test_official_icon_wired_and_unchanged(self):
        icon = ROOT / "assets" / "branding" / "greenwood_chronicles_icon.png"
        self.assertEqual(hashlib.sha256(icon.read_bytes()).hexdigest(), ICON_SHA)
        spec = (ROOT / "buildozer.spec").read_text()
        self.assertIn("icon.filename = %(source.dir)s/assets/branding/greenwood_chronicles_icon.png", spec)
        self.assertIn("presplash.filename", spec)

    def test_spec_has_no_empty_values(self):
        for line in (ROOT / "buildozer.spec").read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                self.assertTrue(line.split("=", 1)[1].strip(), line)


if __name__ == "__main__":
    unittest.main()
