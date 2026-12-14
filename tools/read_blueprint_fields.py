"""Read the blueprint fields each entity type takes (C3), into
``fk/facts/data/blueprint_fields.json``.

    python tools/read_blueprint_fields.py [--dry] [--no-live] [factgame options]

A ``cb.FIELD=`` or ``bp.FIELD=`` setting the entity's type does not have used to go into the
blueprint without a word, and the game drops what it does not know. The circuit step gives such a
setting a check line from this file (``codec.unknown_raw_field``).

Two sources, both the game's own:

- **the API file** the game ships (``doc-html/runtime-api.json`` beside the executable): its
  ``BlueprintEntity`` concept names, per entity type, the fields a blueprint entity takes and the
  concept of its ``control_behavior``, whose parameters are the control behaviour's fields;
- **a live read** in a private planner game (:mod:`tools.factgame`): one entity of each type that
  has a control behaviour is created on a surface of the reader's own (``fk-bpf``, lab tiles, the
  ``lab`` force), every boolean its ``Lua*ControlBehavior`` lets a script write is flipped, and
  the entity is blueprinted: the ``control_behavior`` keys the game writes join the type's fields
  (the API file can lag the game; measured on 2.1.27: a roboport writes ``read_items_mode``,
  0/1/2, which the file has as a boolean, and nothing it lacks). Eight types a call, each call
  well under the 5 s RCON limit; no handler is registered.

The game takes fields it no longer writes (2.1.27: a roboport's legacy ``read_logistics`` still
sets the mode), so a field missing here is a check line, never a refusal.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factgame  # noqa: E402

NAME = "blueprint_fields.json"
FACTORIO = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
#: entity types a live call reads
BATCH = 8


def api_path(exe=None):
    """``doc-html/runtime-api.json`` beside the executable (``bin/x64/factorio.exe``)."""
    exe = exe or os.environ.get("FK_FACTORIO") or FACTORIO
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(exe))), "doc-html",
                        "runtime-api.json")


def from_api(api):
    """-> (version, common fields, {type: {"cb": [field] or None, "bp": [field]}},
    {type: Lua class}, {type: [writable boolean attributes]}) from the runtime API file's JSON."""
    concepts = {c["name"]: c for c in api["concepts"]}
    classes = {c["name"]: c for c in api["classes"]}
    be = concepts["BlueprintEntity"]["type"]
    common = sorted(p["name"] for p in be["parameters"])
    types, lua, bools = {}, {}, {}
    for g in be.get("variant_parameter_groups") or ():
        params = {p["name"]: p["type"] for p in g["parameters"]}
        cbt = params.pop("control_behavior", None)
        cb = None
        if isinstance(cbt, str) and cbt in concepts:
            ty = concepts[cbt]["type"]
            cb = sorted(p["name"] for p in ty.get("parameters") or ()) if isinstance(ty, dict) else []
            cls = "Lua" + cbt.replace("Blueprint", "")
            if cls in classes:
                lua[g["name"]] = cls
                bools[g["name"]] = sorted(
                    a["name"] for a in classes[cls].get("attributes") or ()
                    if a.get("write_type") == "boolean")
        types[g["name"]] = {"cb": cb, "bp": sorted(set(common) | set(params))}
    return api.get("application_version"), common, types, lua, bools


