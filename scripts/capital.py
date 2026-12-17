"""Capital: how much of what a plan's game owns is working, in raw units (the prototype's
``capital.score``). Uses only ``fk.api`` (B18); a pure function over the capital reads a plan's
record carries (``fk.api.capital_reads(record)``: raw counts taken while the plan runs, pass 51's
shape). Nothing here reads a game.

Everything is priced with ``scripts.bill.item_value`` (raw units: every raw resource 1, a fluid
0; an item of another quality, ``name@rare``, at its normal value) and lands in one of three
buckets, the prototype's:

- **working**: a production entity (assembler, furnace, silo, drill, lab, beacon) and the
  modules in it, times the share of the time it ran; a robot in the air; a researched
  technology in use (something it unlocks is a working machine's recipe or a placed entity's
  item, or what its bonus boosts is placed and working); what has gone into the research under
  way (its progress times its packs' value);
- **idle**: every item wherever it sits (chests, belts, machine inputs and outputs, hands, robot
  cargo, the ground, other inventories); the rest of a production entity's value (what stood);
  a robot in a roboport; a researched technology nothing uses;
- **left out**: the infrastructure (the read's ``infra``: belts, inserters, poles, pipes, chests,
  roboports, power...), counted on neither side and reported.

A crafting group's share of the time is the read's ``run_s / (count x seconds)`` (crafts x recipe
time / the entity's own crafting speed, modules and beacons included, as the record takes it),
at most 1; on the first read (no ``run_s``) it goes by status: working 1, low power 0.5,
anything else 0. Drills, labs and beacons go by status. The headline is working /
(working + idle); growth is the doubling time of the working capital since the first read.
Infinite technologies are left out (as the prototype left them).

    from fk.api import capital_reads
    from scripts.capital import score
    rows = score(capital_reads(record))
    print(rows[-1].headline())

``columns(record)`` gives the same figures as two columns of a record's table (K27), working
and idle in raw units at each row's time: ``fk sim table RECORD --with scripts/capital.py``.
"""
from __future__ import annotations

import dataclasses
import math
import os
import sys
from collections import Counter

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import technologies

from scripts.bill import DEFAULT, Rules, item_of, item_value, tech_value

#: technology effects and what has to be placed and working for them to count (the prototype's)
EFFECT_USE = {
    "mining-drill-productivity-bonus": "mining-drill",
    "worker-robot-speed": "robot", "worker-robot-storage": "robot",
    "worker-robot-battery": "robot", "maximum-following-robots-count": "robot",
    "laboratory-speed": "lab", "laboratory-productivity": "lab",
    "inserter-stack-size-bonus": "inserter", "bulk-inserter-capacity-bonus": "inserter",
    "belt-stack-size-bonus": "inserter",
}
STATUS_SHARE = {"working": 1.0, "low_power": 0.5}
TICKS_PER_S = 60.0


def value(item: str, rules=None) -> float:
    """``item_value`` of an item key of the record (``name`` or ``name@quality``)."""
    return item_value(item.split("@", 1)[0], rules=rules)


def by_status(status: dict, count: int) -> float:
    """The share of a group running, from its entities' statuses."""
    if not count:
        return 0.0
    return sum(STATUS_SHARE.get(s, 0.0) * n for s, n in (status or {}).items()) / count


def group_share(g: dict, seconds) -> float:
    """A crafting group's share of the time (module docstring)."""
    n = int(g.get("count") or 0)
    run = g.get("run_s")
    if run is None or not seconds or not n:
        return by_status(g.get("status"), n)
    return max(0.0, min(1.0, float(run) / (n * float(seconds))))


def placed_items(read: dict) -> set:
    """The items that place what stands in a read."""
    names = [g["name"] for g in read.get("machines") or ()] + \
        [u["name"] for u in read.get("units") or ()] + list((read.get("infra") or {}).keys())
    return {item_of(n) for n in names}


def items_held(read: dict) -> Counter:
    """{item key: count} over every place of a read's ``items`` (chests one level deeper)."""
    out = Counter()
    for place, m in (read.get("items") or {}).items():
        if place == "chests":
            for _chest, inner in (m or {}).items():
                out.update(inner or {})
        else:
            out.update(m or {})
    return out


@dataclasses.dataclass(frozen=True)
class Score:
    tick: int
    working: float
    idle: float
    left_out: float
    parts: dict                            # {"machines working": v, "items": v, ...}
    doubling_s: float | None = None        # of working capital, from the first read to this
    rules: Rules = DEFAULT                 # what it was priced with

    @property
    def share(self) -> float | None:
        tot = self.working + self.idle
        return self.working / tot if tot else None

    def headline(self) -> str:
        s = self.share
        g = "" if self.doubling_s is None else \
            f"; working capital doubles in {self.doubling_s / 60:,.1f} min"
        return (f"tick {self.tick}: capital {'-' if s is None else f'{100 * s:.1f}%'} working "
                f"({self.working:,.0f} of {self.working + self.idle:,.0f} raw units; "
                f"{self.left_out:,.0f} infrastructure left out){g}"
                "\n  " + self.rules.line())


