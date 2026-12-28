"""Draws every original 16-bit sprite into assets/sprites. Run again after editing."""
import os, random, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
K = (35, 25, 40)


def surf(w=16, h=16, fill=(0, 0, 0, 0)):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill(fill)
    return s


def art(rows, **pal):
    s = surf(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                s.set_at((x, y), K if ch == "k" else pal[ch])
    return s


def noise(base, dots, seed, n=30):
    s, r = surf(fill=base), random.Random(seed)
    for _ in range(n):
        s.set_at((r.randrange(16), r.randrange(16)), r.choice(dots))
    return s


def save(name, s):
    pygame.image.save(s, os.path.join(OUT, name + ".png"))


HERO = ["...kkkkkk...", "..khhhhhhk..", "..khhhhhhk..", "..khssssh k.", "..kskssksk..", "..kssssssk..",
        "...kkkkkk...", "..kccccccck.", ".ksccccccsk.", ".kscbbbbcsk.", "..kccccccck.", "...kppppk...",
        "...kpkkpk..."]
ENEMY = {"slime": (["............", "....kkkk....", "..kkaaaakk..", ".kawwaaaaak.", ".kaakaakaak.",
                    "kaaaaaaaaaak", "kaaaaaaaaaak", ".kkkkkkkkkk."], (90, 220, 120)),
         "mushroom": (["...kkkkkk...", ".kaawaaaaak.", "kawwaaaawwak", "kkkkkkkkkkkk", "...kwwwwk...",
                       "...kkwwkk...", "...kwwwwk...", "....kkkk...."], (210, 70, 60)),
         "guardian": (["..kk....kk..", "..kakkkkak..", "..kaaaaaak..", ".kawkaakwak.", "kaaaaaaaaaak",
                       "kakaawwaakak", "..kaaaaaak..", "..kk....kk.."], (150, 90, 200)),
         "bat": (["............", "k..........k", "kk..kkkk..kk", "kakkawwakkak", "kaaaaaaaaaak",
                  "kak.kaak.kak", "k....kk....k", "............"], (110, 90, 140))}
PEOPLE = {"rookie": ((120, 75, 40), (200, 60, 60)), "elder": ((230, 230, 230), (210, 180, 60)),
          "traveler": ((90, 60, 40), (60, 170, 200)), "merchant": ((60, 30, 20), (190, 90, 190)),
          "guard": ((150, 150, 165), (70, 90, 160)), "villager": ((200, 130, 60), (80, 150, 80)),
          "hermit": ((180, 180, 170), (120, 100, 80))}


def main():
    pygame.init()
    os.makedirs(OUT, exist_ok=True)
    for name, (hair, shirt) in PEOPLE.items():
        sheet = surf(36, 16)  # frames: stand, step left, step right (12x16)
        for f in range(3):
            img = art([r.replace(" ", "k") for r in HERO], h=hair, s=(240, 190, 140), c=shirt,
                      b=(90, 60, 30), p=(50, 60, 120))
            sheet.blit(img, (f * 12, 0))
            for leg, x in ((1, 3), (2, 7)):
                if f != leg:
                    sheet.fill(K, (f * 12 + x, 13, 2, 3))
        save(name, sheet)
    for name, (rows, col) in ENEMY.items():
        sheet = surf(24, 10)
        img = art(rows, a=col, w=(245, 245, 235))
        sheet.blit(img, (0, 2))
        sheet.blit(img, (12, 1))  # hop frame
        save(name, sheet)
    grass = noise((72, 140, 72), [(94, 168, 84), (60, 120, 66)], 1)
    save("grass", grass)
    save("dirt", noise((170, 140, 90), [(150, 118, 75), (190, 162, 110)], 2))
    save("stone", noise((75, 65, 70), [(92, 82, 90), (58, 50, 58)], 3))
    wall = noise((45, 38, 45), [(70, 60, 68)], 4)
    for y in (5, 11):
        wall.fill(K, (0, y, 16, 1))
    save("cavewall", wall)
    water = noise((50, 110, 190), [(70, 135, 210)], 5)
    save("water", water)

    def on_grass(name, draw):
        s = grass.copy()
        draw(s)
        save(name, s)

    def tree(s):
        s.fill((100, 65, 35), (6, 10, 4, 6))
        for c, p, r in ((K, (8, 7), 8), ((35, 95, 45), (8, 7), 7), ((60, 135, 60), (6, 5), 3)):
            pygame.draw.circle(s, c, p, r)

    def bush(s):
        for p in ((5, 11), (11, 11), (8, 8)):
            pygame.draw.circle(s, (45, 115, 50), p, 4)
            s.set_at((p[0] - 1, p[1] - 2), (110, 180, 80))

    def flower(s):
        for x, y in ((3, 4), (11, 6), (6, 12)):
            s.fill((240, 210, 90), (x - 1, y, 3, 1))
            s.fill((240, 210, 90), (x, y - 1, 1, 3))
            s.set_at((x, y), (220, 80, 80))

    def rock(s):
        pygame.draw.ellipse(s, K, (1, 4, 14, 11))
        pygame.draw.ellipse(s, (125, 125, 135), (2, 5, 12, 9))
        s.fill((170, 170, 180), (5, 6, 4, 2))

    for name, draw in (("tree", tree), ("bush", bush), ("flower", flower), ("rock", rock)):
        on_grass(name, draw)
    house = surf(fill=(200, 170, 120))
    for y in range(0, 8, 3):
        house.fill((150, 60, 50), (0, y, 16, 2))
    house.fill(K, (4, 9, 7, 6))
    house.fill((250, 220, 140), (5, 10, 5, 4))
    save("house", house)
    for name, rows in {
        "chest": ["..........", ".kkkkkkkk.", "kbbbbbbbbk", "kyyyyyyyyk", "kbbbyybbbk", "kbbbbbbbbk", "kkkkkkkkkk"],
        "chest_open": [".kkkkkkkk.", ".kbbbbbbk.", "kkkkkkkkkk", "kyyyyyyyyk", "kbbbbbbbbk", "kbbbbbbbbk", "kkkkkkkkkk"],
        "sign": ["kkkkkkkkkk", "kbbbbbbbbk", "kbkkbkkkbk", "kbbbbbbbbk", "kkkkkkkkkk", "....kk....", "....kk...."],
        "board": ["kkkkkkkkkk", "kbwwbwwbbk", "kbwwbwwbbk", "kbbbbbwwbk", "kkkkkkkkkk", ".k......k.", ".k......k."],
        "door": [".kkkkkk.", "kbbbbbbk", "kbbbbbbk", "kbbbbbbk", "kbbbbybk", "kbbbbbbk", "kbbbbbbk", "kkkkkkkk"],
        "crystal": ["...kk...", "..kcwk..", "..kcck..", ".kcwcck.", ".kcccck.", "kkkkkkkk"],
        "herb": ["..g..g..", ".ggg.gg.", "..gggg..", "...gg...", "...gg..."],
        "clue": [".kkkkk..", ".kwwwwk.", ".kwkkwk.", ".kwwwwk.", ".kkkkkk."],
        "heart": [".rr.rr.", "rrrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."],
        "gold": ["..kkk..", ".kyyyk.", "kyywyyk", "kyyyyyk", ".kyyyk.", "..kkk.."],
        "quest": ["..yy..", "..yy..", "..yy..", "......", "..yy.."],
        "apple": ["....g...", "..rrgr..", ".rwrrrr.", ".rrrrrr.", "..rrrr.."],
        "potion": ["...kk...", "...ww...", "..krrk..", ".krwrrk.", ".krrrrk.", "..kkkk.."],
        "iron_sword": [".......w", "......ww", ".....ww.", "k...ww..", ".kkww...", "..kk....", ".bkk....", "b......."],
        "old_sword": [".......b", "......bb", ".....bb.", "k...bb..", ".kkbb...", "..kk....", ".ykk....", "y......."],
        "shield": ["kkkkkkkk", "kbbyybbk", "kbyyyybk", "kbbyybbk", ".kbbbbk.", "..kkkk.."],
        "rare_gem": ["..kkkk..", ".kcwcck.", "kccccccc", ".kcccck.", "..kcck..", "...kk..."],
        "bat_wing": ["p......p", "pp....pp", "pppppppp", "p.pppp.p", "...pp..."],
        "charm": ["..yyyy..", ".y....y.", "..y..y..", "...cc...", "..cwcc..", "...cc..."],
    }.items():
        save(name, art(rows, b=(150, 95, 45), y=(245, 205, 70), w=(245, 245, 240), c=(100, 220, 235),
                       g=(70, 170, 70), r=(215, 55, 55), p=(120, 90, 150)))
    icon = pygame.transform.scale(grass, (512, 512))
    hero = pygame.image.load(os.path.join(OUT, "rookie.png")).subsurface((0, 0, 12, 16))
    icon.blit(pygame.transform.scale(hero, (336, 448)), (88, 32))
    save("icon", icon)
    splash = surf(320, 180, (20, 20, 35))
    splash.blit(pygame.transform.scale(icon, (96, 96)), (112, 24))
    title = pygame.font.Font(None, 32).render("PIXEL ADVENTURE", False, (255, 255, 255))
    splash.blit(title, title.get_rect(center=(160, 146)))
    save("presplash", pygame.transform.scale(splash, (1280, 720)))
    pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
