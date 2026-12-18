"""A port is a connector on the boundary (M16, pass 55).

The owner: "viewed from the outside, the port should not be automatically generating tiles
outside of the module. Then same thing for inside a module but vice versa. When a route is made
from something within a moduel to the port at the edge of it, it doesnt connect to some port belt
within the module, it connects to a connector that is on the edge of the boundary". And on the
case of no cell between two ports: "Alignment is only neccesary in the 0 tile gap case".

Each consequence below follows from the one form, with no case written for it: one cell between
two ports is one belt; two ports on one edge place nothing, or are refused naming both where they
do not line up; a route may turn on the first cell outside a port; two nets on the two lanes of
one belt cross one port as one belt each side. No game.
"""
import unittest

from fk import force
from fk.corpus.rounds import ROUNDS
from tests._judgekit import asks, design, judge, route


def nested(inner_at, inner_port):
    """A boxed module Outer with an out port on its west edge at its (0, 2), and inside it a
    boxed module Inner at ``inner_at`` whose out port is ``inner_port``; a chest inside Inner
    gives the plates, a chest at the top takes them."""
    return f'''
module Inner box (0, 0) (3, 2) {{
  s = Src<item=iron-plate> @(3, 1)
  port i: out iron-plate {inner_port}
  net n: s.take -> i
}}
module Outer box (0, 0) (6, 4) {{
  q = Inner @{inner_at}
  port p: out iron-plate @(0, 2, w)
  net m: q.i -> p
}}
box (0, 0) (16, 10)
dst = Dst<item=iron-plate> @(1, 4)
o = Outer @(6, 2)
net top: o.p -> dst.fill rate=1/s
'''


# the module's output port faces a one-row corridor between its box and a wall: the route
# turns on the first cell outside the port
CORRIDOR = '''
module Cell box (0, 0) (4, 2) {
  s = Src<item=iron-plate> @(0, 1)
  port o: out iron-plate @(4, 1, e)
  net inner: s.take -> o
}
module Wall box (0, 0) (0, 8) {
}
box (0, 0) (12, 12)
c = Cell @(2, 4)
w = Wall @(8, 1)
dst = Dst<item=iron-plate> @(7, 0)
net outer: c.o -> dst.fill rate=1/s
'''

# two nets on the two lanes of one belt through a boxed module's pair port
PAIR = '''
import Assembler from "machines.fk"
module M box (0, 0) (6, 4) {
  a = Assembler<entity=assembling-machine-1, recipe=transport-belt> @(4, 2)
  port ip, cc: in iron-plate | iron-gear-wheel @(0, 2, w)
  net ni: ip -> a.feed
  net nc: cc -> a.feed
}
box (0, 0) (20, 12)
s1 = Src<item=iron-plate> @(1, 2)
s2 = Src<item=iron-gear-wheel> @(1, 8)
m = M @(10, 3)
net i: s1.take -> m.ip rate=1/s
net c: s2.take -> m.cc rate=1/s
'''


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def pieces_at(lay, cell):
    return sorted((k, e.name, lay.dir(e)) for k, e in lay.entities.items()
                  if k.startswith("~") and lay.xy(e) == cell)


class Connector(unittest.TestCase):

    def run_it(self, src, rounds=(1, 2, 3)):
        d = design(src)
        t = asks(d)
        for n in rounds:
            o = ROUNDS[n - 1]
            r = route(d, None, t, options=o)
            v = judge(d, r.layout, t, routed=r, options=o).verdict
            if v.complete:
                return d, r, True
        return d, r, False

    def test_M16_one_cell_between_two_ports_is_one_belt(self):
        # Inner's port edge is (7,4)|(6,4); Outer's is (6,4)|(5,4): the one cell 6,4 between
        _d, r, ok = self.run_it(nested("(1, 1)", "@(0, 1, w)"))
        self.assertTrue(ok, r.lines)
        got = pieces_at(r.layout, (6, 4))
        self.assertEqual([x[1] for x in got], ["transport-belt"], r.lines)

    def test_M16_zero_gap_aligned_places_nothing_there(self):
        # Inner's port is Outer's port's edge (6,4)|(5,4): the part between them is carried,
        # nothing placed for it; one belt each side of the edge, the inside's and the top's
        _d, r, ok = self.run_it(nested("(0, 1)", "@(0, 1, w)"))
        self.assertTrue(ok, r.lines)
        for cell in ((6, 4), (5, 4)):
            got = pieces_at(r.layout, cell)
            self.assertEqual([x[1] for x in got], ["transport-belt"], (cell, r.lines))

    def test_M16_zero_gap_misaligned_is_refused_naming_both(self):
        # a lane port on the edge of a whole-belt port: the lanes differ, no cell between
        d = design(nested("(0, 1)", "@(0, 1, wL)"))
        r = route(d, None, asks(d), options=ROUNDS[0])
        why = r.of("top").reason or ""
        self.assertIn("o/q.i and o.p", why, r.lines)
        self.assertIn("do not line up", why, r.lines)

    def test_M16_a_route_turns_on_the_first_cell_outside_a_port(self):
        _d, r, ok = self.run_it(CORRIDOR)
        self.assertTrue(ok, r.lines)
        # the cell outside the port (7,5) carries the route on along the corridor
        got = pieces_at(r.layout, (7, 5))
        self.assertEqual([x[1] for x in got], ["transport-belt"], r.lines)
        # and nothing is placed in the wall (a port's straight cell out ran into it)
        self.assertEqual([c for y in range(1, 10) for c in pieces_at(r.layout, (8, y))], [])

    def test_M16_F1_a_lane_pair_crosses_a_port_as_one_belt_each_side(self):
        _d, r, ok = self.run_it(PAIR, rounds=(1, 2, 3, 4, 5))
        self.assertTrue(ok, r.lines)
        for cell in ((9, 5), (10, 5)):
            got = pieces_at(r.layout, cell)
            self.assertEqual(len(got), 1, (cell, got, r.lines))


if __name__ == "__main__":
    unittest.main()
