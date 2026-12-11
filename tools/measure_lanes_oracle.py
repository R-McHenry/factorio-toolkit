"""measure_lanes_oracle: ``tools/measure_lanes.py``'s lane and inserter facts, measured in the oracle
(``fkcore.oracle``, SPEC O1-O5): every fixture a layout, fed and read through the oracle's calls,
with no Lua of its own and no wall-clock sleeps.

    python tools/measure_lanes_oracle.py [TEST ...]    TEST: drop sideload ugside splitter pickup
                                                       rates (default: all). Writes
                                                       out/lab-lanes-oracle.json.

As in measure_lanes.py a case's ``want`` is the rule as CORE-V2.md has it and ``got`` is what the
game did; lanes are L (the left lane looking along the flow, the game's line 1) and R (line 2).
Items are put on one lane the way the game does it: an inserter on a belt's right drops on its
L lane, on its left on R (the ``drop`` cases check that first). A source belt with iron on L
and copper on R is a belt whose tail two such inserters feed from chests the oracle tops up.

Not ported: ``protos`` (prototype values: the catalog reads them, ``fk catalog learn``),
``drill`` (a bare world has no ore and the oracle has no call to lay it), the burner inserter's
rate (its fuel would need a stand-in) and the ``balancer`` set-ups (balance is not measured in
the oracle: Rory 12-07). ``stack`` is Rory's smelter stack as measure_lanes builds it (his unit
from ``games/v2-bench``, bands repeated); not in the default run (``python ...  stack``).
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from fkcore import fkp, oracle  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

OUT = os.path.join(ROOT, "out", "lab-lanes-oracle.json")
CELL = 24
ROWS = {"drop": 0, "sideload": 1, "ugside": 2, "splitter": 3, "pickup": 4, "rates": 5}
_DIRS = {(0, -1): 0, (1, 0): 4, (0, 1): 8, (-1, 0): 12}
_LEFT = {(0, -1): (-1, 0), (1, 0): (0, -1), (0, 1): (1, 0), (-1, 0): (0, 1)}
SETTLE_TICKS = 600            # lane facts: read after this long (the belts stand full)
CAT = Catalog.load()


class Fixture:
    """A small layout in the oracle's own words: chests that are supplied, arms, belts. Every
    entity is put by its origin cell and direction."""

    def __init__(self, name):
        self.lay = fkp.Layout(level="factory", name=name, size=None)
        self.n = 0
        self.supplied = {}        # chest key -> item

    def add(self, name, x, y, d=None, **attrs):
        self.n += 1
        key = f"~x/e{self.n}"
        attrs.setdefault("net", "x")
        self.lay.put(key, name, x, y, d, {k: str(v) for k, v in attrs.items()})
        return key

    def belt(self, x, y, d, name="transport-belt"):
        return self.add(name, x, y, _DIRS[d])

    def source(self, item, x, y, side):
        """A chest of ``item`` and a fast inserter on side ``side`` of tile (x, y), dropping on
        it. -> the chest's key."""
        sx, sy = side
        self.add("fast-inserter", x + sx, y + sy, _DIRS[(sx, sy)])
        key = self.add("steel-chest", x + 2 * sx, y + 2 * sy, item=item, net="")
        self.supplied[key] = item
        return key

    def lanes_source(self, x, y, d, left_item, right_item):
        """Tile (x, y), a belt flowing ``d``, fed ``left_item`` on L and ``right_item`` on R."""
        left = _LEFT[d]
        right = (-left[0], -left[1])
        self.source(left_item, x, y, right)           # an arm on the right drops on L
        self.source(right_item, x, y, left)


def _lanes(o, p, key):
    got = o.inspect(p, key).get("lanes") or []
    return [{k: v for k, v in lane.items()} for lane in got]


def lane_text(lines):
    names = {0: "L", 1: "R"}
    return "; ".join(f"{names.get(i, str(i + 1))} " + (", ".join(
        f"{k} {v}" for k, v in sorted(line.items())) or "-") for i, line in enumerate(lines))


def where(lines):
    out = {}
    for i, line in enumerate(lines):
        for item in line:
            tag = {0: "L", 1: "R"}.get(i, str(i + 1))
            out[item] = tag if item not in out else out[item] + "+" + tag
    return out


def _sum(rows):
    acc = []
    for lines in rows:
        for i, line in enumerate(lines):
            while len(acc) <= i:
                acc.append({})
            for k, v in line.items():
                acc[i][k] = acc[i].get(k, 0) + v
    return acc


