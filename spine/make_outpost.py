"""The stand on the east side, sixty cells out, where a nest settled at the one place no gun was near: its raids took the two pickets before it down every few minutes, and four robots
went with each turret they put back, two hundred and fifty in a quarter of an hour. A roboport of its own, eight lasers round it, mines round those; its robots reach the ground
the nest took, and out/sown.fkp sows that with mines: they kill what sits there, and where they lie nothing settles again."""
from base import *
from make_lantern import ent
from lines import stood
AT = (282, 88)          # east of the plastic works' ground and the southern copper's belts, and forty cells from the nearest big worm, which shoots thirty-eight
LASERS = [(-5, -5), (0, -6), (5, -5), (7, 0), (3, 6), (-1, 6), (-5, 5), (-6, 0)]
RING = [(x, y) for y in range(-12, 13, 2) for x in range(-12, 13, 2) if 90 <= x * x + y * y <= 130 and (x, y) not in ((2, -10), (4, -10), (4, -8), (2, -8))]
if __name__ == "__main__":
    ent("outpost", ["roboport 0,0", "substation 3,0"] + [f"laser-turret {x},{y}" for x, y in LASERS] + [f"land-mine {x},{y}" for x, y in RING])
    pole = (AT[0] + 3, AT[1] - 9)
    d, lay = district("outpost", box=(270, 76, 295, 100), joins=(286, 60, 290, 64), edit=lambda d, lay: (d, stood(lay, [pole])))
    ent("sown", [f"land-mine {x},{y}" for y in range(119, 144, 4) for x in range(292, 324, 4)])
    write_layout(standing_layout(elaborate(os.path.join(HERE, "sown.fk"))), os.path.join(OUT, "sown.fkp"))
    print(len(RING), "mines round it", len(read_layout(os.path.join(OUT, "sown.fkp")).entities), "sown")
