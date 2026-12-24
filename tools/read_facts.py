"""Read the game's facts: machine facts, signals, fluids, recipes' effects and the catalog's
widening, into ``facts.json``, ``prototype-types.json``, ``replace-groups.json`` and ``catalog.json``
of a data set (the base set ``fk/facts/data``, ``--set NAME`` or ``--out DIR``; ``tools/factgame.py``).

    python tools/read_catalog.py                  # first: the catalog this one widens
    python tools/read_facts.py [--set NAME --mods-dir DIR] [--out DIR] [--folder DIR] [--keep]
    python tools/read_facts.py --dry              # read and print, write nothing

Starts a private planner game (``fk.planner.game``: the ``lab`` surface on the ``lab`` force, every
technology researched) and sends ``tools/lua/read_facts.lua`` over RCON, one short call per mode
(handlers only in the planner's scenario, none registered here); each answer is a file in the
game's script-output (an RCON reply is one packet). The game is stopped by its pid and its folder
removed afterwards (unless ``--keep`` or ``--folder``).

What it reads:

- every placeable entity (``items_to_place_this``): size, collision box, energy (source, use,
  drain, burner fuel categories), module slots and allowed effects, mining, crafting, belts,
  poles, inserters, steam and heat values, and its wire connectors (each entity is created on the
  lab surface, asked ``get_wire_connectors(true)`` and destroyed);
- resources (mining time, category, results), fuels (fuel value, category, burnt result),
  modules (category, tier, effects at each quality), qualities (and their roll chances), fluids
  (heat capacity, temperatures) and recipes (allowed effects, maximum productivity, categories,
  where an ingredient or product is not at the recipe's quality);
- every signal that can go on a wire: one constant combinator is given every item, fluid,
  virtual signal, recipe, entity, quality, space location and asteroid chunk; what it takes is a
  signal, and what it takes but never puts on its wire (read a few ticks later) never transmits;
- every recipe's products, for their ``probability`` (a product the game gives with a probability
  below 1 gets it in its catalog row, and a recycler's ``extra_count_fraction``, and what
  productivity adds nothing to, ``ignored_by_productivity``);
- ``prototype-types.json``: every entity prototype's type; placeable when ``items_to_place_this``
  is not empty, electric when it has an electric energy source; ``others`` counts the rest;
- ``replace-groups.json``: every entity prototype's ``fast_replaceable_group`` and collision box.

``facts.json`` holds the machine facts and the signals (what the file holds that this reader does not
read, a measured ``spoils`` section, is kept). ``catalog.json`` (the one in the chosen folder,
from ``tools/read_catalog.py``) keeps every row it has (a value the game disagrees on is printed,
not changed), gains ``placed_by``, ``energy`` and ``circuit`` on every row, and gains a row for
every placeable entity it lacked.

Dropped from the earlier reader: the attach-to-a-running-server form with its pack branch and the
``--products`` mode on its own (``tools/factgame.py`` has ``--attach``; the products are read on
every run).
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import factgame  # noqa: E402

LUA = os.path.join(HERE, "lua", "read_facts.lua")
#: the longest one game call may take (the Lua tool's contract); a pack with many more signals
#: splits ``signals_set`` further
CALL_S = 4.5
#: ticks the game runs between putting the signals in a combinator and reading its wire
SIGNAL_TICKS = 10


def call(g, mode: str, tag: str | None = None, names=None, slow: float = CALL_S):
    """One RCON call of the Lua file in ``mode``; -> (the reply, the answer file's JSON)."""
    code = open(LUA, encoding="utf-8").read().replace("@MODE@", mode)
    lit = "nil" if names is None else json.dumps(list(names)).replace("[", "{").replace("]", "}")
    code = code.replace("@NAMES@", lit)
    t0 = time.time()
    reply = g.lua(code).strip()
    took = time.time() - t0
    if reply.startswith("Cannot execute command"):
        raise RuntimeError(f"{mode}: {reply[:400]}")
    if took > max(slow, 120):
        raise RuntimeError(f"{mode} took {took:.1f} s: split it further")
    return reply, (json.loads(g.read_script_output(f"fk/read-facts-{tag}.json")) if tag else None)


def _f32(v):
    return struct.unpack("<f", struct.pack("<f", v))[0]


def clean(v):
    """A number as the game means it: an integral float as an int, else the shortest decimal
    that is the same single-precision value (0.039999999105930328 -> 0.04, 0.014000000000000002 ->
    0.014; -0.8984375 stays), if one is that close."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return v
    if v != v or v in (float("inf"), float("-inf")) or abs(v) >= 1e300:
        return None                    # unbounded (an energy interface): JSON has no infinity
    v = float(v)
    if v.is_integer() and abs(v) < 1e15:
        return int(v)
    if abs(v) < 3e38:
        for p in range(1, 10):
            s = float("%.*g" % (p, v))
            if _f32(s) == _f32(v) and abs(s - v) <= 1e-6 * max(1.0, abs(v)):
                return int(s) if s.is_integer() else s
    return v


def watts(per_tick):
    """J per tick -> W, rounded to the mW."""
    if per_tick is None:
        return None
    return clean(round(float(per_tick) * 60, 3))                 # scan: a power, not a position


def _list(v):
    """table_to_json writes an empty Lua table as {}; a list it is."""
    return [] if v == {} or v is None else list(v)


def apply_probabilities(cat, products):
    """-> (the catalog dict, [changes]): each catalog recipe's products get the game's
    ``probability`` where it is below 1, its ``extra_count_fraction`` (a recycler's chance of
    one more) and its ``ignored_by_productivity`` (kovarex's 40 of 41 U-235, which productivity
    does not add to) where it has one (matched by name and type, in order); every other field is kept.
    A product the game gives as certain loses a ``probability`` it had."""
    changes, rows = [], []
    for rec in cat.get("recipes", []):
        game = _list(products.get(rec["name"]))
        prods = []
        for k, prod in enumerate(rec.get("products") or ()):
            prod = dict(prod)
            same = [g for g in game if g.get("name") == prod["name"]
                    and (g.get("type") or "item") == (prod.get("type") or "item")]
            g = same[0] if len(same) == 1 else (game[k] if k < len(game) else None)
            p = clean(g.get("probability")) if g else None
            old = prod.get("probability")
            x = clean(g.get("extra_count_fraction")) if g else None
            z = clean(g.get("ignored_by_productivity")) if g else None
            if z and prod.get("ignored_by_productivity") != z:
                prod["ignored_by_productivity"] = z
                changes.append(f"{rec['name']}: {prod['name']} ignored_by_productivity {z}")
            if x and prod.get("extra_count_fraction") != x:
                prod["extra_count_fraction"] = x
                changes.append(f"{rec['name']}: {prod['name']} extra_count_fraction {x}")
            if p is not None and p < 1:
                if old != p:
                    prod["probability"] = p
                    changes.append(f"{rec['name']}: {prod['name']} probability {p}"
                                   + (f" (was {old})" if old is not None else ""))
            elif old is not None and p == 1:
                del prod["probability"]
                changes.append(f"{rec['name']}: {prod['name']} certain (was {old})")
            prods.append(prod)
        rows.append(dict(rec, products=prods) if "products" in rec else dict(rec))
    return dict(cat, recipes=rows), changes

def _qlevel(things, name):
    return ((things.get("qualities") or {}).get(name) or {}).get("level", 99)


def is_both_sources(en) -> bool:
    """A burner that is also an electric consumer: a burner generator makes electricity from fuel
    (its electric source is an output); a fusion reactor draws power from the network (an input)
    and its burner takes the fuel, so its energy source is the electric one."""
    return en.get("source") == "burner" and str(en.get("priority") or "").endswith("input")


def build_facts(ents, things, conns, sset, sread, spoils=None):
    """-> facts.json's dict."""
    by = {e["name"]: e for e in ents}
    cmap = {c["name"]: c for c in conns}
    fluids = things["fluids"]
    entities = {}
    for name in sorted(by):
        e = by[name]
        en = e.get("energy") or {}
        row = {"type": e["type"]}
        source = en.get("source")
        both = is_both_sources(en)
        if both:
            source = "electric"
        if source:
            row["energy_source"] = source
        use = en.get("usage") if en.get("usage") is not None else en.get("max_usage")
        if use:
            row["energy_w"] = watts(use)
        if source == "electric":
            row["drain_w"] = watts(en.get("drain") or 0)
            row["priority"] = en.get("priority")
            if en.get("buffer"):
                row["buffer_j"] = clean(en["buffer"])
        if en.get("source") == "burner":
            if both:
                row["note"] = (f"both sources: the electric one ({en.get('priority')}, drain "
                               f"{row.get('drain_w')} W) is the energy source; the burner takes "
                               + ", ".join(_list(en.get("fuel_categories"))) + " fuel")
            row["burner"] = True
            row["fuel_categories"] = _list(en.get("fuel_categories"))
            row["effectivity"] = clean(en.get("effectivity"))
        if en.get("power_output"):
            row["power_output_w"] = watts(en["power_output"])
        for k in ("mining_speed", "mining_drill_radius", "crafting_speed", "researching_speed",
                  "target_temperature", "maximum_temperature", "neighbour_bonus"):
            if e.get(k) is not None:
                row[k] = clean(e[k])
        if e["type"] == "mining-drill" and e.get("filter_count"):
            # a drill's resource filter slots (MiningDrillPrototype::filter_count;
            # the base game's drills set none)
            row["filter_count"] = int(e["filter_count"])
        if e.get("resource_categories") is not None:
            row["resource_categories"] = _list(e["resource_categories"])
        if e.get("crafting_categories") is not None:
            row["crafting_categories"] = _list(e["crafting_categories"])
        if e.get("module_slots"):
            row["module_slots"] = e["module_slots"]
            row["allowed_effects"] = _list(e.get("allowed_effects"))
            if _list(e.get("allowed_module_categories")):
                row["allowed_module_categories"] = sorted(_list(e["allowed_module_categories"]))
            if e.get("quality_affects_module_slots") and e.get("module_slots_quality_bonus"):
                row["module_slots_quality_bonus"] = clean(e["module_slots_quality_bonus"])
        if e.get("base_effect"):
            # a machine's built-in effect (a foundry's or an electromagnetic plant's +50%
            # productivity), which templates count on the recipes that take productivity
            row["base_effect"] = {k: clean(v) for k, v in sorted(e["base_effect"].items())}
        if e.get("speed_by_quality"):
            # the crafting (or research) speed at each quality, as the game computes it
            sq = {q: clean(v) for q, v in e["speed_by_quality"].items() if v is not None}
            if sq and len(set(sq.values())) > 1:
                row["speed_by_quality"] = dict(sorted(sq.items(),
                                                      key=lambda kv: _qlevel(things, kv[0])))
        if e.get("type") == "beacon":
            # the beacon's reach and strength (its quality adds ``effectivity_per_quality_level``
            # a level), and the share its modules keep where 1, 2, 3 ... beacons reach a machine
            for k in ("distribution_effectivity", "effectivity_per_quality_level",
                      "supply_area_distance", "beacon_counter"):
                if e.get(k) is not None:
                    row[k] = clean(e[k])
            if _list(e.get("profile")):
                row["profile"] = [round(float(v), 6) for v in e["profile"]]   # scan: a share
        if e.get("fluid_usage_per_tick"):
            row["fluid_per_s"] = clean(e["fluid_usage_per_tick"] * 60)
        if e.get("drop_vector"):
            row["drop_vector"] = [clean(v) for v in e["drop_vector"]]
        if e.get("pickup"):
            # an inserter's reach, its pickup position's distance from its centre
            row["reach"] = int(round(max(abs(v) for v in e["pickup"])))   # scan: a reach
        c = cmap.get(name) or {}
        if c.get("enable") and _list(c.get("connectors")):
            # its control behavior takes ``circuit_enable_disable`` and it has a wire
            # connector, so a condition can enable it (train stops, turrets, loaders too)
            row["enable_condition"] = True
        entities[name] = row
    # steam: a boiler (or an exchanger) heats water to its target with its energy, at the steam's
    # heat capacity; an engine or a turbine takes its fluid usage
    steam = {}
    water, st = fluids["water"], fluids["steam"]
    for name, row in entities.items():
        e = by[name]
        if e["type"] == "boiler" and e.get("target_temperature"):
            w = row["energy_w"]
            steam[name] = w / ((e["target_temperature"] - water["default_temperature"])
                               * st["heat_capacity"])
        elif e["type"] == "generator" and e.get("fluid_usage_per_tick"):
            steam[name] = clean(e["fluid_usage_per_tick"] * 60)
    heat = {name: row["energy_w"] for name, row in entities.items()
            if by[name]["type"] == "reactor" or (by[name]["type"] == "boiler"
                                                 and row.get("energy_source") == "heat")}
    resources = {}
    for name, r in sorted(things["resources"].items(), key=lambda kv: (kv[1].get("order") or "", kv[0])):
        row = {"mining_time": clean(r["mining_time"]), "category": r.get("category"),
               "results": [x["name"] for x in _list(r.get("results"))],
               "fluid_results": any(x.get("type") == "fluid" for x in _list(r.get("results")))}
        if r.get("infinite"):
            row["infinite"] = True
        if r.get("required_fluid"):
            row["required_fluid"] = r["required_fluid"]
            row["fluid_amount"] = clean(r.get("fluid_amount"))
        resources[name] = row
    fuels = {}
    for name, f in sorted(things["fuels"].items()):
        fuels[name] = {"fuel_value_j": clean(f["fuel_value"]), "category": f.get("category")}
        if f.get("burnt_result"):
            fuels[name]["burnt_result"] = f["burnt_result"]
    modules = {}
    for name, md in sorted(things["modules"].items(), key=lambda kv: (kv[1].get("order") or "", kv[0])):
        modules[name] = {"category": md.get("category"), "tier": md.get("tier"),
                         "effects": {k: clean(v) for k, v in sorted((md.get("effects") or {}).items())}}
        byq = md.get("effects_by_quality") or {}
        if byq:
            # the module's effects at each quality of the module itself
            modules[name]["effects_by_quality"] = {
                q: {k: clean(v) for k, v in sorted((eff or {}).items())}
                for q, eff in sorted(byq.items(), key=lambda kv: _qlevel(things, kv[0]))}
    recipes = {}
    for name, r in sorted(things["recipes"].items()):
        recipes[name] = {"effects": _list(r.get("effects"))}
        if _list(r.get("categories")):
            # 2.1 gives a recipe several categories (electronic-circuit: crafting and
            # electromagnetics); a machine crafts it when it crafts any of them
            recipes[name]["categories"] = _list(r["categories"])
        if r.get("max_productivity") is not None:
            recipes[name]["max_productivity"] = clean(r["max_productivity"])
        if _list(r.get("allowed_module_categories")):
            recipes[name]["allowed_module_categories"] = sorted(_list(r["allowed_module_categories"]))
        if r.get("hidden_from_player_crafting"):
            recipes[name]["hidden_from_player_crafting"] = True
        if r.get("can_set_quality") is False:
            recipes[name]["can_set_quality"] = False
        if _list(r.get("quality")):
            # an ingredient or product whose quality is not the recipe's (read at rare), or
            # a product that never rolls
            recipes[name]["quality"] = _list(r["quality"])
    qualities = {}
    for name, q in sorted((things.get("qualities") or {}).items(), key=lambda kv: kv[1]["level"]):
        row = {k: (clean(v) if not isinstance(v, (str, list, dict)) else v)
               for k, v in q.items() if k not in ("order", "rolls") and v is not None}
        rolls = []
        for roll in _list(q.get("rolls")):
            rolls.append({"effect": clean(roll["effect"]),
                          "chances": {k: clean(v) for k, v in sorted(
                              (roll.get("chances") or {}).items(),
                              key=lambda kv: _qlevel(things, kv[0]))}})
        if rolls:
            row["rolls"] = rolls
        qualities[name] = row
    fl = {name: {"heat_capacity_j": clean(f["heat_capacity"]),
                 "default_temperature": clean(f["default_temperature"]),
                 "max_temperature": clean(f["max_temperature"])}
          for name, f in sorted(fluids.items())}
    for name, f in fluids.items():
        if f.get("fuel_value"):
            fl[name]["fuel_value_j"] = clean(f["fuel_value"])
    # signals
    took = {}
    for t, name in _list(sset.get("took")):
        took.setdefault(t, set()).add(name)
    seen = {}
    for row in _list(sread.get("seen")):
        seen.setdefault(row[0], set()).add(row[1])
    signals = {t: sorted(seen.get(t, ())) for t in sorted(took)}
    never = {t: sorted(took[t] - seen.get(t, set())) for t in sorted(took)
             if took[t] - seen.get(t, set())}
    refused = {}
    for t, name in _list(sset.get("refused")):
        refused[t] = refused.get(t, 0) + 1
    reach = {}
    for e in ents:
        if e.get("circuit_reach"):
            reach[clean(e["circuit_reach"])] = reach.get(clean(e["circuit_reach"]), 0) + 1
    wire_ids = {}
    for k, v in sorted(things["wire_ids"].items()):
        wire_ids.setdefault(str(v), []).append(k)
    return {
        "version": things["mods"].get("base"),
        "mods": things["mods"],
        "source": ("read from the game over RCON in a private planner game (tools/read_facts.py, "
                   f"Factorio {things['mods'].get('base')}, mods {', '.join(sorted(things['mods']))}): "
                   "prototypes.entity, "
                   ".item, .fluid, .recipe, .virtual_signal, .quality; wire connectors and signals "
                   "from entities created on the lab surface"),
        "notes": {
            "energy_w": "W: energy_usage (or get_max_energy_usage) x 60 ticks",
            "steam_per_s": "a boiler: energy_w / ((target - water's default temperature) x steam's "
                           "heat capacity); an engine or turbine: fluid_usage_per_tick x 60",
            "heat_w": "a reactor's energy use, and a heat-fed boiler's (heat exchanger)",
            "signals": "what a constant combinator takes and puts on its wire, by signal type",
            "never_transmit": "taken by a constant combinator, never on its wire",
            "refused": "how many prototypes of each type a combinator would not take",
            "spoils": "{item: {ticks, result}}: every item that spoils, its spoil time in ticks and "
                      "what it becomes (null: it vanishes), read with get_spoil_ticks() and "
                      "spoil_result",
            "reach": "an inserter's reach in tiles: its pickup position's distance from its centre "
                     "(1 for every inserter but the long-handed one, 2)",
            "enable_condition": "a circuit condition can enable it: its control behavior takes "
                                "circuit_enable_disable and it has a wire connector",
        },
        "entities": entities,
        "resources": resources,
        "character": {k: (sorted(_list(v)) if isinstance(v, (list, dict)) else clean(v))
                      for k, v in sorted((things.get("character") or {}).items())},
        "fuels": fuels,
        "modules": modules,
        "qualities": qualities,
        "fluids": fl,
        "recipes": recipes,
        "steam_per_s": dict(sorted(steam.items())),
        "heat_w": dict(sorted(heat.items())),
        "circuit": {"wire_reach": max(reach, key=reach.get) if reach else None,
                    "wire_reach_counts": {str(k): v for k, v in sorted(reach.items())},
                    "connector_ids": dict(sorted(wire_ids.items(), key=lambda kv: int(kv[0])))},
        "signals": signals,
        "special_signals": sorted(_list(sset.get("special"))),
        "never_transmit": never,
        "refused": dict(sorted(refused.items())),
        "spoils": {n: {"ticks": int(r["ticks"]), "result": r.get("result")}
                   for n, r in sorted((spoils or {}).items())},
    }


#: what a catalog row holds, by entity type, beside name, type, size and collision box
_TYPE_FIELDS = {
    "assembling-machine": ("crafting_speed",), "furnace": ("crafting_speed",),
    "rocket-silo": ("crafting_speed",), "mining-drill": ("mining_speed",),
    "transport-belt": ("belt_speed",), "underground-belt": ("belt_speed", "max_distance"),
    "splitter": ("belt_speed",), "lane-splitter": ("belt_speed",), "loader": ("belt_speed",),
    "loader-1x1": ("belt_speed",), "linked-belt": ("belt_speed",),
    "electric-pole": ("supply_area_distance", "max_wire_distance"),
    "inserter": ("rotation_speed", "extension_speed", "bulk", "stack_size_bonus", "filter_count"),
    "roboport": ("logistic_radius", "construction_radius"),
}


def catalog_row(e, conns):
    """A catalog row for a placeable entity, as the measured fixture's rows are, plus
    ``placed_by``, ``energy`` and ``circuit``."""
    row = {"name": e["name"], "type": e["type"], "tile_width": e["tile_width"],
           "tile_height": e["tile_height"], "collision_box": [clean(v) for v in e["collision_box"]]}
    for k in _TYPE_FIELDS.get(e["type"], ()):
        if e.get(k) is not None:
            row[k] = clean(e[k])
    return dict(row, **extra_fields(e, conns))


def extra_fields(e, conns):
    en = e.get("energy") or {}
    source = en.get("source")
    both = is_both_sources(en)
    energy = {"source": "electric" if both else source}
    use = en.get("usage") if en.get("usage") is not None else en.get("max_usage")
    if use:
        energy["usage_w"] = watts(use)
    if both:
        energy["burner"] = True
    if source == "electric" or both:
        energy["drain_w"] = watts(en.get("drain") or 0)
        energy["priority"] = en.get("priority")
    if en.get("power_output"):
        energy["output_w"] = watts(en["power_output"])
    c = conns.get(e["name"])
    circuit = {"connectors": sorted(_list(c.get("connectors"))) if c and c["created"] else None}
    if e.get("circuit_reach"):
        circuit["wire_reach"] = clean(e["circuit_reach"])
    return {"placed_by": list(e.get("placed_by") or ()), "energy": energy, "circuit": circuit}


def widen_catalog(cat, ents, conns):
    """-> (the catalog dict, [disagreements]): every row kept as it is, with placed_by/energy/
    circuit (re)written; a row for each placeable entity it lacks, after them, in name order."""
    by = {e["name"]: e for e in ents}
    cmap = {c["name"]: c for c in conns}
    diffs, rows = [], []
    for row in cat["entities"]:
        e = by.get(row["name"])
        base = {k: v for k, v in row.items() if k not in ("placed_by", "energy", "circuit")}
        if e is None:
            diffs.append(f"{row['name']}: not a placeable entity in the game")
            rows.append(base)
            continue
        game = catalog_row(e, cmap)
        for k, v in game.items():
            if k in ("placed_by", "energy", "circuit"):
                continue
            if k not in base:
                if k in _TYPE_FIELDS.get(e["type"], ()):
                    diffs.append(f"{row['name']}: {k} missing (game {v})")
                continue
            old = base[k]
            same = (old == v if not isinstance(v, list) else
                    len(old) == len(v) and all(abs(float(a) - float(b)) < 1e-6 for a, b in zip(old, v)))
            if isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(old, (int, float)):
                same = abs(float(old) - float(v)) < 1e-6
            if not same:
                diffs.append(f"{row['name']}: {k} {old} (game {v})")
        rows.append(dict(base, **extra_fields(e, cmap)))
    have = {r["name"] for r in rows}
    for name in sorted(by):
        if name not in have:
            rows.append(catalog_row(by[name], cmap))
    return dict(cat, entities=rows), diffs


def keep_unread(facts, path):
    """``facts`` with what the file holds that this reader doesn't read kept: a section
    another release measured and added (4.0.28's ``spoils``, read on a Gleba lab) and its notes.
    Before 4.1 a re-read dropped them."""
    try:
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh)
    except (OSError, ValueError):
        return facts
    out = dict(facts)
    for k, v in old.items():
        if k not in out:
            out[k] = v
    notes = dict(out.get("notes") or {})
    for k, v in (old.get("notes") or {}).items():
        notes.setdefault(k, v)
    out["notes"] = notes
    return out

