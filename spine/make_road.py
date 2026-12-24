from base import *
PORTS = [(222, 133), (240, 86), (285, 62), (333, 62), (381, 62), (413, 84)]
POLES = [(200, 149), (225, 133), (234, 110), (243, 86), (266, 74), (288, 62), (312, 62), (336, 62), (360, 62), (384, 62),
         (399, 73), (416, 84)]
with open(os.path.join(HERE, "ents", "road.ent"), "w") as f:
    f.write("# written by make_road.py\n" + "".join(f"roboport {x},{y}\n" for x, y in PORTS)
            + "".join(f"big-electric-pole {x},{y}\n" for x, y in POLES)
            + "medium-electric-pole 195,150\n")          # to the oil rib's poles
d, lay = district("road", box=(194, 60, 461, 150))
