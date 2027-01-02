import os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import game as G
from tests import worlds


class GameRules(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.g = G.Game(Path(self.dir.name) / "save.json")
        self.g.new()

    def tearDown(self):
        self.dir.cleanup()

    def at(self, pos):
        worlds.enter(self.g, G, pos)
        self.g.player.x, self.g.player.y = pos
        self.g.close()
        self.g.talk()

    def test_all_targets_reachable(self):
        g = self.g
        cave = [G.living.OBJECTS[i][1] for i in G.CAVE_OBJECTS] + [G.CHEST, G.cave_map.EXIT]
        plain = [p for p, _ in G.NPCS.values()] + [p for _, p in G.PICKUPS.values()] + [G.living.BOARD, G.DOOR]
        plain += [p for i, (_, p) in G.living.OBJECTS.items() if i not in G.CAVE_OBJECTS]
        cave += [(x, y) for k, x, y in G.FOES if k.startswith("Cave")]
        plain += [(x, y) for k, x, y in G.FOES if not k.startswith("Cave")]
        for name, start, targets in (("plain", G.SPAWN, plain), ("cave", G.cave_map.ARRIVE, cave)):
            g.set_world(name)
            seen, todo = set(), [start]
            while todo:
                x, y = todo.pop()
                if (x, y) not in seen and not g.map.blocked(x, y):
                    seen.add((x, y))
                    todo += [(x + 8, y), (x - 8, y), (x, y + 8), (x, y - 8)]
            for t in targets:
                self.assertTrue(any(abs(t[0] - x) <= 8 and abs(t[1] - y) <= 8 for x, y in seen), (name, t))

    def test_collision(self):
        for tile in "wh":
            row, col = next((r, c) for r, line in enumerate(self.g.map.grid) for c, v in enumerate(line) if v == tile)
            self.assertTrue(self.g.map.blocked(col * 16 + 8, row * 16 + 8))

    def test_full_quest_chain_rewards_once(self):
        g, s, elder = self.g, self.g.state, G.NPCS["Elder"][0]
        self.at(elder)
        self.at(G.NPCS["Traveler"][0])
        self.assertEqual(s.gold, 10)
        self.assertFalse(s.complete("Q001"))
        self.at(elder)
        for pid, (_, pos) in G.PICKUPS.items():
            self.at(pos)
        self.at(elder)                     # finish Q002
        self.at(elder); self.at(elder)     # accept and finish Q003
        self.assertEqual(s.inv["iron_sword"], 1)
        self.at(elder)
        s.use("iron_sword")
        for e in g.enemies[:3]:
            worlds.enter(g, G, enemy=e)
            g.player.x, g.player.y = e.x, e.y
            worlds.enter(self.g, G, enemy=e)
            while e.hp > 0:
                g.cooldown, g.stamina = 0, 100
                g.attack()
        self.at(elder); self.at(elder)
        self.at(G.CHEST)
        self.at(elder)
        self.assertEqual([s.status(q) for q in G.QUESTS], ["Completed"] * 5)
        gold = s.gold
        self.at(elder)
        self.assertEqual((s.gold, s.inv["rare_gem"]), (gold, 1))

    def test_inventory_and_shop(self):
        s = self.g.state
        self.assertFalse(s.buy("potion"))
        s.gold, s.hp = 50, 40
        self.assertTrue(s.buy("potion") and s.use("potion"))
        self.assertEqual((s.hp, s.gold, s.inv), (90, 35, {}))
        self.assertFalse(s.sell("potion"))

    def test_enemy_damage_and_game_over(self):
        g = self.g
        g.player.x, g.player.y = g.enemies[0].x, g.enemies[0].y
        g.state.hp = 5
        g.update(0.02)
        self.assertEqual(g.screen[0], "GAME OVER")

    def test_save_load_and_corrupt(self):
        g = self.g
        g.state.gold = 77
        g.save()
        g.new()
        g.load()
        self.assertEqual(g.state.gold, 77)
        g.save_path.write_text("{rusak")
        g.load()
        self.assertTrue(g.save_path.with_suffix(".bak").exists())

    def test_render_surfaces_are_reused(self):
        source = G.pygame.Surface((8, 8), G.pygame.SRCALPHA)
        scaled = self.g.scaled_surface(source, (16, 16))
        self.assertIs(scaled, self.g.scaled_surface(source, (16, 16)))
        fade = self.g.fade_surface((16, 16), 100)
        self.assertIs(fade, self.g.fade_surface((16, 16), 200))
        self.assertEqual(fade.get_alpha(), 200)

    def test_draw_scales_into_reused_surfaces(self):
        self.g.draw()
        self.g.main_menu()
        self.g.draw()
        transform_scale = G.pygame.transform.scale
        with patch.object(G.pygame.transform, "scale", wraps=transform_scale) as scale:
            self.g.draw()
        self.assertTrue(scale.called)
        self.assertTrue(all(len(call.args) >= 3 for call in scale.call_args_list))

    def test_dying_enemy_scales_into_reused_surface(self):
        enemy = self.g.enemies[0]
        enemy.hp, enemy.dead_for, enemy.state = 0, 0.25, "dead"
        self.g.draw()
        transform_scale = G.pygame.transform.scale
        with patch.object(G.pygame.transform, "scale", wraps=transform_scale) as scale:
            self.g.draw()
        self.assertTrue(scale.called)
        self.assertTrue(all(len(call.args) >= 3 for call in scale.call_args_list))

    def test_player_hurt_sprite_is_cached(self):
        player = self.g.player
        source = G.atlas.character("rookie", player.facing, player.moving, player.time)
        player.draw_atlas(self.g.hi_surface, self.g.camera, hurt=0.2)
        hurt_image = player._hurt_images[id(source)]
        player.draw_atlas(self.g.hi_surface, self.g.camera, hurt=0.1)
        self.assertIs(player._hurt_images[id(source)], hurt_image)

    def test_atlas_cells_are_cached(self):
        sheet = G.pygame.Surface((8, 8), G.pygame.SRCALPHA)
        old_sheets = G.atlas._sheets
        key = ("test_cache", 1, 1, 3, 3)
        old_cell = G.atlas._cells.pop(key, None)
        try:
            G.atlas._sheets = {"test_cache": sheet}
            first = G.atlas.cell(*key)
            second = G.atlas.cell(*key)
            self.assertIs(first, second)
        finally:
            G.atlas._sheets = old_sheets
            G.atlas._cells.pop(key, None)
            if old_cell is not None:
                G.atlas._cells[key] = old_cell

    def test_effect_particles_update_in_place(self):
        effects = G.living.Effects()
        particles = [[10, 20, 0.1], [30, 40, 0.5]]
        effects.dust = particles
        player = self.g.player
        player.moving = False
        effects.update(0.2, player)
        self.assertIs(effects.dust, particles)
        self.assertEqual(len(effects.dust), 1)
        self.assertAlmostEqual(effects.dust[0][2], 0.3)

    def test_effects_off_skips_particles_but_keeps_clock(self):
        self.g.options["effects"] = "off"
        self.g.effects.dust.append([10, 20, 0.5])
        self.g.joystick.dx = 1
        self.g.update(0.2)
        self.assertEqual(self.g.effects.dust, [])
        self.assertAlmostEqual(self.g.effects.clock, 0.2)

    def test_every_screen_draws(self):
        for screen in (self.g.main_menu, self.g.pause, self.g.inventory, self.g.log, self.g.shop, self.g.close):
            screen()
            self.g.draw()


if __name__ == "__main__":
    unittest.main()
