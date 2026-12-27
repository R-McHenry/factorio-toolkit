"""A long belt run through broken ground is found with no bound stated (U5).

One search closed at most 60,000 states whatever its length, and a run past that was said to be one
that "cannot reach" its end. The router's own bound grows with the tiles between the ends.
"""
import unittest

from fk import force
from fk.router.options import Effort, Options, Scoped
from tests import _judgekit as J

SRC = """
box (0, 0) (640, 60)
port i: in iron-plate @(0, 0, w) rate=15/s
port o: out iron-plate @(640, 60, e) rate=15/s
net n: i -> o
"""
# walls too thick to pass under, open at the top and the bottom in turn
WALLS = frozenset((x + t, y) for k, x in enumerate(range(20, 620, 40)) for t in range(12)
                  for y in (range(3, 61) if k % 2 else range(0, 58)))


class LongLeg(unittest.TestCase):
    def setUp(self):
        force.force(research="logistics")
        self.addCleanup(force.clear)

    def routed(self, work):
        d = J.design(SRC, head=False)
        r = J.route(d, options=Options(work=work, keep_off=WALLS, effort=Scoped(
            default=Effort(lanes=True, ground=True, tier="transport-belt"))))
        return next(n for n in J.judge(d, r.layout, routed=r).nets if n.net == "n")

    def test_U5_a_long_run_is_found_with_no_bound_stated(self):
        self.assertTrue(self.routed(None).met)

    def test_U5_a_bound_the_player_states_stands(self):
        self.assertFalse(self.routed(61000).routed)


if __name__ == "__main__":
    unittest.main()
