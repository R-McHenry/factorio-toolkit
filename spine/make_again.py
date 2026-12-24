"""Pieces that stand already, pasted once more with another setting: a button pressed from afar, with its place in the plan.
share: the plastic's first tap on the spine gives the red circuits half and no longer all they can take. While the wells were all the plastic there was, red circuits for blue packs left
the structures none, and every rocket and yellow pack stood still.
rods: the third mall's maker of lightning rods went up before anyone had heard of Fulgora, and a machine takes no recipe that is still unknown: it stood empty when the ship asked."""
from base import *
from make_lantern import ent
PIECES = {"share": ("spine_2", "plastic_172t/s/1", {"output_priority": None}), "rods": ("mall3", "s2/a/m/m", {})}
for name, (file, key, change) in PIECES.items():
    l = read_layout(os.path.join(OUT, file + ".fkp"))
    e = l.entities[key]
    attrs = {k: v for k, v in {**dict(e.attrs), **change}.items() if v is not None}
    x, y = l.xy(e)
    ent(name, [f"{e.name} {x},{y} {'NESW'[l.dir(e) // 4]} " + " ".join(f"{k}={v}" for k, v in attrs.items())])
    got = standing_layout(elaborate(os.path.join(HERE, "again.fk"), params={"which": name}))
    write_layout(got, os.path.join(OUT, name + ".fkp"))
    print(name, [(v.name, got.xy(v), got.dir(v), v.attrs) for v in got.entities.values()], "was", (x, y), l.dir(e), e.attrs)
