"""fkcore.dream: Dream Factorio, a speedrun planner with the game removed (prototype).

Rory, 2026-12-09: "a 'dream' version of the game ... agents can play without a real strict game
or model behind them ... a knob that just turns off design defects such as routing failures or
even potentially stock build deadlocks. Instead they would maybe just get a measure of how
realistic / difficult to achieve their choices were." And: "any function having to do with
geography, or discrete items, is removed and replaced with statistical estimate". The design is
the doc "Dream Factorio: a speedrun planner with the game removed".

What is kept exact: recipes, crafting and mining speeds, footprints, power draw and fuel (the
catalog and facts every other fkcore step uses), research (a tech tree, below), stocks as
amounts. What is estimated (the profile's constants): a module's area, its belts, inserters and
poles, the robots' build and delivery time, whether its nets route, and known deadlock shapes.
What is gone: tiles, lanes, inserter hands, individual items.

**A dream script** (``.dream``), one line an entry, ``#`` starts a comment. Definitions:

    kit ITEM N                  stock at tick 0 (robots are stock too: construction-robot,
                                logistic-robot are the fleets)
    power 10MW                  generation that stands at tick 0 (also an action, later)
    techs FILE|game|game-2.1.26 a tech tree (dream format, or fkcore.techcost's dump); game is the
                                game's own (factorio-data 2.0.77, Space Age), game-2.1.26 that
                                version's, trigger techs too
    profile FILE                the profile this dream plays as (--profile overrides it)
    researched TECH ...         researched at tick 0
    zone NAME @X,Y [ore RESOURCE AMOUNT]
                                AMOUNT of ore; for crude oil, the wells' average yield in %
    storage ZONE                where the network's stock lives (default: the first zone)
    module NAME in ZONE         a module spec; its rows are the indented lines under it:
        N MACHINE RECIPE          N machines on a recipe (a drill: on a resource; a lab: research;
                                  a generator: power)
        belt ITEM from ZONE       ITEM goes by a belt trunk between the module and ZONE
                                  (either way), not by robots; a fluid goes by pipe (robots do
                                  not carry fluids, so a fluid a module trades needs this)
        belt ITEM                 the far end of a trunk another module pays for
        local                     everything it trades goes by belt to storage (no robots)

Actions, played in order:

    paste MODULE                its bill is charged to stock and robots build it
    takeup MODULE               it stops; robots carry its bill back
    research TECH ...           queue research
    cap ITEM N                  outputs of ITEM stop while stock holds N
    power 10MW | power +9.6MW   generation from outside the modules (a kit reactor)
    when COND [and COND ...]    wait until true
    at H:MM[:SS]                wait until then
    run H:MM[:SS]               let that much time pass
    goal COND [and ...]         the run ends when this is true (else at --until)

Conditions: ``stock ITEM >= N``, ``made ITEM >= N``, ``rate ITEM >= N`` (a minute, over the last
minute), ``researched TECH``, ``built MODULE``, ``time >= H:MM``; the operators >=, >, <=, <, ==.

**The knob.** Four defect channels, ``route``, ``deadlock``, ``carriers``, ``robots``, each
``off`` (never happens), ``priced`` (never happens, its expected cost goes in the ledger) or
``sampled`` (drawn at the profile's rate, scaled by ``realism``). ``strict`` (the real router or
``fk sim``) is a later phase. ``realism`` 0 puts every channel off; above 0 every channel not
named is sampled.

**A profile** (``fkcore/data/dream-profile.json``) holds the constants: physics (the same for
every player) and craft (fitted per player, run or toolkit release: the skill measure).
``fit_carriers`` fits the carrier constants from routed modules.

    python -m fkcore.dream run SCRIPT [--realism R] [--seeds N] [--profile P]
                                      [--channel route=priced ...] [--until H:MM] [--json OUT]
    python -m fkcore.dream lua          the Lua that dumps the tech tree in dream format
    python -m fkcore.dream fit SAMPLES  craft constants from measured modules

Pure, stdlib only.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import os
import random
import re
import sys

from . import facts as _facts
from .catalog import Catalog

__all__ = ["DreamError", "Dream", "Script", "load_profile", "report", "fit_carriers",
           "DREAM_TECH_LUA", "CHANNELS"]

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_PATH = os.path.join(HERE, "data", "dream-profile.json")
CHANNELS = ("route", "deadlock", "carriers", "robots")
MODES = ("off", "priced", "sampled")
DT = 10.0                     # game seconds a step
FAR = 10 * 3600.0             # the default end of a run with no goal met


class DreamError(ValueError):
    pass


# -- small parsers ----------------------------------------------------------------------------
def hms(text):
    """'1:05' (h:mm), '1:05:30', '90s', '15m' -> seconds."""
    t = text.strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([smh])", t)
    if m:
        return float(m.group(1)) * {"s": 1, "m": 60, "h": 3600}[m.group(2)]
    parts = t.split(":")
    if not 2 <= len(parts) <= 3 or not all(p.replace(".", "", 1).isdigit() for p in parts):
        raise DreamError(f"{text}: a time is H:MM, H:MM:SS, or 90s / 15m / 2h")
    h, mnt = float(parts[0]), float(parts[1])
    s = float(parts[2]) if len(parts) == 3 else 0.0
    return h * 3600 + mnt * 60 + s


def clock(seconds):
    if seconds is None:
        return "-"
    s = int(round(seconds))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}"


def watts(text):
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*([kMG]?)W", text.strip())
    if not m:
        raise DreamError(f"{text}: power is like 360kW, 10MW, +9.6MW")
    return float(m.group(1)) * {"": 1, "k": 1e3, "M": 1e6, "G": 1e9}[m.group(2)]


OPS = {">=": lambda a, b: a >= b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b,
       "<": lambda a, b: a < b, "==": lambda a, b: abs(a - b) < 1e-9}


def parse_cond(text, line):
    """'stock iron-plate >= 100 and researched automation' -> [(kind, name, op, value)]."""
    out = []
    for part in re.split(r"\s+and\s+", text.strip()):
        w = part.split()
        if len(w) == 2 and w[0] in ("researched", "built"):
            out.append((w[0], w[1], None, None))
        elif len(w) == 4 and w[0] in ("stock", "made", "rate") and w[2] in OPS:
            out.append((w[0], w[1], w[2], float(w[3])))
        elif len(w) == 3 and w[0] == "time" and w[1] in OPS:
            out.append(("time", None, w[1], hms(w[2])))
        else:
            raise DreamError(f"line {line}: {part!r}: a condition is stock|made|rate ITEM OP N, "
                             "researched TECH, built MODULE or time OP H:MM")
    return out


# -- the script -------------------------------------------------------------------------------
class Row:
    def __init__(self, n, machine, what, line):
        self.n, self.machine, self.what, self.line = n, machine, what, line


class Spec:
    """A module spec: rows of machines, its zone, how it trades with the network."""

    def __init__(self, name, zone, line):
        self.name, self.zone, self.line = name, zone, line
        self.rows: list[Row] = []
        self.belts: dict[str, str] = {}      # item -> zone it is belted from
        self.local = False


class Script:
    """A parsed dream script: definitions, and the actions in order."""

    def __init__(self, text, base_dir=".", check=True):
        self.base_dir = base_dir
        self.kit: dict[str, float] = {}
        self.power_w = 0.0
        self.techs_path = None
        self.profile_path = None
        self.researched: list[str] = []
        self.zones: dict[str, dict] = {}
        self.storage = None
        self.specs: dict[str, Spec] = {}
        self.actions: list[tuple] = []        # (line, verb, args)
        spec = None
        for i, raw in enumerate(text.splitlines(), 1):
            body = raw.split("#", 1)[0]
            if not body.strip():
                continue
            indented = body[:1] in (" ", "\t")
            w = body.split()
            if indented:
                if spec is None:
                    raise DreamError(f"line {i}: an indented line belongs under a module")
                self._module_line(spec, w, i)
                continue
            spec = None
            verb, a = w[0], w[1:]
            if verb == "kit" and len(a) == 2:
                self.kit[a[0]] = self.kit.get(a[0], 0.0) + float(a[1])
            elif verb == "power" and len(a) == 1 and not self.actions:
                self.power_w = watts(a[0])
            elif verb == "techs" and len(a) == 1:
                self.techs_path = a[0]
            elif verb == "profile" and len(a) == 1:
                self.profile_path = os.path.join(base_dir, a[0])
            elif verb == "researched":
                self.researched += a
            elif verb == "zone":
                self._zone(a, i)
            elif verb == "storage" and len(a) == 1:
                self.storage = a[0]
            elif verb == "module" and len(a) == 3 and a[1] == "in":
                if a[0] in self.specs:
                    raise DreamError(f"line {i}: module {a[0]} is defined twice")
                spec = self.specs[a[0]] = Spec(a[0], a[2], i)
            elif verb in ("paste", "takeup") and len(a) == 1:
                self.actions.append((i, verb, a))
            elif verb == "research" and a:
                self.actions.append((i, verb, a))
            elif verb == "cap" and len(a) == 2:
                self.actions.append((i, verb, [a[0], float(a[1])]))
            elif verb == "power" and len(a) == 1:
                self.actions.append((i, verb, [a[0]]))
            elif verb in ("when", "goal") and a:
                self.actions.append((i, verb, parse_cond(" ".join(a), i)))
            elif verb in ("at", "run") and len(a) == 1:
                self.actions.append((i, verb, [hms(a[0])]))
            else:
                raise DreamError(f"line {i}: {body.strip()!r}: not a dream line "
                                 "(see python -m fkcore.dream --help)")
        if not check:
            return
        if not self.zones:
            raise DreamError("a dream needs at least one zone")
        self.storage = self.storage or next(iter(self.zones))
        goals = [a for _, v, a in self.actions if v == "goal"]
        self.goal = goals[-1] if goals else None
        for s in self.specs.values():
            for z in [s.zone, *(v for v in s.belts.values() if v is not None)]:
                if z not in self.zones:
                    raise DreamError(f"line {s.line}: module {s.name}: no zone {z}")
        for line, verb, a in self.actions:
            if verb in ("paste", "takeup") and a[0] not in self.specs:
                raise DreamError(f"line {line}: {verb} {a[0]}: no such module")

    def _zone(self, a, i):
        if len(a) < 2 or not a[1].startswith("@"):
            raise DreamError(f"line {i}: zone NAME @X,Y [ore RESOURCE AMOUNT]")
        x, y = (float(v) for v in a[1][1:].split(","))
        z = {"x": x, "y": y, "ore": {}}
        rest = a[2:]
        while rest:
            if rest[0] != "ore" or len(rest) < 3:
                raise DreamError(f"line {i}: zone ... ore RESOURCE AMOUNT")
            z["ore"][rest[1]] = float(rest[2])
            rest = rest[3:]
        self.zones[a[0]] = z

    def _module_line(self, spec, w, i):
        if w == ["local"]:
            spec.local = True
        elif len(w) == 4 and w[0] == "belt" and w[2] == "from":
            spec.belts[w[1]] = w[3]
        elif len(w) == 2 and w[0] == "belt":
            spec.belts[w[1]] = None
        elif len(w) == 3 and w[0].isdigit():
            spec.rows.append(Row(int(w[0]), w[1], w[2], i))
        else:
            raise DreamError(f"line {i}: a module line is N MACHINE RECIPE, "
                             "belt ITEM [from ZONE], or local")


# -- profile, tech tree -----------------------------------------------------------------------
def load_profile(path=None):
    with open(path or PROFILE_PATH, encoding="utf-8") as fh:
        p = json.load(fh)
    if path and os.path.abspath(path) != os.path.abspath(PROFILE_PATH):
        base = load_profile()
        for k in ("physics", "craft"):
            base[k] = dict(base[k], **p.get(k, {}))
        for k, v in p.items():
            if k not in ("physics", "craft"):
                base[k] = v
        return base
    return p


#: a fluid resource gives 10 a cycle at 100% yield (crude oil: 10/s a pumpjack)
FLUID_PER_CYCLE = 10.0

#: the game's tech tree (factorio-data 2.0.77, Space Age), from tools/dream_techs.py
GAME_TECHS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "dream-techs.json")


class Techs:
    """A tech tree for research timing. Dream format: ``{"techs": {name: {"pre", "units",
    "time", "packs": {pack: per unit}, "unlocks", "trigger"}}, "disabled_recipes": [...]}``,
    as tools/dream_techs.py writes it from factorio-data (``techs game`` loads the copy in
    fkcore/data). A trigger tech (``"trigger": {"type": "craft-item", "item", "count"}``, or
    mine-entity, build-entity, craft-fluid) has no units: it is done when its trigger fires.
    The techcost dump (packs as totals, no time) is read too, with the profile's unit time
    (approximate)."""

    def __init__(self, data, unit_s):
        self.source = data.get("source", "")
        self.approx = False
        self.techs = {}
        for name, t in (data.get("techs") or {}).items():
            if t.get("infinite"):
                continue
            trigger = t.get("trigger")
            if isinstance(trigger, str):              # an older dump: the type alone
                trigger = {"type": trigger}
            if trigger:
                units, time, per = 0.0, 0.0, {}
            elif "units" in t or "count_formula" in t:
                units = (float(t["units"]) if "units" in t
                         else _count_formula(t["count_formula"], name))
                time, per = float(t["time"]), dict(t.get("packs", {}))
            else:                                     # techcost's dump: totals per pack
                tot = t.get("packs", {})
                units = float(max(tot.values())) if tot else 0.0
                per = {k: v / units for k, v in tot.items()} if units else {}
                time, self.approx = unit_s, True
            self.techs[name] = {"pre": list(t.get("pre", [])), "units": units, "time": time,
                                "packs": per, "unlocks": list(t.get("unlocks", [])),
                                "trigger": trigger}
        self.locked = {r for t in self.techs.values() for r in t["unlocks"]}
        rec = data.get("recipes") or {}
        default = set(data.get("default_recipes") or [k for k, r in rec.items() if r.get("default")])
        self.locked -= default
        self.locked |= set(data.get("disabled_recipes") or [])

    @classmethod
    def load(cls, path, unit_s):
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh), unit_s)

    def unlocked(self, done):
        return {r for t in done if t in self.techs for r in self.techs[t]["unlocks"]}


def _count_formula(formula, name):
    """A finite count formula (``"2^(L-6)*1000"``) at the level the tech's name ends in."""
    m = re.search(r"-(\d+)$", name)
    level = int(m.group(1)) if m else 1
    tree = ast.parse(formula.replace("^", "**").replace("L", str(level)), mode="eval")
    ok = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Add, ast.Sub, ast.Mult,
          ast.Div, ast.Pow, ast.USub, ast.UAdd)
    if not all(isinstance(n, ok) for n in ast.walk(tree)):
        raise DreamError(f"{name}: cannot read count formula {formula!r}")
    return float(eval(compile(tree, "<formula>", "eval"), {"__builtins__": {}}))


