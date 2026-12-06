"""
Upgrade tree for Homework Business (game logic layer).

Programmers: Mason West (upgrade tree), Sione Daniels (expanded main baseline),
Han Zheng (release integration, with Codex assistance).
Revisions: 2026-12-04, original tree. 2026-12-05, tier and campaign integration.
Preconditions: a valid item catalog and a game object with the relevant currencies.
Postconditions: accepted purchases update ownership and recompute game stats.
Errors: invalid catalog references raise ValueError. Locked purchases return a reason.

No UI code, and it doesn't import the main game. It works on any game
object with plain attributes: funds, reputation, answer_value,
income_per_second (e.g. HomeworkGame, or a model class later).

Progression:
  * PRODUCERS are a one-time purchase (own at most 1 of each) and add
    passive income.
  * Each producer automatically gets a chain of TIER UPGRADES (own the
    producer -> tier 1 -> tier 2 -> ...) that boost its output. A tier's
    price is derived from the extra income/second it adds, so a bigger
    boost costs proportionally more instead of coming from a cost table.
  * One-time UPGRADES boost answers or income and can need reputation.
All of that lives in upgrades.json.

Using it from the main game
---------------------------
    from upgrade_tree import UpgradeTree

    self.tree = UpgradeTree.from_file()        # in __init__
    self.tree.apply_stats(self)                # sets self.answer_value / self.income_per_second

    ok, msg = self.tree.purchase(item_id, self)   # upgrade button clicked
    self.tree.tick(self, seconds=1)               # once a second: adds passive income to funds

    self.tree.shop_list(self)                  # what to draw in the shop (list of dicts)
    self.tree.save_state() / restore_state(d)  # for the save system

Adding content (upgrades.json only, no code)
--------------------------------------------
New producer:  add an entry under "producers" with name, description,
               base_cost, produces, requires. Its tier upgrades (one per
               entry in settings.tier_upgrades.output_multiplier) appear
               automatically, each priced from the income it adds.
New upgrade:   add an entry under "upgrades" with name, description, cost,
               requires, effects.

requires:  {"owned": {"flashcards": 1}}           own Flashcards (producers cap at 1, see above)
           {"owned": {"flashcards_tier2": 1}}     own that tier upgrade (i.e. progressed that far)
           {"stats": {"reputation": 15}}          game.reputation >= 15
effects:   {"stat": "answer_value", "op": "add", "value": 2}
           {"stat": "income_per_second", "op": "mult", "value": 1.1}
           {"stat": "answer_value", "op": "add_percent_of",
            "source": "income_per_second", "value": 1}
           {"producer": "flashcards", "op": "mult", "value": 2}

Adding new behaviour (small code changes)
-----------------------------------------
New kind of effect:       register_effect("name", phase, function)
New kind of requirement:  register_requirement("name", function)
New stat:                 add it to DEFAULT_BASE_STATS and use it in the main game.
See the examples next to EFFECT_OPS and REQUIREMENTS below.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

DEFAULT_UPGRADES_FILE = Path(__file__).with_name("upgrades.json")
DEFAULT_BASE_STATS = {"answer_value": 5, "income_per_second": 0}


# ---------------------------------------------------------------------------
# Effects: how an owned item changes a stat.
# Each op has a phase; lower phases run first (all adds, then all mults, ...).
# fn(stats, effect, count) changes `stats` in place; count = how many are owned.
# ---------------------------------------------------------------------------
EFFECT_OPS: dict[str, tuple[int, Callable[[dict, dict, int], None]]] = {}


def register_effect(op: str, phase: int, fn: Callable[[dict, dict, int], None]) -> None:
    EFFECT_OPS[op] = (phase, fn)


def _add(stats, eff, n):
    stats[eff["stat"]] = stats.get(eff["stat"], 0) + eff["value"] * n


def _mult(stats, eff, n):
    stats[eff["stat"]] = stats.get(eff["stat"], 0) * eff["value"] ** n


def _add_percent_of(stats, eff, n):
    stats[eff["stat"]] = stats.get(eff["stat"], 0) + stats.get(eff["source"], 0) * eff["value"] / 100 * n


register_effect("add", 1, _add)
register_effect("mult", 2, _mult)
register_effect("add_percent_of", 3, _add_percent_of)   # runs last so it sees final income


# ---------------------------------------------------------------------------
# Requirements: when an item can be bought.
# fn(tree, game, spec) -> bool, where spec is the value in "requires".
# ---------------------------------------------------------------------------
REQUIREMENTS: dict[str, Callable[["UpgradeTree", object, dict], bool]] = {}


def register_requirement(name: str, fn: Callable[["UpgradeTree", object, dict], bool]) -> None:
    REQUIREMENTS[name] = fn


register_requirement("owned", lambda tree, game, spec: all(tree.owned.get(i, 0) >= n for i, n in spec.items()))
register_requirement("stats", lambda tree, game, spec: all(getattr(game, s, 0) >= n for s, n in spec.items()))


# ---------------------------------------------------------------------------
@dataclass
class Item:
    id: str
    kind: str                         # "producer" or "upgrade"
    name: str
    description: str
    base_cost: float
    cost_growth: float = 1.0          # price of next = base_cost * cost_growth ** owned
    currency: str = "funds"
    max_owned: int | None = None      # None = unlimited
    requires: dict = field(default_factory=dict)
    effects: list[dict] = field(default_factory=list)
    produces: dict[str, float] = field(default_factory=dict)   # per one owned (producers)


class UpgradeTree:
    def __init__(self, items: dict[str, Item], base_stats: dict | None = None):
        self.items = items
        self.base_stats = dict(DEFAULT_BASE_STATS if base_stats is None else base_stats)
        for item in items.values():
            for stat in item.produces:
                self.base_stats.setdefault(stat, 0)
        self.owned: dict[str, int] = {iid: 0 for iid in items}
        self._validate()

    # ---------------- loading ----------------
    @classmethod
    def from_dict(cls, data: dict, base_stats: dict | None = None) -> "UpgradeTree":
        settings = data.get("settings", {})
        growth = settings.get("producer_cost_growth", 1.15)
        tiers = settings.get("tier_upgrades")
        payoff_seconds = settings.get("tier_upgrade_payoff_seconds", 1500)
        items: dict[str, Item] = {}

        def add(item: Item):
            if item.id in items:
                raise ValueError(f"Duplicate id '{item.id}' in upgrades.json")
            items[item.id] = item

        for pid, info in data.get("producers", {}).items():
            # producers are a one-time purchase (max_owned=1 by default): you can't stack copies
            # of one, you can only upgrade it through its tiers
            add(Item(
                id=pid, kind="producer", name=info["name"],
                description=info.get("description", ""),
                base_cost=info["base_cost"],
                cost_growth=info.get("cost_growth", growth),
                currency=info.get("currency", "funds"),
                max_owned=info.get("max_owned", 1),
                requires=info.get("requires", {}),
                produces=info.get("produces", {}),
            ))
            if tiers and info.get("tier_upgrades", True):
                names = info.get("tier_names") or [f"{info['name']} {s}" for s in tiers["suffixes"]]
                multipliers = tiers["output_multiplier"]
                base_income = info.get("produces", {}).get("income_per_second", 0)

                # tiers form a straight chain (own the producer -> tier 1 -> tier 2 -> ...), and
                # each one's price is derived from the extra income/second it grants: a bigger
                # jump in output costs proportionally more, instead of coming from a cost table
                cumulative_mult = 1.0
                prev_id = pid
                for i in range(len(multipliers)):
                    mult = multipliers[i] if isinstance(multipliers, list) else multipliers
                    added_income = base_income * cumulative_mult * (mult - 1)
                    cost = max(1, round(added_income * payoff_seconds))
                    tier_id = f"{pid}_tier{i + 1}"
                    add(Item(
                        id=tier_id, kind="upgrade", name=names[i],
                        description=f"{info['name']} produce {mult}x as much (+${added_income:,.2f}/s).",
                        base_cost=cost,
                        currency=info.get("currency", "funds"),
                        max_owned=1,
                        requires={"owned": {prev_id: 1}},
                        effects=[{"producer": pid, "op": "mult", "value": mult}],
                    ))
                    cumulative_mult *= mult
                    prev_id = tier_id

        for uid, info in data.get("upgrades", {}).items():
            add(Item(
                id=uid, kind="upgrade", name=info["name"],
                description=info.get("description", ""),
                base_cost=info["cost"],
                cost_growth=info.get("cost_growth", 1.0),
                currency=info.get("currency", "funds"),
                max_owned=info.get("max_owned", 1),
                requires=info.get("requires", {}),
                effects=info.get("effects", []),
            ))
        return cls(items, base_stats)

    @classmethod
    def from_file(cls, path: str | Path = DEFAULT_UPGRADES_FILE, base_stats: dict | None = None) -> "UpgradeTree":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f), base_stats)

    def _validate(self) -> None:
        for item in self.items.values():
            where = f"'{item.id}' in upgrades.json"
            for rtype, spec in item.requires.items():
                if rtype not in REQUIREMENTS:
                    raise ValueError(f"{where}: unknown requirement '{rtype}' (known: {sorted(REQUIREMENTS)})")
                if rtype == "owned":
                    for other in spec:
                        if other not in self.items:
                            raise ValueError(f"{where}: requires unknown item '{other}'")
            for eff in item.effects:
                op = eff.get("op")
                if "producer" in eff:
                    if eff["producer"] not in self.items or self.items[eff["producer"]].kind != "producer":
                        raise ValueError(f"{where}: '{eff['producer']}' is not a producer")
                    if op != "mult":
                        raise ValueError(f"{where}: producer effects only support op 'mult'")
                    continue
                if op not in EFFECT_OPS:
                    raise ValueError(f"{where}: unknown effect op '{op}' (known: {sorted(EFFECT_OPS)})")
                for key in ("stat", "source"):
                    if key in eff and eff[key] not in self.base_stats:
                        raise ValueError(f"{where}: unknown stat '{eff[key]}' (known: {sorted(self.base_stats)})")

    # ---------------- queries ----------------
    def cost(self, item_id: str) -> float: #Price of the NEXT one of this item
        #cost_growth only matters for items you can own more than once; since every current
        #item has max_owned=1 (producers and upgrades alike), self.owned[item_id] is always 0
        #here in practice and this just returns base_cost -- kept generic for future content.
        item = self.items[item_id]
        return math.ceil(item.base_cost * item.cost_growth ** self.owned[item_id])

    def is_maxed(self, item_id: str) -> bool:
        item = self.items[item_id]
        return item.max_owned is not None and self.owned[item_id] >= item.max_owned

    def is_unlocked(self, item_id: str, game) -> bool:
        return all(REQUIREMENTS[r](self, game, spec) for r, spec in self.items[item_id].requires.items())

    def check_purchase(self, item_id: str, game) -> tuple[bool, str]:
        if item_id not in self.items:
            return False, f"Unknown item '{item_id}'"
        item = self.items[item_id]
        if self.is_maxed(item_id):
            return False, f"{item.name} is maxed out" if item.max_owned != 1 else f"{item.name} already bought"
        if not self.is_unlocked(item_id, game):
            return False, f"{item.name} is locked"
        price = self.cost(item_id)
        if getattr(game, item.currency, 0) < price:
            return False, f"Need {price:,} {item.currency} for {item.name}"
        return True, ""

    def shop_list(self, game, include_locked: bool = False) -> list[dict]:
        """Rows for the shop: producers in file order, then upgrades cheapest first.
        Bought one-time upgrades are left out."""
        rows = []
        for iid, item in self.items.items():
            unlocked = self.is_unlocked(iid, game)
            if (not unlocked and not include_locked) or (item.kind == "upgrade" and self.is_maxed(iid)):
                continue
            can_buy, reason = self.check_purchase(iid, game)
            rows.append({
                "id": iid, "kind": item.kind, "name": item.name,
                "description": item.description, "owned": self.owned[iid],
                "max_owned": item.max_owned, "cost": self.cost(iid),
                "currency": item.currency, "unlocked": unlocked,
                "maxed": self.is_maxed(iid), "can_buy": can_buy, "reason": reason,
            })
        producers = [r for r in rows if r["kind"] == "producer"]
        upgrades = sorted((r for r in rows if r["kind"] == "upgrade"), key=lambda r: r["cost"])
        return producers + upgrades

    def compute_stats(self) -> dict[str, float]:
        """Base stats + producer output + every owned upgrade's effects."""
        stats = dict(self.base_stats)
        #Two passes: first collect each producer's total multiplier (from its owned tier
        #upgrades) and every other ("global") effect, keeping the raw income numbers out of
        #`stats` until pass two -- that way a global effect like cheat_sheet's "1% of
        #income_per_second" always sees the FINAL income, not a partial figure from mid-loop.
        producer_mult = {iid: 1.0 for iid, it in self.items.items() if it.kind == "producer"}
        global_effects = []
        for iid, n in self.owned.items():
            if n == 0:
                continue
            for eff in self.items[iid].effects:
                if "producer" in eff:
                    producer_mult[eff["producer"]] *= eff["value"] ** n
                else:
                    global_effects.append((eff, n))

        #Pass two: write each producer's actual output into stats using its multiplier
        for pid, mult in producer_mult.items():
            n = self.owned[pid]
            for stat, per_unit in self.items[pid].produces.items():
                stats[stat] = stats.get(stat, 0) + per_unit * n * mult

        #Then apply global effects in phase order (adds, then mults, then percent-of, ...)
        #so e.g. a flat +N is applied before a x2 multiplier, matching how EFFECT_OPS is set up
        global_effects.sort(key=lambda e: EFFECT_OPS[e[0]["op"]][0])
        for eff, n in global_effects:
            EFFECT_OPS[eff["op"]][1](stats, eff, n)
        return stats

    # ---------------- actions ----------------
    def apply_stats(self, game) -> dict[str, float]:
        """Write computed stats onto the game (game.answer_value, game.income_per_second, ...)."""
        stats = self.compute_stats()
        prestige = getattr(game, "prestige_multiplier", 1)
        for stat, multiplier in (
            ("answer_value", getattr(game, "homework_multiplier", prestige)),
            ("income_per_second", getattr(game, "passive_multiplier", prestige)),
        ):
            if stat in stats:
                stats[stat] *= multiplier
        for stat, value in stats.items():
            setattr(game, stat, value)
        return stats

    def purchase(self, item_id: str, game) -> tuple[bool, str]:
        """Buy one: pays from game.<currency>, then updates the game's stats right away."""
        ok, reason = self.check_purchase(item_id, game)
        if not ok:
            return False, reason
        item = self.items[item_id]
        price = self.cost(item_id)
        setattr(game, item.currency, getattr(game, item.currency) - price)
        self.owned[item_id] += 1
        self.apply_stats(game)
        if item.kind == "producer":
            return True, f"Bought {item.name} (now own {self.owned[item_id]})"
        return True, f"Bought {item.name}"

    def tick(self, game, seconds: float = 1.0) -> float:
        """Add passive income to game.funds. Call from the game's update loop."""
        earned = getattr(game, "income_per_second", 0) * seconds
        game.funds += earned
        return earned

    # ---------------- persistence (Saveable) ----------------
    def save_state(self) -> dict:
        return {"owned": {iid: n for iid, n in self.owned.items() if n}}

    def restore_state(self, data: dict | None) -> None:
        """Ignores unknown ids and bad values so an old or broken save never crashes."""
        self.owned = {iid: 0 for iid in self.items}
        owned = (data or {}).get("owned", {}) if isinstance(data, dict) else {}
        for iid, n in owned.items() if isinstance(owned, dict) else []:
            if iid in self.items and type(n) is int and n > 0:
                cap = self.items[iid].max_owned
                self.owned[iid] = min(n, cap) if cap is not None else n
