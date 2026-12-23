"""A cell port with several things on its cells (M17): where a net's hands meet it. No game."""
import os
import unittest

from fk import force
from tests._judgekit import design, judge, route

#: a ring of belts as one big chest: its port is the ring's cells, and not its middle
RING = '''
module Tile box (0, 0) (0, 0) {
  t = Literal<file="tile.ent"> @(0, 0)
  port i: in all @(0, 0, w)
  port o: out all @(0, 0, e)
}
module Ring<w, h> buffer box (0, 0) ($w, $h) {
  top = Stack<cell=Tile, n=$w, along=o> @(0, 0)
  r = Literal<file="tile.ent"> @($w, 0, rot 1)
  east = Stack<cell=Tile, n=$h - 1, along=o> @($w, 1, rot 1)
  south = Stack<cell=Tile, n=$w, along=o> @($w, $h, rot 2)
  west = Stack<cell=Tile, n=$h, along=o> @(0, $h, rot 3)
  port put: in all @cells box (0, 0) ($w, 0) box (0, $h) ($w, $h) box (0, 1) (0, $h - 1) box ($w, 1) ($w, $h - 1)
  port take: out all @cells box (0, 0) ($w, 0) box (0, $h) ($w, $h) box (0, 1) (0, $h - 1) box ($w, 1) ($w, $h - 1)
  port count: wire t.circuit
}
'''
TILE = {"tile.ent": "t: transport-belt 0,0 E\n"}
USE = RING + '''
ring = Ring<w=10, h=6> @(0, 0)
src = Src<item=iron-plate> @(-5, 3)
a = Dst<item=iron-plate> @(5, 11)
b = Dst<item=iron-plate> @(5, -5)
net on: src.take -> ring.put rate=%s/s
net o1: ring.take -> a.fill rate=0.5/s
net o2: ring.take -> b.fill rate=0.5/s
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def hands(layout, net):
    """The cells of ``net``'s hands beside the ring."""
    return sorted(layout.xy(e) for k, e in layout.entities.items()
                  if e.owner == "~" + net and "inserter" in e.name
                  and -2 <= layout.xy(e)[0] <= 12 and -2 <= layout.xy(e)[1] <= 8)


class Cells(unittest.TestCase):
    def test_M17_each_net_meets_a_ring_on_the_side_it_comes_from(self):
        d = design(USE % 0.5, TILE)
        r = route(d)
        os.environ["FK_JUDGE_SCOPE_CHECK"] = "1"
        try:
            j = judge(d, r.layout, routed=r)
        finally:
            del os.environ["FK_JUDGE_SCOPE_CHECK"]
        self.assertEqual(j.verdict.line(), "verdict: complete")
        (on,), (o1,), (o2,) = (hands(r.layout, n) for n in ("on", "o1", "o2"))
        self.assertTrue(on[0] < 0 and o1[1] > 6 and o2[1] < 0, (on, o1, o2))

    def test_M17_a_rate_one_hand_does_not_carry_is_met_at_more_of_the_cells(self):
        d = design(USE % 4, TILE)
        r = route(d)
        self.assertTrue(judge(d, r.layout, routed=r).verdict.complete)
        self.assertGreater(len(hands(r.layout, "on")), 1)


if __name__ == "__main__":
    unittest.main()
