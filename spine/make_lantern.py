"""The science platform. Its ground is the hub's starter foundation plus what the paste lays under itself."""
from base import *

HERE_E = os.path.join(HERE, "ents")
def ent(name, lines):
    with open(os.path.join(HERE_E, name + ".ent"), "w", newline="\n") as f:
        f.write("# written by make_lantern.py\n" + "\n".join(lines) + "\n")
def aim(*sizes):
    """a turret's target list: asteroids of these sizes and nothing else. Bullets do nothing to a big one, and a rocket is
    wasted on anything less. (Plain names: the form of the version fk writes.)"""
    names = [f"{s}-{k}-asteroid" for s in sizes for k in ("metallic", "carbonic", "oxide")]
    return " ignore-unprioritised=true priority-list='[" + ",".join(f'"{n}"' for n in names) + "]'"


ent("crush", ["m: crusher 0,-7 N recipe=$recipe", "in: inserter -1,-5 S", "inserter 0,-5 N"])
ent("bench", ["in: inserter -1,4 N", "inserter 0,4 S"])
ent("catch", ["c: asteroid-collector 2,0 E", "o: inserter 0,0 E"])
ent("common", ["c: asteroid-collector 2,0 E", "m: inserter 0,-1 E", "k: inserter 0,1 E"])
ent("kiln", ["electric-furnace 0,6", "in: inserter -1,4 N", "inserter 0,4 S"])
panels = [(-6, -7), (5, -7), (-9, -7), (8, -7), (-6, 6), (-9, 6), (6, 6), (9, 6), (-2, 9), (2, 9)]
poles = ["post: medium-electric-pole -2,-5", "medium-electric-pole 1,-5", "medium-electric-pole -2,4", "medium-electric-pole 1,4",
         "medium-electric-pole 4,0", "medium-electric-pole -5,-1", "medium-electric-pole 5,4", "medium-electric-pole -5,4",
         "medium-electric-pole 4,-5", "medium-electric-pole -5,-5", "medium-electric-pole 0,8"]
ent("lantern", [f"solar-panel {x},{y}" for x, y in panels] + poles)



FLOOR = """-- The floor of %s, laid as foundation ghosts before its paste: ARGS surface=platform-N. Written by its make script.
-- The hub builds no floor that would close a ring round empty space, so the holes are filled; and a collector standing
-- while floor is still laid round it can jam for good, so the floor goes first.
local s, n = game.surfaces[ARGS.kv.surface], 0
for _, r in ipairs{%s} do
  for x = r[1], r[3] do
    for y = r[2], r[4] do
      if s.get_tile(x, y).name == "empty-space" then
        s.create_entity{name = "tile-ghost", inner_name = "space-platform-foundation", position = {x + 0.5, y + 0.5}, force = "player"}
        n = n + 1
      end
    end
  end
end
rcon.print(n .. " floor ghosts")
"""


def floor(name, layout):
    """The floor under the layout and over its undergrounds' spans (none joins across empty space), its holes filled,
    less the cells its collectors and thrusters need empty."""
    c = set(cells(layout) | rect(-5, -5, 4, 4))
    under = {(layout.xy(e), e.name): layout.dir(e) or 0 for e in layout.entities.values() if e.name in ("pipe-to-ground", "underground-belt")}
    for ((x, y), kind), d in under.items():
        for dx, dy in ((1, 0), (0, 1)):
            # a pipe's direction is its open side; a belt's is its flow
            for n in range(1, 11):
                other = under.get(((x + dx * n, y + dy * n), kind))
                if other is not None:
                    pair = (d, other) == ((12, 4) if dx else (0, 8)) if kind == "pipe-to-ground" else d == other and d % 8 == (4 if dx else 0)
                    if pair:
                        c |= {(x + dx * i, y + dy * i) for i in range(n)}
                    break
    xs, ys = [x for x, _ in c], [y for _, y in c]
    box = rect(min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1)
    out, todo = set(), [(min(xs) - 1, min(ys) - 1)]
    while todo:
        x, y = at = todo.pop()
        if at in box and at not in c and at not in out:
            out.add(at)
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    left = set(box) - out
    for e in layout.entities.values():
        if e.name in ("asteroid-collector", "thruster"):
            ex, ey = layout.xy(e)
            left -= {(ex + x, ey + y) for x, y in edge_rule(e.name, layout.dir(e) or 0)[1]}
    c, found = frozenset(left), []
    while left:
        x, y = min(left, key=lambda p: (p[1], p[0]))
        x1 = x
        while (x1 + 1, y) in left:
            x1 += 1
        y1 = y
        while all((i, y1 + 1) in left for i in range(x, x1 + 1)):
            y1 += 1
        found.append((x, y, x1, y1))
        left -= set(rect(x, y, x1, y1))
    with open(os.path.join(OUT, name + "_floor.lua"), "w", newline="\n") as f:
        f.write(FLOOR % (name, ", ".join("{%d, %d, %d, %d}" % r for r in found)))
    return c


def ship(name, box, keep=(), later=None):
    """Compile a platform: its fluids by the router, its wires, and the ground its paste lays under it. `keep`: cells its
    pipes stay off. `later`: {file: how the keys of its pieces start}, pasted by itself when they are made."""
    force(research=HANDS)
    d = elaborate(os.path.join(HERE, name + ".fk"))
    say, base = [f for f in d.findings if not f.warning], standing_layout(d)
    hub = rect(-4, -4, 3, 3)
    for e in base.entities.values():          # they stand on even cells, whatever the file says
        assert e.name != "cargo-bay" or not (base.xy(e)[0] % 2 or base.xy(e)[1] % 2), f"bay at {base.xy(e)}"
    if d.nets:
        x0, y0, x1, y1 = box
        ring = rect(x0 - 12, y0 - 12, x1 + 12, y1 + 12) - rect(*box)
        off = frozenset((ring | hub | set(keep)) - cells(base))
        t = asks(d)
        r = route(d, base, t, options=Options(keep_off=off, effort=Scoped(YELLOW)))
        say += [f for f in judge(d, r.layout, t, routed=r).findings if not f.warning]
        base = r.layout
    w = place_wires(d, base, pole=IRON, keep_off=frozenset(hub))
    say += [f for f in w.findings if not f.warning]
    laid = floor(name, w.layout)
    ground = platform_ground(laid, box=(box[0] - 5, box[1] - 5, box[2] + 5, box[3] + 110), hub=(0, 0))
    say += [f for f in check_ground(w.layout, ground, paste=True) if "asteroid-collector" not in f.msg]
    lay = w.layout
    for file, which in (later or {}).items():
        lay = split(lay, which, os.path.join(OUT, file + ".fkp"))
    write_layout(lay, os.path.join(OUT, name + ".fkp"))
    print(f"{name}: {len(lay.entities)} entities, {len(laid)} floor, {bill(w.layout)}")
    for f in say:
        if f.code != "sushi-end":                 # a chunk belt ends overboard
            print("  ", f.code, f.where, f.msg[:240])


if __name__ == "__main__":
    ship("lantern", box=(-11, -8, 10, 10))
