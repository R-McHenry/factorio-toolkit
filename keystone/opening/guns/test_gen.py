"""Writes guns/t_NAME.plan, a test of one way to put turrets by a nest (private-game setup):  python3.12 test_gen.py"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
def fkp(name, cells, mags):
    it = "'[{\"id\":{\"name\":\"firearm-magazine\"},\"items\":{\"in_inventory\":[{\"inventory\":1,\"stack\":0,\"count\":%d}]}}]'" % mags
    out = [f"fkp 3 {name}"] + [f"e {name}/e{i} gun-turret {x},{y} items={it}" for i, (x, y) in enumerate(cells)]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    open(os.path.join(HERE, "out", name + ".fkp"), "w").write("\n".join(out) + "\n")
def block(x0, y0, nx, ny):
    return [(x0 + 2 * i, y0 + 2 * j) for i in range(nx) for j in range(ny)]
# name: (stand, [blocks], mags)
TESTS = {
    "old": ((466, -190), [block(481, -196, 4, 6)], 10),
    "two": ((466, -190), [block(481, -196, 4, 6)], 2),
    "col": ((466, -190), [block(481, -197, 2, 8)], 2),
    "tank": ((486, -191), [block(479, -197, 2, 8)], 4),
    "tank3": ((490, -191), [block(482, -197, 3, 8)], 10),
    "tank4": ((492, -183), [block(485, -197, 3, 8)], 10),
    "wave": ((466, -190), [block(481, -196, 4, 6)], 10),
    "wave2": ((472, -190), [block(481, -196, 3, 6)], 10),
    "tank2": ((483, -191), [block(475, -197, 3, 8)], 4),
}
for name, (stand, blocks, mags) in TESTS.items():
    cells = [c for b in blocks for c in b]
    fkp(name, cells, mags)
    paste = f"  paste out/{name}.fkp @0,0 ghosts"
    waves = 5 if name.startswith("wave") else 1
    lines = ["from start", "on mon repeat 1s when time >= 1s do game --file mon.lua", "[",
             f"  game --file setup_test.lua {stand[0]} {stand[1]}", "  at +10s", *([paste, "  at +20s"] * waves), "  stop", "]", "end +3m"]
    open(os.path.join(HERE, "t_" + name + ".plan"), "w").write("\n".join(lines) + "\n")
