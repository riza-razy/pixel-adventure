import random
import pygame
import config
from ui import assets

T = 16
COLS, ROWS = config.WORLD_W // T, config.WORLD_H // T
# tile: (base colour, detail colour, solid)
TILES = {".": ((72, 140, 72), (94, 168, 84), False), "=": ((170, 140, 90), (150, 120, 75), False),
         "w": ((50, 110, 190), (110, 170, 230), True), "t": ((72, 140, 72), (30, 85, 40), True),
         "r": ((72, 140, 72), (125, 125, 130), True), "h": ((150, 80, 60), (200, 120, 70), True),
         "b": ((72, 140, 72), (45, 115, 50), False), "f": ((72, 140, 72), (240, 210, 90), False),
         "c": ((75, 65, 70), (90, 80, 85), False), "x": ((45, 38, 45), (70, 60, 68), True)}


class TileMap:
    def __init__(self, clear=()):
        rng = random.Random(3)
        g = self.grid = [["."] * COLS for _ in range(ROWS)]

        def rect(x, y, w, h, c):
            for row in g[y:y + h]:
                row[x:x + w] = c * len(row[x:x + w])

        for _ in range(230):  # Whispering Forest (top)
            g[rng.randrange(1, 15)][rng.randrange(1, 38)] = "t"
        rect(4, 26, 14, 10, "w")                      # Crystal Lake
        rect(40, 2, 18, 16, "x")                      # Forgotten Cave walls
        rect(42, 4, 14, 12, "c")
        rect(47, 16, 3, 2, "c")                       # cave entrance
        for x, y in ((44, 7), (52, 6), (45, 12), (53, 12)):
            g[y][x] = "r"
        for x, y in ((21, 17), (34, 17), (21, 26), (34, 26)):  # houses and shop
            rect(x, y, 4, 3, "h")
        rect(10, 21, 40, 2, "=")                      # roads
        rect(29, 3, 2, 19, "=")
        rect(47, 18, 3, 5, "=")
        for x in range(COLS):
            g[0][x] = g[ROWS - 1][x] = "t"
        for y in range(ROWS):
            g[y][0] = g[y][COLS - 1] = "t"
        for _ in range(140):  # bushes and flowers: decoration only, walkable
            x, y = rng.randrange(1, COLS - 1), rng.randrange(1, ROWS - 1)
            if g[y][x] == ".":
                g[y][x] = rng.choice("bf")
        for y in range(25, 37):  # reeds around the lake
            for x in range(3, 19):
                if g[y][x] == "." and (x + y) % 2:
                    g[y][x] = "b"
        g[26][7] = "b"  # covers the hidden potion
        for px, py in clear:  # no tree may trap an item or monster
            for y in range(int(py // T) - 1, int(py // T) + 2):
                for x in range(int(px // T) - 1, int(px // T) + 2):
                    if g[y][x] == "t" and 0 < x < COLS - 1 and 0 < y < ROWS - 1:
                        g[y][x] = "."
        names = dict(zip(".=wtrhbfcx", ("grass", "dirt", "water", "tree", "rock", "house",
                                        "bush", "flower", "stone", "cavewall")))
        self.cache = {k: assets.image(names[k]) or self._tile(base, detail, k)
                      for k, (base, detail, _) in TILES.items()}
        self.mini = pygame.Surface((COLS, ROWS))
        for y, row in enumerate(g):
            for x, k in enumerate(row):
                self.mini.set_at((x, y), TILES[k][1 if k in "trbh" else 0])

    @staticmethod
    def _tile(base, detail, kind):
        s = pygame.Surface((T, T))
        s.fill(base)
        if kind == "b":
            pygame.draw.circle(s, detail, (8, 10), 5)
        elif kind in "tr":
            pygame.draw.circle(s, detail, (8, 8), 7)
        elif kind == "h":
            s.fill(detail, (0, 0, T, 6))
            s.fill((250, 220, 140), (5, 9, 5, 5))  # window
        else:
            for x, y in ((3, 4), (11, 9), (6, 13)):
                s.fill(detail, (x, y, 3, 2))
        return s

    def solid(self, x, y):
        col, row = int(x // T), int(y // T)
        return not (0 <= col < COLS and 0 <= row < ROWS) or TILES[self.grid[row][col]][2]

    def blocked(self, x, y):
        """Feet box of a character whose sprite centre is (x, y)."""
        return any(self.solid(x + dx, y + dy) for dx in (-4, 4) for dy in (1, 7))

    def draw(self, surface, cam):
        for row in range(cam.y // T, min(ROWS, (cam.y + config.HEIGHT) // T + 1)):
            for col in range(cam.x // T, min(COLS, (cam.x + config.WIDTH) // T + 1)):
                surface.blit(self.cache[self.grid[row][col]], (col * T - cam.x, row * T - cam.y))
