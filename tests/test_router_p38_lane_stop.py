"""A lane stop where a line's product leaves its cells (F1, J1, H1; router pass 38).

The smallest such line (``tests/_pass18kit.PU``): two processing unit cells stacked north, their
east belt carrying red circuits in on its left lane (net ``rc``) and units out on its right
(net ``out``). Red circuits the assemblers did not take ride on to the last cell's north edge,
where ``rc``'s contract ends; ``out`` takes the belt on from there to ``chips``. Judged by net,
red circuits on ``out``'s belt are ``rc``'s leak (the judge is right; nothing in it changes).

The router reads the standing layout with the judge's lane graph (``lanes.lane_stops``): ``out``'s
drivers reach only the right lane of its start belt, another net reaches the left, and no other
net is placed from that belt; so ``out`` starts on its own lane, and its route stops the other. The
form with fewest pieces is the start tile itself as an underground exit fed from its side
(nothing behind it): its closed side blocks the left lane, the right goes on (F1; measured on
2.1.27, tools/measurements/lanes/ugside). A lone exit is no unpaired tunnel to the search's
checks (``connect._lane_stop``).
"""
import unittest

from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class LaneStop(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.PU)
        cls.r, cls.j = K.at_round(cls.d, cls.t, 2)

    def test_F1_J1_the_line_routes_and_nothing_leaks(self):
        """J1: every net routed and met; the red circuits stop at the tail, no leak."""
        v = self.j.verdict
        self.assertEqual((v.unrouted, v.leaking), (0, 0), self.j.lines)
        self.assertTrue(self.j.of("out").met and self.j.of("rc").met, self.j.lines)

    def test_F1_the_stop_is_one_underground_exit_side_fed_at_the_tail(self):
        """F1: one underground piece in out's route, an exit on the tile past the tail, turned
        across the cells' belt (east or west), with no entrance of its own."""
        lay = self.r.layout
        ugs = [e for e in lay.entities.values() if e.owner == "~out"
               and e.name.endswith("underground-belt")]
        self.assertEqual([(lay.xy(e), e.attr("ug")) for e in ugs], [((10, 29), "out")])
        self.assertIn(lay.dir(ugs[0]), (4, 12))


class Reading(unittest.TestCase):
    """The stop is read from the standing layout, before anything is placed."""

    def test_F1_lane_stops_names_out_on_the_right_lane(self):
        from fk.judge import carriers as carriersmod
        from fk.router import lanes, standing as st
        from fk.router.ends import pose as pose_ends
        from fk.router.problem import Problem
        from fk.router.search import rows as rowsmod
        from fk.corpus.rounds import ROUNDS
        from tests._judgekit import cat
        d, t = K.made(K.PU)
        layout = st.standing_layout(d)
        gs = st.groups(d, layout, t)
        graph = carriersmod.graph(layout, cat())
        cellsets = {}
        for e in layout.entities.values():
            for c in layout.cells(cat(), e):
                cellsets.setdefault(c, e)
        flat = Problem("t")
        flat.__dict__.update(_graph=graph, _cellsets=cellsets)
        lay = rowsmod.Layout("factory", "t", node=layout.node)
        lay.insts = {}
        lay.entities = {}
        from fk.router.search import fkp
        lay.insts = {p: fkp.Inst(p, "Literal", {}, r.x, r.y, int(r.rot) % 4, "")
                     for p, r in layout.insts.items()}
        posed = []
        for g in gs:
            _p, _c, _j, ends, _b, _ce = pose_ends(d, layout, cat(), flat, lay, gs, g, graph,
                                                  cellsets, {}, set(), {}, ROUNDS[1])
            posed.append((g.name, g, ends))
        got = lanes.lane_stops(d, posed, graph, cat())
        self.assertEqual({n: ln for (n, _k), ln in got.items()}, {"out": "R"})


if __name__ == "__main__":
    unittest.main()
