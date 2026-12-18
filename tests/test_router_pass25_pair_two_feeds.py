"""A belt whose two lanes carry input and output, on a full line (F1, H1, N3; router pass 25,
item 1).

chain-puchain's PU line: red circuits come up the east belt's left lane to the assemblers' hands,
the processing units go on along its right lane. Two red-circuit lines feed its head, and two
green-circuit lines its other belt. Three faults kept it at 0 in the game:

- the head part (the red circuits to the head of the pair belt) was not held to the left lane:
  its consumer end, moved onto the player's belt (``_reduce``), names the machine's port, which
  states one item, so the hold read it as a one-item port; the second red line was side-loaded
  onto the right lane, and the units' part was refused at the tail ("puts on the right lane of
  pu/7/c/13, which carries advanced-circuit");
- the green lines, each loaded on one lane, were refused a lane each because their machines'
  sum (34.6/s) was read as what each brings, more than an express lane (22.5/s): joined onto one
  lane, the green net carried half its ask (``_driver_lanes`` now takes the least of the two);
- two pieces of the lane pair numbered alike on its two lanes took one key when both lanes were
  called by the group's name (``answer.read``): the head's last two belts were lost.

Since pass 37 the belt's two lanes are two ports and two nets, ``redc`` (left) and ``out``
(right), placed alone each (they meet at no end); the head part is ``redc``'s own. The leftover
red circuits riding the tail's left lane to ``chips`` were passed by a router exemption
(``flat.leftovers``) until pass 37; leaks are judged by net (the owner). Since pass 38 the router
places a lane stop where ``out`` leaves the tail (``lanes.lane_stops``: the tail's first piece an
underground exit fed from its side, whose closed side blocks the red circuits' lane), and the
line is complete. bay-pubay is the same, twice, in the corpus run.
"""
import os
import unittest

from fk.router import lanes
from fk.router.options import Effort, Options, Scoped


EXPRESS = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                       tier="express-transport-belt")))
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus")


class ChainPU(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from fk import api
        from fk.corpus import entry as E
        e = next(x for x in E.entries(ROOT) if x.name == "chain-puchain")
        api.force(research=e.research)
        d = api.elaborate(e.source)
        t = api.asks(d)
        # pass 44 (card 0026): the script names one tier; express, the old round 4's fastest
        o = EXPRESS
        cls.r = api.route(d, api.standing_layout(d, None), t, options=o)
        cls.j = api.judge(d, cls.r.layout, t, routed=cls.r, options=o)

    @classmethod
    def tearDownClass(cls):
        from fk import force
        force.clear()

    def test_F1_H1_the_line_routes_complete_with_express_named(self):
        """J1 by net (pass 38): every net is placed, connected and met, and nothing leaks: the red
        circuits left past the last cell stop at the tail's lane stop."""
        v = self.j.verdict
        self.assertTrue(v.complete, self.j.lines)
        self.assertFalse([f for f in self.j.findings if f.code == "leak"])

    def test_F1_J1_the_tail_starts_with_an_underground_exit_fed_from_its_side(self):
        """F1 (pass 38): ``out``'s first piece at the cells' tail (132, 0) is an underground exit
        heading east, the cells' belt feeding its side: the units' lane goes on, the red
        circuits' lane is blocked."""
        lay = self.r.layout
        at = {lay.xy(e): e for e in lay.entities.values() if e.owner == "~out"}
        e = at.get((132, 0))
        self.assertIsNotNone(e)
        self.assertEqual((e.name, e.attr("ug"), lay.dir(e)),
                         ("express-underground-belt", "out", 4))

    def test_F1_the_head_reaches_the_pair_belt(self):
        """F1: the head part's belts stand up to the PU belt's first tile, side-loaded onto its
        left lane (no piece lost to a key both lanes took)."""
        lay = self.r.layout
        at = {lay.xy(e) for e in lay.entities.values() if e.owner == "~redc"}
        self.assertIn((132, 33), at)
        self.assertIn((132, 34), at)


class LineBringsItsLane(unittest.TestCase):
    """F1, P2: a one-lane line brings at most its own belt's lane (``_driver_lanes``)."""

    def test_F1_P2_two_full_lines_get_a_lane_each(self):
        from fk.facts.catalog import Catalog
        from fk.router.options import Effort, Options, Scoped
        cat = Catalog.load()

        class C:
            def __init__(self, role, port, figure):
                self.role, self.port, self.figure, self.lane = role, port, figure, None
                self.edge, self.machine = None, None

        class G:
            name, scope, fluid, total, conns = "green", "", False, 41.7, ()

        class E:
            def __init__(self, name):
                self.name = name

        class Place:
            entities = {"a": E("express-transport-belt"), "b": E("express-transport-belt")}

        a, b = C(lanes.DRIVER, "a.take", 7.4), C(lanes.DRIVER, "b.take", 7.4)
        k = C("consumer", "k.feed", 41.7)
        ends = [(a, "a", ("electronic-circuit",)), (b, "b", ("electronic-circuit",)),
                (k, "k", ("electronic-circuit",))]
        opts = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                            tier="express-transport-belt")))
        old = lanes._belt_end_loads
        lanes._belt_end_loads = lambda g, drivers, graph, cat, flat=None: {
            id(a): [34.6, {"L"}], id(b): [34.6, {"L"}]}
        try:
            got = lanes._driver_lanes(None, G(), ends, {id(a), id(b)}, None, Place(), cat, opts)
        finally:
            lanes._belt_end_loads = old
        self.assertIsNotNone(got)
        self.assertEqual({got[id(a)], got[id(b)]}, {"L", "R"})
        self.assertAlmostEqual(got["load"]["L"], 22.5)


if __name__ == "__main__":
    unittest.main()
