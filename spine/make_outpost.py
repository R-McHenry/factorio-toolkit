"""Stands beyond the ring, each with a roboport of its own, eight lasers round it and mines round those; and the ground a nest took, sown with mines from there: they kill what sits on it,
and where they lie nothing settles again. East: a nest sixty cells out, where no gun was near, sent raids that took the two pickets before it down every few minutes, and four robots
went with each turret they put back, two hundred and fifty in a quarter of an hour. Far: a nest right under the far field's south side, where the ring has mines and no lasers.
A big worm shoots thirty-eight cells, lasers twenty-four: a stand keeps forty from the nearest, and what lies past its port's reach falls to the next port."""
from base import *
from make_lantern import ent
from lines import stood
LASERS = [(-5, -5), (0, -6), (5, -5), (7, 0), (3, 6), (-1, 6), (-5, 5), (-6, 0)]
RING = [(x, y) for y in range(-12, 13, 2) for x in range(-12, 13, 2) if 90 <= x * x + y * y <= 130 and (x, abs(y)) not in ((2, 10), (4, 10), (4, 8), (2, 8))]
WORMS = [(301, 144), (311, 146)]            # what the first round left: a mine wakes for what is within two and a half cells of it
SOWN = {"sown": [(x, y) for y in range(119, 144, 4) for x in range(292, 324, 4)],
        "sown_far": [(x, y) for y in range(-14, 14, 4) for x in range(526, 560, 4)],
        "sown_under": [(x, y) for y in range(18, 47, 4) for x in range(540, 578, 4)],
        "sown_edge": [(337, y) for y in (125, 127, 129, 153, 155, 157)] + [(x, y) for y in (132, 134, 136, 147, 149, 151) for x in (332, 334)],
        "sown_east": [(x, y) for y in range(123, 160, 3) for x in range(328, 367, 3)],
        "sown_reach": sorted({(x, y) for y in range(147, 160, 4) for x in range(292, 324, 4)} | {(x + a, y + b) for x, y in WORMS for a in range(-4, 5, 2) for b in range(-4, 5, 2) if 7 < a * a + b * b < 21})}
STANDS = {"outpost": ((282, 88), (286, 60, 290, 64)),          # at, the standing pole it hangs on. East of the plastic works' ground and the southern copper's belts
          "outpost_far": ((524, -40), (526, -60, 532, -55)),
          "outpost_coal": ((360, -158), (366, -128, 370, -124), 9)}          # the coal's west end, where the ring has nothing; its pole on the south side
if __name__ == "__main__":
    ent("outpost", ["roboport 0,0", "substation 3,0"] + [f"laser-turret {x},{y}" for x, y in LASERS] + [f"land-mine {x},{y}" for x, y in RING])
    ent("outpost_reach", ["roboport 0,0", "substation 3,-2"])
    ent("outpost_under", ["roboport 0,0", "substation -3,-4", "substation -7,-16"])
    ent("outpost_east", ["roboport 0,0", "substation -3,-1", "substation -14,-1", "substation -27,-1"])
    for f in files("outpost"):
        os.remove(f)                     # its own last ones are nobody else's stand
    for name, ((x, y), joins, *south) in STANDS.items():
        district(name, box=(x - 12, y - 12, x + 13, y + 12), joins=joins, edit=lambda d, lay: (d, stood(lay, [(x + 3, y + (south or [-9])[0])])))
    district("outpost_reach", box=(278, 102, 290, 114), joins=(284, 86, 287, 90))
    district("outpost_east", box=(286, 100, 330, 110), joins=(284, 105, 287, 108))
    district("outpost_under", box=(526, -26, 544, -4), joins=(525, -42, 529, -38))
    for name, spots in SOWN.items():
        ent(name, [f"land-mine {x},{y}" for x, y in spots])
        write_layout(standing_layout(elaborate(os.path.join(HERE, "sown.fk"), params={"which": name})), os.path.join(OUT, name + ".fkp"))
        print(name, len(spots))
