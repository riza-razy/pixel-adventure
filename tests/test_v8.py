
import io, os, struct, sys, tarfile, tempfile, unittest, zipfile
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import game as G
from tools import check_apk


class V8(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def test_back_returns_to_pause_only_when_opened_from_pause(self):
        g = self.g

        for screen in (g.inventory, g.log, g.side_log, g.map_screen):
            g.pause()
            screen()
            g.back_button()
            self.assertEqual(g.screen[0], "PAUSE")

            g.close()
            screen()
            g.back_button()
            self.assertIsNone(g.screen)

    def test_new_game_archives_old_save(self):
        self.g.state.gold = 123
        self.g.autosave()

        for _ in range(2):
            self.g.start_over()
            self.g.autosave()

        self.assertIn(
            '"gold": 123',
            self.g.save_path.with_suffix(".old1").read_text()
        )

    def test_autosave_skips_near_death(self):
        g = self.g
        g.autosave()
        before = g.save_path.read_text()

        g.state.hp, g.enemies[0].state = 10, "attack"
        g.autosave()

        self.assertEqual(g.save_path.read_text(), before)

        g.autosave(force=True)
        self.assertNotEqual(g.save_path.read_text(), before)

    def test_alignment_checker(self):
        for align, bad in ((16384, 0), (4096, 1)):
            elf = bytearray(120)
            elf[:6] = b"\x7fELF\x02\x01"

            # ELF e_machine: ARM64 / AArch64 = 183
            struct.pack_into("<H", elf, 18, 183)

            struct.pack_into("<Q", elf, 32, 64)
            struct.pack_into("<HH", elf, 54, 56, 1)
            struct.pack_into("<I", elf, 64, 1)
            struct.pack_into("<Q", elf, 112, align)

            data = io.BytesIO()

            with zipfile.ZipFile(data, "w") as z:
                z.writestr(
                    "lib/arm64-v8a/a.so",
                    bytes(elf)
                )

            self.assertEqual(
                len(check_apk.check(data)[1]),
                bad
            )

            inner = io.BytesIO()

            # p4a ships a gzipped tar bundle named *.so
            with tarfile.open(fileobj=inner, mode="w:gz") as tar:
                info = tarfile.TarInfo("mod.so")
                info.size = len(elf)
                tar.addfile(info, io.BytesIO(bytes(elf)))

            with zipfile.ZipFile(data, "w") as z:
                z.writestr(
                    "lib/arm64-v8a/libpybundle.so",
                    inner.getvalue()
                )

            self.assertEqual(
                check_apk.check(data)[:2],
                (
                    1,
                    ["lib/arm64-v8a/libpybundle.so/mod.so"] * bad
                )
            )


if __name__ == "__main__":
    unittest.main()
