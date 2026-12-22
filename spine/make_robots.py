from base import *
# the cells past the east ends of the engine makers' feed belts, so that nothing runs on into another net
ends = {(x, y) for x in (162, 176, 200) for y in (216, 217, 229, 230)}
d, lay = district("robots", box=(141, 212, 214, 235), hold=["kept2/c"], keep=ends)
