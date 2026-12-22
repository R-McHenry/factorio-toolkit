from base import *
d, lay = district("coal1", pole=WOOD, box=(33, 41, 98, 58), keep=rect(57, 42, 98, 58) | rect(23, 31, 49, 44), edit=worked_out(), gone=["bank"])
part("coal1a", d, lay, ["r1/2", "up", "run"], nets=["a", "b", "c"])
