import pygame
import config
from ui import assets, atlas


def make_frame(step, bob):
    s = pygame.Surface((12, 16), pygame.SRCALPHA)
    s.fill((110, 70, 40), (3, bob, 6, 3))        # hair
    s.fill((240, 190, 140), (3, 3 + bob, 6, 4))  # face
    s.fill((40, 30, 30), (4, 4 + bob, 1, 1))
    s.fill((40, 30, 30), (7, 4 + bob, 1, 1))
    s.fill((200, 60, 60), (2, 7 + bob, 8, 5))    # shirt
    s.fill((50, 60, 120), (3, 12, 2, 4 - (step == 1) * 2))
    s.fill((50, 60, 120), (7, 12, 2, 4 - (step == 2) * 2))
    return s


class Player:
    def __init__(self, x, y):
        self.x, self.y = float(x), float(y)  # centre of the sprite
        self.idle = [make_frame(0, 0), make_frame(0, 1)]
        self.walk = [make_frame(1, 0), make_frame(0, 1), make_frame(2, 0), make_frame(0, 1)]
        if assets.image("rookie"):
            stand, left, right = (assets.frame("rookie", i, 12) for i in range(3))
            self.idle, self.walk = [stand, stand], [left, stand, right, stand]
        self.time = 0.0
        self.moving = False
        self.facing = "down"
        self.faced = {}

    def update(self, dt, dx, dy, blocked=None):
        moving = dx != 0 or dy != 0
        if moving:
            if abs(dx) > abs(dy):
                self.facing = "right" if dx > 0 else "left"
            else:
                self.facing = "down" if dy > 0 else "up"
        if moving != self.moving:
            self.time, self.moving = 0.0, moving
        self.time += dt
        x = max(6, min(self.x + dx * config.PLAYER_SPEED * dt, config.WORLD_W - 6))
        if not (blocked and blocked(x, self.y)):
            self.x = x
        y = max(8, min(self.y + dy * config.PLAYER_SPEED * dt, config.WORLD_H - 8))
        if not (blocked and blocked(self.x, y)):
            self.y = y

    def image(self):
        frames, rate = (self.walk, 8) if self.moving else (self.idle, 2)
        return self.turned(frames[int(self.time * rate) % len(frames)])

    def turned(self, frame):
        """Direction variants made from the original front-facing frame."""
        if self.facing == "down":
            return frame
        key = (id(frame), self.facing)
        if key not in self.faced:
            img = self.faced[key] = frame.copy()
            hair = img.get_at((5, 1))
            x, w = {"up": (3, 6), "left": (6, 3), "right": (3, 3)}[self.facing]
            img.fill(hair, (x, 3, w, 3))
        return self.faced[key]

    def draw(self, surface, camera, attack=0, hurt=0, fallen=0):
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[self.facing]
        img = self.image()
        x, y = round(self.x) - camera.x, round(self.y) - camera.y
        if attack:  # lunge and thrust the blade
            x, y = x + dx * 2, y + dy * 2
        if hurt:  # red tint and shake
            img = img.copy()
            img.fill((255, 90, 90), special_flags=pygame.BLEND_RGB_MULT)
            x += 1 if int(hurt * 30) % 2 else -1
        if fallen:
            img = pygame.transform.rotate(img, 90 * min(1.0, fallen * 1.5))
            surface.blit(img, img.get_rect(center=(x, y)))
            return
        surface.blit(img, (x - 6, y - 8))
        if attack:
            pygame.draw.line(surface, (240, 240, 250), (x + dx * 6, y + dy * 8), (x + dx * 14, y + dy * 16), 2)

    def draw_atlas(self, surface, camera, attack=0, hurt=0, fallen=0):
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[self.facing]
        img = atlas.character("rookie", self.facing, self.moving, self.time)
        x, y = 2 * (round(self.x) - camera.x), 2 * (round(self.y) - camera.y)
        if attack:  # lunge; the sword is part of the sprite
            x, y = x + dx * 4, y + dy * 4
        if hurt:
            img = img.copy()
            img.fill((255, 90, 90), special_flags=pygame.BLEND_RGB_MULT)
            x += 2 if int(hurt * 30) % 2 else -2
        if fallen:
            img = pygame.transform.rotate(img, 90 * min(1.0, fallen * 1.5))
        surface.blit(img, img.get_rect(center=(x, y)))
        if attack:
            pygame.draw.line(surface, (240, 240, 250), (x + dx * 12, y + dy * 16), (x + dx * 28, y + dy * 32), 3)
