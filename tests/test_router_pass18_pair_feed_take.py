"""A pair port's two lanes carrying two nets that flow the same way (F1, H1, N3; router pass 18).

The PU cell (chain-puchain, bay-pubay): red circuits come up the east belt's left lane to a hand
into the assembler, and its units go back onto the right lane by another hand, both north. The
cells' nets ``r`` and ``p`` meet at the pair ports, so they are one joined net with the top's
``rc`` and ``out``. Before: the out part was "no consumer end of the net could be placed" (its
left lane, the red circuits left over, has no consumer past the last cell), and the judge asked
each assembler's units to reach every feed upstream and read the head's empty right lane as a
leak. Now each part of the group is laid on its live lane (``crossing._live_lanes``), the units'
part not held to a lane where nothing downstream asks for one.
"""
import unittest

from tests import _pass18kit as K


def setUpModule():
    K.force_all()


def tearDownModule():
    K.force_clear()


class PairFeedTake(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t = K.made(K.PU)
        cls.r, cls.j = K.at_round(cls.d, cls.t, 1)

    def test_F1_H1_the_line_routes_complete_at_round_one(self):
        """F1, H1: red circuits in on one lane and units out on the other route and judge complete."""
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        self.assertEqual(self.r.of("out").state, "routed")

    def test_F1_the_head_part_rides_the_left_lane_and_the_tail_part_is_laid_straight(self):
        """F1: the red circuits' part is laid onto the pair's left lane; the units' part needs no lane trick."""
        lay = self.r.layout
        head = [e for e in lay.entities.values() if e.owner == "~out" and "p1." in e.key]
        self.assertTrue(head)
        self.assertTrue(all(str(e.attr("net") or "") in ("out", "out|") for e in head),
                        [(e.key, e.attr("net")) for e in head])
        tail = [e for e in lay.entities.values() if e.owner == "~out" and "p1." not in e.key]
        # nothing side-loads the tail onto one lane: no stub belt beside it, every piece names
        # the whole belt
        self.assertTrue(tail)
        self.assertTrue(all(e.attr("net") == "out" for e in tail),
                        [(e.key, e.attr("net")) for e in tail])
        self.assertFalse([e for e in tail if "/z" in e.key])


if __name__ == "__main__":
    unittest.main()
