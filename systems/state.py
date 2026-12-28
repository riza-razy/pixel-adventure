"""Game rules: inventory, quests, shop. No drawing here."""
import json
from pathlib import Path

QUESTS = json.loads((Path(__file__).parent.parent / "data" / "quests.json").read_text())
ITEMS = {"apple": ("Apple", "+20 HP"), "potion": ("Health Potion", "+50 HP"),
         "iron_sword": ("Iron Sword", "Damage 25"), "shield": ("Wooden Shield", "Damage masuk -4"),
         "rare_gem": ("Rare Gem", "Permata langka"), "old_sword": ("Pedang Penjaga", "Barang quest"),
         "herb": ("Herba", "+10 HP"), "bat_wing": ("Sayap Kelelawar", "Jual 8g"),
         "charm": ("Jimat Penjelajah", "Damage masuk -2")}
PRICES = {"potion": 15, "shield": 30}
SELL = {"apple": 2, "potion": 7, "rare_gem": 100, "herb": 4, "bat_wing": 8}


class State:
    def __init__(self):
        self.hp, self.gold, self.inv = 100, 0, {}
        self.equip = []
        self.quests = {}      # id -> "Active" / "Completed"
        self.flags = {"met": 0, "kills": 0, "secret": 0}
        self.taken = []       # collected pickup ids

    def add(self, item, n=1):
        self.inv[item] = self.inv.get(item, 0) + n
        if self.inv[item] <= 0:
            del self.inv[item]

    def status(self, qid):
        if qid in self.quests:
            return self.quests[qid]
        ids = list(QUESTS)
        i = ids.index(qid)
        return "Available" if i == 0 or self.quests.get(ids[i - 1]) == "Completed" else "Locked"

    def progress(self, qid):
        if self.status(qid) == "Completed":
            return QUESTS[qid]["need"][1]
        key, n = QUESTS[qid]["need"]
        return min(n, self.flags.get(key, self.inv.get(key, 0)))

    def accept(self, qid):
        if self.status(qid) != "Available":
            return False
        self.quests[qid] = "Active"
        if qid == "Q004":
            self.flags["kills"] = 0
        return True

    def complete(self, qid):
        q = QUESTS[qid]
        key, n = q["need"]
        if self.status(qid) != "Active" or self.progress(qid) < n:
            return False
        if key in self.inv:
            self.add(key, -n)
        self.quests[qid] = "Completed"
        self.gold += q.get("gold", 0)
        if "item" in q:
            self.add(q["item"])
        return True

    def use(self, item):
        if not self.inv.get(item):
            return False
        heal = {"apple": 20, "potion": 50, "herb": 10}.get(item)
        if heal and self.hp < 100:
            self.hp = min(100, self.hp + heal)
            self.add(item, -1)
        elif item in ("iron_sword", "shield", "charm") and item not in self.equip:
            self.equip.append(item)
        else:
            return False
        return True

    def unequip(self, item):
        if item not in self.equip:
            return False
        self.equip.remove(item)
        return True

    def buy(self, item):
        if self.gold < PRICES[item] or (item == "shield" and self.inv.get(item)):
            return False
        self.gold -= PRICES[item]
        self.add(item)
        return True

    def sell(self, item):
        if not self.inv.get(item) or item not in SELL:
            return False
        self.add(item, -1)
        self.gold += SELL[item]
        return True

    @property
    def damage(self):
        return 25 if "iron_sword" in self.equip else 10
