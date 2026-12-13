"""The judge on lanes, fluids, sushi nets and ends (SPEC F1 J1 lane faults, N5, Q9, N8, N10, E1),
on small hand-laid layouts (``tests/_judgekit``)."""
import unittest

from fk.facts import rates
from fk.judge import calls as judgecalls
from fk.report import DESIGN_BOUND

from tests._judgekit import (asks, belts, cat, codes, design, judge, lay, rows_of, standing)
from tests._marks import xfail


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


PAIR = '''
module Pair box (0, 0) (0, 0) {
  c = Chest @(0, 0)
  port feed: in iron-ore | coal @(0, 0, w)
}
o = Src<item=iron-ore> @(3, 2)
k = Src<item=coal> @(5, KY)
p = Pair @(8, 0)
net f: o.take rate=0.5/s, k.take rate=0.5/s -> p.feed rate=1/s
'''
#: the belt runs east into the pair port's edge (across it: cell 7,0); left lane is north
PAIR_BELT = belts("~f/b", 0, 2, 8, net="f")
#: ore from the south side: the far (north, left) lane
ORE_IN = ["~f/io inserter 3,1 S net=f"]


class Lanes(unittest.TestCase):
    """F1, J1: a port's two lanes. A port written ``in a | b`` says its belt's left lane holds a
    and its right lane b; an item on a lane the port does not state is a leak."""

    def test_F1_J1_each_item_on_its_own_lane_is_complete(self):
        d = design(PAIR.replace('KY', '-2'))
        # coal from the north side: the far (south, right) lane
        j = judge(d, lay(standing(d), PAIR_BELT + ORE_IN + ["~f/ik inserter 5,-1 N net=f"]))
        self.assertTrue(j.verdict.complete, j.lines)

    def test_F1_J1_both_items_on_one_lane_is_a_lane_fault(self):
        d = design(PAIR.replace('KY', '2'))
        # coal from the south side too: it lands on the left lane with the ore
        j = judge(d, lay(standing(d), PAIR_BELT + ORE_IN + ["~f/ik inserter 5,1 S net=f"]))
        self.assertFalse(j.verdict.complete)
        self.assertEqual(j.verdict.leaking, 1)
        texts = " ".join(f.msg for f in codes(j, "leak"))
        self.assertIn("coal", texts)
        self.assertIn("left lane", texts)
        # the port's consumer gets nothing it can use (F1: the lane gate)
        self.assertFalse(rows_of(j)["p.feed"].met)

    def test_F1_J1_items_swapped_onto_the_wrong_lanes_leak(self):
        d = design(PAIR.replace('KY', '-2').replace("o = Src<item=iron-ore> @(3, 2)",
                                              "o = Src<item=iron-ore> @(3, -2)")
                   .replace("k = Src<item=coal> @(5, -2)", "k = Src<item=coal> @(5, 2)"))
        j = judge(d, lay(standing(d), PAIR_BELT + ["~f/io inserter 3,-1 N net=f",
                                                   "~f/ik inserter 5,1 S net=f"]))
        self.assertGreaterEqual(j.verdict.leaking, 1, j.lines)

    def test_F1_a_side_load_puts_both_lanes_on_the_near_lane(self):
        # coal arrives on a belt side-loading the trunk from the south: moving north into the
        # right (south) side of an east belt puts both its lanes onto the trunk's right lane;
        # the ore dropped from the south side sits on the far, left lane
        d = design(PAIR.replace('KY', '4'))
        side = ["~f/ik inserter 5,3 S net=f", "~f/s2 transport-belt 5,2 N net=f",
                "~f/s1 transport-belt 5,1 N net=f"]
        j = judge(d, lay(standing(d), PAIR_BELT + ORE_IN + side))
        self.assertTrue(j.verdict.complete, j.lines)


FLUID = '''
module FIn box (0, 0) (0, 0) {
  port out: out FLUID @(0, 0, S1)
}
module FOut box (0, 0) (0, 0) {
  port feed: in FLUID @(0, 0, S2)
}
'''


