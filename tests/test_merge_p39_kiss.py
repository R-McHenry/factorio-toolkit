"""Ports that kiss (pass 39; G14, J7, S2): a driver and a consumer of one net on one edge, the
driver's items crossing it the way the consumer takes them, are joined by the crossing alone. The
flat design leaves them out as ends (a place on a belt), and the router places nothing for a net
they carry: its record says it is carried as it stands. Any module may have an in and an out port
on one edge; the merge is one. No game."""
import unittest

from fk.judge import flat as flatmod
from fk.router.result import ROUTED
from tests._judgekit import asks, design, judge, route

#: a module's open out port on another's open in port: one edge, crossing it east
OPEN = '''
module Out1<item> {
  port o: out $item @(0, 0, e)
}
module In1<item> {
  port i: in $item @(0, 0, w)
}
a = Out1<item=iron-plate> @(0, 0)
b = In1<item=iron-plate> @(1, 0)
net n: a.o rate=7.5/s -> b.i
'''

#: the lane merge with a module's two lanes on its in edge and a module's in port on its out edge
MERGED = '''
import Merge from "merge.fk"
module Out2<item> {
  port ol, or: out $item | $item @(0, 0, e)
}
module In1<item> {
  port i: in $item @(0, 0, w)
}
s = Out2<item=iron-plate> @(4, 2)
mg = Merge<item=iron-plate> @(4, 2)
c = In1<item=iron-plate> @(5, 2)
net x: s.ol rate=7.5/s -> mg.left
net y: s.or rate=7.5/s -> mg.right
net z: mg.out -> c.i rate=15/s
'''

#: one lane only on the edge into a whole belt: the right lane is not fed, so no kiss
HALF = '''
module Out2<item> {
  port ol, or: out $item | $item @(0, 0, e)
}
module In1<item> {
  port i: in $item @(0, 0, w)
}
s = Out2<item=iron-plate> @(0, 0)
c = In1<item=iron-plate> @(1, 0)
net x: s.ol rate=7.5/s -> c.i
'''


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def pieces(layout):
    return [k for k in layout.entities if k.startswith("~")]


class Kiss(unittest.TestCase):

    def test_J7_G14_ports_that_kiss_are_no_ends_of_the_flat_net(self):
        d = design(OPEN, head=False)
        t = asks(d)
        f = flatmod.flatten(d, d.layout, t)
        (n,) = f.nets
        self.assertEqual(n.connections, ())
        self.assertEqual(n.kissed, ("a.o", "b.i"))

    def test_S2_an_in_and_an_out_port_on_one_edge_route_with_no_piece(self):
        d = design(OPEN, head=False)
        t = asks(d)
        r = route(d, table=t)
        self.assertEqual(pieces(r.layout), [])
        self.assertEqual(r.of("n").state, ROUTED)
        self.assertIn("carried as it stands, nothing placed", r.of("n").reason)
        j = judge(d, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertIn("net n: complete, can carry 7.5/s, 7.5/s asked", j.lines)

    def test_S2_a_merge_between_kissing_ports_routes_with_no_piece(self):
        d = design(MERGED, head=False)
        t = asks(d)
        r = route(d, table=t)
        self.assertEqual(pieces(r.layout), [])
        self.assertEqual(r.of("x").state, ROUTED)
        j = judge(d, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)

    def test_S2_the_merge_routed_as_a_unit_of_its_own_places_nothing_for_its_net(self):
        # M15: the merge as its own unit: its net's ends are its own ports, which kiss
        d = design(MERGED, head=False)
        t = asks(d)
        r = route(d, table=t, units=("mg",))
        self.assertEqual(r.of("mg/m").state, ROUTED)
        self.assertFalse(r.layout.route_of("mg/m"))

    def test_J7_one_lane_into_a_whole_belt_does_not_kiss(self):
        d = design(HALF, head=False)
        f = flatmod.flatten(d, d.layout, asks(d))
        (n,) = f.nets
        self.assertEqual(len(n.connections), 2)
        self.assertEqual(n.kissed, ())


if __name__ == "__main__":
    unittest.main()
