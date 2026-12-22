from base import *
d, lay = district("bank", box=(3, 3, 67, 45), gone=["iron1", "copper1", "coal1"])
part("bank1", d, lay, ["row", "end", "p1", "p2", "p3"], near=9)
part("bank2", d, lay, ["p4", "c1", "c2", "stone"], near=9)
part("haul", d, lay, ["haul"], near=9)
