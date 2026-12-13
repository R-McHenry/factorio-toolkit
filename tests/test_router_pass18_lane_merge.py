"""One-lane lines whose sum no lane holds are joined lane by lane (F1, P2; router pass 18).

bay-ldsbay's two copper furnace lines (18.4 and 14.5/s of plates, each on one lane of its belt)
into one plate net asked 27.8/s. Joined as one net the carried router side-loads both onto one
lane. Where choosing lanes is in the effort and the lines fit a lane each of the fastest allowed
tier, the net is laid as a lane pair of two nets of the same item (``crossing._driver_lanes``),
and ``retier`` sizes the belt for the fuller lane (``crossing._lines_lane_need``). bay-purbay's
rails (two rail makers of 9.5/s, 14.4/s asked) were laid yellow on the net's total, both on one
lane; the lane need makes the belt fast.
"""
import unittest

from tests import _pass18kit as K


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
        cls.r, cls.j = K.at_round(cls.d, cls.t, 4)

    def test_F1_P2_the_lines_keep_a_lane_each_and_the_net_is_complete(self):
        """F1, P2: at round 4 the two lines reach the plates on two lanes, complete."""
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        trunk = [e for e in pieces(self.r, "pl") if e.attr("net") == "pl|pl"]
        self.assertTrue(trunk)

    def test_P2_the_belt_holds_the_fuller_lane(self):
        """P2, F1: line a brings 18.4/s onto its lane: more than a fast lane (15/s), so express."""
        names = {e.name for e in pieces(self.r, "pl") if "belt" in e.name}
        self.assertTrue(names)
        self.assertTrue(all(n.startswith("express-") for n in names), names)


class TwoSmallLines(unittest.TestCase):
    """The rails' case: each line more than a yellow lane, both together under a yellow belt."""

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.furnaces(cells=5, ore_a=9.0, ore_b=9.0, plates=14.0))
        cls.r, cls.j = K.at_round(cls.d, cls.t, 4)

    def test_P2_F1_the_tier_follows_the_lane_not_the_belt(self):
        """P2: 14/s asked fits a yellow belt, but each line's lane needs more than a yellow lane."""
        names = {e.name for e in pieces(self.r, "pl") if "belt" in e.name}
        self.assertTrue(names)
        self.assertFalse([n for n in names if n in ("transport-belt", "underground-belt")], names)
        row = {r.port: r for r in self.j.rows}[".plates"]
        self.assertGreaterEqual(row.alone, 14.0 * 0.99, self.j.lines)


if __name__ == "__main__":
    unittest.main()
