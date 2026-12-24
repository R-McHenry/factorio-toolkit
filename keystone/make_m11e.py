"""M11e: the explosives works (m11e.fk), on h18.json (the base with the rest of M11 standing); one splitter on the plastic's coal belt."""
from base import *
if __name__ == "__main__":
    open(os.path.join(OUT, "m11e_coal.fkp"), "w").write("fkp 3 m11e_coal\ne a splitter 262,-183 W\n")
    district("m11e", box=(150, -200, 290, -140), stands=Stands("h18.json"), keep={(262, -183), (262, -182)}, joins=[(247, -191), (255, -185)], research="all", hands=("inserter", "long-handed-inserter", "fast-inserter"), parts={"m11e": []})