# -- module estimates -------------------------------------------------------------------------
class Machine:
    """One row's exact numbers from the catalog: per machine at full speed, items a second in
    and out, electric watts, its footprint."""

    def __init__(self, cat, row, profile):
        f = _facts.load()
        try:
            ent = cat.entity(row.machine)
        except KeyError:
            raise DreamError(f"line {row.line}: {row.machine}: not in the catalog") from None
        fe = f["entities"].get(row.machine, {})
        self.kind = ent["type"]
        self.item = (ent.get("placed_by") or [row.machine])[0]
        w, h = cat.size(row.machine)
        self.footprint = w * h
        self.ins, self.outs = {}, {}
        self.watts = 0.0
        self.gen_w = 0.0
        self.recipe = None
        self.research = False
        self.resource = None
        self.infinite = False
        phys = profile["physics"]
        if self.kind == "mining-drill":
            res = f["resources"].get(row.what)
            if res is None:
                raise DreamError(f"line {row.line}: {row.what}: a drill mines a resource")
            rate = ent["mining_speed"] / res["mining_time"]
            self.infinite = bool(res.get("infinite"))
            if res.get("fluid_results"):
                rate *= FLUID_PER_CYCLE              # 10 a cycle at 100% yield
            for r in res["results"]:
                self.outs[r] = self.outs.get(r, 0.0) + rate
            self.resource = row.what
        elif self.kind == "lab":
            if row.what != "research":
                raise DreamError(f"line {row.line}: a lab row is N lab research")
            self.research = True
        elif self.kind == "generator" or self.kind == "solar-panel":
            if row.what != "power":
                raise DreamError(f"line {row.line}: a generator row is N {row.machine} power")
            if self.kind == "solar-panel":
                self.gen_w = phys["solar_avg_w"]
            else:
                self.gen_w = float(fe.get("power_output_w", 0.0))
                self.ins[phys["fuel"]] = self.gen_w / phys["fuel_j"]   # boilers burn for it
        else:
            try:
                needs, makes = cat.recipe_rates(row.what, ent.get("crafting_speed", 1))
            except KeyError:
                raise DreamError(f"line {row.line}: {row.what}: not a recipe") from None
            self.ins, self.outs, self.recipe = needs, makes, row.what
            for free in phys.get("free", []):        # water: a pump beside the plant
                self.ins.pop(free, None)
        if fe.get("burner") and self.kind != "generator":
            self.ins[phys["fuel"]] = self.ins.get(phys["fuel"], 0.0) \
                + float(fe["energy_w"]) / phys["fuel_j"]
        elif fe.get("energy_source") == "electric" and self.kind not in ("generator", "solar-panel"):
            self.watts = float(fe.get("energy_w", 0.0)) + float(fe.get("drain_w", 0.0))


