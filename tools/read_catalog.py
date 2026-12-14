"""Read the game's catalog: every placeable entity and every recipe, and the entities' fluid boxes,
into ``catalog.json`` and ``fluidboxes.json`` of a data set (the base set ``fk/facts/data``, ``--set
NAME`` or ``--out DIR``; ``tools/factgame.py``).

    python tools/read_catalog.py [--set NAME --mods-dir DIR] [--out DIR] [--folder DIR] [--keep]
    python tools/read_facts.py   # then widens catalog.json with what the facts reader knows

Starts a private planner game (``fk.planner.game``: the ``lab`` surface on the ``lab`` force, every
technology researched) and sends ``tools/lua/dump_catalog.lua`` over RCON in short calls (handlers
only in the planner's scenario, none registered here). Each call is one mode of that file:

- ``entities``: for 30 placeable prototypes at a time (an item places them, and the robots) their
  size, collision box, energy, crafting/mining/belt/pole/inserter/roboport numbers, module slots,
  and, from one live entity built on the lab surface and destroyed, its circuit wire connectors;
  and the static fluid boxes of the prototype (``fluidbox_prototypes``: index, production, filter,
  every pipe connection's position for the entity facing N, E, S, W, its side, flow, type,
  underground reach, connection categories) and an offshore pump's water area;
- ``recipes``: every recipe, ingredients and products with their probability (2.1 gives it as
  independent and shared probabilities; the catalog's is their product), whether the lab force has
  it enabled.

Each answer is a file in the game's script-output (an RCON reply is one packet). This side fixes what
Lua's JSON writer cannot say (an empty table is ``{}``: the list fields become ``[]``) and keeps the
measured conventions: a pipe-to-ground's underground reach is the measured one, one less than the
prototype's in a 2.0 game (2.0.77: the API says 11, a pair spans at most 10 tiles end to end; 2.1.27
says 10).

``fluidboxes.json`` also holds ``recipes``, the live boxes a recipe makes in a crafting machine
(measured on 2.0.77 with ``LuaEntity.fluidbox``, which 2.1 does not have), and its ``checked``
note. They are carried from the file already in the chosen folder; where there is none, the rule
in ``fk.facts.catalog`` (fluids in order, one per box) gives them. The game is stopped by its pid and
its folder removed afterwards (unless ``--keep`` or ``--folder``).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import factgame  # noqa: E402

LUA = os.path.join(HERE, "lua", "dump_catalog.lua")
BATCH = 30
#: the list fields Lua's JSON writer leaves as ``{}`` when empty
LISTS = {"connectors", "placed_by", "crafting_categories", "resource_categories", "ingredients",
         "products", "boxes", "connections", "notes", "mods", "fuel_categories", "categories"}

NOTES = [
    "at: the connection's point inside the entity (relative to its centre) for the entity facing "
    "N, E, S, W; dir: the side it faces for an entity facing north (it turns with the entity); "
    "the pipe that connects stands one tile from at along that side",
    "pipe-to-ground: max_distance is the prototype's less one (the measured pair span: pairs up "
    "to 10 tiles end to end, 11 does not pair)",
    "water_area: an offshore pump's tile_buildability_rules area that must be water, relative to "
    "its centre for the pump facing north (x0, y0, x1, y1); its own tile must be ground",
    "recipes: the boxes a recipe makes live, in the game's order, where measured (carried); "
    "otherwise catalog.py's recipe rule gives each recipe's live boxes",
]


def lists(node):
    """``{}`` -> ``[]`` in the list fields."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in LISTS and v == {}:
                node[k] = []
            else:
                lists(v)
    elif isinstance(node, list):
        for v in node:
            lists(v)
    return node


def numbers(node):
    """Every number as the game means it (``read_facts.clean``: 0.014000000000000002 -> 0.014,
    an integral float an int, a box edge the shortest decimal of the same single-precision
    value), as the stored catalog wrote them."""
    from read_facts import clean
    if isinstance(node, dict):          # a collision box keeps the game's exact double
        return {k: (v if k == "collision_box" else numbers(v)) for k, v in node.items()}
    if isinstance(node, list):
        return [numbers(v) for v in node]
    return clean(node) if isinstance(node, float) else node


