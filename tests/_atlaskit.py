"""A tiny base for the atlas's tests: one design compiled twice with other parameters, a record of
both pastes and of a piece since replaced, a play of two minutes, a reading, a terrain file."""
import json
import os

from fk import api
from fk.atlas.bundle import Bundle
from fk.atlas.inputs import sort

SRC = '''
param item = iron-plate
param far = 8
import Chest from "machines.fk"
module Src<item> box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port take: out $item @cells (0, 0)
}
module Dst<item> box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port fill: in $item @cells (0, 0)
}
a = Src<item=$item> @(0, 0)
b = Dst<item=$item> @($far, 0)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
'''
#: two drills on one chest
MINE = '''
import Chest, Drill from "machines.fk"
d1 = Drill<item=iron-ore> @(0, 0)
d2 = Drill<item=iron-ore> @(6, 0)
b = Chest @(14, -4)
net ore: d1.out, d2.out -> b.fill rate=0.9/s
'''
PLACES = {"one": (0, 0), "two": (0, 10)}


def compile_to(folder, name, params=None, source="cell.fk", research="none"):
    """``out/NAME.fkp`` of the folder's source, as a make script writes it. Returns its path."""
    api.force(research=research)
    d = api.elaborate(os.path.join(folder, source), params)
    r = api.route(d, api.standing_layout(d), api.asks(d))
    path = os.path.join(folder, "out", f"{name}.fkp")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    api.write_layout(r.layout, path)
    return path


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def lines(path, rows):
    return write(path, "".join(json.dumps(r) + "\n" for r in rows))


def pieces(path, place):
    lay = api.read_layout(path)
    at = {k: lay.xy(e) for k, e in lay.entities.items()}
    return [(k, e.name, at[k][0] + place[0], at[k][1] + place[1], dict(e.attrs).get("net"))
            for k, e in lay.entities.items()]


def base(folder):
    """The folder of it: ``cell.fk``, ``out/one.fkp`` and ``out/two.fkp``, and ``game``, a game
    folder where both are pasted. A wall stood where ``two`` has its first chest."""
    write(os.path.join(folder, "cell.fk"), SRC)
    compile_to(folder, "one")
    compile_to(folder, "two", {"item": "copper-plate", "far": 6})
    record, play = [], []
    record.append({"by": "wall", "cell": [0, 10], "key": "w", "name": "stone-wall", "net": None,
                   "surface": "nauvis", "tick": 5})
    for n, (name, at) in enumerate(PLACES.items()):
        tick = 100 * (n + 1)
        rows = pieces(os.path.join(folder, "out", f"{name}.fkp"), at)
        record += [{"by": name, "cell": [x, y], "key": k, "name": what, "net": net,
                    "surface": "nauvis", "tick": tick} for k, what, x, y, net in rows]
        play.append({"row": "action", "n": n, "line": n + 3, "name": name, "started": tick,
                     "done": tick, "built": tick + 60,
                     "words": f"paste out/{name}.fkp @{at[0]},{at[1]} ghosts",
                     "changed": {"call": "paste", "by": name, "tick": tick, "bill": [], "lines": [],
                                 "ordered": [], "removed": [],
                                 "pasted": [[[x, y], what, k] for k, what, x, y, _n in rows]}})
    game = os.path.join(folder, "game")
    lines(os.path.join(game, "record.jsonl"), record)
    for tick in (3600, 7200):
        play.append({"row": "interval", "tick": tick, "made": {"iron-plate": tick // 60},
                     "used": {}, "stands": {"iron-chest": 4}, "ghosts": {}, "stock": {},
                     "robots": [0, 1], "logistic": [0, 0], "research": ["", 0, ["automation"]],
                     "alerts": {"no-power": {"lab": 2}}, "pollution": 1.5, "evolution": 0,
                     "power": {"0": {"made": 10, "used": 8, "met": 0.5}}})
    lines(os.path.join(game, "plays", "p.jsonl"), [*play, {"row": "end", "tick": 7200}])
    return folder


def made(folder, *paths, out="b", **kw):
    """The bundle of ``paths``, every block judged, closed."""
    b = Bundle(os.path.join(folder, out), sort([os.path.join(folder, p) for p in paths]), workers=2,
               **kw)
    try:
        b.refresh()
        assert b.wait(120), "blocks still wait"
    finally:
        b.close()
    return b


def doc(folder, *names, out="b"):
    with open(os.path.join(folder, out, *names), encoding="utf-8") as f:
        return json.load(f)
