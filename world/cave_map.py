"""Forgotten Cave interior, 30x20 tiles. e = entrance art (solid), q = rock on stone."""
W, H = 30, 20


def _grid():
    g = [["c"] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if x < 2 or x > W - 3 or y < 1 or y > H - 2 or (x + y < 6) or (W - 1 - x + y < 6):
                g[y][x] = "x"
    for y in range(1, 5):
        for x in range(13, 17):
            g[y][x] = "e"
    for x, y in ((9, 7), (20, 7), (9, 14), (20, 14), (5, 10), (24, 10)):
        g[y][x] = "q"
    return ["".join(row) for row in g]


GRID = _grid()
EXIT = (240, 86)     # doorway of the entrance art
ARRIVE = (240, 104)  # where the player stands after entering
