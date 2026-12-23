from base import *
E_ = os.path.join(HERE, "ents")
BAND = 18                                # six exchangers a side


def arm(gap, fuel):
    """Two rows of exchangers, back to a heat line two pipes wide, the turbines behind them; north of the
    reactors, whose north face is y -5. `gap` rows of bare heat pipe first."""
    top = -(6 + gap + BAND - 1)
    out = [f"heat-pipe {x},{y} N" for y in range(top, -5) for x in (-1, 0)]
    for y in range(top + 1, top + BAND, 3):
        out += [f"heat-exchanger 1,{y} E", f"heat-exchanger -2,{y} W"]
        out += [f"steam-turbine {x},{y} E" for x in (5, 10)] + [f"steam-turbine {x},{y} W" for x in (-6, -11)]
    out += [f"pipe {x},{top - 1}" for x in (-2, -1, 0, 1)]            # joins the two rows' water at the far end
    mid = top + BAND // 2
    out += [f"substation 14,{mid}", f"substation -14,{mid}"]
    if fuel:
        out += ["fast-inserter -3,-6 N", "fast-inserter 2,-6 N",
                "fast-inserter -5,-6 S", "fast-inserter 4,-6 S", "steel-chest -5,-7", "steel-chest 4,-7"]
    return out


for name, gap, fuel in (("arma", 3, True), ("armb", 10, False)):
    rows = arm(gap, fuel)
    with open(os.path.join(E_, f"nuclear_{name}.ent"), "w") as f:
        f.write("# written by make_nuclear.py\n" + "\n".join(rows).replace("fast-inserter -3", "f1: fast-inserter -3").replace("fast-inserter 2", "f2: fast-inserter 2") + "\n")
# two arms first, 240 MW, and the other two when the ring of lasers is up: the mall makes the parts of all four in some four hours
d, lay = district("nuclear", box=(410, 36, 490, 97), options=dict(cross=Scoped((), nets=(("cells", ("*",)),))), later={"nuclear_b": ["east/", "west/"]})
