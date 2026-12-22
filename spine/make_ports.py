from base import *
d, lay = district("ports", pole=IRON, box=(41, 146, 187, 283))
for n, who, near in ((1, "east1", 9), (2, "east2", 20), (3, "south1", 20), (4, "south2", 18)):
    part(f"port{n}", d, lay, [who], near=near)
