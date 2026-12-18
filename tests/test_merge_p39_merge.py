"""The merge module (pass 39; library ``merge.fk``): a module with an origin and ports only, its
in and out ports on one edge. Each input net meets the merge's own net at a port, and so does the
output's, so by J7 they are one joined net: each part keeps its own ask rows (A5, P1: the
output is supplied what came in), and the judge names an input that falls short with its own net.

Two forms: the lane merge (two one-lane inputs into one whole belt) and the 0xN merge (N belts in,
one net on the same N belts out, unbalanced). No game."""
import unittest

from fk.design.model import EDGE
from tests._judgekit import asks, cat, codes, design, judge, lay, route, standing

#: the lane merge: two one-lane inputs on one edge (a design's pair of ports) into the merge,
#: then one whole belt on to the design's output
LANE = '''
import Merge from "merge.fk"
box (0, 0) (12, 6)
port a, b: in iron-plate | iron-plate @(0, 3, w)
port o: out iron-plate @(12, 3, e) rate=RATE_O
mg = Merge<item=iron-plate> @(5, 3)
net x: a rate=7.5/s -> mg.left
net y: b rate=RATE_B -> mg.right
net z: mg.out -> o
'''

#: the 0x3 merge: three belts in, three out, one net; ``REACH`` is written on the output net
WIDE = '''
import Merge0x3 from "merge.fk"
box (0, 0) (8, 2)
port s0: in iron-plate @(0, 0, w) rate=15/s
port s1: in iron-plate @(0, 1, w) rate=15/s
port s2: in iron-plate @(0, 2, w) rate=5/s
port o0: out iron-plate @(8, 0, e) rate=10/s
port o1: out iron-plate @(8, 1, e) rate=10/s
port o2: out iron-plate @(8, 2, e) rate=5/s
mg = Merge0x3<item=iron-plate> @(3, 0)
net f0: s0 -> mg.i0
net f1: s1 -> mg.i1
net f2: s2 -> mg.i2
net zREACH: mg.o0, mg.o1, mg.o2 -> o0, o1, o2
'''


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def lane(rate_b="7.5/s", rate_o="15/s"):
    return design(LANE.replace("RATE_B", rate_b).replace("RATE_O", rate_o), head=False)


def straight(d, rows, net, x0, x1):
    """``d``'s layout with a belt of ``net`` east along each of ``rows`` from x0 to x1."""
    return lay(standing(d), [f"~{net}/b{y}_{x} transport-belt {x},{y} E net={net}"
                             for y in rows for x in range(x0, x1 + 1)])


class LaneMerge(unittest.TestCase):

    def test_M13_the_merge_has_no_area_and_its_ports_stand_on_one_edge(self):
        d = lane()
        self.assertFalse([f for f in d.findings if not getattr(f, "warning", False)],
                         [f.text() for f in d.findings])
        self.assertIsNone(d.instances["mg"].area)
        left, right, out = (d.resolved(f"mg.{p}") for p in ("left", "right", "out"))
        self.assertEqual(d.ports["mg.left"].kind, EDGE)
        self.assertEqual((d.ports["mg.left"].lane, d.ports["mg.right"].lane), ("L", "R"))
        # G16: the east edge of (5, 3) is the west edge of (6, 3): one edge, one name each side
        self.assertEqual(left.at(d.root), ((6, 3), "w"))
        self.assertEqual(right.at(d.root), ((6, 3), "w"))
        self.assertEqual(out.at(d.root), ((5, 3), "e"))

    def test_J7_the_inputs_the_merge_and_the_output_are_one_joined_net(self):
        d = lane()
        self.assertEqual({n.joined for n in d.nets.values()}, {"x"})
        self.assertEqual(sorted(d.nets), ["mg/m", "x", "y", "z"])

    def test_P1_A5_each_part_keeps_its_asks_and_the_output_is_supplied_what_came_in(self):
        t = asks(lane())
        self.assertAlmostEqual(t.net("x").total, 7.5)
        self.assertAlmostEqual(t.net("y").total, 7.5)
        self.assertAlmostEqual(t.of("mg/m", "mg.out").figure, 15.0)
        self.assertAlmostEqual(t.of("z", "mg.out").figure, 15.0)     # supplied what came in
        self.assertAlmostEqual(t.of("z", ".o").figure, 15.0)

    def test_J1_a_belt_through_the_merge_edge_is_complete(self):
        d = lane()
        j = judge(d, straight(d, [3], "x", 0, 12))
        self.assertTrue(j.verdict.complete, j.lines)

    def test_J1_the_router_places_the_joined_net_and_the_judge_finds_it_complete(self):
        from fk.corpus.rounds import ROUNDS
        d = lane()
        t = asks(d)
        r = route(d, table=t, options=ROUNDS[1])
        j = judge(d, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)

    def test_J7_an_input_that_falls_short_is_named_with_its_own_net(self):
        # y offers 10/s on one lane, which carries 7.5/s: y is short, x is not
        d = lane(rate_b="10/s", rate_o="17.5/s")
        j = judge(d, straight(d, [3], "x", 0, 12))
        short = {f.where: f.text() for f in codes(j, "short")}
        self.assertIn(".b", short)
        self.assertIn("(its part y)", short[".b"])
        self.assertNotIn(".a", short)


class WideMerge(unittest.TestCase):

    def wide(self, reach=""):
        return design(WIDE.replace("REACH", reach), head=False)

    def test_M13_a_0x3_merge_elaborates_with_its_ports_on_three_edges(self):
        d = self.wide()
        self.assertIsNone(d.instances["mg"].area)
        for k in range(3):
            self.assertEqual(d.resolved(f"mg.i{k}").at(d.root), ((4, k), "w"))
            self.assertEqual(d.resolved(f"mg.o{k}").at(d.root), ((3, k), "e"))
        self.assertEqual({n.joined for n in d.nets.values()}, {"f0"})

    def test_P1_the_bus_out_of_the_merge_is_supplied_what_came_in(self):
        t = asks(self.wide())
        self.assertAlmostEqual(sum(t.of("mg/m", f"mg.i{k}").figure for k in range(3)), 35.0)
        self.assertAlmostEqual(t.net("z").total, 25.0)

    def test_N3_the_unbalanced_bus_is_judged_as_it_stands_by_the_default_reach(self):
        # belt k carries what input k brought: s0 does not reach o1, a balancer is the player's
        d = self.wide()
        j = judge(d, straight(d, [0, 1, 2], "f0", 0, 8))
        self.assertFalse(j.verdict.complete)
        text = " ".join(f.text() for f in codes(j, "partly-connected"))
        self.assertIn(".s0 -> .o1", text)

    def test_N3_with_any_written_each_output_takes_its_own_belt_and_it_is_complete(self):
        d = self.wide(" any")
        j = judge(d, straight(d, [0, 1, 2], "f0", 0, 8))
        self.assertTrue(j.verdict.complete, j.lines)

    def test_J7_an_input_whose_belt_is_cut_is_named(self):
        d = self.wide(" any")
        placed = straight(d, [0, 1, 2], "f0", 0, 8)
        placed = placed.with_entities(remove=["~f0/b1_2"])
        j = judge(d, placed, asks(d))
        self.assertFalse(j.verdict.complete)
        text = " ".join(f.text() for f in codes(j, "partly-connected"))
        self.assertIn(".s1 -> *", text)
        short = {f.where: f.text() for f in codes(j, "short")}
        self.assertIn("(its part f1)", short[".s1"])


if __name__ == "__main__":
    unittest.main()