def estimate(spec, cat, profile, zones, storage):
    """A module's estimated bill, area, nets, route risk and build distance."""
    craft, phys = profile["craft"], profile["physics"]
    machines = [Machine(cat, r, profile) for r in spec.rows]
    foot = sum(m.footprint * r.n for m, r in zip(machines, spec.rows))
    area = craft["pack"] * foot
    items = set()
    for m in machines:
        items |= set(m.ins) | set(m.outs)
    nets = len(items) + (1 if any(m.research for m in machines) else 0)
    bill: dict[str, float] = {}
    for m, r in zip(machines, spec.rows):
        bill[m.item] = bill.get(m.item, 0.0) + r.n
    side = math.sqrt(max(area, 1.0))
    made = {k for m in machines for k in m.outs}
    used = {k for m in machines for k in m.ins} | ({"_packs"} if any(m.research for m in machines)
                                                   else set())
    inside = made & used                       # nets that start and end in the module
    outside = (made | used) - inside - set(spec.belts)
    fluids = set(_facts.load()["fluids"])
    wet = outside & fluids
    if wet and not spec.local:
        raise DreamError(f"line {spec.line}: module {spec.name}: robots do not carry "
                         f"{', '.join(sorted(wet))}; pipe it in or out with "
                         f"'belt FLUID from ZONE', or make it local")
    nets_in = (made | used) | ({"_packs"} if any(m.research for m in machines) else set()) \
        if spec.local else inside
    per_net = craft["belts_per_side"] * side + craft["belts_per_net"]
    belts = len(nets_in - fluids) * per_net
    pipes = len(nets_in & fluids) * per_net
    if not spec.local:                         # robots trade the rest through chests
        reqs = sum(r.n for m, r in zip(machines, spec.rows)
                   if m.research or (set(m.ins) & outside))
        provs = sum(r.n for m, r in zip(machines, spec.rows) if set(m.outs) & outside)
        if reqs:
            bill["requester-chest"] = math.ceil(reqs * craft["requesters_per_machine"])
        if provs:
            bill["passive-provider-chest"] = math.ceil(provs * craft["providers_per_machine"])
    trunks = 0
    for item, src in spec.belts.items():
        if src is None:                        # the far end: the other module pays
            continue
        d = dist(zones[src], zones[spec.zone])
        need = sum(r.n * (m.ins.get(item, 0.0) + m.outs.get(item, 0.0))
                   for m, r in zip(machines, spec.rows))
        if item in fluids:                     # a pipe carries what a pump moves
            pipes += math.ceil(need / phys["pipe_units_s"]) * d
        else:
            belts += max(1, math.ceil(need / phys["belt_items_s"])) * d
        trunks += 1
    arms = sum(r.n * craft["inserters_per_machine"] for m, r in zip(machines, spec.rows)
               if m.kind in ("assembling-machine", "furnace", "lab")
               and (set(m.ins) | set(m.outs)) - fluids)
    if pipes:
        bill["pipe"] = bill.get("pipe", 0.0) + math.ceil(pipes)
    if belts:
        bill["transport-belt"] = bill.get("transport-belt", 0.0) + math.ceil(belts)
    if arms:
        bill["inserter"] = bill.get("inserter", 0.0) + math.ceil(arms)
    powered = sum(m.footprint * r.n for m, r in zip(machines, spec.rows)
                  if m.watts or m.gen_w or (m.kind in ("assembling-machine", "furnace", "lab")
                                            and (set(m.ins) | set(m.outs)) - fluids))
    if powered:          # poles for what draws or makes power, and for the inserters that feed
        #                  a machine (a stone furnace too); a burner drill needs none
        pole = craft["pole"]
        cover = (2 * cat.pole_supply(pole)) ** 2
        bill[pole] = bill.get(pole, 0.0) + math.ceil(craft["pole_factor"] * craft["pack"]
                                                     * powered / cover)
    p_route = min(0.95, craft["route_base"] + craft["route_per_net"] * nets
                  + craft["route_per_trunk"] * trunks)
    for m, r in zip(machines, spec.rows):
        if m.resource and m.resource not in zones[spec.zone]["ore"]:
            raise DreamError(f"line {r.line}: {spec.zone} has no {m.resource} "
                             f"(zone {spec.zone} @X,Y ore {m.resource} AMOUNT)")
    d_build = flight(zones[storage], zones[spec.zone])
    return {"machines": machines, "footprint": foot, "area": area, "nets": nets,
            "belts": math.ceil(belts), "bill": bill, "p_route": p_route, "trunks": trunks,
            "d": d_build, "inside": inside - {"_packs"}}


