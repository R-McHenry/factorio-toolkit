"""The far iron patch: its lines to the ore trunk with their poles and roboports, then the field."""
from base import *
from lines import *


def edit(d, lay):
    """drills with little under them stay out; big poles along the northern line, from port to port"""
    d, lay = worked_out()(d, lay)
    stands = Stands(order()[:order().index("iron2")])
    line = way(lay, (273, -64)) + way(lay, (159, 31))
    return d, stood(lay, poles(line, HARD | stands.cells | cells(lay)) + [(193, 13)])      # the last: the second port's power, from where the first port's robots reach


d, lay = district("iron2", box=(60, -72, 312, 40), edit=edit, keep=rect(108, 31, 150, 42), over={(105, 38), (87, 38)}, later={"iron2_join": ["j1/", "j2/"]})
part("iron2_lines", d, lay, ["bal", "p1", "p2", "p3", "p4"], nets=[n for n in d.nets if n[0] in "az"])       # its roboports show the ground the field stands on
