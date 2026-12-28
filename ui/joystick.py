import math
import pygame
import config


class Joystick:
    def __init__(self):
        self.cx, self.cy = config.JOY_CENTER
        self.r = config.JOY_RADIUS
        self.layer = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self.release()

    def release(self):
        self.pid = None
        self.dx = self.dy = 0.0

    def down(self, pid, pos):
        if self.pid is None and math.dist(pos, (self.cx, self.cy)) <= self.r * 1.5:
            self.pid = pid
            self.move(pid, pos)

    def move(self, pid, pos):
        if pid != self.pid:
            return
        x, y = (pos[0] - self.cx) / self.r, (pos[1] - self.cy) / self.r
        length = math.hypot(x, y)
        if length <= config.JOY_DEADZONE:
            self.dx = self.dy = 0.0
            return
        # Analog: strength rises from 0 at the deadzone edge to 1 at the rim.
        # The vector length is capped at 1, so diagonals are never faster.
        strength = min(1.0, (length - config.JOY_DEADZONE) / (1 - config.JOY_DEADZONE))
        self.dx, self.dy = x / length * strength, y / length * strength

    def up(self, pid, pos=None):
        if pid == self.pid:
            self.release()

    def draw(self, surface, opacity=0.7):
        active = self.pid is not None
        self.layer.fill((0, 0, 0, 0))
        pygame.draw.circle(self.layer, (20, 20, 30, int(130 * opacity)), (self.cx, self.cy), self.r)
        knob = (self.cx + self.dx * self.r * 0.6, self.cy + self.dy * self.r * 0.6)
        pygame.draw.circle(self.layer, (255, 255, 255, int(255 * opacity) if active else int(160 * opacity)), knob, 10)
        surface.blit(self.layer, (0, 0))