def place(o, test, i, fx):
    p = o.place(fx.lay, at=(i * CELL, ROWS[test] * CELL + 40))
    for key, item in fx.supplied.items():
        o.supply(p, key, item=item)
    return p


# -- drop ------------------------------------------------------------------------------------------
def t_drop(o):
    cases = []
    i = 0
    for flow, d in (("east", (1, 0)), ("north", (0, -1))):
        left = _LEFT[d]
        sides = {"left": left, "right": (-left[0], -left[1]), "behind": (-d[0], -d[1]),
                 "ahead": d}
        for side, s in sides.items():
            fx = Fixture(f"drop-{flow}-{side}")
            b = fx.belt(6, 6, d)
            fx.source("iron-plate", 6, 6, s)
            cases.append((f"belt {flow}, inserter on its {side}", "L" if side == "right" else "R",
                          place(o, "drop", i, fx), [b]))
            i += 1
    east, north = (1, 0), (0, -1)
    extras = []
    fx = Fixture("drop-turn")                        # fed from its right, nothing behind
    b = fx.belt(6, 6, east)
    fx.belt(6, 7, north)
    fx.source("iron-plate", 6, 6, (0, -1))
    extras.append(("onto a turn (fed from its right, nothing behind), inserter on its left", fx, b))
    for label, ug, other, side in (
            ("onto an underground entrance (east), inserter on its left", "in", 3, (0, -1)),
            ("onto an underground exit (east), inserter on its left", "out", -3, (0, -1)),
            ("onto an underground entrance (east), inserter behind it (its open half)", "in", 3,
             (-1, 0)),
            ("onto an underground entrance (east), inserter ahead of it (its hood)", "in", 3,
             (1, 0)),
            ("onto an underground exit (east), inserter behind it (its hood)", "out", -3, (-1, 0)),
            ("onto an underground exit (east), inserter ahead of it (its open half)", "out", -3,
             (1, 0))):
        fx = Fixture("drop-ug")
        b = fx.add("underground-belt", 6, 6, 4, ug=ug)
        fx.add("underground-belt", 6 + other, 6, 4, ug="out" if ug == "in" else "in")
        fx.source("iron-plate", 6, 6, side)
        extras.append((label, fx, b))
    fx = Fixture("drop-splitter")
    b = fx.add("splitter", 6, 7, 4)                  # its cells 6,6 and 6,7
    fx.source("iron-plate", 6, 6, (0, -1))
    extras.append(("onto a splitter's left half (east), inserter on its left", fx, b))
    for label, fx, b in extras:
        cases.append((label, None, place(o, "drop", i, fx), [b]))
        i += 1
    o.advance(SETTLE_TICKS)
    out = []
    for label, want, p, keys in cases:
        lines = _sum(_lanes(o, p, k) for k in keys)
        got = where(lines).get("iron-plate", "-")
        out.append({"case": label, "want": want, "got": got, "lanes": lane_text(lines),
                    "ok": None if want is None else got == want})
    return out


# -- side-loads --------------------------------------------------------------------------------------
def _source_column(fx, x, north):
    """A source column at x carrying iron on L and copper on R, flowing south from y 2 to 7
    (``north``) or north from y 14 to 9, onto row y 8. -> its last tile's key."""
    if north:
        keys = [fx.belt(x, y, (0, 1)) for y in range(2, 8)]
        fx.lanes_source(x, 2, (0, 1), "iron-plate", "copper-plate")
    else:
        keys = [fx.belt(x, y, (0, -1)) for y in range(14, 8, -1)]
        fx.lanes_source(x, 14, (0, -1), "iron-plate", "copper-plate")
    return keys[-1]


def t_sideload(o):
    specs = [("a belt side-loads from the target's left (a belt behind the target)", 3, True,
              "both onto L"),
             ("a belt side-loads from the target's right (a belt behind the target)", 3, False,
              "both onto R"),
             ("a belt feeds from the left, nothing behind (a turn)", 5, True,
              "lanes kept: iron L, copper R")]
    cases = []
    for i, (label, x0, north, want) in enumerate(specs):
        fx = Fixture("sideload")
        row = {x: fx.belt(x, 8, (1, 0)) for x in range(x0, 9)}
        last = _source_column(fx, 5, north)
        cases.append((label, want, place(o, "sideload", i, fx), [row[x] for x in range(5, 9)],
                      last))
    o.advance(SETTLE_TICKS)
    out = []
    for label, want, p, keys, last in cases:
        lines = _sum(_lanes(o, p, k) for k in keys)
        w = where(lines)
        got = (f"both onto {w.get('iron-plate')}" if w.get("iron-plate") == w.get("copper-plate")
               else f"lanes kept: iron {w.get('iron-plate', '-')}, copper "
                    f"{w.get('copper-plate', '-')}")
        out.append({"case": label, "want": want, "got": got, "lanes": lane_text(lines),
                    "source": lane_text(_lanes(o, p, last)), "ok": got == want})
    return out