def dist(a, b):
    """Belt distance: belts go square."""
    return abs(a["x"] - b["x"]) + abs(a["y"] - b["y"])


def flight(a, b):
    """Robot distance: robots fly straight."""
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def hazards(script, profile):
    """Known deadlock shapes in the script and its specs -> {module: [(kind, p, note)]}."""
    hp = profile["craft"]["hazards"]
    makers, users = {}, {}
    for s in script.specs.values():
        for r in s.rows:
            if r.machine in ("lab",) or r.what in ("power", "research"):
                continue
            makers.setdefault(r.what, set()).add(s.name)
    capped = {a[0] for _, v, a in script.actions if v == "cap"}
    out: dict[str, list] = {}
    cat = Catalog.load()
    for s in script.specs.values():
        for r in s.rows:
            try:
                rec = cat.recipe(r.what)
            except KeyError:
                continue
            for ing in rec.get("ingredients", ()):
                users.setdefault(ing["name"], set()).add(s.name)
    for s in script.specs.values():
        for r in s.rows:
            try:
                rec = cat.recipe(r.what)
            except KeyError:
                continue
            prods = [p["name"] for p in rec.get("products", ())]
            if len(prods) > 1:
                for p in prods:
                    if not users.get(p) and p not in capped:
                        out.setdefault(s.name, []).append(
                            ("byproduct", hp["byproduct"], f"{p} from {r.what} has no consumer "
                             "and no cap: the machine stops when its output fills"))
            machine = cat.entity(r.machine) if cat.has_entity(r.machine) else {}
            if not s.local and machine.get("type") == "assembling-machine":   # a mall's output
                for p in prods:
                    if p not in capped and len(users.get(p, ())) >= 2:
                        out.setdefault(s.name, []).append(
                            ("uncapped", hp["uncapped"], f"{p} goes to the network uncapped and "
                             f"{len(users[p])} modules use it: one can starve the others"))
    seen_zone: dict[str, str] = {}
    for line, verb, a in script.actions:
        s = script.specs.get(a[0]) if verb in ("paste", "takeup") else None
        if s is None:
            continue
        if verb == "takeup":
            seen_zone[s.zone] = s.name
        elif s.zone in seen_zone:
            old = script.specs[seen_zone.pop(s.zone)]
            mine = {(r.machine, r.what) for r in s.rows}
            theirs = {(r.machine, r.what) for r in old.rows}
            same_machine = {m for m, _ in mine} & {m for m, _ in theirs}
            if same_machine and mine != theirs:
                out.setdefault(s.name, []).append(
                    ("recipe_swap", hp["recipe_swap"], f"pasted where {old.name} was taken up, "
                     f"{', '.join(sorted(same_machine))} on a new recipe: a hand can keep the old "
                     "ingredient"))
    return out


# -- the engine -------------------------------------------------------------------------------
class Inst:
    def __init__(self, spec, est, t):
        self.spec, self.est = spec, est
        self.state = "building"                    # building, waiting, active, removed
        self.pasted = t
        self.delivered = {k: 0.0 for k in est["bill"]}
        self.subs: dict[str, float] = {}           # stand-ins delivered (fast for plain)
        self.active_at = None
        self.waiting_for = set()
        self.stopped_until = 0.0
        self.route_delay = 0.0
        self.hazard_delay = 0.0


