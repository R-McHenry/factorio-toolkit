"""The far copper patch: its three lines to the copper columns with their poles and roboports, then the field, two rows of mines round it."""
from base import *
from lines import *
from make_lantern import ent

FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
BAD = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs)
PORTS = ports_of("copper2")
BOX = (112, -174, 577, 42)
STEEL = rect(174, 36, 195, 41)            # the steelworks' two ore lines come down there
COVER = beyond(BOX, PORTS + ports_of("iron2") + [(97, 50), (147, 29)])


def edit(d, lay):
    """drills with little under them stay out; big poles along the northern line, one at every port, as far as the far iron's poles"""
    d, lay = worked_out(ground=FAR)(d, lay)
    stands = Stands(order()[:order().index("copper2")])
    line = way(lay, FROM)

    line = line[:next(i for i, (c, _, _) in enumerate(line) if c[1] >= 15 and c[0] <= 230)]
    return d, stood(lay, poles(line, BAD | stands.cells | cells(lay), ports=PORTS) + [(212, 24)])      # the last joins them to the far iron's, or the first port waits for the way round by the field


# mines round the field, two rows of them as in make_guard.py: its own two ports set them again
near = lambda x, y: any(px - 55 <= x < px + 55 and py - 55 <= y < py + 55 for px, py in PORTS)
ring = [(502 + i, -173 + i // 2 % 2 * 2) for i in range(0, 72, 2)] + [(502 + i, -115 - i // 2 % 2 * 2) for i in range(0, 72, 2)] \
    + [(576 - i // 2 % 2 * 2, -172 + i) for i in range(0, 58, 2)] + [(500 + i // 2 % 2 * 2, -170 + i) for i in range(0, 54, 2)]
GAPS = rect(496, -160, 510, -130)          # where the field's lines go out
ent("copper2_mines", [f"land-mine {x},{y}" for x, y in ring if (x, y) not in BAD | GAPS and near(x, y)])
FROM = (517, -149)
if __name__ == "__main__":
    d, lay = district("copper2", box=BOX, edit=edit, options=dict(work=3_000_000), keep=BAD | COVER | STEEL, over={(129, 37), (117, 37)}, later={"copper2_join": ["j1/", "j2/"]})
    part("copper2_lines", d, lay, [f"p{i}" for i in range(1, 10)], nets=["a", "b", "c"])
