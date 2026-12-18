"""A net inside a module that states an area is placed inside it (M14, I1; router pass 43, card
0024).

The owner: "everything outside the module area (when the module has a defined area) count as
blocked area in the router". A module holding a source chest, a wall of three chests and one
port: the inside part of the joined net (a machine connection and the edge port) is held to the
box and meets the outside part at the port. Without going underground (round 1) it does not fit
and the router says so; with it (round 2) it is placed inside. Before: it was placed below the box,
never through the port, and judged complete. No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route

SRC = '''
module Cell<item> box (0, 0) (8, 2) {
  s = Src<item=$item> @(0, 1)
  wa = Chest<entity=iron-chest> @(4, 0)
  wb = Chest<entity=iron-chest> @(4, 1)
  wc = Chest<entity=iron-chest> @(4, 2)
  port o: out $item @(8, 1, e)
  net inner: s.take -> o
}
box (0, 0) (16, 8)
m = Cell<item=iron-plate> @(2, 3)
dst = Dst<item=iron-plate> @(14, 4)
net outer: m.o -> dst.fill rate=2/s
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def outside(lay):
    """Route pieces west of the port (x <= 10) and outside the module's box x 2..10, y 3..5."""
    return sorted(lay.xy(e) for k, e in lay.entities.items() if k.startswith("~")
                  and lay.xy(e)[0] <= 10 and not (2 <= lay.xy(e)[0] <= 10
                                                    and 3 <= lay.xy(e)[1] <= 5))


class ModuleArea(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = design(SRC)
        cls.t = asks(cls.d)

    def test_M14_without_underground_it_does_not_fit_and_says_so(self):
        o = ROUNDS[0]
        r = route(self.d, None, self.t, options=o)
        self.assertEqual(outside(r.layout), [])
        self.assertEqual(r.of("outer").state, "failed")
        self.assertIn("underground", r.of("outer").reason)
        self.assertFalse(judge(self.d, r.layout, self.t, routed=r, options=o).verdict.complete)

    def test_M14_with_underground_it_is_placed_inside_through_the_port(self):
        o = ROUNDS[1]
        r = route(self.d, None, self.t, options=o)
        self.assertEqual(outside(r.layout), [])
        self.assertTrue(judge(self.d, r.layout, self.t, routed=r, options=o).verdict.complete)


if __name__ == "__main__":
    unittest.main()
