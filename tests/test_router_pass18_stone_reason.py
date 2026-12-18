"""chain-purchain's stone and each line's steel are three nets (J7, F1, H1; router pass 18, pass 37).

The top's stone net feeds both rail lines' rail makers on the left lane of each maker's belt;
each line's own steel comes in on the right lane. Before pass 37 an edge of two lanes was one
port, nets meeting there joined, and each line's steel was owed to both rail makers (the router
could not join one sealed line's steel to the other's maker; ``lanes._lane_apart`` said why).
Now the two lanes of the edge are two ports (G14): the stone is one net over both lines, each
line's steel a net of its own with its own maker, and nothing joins them because they share a
belt. The router places each alone, held to its lane (``lanes.belt_pairs``: the stone shares belts
with two nets, so no pair job). Since pass 38 each end two held nets share is a shared end
(``lanes.shared_ends``): the steel nets are placed first, and the stone side-loads onto the left
lane of each steel belt at its rail maker's edge, so all three route and the line is complete.
"""
import os
import unittest

from fk import api
from fk.router import lanes, standing as st

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus",
                   "chain-purchain", "design.fk")


class StoneAndSteel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d = api.elaborate(SRC)
        cls.gs = {g.name: g for g in st.groups(cls.d, cls.d.layout, None)}

    def makers(self, name):
        return sorted(c.port for c in self.gs[name].conns if c.cells and c.role == "consumer")

    def test_J7_the_stone_is_one_net_owed_to_both_rail_makers(self):
        self.assertEqual(self.makers("stone"), ["r1/rail/u.feed", "r2/rail/u.feed"])
        self.assertEqual(lanes.group_lane(self.d, self.gs["stone"]), "L")

    def test_J7_H1_each_lines_steel_is_its_own_net_with_its_own_maker(self):
        """J7: two nets on one belt never become one; each steel net is owed only its own maker."""
        self.assertEqual(self.makers("r1/steel"), ["r1/rail/u.feed"])
        self.assertEqual(self.makers("r2/steel"), ["r2/rail/u.feed"])
        self.assertEqual(lanes.group_lane(self.d, self.gs["r1/steel"]), "R")

    def test_F1_H1_no_pair_job_where_the_stone_shares_belts_with_two_nets(self):
        pairs = lanes.belt_pairs(self.d, list(self.gs.values()), self.d.layout.node)
        self.assertFalse({"stone", "r1/steel", "r2/steel"} & set(pairs))


class StoneLaid(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from fk.corpus import entry as E
        from fk.corpus.rounds import ROUNDS
        root = os.path.dirname(os.path.dirname(SRC))
        e = next(x for x in E.entries(root) if x.name == "chain-purchain")
        api.force(research=e.research)
        d = api.elaborate(e.source)
        t = api.asks(d)
        # pass 44 (card 0026): one tier named; express, the old round 4's fastest (red gives
        # fe_ two belts, which its one port cannot start)
        from fk.router.options import Effort, Options, Scoped
        o = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                         tier="express-transport-belt")))
        del ROUNDS
        cls.r = api.route(d, api.standing_layout(d, None), t, options=o)
        cls.j = api.judge(d, cls.r.layout, t, routed=cls.r, options=o)

    @classmethod
    def tearDownClass(cls):
        from fk import force
        force.clear()

    def test_F1_H1_the_stone_meets_both_steel_belts_and_the_line_is_complete(self):
        """F1, H1 (pass 38): stone and both steel nets route; the judge finds the line complete
        at round 4, nothing leaking."""
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        lay = self.r.layout
        nets = {str(e.attr("net") or "") for e in lay.entities.values()
                if lay.xy(e) in ((23, 35), (55, 35))}
        self.assertEqual(nets, {"stone|r1/steel", "stone|r2/steel"}, nets)


if __name__ == "__main__":
    unittest.main()
