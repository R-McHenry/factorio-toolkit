"""ug_facing: how the game pairs underground belts on one line, against fkcore.connect's judge.

    python tools/ug_facing.py [--show]

Each case is a few underground ends on one column (x = 0, y up to 6 tiles apart). On a laptop
test server (``tools/laptop_server.py``) the case is built four ways: ``surface.create_entity`` in
the listed order, the same in reverse order, the outermost ends first (what stands between them
last), and as a blueprint pasted as ghosts and revived. Each
time the game's pairs are read (``underground_belt_neighbour``) and every end whose type or
direction the game changed is named (turned round).

The judge (``connect.graph``) must agree:

- no ``ug-facing`` / ``ug-order`` line: every build gives the judge's pairs and turns nothing;
- ``ug-facing``: every build turns an end round;
- ``ug-order``: some build turns an end round, and the listed order (what stands between built
  first) gives the judge's pairs.

Measured on 2.0.77 (4.0.34): the rule is ``connect._pair_undergrounds``'s. Each end looks along
its tunnel side (ahead of an entrance, behind an exit) up to its reach, and the first end of the
same name on that axis decides: one whose tunnel faces back links, anything else stops it. Two
entrances that link (or two exits) are made a pair by turning the one built second round. Ends at
right angles and other tiers are passed.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fkcore import centres, fkp  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from fkcore.connect import graph  # noqa: E402
from tools.laptop_server import LaptopServer  # noqa: E402

LUA = r"""
local s = game.surfaces[1]
local D = {N=defines.direction.north, E=defines.direction.east, S=defines.direction.south,
           W=defines.direction.west}
local R = {} for k, v in pairs(D) do R[v] = k end
local AREA = {{-20, -20}, {20, 20}}
local function clear()
  for _, e in pairs(s.find_entities_filtered{area=AREA}) do
    if e.type ~= "character" then e.destroy() end
  end
end
local function read()
  local out = {}
  for _, e in pairs(s.find_entities_filtered{area=AREA, type="underground-belt"}) do
    local nb = e.underground_belt_neighbour
    out[#out + 1] = {x=math.floor(e.position.x), y=math.floor(e.position.y), name=e.name,
      ug=e.belt_to_ground_type, dir=R[e.direction],
      nb=nb and {math.floor(nb.position.x), math.floor(nb.position.y)} or false}
  end
  return out
