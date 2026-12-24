"""The armoury in the starter: pasted over the red packs' hub, whose chest asks for iron as well from then on."""
from base import *
BOX = (-10, -9, 10, 6)
START = ["plant", "chain", "starter", "iron1", "stone1", "bank", "beltry", "copper1", "coal1", "fe1"]
if __name__ == "__main__":
    # the hub, its maker and its chest stand already, as they are here
    d, lay = district("armoury", box=BOX, before=START, options=dict(cross=Scoped((), nets=(("g", ("*",)), ("r", ("*",))))), over=rect(-4, -2, 2, 0), joins=BOX)
