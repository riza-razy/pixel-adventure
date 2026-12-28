import math
import os
import pygame
import config
from core import input as controls
from core.camera import Camera
from entities.enemy import Enemy
from entities.player import Player
from systems import save, settings
from systems.audio import Audio
from systems.state import ITEMS, PRICES, QUESTS, SELL, State
from ui import assets
from ui.joystick import Joystick
from world import living
from world.tilemap import T, TileMap

SPAWN = (480, 344)
NPCS = {"Elder": ((448, 328), (240, 220, 90)), "Traveler": ((200, 336), (80, 200, 220)),
        "Merchant": ((608, 336), (220, 120, 220)),
        "Guard": ((700, 344), (80, 100, 170)), "Villager": ((320, 352), (90, 160, 90)),
        "Hermit": ((360, 520), (130, 110, 90))}
HINTS = {"Guard": ("Kelelawar mengganggu gua.", "Gua aman berkatmu!", "S009"),
         "Villager": ("Herba tumbuh di selatan dan barat.", "Obatnya manjur, terima kasih!", "S006"),
         "Hermit": ("Lembah tenggara menyimpan harta.", "Kau pemburu harta sejati.", "S010")}
PICKUPS = {f"apple{i}": ("apple", (c * T + 8, r * T + 8)) for i, (c, r) in
           enumerate(((8, 6), (14, 12), (20, 4), (25, 10), (35, 8), (12, 18), (37, 14)))}
PICKUPS["sword"] = ("old_sword", (72, 56))
PICKUPS["hidden"] = ("potion", (120, 424))  # hidden under a bush by the lake
CHEST = (792, 88)
FOES = (("Forest Slime", 160, 128), ("Forest Slime", 376, 168), ("Wild Mushroom", 560, 120),
        ("Wild Mushroom", 264, 72), ("Cave Guardian", 792, 136),
        ("Cave Bat", 720, 180), ("Cave Bat", 856, 180))
