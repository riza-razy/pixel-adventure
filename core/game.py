import math
import os
import time
import pygame
import config
from core import input as controls
from core.camera import Camera
from entities.enemy import Enemy
from entities.player import Player
from systems import save, settings
from systems.audio import Audio
from systems.state import ITEMS, PRICES, QUESTS, SELL, State
from ui import atlas
from ui.joystick import Joystick
from world import cave_map, living
from world.plain_map import DOOR
from world.tilemap import T, TileMap

SPAWN = (488, 488)
NPCS = {"Elder": ((456, 456), (240, 220, 90)), "Traveler": ((200, 504), (80, 200, 220)),
        "Merchant": ((552, 472), (220, 120, 220)),
        "Guard": ((616, 280), (80, 100, 170)), "Villager": ((456, 552), (90, 160, 90)),
        "Hermit": ((808, 680), (130, 110, 90))}
HINTS = {"Guard": ("Kelelawar mengganggu gua.", "Gua aman berkatmu!", "S009"),
         "Villager": ("Herba tumbuh di selatan dan barat.", "Obatnya manjur, terima kasih!", "S006"),
         "Hermit": ("Lembah tenggara menyimpan harta.", "Kau pemburu harta sejati.", "S010")}
PICKUPS = {f"apple{i}": ("apple", (c * T + 8, r * T + 8)) for i, (c, r) in
           enumerate(((18, 16), (26, 16), (33, 11), (35, 8), (12, 24), (21, 24), (30, 9)))}
PICKUPS["sword"] = ("old_sword", (360, 136))
PICKUPS["hidden"] = ("potion", (328, 648))  # hidden under a bush by the old house
CHEST = (240, 272)  # inside the cave
FOES = (("Forest Slime", 344, 328), ("Forest Slime", 536, 232), ("Wild Mushroom", 296, 424),
        ("Wild Mushroom", 456, 184), ("Cave Guardian", 240, 224), ("Cave Bat", 120, 184), ("Cave Bat", 360, 184))
CAVE_OBJECTS = {"crystal0", "crystal1", "chest_cave", "clue2"}
MENU = "PIXEL ADVENTURE"
ACTIONS = {"ATK": (296, 148), "TALK": (258, 154), "BAG": (296, 108), "LOG": (258, 114)}
FOREST = ("Forest Slime", "Wild Mushroom")  # the monsters Q004 counts
AUTOSAVE, FADE, DEATH = 20.0, 0.15, 0.9  # seconds
# Looked up by name: the Android recipe ships an older pygame that may lack some.
LEAVE = tuple(t for t in (getattr(pygame, n, None) for n in ("WINDOWFOCUSLOST", "APP_WILLENTERBACKGROUND")) if t is not None)
RESIZED = getattr(pygame, "WINDOWSIZECHANGED", None)


def atlas_menu(size):
    if size not in _menu:
        _menu[size] = pygame.transform.scale(atlas._sheets["menu"], size)
    return _menu[size]


_menu = {}


