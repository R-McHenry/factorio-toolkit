"""One-lane lines whose sum no lane holds are joined lane by lane (F1, P2; router pass 18).

bay-ldsbay's two copper furnace lines (18.4 and 14.5/s of plates, each on one lane of its belt)
into one plate net asked 27.8/s. Joined as one net the carried router side-loads both onto one
lane. Where choosing lanes is in the effort and the lines fit a lane each of the tier the script
names, the net is placed as a lane pair of two nets of the same item (``lanes._driver_lanes``).
Pass 44 (card 0026): the tier is the one the script names, never picked by the lane need; the
script that names express gets express belts, and a named tier whose lane cannot hold a line
is judged short.
"""
import unittest

from tests import _pass18kit as K
from fk.router.options import Effort, Options, Scoped

EXPRESS = Options(effort=Scoped(Effort(lanes=True, ground=True, width=True,
                                       tier="express-transport-belt")))


def at(d, t, options):
    from fk.judge import calls as judgecalls
    from fk.router import calls as routercalls
    from fk.router.standing import standing_layout
    r = routercalls.route(d, standing_layout(d), t, options=options, catalog=K.cat())
    return r, judgecalls.judge(d, r.layout, t, routed=r, options=options, catalog=K.cat())


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


def pieces(r, net):
    return [e for e in r.layout.entities.values() if e.owner.startswith(f"~{net}")]


class TwoLines(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.furnaces())
        cls.r, cls.j = at(cls.d, cls.t, EXPRESS)

    def test_F1_P2_the_lines_keep_a_lane_each_and_the_net_is_complete(self):
        """F1, P2: with express named the two lines reach the plates on two lanes, complete."""
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        trunk = [e for e in pieces(self.r, "pl") if e.attr("net") == "pl|pl"]
        self.assertTrue(trunk)

    def test_P2_the_belt_holds_the_fuller_lane(self):
        """P2, F1: express named: every belt is express (line a's 18.4/s needs more than a fast
        lane's 15/s; the script, not the router, chose it)."""
        names = {e.name for e in pieces(self.r, "pl") if "belt" in e.name}
        self.assertTrue(names)
        self.assertTrue(all(n.startswith("express-") for n in names), names)


class TwoSmallLines(unittest.TestCase):
    """The rails' case: each line more than a yellow lane, both together under a yellow belt."""

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.furnaces(cells=5, ore_a=9.0, ore_b=9.0, plates=14.0))
        cls.r, cls.j = K.at_round(cls.d, cls.t, 4)

    def test_P2_F1_the_named_tier_red_holds_each_line_on_its_lane(self):
        """P2: 14/s asked fits a yellow belt, but each line's lane needs more than a yellow lane:
        round 4 names red, and every belt is red (card 0026: the tier is the script's)."""
        names = {e.name for e in pieces(self.r, "pl") if "belt" in e.name}
        self.assertTrue(names)
        self.assertTrue(all(n.startswith("fast-") for n in names), names)
        row = {r.port: r for r in self.j.rows}[".plates"]
        self.assertGreaterEqual(row.alone, 14.0 * 0.99, self.j.lines)


if __name__ == "__main__":
    unittest.main()
