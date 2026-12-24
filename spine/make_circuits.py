from base import *
d, lay = district("circuits", pole=WOOD, box=(45, 116, 93, 137), later={"circuits_more": lambda k, c: c[0] < 78})
steel_poles("circuits_more")