class Game:
    def __init__(self, save_path=None):
        # Must be set before SDL starts. SDL2 uses this name on Android too.
        os.environ["SDL_IOS_ORIENTATIONS"] = config.ORIENTATIONS
        os.environ["SDL_TOUCH_MOUSE_EVENTS"] = "0"
        os.environ["SDL_ANDROID_TRAP_BACK_BUTTON"] = "1"  # deliver Back to the game
        pygame.init()
        flags = pygame.FULLSCREEN if config.IS_ANDROID else pygame.RESIZABLE
        size = (0, 0) if config.IS_ANDROID else config.WINDOW_SIZE
        self.window = pygame.display.set_mode(size, flags)
        pygame.display.set_caption("Pixel Adventure")
        self.canvas = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self.hi_surface = pygame.Surface((config.WIDTH * atlas.S, config.HEIGHT * atlas.S))
        self.hi = None
        self.font = pygame.font.Font(None, 14)
        self.big_font = pygame.font.Font(None, 28)
        self.texts = {}
        self.clock = pygame.time.Clock()
        # Opt-in frame timing; disabled in normal builds and does not alter gameplay.
        self.profile_frames = os.environ.get("GREENWOOD_PROFILE") == "1"
        self.profile_count = 0
        self.profile_update_ms = 0.0
        self.profile_draw_ms = 0.0
        self.profile_total_ms = 0.0
        self._scaled_surfaces = {}
        self._fade_surfaces = {}
        self.save_path = save_path or save.default_path()
        self.plain, self.camera, self.joystick = TileMap([p for _, p in PICKUPS.values()] + [f[1:] for f in FOES]
                                             + [p for _, p in living.OBJECTS.values()]), Camera(), Joystick()
        self.cave = TileMap(grid=cave_map.GRID)
        self.settings_path = self.save_path.with_name("settings.json")
        self.options = settings.load(self.settings_path)
        self.audio = Audio()
        self.apply_settings()
        self.running = True
        self.screen, self.back, self.fade, self.playing = None, None, 0.0, False
        self.paused = False
        self.new()
        self.main_menu()

    # ---- screens: a panel is a title, lines, and working buttons
    def panel(self, title, buttons, lines=(), back=None):
        self.joystick.release()
        lines = [part for line in lines for part in self.wrap(line)]
        if not self.screen or self.screen[0] != title:
            self.fade = FADE
        self.back = back or buttons[-1][1]  # what the Android Back button does
        rows = []
        for i, (label, action) in enumerate(buttons):
            cols = 2 if len(buttons) > 5 else 1
            w = 150 if cols == 2 else 180
            x = 160 - w * cols // 2 + (i % cols) * w
            if title.startswith(MENU):
                rows.append((pygame.Rect(176, 44 + i * 24, 128, 21), label, action))
                continue
            rows.append((pygame.Rect(x + 2, 24 + 12 * len(lines) + (i // cols) * 22, w - 4, 20), label, action))
        self.screen = (title, lines, rows)

    def close(self):
        self.screen, self.paused = None, False

    def dismiss(self):
        """Leave a sub-screen: to Pause if it was opened from Pause, else to the game."""
        if self.paused:
            self.pause()
        else:
            self.close()

    def wrap(self, line, width=304):
        indent = line[:len(line) - len(line.lstrip())]
        out, cur = [], indent
        for word in line.split():
            test = cur + word if cur == indent else f"{cur} {word}"
            if cur != indent and self.font.size(test)[0] > width:
                out.append(cur)
                cur = indent + word
            else:
                cur = test
        return out + [cur]

    def back_button(self):
        self.joystick.release()
        if self.screen:
            if not self.death:
                self.back()
        else:
            self.pause()

    def autosave(self, force=False):
        """Silent save. Never from the title screen (it would overwrite) or when dead."""
        if not self.playing or self.state.hp <= 0:
            return True
        if not force and self.state.hp < 25 and any(
                e.hp > 0 and e.state in ("chase", "attack") for e in self.local_enemies()):
            return True  # keep the last safe save instead of a near-death one
        self.autosave_time = 0.0
        try:
            save.save(self.save_path, self.state, [self.player.x, self.player.y], self.world, self.outside)
            return True
        except OSError:
            self.notify("Autosave gagal")
            return False

    def confirm_menu(self):
        self.panel("Kembali ke menu?", [("Ya, simpan", self.leave), ("Batal", self.pause)],
                   ["Progres disimpan dulu."])

    def leave(self):
        if self.autosave(force=True):
            self.main_menu()
        else:
            self.panel("Gagal menyimpan", [("Keluar tanpa simpan", self.main_menu), ("Batal", self.pause)])

    def confirm_exit(self):
        self.panel("Keluar game?", [("Ya, keluar", self.quit), ("Batal", self.main_menu)])

    def main_menu(self):
        self.playing, self.paused = False, False
        buttons = [("New Game", self.confirm_new)]
        if save.exists(self.save_path):
            buttons.append(("Continue", self.load))
        buttons += [("Settings", lambda: self.settings_menu(self.main_menu)), ("Credits", self.credits), ("Exit", self.quit)]
        self.panel(f"{MENU} v{config.VERSION}", buttons, back=self.confirm_exit)

    def confirm_new(self):
        if not save.exists(self.save_path):
            return self.new()
        self.panel("Mulai baru?", [("Ya, mulai", self.start_over), ("Batal", self.main_menu)],
                   ["Save lama disalin ke arsip, tidak dihapus."])

    def start_over(self):
        try:
            save.archive(self.save_path)
        except OSError:
            self.panel("Gagal mengarsipkan save", [("Kembali", self.main_menu)])
            return
        self.new()

    def apply_settings(self):
        self.joystick.r = self.options["size"]
        self.audio.apply(self.options)

    def settings_menu(self, back):
        def change(key):
            choices = settings.CHOICES[key]
            self.options[key] = choices[(choices.index(self.options[key]) + 1) % len(choices)]
            done()

        def reset():
            self.options = dict(settings.DEFAULTS)
            done()

        def done():
            self.apply_settings()
            ok = settings.save(self.settings_path, self.options)
            self.settings_menu(back)
            if not ok:
                self.screen = ("Gagal menyimpan settings", *self.screen[1:])

        buttons = [(f"{k.title()}: {v}", lambda k=k: change(k)) for k, v in self.options.items()]
        self.panel("SETTINGS", buttons + [("Reset", reset), ("Kembali", back)])

    def credits(self):
        self.panel("CREDITS", [("Kembali", self.main_menu)],
                   ["Pixel Adventure: Greenwood Chronicles", "Kode, sprite, dan suara dibuat untuk proyek ini.",
                    "Dibangun dengan Python dan pygame."])

    def quit(self):
        self.autosave()
        self.running = False

    def new(self):
        self.state, self.player = State(), Player(*SPAWN)
        self.enemies = [Enemy(*f) for f in FOES]
        self.stamina, self.cooldown, self.note, self.note_time = 100.0, 0.0, "", 0.0
        self.invuln, self.swing, self.step = 0.0, 0.0, 0.0
        self.screen, self.paused = None, False
        self.outside = None
        self.set_world("plain")
        self.playing, self.autosave_time = True, 0.0
        self.hurt_time, self.death = 0.0, 0.0
        self.effects = living.Effects()
        self.camera.follow(self.player.x, self.player.y)

    def set_world(self, name):
        self.world = name
        self.map = self.cave if name == "cave" else self.plain
        self.camera.bounds = self.map.size

    def local_enemies(self):
        return [e for e in self.enemies if e.kind.startswith("Cave") == (self.world == "cave")]

    def travel(self):
        """Go through the cave doorway."""
        if self.world == "plain":
            self.outside = (self.player.x, self.player.y)
            self.set_world("cave")
            pos = cave_map.ARRIVE
        else:
            pos = self.outside if self.outside and not self.plain.blocked(*self.outside) else DOOR
            self.set_world("plain")
        self.player.x, self.player.y = pos
        self.camera.follow(*pos)
        self.joystick.release()
        self.fade, self.invuln = FADE, 1.5
        self.audio.play("talk")
        self.notify("Forgotten Cave" if self.world == "cave" else "Plain Island")
        self.autosave()

    def load(self):
        where = None
        data = save.load(self.save_path)
        if not data:
            self.panel("Save rusak (disimpan .bak)", [("Kembali", self.main_menu)])
            return
        self.new()
        self.state, pos = data
        world, self.outside = save.place(self.save_path)
        self.set_world(world)
        if not self.map.blocked(*pos):  # otherwise stay at the spawn point
            self.player.x, self.player.y = pos
            self.camera.follow(*pos)
        else:
            if self.world == "cave":
                self.player.x, self.player.y = cave_map.ARRIVE
            self.camera.follow(self.player.x, self.player.y)
        self.invuln = 2.0  # grace period after Continue

    def save(self):
        try:
            save.save(self.save_path, self.state, [self.player.x, self.player.y], self.world, self.outside)
            self.notify("Game tersimpan")
        except OSError:
            self.notify("Gagal menyimpan")
        self.close()

    def pause(self):
        self.autosave()
        self.paused = True
        self.panel("PAUSE", [("Resume", self.close), ("Inventory", self.inventory), ("Quest Log", self.log),
                             ("Peta", self.map_screen),
                             ("Save Game", self.save),
                             ("Settings", lambda: self.settings_menu(self.pause)), ("Main Menu", self.confirm_menu)], back=self.close)

    def inventory(self):
        def use(item):
            if not (self.state.unequip(item) or self.state.use(item)):
                self.notify("Tidak bisa dipakai sekarang")
                self.close()
                return
            self.autosave()
            self.inventory()
        buttons = [(f"{ITEMS[k][0]} x{n}: {ITEMS[k][1]}" + (" [E]" if k in self.state.equip else ""),
                    lambda k=k: use(k)) for k, n in self.state.inv.items()]
        self.panel(f"INVENTORY  HP {self.state.hp}  Gold {self.state.gold}", buttons + [("Tutup", self.dismiss)],
                   ["Ketuk item [E] untuk melepas."] if self.state.equip else [])

    def log(self):
        lines = [f"{q['title']}: {self.state.status(i)} {self.state.progress(i)}/{q['need'][1]}"
                 for i, q in QUESTS.items()]
        for i, q in QUESTS.items():
            if self.state.status(i) == "Active":
                lines.append(f"{q['desc']} Hadiah: {q.get('gold') or ITEMS[q['item']][0]}")
        self.panel("QUEST LOG", [("Side Quest", self.side_log), ("Tutup", self.dismiss)], lines)

    def side_log(self, page=0):
        ids = list(living.SIDE)
        lines = []
        for k in ids[page * 4:page * 4 + 4]:
            title, desc, need, gold, item = living.SIDE[k]
            reward = f"{gold}g" + (f" + {ITEMS[item][0]}" if item else "")
            lines += [f"{title} {living.progress(self.state, k)}/{len(need)} {self.state.quests.get(k, 'Belum')}",
                      f"  {desc} ({reward})"]
        self.panel("SIDE QUEST", [("Lanjut", lambda: self.side_log((page + 1) % 4)), ("Tutup", self.dismiss)], lines)

    def map_screen(self):
        found = sum("loc_" + n in self.state.taken for n in living.REGIONS)
        self.panel("PETA", [("Tutup", self.dismiss)])
        rect, label, action = self.screen[2][0]
        rect.y = 154
        self.screen = ("PETA", [f"Wilayah {found}/5   Eksplorasi {living.explored(self.state)}%"], self.screen[2])

    def board(self):
        def act(qid):
            done = self.state.quests.get(qid) == "Completed"
            self.notify(living.board_action(self.state, qid))
            if not done and self.state.quests[qid] == "Completed":
                self.audio.play("quest")
            self.autosave()
            self.board()

        buttons = [(f"{v[0]} {living.progress(self.state, k)}/{len(v[2])} {self.state.quests.get(k, '')[:4]}",
                    lambda k=k: act(k)) for k, v in living.SIDE.items()]
        self.panel("PAPAN QUEST", buttons + [("Tutup", self.close)])

    def shop(self):
        def trade(action, item):
            if action(item):
                self.autosave()
                self.shop()
            else:
                self.notify("Gold kurang atau sudah punya")
                self.close()
        buttons = [(f"Beli {ITEMS[k][0]} ({v}g)", lambda k=k: trade(self.state.buy, k)) for k, v in PRICES.items()]
        buttons += [(f"Jual {ITEMS[k][0]} (+{v}g)", lambda k=k: trade(self.state.sell, k))
                    for k, v in SELL.items() if self.state.inv.get(k)]
        self.panel(f"TOKO  Gold {self.state.gold}", buttons + [("Tutup", self.close)])

    # ---- actions
    def notify(self, text):
        self.note, self.note_time = text, 3.0

    def near(self, pos, reach=22):
        return math.dist((self.player.x, self.player.y), pos) <= reach

    def talk(self):
        s = self.state
        done_before = list(s.quests.values()).count("Completed")
        self.interact()
        if list(s.quests.values()).count("Completed") > done_before:
            self.audio.play("quest")
        self.autosave()

    def interact(self):
        s = self.state
        if self.near(cave_map.EXIT if self.world == "cave" else DOOR, 22):
            self.travel()
            return
        if self.world == "cave":
            self.search_cave()
            return
        if self.near(NPCS["Traveler"][0]):
            s.flags["met"] = int(s.status("Q001") == "Active") or s.flags["met"]
            done = s.complete("Q001")
            self.panel("Traveler", [("OK", self.close)],
                       ["Akhirnya ada yang menemukanku! (+10 gold)" if done else
                        "Katanya gua itu menyimpan permata..." if s.status("Q002") == "Completed" else
                        "Pantai barat indah sekali."])
            self.audio.play("talk")
        elif self.near(NPCS["Merchant"][0]):
            self.audio.play("talk")
            self.shop()
        elif self.near(NPCS["Elder"][0]):
            qid = next((i for i in QUESTS if s.status(i) != "Completed"), None)
            if qid is None:
                text = "Desa kita aman. Terima kasih, Rookie!"
            elif s.accept(qid):
                text = f"Quest baru: {QUESTS[qid]['desc']}"
            elif s.complete(qid):
                q = QUESTS[qid]
                reward = f"+{q['gold']} gold" if "gold" in q else ITEMS[q["item"]][0]
                text = f"'{q['title']}' selesai! Hadiah: {reward}"
            else:
                text = f"Belum selesai: {QUESTS[qid]['desc']}"
            self.audio.play("talk")
            self.panel("Elder", [("OK", self.close)], [text])
        elif any(self.near(NPCS[n][0]) for n in HINTS):
            name = next(n for n in HINTS if self.near(NPCS[n][0]))
            before, after, qid = HINTS[name]
            if "talk_" + name not in s.taken:
                s.taken.append("talk_" + name)
            self.audio.play("talk")
            self.panel(name, [("OK", self.close)], [after if s.quests.get(qid) == "Completed" else before])
        elif self.near(living.BOARD):
            self.audio.play("talk")
            self.board()
        else:
            for oid, (_, pos) in living.OBJECTS.items():
                if oid not in CAVE_OBJECTS and self.near(pos, 18):
                    self.notify(living.interact(s, oid))
                    self.audio.play("pickup")
                    return
            for pid, (item, pos) in PICKUPS.items():
                if pid not in s.taken and self.near(pos, 16):
                    s.taken.append(pid)
                    s.add(item)
                    self.audio.play("pickup")
                    self.notify(f"Dapat {ITEMS[item][0]}")
                    break
            else:
                self.notify("Tidak ada apa-apa di sini")

    def search_cave(self):
        s = self.state
        if self.near(CHEST) and not s.flags["secret"]:
            if s.status("Q005") == "Active":
                s.flags["secret"] = 1
                self.audio.play("pickup")
                self.notify("Rahasia ditemukan! Lapor ke Elder")
            else:
                self.notify("Peti terkunci. Tanyakan pada Elder.")
            return
        for oid in sorted(CAVE_OBJECTS):
            if self.near(living.OBJECTS[oid][1], 18):
                self.notify(living.interact(s, oid))
                self.audio.play("pickup")
                return
        self.notify("Tidak ada apa-apa di sini")

    def attack(self):
        if self.cooldown or self.stamina < 15:
            return
        self.cooldown, self.stamina = 0.4, self.stamina - 15
        self.swing = 0.15
        self.audio.play("attack")
        for e in self.local_enemies():
            if e.hp > 0 and self.near((e.x, e.y), 26):
                e.hurt(self.state.damage, self.player.x, self.player.y, self.map.blocked)
                self.audio.play("hit")
                if e.hp <= 0:
                    self.state.gold += 3
                    foe = f"foe{self.enemies.index(e)}"
                    if foe not in self.state.taken:
                        self.state.taken.append(foe)
                    if e.kind == "Cave Bat":
                        self.state.add("bat_wing")
                    self.audio.play("defeat")
                    if e.kind in FOREST:
                        self.state.flags["kills"] += 1
                    self.notify(f"{e.kind} kalah (+3 gold)")
                    self.autosave()

    # ---- input and loop
    def tap(self, pos):
        if self.screen:
            if self.death:
                return True
            for rect, _, action in self.screen[2]:
                if rect.collidepoint(pos):
                    self.audio.play("click")
                    action()
                    break
            return True
        if pygame.Rect(296, 2, 22, 18).collidepoint(pos):
            self.pause()
            return True
        for name, centre in ACTIONS.items():
            if math.dist(pos, centre) <= 18:
                {"ATK": self.attack, "TALK": self.talk, "BAG": self.inventory, "LOG": self.log}[name]()
                return True
        return False

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_AC_BACK, pygame.K_ESCAPE):
            self.back_button()
        elif event.type in LEAVE:
            self.joystick.release()
            self.autosave()
            if not self.screen:  # never keep fighting while the app is away
                self.pause()
        elif event.type == RESIZED:
            self.joystick.release()
        else:
            controls.route(event, self.joystick, self.window.get_size(), self.tap, self.options["scaling"])

    def update(self, dt):
        if not self.death:  # the fade starts once the fall is over
            self.fade = max(0, self.fade - dt)
        if self.screen:
            self.death = max(0, self.death - dt)
        if not self.screen:
            p, s = self.player, self.state
            p.update(dt, self.joystick.dx, self.joystick.dy, self.map.blocked)
            self.cooldown = max(0, self.cooldown - dt)
            self.note_time = max(0, self.note_time - dt)
            self.stamina = min(100, self.stamina + 20 * dt)
            self.invuln, self.swing = max(0, self.invuln - dt), max(0, self.swing - dt)
            self.step = self.step + dt if p.moving else 0.0
            if self.step >= 0.3:
                self.step = 0.0
                self.audio.play("walk")
            self.regrow_apples()
            found = self.world == "plain" and living.discover(s, p.x, p.y)
            if found:
                self.notify(f"Ditemukan: {found}")
                self.autosave()
            self.effects.update(dt, p)
            self.hurt_time = max(0, self.hurt_time - dt)
            for e in self.local_enemies():
                hit = e.update(dt, p.x, p.y, self.map.blocked)
                if hit and not self.invuln:
                    self.invuln, self.hurt_time = 0.8, 0.3
                    self.audio.play("hit")
                    s.hp -= max(1, hit - (4 if "shield" in s.equip else 0) - (2 if "charm" in s.equip else 0))
            if s.hp <= 0:
                s.hp = 0
                self.panel("GAME OVER", [("Main Menu", self.main_menu)])
                self.death = DEATH
            else:
                self.autosave_time += dt
                if self.autosave_time >= AUTOSAVE and not any(
                        e.hp > 0 and e.state in ("chase", "attack") for e in self.local_enemies()):
                    self.autosave()
        self.camera.follow(self.player.x, self.player.y, dt)

    def regrow_apples(self):
        """Eaten or sold apples must never make Q002 impossible."""
        s = self.state
        if s.status("Q002") != "Completed":
            apples = [k for k, v in PICKUPS.items() if v[0] == "apple"]
            if s.inv.get("apple", 0) + sum(k not in s.taken for k in apples) < 5:
                s.taken = [k for k in s.taken if k not in apples]

    def text(self, text, pos, centre=False):
        img = self.texts.get(text)
        if img is None:  # render each string once
            if len(self.texts) > 200:
                self.texts.clear()
            img = self.texts[text] = self.font.render(text, False, (255, 255, 255))
        self.canvas.blit(img, img.get_rect(center=pos) if centre else pos)

    def label_lines(self, label, width):
        """A label too wide for its button is split at ': ' onto two rows."""
        return label.split(": ", 1) if self.font.size(label)[0] > width else [label]

    def draw_enemy(self, e):
        c, cam = self.canvas, self.camera
        dying = e.hp <= 0
        # Skip off-screen enemies before loading/animating their render sprite.
        if not pygame.Rect(cam.x - 16, cam.y - 16, config.WIDTH + 32, config.HEIGHT + 32).collidepoint(e.x, e.y):
            return
        if dying and e.dead_for >= 0.5:
            return
        x, y = round(e.x) - cam.x, round(e.y) - cam.y
        hop = 0 if dying else int(self.effects.clock * (8 if e.state in ("chase", "attack") else 3)) % 2
        if e.state == "attack" and e.cooldown > 0.8:  # lunge at the player
            x += 3 if self.player.x > e.x else -3
        name = e.kind.split()[-1].lower()
        img = None
        rect = pygame.Rect(x - 6, y - 5, 12, 10)
        if self.hi:
            dx, dy = self.player.x - e.x, self.player.y - e.y
            if e.state == "patrol":
                dx, dy = e.step, 0
            elif e.state == "return":
                dx, dy = e.home[0] - e.x, e.home[1] - e.y
            facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
            img = atlas.character(name, facing, not dying, self.effects.clock)
            if dying:  # squash flat
                img = pygame.transform.scale(img, (32, max(1, int(32 * (1 - e.dead_for / 0.5)))))
            self.hi.blit(img, img.get_rect(center=(2 * x, 2 * y)))
        if not dying:
            if e.flash:
                pygame.draw.rect(c, (255, 255, 255), rect, 1)
            c.fill((220, 50, 50), (rect.x, rect.y - 3, 12 * e.hp // e.max_hp, 2))

    def draw_menu(self):
        """Draw the title screen using the atlas-backed menu background."""
        self.canvas.fill((0, 0, 0, 0))
        self.menu_title()

    def menu_title(self):
        c = self.canvas
        big = self.big_font
        for word, y, colour in (("GREENWOOD", 14, (190, 235, 120)), ("CHRONICLES", 32, (250, 220, 120))):
            for dx, col in ((2, (15, 25, 20)), (0, colour)):
                img = big.render(word, False, col)
                c.blit(img, img.get_rect(center=(86 + dx, y + dx)))
        for rect, label, _ in self.screen[2]:
            c.fill((25, 35, 25), rect.move(0, 2))
            c.fill((60, 100, 60), rect)
            pygame.draw.rect(c, (200, 180, 110), rect, 1)
            self.text(label, rect.center, True)
        self.text(self.screen[0].split()[-1], (4, 168))

    def scaled_surface(self, source, size):
        """Scale into a reusable destination Surface instead of allocating every frame."""
        alpha = bool(source.get_flags() & pygame.SRCALPHA)
        key = (size, alpha)
        target = self._scaled_surfaces.get(key)
        if target is None:
            flags = pygame.SRCALPHA if alpha else 0
            target = self._scaled_surfaces[key] = pygame.Surface(size, flags, 32)
        pygame.transform.scale(source, size, target)
        return target

    def fade_surface(self, size, alpha):
        """Reuse the black fade layer; only its alpha changes during transitions."""
        layer = self._fade_surfaces.get(size)
        if layer is None:
            layer = self._fade_surfaces[size] = pygame.Surface(size)
            layer.fill((0, 0, 0))
        layer.set_alpha(alpha)
        return layer

    def draw(self):
        c, cam = self.canvas, self.camera
        # With the atlases the world is drawn on a 2x surface and `c` becomes a
        # clear overlay in logical pixels for text, bars and the HUD.
        self.hi, icons = None, []
        if self.map.art:
            self.hi = self.hi_surface
            source = pygame.Rect(2 * cam.x, 2 * cam.y, self.hi.get_width(), self.hi.get_height())
            # A fully covered viewport needs no clear: the map blit replaces every pixel.
            # Clear only at world edges, where part of the viewport lies outside the map.
            if (source.left < 0 or source.top < 0 or
                    source.right > self.map.art.get_width() or
                    source.bottom > self.map.art.get_height()):
                self.hi.fill((0, 0, 0))
            self.hi.blit(self.map.art, (0, 0), source)
            c.fill((0, 0, 0, 0))
            if self.options["effects"] == "on":
                self.effects.ground(c, self.map, cam)
            self.hi.blit(self.scaled_surface(c, self.hi.get_size()), (0, 0))
            c.fill((0, 0, 0, 0))
        else:
            self.map.draw(c, cam)
            if self.options["effects"] == "on":
                self.effects.ground(c, self.map, cam)

        visible_rect = c.get_rect()
        sprite_bounds = visible_rect.inflate(128, 128)

        def box(pos, color, w=10, h=12):
            rect = pygame.Rect(0, 0, w, h)
            rect.center = (round(pos[0]) - cam.x, round(pos[1]) - cam.y)
            c.fill(color, rect)
            return rect

        def sprite(name, pos, w=None, index=0):
            # Reuse the precomputed camera bounds; cull before atlas lookup.
            centre = (round(pos[0]) - cam.x, round(pos[1]) - cam.y)
            if not sprite_bounds.collidepoint(centre):
                return None
            if self.hi:
                if name in atlas.CHARACTERS:
                    img = atlas.character(name, "down", False, self.effects.clock)
                else:
                    img = atlas.sprite("apple_small" if name == "apple" else name)
                if img:
                    rect = pygame.Rect(0, 0, max(1, img.get_width() // 2), max(1, img.get_height() // 2))
                    rect.center = centre
                    if rect.colliderect(c.get_rect()):
                        self.hi.blit(img, img.get_rect(center=(2 * rect.centerx, 2 * rect.centery)))
                    return img
            return None

        plain = self.world == "plain"
        for pid, (item, pos) in PICKUPS.items():
            if plain and pid not in self.state.taken:
                if pid != "hidden":
                    sprite(item, pos)
        if not plain:
            sprite("chest_open" if self.state.flags["secret"] else "chest", CHEST)
        for oid, (kind, pos) in living.OBJECTS.items():
            if (oid in CAVE_OBJECTS) == plain:
                continue
            used = oid in self.state.taken
            if kind == "tree":
                sprite("tree", pos)
                if not used:
                    sprite("apple", pos)
            elif kind in ("chest", "treasure"):
                sprite("chest_open" if used else "chest", pos)
            elif kind != "door" and not (kind == "herb" and used):  # houses already show a door
                sprite(kind, pos)
        if plain:
            board_centre = (round(living.BOARD[0]) - cam.x, round(living.BOARD[1]) - cam.y)
            board_rect = pygame.Rect(0, 0, 10, 10)
            board_rect.center = board_centre
            if sprite_bounds.collidepoint(board_centre):
                sprite("board", living.BOARD)
                if any(self.state.quests.get(k) != "Completed" for k in living.SIDE):
                    self.text("?", (board_rect.centerx, board_rect.y - 5), True)
            for name, (pos, color) in NPCS.items():
                centre = (round(pos[0]) - cam.x, round(pos[1]) - cam.y)
                if not sprite_bounds.collidepoint(centre):
                    continue
                r = box(pos, color) if not sprite(name.lower(), pos, 12) else pygame.Rect(
                    pos[0] - cam.x - 5, pos[1] - cam.y - 7, 10, 12)
                mark = name == "Elder" and any(self.state.status(q) != "Completed" for q in QUESTS)
                self.text(name + (" !" if mark else ""), (r.centerx, r.y - 5), True)
        for e in self.local_enemies():
            self.draw_enemy(e)
        if self.death or self.hurt_time or int(self.invuln * 10) % 2 == 0:  # blink while invulnerable
            fallen = 1 - self.death / DEATH if self.state.hp <= 0 else 0
            if self.hi:
                self.player.draw_atlas(self.hi, cam, self.swing, self.hurt_time, fallen)
            else:
                self.player.draw(c, cam, self.swing, self.hurt_time, fallen)
        if self.swing:
            pygame.draw.circle(c, (255, 255, 200), (round(self.player.x) - cam.x, round(self.player.y) - cam.y), 16, 1)
        if plain and self.options["effects"] == "on":
            self.effects.sky(c)
        c.fill((200, 50, 50), (4, 4, max(0, self.state.hp), 5))
        c.fill((220, 190, 60), (4, 11, int(self.stamina), 3))
        if self.hi:
            icons.append((atlas.sprite("coin_small"), (3, 17)))
        else:
            c.blit(atlas.sprite("gold"), (4, 17))
        self.text(str(self.state.gold), (14, 16))
        if self.note_time:
            self.text(self.note, (160, 30), True)
        self.joystick.draw(c, self.options["opacity"] / 100)
        for name, centre in ACTIONS.items():
            pressed = name == "ATK" and self.cooldown > 0.2
            pygame.draw.circle(c, (230, 230, 120) if pressed else (40, 40, 60), centre, 17)
            self.text(name, centre, True)
        c.fill((40, 40, 60), (296, 2, 22, 18))
        self.text("II", (307, 11), True)
        if self.screen and self.screen[0].startswith(MENU):
            self.draw_menu()
        elif self.screen and not self.death:  # let the fall play first
            title, lines, rows = self.screen
            c.fill((20, 20, 35))
            icons.clear()
            self.text(title, (160, 10), True)
            for i, line in enumerate(lines):
                self.text(line, (8, 22 + 12 * i))
            if title == "PETA":
                world_w, world_h = self.map.size
                wide = 100 * world_w // world_h
                c.blit(pygame.transform.scale(self.map.mini, (wide, 100)), (160 - wide // 2, 40))
                c.fill((255, 255, 255), (159 - wide // 2 + int(self.player.x * wide / world_w),
                                         39 + int(self.player.y * 100 / world_h), 3, 3))
            for rect, label, _ in rows:
                c.fill((70, 70, 110), rect)
                parts = self.label_lines(label, rect.w)
                for i, part in enumerate(parts):
                    self.text(part, (rect.centerx, rect.centery + 9 * i - 4.5 * (len(parts) - 1)), True)
                item = next((k for k, v in ITEMS.items() if label.startswith(v[0] + " x")), None)
                if item and self.hi and atlas.sprite(item):
                    icons.append((atlas.sprite(item), (rect.x + 1, rect.y + 2)))
        if self.screen and self.screen[0].startswith(MENU):
            icons.clear()
        if self.hi:  # overlay, then atlas icons at their native size
            if not (self.screen and self.screen[0].startswith(MENU)):
                self.hi.blit(pygame.transform.scale(c, self.hi.get_size()), (0, 0))
            else:
                self.hi.blit(atlas_menu(self.hi.get_size()), (0, 0))
                self.hi.blit(pygame.transform.scale(c, self.hi.get_size()), (0, 0))
            for img, (x, y) in icons:
                self.hi.blit(img, (2 * x, 2 * y))
            c = self.hi
        if self.fade and not self.death:
            c.blit(self.fade_surface(c.get_size(), int(255 * self.fade / FADE)), (0, 0))
        view = controls.viewport(self.window.get_size(), self.options["scaling"])
        self.window.fill((0, 0, 0))
        # pygame.transform.scale is nearest-neighbour (no smoothing)
        self.window.blit(self.scaled_surface(c, view.size), view)
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(config.FPS) / 1000, config.MAX_DT)
            for event in pygame.event.get():
                self.handle(event)
            if self.profile_frames:
                started = time.perf_counter()
                self.update(dt)
                updated = time.perf_counter()
                self.draw()
                finished = time.perf_counter()
                self.profile_update_ms += (updated - started) * 1000
                self.profile_draw_ms += (finished - updated) * 1000
                self.profile_total_ms += (finished - started) * 1000
                self.profile_count += 1
                if self.profile_count >= 300:
                    n = self.profile_count
                    print(
                        "GREENWOOD_PROFILE frames={} avg_update_ms={:.3f} avg_draw_ms={:.3f} avg_game_ms={:.3f} fps_cap={}".format(
                            n, self.profile_update_ms / n, self.profile_draw_ms / n,
                            self.profile_total_ms / n, config.FPS
                        ),
                        flush=True,
                    )
                    self.profile_count = 0
                    self.profile_update_ms = self.profile_draw_ms = self.profile_total_ms = 0.0
            else:
                self.update(dt)
                self.draw()
        pygame.quit()
