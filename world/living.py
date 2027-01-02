"""Interactive objects, side quests, ambient effects and day/night."""
import math
import pygame
import config

DAY = 240  # seconds per full cycle
BOARD = (520, 424)
# id: (kind, position)
OBJECTS = {f"door{i}": ("door", (x * 16 + 32, y * 16 + 54)) for i, (x, y) in
           enumerate(((22, 12), (14, 22), (38, 20), (41, 27)))}
OBJECTS.update({
    "sign0": ("sign", (328, 472)), "sign1": ("sign", (440, 312)), "sign2": ("sign", (648, 248)),
    "tree0": ("tree", (328, 216)), "tree1": ("tree", (424, 152)), "tree2": ("tree", (264, 296)),
    "chest_lake": ("chest", (88, 504)),
    "crystal0": ("crystal", (72, 88)), "crystal1": ("crystal", (408, 88)),
    "herb0": ("herb", (296, 552)), "herb1": ("herb", (552, 712)), "herb2": ("herb", (808, 520)),
    "herb3": ("herb", (392, 328)), "chest_west": ("treasure", (56, 536)), "chest_east": ("treasure", (888, 696)),
    "chest_cave": ("treasure", (72, 264)), "clue0": ("clue", (376, 712)), "clue1": ("clue", (776, 616)),
    "clue2": ("clue", (408, 264))})
# name: (left, top, right, bottom)
REGIONS = {"Greenwood Village": (384, 336, 576, 640), "Whispering Forest": (176, 0, 608, 336),
           "Crystal Lake": (0, 368, 224, 576), "Forgotten Cave": (672, 0, 784, 176),
           "Lembah Rahasia": (704, 576, 960, 832)}
MESSAGES = {"door0": "Ibu: Tutup pintu hutan baik-baik!", "door1": "Pandai besi: Pedang hilang di utara.",
            "door2": "Nelayan: Ada peti di pantai barat.", "door3": "Anak: Aku melihat kristal di gua!",
            "sign0": "Barat: Crystal Lake", "sign1": "Utara: Whispering Forest",
            "sign2": "Timur laut: Forgotten Cave. Hati-hati!",
            "clue0": "Jejak kaki menuju tenggara...", "clue1": "Catatan: 'harta di pojok lembah'",
            "clue2": "Ukiran: 'Rookie pernah ke sini?' (easter egg)"}
def _kind(kind):
    return [k for k, v in OBJECTS.items() if v[0] == kind]


# id: (title, description, ids that must be in state.taken, gold, item)
SIDE = {
    "S001": ("Sapa Warga", "Ketuk 4 pintu", _kind("door"), 15, None),
    "S002": ("Baca Papan", "Baca 3 papan", _kind("sign"), 10, None),
    "S003": ("Panen Apel", "Panen 3 pohon", _kind("tree"), 10, "apple"),
    "S004": ("Harta Danau", "Buka peti danau", _kind("chest"), 5, "potion"),
    "S005": ("Kristal Gua", "Periksa 2 kristal", _kind("crystal"), 40, None),
    "S006": ("Ramuan Obat", "Kumpulkan 4 herba", _kind("herb"), 15, "potion"),
    "S007": ("Penjelajah", "Temukan 4 wilayah", ["loc_" + n for n in list(REGIONS)[1:]], 30, "charm"),
    "S008": ("Pesan Penjaga", "Bicara ke Guard, Villager", ["talk_Guard", "talk_Villager"], 15, None),
    "S009": ("Basmi Kelelawar", "Kalahkan 2 Cave Bat", ["foe5", "foe6"], 25, "potion"),
    "S010": ("Pemburu Harta", "Buka 3 peti tersembunyi", _kind("treasure"), 50, None),
    "S011": ("Penyelidikan", "Temukan 3 petunjuk", _kind("clue"), 30, None),
    "S012": ("Sang Pertapa", "Temui Hermit di tenggara", ["talk_Hermit"], 10, "herb"),
    "S013": ("Penjaga Gua", "Kalahkan Cave Guardian", ["foe4"], 60, "rare_gem"),
}


def progress(state, qid):
    return sum(i in state.taken for i in SIDE[qid][2])


def discover(state, x, y):
    """Record the region at (x, y). Returns its name only the first time."""
    for name, (left, top, right, bottom) in REGIONS.items():
        if left <= x < right and top <= y < bottom and "loc_" + name not in state.taken:
            state.taken.append("loc_" + name)
            if name != "Greenwood Village":
                state.gold += 5
            return name


