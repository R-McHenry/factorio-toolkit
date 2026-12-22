from base import *
d, lay = district("copper1", box=(-58, 22, 51, 40), edit=worked_out())
part("copper1a", d, lay, ["r2", "down", "run"], nets=["a", "b", "c"])