def t_ugside(o):
    specs = [("onto an entrance from its left", 5, 8, True, False,
              "copper passes onto L; iron blocked"),
             ("onto an entrance from its left, a belt behind it", 5, 8, True, True,
              "copper passes onto L; iron blocked"),
             ("onto an exit from its left", 2, 5, True, False, "iron passes onto L; copper blocked"),
             ("onto an entrance from its right", 5, 8, False, False,
              "iron passes onto R; copper blocked")]
    cases = []
    for i, (label, uin, uout, north, behind, want) in enumerate(specs):
        fx = Fixture("ugside")
        fx.add("underground-belt", uin, 8, 4, ug="in")
        fx.add("underground-belt", uout, 8, 4, ug="out")
        after = [fx.belt(x, 8, (1, 0)) for x in range(uout + 1, uout + 5)]
        if behind:
            fx.belt(4, 8, (1, 0))
        last = _source_column(fx, 5, north)
        cases.append((label, want, place(o, "ugside", i, fx), after, last))
    o.advance(SETTLE_TICKS)
    out = []
    for label, want, p, keys, last in cases:
        lines = _sum(_lanes(o, p, k) for k in keys)
        w = where(lines)
        passed = [f"{it.split('-')[0]} passes onto {lane}" for it, lane in sorted(w.items())]
        got = "; ".join(passed) or "nothing passes"
        out.append({"case": label, "want": want, "got": got, "lanes": lane_text(lines),
                    "source": lane_text(_lanes(o, p, last)),
                    "ok": want.split(";")[0] == got.split(";")[0]})
    return out


def t_splitter(o):
    fx = Fixture("splitter")
    fx.add("splitter", 5, 9, 4)                      # its cells 5,8 and 5,9
    for x in range(-2, 5):
        fx.belt(x, 8, (1, 0))
    fx.lanes_source(-2, 8, (1, 0), "iron-plate", "copper-plate")
    for x in range(0, 5):
        fx.belt(x, 9, (1, 0))
    rows = {"left output": [fx.belt(x, 8, (1, 0)) for x in range(6, 11)],
            "right output": [fx.belt(x, 9, (1, 0)) for x in range(6, 11)]}
    p = place(o, "splitter", 0, fx)
    o.advance(SETTLE_TICKS)
    out = []
    for row, keys in rows.items():
        lines = _sum(_lanes(o, p, k) for k in keys)
        w = where(lines)
        got = f"iron {w.get('iron-plate', '-')}, copper {w.get('copper-plate', '-')}"
        out.append({"case": f"splitter, iron L and copper R in | {row}",
                    "want": "iron L, copper R", "got": got, "lanes": lane_text(lines),
                    "ok": got == "iron L, copper R"})
    return out


def t_pickup(o):
    specs = [("into a stone furnace from iron-ore L | coal R", "iron-ore", "coal",
              ("stone-furnace", 6, 6, None, {})),
             ("into an assembler on gears from iron-plate L | copper-plate R", "iron-plate",
              "copper-plate", ("assembling-machine-1", 5, 5, 0, {"recipe": "iron-gear-wheel"})),
             ("into a chest from iron-plate L | copper-plate R", "iron-plate", "copper-plate",
              ("steel-chest", 5, 6, None, {}))]
    cases = []
    for i, (label, left, right, (name, mx, my, md, attrs)) in enumerate(specs):
        fx = Fixture("pickup")
        m = fx.add(name, mx, my, md, **attrs)
        fx.add("fast-inserter", 5, 7, 8)                # picks from the belt to its south
        for x in range(2, 10):
            fx.belt(x, 8, (1, 0))
        fx.lanes_source(2, 8, (1, 0), left, right)
        cases.append((label, place(o, "pickup", i, fx), m))
    o.advance(3 * SETTLE_TICKS)
    out = []
    for label, p, m in cases:
        got = o.inspect(p, m)
        holds = got.get("contents") or got.get("holds") or {}
        if got.get("products_finished"):
            holds = dict(holds, **{"(crafts)": got["products_finished"]})
        out.append({"case": label, "holds": holds})
    return out


