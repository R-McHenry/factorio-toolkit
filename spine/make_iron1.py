from base import *
d, lay = district("iron1", box=(-39, 33, 51, 88), edit=worked_out())
part("iron1a", d, lay, ["r1/3", "r1/4", "up1", "run1"], nets=["a1", "b1", "c1"])
part("iron1b", d, lay, ["r1"])