def fluid_head(fluid='water', s1='e', s2='w'):
    return FLUID.replace('FLUID', fluid).replace('S1', s1).replace('S2', s2)


def fluid_design(body, fluid="water", s1="e", s2="w"):
    return design(FLUID.replace('FLUID', fluid).replace('S1', s1).replace('S2', s2) + body)


class Fluids(unittest.TestCase):
    """N2, N5, J1, Q9: fluid nets are carried by pipes; the judge joins them by fluid boxes."""

    SRC = '''
s = FIn @(0, 0)
t = FOut @(8, 0)
net w: s.out rate=2000/s -> t.feed rate=2000/s
'''

    def test_N2_J1_a_pipe_run_joins_a_fluid_net(self):
        d = fluid_design(self.SRC)
        j = judge(d, lay(standing(d), [f"~w/p{x} pipe {x},0 net=w" for x in range(1, 8)]))
        self.assertTrue(j.verdict.complete, j.lines)

    def test_J1_a_gap_in_the_pipes_is_not_connected(self):
        d = fluid_design(self.SRC)
        j = judge(d, lay(standing(d), [f"~w/p{x} pipe {x},0 net=w" for x in range(1, 8)
                                       if x != 4]))
        self.assertFalse(j.of("w").connected)

    def test_J1_two_fluid_nets_whose_pipes_touch_leak(self):
        d = design(fluid_head() + '''
module OIn box (0, 0) (0, 0) {
  port out: out crude-oil @(0, 0, e)
}
module OOut box (0, 0) (0, 0) {
  port feed: in crude-oil @(0, 0, w)
}
s = FIn @(0, 0)
t = FOut @(8, 0)
o = OIn @(0, 1)
u = OOut @(8, 1)
net w: s.out rate=100/s -> t.feed rate=100/s
net c: o.out rate=100/s -> u.feed rate=100/s
''')
        pipes = ([f"~w/p{x} pipe {x},0 net=w" for x in range(1, 8)]
                 + [f"~c/p{x} pipe {x},1 net=c" for x in range(1, 8)])
        j = judge(d, lay(standing(d), pipes))
        self.assertTrue(codes(j, "leak"), j.lines)
        self.assertFalse(j.verdict.complete)

    @xfail("Q9 N5: a pump on a fluid route cuts the net: the carrier graph has no move from a "
           "pump's input box to its output box (judge.carriers._fluid_joins), so the pump cap "
           "(calls._grade) never applies")
    def test_Q9_a_net_through_a_pump_carries_no_more_than_the_pump(self):
        d = fluid_design('''
s = FIn @(0, 8)
t = FOut @(0, 0)
net w: s.out rate=2000/s -> t.feed rate=2000/s
''', s1="n", s2="s")
        # a pump facing north (its output) at (0, 4) covers (0, 3) and (0, 4)
        pipes = [f"~w/p{y} pipe 0,{y} net=w" for y in range(1, 8) if y not in (3, 4)]
        j = judge(d, lay(standing(d), pipes + ["~w/pump pump 0,4 net=w"]))
        n = j.of("w")
        self.assertTrue(n.connected, j.lines)
        self.assertAlmostEqual(n.got, rates.pump_rate("pump"))
        self.assertFalse(n.met)

    @xfail("G12 Q9: a pump turned east has its fluid boxes on (3,0),(4,0) while its footprint "
           "is (4,0),(5,0) (facts.catalog.fluid_boxes_at turns them about another point)")
    def test_G12_a_turned_pumps_fluid_boxes_stand_on_its_own_cells(self):
        c = cat()
        for d in (0, 4, 8, 12):
            cells = set(c.cells("pump", (4, 0), d))
            tiles = {conn.tile for b in c.fluid_boxes_at("pump", 4, 0, d) for conn in b.conns}
            self.assertEqual(tiles, cells, d)

    def test_N5_a_run_too_long_needs_a_pump(self):
        d = fluid_design('''
s = FIn @(0, 0)
t = FOut @(400, 0)
net w: s.out rate=100/s -> t.feed rate=100/s
''')
        j = judge(d, lay(standing(d), [f"~w/p{x} pipe {x},0 net=w" for x in range(1, 400)]))
        self.assertEqual(j.of("w").cls, DESIGN_BOUND)
        self.assertIn("needs a pump", j.of("w").bound)