def read_game(g, progress=print) -> dict:
    """Everything the game says, as the Lua files wrote it:
    {entities, things, connectors, signals_set, signals_read, spoils, types, groups, products}."""
    call(g, "prepare")
    n, ents = call(g, "entities", "entities")
    progress(f"placeable entities: {n}")
    things = call(g, "things", "things")[1]
    products = call(g, "products", "products")[1]
    spoils = call(g, "spoils", "spoils")[1]
    types = call(g, "types", "types")[1]
    groups = call(g, "groups", "groups")[1]
    names = sorted(e["name"] for e in ents)
    conns = []
    for k in range(0, len(names), 48):
        conns += call(g, "create", "conn", names[k:k + 48])[1]
    progress(f"created: {sum(1 for c in conns if c['created'])} of {len(conns)}")
    n, sset = call(g, "signals_set", "signals-set")
    progress(f"signals a combinator takes: {n}")
    g.run_to(g.tick() + SIGNAL_TICKS)
    n, sread = call(g, "signals_read", "signals-read")
    progress(f"signals on its wire: {n}")
    call(g, "clean")
    return {"entities": ents, "things": things, "connectors": conns, "signals_set": sset,
            "signals_read": sread, "spoils": spoils, "types": types, "groups": groups, "products": products}


def types_doc(raw: dict, mods: dict) -> dict:
    """``prototype-types.json``: every entity prototype's type and which of them an item places
    (and of those, which have an electric energy source)."""
    return {
        "version": mods.get("base"),
        "mods": ", ".join(sorted(mods)) + f" ({mods.get('base')})",
        "source": ("read from the game over RCON in a private planner game (tools/read_facts.py): "
                   "every prototypes.entity, its type, placeable when items_to_place_this is not "
                   "empty, electric when it has an electric_energy_source_prototype"),
        "types": {t: {"placeable": _list(r.get("placeable")), "electric": _list(r.get("electric")),
                      "others": int(r.get("others") or 0)}
                  for t, r in sorted(raw["types"].items())},
    }


