import math, os, sys, tempfile, unittest
from pathlib import Path
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
import config
from core.camera import Camera
from core.game import Game
from core.input import route, to_internal, viewport
from entities.player import Player
from ui.joystick import Joystick

CX, CY = config.JOY_CENTER
R = config.JOY_RADIUS
SIZES = [(320, 180), (960, 540), (1280, 720), (2400, 1080), (2048, 1536), (720, 1600), (801, 451)]


def touch(joy, kind, fid, internal, size):
    v = viewport(size)
    x = (v.x + internal[0] * v.w / config.WIDTH) / size[0]
    y = (v.y + internal[1] * v.h / config.HEIGHT) / size[1]
    route(pygame.event.Event(kind, touch_id=7, finger_id=fid, x=x, y=y), joy, size)


class JoystickTest(unittest.TestCase):
    def test_analog_strength(self):
        for pull, expected in [(0.1, 0), (0.2, 0), (0.6, 0.5), (1.0, 1), (3.0, 1)]:
            j = Joystick()
            j.down(1, (CX, CY))
            j.move(1, (CX + R * pull, CY))
            self.assertAlmostEqual(j.dx, expected, msg=pull)

    def test_direction_and_diagonal_normalised(self):
        for deg in range(0, 360, 15):
            j = Joystick()
            j.down(1, (CX, CY))
            a = math.radians(deg)
            j.move(1, (CX + math.cos(a) * 80, CY + math.sin(a) * 80))
            self.assertAlmostEqual(math.hypot(j.dx, j.dy), 1)
            self.assertAlmostEqual(math.atan2(j.dy, j.dx), math.atan2(math.sin(a), math.cos(a)))

    def test_other_finger_never_releases(self):
        j, size = Joystick(), (2400, 1080)
        touch(j, pygame.FINGERDOWN, 0, (CX + R, CY), size)
        touch(j, pygame.FINGERDOWN, 1, (CX, CY), size)
        touch(j, pygame.FINGERMOTION, 1, (CX - R, CY), size)
        touch(j, pygame.FINGERUP, 1, (CX - R, CY), size)
        route(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(0, 0), touch=True), j, size)
        self.assertEqual(j.pid, (7, 0))
        self.assertAlmostEqual(j.dx, 1, 3)
        touch(j, pygame.FINGERUP, 0, (CX, CY), size)
        self.assertIsNone(j.pid)


class ViewportTest(unittest.TestCase):
    def test_fit_and_touch_mapping(self):
        for w, h in SIZES:
            v = viewport((w, h))
            self.assertTrue(pygame.Rect(0, 0, w, h).contains(v), (w, h))
            self.assertAlmostEqual(v.w / v.h, 16 / 9, delta=0.01)
            for got, want in zip(to_internal(v.topleft, (w, h)) + to_internal(v.bottomright, (w, h)),
                                 (0, 0, 320, 180)):
                self.assertAlmostEqual(got, want)
            j = Joystick()
            touch(j, pygame.FINGERDOWN, 0, (CX + R, CY), (w, h))
            self.assertAlmostEqual(j.dx, 1, 2, (w, h))

    def test_zero_size_does_not_crash(self):
        to_internal((0, 0), (0, 0))


class CameraTest(unittest.TestCase):
    def test_follow_and_clamp(self):
        c = Camera()
        for target, want in [((480, 320), (320, 230)), ((0, 0), (0, 0)), ((5000, 5000), (640, 460))]:
            c.follow(*target)
            self.assertEqual((c.x, c.y), want)


class PlayerTest(unittest.TestCase):
    def test_speed_follows_analog_and_delta_time(self):
        p = Player(100, 100)
        p.update(1.0, 0.5, 0)
        self.assertAlmostEqual(p.x, 100 + config.PLAYER_SPEED * 0.5)
        a, b = Player(100, 100), Player(100, 100)
        a.update(0.5, 0.6, 0.8)
        for _ in range(50):
            b.update(0.01, 0.6, 0.8)
        self.assertAlmostEqual(a.x, b.x)
        self.assertAlmostEqual(math.hypot(a.x - 100, a.y - 100), config.PLAYER_SPEED * 0.5)

    def test_bounds_and_animation_state(self):
        p = Player(10, 10)
        p.update(5, -1, -1)
        self.assertEqual((p.x, p.y, p.moving), (6, 8, True))
        p.update(5, 1000, 1000)
        self.assertEqual((p.x, p.y), (config.WORLD_W - 6, config.WORLD_H - 8))
        p.update(0.1, 0, 0)
        self.assertFalse(p.moving)


class GameTest(unittest.TestCase):
    def test_integration(self):
        tmp = tempfile.TemporaryDirectory()  # never touch the real save
        self.addCleanup(tmp.cleanup)
        g = Game(Path(tmp.name) / "save.json")
        g.new()
        self.assertEqual(os.environ["SDL_IOS_ORIENTATIONS"], "LandscapeLeft LandscapeRight")
        size = g.window.get_size()
        x = g.player.x
        touch(g.joystick, pygame.FINGERDOWN, 0, (CX + R, CY), size)
        g.update(0.5)
        g.draw()
        self.assertGreater(g.player.x, x + 34)
        g.handle(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.assertIsNone(g.joystick.pid)


if __name__ == "__main__":
    unittest.main()