SUSHI = '''
import Buffer from "buffer.fk"
g = Src<item=iron-gear-wheel> @(0, 0)
p = Src<item=iron-plate> @(3, 2)
end = Buffer @(8, 0)
net mix limited "the chests hold 50": g.take rate=5/s, p.take rate=5/s -> end.fill
'''
SUSHI_LINE = (["~mix/ig inserter 1,0 W net=mix", "~mix/ip inserter 3,1 S net=mix"]
              + belts("~mix/b", 0, 2, 7, net="mix") + ["~mix/ie inserter 7,0 W net=mix"])


class Sushi(unittest.TestCase):
    """N10: a sushi net owes joining only; its rates are not judged and the verdict says so.
    N8: its `limited` text is shown on its judge line."""

    def test_N10_N8_joined_but_short_of_every_rate_is_complete_and_says_joining_only(self):
        d = design(SUSHI)
        j = judge(d, lay(standing(d), SUSHI_LINE))
        line = next(l for l in j.lines if l.startswith("net mix"))
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertIn("joining only", line)
        self.assertIn("the chests hold 50", line)
        self.assertTrue(j.of("mix").sushi)
        self.assertEqual(j.of("mix").limit, "the chests hold 50")

    def test_N10_an_item_that_does_not_reach_the_end_is_not_joined(self):
        d = design(SUSHI)
        j = judge(d, lay(standing(d), SUSHI_LINE, remove=["~mix/ip"]))
        self.assertFalse(j.verdict.complete, j.lines)
        self.assertFalse(j.of("mix").connected)


class Ends(unittest.TestCase):
    """E1: every end found and reported: a belt end, an underground exit, an inserter-fed cell."""

    SRC = '''
a = Src<item=iron-plate> @(0, 0)
b = Dst<item=iron-plate> @(8, 0)
net n: a.take rate=0.5/s -> b.fill rate=0.5/s
'''

    def ends_of(self, rows):
        d = design(self.SRC)
        layout = lay(standing(d), rows)
        self.assertTrue(judge(d, layout).verdict.complete)
        return judgecalls.ends(d, layout, asks(d), catalog=cat())

    def test_E1_a_belt_end(self):
        e = self.ends_of(["~n/i0 inserter 1,0 W net=n"] + belts("~n/b", 0, 2, 7)
                         + ["~n/i1 inserter 7,0 W net=n"])
        self.assertEqual([r.cell for r in e.ends], [(6, 0)])
        r = e.ends[0]
        self.assertEqual(r.takers, ("~n/i1",))
        self.assertEqual(r.machines, ("b/c/m/m",))
        self.assertIn("n", r.nets)
        self.assertTrue(e.lines[0].startswith("1 end"))

    def test_E1_an_underground_exit(self):
        e = self.ends_of(["~n/i0 inserter 1,0 W net=n", "~n/b2 transport-belt 2,0 E net=n",
                          "~n/u3 underground-belt 3,0 E ug=in net=n",
                          "~n/u6 underground-belt 6,0 E ug=out net=n",
                          "~n/i1 inserter 7,0 W net=n"])
        self.assertEqual([(r.cell, r.carrier) for r in e.ends], [((6, 0), "~n/u6")])

    def test_E1_an_inserter_fed_cell(self):
        e = self.ends_of(["~n/i0 inserter 1,0 W net=n"] + belts("~n/b", 0, 2, 5)
                         + ["~n/ih inserter 5,0 W net=n", "~n/h iron-chest 6,0 net=n",
                            "~n/i1 inserter 7,0 W net=n"])
        self.assertEqual([r.cell for r in e.ends], [(6, 0)])
        self.assertIn(("~n/ih", "drop"), e.ends[0].fed)


if __name__ == "__main__":
    unittest.main()
