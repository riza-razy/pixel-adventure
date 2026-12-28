import math
import config

DETECT, LEASH, PATROL = 80, 112, 24

# name: (hp, damage, speed, colour)
KINDS = {"Forest Slime": (30, 8, 28, (90, 220, 120)), "Wild Mushroom": (40, 10, 22, (210, 90, 70)),
         "Cave Guardian": (100, 18, 30, (150, 90, 200)),
         "Cave Bat": (20, 6, 45, (110, 90, 140))}


class Enemy:
    def __init__(self, kind, x, y):
        self.kind, self.home = kind, (x, y)
        self.max_hp, self.damage, self.speed, self.color = KINDS[kind]
        self.reset()

    def reset(self):
        self.x, self.y = self.home
        self.hp, self.cooldown, self.dead_for = self.max_hp, 0.0, 0.0
        self.state, self.flash = "patrol", 0.0
        self.step, self.returning, self.aggro = 1, 0.0, 0.0

    def hurt(self, amount, px, py, blocked):
        self.hp -= amount
        self.flash, self.aggro = 0.15, 3.0
        dist = math.dist((px, py), (self.x, self.y)) or 1
        for _ in range(5):  # knockback in small steps so walls stop it
            x, y = self.x + (self.x - px) / dist * 2, self.y + (self.y - py) / dist * 2
            if blocked(x, y):
                break
            self.x, self.y = x, y
        if self.hp <= 0:
            self.state = "dead"

    def sees(self, px, py, blocked):
        """True when no solid tile lies between the enemy and the player."""
        n = int(math.dist((px, py), (self.x, self.y)) // 6)
        return not any(blocked(self.x + (px - self.x) * i / n, self.y + (py - self.y) * i / n)
                       for i in range(1, n))

    def update(self, dt, px, py, blocked):
        """Chase a nearby player. Returns damage dealt this frame."""
        self.flash = max(0, self.flash - dt)
        if self.hp <= 0:
            self.state = "dead"
            self.dead_for += dt
            if self.dead_for >= 20 and math.dist((px, py), self.home) > config.WIDTH:
                self.reset()
            return 0
        self.cooldown = max(0, self.cooldown - dt)
        self.aggro = max(0, self.aggro - dt)
        dist = math.dist((px, py), (self.x, self.y))
        hx, hy = self.home
        away = math.dist((self.x, self.y), self.home)
        if away > LEASH:
            self.returning = 0.01
        if dist <= 12:
            self.state = "attack"
            if not self.cooldown:
                self.cooldown = 1.0
                return self.damage
            return 0
        if self.returning:
            self.returning += dt
            if away < 4 or self.returning > 8:  # stuck behind a wall: go home
                if away >= 4:
                    self.x, self.y = self.home
                self.returning = 0.0
            self.state, tx, ty = "return", hx, hy
        elif self.aggro or (dist < DETECT * (1.25 if self.state == "chase" else 1)
                             and self.sees(px, py, blocked)):
            self.state, tx, ty = "chase", px, py
        else:
            self.state, tx, ty = "patrol", hx + self.step * PATROL, hy
            if abs(self.x - tx) < 2 or blocked(self.x + self.step * 2, self.y):
                self.step = -self.step
        gap = math.dist((tx, ty), (self.x, self.y))
        if gap < 1:
            return 0
        speed = self.speed * (0.5 if self.state == "patrol" else 1)
        move = min(gap, speed * dt)
        x = self.x + (tx - self.x) / gap * move
        y = self.y + (ty - self.y) / gap * move
        before = (self.x, self.y)
        if not blocked(x, self.y):
            self.x = x
        if not blocked(self.x, y):
            self.y = y
        if self.state != "patrol" and math.dist(before, (self.x, self.y)) < move * 0.2:
            sx, sy = -(ty - self.y) / gap * move, (tx - self.x) / gap * move
            for sign in (1, -1):  # stuck head-on: sidestep the obstacle
                if not blocked(self.x + sx * sign, self.y + sy * sign):
                    self.x, self.y = self.x + sx * sign, self.y + sy * sign
                    break
        return 0
