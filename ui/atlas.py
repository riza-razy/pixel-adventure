"""Greenwood 32px atlases, drawn at twice the logical resolution.

Game logic keeps its 16px tiles; only rendering uses S. Set config.USE_ATLAS
to False (or remove assets/atlas) to get the previous sprites back.
"""
from pathlib import Path
import pygame
import config

DIR = Path(__file__).resolve().parent.parent / "assets" / "atlas"
S = 2        # art pixels per logical pixel
CELL = 32

FILES = {"characters": "greenwood_characters", "terrain": "greenwood_terrain_atlas",
         "objects": "greenwood_objects_atlas", "items": "greenwood_items_atlas",
         "menu": "greenwood_menu_bg_1920x1080", "ui": "greenwood_ui_atlas"}

# name: (sheet, x, y, w, h) in atlas pixels
SPRITES = {
    "tree": ("terrain", 0, 448, 64, 64), "bush": ("terrain", 448, 448, 32, 32),
    "flower": ("terrain", 288, 512, 32, 32), "boulder": ("terrain", 96, 512, 32, 32),
    "house0": ("objects", 0, 0, 96, 96), "house1": ("objects", 96, 0, 96, 96),
    "house2": ("objects", 192, 0, 96, 96), "cave_entrance": ("objects", 0, 448, 96, 96),
    "sign": ("objects", 0, 128, 32, 32), "board": ("objects", 480, 96, 32, 32),
    "chest": ("objects", 96, 448, 32, 32), "chest_open": ("objects", 128, 448, 32, 32),
    "crystal": ("objects", 224, 384, 32, 32), "rare_gem": ("objects", 320, 384, 32, 32),
    "clue": ("objects", 32, 640, 32, 32), "heart": ("objects", 64, 640, 32, 32),
    "apple_small": ("ui", 562, 697, 12, 14), "coin_small": ("ui", 233, 649, 14, 14),
    "apple": ("items", 416, 96, 32, 32), "herb": ("items", 192, 96, 32, 32),
    "potion": ("items", 0, 96, 32, 32), "gold": ("items", 320, 224, 32, 32),
    "old_sword": ("items", 0, 0, 32, 32), "iron_sword": ("items", 32, 0, 32, 32),
    "shield": ("items", 0, 32, 32, 32), "charm": ("items", 0, 64, 32, 32),
    "bat_wing": ("items", 416, 160, 32, 32),
}

# character name: (block column, block row); a block is 4 frames x 8 rows
CHARACTERS = {
    "rookie": (0, 0), "traveler": (1, 0), "villager": (2, 0),
    "elder": (0, 1), "guard": (1, 1), "merchant": (2, 1),
    "hermit": (0, 2), "slime": (0, 3), "bat": (2, 3),
    "mushroom": (1, 4), "guardian": (1, 5),
}
FACINGS = ("down", "up", "left", "right")

_sheets = None


def load():
    """True when every atlas the renderer needs could be read."""
    global _sheets
    if not config.USE_ATLAS:
        return False
    if _sheets is None:
        try:
            _sheets = {k: pygame.image.load(str(DIR / f"{v}.png")) for k, v in FILES.items()}
        except (pygame.error, FileNotFoundError) as error:
            print(f"Greenwood: atlas not loaded: {error}")
            _sheets = {}
    return bool(_sheets)


_cells = {}


def cell(sheet, x, y, w=CELL, h=CELL):
    """Return a cached atlas view; avoid allocating a new Surface wrapper per draw."""
    key = (sheet, x, y, w, h)
    view = _cells.get(key)
    if view is None:
        view = _cells[key] = _sheets[sheet].subsurface((x, y, w, h))
    return view


def sprite(name):
    spec = SPRITES.get(name)
    return spec and cell(*spec)


def character(name, facing, moving, time):
    col, row = CHARACTERS[name]
    frame = int(time * (8 if moving else 2)) % 4
    return cell("characters", col * 128 + frame * CELL,
                row * 256 + (4 * moving + FACINGS.index(facing)) * CELL)


