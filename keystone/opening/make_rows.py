"""Phase B: the direct-insertion rows and their two ports, against what a play left standing (stands.json)."""
from make_home import *
import rows

ROWS = [(80, [-34, -31, -28, -25, -22, -19, -16, -13, -10, -7, -4], "iron-ore"),
        (37, [-50, -47, -44, -41, -38, -35], "copper-ore")]
MORE = [(73, [-29, -26, -23, -20, -17, -14, -11, -8, -5], "iron-ore", "storage-chest"),
        (30, [-52, -49, -46, -43, -40], "copper-ore", "storage-chest"),
        (23, [-52, -49, -46, -43], "copper-ore", "storage-chest")]
PORTS = [(-18, 93), (-46, 50)]

rows.write(os.path.join(HERE, "ents/rows.ent"), ROWS)
coal = [f"cd{i}: electric-mining-drill {x},56 N resource=coal" for i, x in enumerate((43, 46, 49, 52))]
coal += [f"cb{i}: {c} {x},54" for i, (x, c) in enumerate(zip((43, 46, 49, 52), ("passive-provider-chest",) * 3 + ("storage-chest",)))]
rows.write(os.path.join(HERE, "ents/rows2.ent"), MORE, first=2, extra=coal)
with open(os.path.join(HERE, "ents/rowports.ent"), "w") as f:
    f.write("".join(f"p{i}: roboport {x},{y}\n" for i, (x, y) in enumerate(PORTS)))
open(os.path.join(HERE, "rows.fk"), "w").write('ports = Literal<file="ents/rowports.ent"> @(0, 0)\n' +
                                               'r = Literal<file="ents/rows.ent"> @(0, 0)\n' +
                                               's = Literal<file="ents/rows2.ent"> @(0, 0)\n')
stands = read_reading(os.path.join(HERE, "stands.json"))
gone = set()
for part in ("pits",):
    for l in open(os.path.join(HERE, "out", part + ".fkp")):
        w = l.split()
        if w[:1] == ["e"] and w[2] != "medium-electric-pole":
            gone.add(tuple(int(v) for v in w[3].split(",")[:2]))
lay = stands.layout
gone |= {(-46, 34), (-23, 74), (-14, 75)}
drop = [k for k, e in lay.entities.items() if tuple(lay.xy(e)) in gone]
stands = dataclasses.replace(stands, layout=lay.with_entities(remove=drop))
d = elaborate(os.path.join(HERE, "rows.fk"))
mine = cells(standing_layout(d))
taken = cells(stands.layout)
rocks = set().union(*(set(v) for v in GROUND.rocks.values()))
print("on what stands:", sorted(mine & taken)[:30])
nature = sorted(mine & (rocks | set(GROUND.trees)))
print("on rocks/trees:", nature)
compile_design("rows.fk", {"frame2": [], "rports": ["ports"], "iron1": ["r"], "iron2": ["s"]}, stands=[stands], keep=(), box=(-80, -40, 60, 110))