def score_read(read: dict, techs=None, *, rules=None) -> tuple:
    """(working, idle, left out, parts) of one read, priced under ``rules``."""
    techs = techs if techs is not None else technologies()
    rules = rules or DEFAULT
    iv = lambda name: item_value(item_of(name), rules=rules)
    parts = Counter()
    seconds = read.get("seconds")
    working_recipes, working_kinds = set(), set()
    for g in read.get("machines") or ():
        share = group_share(g, seconds)
        v = int(g.get("count") or 0) * iv(g["name"]) + \
            sum(value(i, rules) * n for i, n in (g.get("modules") or {}).items())
        parts["machines working"] += v * share
        parts["machines stood"] += v * (1 - share)
        if share > 0 and g.get("recipe"):
            working_recipes.add(g["recipe"])
    for u in read.get("units") or ():
        n = int(u.get("count") or 0)
        share = by_status(u.get("status"), n)
        v = n * iv(u["name"]) + \
            sum(value(i, rules) * k for i, k in (u.get("modules") or {}).items())
        parts["machines working"] += v * share
        parts["machines stood"] += v * (1 - share)
        if share > 0:
            working_kinds.add(u.get("type", ""))
    for name, n in (read.get("infra") or {}).items():
        parts["infrastructure"] += n * iv(name)
        if "inserter" in name:
            working_kinds.add("inserter")
    robots = read.get("robots") or {}
    for name, n in (robots.get("air") or {}).items():
        parts["robots in the air"] += n * value(name, rules)
        working_kinds.add("robot")
    for name, n in (robots.get("ports") or {}).items():
        parts["robots docked"] += n * value(name, rules)
    for item, n in items_held(read).items():
        parts["items"] += n * value(item, rules)
    placed = placed_items(read)
    res = read.get("research") or {}
    for t in res.get("researched") or ():
        tech = techs.get(t)
        if tech is None or tech.max_level == "infinite":
            continue
        v = tech_value(t, rules=rules)
        used = any(r in working_recipes or r in placed for r in tech.unlocks) or \
            any(EFFECT_USE.get(e) in working_kinds for e in (tech.effects or {}))
        parts["research in use" if used else "research unused"] += v
    cur = res.get("current")
    if cur and cur in techs and techs[cur].max_level != "infinite":
        parts["research under way"] += float(res.get("progress") or 0.0) * tech_value(cur, rules=rules)
    working = parts["machines working"] + parts["robots in the air"] + \
        parts["research in use"] + parts["research under way"]
    idle = parts["machines stood"] + parts["robots docked"] + parts["items"] + \
        parts["research unused"]
    return working, idle, parts["infrastructure"], dict(parts)


def score(reads, *, rules=None) -> list:
    """Each capital read (``capital_reads(record)``, oldest first) scored: working, idle, left
    out, the parts, and the doubling time of working capital since the first read."""
    # TEST: K19 the example read of SHAPE.md: four gear assemblers at 141.3 run-seconds in 60 s
    #       are 58.9% working; items count idle; inserters, chests and poles are left out
    techs = technologies()
    out = []
    for rd in reads:
        w, i, left, parts = score_read(rd, techs, rules=rules)
        doubling = None
        if out and out[0].working > 0 and w > out[0].working and rd["tick"] > out[0].tick:
            span = (rd["tick"] - out[0].tick) / TICKS_PER_S
            doubling = span * math.log(2) / math.log(w / out[0].working)
        out.append(Score(int(rd["tick"]), w, i, left, parts, doubling, rules or DEFAULT))
    return out


def columns(record, *, rules=None) -> list:
    """Two columns for a record's table (K27, ``fk.api.record_table(record, extra=...)``):
    ``working`` and ``idle``, in raw units, each row showing the newest capital read at or
    before its time (``-`` where the record has none yet). The infrastructure left out is in
    ``score``'s rows, not in the table."""
    # TEST: K27 tests/test_runner_pass_table.py working and idle beside the record's rows
    from fk.api import capital_reads
    scores = score(capital_reads(record), rules=rules)

    def cells(pick):
        out = []
        for row in record.intervals:
            best = None
            for sc in scores:
                if sc.tick <= row.tick:
                    best = sc
            out.append("-" if best is None else f"{pick(best):,.0f}")
        return out
    return [("working", cells(lambda sc: sc.working)), ("idle", cells(lambda sc: sc.idle))]


#: the example read of the record's shape (pass 51's SHAPE.md), as given there
EXAMPLE_READ = {
    "tick": 7200, "since": 3600, "seconds": 60.0, "cost_ms": 41,
    "machines": [
        {"name": "assembling-machine-2", "recipe": "iron-gear-wheel", "energy": 0.5, "count": 4,
         "speed": 0.75, "crafts": 212, "run_s": 141.3,
         "status": {"working": 3, "output_full": 1}, "modules": {}}],
    "units": [
        {"name": "electric-mining-drill", "type": "mining-drill", "count": 2,
         "status": {"working": 2}, "modules": {"speed-module": 4}}],
    "infra": {"inserter": 8, "wooden-chest": 4, "small-electric-pole": 3,
              "electric-energy-interface": 1},
    "items": {"chests": {"wooden-chest": {"iron-plate": 380, "iron-gear-wheel": 212}},
              "belts": {}, "inputs": {"iron-plate": 18}, "outputs": {"iron-gear-wheel": 3},
              "hands": {"iron-plate": 2}, "cargo": {}, "ground": {}, "other": {}},
    "robots": {"air": {}, "ports": {"construction-robot": 50}},
    "research": {"researched": ["automation", "logistics"], "current": None, "progress": 0},
}


def _example():
    first = dict(EXAMPLE_READ, tick=3600, since=None, seconds=None,
                 machines=[dict(EXAMPLE_READ["machines"][0], count=2, crafts=None, run_s=None,
                                status={"working": 1, "no_ingredients": 1})])
    for s in score([first, EXAMPLE_READ]):
        print(s.headline())
        print("   ", ", ".join(f"{k} {v:,.0f}" for k, v in sorted(s.parts.items())))


if __name__ == "__main__":
    _example()
