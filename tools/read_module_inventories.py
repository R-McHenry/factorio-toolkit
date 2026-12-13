"""Read from the game which inventory holds each entity's modules (M38), into
``fk/facts/data/module_inventories.json``.

    python tools/read_module_inventories.py [--factorio PATH] [--keep]

Starts a private planner game (``fk.planner.game``) under ``.game/modinv-*``, and in one RCON call
(handlers only in the planner's scenario, none registered here): for every entity prototype with
``module_inventory_size`` > 0 it creates the entity on the ``lab`` surface, takes
``get_module_inventory()`` (its ``index`` is the ``defines.inventory`` value, its length the slot
count), puts one module the entity accepts in its first slot, blueprints the entity, and reads the
blueprint entity's ``items[].items.in_inventory[].inventory``: the number a paste's item request
names. The game is stopped by pid and its folder removed afterwards (unless ``--keep``).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

OUT = os.path.join(ROOT, "fk", "facts", "data", "module_inventories.json")

LUA = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local mods = {}
for n, p in pairs(prototypes.item) do if p.type == 'module' then mods[#mods + 1] = n end end
table.sort(mods)
local inv = game.create_inventory(1)
inv.insert{name = 'blueprint'}
local bp = inv[1]
local out, x = {}, 0
local names = {}
for n, p in pairs(prototypes.entity) do
  if (p.module_inventory_size or 0) > 0 then names[#names + 1] = n end
end
table.sort(names)
for _, n in ipairs(names) do
  local p = prototypes.entity[n]
  local row = {name = n, type = p.type, size = p.module_inventory_size}
  x = x + 20
  local e = s.create_entity{name = n, position = {x, 200}, force = f, raise_built = false}
  if not e then
    row.error = 'not created'
  else
    local mi = e.get_module_inventory()
    if not mi then row.error = 'no module inventory' else
      row.inventory, row.slots = mi.index, #mi
      for _, m in ipairs(mods) do
        if mi.insert{name = m, count = 1} > 0 then row.module = m break end
      end
      bp.clear_blueprint()
      local box = e.bounding_box
      bp.create_blueprint{surface = s, force = f, area = {{box.left_top.x - 0.1, box.left_top.y - 0.1},
                                                          {box.right_bottom.x + 0.1, box.right_bottom.y + 0.1}}}
      local got = {}
      for _, be in ipairs(bp.get_blueprint_entities() or {}) do
        if be.name == n then
          for _, req in ipairs(be.items or {}) do
            for _, at in ipairs((req.items or {}).in_inventory or {}) do
              got[#got + 1] = at.inventory
            end
          end
        end
      end
      row.blueprint_inventory = got
    end
    e.destroy()
  end
  out[#out + 1] = row
end
inv.destroy()
rcon.print(helpers.table_to_json({version = script.active_mods['base'], rows = out}))
"""


def read(factorio=None, keep=False) -> dict:
    from fk.game.server import game_root
    from fk.planner import game as pgame
    os.makedirs(game_root(), exist_ok=True)
    folder = tempfile.mkdtemp(prefix="modinv-", dir=game_root())
    g = None
    try:
        g = pgame.start(folder, factorio=factorio)
        doc = json.loads(g.lua(LUA).strip())
    finally:
        if g is not None:
            g.stop()
        if not keep:
            for _ in range(40):
                shutil.rmtree(folder, ignore_errors=True)
                if not os.path.exists(folder):
                    break
                time.sleep(0.25)
    return doc


def table(doc) -> dict:
    """The facts file: by entity name and by entity type."""
    names, types, odd = {}, {}, []
    for r in doc["rows"]:
        if "inventory" not in r:
            odd.append(r)
            continue
        bpi = sorted(set(r.get("blueprint_inventory") or ()))
        if r.get("module") and bpi != [r["inventory"]]:
            odd.append(r)
        names[r["name"]] = {"type": r["type"], "inventory": r["inventory"], "slots": r["slots"],
                            "blueprint_inventory": bpi[0] if len(bpi) == 1 else None}
        types.setdefault(r["type"], set()).add(r["inventory"])
    if odd:
        raise SystemExit(f"rows the reader cannot settle: {odd}")
    clash = {t: v for t, v in types.items() if len(v) != 1}
    if clash:
        raise SystemExit(f"entity types whose entities name different inventories: {clash}")
    return {
        "version": doc.get("version"),
        "source": "read from the game over RCON in a private planner game "
                  "(tools/read_module_inventories.py): each entity prototype with "
                  "module_inventory_size > 0 created on a surface; inventory is "
                  "get_module_inventory().index (defines.inventory), slots its length; "
                  "blueprint_inventory is items[].items.in_inventory[].inventory of a blueprint "
                  "of the entity holding one module",
        "types": {t: v.pop() for t, v in sorted(types.items())},
        "entities": dict(sorted(names.items())),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--factorio", default=os.environ.get("FK_FACTORIO"))
    ap.add_argument("--keep", action="store_true", help="keep the game's folder")
    ap.add_argument("--out", default=OUT)
    o = ap.parse_args(argv)
    doc = table(read(o.factorio, o.keep))
    with open(o.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
        f.write("\n")
    for t, i in doc["types"].items():
        print(f"{t:20} {i}")
    print(f"wrote {o.out}: {len(doc['entities'])} entities")


if __name__ == "__main__":
    main()