def groups_doc(raw: dict, mods: dict) -> dict:
    """``replace-groups.json``: {entity: [fast_replaceable_group, collision box text]}."""
    return {
        "entities": {n: list(v) for n, v in sorted(raw["groups"].items())},
        "source": (f"prototypes.entity fast_replaceable_group and collision_box, Factorio "
                   f"{mods.get('base')} (private planner game, mods {', '.join(sorted(mods))}), "
                   "tools/read_facts.py"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    factgame.options(ap)
    ap.add_argument("--dry", action="store_true", help="read and print; write nothing")
    ap.add_argument("--raw", help="also save the game's raw answers to this JSON file")
    o = ap.parse_args(argv)
    cat_path = factgame.out_path(o, "catalog.json")
    try:
        with open(cat_path, encoding="utf-8") as fh:
            cat = json.load(fh)
    except (OSError, ValueError):
        raise SystemExit(f"no catalog at {cat_path}: run tools/read_catalog.py first "
                         "(with the same --set/--out)")
    t0 = time.time()
    with factgame.game(o, "facts") as g:
        raw = read_game(g)
        mods = factgame.mods_of(g)
    if o.raw:
        with open(o.raw, "w", encoding="utf-8") as fh:
            json.dump(raw, fh)
    ents, things, conns = raw["entities"], raw["things"], raw["connectors"]
    sset, sread = raw["signals_set"], raw["signals_read"]
    facts = build_facts(ents, things, conns, sset, sread, raw["spoils"])
    old_n = len(cat["entities"])
    wide, diffs = widen_catalog(cat, ents, conns)
    wide, changes = apply_probabilities(wide, raw["products"])
    for c in changes:
        print("  product:", c)
    print(f"facts: {len(facts['entities'])} entities, {len(facts['resources'])} resources, "
          f"{len(facts['fuels'])} fuels, {len(facts['modules'])} modules, "
          f"{len(facts['recipes'])} recipes, signals "
          + ", ".join(f"{t} {len(v)}" for t, v in facts["signals"].items())
          + "; never transmit " + ", ".join(f"{t} {len(v)}" for t, v in facts["never_transmit"].items()))
    print(f"catalog: {old_n} -> {len(wide['entities'])} entities")
    for d in diffs:
        print("  differs:", d)
    if o.dry:
        return 0
    facts = keep_unread(facts, factgame.out_path(o, "facts.json"))
    # TEST: C3 a re-read of the base data set changes only what the game's version explains
    paths = [factgame.write_json(o, "facts.json", facts, sort_keys=False),
             factgame.write_json(o, "catalog.json", wide, indent=None, sort_keys=False),
             factgame.write_json(o, "prototype-types.json", types_doc(raw, mods)),
             factgame.write_json(o, "replace-groups.json", groups_doc(raw, mods))]
    print("wrote " + ", ".join(paths) + f" ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