class Dream:
    """One play of a dream script. ``advance``, ``act`` and ``snapshot`` are the step-by-step
    interface; ``run`` plays the script to its goal."""

    def __init__(self, script, profile=None, realism=0.0, channels=None, seed=0, catalog=None):
        self.s = script
        self.p = profile or load_profile(script.profile_path)
        self.cat = catalog or Catalog.load()
        self.realism = float(realism)
        self.modes = {c: ("sampled" if self.realism > 0 else "off") for c in CHANNELS}
        for c, m in (channels or {}).items():
            if c not in CHANNELS or m not in MODES:
                raise DreamError(f"{c}={m}: channels are {', '.join(CHANNELS)}, "
                                 f"modes {', '.join(MODES)} (strict comes later)")
            self.modes[c] = m
        self.rng = random.Random(seed)
        self.t = 0.0
        self.stock = dict(script.kit)
        self.made: dict[str, float] = {}
        self.minute: list[dict] = []               # per-minute samples
        self._last_made = {}
        self.ore = {(z, r): a for z, zz in script.zones.items() for r, a in zz["ore"].items()}
        self.power_w = script.power_w
        self.caps: dict[str, float] = {}
        self.mods: dict[str, Inst] = {}
        self.done = set(script.researched)
        self.queue: list[str] = []
        self.progress = 0.0
        self._researching = None
        self._trig_base: dict[str, float] = {}
        self.pc = 0
        self.goal = script.goal
        self.goal_at = None
        self.starved: set[str] = set()
        self.events: list[tuple] = []
        self.ledger: list[dict] = []
        self.notes: list[str] = []
        self._power_factor = 1.0
        self._robot_factor = 1.0
        self._draw_w = 0.0
        self.techs = None
        if script.techs_path:
            path = script.techs_path
            if path == "game":
                path = GAME_TECHS
            elif path.startswith("game-"):                 # game-2.1.26
                path = os.path.join(os.path.dirname(GAME_TECHS), f"dream-techs-{path[5:]}.json")
            elif not os.path.isabs(path):
                path = os.path.join(script.base_dir, path)
            self.techs = Techs.load(path, self.p["physics"]["research_unit_s"])
            if self.techs.approx:
                self.notes.append("research times are approximate: the tech file has no unit "
                                  "times (dump it with python -m fkcore.dream lua)")
        else:
            self.notes.append("no tech file: every recipe is available and research is not "
                              "timed")
        self.hazards = hazards(script, self.p)
        robots = self.p["craft"]
        self._speed_k = 1.0
        if self.modes["robots"] == "sampled":
            self._speed_k = math.exp(self.rng.gauss(0, robots["robots_sigma"] * self.realism))
        self._carrier_k = 1.0
        if self.modes["carriers"] == "sampled":
            self._carrier_k = math.exp(self.rng.gauss(0, robots["carriers_sigma"] * self.realism))

    # -- state reads -----------------------------------------------------------------------
    def rate(self, item):
        """Made a minute over the last minute."""
        if not self.minute:
            return 0.0
        return self.minute[-1]["made"].get(item, 0.0)

    def test(self, cond):
        for kind, name, op, v in cond:
            if kind == "researched":
                ok = name in self.done
            elif kind == "built":
                ok = name in self.mods and self.mods[name].state == "active"
            elif kind == "stock":
                ok = OPS[op](self.stock.get(name, 0.0), v)
            elif kind == "made":
                ok = OPS[op](self.made.get(name, 0.0), v)
            elif kind == "rate":
                ok = OPS[op](self.rate(name), v)
            else:
                ok = OPS[op](self.t, v)
            if not ok:
                return False
        return True

    def snapshot(self):
        return {"time": self.t, "clock": clock(self.t),
                "stock": {k: round(v, 2) for k, v in sorted(self.stock.items()) if v > 0.005},
                "modules": {n: {"state": m.state, "zone": m.spec.zone,
                                "waiting_for": sorted(m.waiting_for)}
                            for n, m in self.mods.items()},
                "research": {"done": sorted(self.done), "queue": list(self.queue),
                             "progress": round(self.progress, 2)},
                "power": {"made_w": self.power_w + self._gen_w(), "used_w": round(self._draw_w),
                          "factor": round(self._power_factor, 3)},
                "robots": {"construction": self.stock.get("construction-robot", 0.0),
                           "logistic": self.stock.get("logistic-robot", 0.0),
                           "delivery_factor": round(self._robot_factor, 3)},
                "ore": {f"{z}/{r}": round(a) for (z, r), a in self.ore.items()}}

    # -- actions ---------------------------------------------------------------------------
    def act(self, line):
        """Apply one action line now (step-by-step play): ``paste M``, ``research T``,
        ``cap I N``, ``takeup M``, ``power W``. A ``when`` line answers whether it is true."""
        sc = Script(f"power 0W\n{line}", check=False)
        for _, verb, a in sc.actions:
            if verb in ("paste", "takeup") and a[0] not in self.s.specs:
                raise DreamError(f"{line}: no such module")
            if verb in ("when", "goal"):
                return self.test(a)
            self._apply(verb, a, 0)
        return True

    def _apply(self, verb, a, line):
        """-> True when the action is done, False when it waits."""
        if verb == "when":
            return self.test(a)
        if verb == "at":
            return self.t >= a[0]
        if verb == "run":
            if not hasattr(self, "_run_until") or self._run_line != line:
                self._run_until, self._run_line = self.t + a[0], line
            return self.t >= self._run_until
        if verb == "goal":
            self.goal = a
            return True
        if verb == "cap":
            self.caps[a[0]] = a[1]
        elif verb == "power":
            w = watts(a[0])
            self.power_w = self.power_w + w if a[0].startswith(("+", "-")) else w
        elif verb == "research":
            for tech in a:
                if self.techs and tech not in self.techs.techs:
                    self.notes.append(f"line {line}: research {tech}: not in the tech file")
                    continue
                if tech not in self.done and tech not in self.queue:
                    self.queue.append(tech)
        elif verb == "paste":
            self._paste(self.s.specs[a[0]], line)
        elif verb == "takeup":
            self._takeup(a[0], line)
        self.events.append((self.t, verb, " ".join(str(x) for x in a)))
        return True

    def _paste(self, spec, line):
        if spec.name in self.mods and self.mods[spec.name].state != "removed":
            self.notes.append(f"line {line}: paste {spec.name}: already pasted")
            return
        est = estimate(spec, self.cat, self.p, self.s.zones, self.s.storage)
        if "transport-belt" in est["bill"]:          # the carrier most open to error
            est["bill"]["transport-belt"] = math.ceil(est["bill"]["transport-belt"]
                                                      * self._carrier_k)
            est["belts"] = est["bill"]["transport-belt"]
        inst = self.mods[spec.name] = Inst(spec, est, self.t)
        craft = self.p["craft"]
        hz = self.hazards.get(spec.name, [])
        r = self.realism
        if self.modes["route"] == "sampled" and self.rng.random() < est["p_route"] * r:
            inst.route_delay = craft["route_fix_s"]
        if self.modes["deadlock"] == "sampled":
            for kind, p, note in hz:
                if self.rng.random() < p * r:
                    inst.hazard_delay += craft["hazard_delay_s"]
        self.ledger.append({
            "module": spec.name, "pasted": self.t, "zone": spec.zone, "area": round(est["area"]),
            "nets": est["nets"], "trunks": est["trunks"], "belts": est["belts"],
            "bill": {k2: v for k2, v in est["bill"].items()},
            "p_route": round(est["p_route"], 3),
            "route_cost_s": (round(est["p_route"] * craft["route_fix_s"])
                             if self.modes["route"] != "off" or self.realism == 0 else 0),
            "hazards": [{"kind": h[0], "p": h[1], "note": h[2]} for h in hz],
            "hazard_cost_s": round(sum(h[1] for h in hz) * craft["hazard_delay_s"]),
            "robot_trip_tiles": round(2 * est["d"] + self.p["physics"]["trip_overhead_tiles"]),
            "built": None, "route_delay": inst.route_delay, "hazard_delay": inst.hazard_delay})

    def _takeup(self, name, line):
        inst = self.mods.get(name)
        if inst is None or inst.state == "removed":
            self.notes.append(f"line {line}: takeup {name}: not standing")
            return
        for k, v in inst.delivered.items():
            self.stock[k] = self.stock.get(k, 0.0) + v
        for k, v in inst.subs.items():                 # a stand-in comes back as itself
            self.stock[k] = self.stock.get(k, 0.0) + v
            for item, alts in self.p["craft"].get("substitutes", {}).items():
                if k in alts:
                    self.stock[item] = self.stock.get(item, 0.0) - v
                    break
        inst.state = "removed"

    # -- the step --------------------------------------------------------------------------
    def _gen_w(self):
        g = 0.0
        for inst in self.mods.values():
            if inst.state == "active":
                for m, r in zip(inst.est["machines"], inst.spec.rows):
                    g += m.gen_w * r.n
        return g

    def _rps(self, d, kind):
        """Robot-seconds one item costs on a trip to a zone d tiles from storage."""
        phys = self.p["physics"]
        v = phys[f"{kind}_speed"] * self._speed_k
        return (2 * d + phys["trip_overhead_tiles"]) / v / phys["robot_cargo"]

    @staticmethod
    def _by_robot(inst, items):
        """What of these items a module trades by robot: not belted, not made and used inside
        it (what a cell makes for itself stays on its belt, and backs up there)."""
        return {k for k in items if k != "_research" and k not in inst.spec.belts
                and k not in inst.est["inside"]}

    def _robot_need(self, flows):
        """Robot-seconds a second the logistic fleet owes: robots carry each item from the
        modules that make it straight to the modules that use it; what is left over goes to
        storage, and what is short comes from it."""
        zones, store = self.s.zones, self.s.zones[self.s.storage]
        by_item: dict[str, tuple[list, list]] = {}
        for name, net in flows.items():
            z = zones[self.mods[name].spec.zone]
            for k, v in net.items():
                if abs(v) > 1e-12:
                    by_item.setdefault(k, ([], []))[0 if v > 0 else 1].append((z, abs(v)))

        def rps(a, b):
            return self._rps(flight(a, b), "logistic")

        need = 0.0
        for k, (makes, uses) in by_item.items():
            sp, sc = sum(v for _, v in makes), sum(v for _, v in uses)
            direct = min(sp, sc)
            for zc, c in uses:
                from_makers = c * direct / sc if sc else 0.0
                for zp, p in makes:
                    need += from_makers * p / sp * rps(zp, zc)
                need += (c - from_makers) * rps(store, zc)          # short: from storage
            for zp, p in makes:
                need += (sp - direct) * p / sp * rps(zp, store) if sp else 0.0   # surplus
        return need

    def _build(self, dt):
        budget = self.stock.get("construction-robot", 0.0) * dt
        for inst in self.mods.values():
            if inst.state == "building":
                rps = self._rps(inst.est["d"], "construction")
                inst.waiting_for = set()
                for item, need in inst.est["bill"].items():
                    rem = need - inst.delivered[item]
                    if rem <= 1e-9:
                        continue
                    srcs = [item] + self.p["craft"].get("substitutes", {}).get(item, [])
                    if sum(self.stock.get(x, 0.0) for x in srcs) < rem:
                        inst.waiting_for.add(item)          # short of it, not of robots
                    for src in srcs:
                        have = self.stock.get(src, 0.0)
                        k = min(rem, have, budget / rps if rps else rem)
                        if k > 0:
                            self.stock[src] = have - k
                            inst.delivered[item] += k
                            if src != item:
                                inst.subs[src] = inst.subs.get(src, 0.0) + k
                            budget -= k * rps
                            rem -= k
                        if rem <= 1e-9:
                            break
                if all(need - inst.delivered[i] <= 1e-6 for i, need in inst.est["bill"].items()):
                    inst.state = "waiting"
                    inst.active_at = self.t + dt + inst.route_delay
                    inst.stopped_until = inst.active_at + inst.hazard_delay
            if inst.state == "waiting" and self.t + dt >= inst.active_at:
                inst.state = "active"
                inst.waiting_for = set()
                for led in self.ledger:
                    if led["module"] == inst.spec.name and led["built"] is None:
                        led["built"] = inst.active_at
                self.events.append((inst.active_at, "built", inst.spec.name))

    def _research_now(self):
        """The first queued tech the labs can work on. Trigger techs are skipped: they are done
        when their trigger fires (see _triggers), and a tech after them waits for them."""
        if self.techs is None:
            return None
        self.queue = [q for q in self.queue if q not in self.done]
        i = 0
        while i < len(self.queue):
            tech = self.queue[i]
            t = self.techs.techs[tech]
            if t["trigger"]:
                i += 1
                continue
            missing = [p for p in t["pre"] if p not in self.done]
            if not missing:
                if self._researching != tech:
                    self._researching, self.progress = tech, 0.0
                return tech
            new = [p for p in missing if p not in self.queue]
            if new:
                self.notes.append(f"research {tech} waits for {', '.join(new)} (queued)")
                self.queue[i:i] = new
                continue
            i += 1
        return None

    def _triggers(self):
        """Done: trigger techs whose prerequisites are done and whose trigger has fired. A
        craft count counts from when the tech became available."""
        if self.techs is None:
            return
        for name, t in self.techs.techs.items():
            tr = t["trigger"]
            if not tr or name in self.done or any(p not in self.done for p in t["pre"]):
                continue
            kind = tr.get("type")
            if kind in ("craft-item", "craft-fluid"):
                item = tr.get("item") or tr.get("fluid")
                base = self._trig_base.setdefault(name, self.made.get(item, 0.0))
                fired = self.made.get(item, 0.0) - base >= float(tr.get("count") or
                                                                 tr.get("amount") or 1) - 1e-9
            elif kind == "mine-entity":
                ents = tr.get("entity")
                ents = ents if isinstance(ents, list) else [ents]
                rs = _facts.load()["resources"]
                fired = any(self.made.get(r, 0.0) > 0 for e in ents
                            for r in rs.get(e, {}).get("results", []))
            elif kind == "build-entity":
                fired = any(inst.state == "active" and r.machine == tr.get("entity")
                            for inst in self.mods.values() for r in inst.spec.rows)
            else:
                if name in self.queue:
                    self._note_once(f"research {name}: its trigger ({kind}) is not modelled; "
                                    f"declare it with 'researched {name}'")
                continue
            if fired:
                self.done.add(name)
                self.events.append((self.t, "researched", name))

    def advance(self, seconds):
        end = self.t + seconds
        while self.t < end - 1e-9:
            self._step(min(DT, end - self.t))

    def _step(self, dt):
        self._build(dt)
        self._triggers()
        unlocked = self.techs.unlocked(self.done) if self.techs else set()
        locked = self.techs.locked - unlocked if self.techs else set()
        tech = self._research_now()
        tinfo = self.techs.techs[tech] if tech else None
        rows = []                                  # (inst, machine, row, ins, outs, umax)
        robot_need = 0.0
        for inst in self.mods.values():
            if inst.state != "active":
                continue
            stopped = self.t < inst.stopped_until
            for m, r in zip(inst.est["machines"], inst.spec.rows):
                ins = {k: v * r.n for k, v in m.ins.items()}
                outs = {k: v * r.n for k, v in m.outs.items()}
                umax = 0.0 if stopped else 1.0
                if m.recipe and m.recipe in locked:
                    umax = 0.0
                    self._note_once(f"{inst.spec.name}: {m.recipe} is not researched yet")
                if m.research:
                    if tinfo is None or not tinfo["units"]:
                        umax = 0.0
                    else:
                        per = r.n / tinfo["time"]          # units a second, lab speed 1
                        ins = {k: v * per for k, v in tinfo["packs"].items()}
                        outs = {"_research": per}
                if m.resource:
                    left = self.ore.get((inst.spec.zone, m.resource), 0.0)
                    if left <= 0:
                        umax = 0.0
                    elif m.infinite:                   # a well: the zone gives its yield in %
                        outs = {k: v * left / 100.0 for k, v in outs.items()}
                if outs and all(self.stock.get(k, 0.0) >= self.caps.get(k, math.inf)
                                for k in outs if k != "_research"):
                    if any(k in self.caps for k in outs):
                        umax = 0.0
                if m.watts:
                    umax *= self._power_factor
                if m.gen_w:
                    umax *= min(1.0, self._draw_w / max(self.power_w + self._gen_w(), 1.0))
                if not inst.spec.local and self._by_robot(inst, set(ins) | set(outs)):
                    umax *= self._robot_factor             # it waits on robots
                rows.append((inst, m, r, ins, outs, umax))
        u = [x[5] for x in rows]
        for _ in range(12):                            # share short items by appetite
            supply, demand = {}, {}
            for (inst, m, r, ins, outs, umax), ui in zip(rows, u):
                for k, v in outs.items():
                    supply[k] = supply.get(k, 0.0) + v * ui
                for k, v in ins.items():
                    demand[k] = demand.get(k, 0.0) + v * ui
            frac = {k: min(1.0, (self.stock.get(k, 0.0) / dt + supply.get(k, 0.0)) / d)
                    for k, d in demand.items() if d > 1e-12}
            # scale down only, so a row cut for want of an input never springs back
            u = [ui * min([frac.get(k, 1.0) for k in x[3]] or [1.0]) for x, ui in zip(rows, u)]
        self.starved = {k for k, f in frac.items() if f < 0.01} if rows else set()
        draw, flows = 0.0, {}
        for (inst, m, r, ins, outs, umax), ui in zip(rows, u):
            for k, v in ins.items():
                self.stock[k] = max(0.0, self.stock.get(k, 0.0) - v * ui * dt)
            for k, v in outs.items():
                if k == "_research":
                    self.progress += v * ui * dt
                    continue
                self.stock[k] = self.stock.get(k, 0.0) + v * ui * dt
                self.made[k] = self.made.get(k, 0.0) + v * ui * dt
            if m.resource and not m.infinite:
                key = (inst.spec.zone, m.resource)
                self.ore[key] = max(0.0, self.ore[key] - sum(outs.values()) * ui * dt)
            draw += m.watts * r.n * ui
            if not inst.spec.local:                    # what a module trades goes by robot
                net = flows.setdefault(inst.spec.name, {})
                for k in self._by_robot(inst, set(ins) | set(outs)):
                    net[k] = net.get(k, 0.0) + (outs.get(k, 0.0) - ins.get(k, 0.0)) * ui
        robot_need = self._robot_need(flows)
        fleet = self.stock.get("logistic-robot", 0.0)
        want = robot_need / max(self._robot_factor, 1e-3)
        self._robot_factor = 1.0 if want <= fleet else max(0.05, fleet / want)
        self._draw_w = draw
        made_w = self.power_w + self._gen_w()
        want_w = draw / max(self._power_factor, 1e-3)
        self._power_factor = 1.0 if want_w <= made_w else max(0.0, made_w / want_w)
        if tinfo and self.progress >= tinfo["units"] - 1e-9:
            self.done.add(tech)
            self.queue.remove(tech)
            self.progress, self._researching = 0.0, None
            self.events.append((self.t + dt, "researched", tech))
        self.t += dt
        if int(self.t) % 60 == 0:
            delta = {k: v - self._last_made.get(k, 0.0) for k, v in self.made.items()}
            self._last_made = dict(self.made)
            self.minute.append({"t": self.t, "made": {k: v for k, v in delta.items() if v > 1e-6},
                                "power": draw, "robots": self._robot_factor})

    def _note_once(self, text):
        if text not in self.notes:
            self.notes.append(text)

    # -- the play --------------------------------------------------------------------------
    def run(self, until=FAR):
        """Play the script: each step, do the actions that are ready, then move on DT."""
        acts = self.s.actions
        while self.t < until:
            while self.pc < len(acts):
                line, verb, a = acts[self.pc]
                if not self._apply(verb, a, line):
                    break
                self.pc += 1
            if self.goal and self.test(self.goal):
                self.goal_at = self.t
                break
            if self.pc >= len(acts) and not self.goal:
                if all(m.state in ("active", "removed") for m in self.mods.values()):
                    break
            self._step(DT)
        return self


