"""The Balancer piece in the game (``fkcore.balance``): a template built on a laptop server, its
inputs fed from belts filled beforehand, and what reaches each output counted, per lane.

Three runs a template:

- **one input**: only i0's feed holds plates, on both lanes; each output should get a quarter (an
  N-th) of what goes in;
- **one lane** (a ``mix`` template): only the left lane of i0's feed; each lane of every output
  should get an equal share;
- **half the outputs shut** (throughput-unlimited): every feed full, and outputs N/2 .. N-1 end at
  the piece, so they fill and stop; the open outputs should still run full (15/s each on yellow);
- **the judge's worst pair** (a ``small`` template, not throughput-unlimited): the inputs and
  outputs of the subset pair where ``balance.unlimited`` finds the max-flow shortest, those
  inputs fed and only those outputs open, against the max-flow the judge gives.

No handler and no command is registered: the feeds are filled once by one call, and the game runs
on at speed 8 between reads.

    python tools/balancer_game.py b4.txt b4-mix.txt
"""
from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.laptop_server import LaptopServer  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fkcore", "data",
                    "balancers")
FEED, OUT = 300, 300


def rows_of(path):
    rows, ends = [], {}
    for line in open(path, encoding="utf-8"):
        p = line.split()
        if not p or p[0].startswith("#") or p[0] == "positions":
            continue
        kw = dict(w.split("=", 1) for w in p[4:] if "=" in w)
        rows.append([p[0], float(p[1]), float(p[2]), p[3], kw.get("ug")])
        if "as" in kw:
            ends[kw["as"]] = (float(p[1]), float(p[2]))
    return rows, ends


CLEAR = r"""
game.speed = 1
local n = 0
for _, e in pairs(game.surfaces[1].find_entities_filtered{area={{-400,-60},{400,120}}}) do
  if e.type ~= "character" then e.destroy() n = n + 1 end
end
rcon.print(n)
"""

BUILD = r"""
local s = game.surfaces[1]
local D = {N=defines.direction.north, E=defines.direction.east, S=defines.direction.south, W=defines.direction.west}
local spec = helpers.json_to_table('@SPEC@')
local made = 0
for _, r in ipairs(spec.rows) do
  local t = {name=r[1], position={r[2], r[3]}, direction=D[r[4]], force="player"}
  if r[5] then t.type = (r[5] == "in") and "input" or "output" end
  if s.create_entity(t) then made = made + 1 end
end
local filled = 0
for _, f in ipairs(spec.feeds) do
  for k = 1, spec.feed do
    local b = s.create_entity{name="transport-belt", position={f[1] - k, f[2]}, direction=D.E, force="player"}
    for lane = 1, 2 do
      if f[2 + lane] then
        local line = b.get_transport_line(lane)
        for q = 0, 3 do
          if line.insert_at(0.125 + 0.25 * q, {name="iron-plate", count=1}) then filled = filled + 1 end
        end
      end
    end
  end
end
for _, o in ipairs(spec.outs) do
  for k = 1, spec.out do
    s.create_entity{name="transport-belt", position={o[1] + k, o[2]}, direction=D.E, force="player"}
  end
end
if spec.go then game.speed = 8 end
rcon.print(helpers.table_to_json({made=made, filled=filled, tick=game.tick}))
"""

READ = r"""
local s = game.surfaces[1]
local spec = helpers.json_to_table('@SPEC@')
local out = {}
for _, o in ipairs(spec.ends) do
  local L, R = 0, 0
  for k = 0, spec.out do
    local b = s.find_entities_filtered{position={o[1] + k, o[2]}, type="transport-belt"}[1]
    if b then
      L = L + b.get_transport_line(1).get_item_count()
      R = R + b.get_transport_line(2).get_item_count()
    end
  end
  out[#out + 1] = {L, R}
end
rcon.print(helpers.table_to_json({tick=game.tick, out=out}))
"""


