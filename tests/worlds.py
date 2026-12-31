"""Put the player in the world that holds a target (cave content moved indoors)."""


def enter(game, G, pos=None, enemy=None):
    cave = [G.CHEST] + [G.living.OBJECTS[i][1] for i in G.CAVE_OBJECTS]
    inside = enemy.kind.startswith("Cave") if enemy else pos in cave
    game.set_world("cave" if inside else "plain")