# -- the report -------------------------------------------------------------------------------
def report(script, profile=None, realism=1.0, seeds=20, channels=None, until=FAR):
    """The dream time (every channel off), the realized time over seeds (sampled at
    ``realism``, channels as given), and the ledger of the dream play with its expected costs."""
    profile = profile or load_profile(script.profile_path)
    cat = Catalog.load()
    dream = Dream(script, profile, realism=0.0, catalog=cat).run(until)
    led = dream.ledger
    for row in led:
        row["expected_delay_s"] = row["route_cost_s"] + row["hazard_cost_s"]
    real, missed = [], {}
    if realism > 0 and seeds > 0:
        for i in range(seeds):
            d = Dream(script, profile, realism=realism, channels=channels, seed=i,
                      catalog=cat).run(until)
            real.append(d.goal_at if d.goal_at is not None else (d.t if not d.goal else None))
            if d.goal and d.goal_at is None:
                whys = [f"{n} not built: no {item}" for n, m in d.mods.items()
                        for item in sorted(m.waiting_for)]
                if d.pc < len(script.actions):
                    line, verb, a = script.actions[d.pc]
                    if verb in ("when", "at"):
                        whys.append(f"stuck at line {line} ({verb})")
                whys += [f"out of {k}" for k in sorted(d.starved) if not k.startswith("_")]
                for why in whys:
                    missed[why] = missed.get(why, 0) + 1
    done = sorted(x for x in real if x is not None)

    def q(p):
        return done[min(len(done) - 1, int(p * len(done)))] if done else None

    end = dream.goal_at if dream.goal else dream.t
    return {
        "dream_time": end, "goal_met": dream.goal_at is not None or not dream.goal,
        "realism": realism, "seeds": seeds,
        "realized": {"p10": q(0.1), "p50": q(0.5), "p90": q(0.9),
                     "missed_goal": len(real) - len(done),
                     "why_missed": dict(sorted(missed.items(), key=lambda kv: -kv[1]))},
        "gap_p50": (q(0.5) - end) if done and end is not None else None,
        "profile": profile.get("source", ""),
        "events": [(t, v, a) for t, v, a in dream.events],
        "ledger": led, "notes": dream.notes, "final": dream.snapshot(),
        "minutes": dream.minute,
    }


