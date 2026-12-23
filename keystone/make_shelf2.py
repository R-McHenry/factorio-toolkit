"""F4's first half: a second row on each near field. They share the first rows' coal chests, and their plates join the same trunks:
iron straight onto the trunk's empty lane, copper from the side."""
from base import *
END = lambda x, y, plate: [f"splitter {x},{y} E filter='{{\"name\":\"{plate}\",\"quality\":\"normal\",\"comparator\":\"=\"}}' output_priority=right", f"transport-belt {x + 1},{y - 1} E"]
FE = [-31 + 3 * i for i in range(10)]; CU = [-55 + 3 * i for i in range(6)]
# coal must ride the lane by the furnaces' hands, the plates the other: so the iron coal leaves its chest westward, the copper's too
ent("shelf2_fe", ["inserter -36,76 S"] + line((-36, 75), (-37, 75), (-37, 72), (-2, 72)) + END(-1, 72, "iron-plate") + line((0, 72), (1, 72), (1, 84)))
ent("shelf2_cu", ["inserter -36,31 N"] + line((-36, 32), (-37, 32), (-37, 34)) + ["underground-belt -37,35 S ug=in", "underground-belt -37,39 S ug=out"]
    + line((-37, 40), (-57, 40), (-57, 37), (-36, 37)) + END(-35, 37, "copper-plate") + line((-34, 37), (-33, 37)))
src = open(os.path.join(HERE, "shelf.fk")).read(); place = src[src.index("# One place on a shelf"):src.index("fe1 = ")]
open(os.path.join(HERE, "shelf2.fk"), "w").write("# written by make_shelf2.py\nimport Drill, Furnace from \"machines.fk\"\n" + place
    + "".join(f"fe{i} = Place<ore=iron-ore, plate=iron-plate> @({x}, 78, rot 2)\n" for i, x in enumerate(FE))
    + "".join(f"cu{i} = Place<ore=copper-ore, plate=copper-plate> @({x}, 31)\n" for i, x in enumerate(CU))
    + 'febelt = Literal<file="ents/shelf2_fe.ent"> @(0, 0)\ncubelt = Literal<file="ents/shelf2_cu.ent"> @(0, 0)\n')
if __name__ == "__main__":
    district("shelf2", box=(-60, 28, 4, 88), stands=Stands("f3.json"), research="logistics", pole="small-electric-pole", parts={
        "shelf2_fe": [f"fe{i}" for i in range(10)] + ["febelt"], "shelf2_cu": [f"cu{i}" for i in range(6)] + ["cubelt"]})