def run(srv, name, feeds_lanes, open_outs, settle=6.0, wait=6.0):
    """(build line, [(left, right)] per output, game seconds): what reached each output between
    two reads, the first ``settle`` seconds after the build (past the first items' trip through),
    the second ``wait`` later; real seconds, the game at speed 8."""
    rows, ends = rows_of(os.path.join(DATA, name))
    n = sum(1 for k in ends if k.startswith("i"))
    feeds = []
    for k, lanes in feeds_lanes.items():
        x, y = ends[f"i{k}"]
        feeds.append([x, y, "L" in lanes, "R" in lanes])
    outs = [list(ends[f"o{k}"]) for k in range(n) if k in open_outs]
    every = [list(ends[f"o{k}"]) for k in range(n)]
    with srv.rcon() as r:
        r.lua(CLEAR)
        # one call a feed, the piece and the outputs with the first, the game started by the last
        made = filled = 0
        for k, f in enumerate(feeds):
            spec = {"rows": rows if k == 0 else [], "feeds": [f], "outs": outs if k == 0 else [],
                    "feed": FEED, "out": OUT, "go": k == len(feeds) - 1}
            got = json.loads(r.lua(BUILD.replace("@SPEC@", json.dumps(spec))))
            made += got["made"]
            filled += got["filled"]
        built = {"made": made, "filled": filled}
        read = READ.replace("@SPEC@", json.dumps({"ends": every, "out": OUT}))
        time.sleep(settle)
        a = json.loads(r.lua(read))
        time.sleep(wait)
        b = json.loads(r.lua(read))
    secs = (b["tick"] - a["tick"]) / 60
    out = [(l2 - l1, r2 - r1) for (l1, r1), (l2, r2) in zip(a["out"], b["out"])]
    return built, out, secs


def main(names):
    with LaptopServer("balancer", scenario="fk-play") as srv:
        for name in names:
            n = int(name[1:].split("-")[0].split(".")[0])
            built, out, secs = run(srv, name, {0: "LR"}, set(range(n)))
            total = sum(a + b for a, b in out)
            print(f"{name}: one input, both lanes ({built['made']} entities, {built['filled']} "
                  f"plates fed), {secs:.1f} s of game: per output "
                  + ", ".join(f"{a + b}" for a, b in out)
                  + f" (shares {', '.join(f'{(a + b) / max(total, 1):.3f}' for a, b in out)})")
            if "mix" in name:
                built, out, secs = run(srv, name, {0: "L"}, set(range(n)))
                total = sum(a + b for a, b in out)
                print(f"{name}: one input, left lane only, {secs:.1f} s: per output L/R "
                      + ", ".join(f"{a}/{b}" for a, b in out)
                      + f" (lane shares {', '.join(f'{a / max(total, 1):.3f}/{b / max(total, 1):.3f}' for a, b in out)})")
            half = set(range(n // 2))
            built, out, secs = run(srv, name, {k: "LR" for k in range(n)}, half)
            rates = [(a + b) / secs for a, b in out]
            print(f"{name}: every input full, outputs {n // 2}..{n - 1} shut, {secs:.1f} s: "
                  "per open output " + ", ".join(f"{rates[k]:.1f}/s" for k in sorted(half))
                  + " (a yellow belt is 15/s)")
            worst = _worst(name, n)
            if worst:
                S, T, flow, want = worst
                built, out, secs = run(srv, name, {k: "LR" for k in S}, set(T))
                got = sum(a + b for a, b in out) / secs
                print(f"{name}: inputs {list(S)} fed, outputs {list(T)} open (the judge's "
                      f"shortest pair: max-flow {flow:.1f} of {want:.1f}/s), {secs:.1f} s: "
                      f"{got:.1f}/s through")


def _worst(name, n):
    """(inputs, outputs, flow, want) of the subset pair with the lowest max-flow, by index, or
    None for a throughput-unlimited template."""
    from fkcore import balance, centres, lanes, literal
    from fkcore.catalog import Catalog
    cat = Catalog.load()
    path = os.path.join(DATA, name)
    es, _size, _o = literal.import_entities(path, "b", cat, None, [])
    names = literal.names_of(path, es, None)
    ins = [names[f"i{k}"] for k in range(n)]
    outs = [names[f"o{k}"] for k in range(n)]
    ok, short = balance.unlimited(lanes.build([centres.entity_in(cat, e, e.node) for e in es], cat),
                                  ins, outs)
    if ok:
        return None
    S, T, flow, want = min(short, key=lambda w: w[2] / w[3])
    return [ins.index(k) for k in S], [outs.index(k) for k in T], flow, want


if __name__ == "__main__":
    main(sys.argv[1:] or ["b4.txt", "b4-mix.txt"])