def call(g, mode: str, tag: str | None, lo: int = 0, hi: int = 0):
    """One RCON call of the Lua file in ``mode``; -> (the reply, the answer file's JSON)."""
    code = open(LUA, encoding="utf-8").read()
    for k, v in (("MODE", mode), ("FROM", lo), ("TO", hi)):
        code = code.replace(f"@{k}@", str(v))
    t0 = time.time()
    reply = g.lua(code).strip()
    took = time.time() - t0
    if reply.startswith("Cannot execute command") or "Error" in reply[:40]:
        raise RuntimeError(f"{mode} {lo}-{hi}: {reply[:400]}")
    if took > 4.5:
        raise RuntimeError(f"{mode} {lo}-{hi} took {took:.1f} s: split it further")
    doc = json.loads(g.read_script_output(tag)) if tag else None
    return reply, doc


def read(g, progress=print) -> tuple:
    """-> (catalog dict, fluidboxes dict) read from the planner game ``g``."""
    mods = factgame.mods_of(g)
    count = int(call(g, "count", None)[0])
    if call(g, "prepare", None)[0] != "ok":
        raise RuntimeError("the lab chunks were not generated")
    entities, fluids = [], {}
    for lo in range(1, count + 1, BATCH):
        _, doc = call(g, "entities", "fk/read-catalog-ents.json", lo, lo + BATCH - 1)
        entities += doc["entities"]
        fluids.update(doc["fluids"] if isinstance(doc["fluids"], dict) else {})
        progress(f"entities {min(lo + BATCH - 1, count)}/{count}")
    _, recipes = call(g, "recipes", "fk/read-catalog-recipes.json")
    entities.sort(key=lambda r: r["name"])
    cat = numbers(lists({"version": mods["base"], "entities": entities, "recipes": recipes}))
    fb = lists({"version": mods["base"], "entities": fluids})
    reach = {}
    # 2.0's API said one more than the measured pair span; 2.1.27's says the measured 10
    one_less = tuple(int(v) for v in mods["base"].split(".")[:2]) < (2, 1)
    for name, row in fb["entities"].items():
        if row["type"] != "pipe-to-ground":
            continue
        for box in row["boxes"]:
            for c in box["connections"]:
                if c["type"] == "underground" and c.get("max_distance"):
                    c["max_distance"] -= 1 if one_less else 0
                    reach[name] = c["max_distance"]
    for row in cat["entities"]:
        # the catalog row's reach is the measured one too (the entity's own field says the same
        # as the box's before the one is taken off)
        if row["type"] == "pipe-to-ground" and row["name"] in reach:
            row["max_distance"] = reach[row["name"]]
    return cat, fb, mods


def fluidboxes_doc(fb: dict, mods: dict, old: dict | None) -> dict:
    """The ``fluidboxes.json`` document: the read boxes, and the measured ``recipes`` and
    ``checked`` carried from ``old`` (the file already there)."""
    old = old or {}
    return {
        "version": fb["version"],
        "source": ("read from the game over RCON in a private planner game "
                   f"(tools/read_catalog.py, Factorio {mods['base']}, mods "
                   + ", ".join(sorted(mods)) + "): prototypes.entity[name].fluidbox_prototypes[i]"
                   ".pipe_connections (direction, flow_direction, connection_type, positions per "
                   "entity direction N E S W, max_underground_distance, connection_category), "
                   "fluid_boxes_off_when_no_fluid_recipe, tile_buildability_rules"),
        "notes": NOTES,
        "checked": old.get("checked", "not measured live: the prototype's boxes only"),
        "entities": fb["entities"],
        "recipes": old.get("recipes", {}),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    factgame.options(ap)
    o = ap.parse_args(argv)
    t0 = time.time()
    with factgame.game(o, "catalog") as g:
        cat, fb, mods = read(g)
    old = None
    try:
        with open(factgame.out_path(o, "fluidboxes.json"), encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        pass
    # TEST: C3 a re-read of the base data set keeps every key and recipe the stored files have
    cat_path = factgame.write_json(o, "catalog.json", cat, indent=None)
    fb_path = factgame.write_readable(o, "fluidboxes.json", fluidboxes_doc(fb, mods, old))
    print(f"{cat_path}: {len(cat['entities'])} entities, {len(cat['recipes'])} recipes; {fb_path}: "
          f"{len(fb['entities'])} with fluid boxes ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
