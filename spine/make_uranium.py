from base import *
with open(os.path.join(HERE, "ents", "uranium.ent"), "w") as f:
    f.write("# written by make_uranium.py: the ore belt (row 93), the centrifuges between it and what they make (row 87),\n"
            "# the cell maker above, the chests for the uranium-238 that is over\n")
    out = [f"transport-belt 419,{y} N" for y in range(104, 93, -1)] + ["transport-belt 420,104 W"]
    out += ["transport-belt 419,93 E"] + [f"transport-belt {x},93 E" for x in range(420, 432)]
    for i, x in enumerate((421, 424, 427, 430)):
        out += [f"centrifuge {x},90 recipe=uranium-processing", f"h{i}: inserter {x},92 S", f"inserter {x},88 S"]
    out += [f"transport-belt {x},87 W" for x in range(431, 414, -1)]
    out += [f"transport-belt 414,{y} S" for y in range(87, 99)]
    for y in range(89, 99):
        out += [f"inserter 413,{y} E", f"steel-chest 412,{y}"]
    out += ["a: assembling-machine-2 420,84 recipe=uranium-fuel-cell", "u5: inserter 419,86 S", "u8: inserter 421,86 S",
            "inserter 418,84 W", "inserter 422,84 W", "passive-provider-chest 423,84"]
    f.write("\n".join(out) + "\n")
d, lay = district("uranium", box=(406, 82, 443, 108))
