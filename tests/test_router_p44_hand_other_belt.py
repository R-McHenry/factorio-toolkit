"""A player's hand that takes from another net's belt is no way into the machine (N1, S3;
router pass 44, card 0030).

The story's gap (its files copied into ``tests/data/p44_hand_other_belt``): a yellow belt maker
the iron net feeds (``t.iron``) also takes gears by a player's hand off the gear line's belt.
The router reached the machine through that hand and placed iron onto the gear belt's open end,
and the judge reported iron leaking onto the gears. A belt line that passes only another net's
ports is not this net's way in: the router places a hand of its own. No game.
"""
import os
import unittest

from fk import api, force

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "p44_hand_other_belt")


def setUpModule():
    force.force(research="all")


def tearDownModule():
    force.clear()


class HandOtherBelt(unittest.TestCase):

    def test_N1_S3_iron_is_not_placed_onto_the_gear_belt(self):
        d = api.elaborate(os.path.join(HERE, "trio2.fk"), {})
        t = api.asks(d)
        p = api.plan_routes(d, api.standing_layout(d, None), t)
        r = api.route(d, p.layout, t, plan=p)
        j = api.judge(d, r.layout, t, routed=r)
        self.assertEqual(j.of("iron").leaks, (), j.lines)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertTrue(any("inserter" in r.layout.entities[k].name for k in r.of("iron").keys))


if __name__ == "__main__":
    unittest.main()