#: Lua: {"surface": ..} makes the reader's surface; {"want": {type: [boolean attribute]}} reads
#: those types. Answers {type: {name, keys}} as JSON.
_LIVE = r"""
local P = helpers.json_to_table(%s)
local s = game.get_surface('fk-bpf')
if not s then
  s = game.create_surface('fk-bpf')
  s.generate_with_lab_tiles = true
  s.request_to_generate_chunks({0, 0}, 12)
  s.force_generate_chunk_requests()
end
local out = {}
local inv = game.create_inventory(1)
inv.insert{name = 'blueprint'}
local bp = inv[1]
for t, attrs in pairs(P.want or {}) do
  local name
  for n, p in pairs(prototypes.get_entity_filtered{{filter = 'type', type = t}}) do
    if p.items_to_place_this and #p.items_to_place_this > 0 then name = n break end
  end
  if name then
    local x, y = (P.slot %% 12) * 24 - 140, math.floor(P.slot / 12) * 24 - 140
    P.slot = P.slot + 1
    local ok, e = pcall(function()
      return s.create_entity{name = name, position = {x, y}, force = 'lab', raise_built = false}
    end)
    if ok and e then
      local cb = e.get_or_create_control_behavior()
      if cb then
        for _, a in pairs(attrs) do pcall(function() cb[a] = not cb[a] end) end
      end
      bp.clear_blueprint()
      bp.create_blueprint{surface = s, force = 'lab', area = {{x - 10, y - 10}, {x + 10, y + 10}}}
      local keys = {}
      for _, b in pairs(bp.get_blueprint_entities() or {}) do
        if b.name == name then
          for k, _ in pairs(b.control_behavior or {}) do keys[#keys + 1] = k end
        end
      end
      e.destroy()
      out[t] = {name = name, keys = keys}
    end
  end
end
inv.destroy()
rcon.print(helpers.table_to_json(out))
"""


def live(g, bools) -> dict:
    """{type: {"name": the entity made, "keys": the control_behavior keys its blueprint has}}."""
    got, order = {}, sorted(bools)
    for i in range(0, len(order), BATCH):
        want = {t: bools[t] for t in order[i:i + BATCH]}
        arg = json.dumps(json.dumps({"want": want, "slot": i}))
        text = g.lua(_LIVE % arg).strip()
        got.update(json.loads(text) if text and text != "[]" else {})
    return got


def build(api, got, no_live=False):
    """-> (the file's dict, {type: keys the API file lacked})."""
    version, common, types, lua, bools = api
    added = {}
    for t, rec in sorted(got.items()):
        new = sorted(set(rec.get("keys") or ()) - set(types[t]["cb"] or ()))
        if new:
            added[t] = new
            types[t]["cb"] = sorted(set(types[t]["cb"] or ()) | set(new))
    doc = {
        "version": version,
        "source": (f"Factorio {version}: doc-html/runtime-api.json (BlueprintEntity's "
                   "variant_parameter_groups and their *BlueprintControlBehavior concepts)"
                   + ("" if no_live else
                      ", and a live read in a private planner game (tools/read_blueprint_fields.py)")),
        "notes": {
            "types": "{entity type: {cb: the control_behavior's fields (null: it has none), "
                     "bp: the blueprint entity's fields}}; a type not here takes only common",
            "live": "{entity type: the control_behavior keys a blueprint of one such entity "
                    "has once every boolean a script may write is flipped}",
            "game_takes_more": "2.1.27: a roboport's legacy read_logistics is still taken on "
                               "a paste (it sets read_items_mode) but never written",
        },
        "common": common,
        "types": {t: types[t] for t in sorted(types)},
        "live": {t: sorted(got[t].get("keys") or ()) for t in sorted(got)},
    }
    return doc, added


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry", action="store_true", help="read and print, write nothing")
    ap.add_argument("--no-live", action="store_true", help="only the game's API file, no game")
    factgame.options(ap)
    o = ap.parse_args(argv)
    with open(api_path(o.factorio), encoding="utf-8") as fh:
        api = from_api(json.load(fh))
    got = {}
    if not o.no_live:
        with factgame.game(o, "bpfields") as g:
            got = live(g, api[4])
    doc, added = build(api, got, o.no_live)
    types = doc["types"]
    print(f"Factorio {doc['version']}: {len(types)} entity types, "
          f"{sum(1 for t in types.values() if t['cb'] is not None)} with a control behaviour")
    if got:
        print(f"live: {len(got)} types blueprinted; keys the API file lacks: "
              + (json.dumps(added) if added else "none"))
    if not o.dry:
        print(f"wrote {factgame.write_json(o, NAME, doc)}")
    return 0


# TEST: C3 the stored file equals a fresh read (structural diff empty)
if __name__ == "__main__":
    raise SystemExit(main())