end
local function at(u) return {(u.x or 0) + 0.5, u.y + 0.5} end
local function build(spec, how)
  clear()
  if how == "bp" then
    local inv = game.create_inventory(1)
    inv[1].set_stack{name="blueprint"}
    local ents = {}
    -- two pinned walls far off keep the paste from re-centring the case
    for i, u in ipairs(spec) do
      ents[#ents + 1] = {entity_number=i, name=u.name, position=at(u), direction=D[u.dir], type=u.ug}
    end
    ents[#ents + 1] = {entity_number=#ents + 1, name="wooden-chest", position={10.5, 10.5}}
    ents[#ents + 1] = {entity_number=#ents + 1, name="wooden-chest", position={-9.5, -9.5}}
    inv[1].set_blueprint_entities(ents)
    inv[1].build_blueprint{surface=s, force="player", position={0.5, 0.5},
                           build_mode=defines.build_mode.forced}
    for _, g in pairs(s.find_entities_filtered{area=AREA, name="entity-ghost"}) do g.revive() end
    inv.destroy()
  else
    local order = {}
    for i = 1, #spec do order[i] = spec[i] end
    if how == "reverse" then
      for i = 1, #spec do order[i] = spec[#spec + 1 - i] end
    elseif how == "outer" then
      -- the ends furthest from the middle first: what stands between them comes last
      local lo, hi = math.huge, -math.huge
      for _, u in ipairs(spec) do lo = math.min(lo, u.y) hi = math.max(hi, u.y) end
      local mid = (lo + hi) / 2
      table.sort(order, function(a, b) return math.abs(a.y - mid) > math.abs(b.y - mid) end)
    end
    for _, u in ipairs(order) do
      s.create_entity{name=u.name, position=at(u), direction=D[u.dir], type=u.ug, force="player"}
    end
  end
  return read()
end
"""

U, F = "underground-belt", "fast-underground-belt"

#: name -> [(y, ug, dir[, name])], built in this order (x = 0)
CASES = {
    "pair": [(0, "in", "N"), (-3, "out", "N")],
    "two entrances facing": [(0, "in", "N"), (-3, "in", "S")],
    "two entrances facing, 5 apart": [(0, "in", "N"), (-5, "in", "S")],
    "two entrances facing, 6 apart (beyond reach)": [(0, "in", "N"), (-6, "in", "S")],
    "two exits, tunnels meeting": [(0, "out", "S"), (-3, "out", "N")],
    "back to back, tunnels toward each other": [(0, "in", "N"), (-1, "in", "S")],
    "back to back, tunnels away (entrances)": [(0, "in", "S"), (-1, "in", "N")],
    "back to back, tunnels away (exits)": [(0, "out", "N"), (-1, "out", "S")],
    "an exit facing away stops an entrance": [(0, "in", "N"), (-2, "out", "S"), (-4, "out", "N")],
    "an entrance facing back takes an entrance": [(0, "in", "N"), (-2, "in", "S"), (-4, "out", "N")],
    "an end at right angles is passed": [(0, "in", "N"), (-2, "in", "E"), (-4, "out", "N")],
    "another tier is passed": [(0, "in", "N"), (-2, "in", "S", F), (-4, "out", "N")],
    "chained tunnels": [(-2, "out", "N"), (-3, "in", "N"), (0, "in", "N"), (-5, "out", "N")],
    "head to head, exits between": [(-2, "out", "N"), (-3, "out", "S"), (0, "in", "N"), (-5, "in", "S")],
    "tail to tail, entrances between": [(-1, "in", "S"), (-2, "in", "N"), (0, "out", "S"), (-3, "out", "N")],
    "a pair with an entrance facing back beyond its exit": [(0, "in", "N"), (-3, "out", "N"), (-5, "in", "S")],
}

CAT = Catalog.load()


def _spec(rows):
    return [{"y": y, "ug": {"in": "input", "out": "output"}[ug], "dir": d,
             "name": (rest[0] if rest else U)} for y, ug, d, *rest in rows]


def _judge(rows):
    lines = []
    for i, (y, ug, d, *rest) in enumerate(rows):
        lines.append(f"e u/{i} {rest[0] if rest else U} 0,{y} {d} ug={ug}")
    # the judge is the router's side: it takes the layout by game centres (centres.enter)
    g = graph(centres.enter(fkp.loads("fkp 2 factory t\n" + "\n".join(lines)), CAT), CAT)
    key_y = {f"u/{i}": row[0] for i, row in enumerate(rows)}
    pairs = {frozenset((key_y[a], key_y[b])) for a, b in g.pairs.items()}
    return pairs, bool(g.facing), bool(g.order)


def _read(rows, got):
    want = {(row[0], row[3] if len(row) > 3 else U): row for row in rows}
    pairs, turned = set(), []
    for e in got:
        y = e["y"]
        if e["nb"]:
            pairs.add(frozenset((y, e["nb"][1])))
        row = want[(y, e["name"])]
        if ({"input": "in", "output": "out"}[e["ug"]], e["dir"]) != (row[1], row[2]):
            turned.append(y)
    return pairs, sorted(turned)


def main(show=False):
    bad = 0
    with LaptopServer("ugfacing", scenario="fk-play") as srv:
        with srv.rcon() as r:
            for name, rows in CASES.items():
                spec = json.dumps(_spec(rows))
                builds = {}
                for how in ("listed", "reverse", "outer", "bp"):
                    got = json.loads(r.lua(LUA + f"rcon.print(helpers.table_to_json("
                                                 f"build(helpers.json_to_table('{spec}'), '{how}')))"))
                    builds[how] = _read(rows, got)
                pairs, facing, order = _judge(rows)
                turns = [how for how, (_p, t) in builds.items() if t]
                if facing:
                    ok, verdict = len(turns) == len(builds), "ug-facing"
                elif order:
                    ok, verdict = bool(turns) and builds["listed"] == (pairs, []), "ug-order"
                else:
                    ok, verdict = all(b == (pairs, []) for b in builds.values()), "clean"
                bad += not ok
                print(f"{'ok ' if ok else 'BAD'} {name}: judge {verdict}"
                      + (f", turned in {', '.join(turns)}" if turns else ""))
                if show or not ok:
                    print(f"      judge pairs {sorted(tuple(sorted(p)) for p in pairs)}")
                    for how, (p, t) in builds.items():
                        print(f"      {how:8} pairs {sorted(tuple(sorted(x)) for x in p)} turned {t}")
    print(f"{len(CASES) - bad} of {len(CASES)} cases agree")
    return bad


if __name__ == "__main__":
    raise SystemExit(1 if main("--show" in sys.argv) else 0)
