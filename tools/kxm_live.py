"""kxm_live: the live check of games/lab-kxm (a k -> m sushi net) on the lab surface (3.1: was lab_kxm).

After ``fk build games/lab-kxm/lab.build.py`` and ``fk apply games/lab-kxm`` have pasted the plot
(``fk diff games/lab-kxm`` says OK n/n), this
gives the plot what bare ground lacks (stand-ins, god mode) and watches the net work:

- power: an electric energy interface beside one of the design's poles (the lab surface has no
  generator; the lab bench measures the same way);
- the gear chest (a requester chest with no logistic network) is stocked once, by hand;
- every ``--every`` seconds, a snapshot of the plot: what each consumer chest holds. Done when
  every consumer holds every driver's item, or after ``--seconds``.

Run on the game host from a deployed v5 dir:  python3 tools/kxm_live.py [--seconds 120]
Every game call is one RCON command with a 5 s timeout; nothing registers a handler or a
command (fkcore.link refuses that Lua); everything happens inside the plot, on the lab surface,
for the lab force. ``--say`` only prints a chat line ("[fk5 router] ...").
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fkcore import cells, compose, fkp, link, scene  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from fkcore.elaborate import elaborate_file  # noqa: E402

GAME = os.path.join(os.path.dirname(HERE), "games", "lab-kxm")
SURF, FORCE = "lab", "lab"
TAG = "[fk5 router]"
EEI = "electric-energy-interface"


def say(r, text):
    print(text, flush=True)
    r.lua(link.lua_say(f"{TAG} {text}"))


def design(cat):
    lay = fkp.load(os.path.join(GAME, "kxm.fkp"))
    surf = fkp.load(os.path.join(GAME, "lab.fkp"))
    s = compose.compose(surf, {"kxm": lay}, cat)
    flat = elaborate_file(os.path.join(GAME, "kxm.fk"), cat, layout=lay)
    return s, surf.plots["kxm"], flat


def eei_spot(s, plot, cat):
    """The origin cell of a 2x2 energy interface inside the plot, free in the design, within a
    pole's supply area (its middle within the supply distance of the pole's: doubled integers)."""
    box = plot.box()
    poles = sorted((e for e in s.entities.values() if cat.kind(e.name) == "electric-pole"),
                   key=lambda e: (e.y, e.x))                   # scan: compose.Placed's cell
    for p in poles:
        reach = cat.pole_supply(p.name)
        px, py, pd = p.x, p.y, p.dir                           # scan: compose.Placed's cell
        p2 = cells.centre2((px, py), cat.size(p.name), pd)
        for dx in (1, -2, 2, -3):
            for dy in (-1, 1, -2, 0):
                spot = (px + dx + 1, py + dy + 1)
                tiles = cat.cells(EEI, spot)
                e2 = cells.centre2(spot, cat.size(EEI))
                inside = all(cells.in_box(box, t) for t in tiles)
                near = abs(e2[0] - p2[0]) <= 2 * reach and abs(e2[1] - p2[1]) <= 2 * reach
                if inside and near and not tiles & set(s.tiles):
                    return spot
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=120.0)
    ap.add_argument("--every", type=float, default=10.0)
    ap.add_argument("--stock", type=int, default=200)
    ap.add_argument("--say", default=None, help="only print this line in chat")
    a = ap.parse_args(argv)
    cat = Catalog.load()
    with link.Rcon() as r:
        if a.say:
            say(r, a.say)
            return 0
        s, plot, flat = design(cat)
        net = flat.nets["mix"]
        prefix = f"{SURF}:kxm/"
        sinks = {prefix + k: s.entities[prefix + k] for k, _i in net.consumers}
        src = {k: i for k, i in net.drivers}
        chest = next(s.entities[prefix + k] for k in src if s.entities[prefix + k].name ==
                     "requester-chest")
        spot = eei_spot(s, plot, cat)
        area = plot.box()
        say(r, f"kxm: powering the plot (an energy interface at {spot[0]},{spot[1]}), stocking "
               f"the gear chest; watching {', '.join(k.split('/')[1] for k in sinks)} for "
               f"{', '.join(sorted(set(src.values())))}")
        ex, ey = cat.centre_of(EEI, spot)
        cx, cy = cat.centre_of(chest.name, (chest.x, chest.y), chest.dir)  # scan: Placed's cell
        r.lua(f"""
local s = game.get_surface('{SURF}')
local ei = s.create_entity{{name = '{EEI}', position = {{{ex}, {ey}}}, force = '{FORCE}'}}
ei.power_production = 2000000
ei.electric_buffer_size = 2000000
local c = s.find_entity('requester-chest', {{{cx}, {cy}}})
rcon.print(c and c.insert{{name = 'iron-gear-wheel', count = {a.stock}}} or -1)""")
        t0, rows, done = time.time(), [], False
        want = set(src.values())
        while not done and time.time() - t0 < a.seconds:
            time.sleep(a.every)
            cap = link.snapshot(r, SURF, area, "kxm-measure")
            held = {}
            for t in cap["things"]:
                at = scene.cell_of_thing(cat, t["n"], t["x"], t["y"], t.get("d"))
                for key, e in sinks.items():
                    if t["n"] == e.name and at == (e.x, e.y):          # scan: Placed's cell
                        held[key.split("/")[1]] = t.get("it") or {}
            rows.append({"tick": cap["tick"], "s": round(time.time() - t0),   # scan: seconds
                         "held": held})
            print(json.dumps(rows[-1]), flush=True)
            done = len(held) == len(sinks) and all(want <= set(h) for h in held.values())
        last = rows[-1]["held"] if rows else {}
        text = "; ".join(f"{k}: " + ", ".join(f"{n} {c}" for n, c in sorted(v.items()))
                         for k, v in sorted(last.items()))
        say(r, f"kxm after {rows[-1]['s'] if rows else 0} s: "
               + ("every consumer holds every driver's item" if done else "NOT every item in "
                  "every consumer") + f" ({text})")
    os.makedirs(os.path.join(GAME, "out"), exist_ok=True)
    with open(os.path.join(GAME, "out", "lab_kxm.json"), "w") as fh:
        json.dump({"done": done, "rows": rows, "eei": spot}, fh, indent=1)
    return 0 if done else 1


if __name__ == "__main__":
    raise SystemExit(main())
