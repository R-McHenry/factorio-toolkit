"""Gleba's two fields and their lines to the works (make_gleba.py calls `line`). Both stand on natural soil. The wetland between is crossed under ground, or on landfill where a
belt has to come up (out/NAME_fill.lua lays it, as tile ghosts); lab/dryway.py finds where."""
import re
from base import *
from lines import *

SITE = hard("gleba")
WET = {c for c in rect(-200, -470, 60, -185) & SITE}
# wetland the lines may be laid over: beside the towers, and before the works
MAY = {"gleba_yumako": rect(-178, -432, -168, -432) | {(-168, -431), (-169, -431)} | rect(-97, -300, -80, -291), "gleba_jelly": {(-13, -240), (-14, -240), (-19, -240), (-20, -240), (-12, -239), (-13, -239)}
       | rect(-46, -279, -46, -269) | rect(-26, -254, -26, -247) | rect(-55, -300, -50, -283)}
PLOTS = {"gleba_yumako": (-166, -432), "gleba_jelly": (-10, -240)}


def fill(name, lay):
    """out/NAME_fill.lua: landfill, as tile ghosts, under what stands on wetland"""
    cs = sorted(cells(lay.with_entities(remove=[k for k, e in lay.entities.items() if k.startswith("+stands") or e.name == "offshore-pump"])) & WET, key=lambda c: (c[1], c[0]))
    with open(os.path.join(OUT, name + "_fill.lua"), "w", encoding="utf8", newline="\n") as f:
        f.write(f"""-- Landfill under what {name} has on wetland, as tile ghosts, before its paste. First with the word `clear`, minutes before: what grows there is ordered
-- out, for a ghost laid under a tree is not looked at again when the tree is gone. Written by its make script.
local s, n = game.surfaces.gleba, 0
local clear = ARGS and ARGS.words[1] == "clear"
for _, t in ipairs{{{", ".join(f"{{{x}, {y}}}" for x, y in cs)}}} do
  if clear then
    for _, e in pairs(s.find_entities_filtered{{type = {{"tree", "plant", "simple-entity"}}, area = {{{{t[1] - 0.2, t[2] - 0.2}}, {{t[1] + 1.2, t[2] + 1.2}}}}}}) do
      if not e.to_be_deconstructed() and e.order_deconstruction(game.forces.player) then n = n + 1 end
    end
  elseif s.get_tile(t[1], t[2]).name:find("wetland") and s.create_entity{{name = "tile-ghost", inner_name = "landfill", position = {{t[1] + 0.5, t[2] + 0.5}}, force = "player"}} then n = n + 1 end
end
rcon.print(n .. (clear and " plants ordered out" or " landfill ghosts"))
""")
    print(f"  {name}: {len(cs)} cells of landfill {cs[:12]}")


def line(name, keep):
    src = open(os.path.join(HERE, name + ".fk"), encoding="utf8").read()
    ports = [tuple(map(int, p)) for p in re.findall(r"= Port @\((-?\d+), (-?\d+)\)", src)]
    ends = [tuple(map(int, p)) for p in re.findall(r"@\((-?\d+), (-?\d+)", src)]
    xs, ys = [x for x, _ in ends], [y for _, y in ends]
    X, Y = PLOTS[name]
    plots = rect(X - 10, Y - 10, X + 10, Y + 10) - rect(X - 10, Y - 1, X - 1, Y + 1)
    SITES["gleba"] = SITE - MAY[name]

    def edit(d, lay):
        return d, stood(lay, poles(way(lay, (X - 3, Y)), SITE | plots | keep | cells(lay), ports=ports))
    d, lay = district(name, box=(min(xs) - 25, min(ys) - 25, max(xs) + 25, max(ys) + 25), planet="gleba", before=["gleba_yard"], edit=edit, keep=keep | plots, later={name + "_tower": ["f/l/t"]},      # what picks goes in last: it takes the wild trees at once, for seeds, and fruit rots in an hour
                      options=dict(work=3_000_000, obstacles=Obstacles(no_underground=frozenset(SITES["gleba", "wet"]))))
    part(name + "_ports", d, lay, [f"p{i + 1}" for i in range(len(ports))], nets=[])       # first the ports and the poles: their robots lay the ground
    SITES["gleba"] = SITE
    fill(name, lay)
    print("  belt:", len(way(lay, (X - 3, Y))))