# -- rates ----------------------------------------------------------------------------------------
TYPES = ("inserter", "long-handed-inserter", "fast-inserter", "bulk-inserter", "stack-inserter")


def _belt_line(fx, x0, y, n):
    return [fx.belt(x, y, (1, 0)) for x in range(x0, x0 + n)]


def t_rates(o, ticks=3600):
    """Chest to chest per type; belt to chest from a full moving belt, chest to belt onto an
    empty moving one; a full belt end to end. Got is what the measured chest (or the belt's
    head, take-all) received a second."""
    out = []
    i = 0
    for name in TYPES:
        reach = 2 if name == "long-handed-inserter" else 1
        fx = Fixture(f"rate-{name}")
        fx.add(name, 5, 5, 12)                          # picks from the west
        src = fx.add("steel-chest", 5 - reach, 5, item="iron-plate", net="")
        fx.supplied[src] = "iron-plate"
        dst = fx.add("steel-chest", 5 + reach, 5, net="")
        p = place(o, "rates", i, fx)
        o.sink(p, dst, cap=math.inf)
        m = o.measure(p, ticks, warm=600)
        out.append({"case": f"{name}: chest to chest", "type": name,
                    "got": round(next(r.got for r in m if r.connection == dst), 3)})  # scan: a rate
        i += 1
    for name in ("inserter", "fast-inserter", "bulk-inserter"):
        for mode in ("belt to chest", "chest to belt"):
            fx = Fixture(f"rate-{name}-{mode}")
            keys = _belt_line(fx, 2, 6, 12)
            if mode == "belt to chest":
                fx.add(name, 7, 5, 8)                   # picks from the belt to its south
                meter = fx.add("steel-chest", 7, 4, net="")
            else:
                fx.add(name, 7, 5, 0)                   # picks from the chest to its north
                src = fx.add("steel-chest", 7, 4, item="iron-plate", net="")
                fx.supplied[src] = "iron-plate"
                meter = keys[-1] + ".out"
            p = place(o, "rates", i, fx)
            if mode == "belt to chest":
                o.supply(p, keys[0] + ".in", item="iron-plate")
            o.sink(p, keys[-1] + ".out", cap=math.inf)
            if mode == "belt to chest":
                o.sink(p, meter, cap=math.inf)
            m = o.measure(p, ticks, warm=600)
            out.append({"case": f"{name}: {mode} ("
                        + ("a full belt, moving)" if mode == "belt to chest"
                           else "an empty belt, moving)"),
                        "type": name, "got": round(next(r.got for r in m if r.connection == meter), 3)})  # scan: a rate
            i += 1
    fx = Fixture("rate-belt")
    keys = _belt_line(fx, 2, 6, 12)
    p = place(o, "rates", i, fx)
    o.supply(p, keys[0] + ".in", item="iron-plate")
    o.sink(p, keys[-1] + ".out", cap=math.inf)
    m = o.measure(p, ticks, warm=600)
    out.append({"case": "transport-belt: loader to loader, both lanes", "type": None,
                "got": round(next(r.got for r in m if r.connection == keys[-1] + ".out"), 3)})  # scan: a rate
    return out


# -- Rory's smelter stack ------------------------------------------------------------------------
BENCH = os.path.join(ROOT, "games", "v2-bench")


def _ghosts(name):
    with open(os.path.join(BENCH, name), encoding="utf-8") as fh:
        return json.load(fh)["ghosts"]


