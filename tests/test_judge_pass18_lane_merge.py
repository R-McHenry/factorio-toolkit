"""Two one-lane lines side-loaded onto one lane are graded at that lane (F1, A4, A5; router pass 18).

bay-ldsbay's two copper furnace lines: each line's bulk hands drop its plates on the far lane of
its east belt, and the Stack's first cell's ``pl_in`` is an open belt end nothing feeds. The judge
counted that end as a driver owed nothing, so unlimited (A5), on both lanes of the belt: a route
side-loading one line onto the other's lane read 27.8/s on a fast belt where the game carries
15.0/s (the one lane). An open head of a module's belt stands only on the lanes its net's own
hands fill along that belt (``flow.open_head``, ``flow._head_lanes``).
"""
import types
import unittest

from fk.judge import flow as flowmod

from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class OpenHead(unittest.TestCase):

    def c(self, **kw):
        base = dict(role="driver", inner=True, edge=((9, 6), "n"), fluid=False, figure=0.0,
                    intermittent=False, port="a/8.pl_in")
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_A5_a_modules_open_belt_head_owed_nothing_supplies_nothing(self):
        self.assertTrue(flowmod.open_head(self.c()))

    def test_A5_the_designs_own_port_owed_nothing_stays_unlimited(self):
        self.assertFalse(flowmod.open_head(self.c(port=".src")))

    def test_A5_a_head_with_a_figure_or_a_cell_port_is_no_open_head(self):
        self.assertFalse(flowmod.open_head(self.c(figure=2.0)))
        self.assertFalse(flowmod.open_head(self.c(edge=None)))
        self.assertFalse(flowmod.open_head(self.c(role="consumer")))


class OneLane(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.furnaces())
        cls.r, cls.j = K.at_round(cls.d, cls.t, 2)

    def test_F1_A4_the_merge_onto_one_yellow_lane_carries_one_lane(self):
        """F1, A4: round 2 (yellow belts) joins the lines on one lane: the plates can carry 7.5/s, not 15."""
        row = {r.port: r for r in self.j.rows}[".plates"]
        self.assertLessEqual(row.alone, 7.5 + 1e-6)
        self.assertFalse(self.j.verdict.complete)


if __name__ == "__main__":
    unittest.main()
