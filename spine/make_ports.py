from base import *
d, lay = district("ports", pole=WOOD, box=(135, 146, 187, 187))
part("port1", d, lay, ["east1"], near=9)
part("port2", d, lay, ["east2"], near=20)
