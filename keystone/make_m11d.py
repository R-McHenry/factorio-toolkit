"""M11d: the floor works (m11d.fk), on h17.json; three splitters on standing belts."""
from base import *
if __name__ == "__main__":
    open(os.path.join(OUT, "m11d_ore.fkp"), "w").write("fkp 3 m11d_ore\ne a splitter 270,-38 S\ne b splitter 273,-51 W\ne c splitter 312,-75 W\n")
    district("m11d", box=(264, -76, 370, 30), stands=Stands("h17.json"), keep={(270, -38), (271, -38), (273, -51), (273, -50), (312, -75), (312, -74)}, research="all", hands=("inserter", "long-handed-inserter", "fast-inserter"), parts={"m11d": []})