ACTIONS = {"ATK": (296, 148), "TALK": (258, 154), "BAG": (296, 108), "LOG": (258, 114)}
FOREST = ("Forest Slime", "Wild Mushroom")  # the monsters Q004 counts
AUTOSAVE, FADE, DEATH = 20.0, 0.15, 0.9  # seconds
# Looked up by name: the Android recipe ships an older pygame that may lack some.
LEAVE = tuple(t for t in (getattr(pygame, n, None) for n in ("WINDOWFOCUSLOST", "APP_WILLENTERBACKGROUND")) if t is not None)
RESIZED = getattr(pygame, "WINDOWSIZECHANGED", None)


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
        self.canvas = pygame.Surface((config.WIDTH, config.HEIGHT))
        self.font = pygame.font.Font(None, 14)
        self.texts = {}
        self.clock = pygame.time.Clock()
        self.save_path = save_path or save.default_path()
        self.map, self.camera, self.joystick = TileMap([p for _, p in PICKUPS.values()] + [f[1:] for f in FOES]
                                             + [p for _, p in living.OBJECTS.values()]), Camera(), Joystick()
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
                e.hp > 0 and e.state in ("chase", "attack") for e in self.enemies):
            return True  # keep the last safe save instead of a near-death one
        self.autosave_time = 0.0
        try:
            save.save(self.save_path, self.state, [self.player.x, self.player.y])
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
        self.panel(f"PIXEL ADVENTURE v{config.VERSION}", buttons, back=self.confirm_exit)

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
        self.playing, self.autosave_time = True, 0.0
        self.hurt_time, self.death = 0.0, 0.0
        self.effects = living.Effects()
        self.camera.follow(self.player.x, self.player.y)

    def load(self):
        data = save.load(self.save_path)
        if not data:
            self.panel("Save rusak (disimpan .bak)", [("Kembali", self.main_menu)])
            return
        self.new()
        self.state, pos = data
        if not self.map.blocked(*pos):  # otherwise stay at the spawn point
            self.player.x, self.player.y = pos
            self.camera.follow(*pos)
        self.invuln = 2.0  # grace period after Continue

    def save(self):
        try:
            save.save(self.save_path, self.state, [self.player.x, self.player.y])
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
        if self.near(NPCS["Traveler"][0]):
            s.flags["met"] = int(s.status("Q001") == "Active") or s.flags["met"]
            done = s.complete("Q001")
            self.panel("Traveler", [("OK", self.close)],
                       ["Akhirnya ada yang menemukanku! (+10 gold)" if done else
                        "Katanya gua itu menyimpan permata..." if s.status("Q002") == "Completed" else
                        "Danau di barat daya indah sekali."])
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
                text = f"Hebat! '{QUESTS[qid]['title']}' selesai."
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
        elif self.near(CHEST) and s.status("Q005") == "Active" and not s.flags["secret"]:
            s.flags["secret"] = 1
            self.notify("Rahasia ditemukan! Lapor ke Elder")
        else:
            for oid, (_, pos) in living.OBJECTS.items():
                if self.near(pos, 18):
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

    def attack(self):
        if self.cooldown or self.stamina < 15:
            return
        self.cooldown, self.stamina = 0.4, self.stamina - 15
        self.swing = 0.15
        self.audio.play("attack")
        for e in self.enemies:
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
            found = living.discover(s, p.x, p.y)
            if found:
                self.notify(f"Ditemukan: {found}")
                self.autosave()
            self.effects.update(dt, p)
            self.hurt_time = max(0, self.hurt_time - dt)
            for e in self.enemies:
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
                        e.hp > 0 and e.state in ("chase", "attack") for e in self.enemies):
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
        if dying and e.dead_for >= 0.5:
            return
        x, y = round(e.x) - cam.x, round(e.y) - cam.y
        hop = 0 if dying else int(self.effects.clock * (8 if e.state in ("chase", "attack") else 3)) % 2
        if e.state == "attack" and e.cooldown > 0.8:  # lunge at the player
            x += 3 if self.player.x > e.x else -3
        img = assets.frame(e.kind.split()[-1].lower(), hop, 12)
        rect = pygame.Rect(x - 6, y - 5, 12, 10)
        if img:
            if self.player.x < e.x:
                img = pygame.transform.flip(img, True, False)
            if dying:  # squash flat
                img = pygame.transform.scale(img, (12, max(1, int(10 * (1 - e.dead_for / 0.5)))))
            c.blit(img, img.get_rect(center=(x, y)))
        else:
            c.fill(e.color, rect)
        if not dying:
            if e.flash:
                pygame.draw.rect(c, (255, 255, 255), rect, 1)
            c.fill((220, 50, 50), (rect.x, rect.y - 3, 12 * e.hp // e.max_hp, 2))

    def draw(self):
        c, cam = self.canvas, self.camera
        self.map.draw(c, cam)
        self.effects.ground(c, self.map, cam)

        def box(pos, color, w=10, h=12):
            rect = pygame.Rect(0, 0, w, h)
            rect.center = (round(pos[0]) - cam.x, round(pos[1]) - cam.y)
            c.fill(color, rect)
            return rect

        def sprite(name, pos, w=None, index=0):
            img = assets.frame(name, index, w) if w else assets.image(name)
            if img:
                c.blit(img, img.get_rect(center=(round(pos[0]) - cam.x, round(pos[1]) - cam.y)))
            return img

        for pid, (item, pos) in PICKUPS.items():
            if pid not in self.state.taken:
                if pid != "hidden":
                    sprite(item, pos)
        sprite("chest_open" if self.state.flags["secret"] else "chest", CHEST)
        for oid, (kind, pos) in living.OBJECTS.items():
            used = oid in self.state.taken
            if kind == "tree":
                sprite("tree", pos)
                if not used:
                    sprite("apple", pos)
            elif kind in ("chest", "treasure"):
                sprite("chest_open" if used else "chest", pos)
            elif not (kind == "herb" and used):
                sprite(kind, pos)
        r = box(living.BOARD, (130, 90, 50), 10, 10)
        sprite("board", living.BOARD)
        if any(self.state.quests.get(k) != "Completed" for k in living.SIDE):
            self.text("?", (r.centerx, r.y - 5), True)
        for name, (pos, color) in NPCS.items():
            r = box(pos, color) if not sprite(name.lower(), pos, 12) else pygame.Rect(
                pos[0] - cam.x - 5, pos[1] - cam.y - 7, 10, 12)
            mark = name == "Elder" and any(self.state.status(q) != "Completed" for q in QUESTS)
            self.text(name + (" !" if mark else ""), (r.centerx, r.y - 5), True)
        for e in self.enemies:
            self.draw_enemy(e)
        if self.death or self.hurt_time or int(self.invuln * 10) % 2 == 0:  # blink while invulnerable
            fallen = 1 - self.death / DEATH if self.state.hp <= 0 else 0
            self.player.draw(c, cam, self.swing, self.hurt_time, fallen)
        if self.swing:
            pygame.draw.circle(c, (255, 255, 200), (round(self.player.x) - cam.x, round(self.player.y) - cam.y), 16, 1)
        self.effects.sky(c)
        c.fill((200, 50, 50), (4, 4, max(0, self.state.hp), 5))
        c.fill((220, 190, 60), (4, 11, int(self.stamina), 3))
        c.blit(assets.image("gold") or self.font.render("G", False, (245, 205, 70)), (4, 17))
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
        if self.screen and not self.death:  # let the fall play first
            title, lines, rows = self.screen
            c.fill((20, 20, 35))
            self.text(title, (160, 10), True)
            for i, line in enumerate(lines):
                self.text(line, (8, 22 + 12 * i))
            if title == "PETA":
                c.blit(pygame.transform.scale(self.map.mini, (150, 100)), (85, 40))
                c.fill((255, 255, 255), (84 + int(self.player.x * 150 / config.WORLD_W),
                                         39 + int(self.player.y * 100 / config.WORLD_H), 3, 3))
            for rect, label, _ in rows:
                c.fill((70, 70, 110), rect)
                parts = self.label_lines(label, rect.w)
                for i, part in enumerate(parts):
                    self.text(part, (rect.centerx, rect.centery + 9 * i - 4.5 * (len(parts) - 1)), True)
                item = next((k for k, v in ITEMS.items() if label.startswith(v[0] + " x")), None)
                if item and assets.image(item):
                    c.blit(assets.image(item), (rect.x + 2, rect.y + 6))
        if self.fade and not self.death:
            veil = pygame.Surface((config.WIDTH, config.HEIGHT))
            veil.fill((0, 0, 0))
            veil.set_alpha(int(255 * self.fade / FADE))
            c.blit(veil, (0, 0))
        view = controls.viewport(self.window.get_size(), self.options["scaling"])
        self.window.fill((0, 0, 0))
        # pygame.transform.scale is nearest-neighbour (no smoothing)
        self.window.blit(pygame.transform.scale(c, view.size), view)
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(config.FPS) / 1000, config.MAX_DT)
            for event in pygame.event.get():
                self.handle(event)
            self.update(dt)
            self.draw()
        pygame.quit()