# Terrain. Autotile index: bit 1 top-left, 2 top-right, 4 bottom-left,
# 8 bottom-right, set where that corner shows the second material.
MATERIAL = {"w": "water", "=": "dirt", "c": "stone", "e": "stone"}
FULL = {"grass": [(i, 1) for i in range(6)], "water": [(15, 1), (0, 2)],
        "dirt": [(12, 1), (13, 1), (14, 1)], "stone": [(3, 2), (4, 2)]}


def _pick(cells, x, y):
    return cells[(x * 7 + y * 13 + x * y) % len(cells)]


def terrain_layers(corners, x, y):
    """Atlas (column, row) tiles for four corner materials, bottom one first.

    The first is drawn whole; later ones are drawn without their grass pixels.
    """
    found = set(corners)
    if len(found) == 1:
        return [_pick(FULL[corners[0]], x, y)]

    def bits(test):
        return sum(1 << i for i, m in enumerate(corners) if test(m))

    if found == {"water", "dirt"}:  # the one bank with its own tiles
        return [(bits(lambda m: m == "dirt"), 6)]
    # each layer treats every other material as grass
    return [(bits(lambda m: m != name), row)
            for name, row in (("dirt", 3), ("stone", 10), ("water", 4)) if name in found]


_cut = {}


def without_grass(col, row):
    """A transition tile with its grass pixels made clear (cached)."""
    if not _cut:
        _cut["grass"] = {tuple(cell("terrain", i * CELL, CELL).get_at((x, y)))
                         for i in range(6) for x in range(CELL) for y in range(CELL)}
    if (col, row) not in _cut:
        tile = _cut[col, row] = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        source = cell("terrain", col * CELL, row * CELL)
        for x in range(CELL):
            for y in range(CELL):
                colour = source.get_at((x, y))
                if tuple(colour) not in _cut["grass"]:
                    tile.set_at((x, y), colour)
    return _cut[col, row]


def render_map(grid):
    """The whole map as one surface. Collision still comes from the grid."""
    cols, rows = len(grid[0]), len(grid)
    out = pygame.Surface((cols * CELL, rows * CELL))
    cave = any("x" in row for row in grid)

    def put(sheet, col, row, x, y):
        out.blit(cell(sheet, col * CELL, row * CELL), (x, y))

    if cave:
        for y, line in enumerate(grid):
            for x, k in enumerate(line):
                wall = k == "x"
                put("objects", 8 + (x + y) % 4 if wall else 0, 11 if wall else 10, x * CELL, y * CELL)
    else:  # display tiles sit on the corners shared by four map cells
        def material(x, y):
            return MATERIAL.get(grid[min(max(y, 0), rows - 1)][min(max(x, 0), cols - 1)], "grass")
        for y in range(rows + 1):
            for x in range(cols + 1):
                corners = [material(x - 1, y - 1), material(x, y - 1), material(x - 1, y), material(x, y)]
                at = (x * CELL - 16, y * CELL - 16)
                base, *over = terrain_layers(corners, x, y)
                put("terrain", *base, *at)
                for col, row in over:
                    out.blit(without_grass(col, row), at)

    def corner(kind):
        cells = [(x, y) for y, line in enumerate(grid) for x, k in enumerate(line) if k == kind]
        return cells and (min(x for x, _ in cells) * CELL, min(y for _, y in cells) * CELL)

    houses, done = 0, set()
    for y, line in enumerate(grid):
        for x, k in enumerate(line):
            if k in "bfq":
                out.blit(sprite({"b": "bush", "f": "flower", "q": "boulder"}[k]), (x * CELL, y * CELL))
            elif k == "t":
                out.blit(sprite("tree"), (x * CELL - 16, y * CELL - 32))
            elif k == "h" and (x, y) not in done:  # a 4x3 cell block holds one 3x3 house
                done |= {(x + i, y + j) for i in range(4) for j in range(3)}
                out.blit(sprite(f"house{houses % 3}"), (x * CELL + 16, y * CELL))
                houses += 1
    entrance = corner("e")  # 4x4 cells, art 3x3, standing on the block's bottom edge
    if entrance:
        out.blit(sprite("cave_entrance"), (entrance[0] + 16, entrance[1] + 32))
    return out
