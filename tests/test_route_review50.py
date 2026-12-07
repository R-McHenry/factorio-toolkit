"""Defects an independent review found in the merged 5.0 router work, one test each."""
import math
import unittest

from fkcore import arms as armsmod
from fkcore import route
from tests.test_stacks import CAT


def _in(t, r):
    return r[0] <= t[0] < r[2] and r[1] <= t[1] < r[3]


class DrillsAreNeverLinked(unittest.TestCase):
    """Review 3: a drill drops its output onto a belt and no inserter takes from it, so the
    machine-to-machine links (``_direct_rest``) never use one as a driver; several drills and
    several consumers got four inserters picking from the drills and no belt."""

    def test_two_drills_two_consumers_get_a_belt(self):
        d0, d1 = (0, 0, 3, 3), (6, 0, 9, 3)
        drops = {"d0": route._Drop((1, 3)), "d1": route._Drop((7, 3))}
        job = route.NetJob("ore", sources=[("d0", d0), ("d1", d1)],
                           taps=[("c0", (4, 0, 5, 1)), ("c1", (4, 2, 5, 3))], drops=drops)
        occ = {(x, y) for r in (d0, d1, (4, 0, 5, 1), (4, 2, 5, 3))
               for x in range(r[0], r[2]) for y in range(r[1], r[3])}
        plan, how = route._hub_job(CAT, job, occ, {0: set(), 1: set()}, set(),
                                   (-10, -10, 20, 20), 60000)
        self.assertIsNotNone(plan, how)
        for e in plan:
            if "inserter" not in e["name"]:
                continue
            pd = armsmod.tiles(e["name"], int(e["direction"]), e,
                               (math.floor(e["x"]), math.floor(e["y"])))
            self.assertFalse(_in(pd[0], d0) or _in(pd[0], d1), f"{how}: {e} picks from a drill")
        tiles = {(math.floor(e["x"]), math.floor(e["y"])) for e in plan if "belt" in e["name"]}
        self.assertLessEqual({(1, 3), (7, 3)}, tiles, how)


if __name__ == "__main__":
    unittest.main()
