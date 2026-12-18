"""A module that states an area is shut both ways, with two named exceptions (M14; card 0032).

The owner: "we should have default to always go around like L and not leave the box into a
parents space, but both of those moves get named exceptions". A net written outside a boxed
module places nothing inside its box (``Options.cross`` names the nets that may); a net written
inside places nothing outside (``Options.leave`` names the ones that may). The option names are a
proposal. No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from fk.router.options import Options, Scoped
import dataclasses
from tests._judgekit import asks, design, judge, route

WALL = '''
module Wall box (0, 0) (4, 6) {
  c = Chest<entity=iron-chest> @(2, 0)
}
box (0, 0) (20, 12)
src = Src<item=iron-plate> @(1, 5)
w = Wall @(8, 2)
dst = Dst<item=iron-plate> @(18, 5)
net n: src.take -> dst.fill rate=2/s
'''

# p43's module: its inside part does not fit in the box without going underground
CELL = '''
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


def in_box(lay, x0, y0, x1, y1):
    return sorted(lay.xy(e) for k, e in lay.entities.items() if k.startswith("~")
                  and x0 <= lay.xy(e)[0] <= x1 and y0 <= lay.xy(e)[1] <= y1)


class ShutBox(unittest.TestCase):

    def test_M14_an_outer_net_goes_round_a_boxed_module(self):
        d = design(WALL)
        t = asks(d)
        o = ROUNDS[1]
        r = route(d, None, t, options=o)
        self.assertEqual(in_box(r.layout, 8, 2, 12, 8), [], r.lines)
        self.assertTrue(judge(d, r.layout, t, routed=r, options=o).verdict.complete, r.lines)

    def test_M14_cross_names_a_net_that_may_place_through_the_box(self):
        d = design(WALL)
        t = asks(d)
        o = dataclasses.replace(ROUNDS[1], cross=Scoped((), nets=(("n", ("w",)),)))
        r = route(d, None, t, options=o)
        self.assertNotEqual(in_box(r.layout, 8, 2, 12, 8), [], r.lines)
        self.assertTrue(judge(d, r.layout, t, routed=r, options=o).verdict.complete, r.lines)

    def test_M14_leave_names_an_inside_net_that_may_leave_its_box(self):
        d = design(CELL)
        t = asks(d)
        o = ROUNDS[0]                       # no underground: the inside part does not fit
        r = route(d, None, t, options=o)
        self.assertEqual(r.of("outer").state, "failed", r.lines)
        self.assertIn("held to the area of m", r.of("outer").reason)
        o = dataclasses.replace(ROUNDS[0], leave=Scoped(False, modules=(("m", True),)))
        r = route(d, None, t, options=o)
        self.assertTrue(judge(d, r.layout, t, routed=r, options=o).verdict.complete, r.lines)


if __name__ == "__main__":
    unittest.main()