def text_report(r):
    out = [f"dream time      {clock(r['dream_time'])}"
           + ("" if r["goal_met"] else "  (goal NOT met by the end)")]
    rz = r["realized"]
    if r["seeds"] and r["realism"] > 0:
        out.append(f"realized time   p50 {clock(rz['p50'])}  p10 {clock(rz['p10'])}  "
                   f"p90 {clock(rz['p90'])}  ({r['seeds']} seeds at realism {r['realism']}"
                   + (f"; {rz['missed_goal']} missed the goal, the times are of the other "
                      f"{r['seeds'] - rz['missed_goal']}" if rz["missed_goal"] else "") + ")")
        for why, n in rz["why_missed"].items():
            out.append(f"                missed: {why} ({n} of {r['seeds']} seeds)")
        if r["gap_p50"] is not None:
            out.append(f"gap             {clock(r['gap_p50'])} at p50")
    out.append(f"profile         {r['profile']}")
    out.append("")
    out.append("timeline (dream play)")
    for t, v, a in r["events"]:
        if v in ("paste", "takeup", "built", "researched", "research", "power", "cap"):
            out.append(f"  {clock(t)}  {v:<10} {a}")
    out.append("")
    out.append("ledger: what each paste costs to make real (expected delay = route + hazards)")
    out.append(f"  {'module':<16}{'pasted':>9}{'built':>9}{'area':>6}{'nets':>5}{'belts':>6}"
               f"{'p_route':>8}{'trip':>6}{'exp.delay':>10}")
    for row in sorted(r["ledger"], key=lambda x: -x["expected_delay_s"]):
        out.append(f"  {row['module']:<16}{clock(row['pasted']):>9}{clock(row['built']):>9}"
                   f"{row['area']:>6}{row['nets']:>5}{row['belts']:>6}{row['p_route']:>8.2f}"
                   f"{row['robot_trip_tiles']:>6}{clock(row['expected_delay_s']):>10}")
        for h in row["hazards"]:
            out.append(f"      hazard {h['kind']} (p {h['p']:.2f}): {h['note']}")
    fin = r["final"]
    out.append("")
    out.append(f"at the end ({fin['clock']}): researched {', '.join(fin['research']['done']) or '-'}")
    top = sorted(fin["stock"].items(), key=lambda kv: -kv[1])[:12]
    out.append("  stock " + ", ".join(f"{k} {v:g}" for k, v in top))
    waiting = {n: m["waiting_for"] for n, m in fin["modules"].items() if m["waiting_for"]}
    for n, w in waiting.items():
        out.append(f"  {n} still waits for {', '.join(w)}")
    for n in r["notes"]:
        out.append(f"  note: {n}")
    return "\n".join(out)