def stack_layout(units, bands, coal="loader"):
    """measure_lanes.py's ``t_stack`` as a layout: ``units`` of Rory's unit (x 86..96 of his
    ghosts) side by side, each ``bands`` bands of 2 furnaces a column, its medium poles; ore in at
    the bottom of each unit's ore belt, plates out at the bottom of its plate belt, coal in from
    the east (a full belt, or ``coal="inserter"``: one fast inserter from a chest). -> (layout,
    {"ore": [tiles], "plates": [tiles], "coal": tile, "coal_chest": key or None})."""
    # the ghosts hold the game's positions: each is read as its origin cell (the game boundary)
    ghosts = [dict(g, cell=CAT.origin_of(g["n"], g["x"], g["y"], g["d"]))
              for g in _ghosts("smelter-stack-ghosts.json")]
    unit = [g for g in ghosts if 86 <= g["cell"][0] <= 96]
    band = [g for g in unit if 108 <= g["cell"][1] <= 111 and g["n"] not in ("transport-belt",
                                                                              "underground-belt")]
    fx = Fixture(f"stack-{units}x{bands}-{coal}")
    east = 11 * (units - 1)
    ug = {"input": "in", "output": "out"}

    def put(g, dx, dy):
        attrs = {"ug": ug[g["ug"]]} if g.get("ug") else {}
        fx.add(g["n"], g["cell"][0] - 86 + dx, g["cell"][1] - 100 + dy, g["d"], **attrs)

    for u in range(units):
        dx = 11 * u
        for g in unit:
            put(g, dx, 4 * (bands - 1))
        for b in range(1, bands):
            dy = 4 * (bands - 1) - 4 * b
            for g in band:
                put(g, dx, dy)
            for y in range(108, 112):
                for x, d in ((86, (0, -1)), (91, (0, 1)), (96, (0, -1))):
                    fx.belt(x - 86 + dx, y - 100 + dy, d)
        for b in range(bands):
            for x in (90, 95):
                fx.add("medium-electric-pole", x - 86 + dx, 108 - 100 + 4 * (bands - 1) - 4 * b)
    yb = 4 * (bands - 1) - 100
    fx.add("underground-belt", 98 - 86 + east, 113 + yb, 12, ug="in")
    fx.belt(99 - 86 + east, 113 + yb, (-1, 0))
    fx.add("medium-electric-pole", 85 - 86, 108 + yb)
    chest = None
    if coal == "inserter":
        fx.add("fast-inserter", 100 - 86 + east, 113 + yb, 4)           # picks from the east
        chest = fx.add("steel-chest", 101 - 86 + east, 113 + yb, item="coal", net="")
        fx.supplied[chest] = "coal"
        fx.add("medium-electric-pole", 100 - 86 + east, 112 + yb)
    return fx, {"ore": [(89 - 86 + 11 * u, 117 + yb) for u in range(units)],
                "plates": [(91 - 86 + 11 * u, 117 + yb) for u in range(units)],
                "coal": (99 - 86 + east, 113 + yb), "coal_chest": chest}


def t_stack(o, ticks=3600):
    """Rory's smelter stacks (measure_lanes.py's set-ups): 1 unit of 13 bands and 2 of 12 with
    coal on a full belt, 3 of 12 with coal from one fast inserter; ore free at every unit, the
    plates taken (take-all); plates/s a unit, settled."""
    out = []
    for i, (units, bands, coal) in enumerate(((1, 13, "loader"), (2, 12, "loader"),
                                               (3, 12, "inserter"))):
        fx, at = stack_layout(units, bands, coal)
        p = o.place(fx.lay, at=(i * 48, 200))
        by_tile = {(e.tile[0] - p.at[0], e.tile[1] - p.at[1]): e for e in p.connections.values()
                   if e.kind == "belt"}
        for chest, item in fx.supplied.items():
            o.supply(p, chest, item=item)
        for t in at["ore"]:
            o.supply(p, by_tile[t].name, item="iron-ore")
        if coal == "loader":
            o.supply(p, by_tile[at["coal"]].name, item="coal")
        heads = [by_tile[t].name for t in at["plates"]]
        for h in heads:
            o.sink(p, h, cap=math.inf)
        m = o.measure(p, ticks, warm="settle")
        for u, h in enumerate(heads):
            got = sum(r.got for r in m if r.connection == h)
            out.append({"case": f"stack {units}x{bands} bands, coal by {coal}: unit {u + 1} "
                                f"plates", "got": round(got, 3), "settled": m.settled,  # scan: a rate
                        "windows": m.windows, "dark": p.dark})
    return out


TESTS = {"drop": t_drop, "sideload": t_sideload, "ugside": t_ugside, "splitter": t_splitter,
         "pickup": t_pickup, "rates": t_rates, "stack": t_stack}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    tests = argv or [t for t in TESTS if t != "stack"]
    results = {}
    with oracle.Oracle(name="lanes") as o:
        print(f"Factorio {o.version}, hands {o.hands}")
        for t in tests:
            results[t] = TESTS[t](o)
            for c in results[t]:
                ok = c.get("ok")
                mark = "" if ok is None else ("  ok" if ok else "  NOT")
                body = c.get("got", c.get("holds"))
                want = f" (want {c['want']})" if c.get("want") else ""
                print(f"{t:8} {c['case']}: {body}{want}{mark}"
                      + (f"   [{c['lanes']}]" if c.get("lanes") else ""))
        results["factorio"] = o.game
        results["hands"] = o.hands
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1)
    bad = [c for t in tests for c in results[t] if c.get("ok") is False]
    print(f"{len(bad)} cases not as the rule says; written {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
