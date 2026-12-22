from base import *
d, lay = district("chain", box=(-32, 25, 141, 152))
part("chain1", d, lay, ["one"], near=9)
part("chain2", d, lay, ["two"], near=9)
part("chain3", d, lay, ["three"], near=9)
