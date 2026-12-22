"""`fk sim play PLAN ...` with a lighter look: python lab/run.py PLAN [the words of fk sim play] [--every SECONDS between looks, 10]

A play asks at every look (10 s of the game) whether what it pasted still has ghosts, and reads all that stands in the box round every
paste not yet known to be built: with ten thousand pieces 3 s to 7 s a read, two or three a look, and the play goes slower than the clock.
Here the same question is asked of the game directly: only the pieces of the names that are waited for, and of each only where it is and
in what state. The plan, the game and what the play does are the same; `python -m fk sim play` plays it too, slower."""
import os, sys
sys.path.insert(0, "C:/fk")
from types import SimpleNamespace as NS
from fk.game import link, read as gread
from fk.game.reading import GHOST, ORDERED_OUT, STANDING
from fk.planner import play as pplay
from fk.facts.catalog import Catalog

LUA = """local s = game.surfaces[%s] local area = {{%d, %d}, {%d, %d}} local names, o = {}, {}
for n in (%s):gmatch('[^,]+') do if prototypes.entity[n] then names[#names + 1] = n end end
if #names > 0 then
local function put(e, n, st) local p = e.position o[#o + 1] = n .. ',' .. p.x .. ',' .. p.y .. ',' .. e.direction .. ',' .. st end
for _, e in pairs(s.find_entities_filtered{area = area, name = names}) do put(e, e.name, e.to_be_deconstructed() and 2 or 0) end
for _, e in pairs(s.find_entities_filtered{area = area, ghost_name = names}) do put(e, e.ghost_name, 1) end end
helpers.write_file('fk/spine-look.txt', table.concat(o, ';')) rcon.print(#o)"""


CAT = Catalog.load()


def light(game, box, names):
    x0, y0, x1, y1 = box
    game.rcon.lua(LUA % (link.q(game.surface), x0, y0, x1 + 1, y1 + 1, link.q(",".join(sorted(names)))))
    with open(os.path.join(game.script_output, "fk", "spine-look.txt"), encoding="utf-8") as f:
        text = f.read()
    entities, seen = {}, {}
    for i, row in enumerate(text.split(";") if text else ()):
        n, x, y, d, st = row.split(",")
        size = CAT.size(n) if CAT.has_entity(n) else (1, 1)
        entities[i] = NS(name=n, at=tuple(gread.boundary.from_game(float(x), float(y), size, int(d) if size != (1, 1) else None)), dir=int(d))
        seen[i] = NS(state=(STANDING, GHOST, ORDERED_OUT)[int(st)])
    return NS(layout=NS(entities=entities, xy=lambda e: e.at, dir=lambda e: e.dir), seen=seen)


whole, look_of = gread.read, pplay._look_of


def _look_of(game, play_, row):
    names = {n for _, n in play_.pending_built()}
    gread.read = lambda g, box: light(g, box, names)
    try:
        return look_of(game, play_, row)
    finally:
        gread.read = whole


pplay._look_of = _look_of
if __name__ == "__main__":
    from fk import cli
    if "--every" in sys.argv:
        i = sys.argv.index("--every")
        pplay.play.__kwdefaults__["look"] = 60 * int(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    sys.exit(cli.main(["sim", "play", *sys.argv[1:]]))
