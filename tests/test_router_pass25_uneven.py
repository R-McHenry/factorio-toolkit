"""hourglass-uneven's short driver p0 (F1, P2, C5; router pass 25, item 2): what the router can know.

The game drops 2.2 of p0's 2.4/s and c6.fill gets 87%. Round 1 places p0 one fast inserter
(2.5/s) dropping onto the right lane of the belt, which carries p1-p3's 4.8/s past it (p4-p7's
2.0/s ride the left lane after the side-load at the belt's jog). Under the plain bound both the
judge and the router read (``rates.onto_busy_lane``: the lesser of the hand's rate and the room
past its drop) the room is 7.5 - 4.8 = 2.7/s, more than 2.4: the net is met, so no round places a
second hand and ``_busy_again`` has nothing to do. The 0.2/s the game loses is the traffic's
pattern, which the bound does not estimate (the owner, 2026-12-13): the gap is the judge's
figure against the game, not something the router can read from the lane's room. These tests pin
that reading; they change if the bound does.
"""
import os
import unittest

from fk.facts import rates

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus")


class Uneven(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from fk import api
        from fk.corpus import entry as E
        from fk.corpus.rounds import ROUNDS
        e = next(x for x in E.entries(ROOT) if x.name == "hourglass-uneven")
        api.force(research=e.research)
        d = api.elaborate(e.source)
        t = api.asks(d)
        cls.r = api.route(d, api.standing_layout(d, None), t, options=ROUNDS[0])
        cls.j = api.judge(d, cls.r.layout, t, routed=cls.r, options=ROUNDS[0])

    @classmethod
    def tearDownClass(cls):
        from fk import force
        force.clear()

    def test_F1_the_room_past_p0_is_more_than_its_ask(self):
        lane = rates.belt_lane_rate("transport-belt")
        self.assertGreaterEqual(lane - (2.0 + 1.6 + 1.2), 2.4)
        self.assertLessEqual(rates.lane_room_for(2.4, 4.8), lane)

    def test_C5_round_one_is_complete_with_one_hand_at_p0(self):
        self.assertTrue(self.j.verdict.complete, self.j.lines)
        lay = self.r.layout
        at_p0 = [e for e in lay.entities.values() if "inserter" in e.name and lay.xy(e) == (9, 8)]
        self.assertEqual(len(at_p0), 1)
        row = {r.port: r for r in self.j.rows}["p0.take"]
        self.assertAlmostEqual(row.together, 2.4, places=6)


if __name__ == "__main__":
    unittest.main()
