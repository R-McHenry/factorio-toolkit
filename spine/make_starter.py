from base import *
BOX = (-16, -13, 34, 32)
o, olay = district("ovens", box=BOX, research="none", before=["plant"])
hot = cells(olay, but=("+stands",))        # the starter's poles keep off the ovens
d, lay = district("starter", box=BOX, params={"third": "lab", "makers": 1, "reds": 6, "depth": 1}, research="none", quiet=True, keep=hot)
# the kit's third assembler goes from arm to arm until there are more
part("starter1", d, lay, ["parts", "cable", "circuit", "tools", "kiln", "packs", "l1"])
part("starter_gear", d, lay, ["gear"])
part("starter_lab", d, lay, ["hand"])
part("starter_red", d, lay, ["redhub", "red1"])
part("starter_am1", d, lay, ["maker"])
part("starter_drill", d, lay, ["drill"])
part("starter_belt", d, lay, ["belt"])
d, lay = district("starter", box=BOX, params={"stones": 100}, research="none", keep=hot)
