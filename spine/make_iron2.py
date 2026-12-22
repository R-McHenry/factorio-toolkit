"""The far iron patch: its lines to the ore trunk with their poles and roboports, then the field."""
from base import *
from lines import *


def edit(d, lay):
    """drills with little under them stay out; big poles along the northern line, from port to port"""
    d, lay = worked_out()(d, lay)
    stands = Stands(order()[:order().index("iron2")])
    line = way(lay, (273, -64)) + way(lay, (159, 31))
    bad = HARD | stands.cells | cells(lay)
    # the last three: power for the second and the third port from the side of the port before, whose robots reach it; the long way round stands only
    # when both have theirs
    return d, stood(lay, poles(line, bad) + [(193, 13), (213, -7), (229, -20)])


BOX = (60, -72, 312, 40)
PORTS = ports_of("iron2") + [(97, 50), (47, 28), (147, 29)]
d, lay = district("iron2", box=BOX, edit=edit, keep=rect(108, 31, 150, 42) | beyond(BOX, PORTS), over={(105, 38), (87, 38)}, later={"iron2_join": ["j1/", "j2/"]})
part("iron2_lines", d, lay, ["bal", "p1", "p2", "p3", "p4"], nets=[n for n in d.nets if n[0] in "az"])       # its roboports show the ground the field stands on
