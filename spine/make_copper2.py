"""The far copper patch: its three lines to the copper columns with their poles and roboports, then the field, two rows of mines round it."""
from base import *
from lines import *
from make_lantern import ent

FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
BAD = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
PORTS = ports_of("copper2")
BOX = (112, -174, 577, 42)
STEEL = rect(174, 36, 195, 41)            # the steelworks' two ore lines come down there
COAL = rect(374, -166, 413, -139)          # the far coal's drills (make_coal2.py)
SOUTH = rect(334, -118, 540, -60)          # the lines keep to the row of ports, and so do their poles
COVER = beyond(BOX, PORTS + ports_of("iron2") + [(97, 50), (147, 29)])


def trail(stops):
    """the straight way from stop to stop, as lines.way gives a belt's: what the big poles follow here is the row of ports, not the belts"""
    out = []
    for (x0, y0), (x1, y1) in zip(stops, stops[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        out += [((round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)), "", "") for i in range(n)]
    return out


def edit(d, lay):
    """drills with little under them stay out; big poles along the northern line, one at every port, as far as the far iron's poles"""
    d, lay = worked_out(ground=FAR)(d, lay)
    stands = Stands(order()[:order().index("copper2")])
    line = trail([FROM] + PORTS[::-1] + [(232, 24)])
    return d, stood(lay, poles(line, BAD | stands.cells | cells(lay), ports=PORTS) + [(212, 24)])      # the last joins them to the far iron's, or the first port waits for the way round by the field


# mines round the field, two rows of them as in make_guard.py: its own two ports set them again
near = lambda x, y: any(px - 55 <= x < px + 55 and py - 55 <= y < py + 55 for px, py in PORTS)
ring = [(502 + i, -173 + i // 2 % 2 * 2) for i in range(0, 72, 2)] + [(502 + i, -115 - i // 2 % 2 * 2) for i in range(0, 72, 2)] \
    + [(576 - i // 2 % 2 * 2, -172 + i) for i in range(0, 58, 2)] + [(500 + i // 2 % 2 * 2, -170 + i) for i in range(0, 54, 2)]
GAPS = rect(494, -160, 518, -130)          # where the field's lines go out
ent("copper2_mines", [f"land-mine {x},{y}" for x, y in ring if (x, y) not in BAD | GAPS and near(x, y)])
FROM = (533, -139)          # between the rows, where the drills' own poles are
if __name__ == "__main__":
    d, lay = district("copper2", box=BOX, edit=edit, options=dict(work=3_000_000), keep=BAD | COVER | STEEL | COAL | SOUTH, over={(129, 37), (117, 37)}, later={"copper2_join": ["j1/", "j2/"]},
                      but=("partly-connected",))        # two of the balancer's four shares go to the third column, on purpose
    part("copper2_lines", d, lay, [f"p{i}" for i in range(1, 10)] + ["bal"], nets=["a1", "a2", "a3", "a4", "z1", "z2", "z3"])
