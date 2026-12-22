from base import *
d, lay = district("oil", pole=WOOD, box=(153, 100, 202, 164), hold=["kept/c"], keep=rect(192, 100, 202, 125))      # the corner no robot reaches yet
# the refineries alone, on the recipe that needs no blue science; oil.fkp over them turns them to the full one
basic = select(lay, d, ["r1", "r2", "r3", "r4"])
basic = basic.with_entities(remove=[k for k, e in basic.entities.items() if e.name != "oil-refinery"])
for k, e in list(basic.entities.items()):
    basic = basic.with_entities(remove=[k], add=[dataclasses.replace(e, attrs=tuple((a, "basic-oil-processing" if a == "recipe" else v) for a, v in e.attrs))])
write_layout(basic, os.path.join(OUT, "oil_basic.fkp"))