# -- fitting a profile ------------------------------------------------------------------------
def fit_carriers(samples, source=""):
    """Craft constants from routed modules: each sample ``{"footprint", "area", "nets",
    "belts"}``. ``pack`` is total area over total footprint; belts per net = a * sqrt(area) + b
    by least squares. -> a profile patch ``{"source", "plays", "craft": {...}}``."""
    if not samples:
        raise DreamError("fit_carriers: no samples")
    foot = sum(s["footprint"] for s in samples)
    pack = sum(s["area"] for s in samples) / foot
    xs = [math.sqrt(s["area"]) for s in samples]
    ys = [s["belts"] / max(1, s["nets"]) for s in samples]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    a = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx > 1e-12 else 0.0
    b = my - a * mx
    return {"source": source, "plays": n,
            "craft": {"pack": round(pack, 3), "belts_per_side": round(a, 3),
                      "belts_per_net": round(b, 3)}}


#: the tech tree in dream format: units, time per unit and packs per unit, which techcost's dump
#: leaves out. Run it on a game (``fk ... lua --file``); it writes script-output/fk5/dream-techs.json
DREAM_TECH_LUA = """
local techs, defaults = {}, {}
for name, t in pairs(prototypes.technology) do
  local row = {pre = {}, packs = {}, unlocks = {}}
  for p in pairs(t.prerequisites) do row.pre[#row.pre + 1] = p end
  if t.research_unit_count_formula ~= nil and t.max_level ~= 1 then row.infinite = true end
  row.units = t.research_unit_count or 0
  row.time = (t.research_unit_energy or 0) / 60
  for _, i in pairs(t.research_unit_ingredients or {}) do row.packs[i.name] = i.amount end
  for _, e in pairs(t.effects or {}) do
    if e.type == 'unlock-recipe' then row.unlocks[#row.unlocks + 1] = e.recipe end
  end
  local tr = t.research_trigger
  if tr then
    row.trigger = {type = tr.type, count = tr.count, amount = tr.amount,
                   item = tr.item and (type(tr.item) == 'table' and tr.item.name or tr.item),
                   fluid = tr.fluid, entity = tr.entity}
  end
  techs[name] = row
end
for name, r in pairs(prototypes.recipe) do
  if r.enabled then defaults[#defaults + 1] = name end
end
helpers.write_file('fk5/dream-techs.json', helpers.table_to_json({source = 'game dump',
  techs = techs, default_recipes = defaults}), false)
rcon.print(1)
"""


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m fkcore.dream", description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="play a dream script and report")
    r.add_argument("script")
    r.add_argument("--realism", type=float, default=1.0)
    r.add_argument("--seeds", type=int, default=20)
    r.add_argument("--profile")
    r.add_argument("--channel", action="append", default=[], help="CHANNEL=MODE")
    r.add_argument("--until", default="10:00:00")
    r.add_argument("--json", help="write the whole report here")
    sub.add_parser("lua", help="print the Lua that dumps the tech tree")
    f = sub.add_parser("fit", help="craft constants from measured modules (JSON list)")
    f.add_argument("samples")
    f.add_argument("--source", default="")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "lua":
            print(DREAM_TECH_LUA.strip())
            return 0
        if a.cmd == "fit":
            with open(a.samples, encoding="utf-8") as fh:
                print(json.dumps(fit_carriers(json.load(fh), a.source), indent=2))
            return 0
        with open(a.script, encoding="utf-8") as fh:
            sc = Script(fh.read(), os.path.dirname(os.path.abspath(a.script)))
        ch = dict(c.split("=", 1) for c in a.channel)
        rep = report(sc, load_profile(a.profile) if a.profile else None, a.realism, a.seeds, ch,
                     hms(a.until))
        print(text_report(rep))
        if a.json:
            with open(a.json, "w", encoding="utf-8") as fh:
                json.dump(rep, fh, indent=1, default=str)
        return 0
    except DreamError as e:
        print(f"dream: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