def explored(state):
    ids = ["loc_" + n for n in REGIONS] + _kind("treasure") + _kind("clue") + _kind("herb")
    return 100 * sum(i in state.taken for i in ids) // len(ids)


def board_action(state, qid):
    """Accept or claim a side quest. Returns a message; rewards are paid once."""
    title, _, ids, gold, item = SIDE[qid]
    need = len(ids)
    status = state.quests.get(qid)
    if status is None:
        state.quests[qid] = "Active"
        return f"Diterima: {title}"
    if status == "Active" and progress(state, qid) >= need:
        state.quests[qid] = "Completed"
        state.gold += gold
        if item:
            state.add(item)
        bonus = " + 1 item" if item else ""
        return f"Selesai: {title} +{gold}g{bonus}"
    return f"{title}: {status} {progress(state, qid)}/{need}"


def interact(state, oid):
    kind = OBJECTS[oid][0]
    first = oid not in state.taken
    if first:
        state.taken.append(oid)
    if kind in ("door", "sign", "clue"):
        return MESSAGES[oid]
    if not first:
        return {"tree": "Pohon sudah dipanen", "chest": "Peti kosong", "crystal": "Sudah diperiksa", "herb": "Sudah dipetik", "treasure": "Peti kosong"}[kind]
    if kind == "tree":
        state.add("apple")
        return "Dapat Apple"
    if kind == "herb":
        state.add("herb")
        return "Dapat Herba"
    if kind == "treasure":
        state.gold += 25
        return "Harta! +25 gold"
    if kind == "chest":
        state.gold += 20
        return "Peti terbuka: +20 gold"
    return "Kristal berkilau"


def darkness(clock):
    """0 at noon, 130 at midnight. The game starts at noon."""
    return int(65 * (1 - math.cos(clock / DAY * math.tau)))


class Effects:
    def __init__(self):
        self.shade = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self.clock, self.dust, self.wait = 0.0, [], 0.0

    def update(self, dt, player, enabled=True):
        self.clock += dt
        if not enabled:
            self.dust.clear()
            self.wait = 0.0
            return
        self.wait -= dt
        # Compact the small particle pool in place; avoid a new list and
        # per-particle list allocations on every frame.
        alive = 0
        for particle in self.dust:
            particle[2] -= dt
            if particle[2] > 0:
                self.dust[alive] = particle
                alive += 1
        del self.dust[alive:]
        if player.moving and self.wait <= 0 and len(self.dust) < 12:
            self.wait = 0.12
            self.dust.append([player.x, player.y + 7, 0.4])

    def ground(self, surface, tilemap, cam):
        """Water ripples and swaying grass on visible tiles only."""
        shift = int(self.clock * 6)
        for row in range(cam.y // 16, min(len(tilemap.grid), (cam.y + config.HEIGHT) // 16 + 1)):
            for col in range(cam.x // 16, min(len(tilemap.grid[0]), (cam.x + config.WIDTH) // 16 + 1)):
                tile, x, y = tilemap.grid[row][col], col * 16 - cam.x, row * 16 - cam.y
                if tile == "w":
                    surface.fill((180, 220, 250), (x + (shift + col * 5 + row * 3) % 12, y + 6 + row % 3 * 3, 4, 1))
                elif tile == "." and (col * 7 + row * 13) % 11 == 0:
                    sway = int(math.sin(self.clock * 2 + col))
                    surface.fill((130, 200, 100), (x + 6 + sway, y + 6, 1, 4))
        view = pygame.Rect(0, 0, config.WIDTH, config.HEIGHT)
        for x, y, _ in self.dust:
            px, py = round(x) - cam.x, round(y) - cam.y
            if view.collidepoint(px, py):
                surface.fill((200, 180, 130), (px, py, 2, 2))

    def sky(self, surface):
        for i in range(8):  # drifting leaves
            x = (i * 47 + self.clock * (12 + i)) % config.WIDTH
            y = (i * 29 + self.clock * 7 + math.sin(self.clock + i) * 6) % config.HEIGHT
            surface.fill((190, 170, 60), (int(x), int(y), 2, 1))
        self.shade.fill((10, 15, 60, darkness(self.clock)))
        surface.blit(self.shade, (0, 0))
