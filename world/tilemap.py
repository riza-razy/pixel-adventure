import pygame
import config
from ui import assets, atlas
from world.plain_map import GRID

T = 16
COLS, ROWS = config.WORLD_W // T, config.WORLD_H // T
# tile: (base colour, detail colour, solid)
TILES = {".": ((72, 140, 72), (94, 168, 84), False), "=": ((170, 140, 90), (150, 120, 75), False),
         "w": ((50, 110, 190), (110, 170, 230), True), "t": ((72, 140, 72), (30, 85, 40), True),
         "r": ((72, 140, 72), (125, 125, 130), True), "h": ((150, 80, 60), (200, 120, 70), True),
         "b": ((72, 140, 72), (45, 115, 50), False), "f": ((72, 140, 72), (240, 210, 90), False),
         "o": ((110, 92, 70), (70, 55, 42), True),
         "e": ((75, 65, 70), (90, 80, 85), True),
         "q": ((75, 65, 70), (125, 125, 130), True),
         "c": ((75, 65, 70), (90, 80, 85), False), "x": ((45, 38, 45), (70, 60, 68), True)}


class TileMap:
    def __init__(self, clear=(), grid=GRID):
        g = self.grid = [list(row) for row in grid]
        self.cols, self.rows = len(g[0]), len(g)
        self.size = (self.cols * T, self.rows * T)
        old = [(x, y) for y, row in enumerate(g) for x, k in enumerate(row) if k == "o"]
        self.pictures = []  # (surface, position) drawn over the tiles
        if old:
            self.pictures.append((self._old_house(), self._corner(old)))
        door = [(x, y) for y, row in enumerate(g) for x, k in enumerate(row) if k == "e"]
        if door and assets.image("cave_entrance"):
            self.pictures.append((assets.image("cave_entrance"), self._corner(door)))
        house = assets.image("house")
        if house:
            done = set()
            for y, row in enumerate(g):
                for x, k in enumerate(row):
                    if k == "h" and (x, y) not in done:
                        done |= {(x + i, y + j) for i in range(4) for j in range(3)}
                        self.pictures.append((self._house(house), (x * T, y * T)))
        for px, py in clear:  # no tree may trap an item or monster
            for y in range(int(py // T) - 1, int(py // T) + 2):
                for x in range(int(px // T) - 1, int(px // T) + 2):
                    if g[y][x] == "t" and 0 < x < COLS - 1 and 0 < y < ROWS - 1:
                        g[y][x] = "."
        names = dict(zip(".=wtrhbfcx", ("grass", "dirt", "water", "tree", "rock", "house",
                                        "bush", "flower", "stone", "cavewall")))
        self.cache = {k: assets.image("stone" if k == "e" else names.get(k, "")) or self._tile(base, detail, k)
                      for k, (base, detail, _) in TILES.items()}
        rock, grass, stone = (assets.image(n) for n in ("rock", "grass", "stone"))
        if rock and grass and stone:  # the official rock, without its grass backing
            self.cache["q"] = stone.copy()
            for x in range(T):
                for y in range(T):
                    if rock.get_at((x, y)) != grass.get_at((x, y)):
                        self.cache["q"].set_at((x, y), rock.get_at((x, y)))
        self.art = None
        if atlas.load():
            self.art = atlas.render_map(g)
            if old:  # no ruined house in the atlases: keep the drawn one
                x, y = self._corner(old)
                self.art.blit(pygame.transform.scale(self._old_house(), (8 * T, 6 * T)), (2 * x, 2 * y))
        self.mini = pygame.Surface((self.cols, self.rows))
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

    @staticmethod
    def _old_house():
        """Weathered house drawn in code: sagging roof, boarded window, moss."""
        s = pygame.Surface((4 * T, 3 * T))
        s.fill((118, 98, 72))
        for x in range(0, 4 * T, 7):
            s.fill((88, 72, 52), (x, 20, 1, 28))
        pygame.draw.polygon(s, (72, 66, 70), ((0, 0), (63, 0), (63, 19), (40, 23), (22, 17), (0, 21)))
        pygame.draw.polygon(s, (35, 28, 30), ((38, 4), (50, 7), (46, 15), (35, 12)))  # hole
        s.fill((30, 24, 22), (27, 28, 11, 20))  # door
        s.fill((30, 24, 22), (8, 28, 12, 10))  # window
        pygame.draw.line(s, (150, 125, 90), (8, 29), (19, 37), 2)
        pygame.draw.line(s, (150, 125, 90), (8, 37), (19, 29), 2)
        for x, y in ((3, 44), (48, 40), (55, 45), (12, 4), (58, 12)):
            s.fill((75, 115, 55), (x, y, 7, 3))
        return s

    @staticmethod
    def _corner(cells):
        return min(x for x, _ in cells) * T, min(y for _, y in cells) * T

    @staticmethod
    def _house(tile):
        """One 64x48 house composed from the official house tile's pixels."""
        s = pygame.Surface((4 * T, 3 * T))
        s.fill(tile.get_at((1, 10)))
        for x in (5, 45):  # the tile's own window
            s.blit(tile, (x, 28), (4, 9, 7, 6))
        s.fill(tile.get_at((4, 9)), (27, 30, 11, 18))  # door
        roof = pygame.Surface((4 * T, 24))
        for x in range(0, 4 * T, T):
            for y in range(0, 24, 8):
                roof.blit(tile, (x, y), (0, 0, T, 8))
        s.blit(roof, (0, 0))
        edge = tile.get_at((4, 9))
        s.fill(edge, (0, 24, 4 * T, 2))
        pygame.draw.rect(s, edge, s.get_rect(), 1)
        return s

    def solid(self, x, y):
        col, row = int(x // T), int(y // T)
        return not (0 <= col < self.cols and 0 <= row < self.rows) or TILES[self.grid[row][col]][2]

    def blocked(self, x, y):
        """Feet box of a character whose sprite centre is (x, y)."""
        return any(self.solid(x + dx, y + dy) for dx in (-4, 4) for dy in (1, 7))

    def draw(self, surface, cam):
        for row in range(cam.y // T, min(self.rows, (cam.y + config.HEIGHT) // T + 1)):
            for col in range(cam.x // T, min(self.cols, (cam.x + config.WIDTH) // T + 1)):
                surface.blit(self.cache[self.grid[row][col]], (col * T - cam.x, row * T - cam.y))
        view = pygame.Rect(cam.x, cam.y, config.WIDTH, config.HEIGHT)
        for picture, (px, py) in self.pictures:
            bounds = pygame.Rect(px, py, *picture.get_size())
            if bounds.colliderect(view):
                surface.blit(picture, (px - cam.x, py - cam.y))
